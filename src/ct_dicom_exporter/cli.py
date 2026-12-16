"""Command-line interface for ct-dicom-exporter."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from ct_dicom_exporter import __version__
from ct_dicom_exporter.dicom_builder import inspect_dicom_dir
from ct_dicom_exporter.providers import detect_provider


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ct-dicom",
        description="Fast async CLI tool to export authorized Cloud PACS CT studies to standard DICOM (.dcm).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # download subcommand
    dl = sub.add_parser("download", help="Download CT DICOM series from a Cloud PACS share URL.")
    dl.add_argument("url", help="Full Cloud PACS share URL.")
    dl.add_argument("-p", "--password", default=None, help="Share password / access code.")
    dl.add_argument("-o", "--output", type=Path, default=Path("./downloads"), help="Output directory.")
    dl.add_argument(
        "-s",
        "--series",
        default=None,
        help="Comma-separated series numbers to download (e.g. '203,204'). Omit to download all series.",
    )
    dl.add_argument("--list", action="store_true", help="Only list available series without downloading.")
    dl.add_argument(
        "--j2k",
        action="store_true",
        help="Download JPEG2000 compressed streams instead of raw uncompressed 16-bit pixels.",
    )
    dl.add_argument("-c", "--concurrency", type=int, default=10, help="Max concurrent downloads (default: 10).")

    # info subcommand
    info = sub.add_parser("info", help="Inspect a local directory of DICOM (.dcm) slices.")
    info.add_argument("directory", type=Path, help="Path to a folder containing .dcm files.")
    info.add_argument("--json", action="store_true", help="Output summary as JSON.")

    return parser


async def _run_download(args: argparse.Namespace) -> int:
    provider = detect_provider(args.url)
    if args.list:
        summary = await provider.list_study(args.url, password=args.password)
        print(f"Study: {summary.study_date} | {summary.study_description} | Acc: {summary.accession_number}")
        print(f"Available series ({len(summary.series)}):")
        for s in summary.series:
            print(f"  #{s.series_number:>4}  [{s.modality}]  {s.description:<24}  ({s.slice_count} slices)")
        return 0

    series_filter = (
        {item.strip() for item in args.series.split(",") if item.strip()}
        if args.series
        else None
    )
    stats = await provider.download_study(
        share_url=args.url,
        output_dir=args.output,
        password=args.password,
        series_filter=series_filter,
        raw_pixels=not args.j2k,
        concurrency=args.concurrency,
    )
    print(
        f"\nDone in {stats['elapsed_sec']}s -> {args.output}\n"
        f"  Study:      {stats['study_date']} {stats['study_description']} ({stats['accession_number']})\n"
        f"  Downloaded: {stats['downloaded']} | Skipped: {stats['skipped']} | Failed: {len(stats['failed'])}"
    )
    return 0 if not stats["failed"] else 1


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "info":
        summary = inspect_dicom_dir(args.directory)
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(f"Directory:    {summary['directory']}")
            print(f"Modality:     {summary['modality']} | Series #{summary['series_number']} ({summary['series_description']})")
            print(f"Slices:       {summary['slice_count']} ({summary['rows']} x {summary['columns']})")
            print(f"Spacing:      {summary['pixel_spacing_mm']} mm | Thickness: {summary['slice_thickness_mm']} mm | Z-step: {summary['z_step_mm']} mm")
            print(f"Z-coverage:   {summary['z_coverage_mm']} mm")
        return

    if args.command == "download":
        code = asyncio.run(_run_download(args))
        sys.exit(code)


if __name__ == "__main__":
    main()
