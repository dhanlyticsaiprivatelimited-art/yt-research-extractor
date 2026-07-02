"""File export helpers for extraction jobs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from app.schemas import CommentRecord, NormalizedMetadata, ScrapeReport, TranscriptSegment
from app.utils import clean_text, ensure_dir, seconds_to_hms, write_json

MANDATORY_TEXT_FILES = [
    "metadata.json",
    "transcript.txt",
    "transcript_segments.json",
    "comments.jsonl",
    "summary_ready.md",
    "scrape_report.json",
]


def create_output_dir(base_output_dir: Path, job_id: str) -> Path:
    return ensure_dir(base_output_dir / job_id)


def write_metadata(metadata: NormalizedMetadata | dict[str, Any], output_dir: Path) -> Path:
    path = output_dir / "metadata.json"
    write_json(path, to_plain_data(metadata))
    return path


def write_transcript(segments: list[TranscriptSegment], output_dir: Path) -> tuple[Path, Path, str]:
    segments_path = output_dir / "transcript_segments.json"
    transcript_path = output_dir / "transcript.txt"

    segment_data = [to_plain_data(segment) for segment in segments]
    write_json(segments_path, segment_data)

    transcript_text = "\n".join(segment.text for segment in segments).strip()
    transcript_path.write_text(
        transcript_text + ("\n" if transcript_text else ""),
        encoding="utf-8",
    )
    return transcript_path, segments_path, transcript_text


def write_comments(comments: list[CommentRecord], output_dir: Path) -> Path:
    path = output_dir / "comments.jsonl"
    with path.open("w", encoding="utf-8") as file:
        for comment in comments:
            file.write(json.dumps(to_plain_data(comment), ensure_ascii=False) + "\n")
    return path


def write_summary_ready(
    *,
    metadata: NormalizedMetadata | dict[str, Any],
    transcript_text: str,
    comments: list[CommentRecord],
    output_dir: Path,
) -> Path:
    metadata_data = to_plain_data(metadata)
    sample_comments = comments[:25]

    lines = [
        "# Video Research Extract",
        "",
        "## Metadata",
        "",
        f"Title: {metadata_data.get('title') or ''}",
        f"Channel: {metadata_data.get('channel') or metadata_data.get('uploader') or ''}",
        f"URL: {metadata_data.get('url') or ''}",
        f"Upload Date: {metadata_data.get('upload_date') or ''}",
        f"Duration: {seconds_to_hms(metadata_data.get('duration'))}",
        "",
        "## Description",
        "",
        metadata_data.get("description") or "",
        "",
        "## Transcript",
        "",
        transcript_text or "_Transcript unavailable._",
        "",
        "## Top Comments / Comments Sample",
        "",
    ]

    if sample_comments:
        for comment in sample_comments:
            author = comment.author or "Unknown"
            text = clean_text(comment.text)
            lines.append(f"- {author}: {text}")
    else:
        lines.append("_Comments unavailable or skipped._")

    lines.extend(
        [
            "",
            "## Notes for AI",
            "",
            "Use this file for summarization, content research, hook extraction, "
            "sentiment analysis, and audience pain point analysis.",
            "",
        ]
    )

    path = output_dir / "summary_ready.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_report(report: ScrapeReport, output_dir: Path) -> Path:
    path = output_dir / "scrape_report.json"
    write_json(path, to_plain_data(report))
    return path


def mandatory_files_present(output_dir: Path) -> bool:
    return all((output_dir / file_name).exists() for file_name in MANDATORY_TEXT_FILES)


def to_plain_data(value: Any) -> Any:
    if isinstance(value, BaseModel):
        if hasattr(value, "model_dump"):
            return value.model_dump(mode="json")
        return value.dict()
    if isinstance(value, Path):
        return str(value)
    return value


def add_created_file(files_created: list[str], path: Path, output_dir: Path) -> None:
    name = path.relative_to(output_dir).as_posix()
    if name not in files_created:
        files_created.append(name)
