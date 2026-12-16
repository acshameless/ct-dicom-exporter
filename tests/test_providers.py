"""Unit tests for provider matching and CLI parser."""

from __future__ import annotations

import pytest

from ct_dicom_exporter.cli import build_parser
from ct_dicom_exporter.providers import detect_provider
from ct_dicom_exporter.providers.hinacom import HinacomProvider, sanitize_dirname


def test_hinacom_provider_matching():
    url = "https://bjsyxpt.medicalimagecloud.com:10808/ExamShare/ViewImage/52080a06?v=0"
    provider = detect_provider(url)
    assert isinstance(provider, HinacomProvider)


def test_unknown_provider_raises():
    with pytest.raises(ValueError, match="Unsupported"):
        detect_provider("https://example.com/viewer")


def test_sanitize_dirname():
    assert sanitize_dirname("Med, iDose (3) ") == "Med_iDose_3"
    assert sanitize_dirname("1.25 Lung") == "1.25_Lung"


def test_cli_parser_download_and_info():
    parser = build_parser()
    args = parser.parse_args([
        "download",
        "https://bjsyxpt.medicalimagecloud.com:10808/ExamShare/ViewImage/abc?v=0",
        "-p", "123456",
        "-s", "203,204",
        "-c", "12",
    ])
    assert args.command == "download"
    assert args.password == "123456"
    assert args.series == "203,204"
    assert args.concurrency == 12
    assert args.j2k is False

    info_args = parser.parse_args(["info", "/tmp/dicoms", "--json"])
    assert info_args.command == "info"
    assert info_args.json is True
