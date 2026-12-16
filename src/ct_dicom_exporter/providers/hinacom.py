"""Async concurrent DICOM exporter for Hinacom miShare (*.medicalimagecloud.com)."""

from __future__ import annotations

import asyncio
import json
import re
import time
from pathlib import Path
from typing import Any

import aiohttp
from tqdm import tqdm
from yarl import URL

from ct_dicom_exporter.dicom_builder import write_dicom_file, x_image_frame_to_tags
from ct_dicom_exporter.providers.base import BaseProvider, SeriesInfo, StudySummary

_LINK_VIEW = re.compile(r"/Study/ViewImage\?studyId=([\w-]+)")
_LINK_ENTRY = re.compile(r"window\.location\.href\s*=\s*'([^']+)'")
_TARGET_PATH = re.compile(r'var TARGET_PATH\s*=\s*"([^"]+)"')
_VAR_RE = re.compile(
    r'var (STUDY_ID|ACCESSION_NUMBER|STUDY_EXAM_UID|LOAD_IMAGE_CACHE_KEY)\s*=\s*"([^"]*)"'
)

DEFAULT_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def sanitize_dirname(name: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]+", "_", (name or "Unnamed").strip())
    return cleaned.strip("_") or "Unnamed"


class HinacomSession:
    """Authenticated async session for a Hinacom miShare StudyViewer instance."""

    def __init__(self, client: aiohttp.ClientSession, base_url: URL, cache_key: str, dataset: dict[str, Any]):
        self.client = client
        self.base_url = base_url
        self.cache_key = cache_key
        self.dataset = dataset
        self._keepalive_task: asyncio.Task[None] | None = None

    async def __aenter__(self) -> HinacomSession:
        self._keepalive_task = asyncio.create_task(self._keepalive())
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._keepalive_task:
            self._keepalive_task.cancel()
        await self.client.close()

    async def _keepalive(self) -> None:
        while True:
            await asyncio.sleep(55)
            try:
                async with self.client.get(self.base_url.join(URL("ImageViewer/renewcacauth"))):
                    pass
            except Exception:
                pass

    async def get_tags(self, image_info: dict[str, Any]) -> list[dict[str, Any]]:
        url = self.base_url.join(URL("ImageViewer/GetImageDicomTags"))
        params = {
            "studyId": image_info["studyId"],
            "imageId": image_info["imageId"],
            "frame": "0",
            "storageNodes": self.dataset.get("storageNode") or "",
        }
        async with self.client.get(url, params=params) as resp:
            resp.raise_for_status()
            return await resp.json()

    async def get_pixels(self, image_info: dict[str, Any], raw_pixels: bool = True) -> tuple[bytes, str]:
        s, i = image_info["studyId"], image_info["imageId"]
        endpoint = f"imageservice/api/image/dicom/{s}/{i}/0/0" if raw_pixels else f"imageservice/api/image/j2k/{s}/{i}/0/3"
        url = self.base_url.join(URL(endpoint))
        params = {
            "storageNodes": self.dataset.get("storageNode") or "",
            "ck": self.cache_key,
        }
        async with self.client.get(url, params=params) as resp:
            resp.raise_for_status()
            return await resp.read(), resp.headers.get("X-ImageFrame", "")


