"""Metadata extraction through yt-dlp."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.schemas import NormalizedMetadata
from app.utils import MetadataExtractionError, parse_youtube_url, utc_now_iso


@dataclass
class MetadataExtractionResult:
    metadata: NormalizedMetadata
    raw_info: dict[str, Any]


def extract_metadata(url: str) -> MetadataExtractionResult:
    """Extract YouTube metadata without downloading video or audio."""

    try:
        from yt_dlp import YoutubeDL
    except ImportError as exc:  # pragma: no cover - covered after dependency install
        raise MetadataExtractionError("yt-dlp is not installed.") from exc

    options = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "extract_flat": False,
    }

    try:
        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:  # noqa: BLE001 - external library raises broad errors
        raise MetadataExtractionError(f"yt-dlp metadata extraction failed: {exc}") from exc

    if not isinstance(info, dict):
        raise MetadataExtractionError("yt-dlp returned an unexpected metadata response.")

    if info.get("_type") == "playlist":
        raise MetadataExtractionError(
            "Playlist/channel extraction is planned for V2. "
            "Please provide a single video URL for V1."
        )

    metadata = normalize_metadata(info, url)
    return MetadataExtractionResult(metadata=metadata, raw_info=info)


def normalize_metadata(info: dict[str, Any], url: str) -> NormalizedMetadata:
    """Convert a yt-dlp info dict into the public metadata.json shape."""

    parsed = parse_youtube_url(url)
    video_id = info.get("id") or parsed.video_id

    return NormalizedMetadata(
        video_id=video_id,
        url=parsed.normalized_url,
        title=info.get("title"),
        channel=info.get("channel") or info.get("uploader"),
        channel_url=info.get("channel_url") or info.get("uploader_url"),
        uploader=info.get("uploader"),
        upload_date=info.get("upload_date"),
        duration=info.get("duration"),
        view_count=info.get("view_count"),
        like_count=info.get("like_count"),
        comment_count=info.get("comment_count"),
        description=info.get("description"),
        tags=list(info.get("tags") or []),
        categories=list(info.get("categories") or []),
        chapters=list(info.get("chapters") or []),
        thumbnails=list(info.get("thumbnails") or []),
        extractor_used="yt-dlp",
        extraction_timestamp=utc_now_iso(),
    )


def fallback_metadata(video_id: str, url: str) -> NormalizedMetadata:
    """Create minimal metadata when network extraction fails."""

    parsed = parse_youtube_url(url)
    return NormalizedMetadata(
        video_id=video_id,
        url=parsed.normalized_url,
        extractor_used="url_parser_fallback",
        extraction_timestamp=utc_now_iso(),
    )
