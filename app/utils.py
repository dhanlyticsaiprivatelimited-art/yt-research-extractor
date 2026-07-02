"""Shared helpers and domain errors."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
SAFE_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


class InvalidYouTubeUrlError(ValueError):
    """Raised when the input is not a supported public single-video YouTube URL."""


class MetadataExtractionError(RuntimeError):
    """Raised when yt-dlp cannot extract metadata."""


class TranscriptUnavailableWarning(RuntimeError):
    """Raised internally when transcript data cannot be found."""


class CommentsUnavailableWarning(RuntimeError):
    """Raised internally when comments are disabled or unavailable."""


class ThumbnailUnavailableWarning(RuntimeError):
    """Raised internally when thumbnail download is unavailable."""


class ExtractionFailedError(RuntimeError):
    """Raised when a run cannot continue, while still pointing to its report."""

    def __init__(
        self,
        message: str,
        *,
        job_id: str | None = None,
        output_dir: Path | None = None,
        report_path: Path | None = None,
    ) -> None:
        super().__init__(message)
        self.job_id = job_id
        self.output_dir = output_dir
        self.report_path = report_path


@dataclass(frozen=True)
class YouTubeUrlInfo:
    """Normalized information for a supported YouTube video URL."""

    video_id: str
    normalized_url: str
    original_url: str
    source: str


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def parse_youtube_url(url: str) -> YouTubeUrlInfo:
    """Parse supported YouTube watch, short, and Shorts URLs."""

    if not url or not isinstance(url, str):
        raise InvalidYouTubeUrlError("Please provide a YouTube video URL.")

    parsed = urlparse(url.strip())
    if not parsed.scheme:
        parsed = urlparse(f"https://{url.strip()}")

    host = parsed.netloc.lower().removeprefix("www.")
    path_parts = [part for part in parsed.path.split("/") if part]
    query = parse_qs(parsed.query)

    video_id: str | None = None
    source = "unknown"

    if host in {"youtube.com", "m.youtube.com", "music.youtube.com"}:
        if parsed.path == "/watch":
            video_id = first_query_value(query, "v")
            source = "watch"
        elif path_parts and path_parts[0] == "shorts" and len(path_parts) >= 2:
            video_id = path_parts[1]
            source = "shorts"
        elif path_parts and path_parts[0] in {"playlist", "channel", "c", "user"}:
            raise InvalidYouTubeUrlError(
                "Playlist/channel extraction is planned for V2. "
                "Please provide a single video URL for V1."
            )
        elif path_parts and path_parts[0].startswith("@"):
            raise InvalidYouTubeUrlError(
                "Playlist/channel extraction is planned for V2. "
                "Please provide a single video URL for V1."
            )
    elif host == "youtu.be":
        if path_parts:
            video_id = path_parts[0]
            source = "short"
    else:
        raise InvalidYouTubeUrlError("Only public YouTube video URLs are supported.")

    if not video_id and "list" in query:
        raise InvalidYouTubeUrlError(
            "Playlist/channel extraction is planned for V2. "
            "Please provide a single video URL for V1."
        )

    if not video_id:
        raise InvalidYouTubeUrlError(
            "Could not find a YouTube video ID. Please provide a single video URL."
        )

    video_id = video_id.strip()
    if not VIDEO_ID_RE.match(video_id):
        raise InvalidYouTubeUrlError("The YouTube video ID is invalid.")

    return YouTubeUrlInfo(
        video_id=video_id,
        normalized_url=f"https://www.youtube.com/watch?v={video_id}",
        original_url=url,
        source=source,
    )


def first_query_value(query: dict[str, list[str]], key: str) -> str | None:
    values = query.get(key)
    if not values:
        return None
    return values[0]


def validate_job_id(job_id: str) -> str:
    if not SAFE_JOB_ID_RE.match(job_id):
        raise ValueError("Invalid job ID.")
    return job_id


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def seconds_to_hms(seconds: int | float | None) -> str:
    if seconds is None:
        return ""
    try:
        total = int(float(seconds))
    except (TypeError, ValueError):
        return ""
    hours, remainder = divmod(total, 3600)
    minutes, sec = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{sec:02d}"
    return f"{minutes}:{sec:02d}"
