"""Provider registry for supported Cloud PACS platforms."""

from __future__ import annotations

from ct_dicom_exporter.providers.base import BaseProvider
from ct_dicom_exporter.providers.hinacom import HinacomProvider

PROVIDERS: list[type[BaseProvider]] = [
    HinacomProvider,
]


def detect_provider(url: str) -> BaseProvider:
    for provider_cls in PROVIDERS:
        if provider_cls.matches(url):
            return provider_cls()
    raise ValueError(f"Unsupported Cloud PACS URL: {url}")
