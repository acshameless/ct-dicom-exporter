"""Utilities for assembling standard DICOM Part-10 files and inspecting local DICOM series."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydicom import dcmread
from pydicom.datadict import DicomDictionary
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.encaps import encapsulate
from pydicom.tag import Tag
from pydicom.uid import ExplicitVRLittleEndian, JPEG2000Lossless

INT_VRS = {"IS", "SL", "SS", "UL", "US", "AT"}
FLOAT_VRS = {"DS", "FL", "FD"}


def sanitize_latin1(value: str) -> str:
    """Replace characters that cannot be encoded in DICOM default ISO_IR 6 / latin-1."""
    if not isinstance(value, str):
        return value
    try:
        value.encode("latin-1")
        return value
    except UnicodeEncodeError:
        return "".join(ch if _is_latin1(ch) else " " for ch in value)


def _is_latin1(ch: str) -> bool:
    try:
        ch.encode("latin-1")
        return True
    except UnicodeEncodeError:
        return False


def parse_dicom_value(raw_value: Any, vr: str) -> Any:
    """Convert string tag values returned by web PACS JSON APIs into pydicom-compatible types."""
    if raw_value is None:
        return ""
    if not isinstance(raw_value, str):
        return raw_value

    text = sanitize_latin1(raw_value).strip()
    if text == "":
        return ""

    if "\\" in text and vr not in {"LT", "ST", "UT", "PN", "SQ"}:
        parts = [p.strip() for p in text.split("\\")]
        return [parse_dicom_value(p, vr) for p in parts]

    if vr in INT_VRS:
        try:
            return int(float(text))
        except ValueError:
            return text
    if vr in FLOAT_VRS:
        try:
            return float(text)
        except ValueError:
            return text
    return text


def x_image_frame_to_tags(x_image_frame: str | dict[str, Any], info: dict[str, Any] | None = None) -> list[dict[str, str]]:
    """Convert Hinacom X-ImageFrame JSON header into a fallback DICOM tag list."""
    if isinstance(x_image_frame, str):
        try:
            data = json.loads(x_image_frame)
        except (json.JSONDecodeError, TypeError):
            return []
    elif isinstance(x_image_frame, dict):
        data = x_image_frame
    else:
        return []

    tags: list[dict[str, str]] = []

    def add(tag_str: str, val: Any) -> None:
        if val is None or val == "":
            return
        tags.append({"tag": tag_str, "value": str(val)})

    add("0028,0010", data.get("rows"))
    add("0028,0011", data.get("columns"))
    add("0028,0008", data.get("numberOfFrames", "1"))
    add("0028,0004", data.get("photometricInterpretation", "MONOCHROME2"))
    add("0028,0002", data.get("samplesPerPixel", "1"))
    add("0028,0100", data.get("bitsAllocated", "16"))
    add("0028,0101", data.get("bitsStored", "16"))
    add("0028,0102", data.get("highBit", "15"))
    add("0028,0103", "1" if data.get("signed", False) else "0")
    add("0028,1050", data.get("windowCenter"))
    add("0028,1051", data.get("windowWidth"))
    add("0028,1052", data.get("intercept", "0"))
    add("0028,1053", data.get("slope", "1"))

    spacing = data.get("pixelSpacing")
    if isinstance(spacing, list) and len(spacing) >= 2:
        add("0028,0030", f"{spacing[0]}\\{spacing[1]}")
    elif isinstance(spacing, (int, float)):
        add("0028,0030", f"{spacing}\\{spacing}")

    pos = data.get("imagePosition") or (info.get("imagePosition") if info else None)
    if isinstance(pos, list) and len(pos) >= 3:
        add("0020,0032", f"{pos[0]}\\{pos[1]}\\{pos[2]}")

    rc = data.get("rowCosines") or (info.get("rowCosines") if info else None)
    cc = data.get("columnCosines") or (info.get("columnCosines") if info else None)
    if isinstance(rc, list) and len(rc) >= 3 and isinstance(cc, list) and len(cc) >= 3:
        add("0020,0037", f"{rc[0]}\\{rc[1]}\\{rc[2]}\\{cc[0]}\\{cc[1]}\\{cc[2]}")

    add("0018,0050", data.get("sliceThickness"))
    add("0020,1041", data.get("sliceLocation"))
    add("0020,0013", data.get("instanceNumber") or (info.get("instanceNumber") if info else None))
    add("0008,0016", "1.2.840.10008.5.1.4.1.1.2")  # CT Image Storage SOP Class UID
    if info and info.get("imageId"):
        add("0008,0018", info["imageId"])
    if info and info.get("studyId"):
        add("0020,000D", info["studyId"])

    return tags


def build_dicom_dataset(tag_list: list[dict[str, Any]], pixel_bytes: bytes) -> Dataset:
    """Assemble a pydicom Dataset from a JSON tag list and pixel buffer (raw or JPEG2000)."""
    ds = Dataset()
    ds.file_meta = FileMetaDataset()

    for item in tag_list:
        raw_tag = item.get("tag", "")
        parts = raw_tag.split(",", 1)
        if len(parts) != 2:
            continue
        try:
            tag = Tag(int(parts[0], 16), int(parts[1], 16))
        except ValueError:
            continue

        definition = DicomDictionary.get(tag)
        raw_val = item.get("value", "")

        if tag.group == 2 and definition:
            vr, key = definition[0], definition[4]
            try:
                setattr(ds.file_meta, key, parse_dicom_value(raw_val, vr))
            except Exception:
                pass
        elif definition:
            vr, key = definition[0], definition[4]
            try:
                setattr(ds, key, parse_dicom_value(raw_val, vr))
            except Exception:
                pass
        else:
            try:
                ds.add_new(tag, "LO", sanitize_latin1(str(raw_val)))
            except Exception:
                pass

    if "SOPClassUID" in ds:
        ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
    if "SOPInstanceUID" in ds:
        ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID

    bits_allocated = int(getattr(ds, "BitsAllocated", 16))
    rows = int(getattr(ds, "Rows", 512))
    cols = int(getattr(ds, "Columns", 512))
    expected_raw = (bits_allocated + 7) // 8 * rows * cols

    if pixel_bytes[16:23] == b"ftypjp2" and len(pixel_bytes) != expected_raw:
        ds.PixelData = encapsulate([pixel_bytes])
        ds.file_meta.TransferSyntaxUID = JPEG2000Lossless
    else:
        ds.PixelData = pixel_bytes
        ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    return ds


def write_dicom_file(tag_list: list[dict[str, Any]], pixel_bytes: bytes, output_path: Path) -> None:
    """Build and write a standard DICOM Part-10 (.dcm) file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ds = build_dicom_dataset(tag_list, pixel_bytes)
    ds.save_as(output_path, enforce_file_format=True)


