"""Application orchestration for YouTube extraction jobs."""

from __future__ import annotations

import time
import uuid
from pathlib import Path

from app.config import settings
from app.extractors.youtube_comments import extract_comments
from app.extractors.youtube_metadata import extract_metadata, fallback_metadata
from app.extractors.youtube_thumbnail import download_thumbnail
from app.extractors.youtube_transcript import extract_transcript
from app.schemas import (
    CommentRecord,
    ExtractionResult,
    ExtractRequest,
    JobStatusResponse,
    NormalizedMetadata,
    ScrapeReport,
    TranscriptSegment,
)
from app.services.export_service import (
    add_created_file,
    create_output_dir,
    mandatory_files_present,
    write_comments,
    write_metadata,
    write_report,
    write_summary_ready,
    write_transcript,
)
from app.utils import (
    ExtractionFailedError,
    InvalidYouTubeUrlError,
    parse_youtube_url,
    read_json,
    utc_now_iso,
    validate_job_id,
)


def extract_youtube(request: ExtractRequest) -> ExtractionResult:
    """Run a resilient YouTube extraction and write all local artifacts."""

    started_at = utc_now_iso()
    started_timer = time.perf_counter()
    base_output_dir = Path(request.output_dir) if request.output_dir else settings.output_dir

    try:
        parsed = parse_youtube_url(request.url)
    except InvalidYouTubeUrlError as exc:
        return create_validation_failure_run(
            message=str(exc),
            url=request.url,
            base_output_dir=base_output_dir,
            started_at=started_at,
            started_timer=started_timer,
        )

    job_id = parsed.video_id
    output_dir = create_output_dir(base_output_dir, job_id)
    files_created: list[str] = []
    report = ScrapeReport(
        job_id=job_id,
        video_id=parsed.video_id,
        url=parsed.normalized_url,
        started_at=started_at,
    )

    if request.format != "all":
        report.warnings.append("Only format='all' is supported in V1. All files were written.")

    metadata, raw_info = run_metadata_step(parsed.normalized_url, parsed.video_id, report)
    add_created_file(files_created, write_metadata(metadata, output_dir), output_dir)

    transcript_segments: list[TranscriptSegment] = []
    if request.skip_transcript:
        report.transcript_status = "skipped"
        report.warnings.append("Transcript extraction skipped by request.")
    else:
        try:
            transcript_result = extract_transcript(
                video_id=parsed.video_id,
                raw_info=raw_info,
                lang=request.lang,
                prefer_auto_captions=request.prefer_auto_captions,
            )
            transcript_segments = transcript_result.segments
            report.transcript_status = transcript_result.status
            report.warnings.extend(transcript_result.warnings)
        except Exception as exc:  # noqa: BLE001 - never let transcript break the run
            report.transcript_status = "failed"
            report.errors.append(f"Transcript extraction failed: {exc}")

    transcript_path, transcript_segments_path, transcript_text = write_transcript(
        transcript_segments, output_dir
    )
    add_created_file(files_created, transcript_path, output_dir)
    add_created_file(files_created, transcript_segments_path, output_dir)

    comments: list[CommentRecord] = []
    if request.skip_comments:
        report.comments_status = "skipped"
        report.warnings.append("Comment extraction skipped by request.")
    else:
        try:
            comments_result = extract_comments(parsed.normalized_url, request.comments_limit)
            comments = comments_result.comments
            report.comments_status = comments_result.status
            report.warnings.extend(comments_result.warnings)
        except Exception as exc:  # noqa: BLE001 - never let comments break the run
            report.comments_status = "failed"
            report.errors.append(f"Comment extraction failed: {exc}")

    add_created_file(files_created, write_comments(comments, output_dir), output_dir)

    try:
        thumbnail_source = raw_info or metadata.model_dump(mode="json")
        thumbnail_result = download_thumbnail(thumbnail_source, output_dir)
        report.thumbnail_status = thumbnail_result.status
        if thumbnail_result.path:
            add_created_file(files_created, thumbnail_result.path, output_dir)
        if thumbnail_result.warning:
            report.warnings.append(thumbnail_result.warning)
    except Exception as exc:  # noqa: BLE001 - never let thumbnail break the run
        report.thumbnail_status = "failed"
        report.errors.append(f"Thumbnail extraction failed: {exc}")

    add_created_file(
        files_created,
        write_summary_ready(
            metadata=metadata,
            transcript_text=transcript_text,
            comments=comments,
            output_dir=output_dir,
        ),
        output_dir,
    )

    finish_report(report, files_created, output_dir, started_timer)
    report_path = write_report(report, output_dir)

    if not mandatory_files_present(output_dir):
        report.errors.append("One or more mandatory output files were not created.")
        finish_report(report, files_created, output_dir, started_timer)
        report_path = write_report(report, output_dir)

    return ExtractionResult(
        job_id=job_id,
        video_id=parsed.video_id,
        output_dir=output_dir,
        report_path=report_path,
        files_created=files_created,
        report=report,
    )


