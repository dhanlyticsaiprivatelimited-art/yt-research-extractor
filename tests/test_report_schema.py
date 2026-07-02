from __future__ import annotations

from app.schemas import ExtractRequest, ScrapeReport
from app.services.export_service import to_plain_data, write_report
from app.services.youtube_service import extract_youtube
from app.utils import ExtractionFailedError, read_json, utc_now_iso


def test_scrape_report_json_schema(tmp_path) -> None:
    report = ScrapeReport(
        job_id="dQw4w9WgXcQ",
        video_id="dQw4w9WgXcQ",
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        metadata_status="success",
        transcript_status="success_manual",
        comments_status="success",
        thumbnail_status="success",
        files_created=[
            "metadata.json",
            "transcript.txt",
            "transcript_segments.json",
            "comments.jsonl",
            "thumbnail.jpg",
            "summary_ready.md",
            "scrape_report.json",
        ],
        warnings=[],
        errors=[],
        started_at=utc_now_iso(),
        finished_at=utc_now_iso(),
        duration_seconds=1.23,
    )

    assert set(to_plain_data(report)) == {
        "job_id",
        "video_id",
        "url",
        "metadata_status",
        "transcript_status",
        "comments_status",
        "thumbnail_status",
        "files_created",
        "warnings",
        "errors",
        "started_at",
        "finished_at",
        "duration_seconds",
    }

    path = write_report(report, tmp_path)
    saved = read_json(path)

    assert saved["metadata_status"] == "success"
    assert saved["transcript_status"] == "success_manual"
    assert saved["comments_status"] == "success"
    assert saved["thumbnail_status"] == "success"


def test_invalid_url_still_creates_scrape_report(tmp_path) -> None:
    request = ExtractRequest(url="https://example.com/video", output_dir=str(tmp_path))

    try:
        extract_youtube(request)
    except ExtractionFailedError as exc:
        assert exc.report_path is not None
        report = read_json(exc.report_path)
    else:
        raise AssertionError("Invalid URL should raise ExtractionFailedError.")

    assert report["metadata_status"] == "failed"
    assert report["transcript_status"] == "skipped"
    assert report["comments_status"] == "skipped"
    assert "Only public YouTube video URLs are supported." in report["errors"]
