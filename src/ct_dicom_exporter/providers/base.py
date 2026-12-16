"""Base provider interface for Cloud PACS DICOM exporters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SeriesInfo:
    series_number: str
    description: str
    modality: str
    slice_count: int
    raw_meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class StudySummary:
    study_date: str
    study_description: str
    accession_number: str
    modality: str
    series: list[SeriesInfo] = field(default_factory=list)


class BaseProvider(ABC):
    """Abstract interface for a Cloud PACS provider."""

    name: str = "base"

    @classmethod
    @abstractmethod
    def matches(cls, url: str) -> bool:
        """Return True if this provider handles the given share URL."""

    @abstractmethod
    async def list_study(self, share_url: str, password: str | None = None) -> StudySummary:
        """Authenticate with the share URL and return study & series metadata."""

    @abstractmethod
    async def download_study(
        self,
        share_url: str,
        output_dir: Path,
        password: str | None = None,
        series_filter: set[str] | None = None,
        raw_pixels: bool = True,
        concurrency: int = 10,
    ) -> dict[str, Any]:
        """Download selected (or all) series as standard .dcm files."""
