"""Thumbnail download support."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.schemas import ThumbnailStatus
from app.utils import ThumbnailUnavailableWarning


@dataclass
class ThumbnailExtractionResult:
    status: ThumbnailStatus
    path: Path | None = None
    warning: str | None = None


def download_thumbnail(metadata: dict[str, Any], output_dir: Path) -> ThumbnailExtractionResult:
    thumbnail = best_thumbnail(metadata.get("thumbnails") or [])
    if not thumbnail:
        return ThumbnailExtractionResult(
            status="unavailable",
            warning="No thumbnail metadata found.",
        )

    url = thumbnail.get("url")
    if not url:
        return ThumbnailExtractionResult(status="unavailable", warning="No thumbnail URL found.")

    try:
        import requests
    except ImportError as exc:  # pragma: no cover - covered after dependency install
        raise ThumbnailUnavailableWarning("requests is not installed.") from exc

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
    except Exception as exc:  # noqa: BLE001 - continue the run
        return ThumbnailExtractionResult(
            status="failed",
            warning=f"Thumbnail download failed: {exc}",
        )

    extension = extension_from_response(url, response.headers.get("content-type", ""))
    path = output_dir / f"thumbnail.{extension}"
    path.write_bytes(response.content)
    return ThumbnailExtractionResult(status="success", path=path)


def best_thumbnail(thumbnails: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not thumbnails:
        return None

    def score(item: dict[str, Any]) -> int:
        width = int(item.get("width") or 0)
        height = int(item.get("height") or 0)
        return width * height

    return sorted(thumbnails, key=score, reverse=True)[0]


def extension_from_response(url: str, content_type: str) -> str:
    lowered_type = content_type.lower()
    if "webp" in lowered_type:
        return "webp"
    if "png" in lowered_type:
        return "png"
    if "jpeg" in lowered_type or "jpg" in lowered_type:
        return "jpg"

    suffix = Path(urlparse(url).path).suffix.lower().lstrip(".")
    if suffix in {"jpg", "jpeg", "webp", "png"}:
        return "jpg" if suffix == "jpeg" else suffix
    return "jpg"