def run_metadata_step(
    normalized_url: str,
    video_id: str,
    report: ScrapeReport,
) -> tuple[NormalizedMetadata, dict]:
    try:
        result = extract_metadata(normalized_url)
        report.metadata_status = "success"
        return result.metadata, result.raw_info
    except Exception as exc:  # noqa: BLE001 - fallback keeps transcript/comments running
        report.metadata_status = "failed"
        report.errors.append(f"Metadata extraction failed: {exc}")
        report.warnings.append("Using URL parser fallback metadata.")
        return fallback_metadata(video_id, normalized_url), {}


def create_validation_failure_run(
    *,
    message: str,
    url: str,
    base_output_dir: Path,
    started_at: str,
    started_timer: float,
) -> ExtractionResult:
    job_id = f"failed_{uuid.uuid4().hex[:12]}"
    output_dir = create_output_dir(base_output_dir, job_id)
    files_created: list[str] = []

    metadata = {
        "video_id": None,
        "url": url,
        "title": None,
        "channel": None,
        "channel_url": None,
        "uploader": None,
        "upload_date": None,
        "duration": None,
        "view_count": None,
        "like_count": None,
        "comment_count": None,
        "description": None,
        "tags": [],
        "categories": [],
        "chapters": [],
        "thumbnails": [],
        "extractor_used": "none",
        "extraction_timestamp": utc_now_iso(),
    }

    add_created_file(files_created, write_metadata(metadata, output_dir), output_dir)
    transcript_path, transcript_segments_path, transcript_text = write_transcript([], output_dir)
    add_created_file(files_created, transcript_path, output_dir)
    add_created_file(files_created, transcript_segments_path, output_dir)
    add_created_file(files_created, write_comments([], output_dir), output_dir)
    add_created_file(
        files_created,
        write_summary_ready(
            metadata=metadata,
            transcript_text=transcript_text,
            comments=[],
            output_dir=output_dir,
        ),
        output_dir,
    )

    report = ScrapeReport(
        job_id=job_id,
        video_id=None,
        url=url,
        metadata_status="failed",
        transcript_status="skipped",
        comments_status="skipped",
        thumbnail_status="unavailable",
        errors=[message],
        started_at=started_at,
    )
    finish_report(report, files_created, output_dir, started_timer)
    report_path = write_report(report, output_dir)

    result = ExtractionResult(
        job_id=job_id,
        video_id=None,
        output_dir=output_dir,
        report_path=report_path,
        files_created=files_created,
        report=report,
    )
    raise ExtractionFailedError(
        message,
        job_id=result.job_id,
        output_dir=result.output_dir,
        report_path=result.report_path,
    )


def finish_report(
    report: ScrapeReport,
    files_created: list[str],
    output_dir: Path,
    started_timer: float,
) -> None:
    report.finished_at = utc_now_iso()
    report.duration_seconds = round(time.perf_counter() - started_timer, 3)
    report.files_created = list(files_created)
    scrape_report_path = output_dir / "scrape_report.json"
    add_created_file(report.files_created, scrape_report_path, output_dir)


def get_job_status(job_id: str, output_dir: Path | None = None) -> JobStatusResponse:
    safe_job_id = validate_job_id(job_id)
    base_output_dir = output_dir or settings.output_dir
    job_output_dir = base_output_dir / safe_job_id
    report_path = job_output_dir / "scrape_report.json"
    if not report_path.exists():
        raise FileNotFoundError(f"Job '{job_id}' was not found.")

    report = ScrapeReport.model_validate(read_json(report_path))
    return JobStatusResponse(job_id=safe_job_id, output_dir=job_output_dir, report=report)
