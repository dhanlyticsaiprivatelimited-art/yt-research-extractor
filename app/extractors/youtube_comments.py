"""Comment extraction through youtube-comment-downloader."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import islice
from typing import Any

from app.schemas import CommentRecord, CommentsStatus
from app.utils import CommentsUnavailableWarning, clean_text


@dataclass
class CommentsExtractionResult:
    comments: list[CommentRecord] = field(default_factory=list)
    status: CommentsStatus = "unavailable"
    warnings: list[str] = field(default_factory=list)


def extract_comments(url: str, comments_limit: int = 300) -> CommentsExtractionResult:
    if comments_limit <= 0:
        return CommentsExtractionResult(comments=[], status="success")

    try:
        from youtube_comment_downloader import SORT_BY_POPULAR, YoutubeCommentDownloader
    except ImportError as exc:  # pragma: no cover - covered after dependency install
        raise CommentsUnavailableWarning("youtube-comment-downloader is not installed.") from exc

    try:
        downloader = YoutubeCommentDownloader()
        raw_comments = downloader.get_comments_from_url(url, sort_by=SORT_BY_POPULAR)
        comments = [
            normalize_comment(comment)
            for comment in islice(raw_comments, comments_limit)
            if clean_text(str(comment.get("text", "")))
        ]
    except Exception as exc:  # noqa: BLE001 - external library raises broad errors
        message = str(exc)
        lowered = message.lower()
        if "disabled" in lowered or "turned off" in lowered:
            return CommentsExtractionResult(
                comments=[],
                status="disabled",
                warnings=[f"Comments disabled: {message}"],
            )
        return CommentsExtractionResult(
            comments=[],
            status="failed",
            warnings=[f"Comment extraction failed: {message}"],
        )

    if not comments:
        return CommentsExtractionResult(
            comments=[],
            status="unavailable",
            warnings=["No comments were returned. Comments may be unavailable."],
        )

    return CommentsExtractionResult(comments=comments, status="success")


def normalize_comment(comment: dict[str, Any]) -> CommentRecord:
    parent = comment.get("parent") or comment.get("parent_id")
    is_reply = bool(comment.get("reply") or parent)
    return CommentRecord(
        cid=string_or_none(comment.get("cid") or comment.get("id")),
        text=clean_text(str(comment.get("text", ""))),
        author=string_or_none(comment.get("author")),
        time=string_or_none(comment.get("time")),
        votes=comment.get("votes"),
        reply=is_reply,
        parent=string_or_none(parent),
    )


def string_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