class HinacomProvider(BaseProvider):
    """Provider for Hinacom miShare / medicalimagecloud.com Cloud PACS."""

    name = "hinacom"

    @classmethod
    def matches(cls, url: str) -> bool:
        host = (URL(url).host or "").lower()
        return host.endswith(".medicalimagecloud.com") or host == "medicalimagecloud.com"

    async def _authenticate(self, share_url: str, password: str | None) -> HinacomSession:
        timeout = aiohttp.ClientTimeout(total=120)
        client = aiohttp.ClientSession(timeout=timeout, headers={"User-Agent": DEFAULT_UA})
        try:
            parsed = URL(share_url)
            origin = str(parsed.origin())
            uuid = parsed.path.rstrip("/").split("/")[-1]

            # 1. Visit share entry page to obtain initial session cookie
            async with client.get(share_url) as resp:
                entry_html = await resp.text()

            # 2. Submit password if required (ExamShare/ViewImage flow)
            if password:
                post_url = f"{origin}/ExamShare/ViewImage/{uuid}"
                headers = {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Origin": origin,
                    "Referer": share_url,
                    "User-Agent": DEFAULT_UA,
                }
                async with client.post(
                    post_url,
                    data=f"id={uuid}&Password={password}",
                    headers=headers,
                    allow_redirects=False,
                ) as resp:
                    if resp.status == 302 and resp.headers.get("Location"):
                        next_url = origin + resp.headers["Location"]
                        async with client.get(next_url, headers={"Referer": share_url}) as resp2:
                            shared_html = await resp2.text()
                    else:
                        shared_html = await resp.text()
            else:
                shared_html = entry_html

            # 3. Extract /Study/ViewImage?studyId=... link
            m_view = _LINK_VIEW.search(shared_html)
            if not m_view:
                raise RuntimeError("Authentication failed or share link invalid (missing /Study/ViewImage link).")
            view_url = origin + m_view.group(0)

            # 4. Follow redirect chain to StudyViewer
            async with client.get(view_url) as resp:
                html2 = await resp.text()
            m_entry = _LINK_ENTRY.search(html2)
            if not m_entry:
                raise RuntimeError("Could not find viewer entry redirect URL.")

            async with client.get(m_entry.group(1)) as resp:
                html3 = await resp.text("utf-8")
                viewer_origin = resp.real_url.origin()
            m_target = _TARGET_PATH.search(html3)
            if not m_target:
                raise RuntimeError("Could not find StudyViewer TARGET_PATH.")

            viewer_url = viewer_origin.join(URL(m_target.group(1)))
            async with client.get(viewer_url) as resp:
                html4 = await resp.text()
                real_url = resp.real_url

            vars_found = dict(_VAR_RE.findall(html4))
            top_study_id = vars_found["STUDY_ID"]
            accession = vars_found["ACCESSION_NUMBER"]
            exam_uid = vars_found["STUDY_EXAM_UID"]
            cache_key = vars_found["LOAD_IMAGE_CACHE_KEY"]

            offset = real_url.path.index("/ImageViewer/StudyView")
            base_url = real_url.origin().with_path(real_url.path[: offset + 1])

            # 5. Fetch full study & series metadata JSON
            params = {
                "studyId": top_study_id,
                "accessionNumber": accession,
                "examuid": exam_uid,
                "minThickness": "5",
            }
            async with client.get(base_url.join(URL("ImageViewer/GetImageSet")), params=params) as resp:
                resp.raise_for_status()
                dataset = await resp.json()

            return HinacomSession(client, base_url, cache_key, dataset)
        except Exception:
            await client.close()
            raise

    @staticmethod
    def _to_summary(dataset: dict[str, Any]) -> StudySummary:
        series_list = [
            SeriesInfo(
                series_number=str(s.get("seriesNumber", "")),
                description=str(s.get("description", "Unnamed")).strip(),
                modality=str(s.get("modality", dataset.get("modality", "CT"))),
                slice_count=len(s.get("images", [])),
                raw_meta=s,
            )
            for s in dataset.get("displaySets", [])
        ]
        return StudySummary(
            study_date=str(dataset.get("studyDate", "")),
            study_description=str(dataset.get("studyDescription", "")),
            accession_number=str(dataset.get("accessionNumber", "")),
            modality=str(dataset.get("modality", "CT")),
            series=series_list,
        )

    async def list_study(self, share_url: str, password: str | None = None) -> StudySummary:
        async with await self._authenticate(share_url, password) as session:
            return self._to_summary(session.dataset)

    async def download_study(
        self,
        share_url: str,
        output_dir: Path,
        password: str | None = None,
        series_filter: set[str] | None = None,
        raw_pixels: bool = True,
        concurrency: int = 10,
    ) -> dict[str, Any]:
        output_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()

        async with await self._authenticate(share_url, password) as session:
            summary = self._to_summary(session.dataset)
            (output_dir / "ImageSet.json").write_text(
                json.dumps(session.dataset, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            jobs: list[tuple[Path, int, dict[str, Any]]] = []
            selected_series: list[str] = []
            for s in summary.series:
                if series_filter and s.series_number not in series_filter:
                    continue
                selected_series.append(s.series_number)
                s_dir = output_dir / f"series_{s.series_number}_{sanitize_dirname(s.description)}"
                s_dir.mkdir(parents=True, exist_ok=True)
                for idx, img_info in enumerate(s.raw_meta.get("images", [])):
                    jobs.append((s_dir, idx, img_info))

            sem = asyncio.Semaphore(max(1, concurrency))
            stats: dict[str, Any] = {
                "study_date": summary.study_date,
                "study_description": summary.study_description,
                "accession_number": summary.accession_number,
                "selected_series": selected_series,
                "total": len(jobs),
                "downloaded": 0,
                "skipped": 0,
                "failed": [],
            }

            pbar = tqdm(total=len(jobs), desc="Downloading DICOM", unit="slice")

            async def _worker(s_dir: Path, idx: int, img_info: dict[str, Any]) -> None:
                filepath = s_dir / f"slice_{idx + 1:04d}.dcm"
                if filepath.exists() and filepath.stat().st_size > 16384:
                    stats["skipped"] += 1
                    pbar.update(1)
                    return

                async with sem:
                    for attempt in range(4):
                        try:
                            tags = await session.get_tags(img_info)
                            pixels, x_frame = await session.get_pixels(img_info, raw_pixels=raw_pixels)
                            if not tags:
                                tags = x_image_frame_to_tags(x_frame, img_info)
                            if not tags:
                                stats["failed"].append((s_dir.name, idx + 1, "missing_tags"))
                                pbar.update(1)
                                return
                            write_dicom_file(tags, pixels, filepath)
                            stats["downloaded"] += 1
                            pbar.update(1)
                            return
                        except Exception as exc:
                            if attempt == 3:
                                stats["failed"].append((s_dir.name, idx + 1, str(exc)))
                                pbar.update(1)
                            else:
                                await asyncio.sleep(1.0 * (attempt + 1))

            await asyncio.gather(*(_worker(d, i, info) for d, i, info in jobs))
            pbar.close()

            stats["elapsed_sec"] = round(time.time() - t0, 1)
            return stats
