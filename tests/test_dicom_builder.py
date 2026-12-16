"""Unit tests for DICOM Part-10 assembly and directory inspection."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pydicom

from ct_dicom_exporter.dicom_builder import (
    inspect_dicom_dir,
    parse_dicom_value,
    sanitize_latin1,
    write_dicom_file,
    x_image_frame_to_tags,
)


def test_sanitize_latin1_replaces_non_latin1():
    assert sanitize_latin1("CT Chest 0.67mm") == "CT Chest 0.67mm"
    sanitized = sanitize_latin1("患者CT")
    sanitized.encode("latin-1")  # must not raise


def test_parse_dicom_value_types():
    assert parse_dicom_value("512", "US") == 512
    assert parse_dicom_value("0.67", "DS") == 0.67
    assert parse_dicom_value("0.77\\0.77", "DS") == [0.77, 0.77]
    assert parse_dicom_value("", "LO") == ""


def test_x_image_frame_fallback_and_write_inspect(tmp_path: Path):
    frame_meta = {
        "rows": 32,
        "columns": 32,
        "bitsAllocated": 16,
        "bitsStored": 16,
        "highBit": 15,
        "signed": False,
        "intercept": -1024,
        "slope": 1,
        "pixelSpacing": [0.75, 0.75],
        "sliceThickness": 1.0,
        "windowWidth": 1500,
        "windowCenter": -600,
    }

    for idx in range(3):
        info = {
            "studyId": "1.2.840.10008.999",
            "imageId": f"1.2.840.10008.999.{idx + 1}",
            "instanceNumber": idx + 1,
            "imagePosition": [-100.0, -50.0, -500.0 + idx * 1.0],
            "rowCosines": [1, 0, 0],
            "columnCosines": [0, 1, 0],
        }
        tags = x_image_frame_to_tags(json.dumps(frame_meta), info)
        tags.append({"tag": "0008,0060", "value": "CT"})
        tags.append({"tag": "0020,0011", "value": "203"})
        tags.append({"tag": "0008,103E", "value": "Lung"})

        pixels = np.full((32, 32), 1024 + idx * 10, dtype=np.uint16).tobytes()
        out_dcm = tmp_path / f"slice_{idx + 1:04d}.dcm"
        write_dicom_file(tags, pixels, out_dcm)

        ds = pydicom.dcmread(out_dcm)
        assert ds.Rows == 32
        assert ds.Columns == 32
        assert ds.pixel_array.shape == (32, 32)
        assert int(ds.pixel_array[0, 0]) == 1024 + idx * 10

    summary = inspect_dicom_dir(tmp_path)
    assert summary["slice_count"] == 3
    assert summary["modality"] == "CT"
    assert summary["pixel_spacing_mm"] == [0.75, 0.75]
    assert summary["z_step_mm"] == 1.0
    assert summary["z_coverage_mm"] == 2.0
