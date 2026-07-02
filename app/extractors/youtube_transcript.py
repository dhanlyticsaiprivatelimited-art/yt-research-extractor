"""Transcript and caption extraction."""

from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any

from app.schemas import TranscriptSegment, TranscriptStatus
from app.utils import TranscriptUnavailableWarning, clean_text


@dataclass
class TranscriptExtractionResult:
    segments: list[TranscriptSegment] = field(default_factory=list)
    status: TranscriptStatus = "unavailable"
    warnings: list[str] = field(default_factory=list)


def extract_transcript(
    *,
    video_id: str,
    raw_info: dict[str, Any] | None,
    lang: str = "en",
    prefer_auto_captions: bool = False,
) -> TranscriptExtractionResult:
    """Try manual yt-dlp captions, auto yt-dlp captions, then youtube-transcript-api."""

    raw_info = raw_info or {}
    warnings: list[str] = []

    caption_order = ["auto", "manual"] if prefer_auto_captions else ["manual", "auto"]
    for caption_kind in caption_order:
        tracks = raw_info.get("automatic_captions" if caption_kind == "auto" else "subtitles") or {}
        try:
            segments = fetch_yt_dlp_caption_segments(
                tracks=tracks,
                lang=lang,
                source="auto" if caption_kind == "auto" else "manual",
            )
        except TranscriptUnavailableWarning as exc:
            warnings.append(str(exc))
            continue
        except Exception as exc:  # noqa: BLE001 - keep other extractors alive
            warnings.append(f"yt-dlp {caption_kind} captions failed: {exc}")
            continue

        if segments:
            return TranscriptExtractionResult(
                segments=segments,
                status="success_auto" if caption_kind == "auto" else "success_manual",
                warnings=warnings,
            )

    try:
        segments = fetch_youtube_transcript_api_segments(video_id=video_id, lang=lang)
    except TranscriptUnavailableWarning as exc:
        warnings.append(str(exc))
        return TranscriptExtractionResult(segments=[], status="unavailable", warnings=warnings)
    except Exception as exc:  # noqa: BLE001 - external library can raise many types
        warnings.append(f"youtube-transcript-api failed: {exc}")
        return TranscriptExtractionResult(segments=[], status="failed", warnings=warnings)

    if not segments:
        warnings.append("Transcript unavailable.")
        return TranscriptExtractionResult(segments=[], status="unavailable", warnings=warnings)

    return TranscriptExtractionResult(
        segments=segments,
        status="success_youtube_transcript_api",
        warnings=warnings,
    )


def fetch_yt_dlp_caption_segments(
    *, tracks: dict[str, list[dict[str, Any]]], lang: str, source: str
) -> list[TranscriptSegment]:
    track = select_caption_track(tracks, lang)
    if not track:
        raise TranscriptUnavailableWarning(f"No {source} captions found for language '{lang}'.")

    url = track.get("url")
    if not url:
        raise TranscriptUnavailableWarning(f"No downloadable {source} caption URL found.")

    try:
        import requests
    except ImportError as exc:  # pragma: no cover - covered after dependency install
        raise TranscriptUnavailableWarning("requests is not installed.") from exc

    response = requests.get(url, timeout=20)
    response.raise_for_status()
    body = response.text
    ext = str(track.get("ext") or "").lower()

    if ext == "json3" or body.lstrip().startswith("{"):
        return parse_json3_caption(body, source=source)
    if ext in {"vtt", "srt"} or "-->" in body:
        return parse_timed_text_caption(body, source=source)
    if ext in {"srv1", "srv2", "srv3", "ttml"} or body.lstrip().startswith("<"):
        return parse_xml_caption(body, source=source)

    raise TranscriptUnavailableWarning(f"Unsupported {source} caption format '{ext}'.")


def select_caption_track(
    tracks: dict[str, list[dict[str, Any]]], lang: str
) -> dict[str, Any] | None:
    if not tracks:
        return None

    language_keys = [lang, lang.split("-")[0], "en"]
    for key in language_keys:
        if key in tracks and tracks[key]:
            return best_caption_format(tracks[key])

    for key, candidates in tracks.items():
        if key.startswith(f"{lang}-") and candidates:
            return best_caption_format(candidates)

    for candidates in tracks.values():
        if candidates:
            return best_caption_format(candidates)

    return None


