from __future__ import annotations

from app.schemas import NormalizedMetadata, ScrapeReport
from app.services.export_service import (
    create_output_dir,
    mandatory_files_present,
    write_comments,
    write_metadata,
    write_report,
    write_summary_ready,
    write_transcript,
)
from app.utils import utc_now_iso


def test_output_folder_creation(tmp_path) -> None:
    output_dir = create_output_dir(tmp_path, "dQw4w9WgXcQ")

    assert output_dir.exists()
    assert output_dir.is_dir()


def test_summary_ready_generation_when_transcript_and_comments_unavailable(tmp_path) -> None:
    output_dir = create_output_dir(tmp_path, "dQw4w9WgXcQ")
    metadata = NormalizedMetadata(
        video_id="dQw4w9WgXcQ",
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        title="Example Video",
        channel="Example Channel",
        duration=123,
        description="A useful test video.",
        extractor_used="test",
        extraction_timestamp=utc_now_iso(),
    )

    write_metadata(metadata, output_dir)
    write_transcript([], output_dir)
    write_comments([], output_dir)
    summary_path = write_summary_ready(
        metadata=metadata,
        transcript_text="",
        comments=[],
        output_dir=output_dir,
    )
    report = ScrapeReport(
        job_id="dQw4w9WgXcQ",
        video_id="dQw4w9WgXcQ",
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        metadata_status="success",
        transcript_status="unavailable",
        comments_status="unavailable",
        thumbnail_status="unavailable",
        files_created=[
            "metadata.json",
            "transcript.txt",
            "transcript_segments.json",
            "comments.jsonl",
            "summary_ready.md",
            "scrape_report.json",
        ],
        started_at=utc_now_iso(),
        finished_at=utc_now_iso(),
    )
    write_report(report, output_dir)

    summary_text = summary_path.read_text(encoding="utf-8")

    assert mandatory_files_present(output_dir)
    assert "Example Video" in summary_text
    assert "_Transcript unavailable._" in summary_text
    assert "_Comments unavailable or skipped._" in summary_text
