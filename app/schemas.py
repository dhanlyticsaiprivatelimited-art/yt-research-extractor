"""Pydantic schemas for API, output files, and reports."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

MetadataStatus = Literal["success", "failed"]
TranscriptStatus = Literal[
    "success_manual",
    "success_auto",
    "success_youtube_transcript_api",
    "unavailable",
    "failed",
    "skipped",
]
CommentsStatus = Literal["success", "disabled", "unavailable", "failed", "skipped"]
ThumbnailStatus = Literal["success", "unavailable", "failed"]


class ExtractRequest(BaseModel):
    url: str
    comments_limit: int = Field(default=300, ge=0, le=5000)
    skip_comments: bool = False
    skip_transcript: bool = False
    prefer_auto_captions: bool = False
    lang: str = "en"
    output_dir: str | None = None
    format: str = "all"


class NormalizedMetadata(BaseModel):
    video_id: str
    url: str
    title: str | None = None
    channel: str | None = None
    channel_url: str | None = None
    uploader: str | None = None
    upload_date: str | None = None
    duration: int | float | None = None
    view_count: int | None = None
    like_count: int | None = None
    comment_count: int | None = None
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    chapters: list[dict[str, Any]] = Field(default_factory=list)
    thumbnails: list[dict[str, Any]] = Field(default_factory=list)
    extractor_used: str
    extraction_timestamp: str


class TranscriptSegment(BaseModel):
    text: str
    start: float = 0.0
    duration: float = 0.0
    source: Literal["manual", "auto", "youtube_transcript_api", "yt_dlp"]


class CommentRecord(BaseModel):
    cid: str | None = None
    text: str
    author: str | None = None
    time: str | None = None
    votes: str | int | None = None
    reply: bool = False
    parent: str | None = None


class ScrapeReport(BaseModel):
    job_id: str
    video_id: str | None = None
    url: str
    metadata_status: MetadataStatus = "failed"
    transcript_status: TranscriptStatus = "unavailable"
    comments_status: CommentsStatus = "unavailable"
    thumbnail_status: ThumbnailStatus = "unavailable"
    files_created: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    started_at: str
    finished_at: str | None = None
    duration_seconds: float = 0.0


class ExtractionResult(BaseModel):
    job_id: str
    video_id: str | None = None
    output_dir: Path
    report_path: Path
    files_created: list[str]
    report: ScrapeReport


class JobStatusResponse(BaseModel):
    job_id: str
    output_dir: Path
    report: ScrapeReport