def best_caption_format(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    preference = {"json3": 0, "vtt": 1, "srv3": 2, "ttml": 3, "srv2": 4, "srv1": 5, "srt": 6}
    return sorted(
        candidates,
        key=lambda item: preference.get(str(item.get("ext", "")).lower(), 99),
    )[0]


def parse_json3_caption(body: str, *, source: str) -> list[TranscriptSegment]:
    data = json.loads(body)
    segments: list[TranscriptSegment] = []

    for event in data.get("events", []):
        text = clean_text(
            html.unescape("".join(part.get("utf8", "") for part in event.get("segs", [])))
        )
        if not text:
            continue
        segments.append(
            TranscriptSegment(
                text=text,
                start=float(event.get("tStartMs", 0)) / 1000,
                duration=float(event.get("dDurationMs", 0)) / 1000,
                source=source,
            )
        )

    return segments


def parse_timed_text_caption(body: str, *, source: str) -> list[TranscriptSegment]:
    lines = [line.strip("\ufeff") for line in body.splitlines()]
    segments: list[TranscriptSegment] = []
    index = 0

    while index < len(lines):
        line = lines[index].strip()
        if not line or line.upper().startswith("WEBVTT") or line.startswith("Kind:"):
            index += 1
            continue

        if "-->" not in line:
            index += 1
            continue

        start_text, end_text = [part.strip() for part in line.split("-->", 1)]
        end_text = end_text.split(" ", 1)[0]
        start = parse_timestamp(start_text)
        end = parse_timestamp(end_text)
        index += 1

        text_lines: list[str] = []
        while index < len(lines) and lines[index].strip():
            text_lines.append(remove_caption_markup(lines[index].strip()))
            index += 1

        text = clean_text(html.unescape(" ".join(text_lines)))
        if text:
            segments.append(
                TranscriptSegment(
                    text=text,
                    start=start,
                    duration=max(end - start, 0.0),
                    source=source,
                )
            )

    return segments


def parse_xml_caption(body: str, *, source: str) -> list[TranscriptSegment]:
    root = ET.fromstring(body)
    segments: list[TranscriptSegment] = []

    for node in root.iter():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag not in {"text", "p"}:
            continue

        text = clean_text(html.unescape("".join(node.itertext())))
        if not text:
            continue

        start = parse_float(node.attrib.get("start")) or parse_ttml_time(node.attrib.get("begin"))
        duration = parse_float(node.attrib.get("dur"))
        if duration is None:
            end = parse_ttml_time(node.attrib.get("end"))
            duration = max(end - start, 0.0) if end else 0.0

        segments.append(
            TranscriptSegment(text=text, start=start, duration=duration or 0.0, source=source)
        )

    return segments


def fetch_youtube_transcript_api_segments(*, video_id: str, lang: str) -> list[TranscriptSegment]:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError as exc:  # pragma: no cover - covered after dependency install
        raise TranscriptUnavailableWarning("youtube-transcript-api is not installed.") from exc

    errors: list[str] = []

    try:
        api = YouTubeTranscriptApi()
        if hasattr(api, "fetch"):
            fetched = api.fetch(video_id, languages=[lang])
            return normalize_transcript_api_items(fetched)
    except Exception as exc:  # noqa: BLE001 - try compatibility fallbacks below
        errors.append(str(exc))

    try:
        get_transcript = YouTubeTranscriptApi.get_transcript
        fetched = get_transcript(video_id, languages=[lang])
        return normalize_transcript_api_items(fetched)
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        transcript = transcript_list.find_manually_created_transcript([lang])
        return normalize_transcript_api_items(transcript.fetch())
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        transcript = transcript_list.find_generated_transcript([lang])
        return normalize_transcript_api_items(transcript.fetch())
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))

    detail = "; ".join(error for error in errors if error) or "No transcript found."
    raise TranscriptUnavailableWarning(f"youtube-transcript-api transcript unavailable: {detail}")


def normalize_transcript_api_items(items: Any) -> list[TranscriptSegment]:
    segments: list[TranscriptSegment] = []
    for item in items:
        text = clean_text(html.unescape(str(get_item_value(item, "text", ""))))
        if not text:
            continue
        start = float(get_item_value(item, "start", 0.0) or 0.0)
        duration = float(get_item_value(item, "duration", 0.0) or 0.0)
        segments.append(
            TranscriptSegment(
                text=text,
                start=start,
                duration=duration,
                source="youtube_transcript_api",
            )
        )
    return segments


def get_item_value(item: Any, key: str, default: Any = None) -> Any:
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def parse_timestamp(value: str) -> float:
    value = value.replace(",", ".")
    parts = value.split(":")
    seconds = 0.0
    for part in parts:
        seconds = seconds * 60 + float(part)
    return seconds


def parse_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def parse_ttml_time(value: str | None) -> float:
    if not value:
        return 0.0
    if value.endswith("s"):
        return parse_float(value[:-1]) or 0.0
    try:
        return parse_timestamp(value)
    except ValueError:
        return 0.0


def remove_caption_markup(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\{\\.*?\}", "", text)