def inspect_dicom_dir(directory: Path) -> dict[str, Any]:
    """Summarize a directory of .dcm files (slice count, spacing, Z-coverage, modality)."""
    dcm_files = sorted(directory.glob("*.dcm"))
    if not dcm_files:
        raise FileNotFoundError(f"No .dcm files found in {directory}")

    headers = [dcmread(f, stop_before_pixels=True) for f in dcm_files]
    z_positions = sorted(
        float(h.ImagePositionPatient[2])
        for h in headers
        if hasattr(h, "ImagePositionPatient") and len(h.ImagePositionPatient) >= 3
    )

    first = headers[0]
    spacing = [float(v) for v in getattr(first, "PixelSpacing", [0.0, 0.0])]
    thickness = float(getattr(first, "SliceThickness", 0.0) or 0.0)
    z_step = 0.0
    if len(z_positions) >= 2:
        diffs = sorted(abs(b - a) for a, b in zip(z_positions, z_positions[1:]) if abs(b - a) > 1e-4)
        if diffs:
            z_step = diffs[len(diffs) // 2]

    return {
        "directory": str(directory),
        "slice_count": len(dcm_files),
        "modality": str(getattr(first, "Modality", "Unknown")),
        "series_number": str(getattr(first, "SeriesNumber", "")),
        "series_description": str(getattr(first, "SeriesDescription", "")),
        "rows": int(getattr(first, "Rows", 0)),
        "columns": int(getattr(first, "Columns", 0)),
        "pixel_spacing_mm": [round(v, 4) for v in spacing],
        "slice_thickness_mm": round(thickness, 3),
        "z_step_mm": round(z_step, 3),
        "z_coverage_mm": round(z_positions[-1] - z_positions[0], 1) if len(z_positions) >= 2 else 0.0,
    }
