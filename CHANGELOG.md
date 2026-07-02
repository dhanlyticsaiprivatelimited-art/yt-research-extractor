# Changelog

All notable changes to this project will be documented here.

## [0.1.0] - 2026-07-02

### Added

- Local-first YouTube extraction for public single-video URLs.
- CLI command: `python -m app.cli extract --url "YOUTUBE_URL"`.
- FastAPI endpoints: `/health`, `/extract`, `/jobs/{job_id}`, and
  `/download/{job_id}`.
- Metadata extraction through `yt-dlp` without video or audio downloads.
- Transcript extraction from manual captions, auto captions, and
  `youtube-transcript-api` fallback.
- Comment extraction with `youtube-comment-downloader`.
- Thumbnail image download.
- AI-ready exports: `summary_ready.md`, `transcript.txt`,
  `transcript_segments.json`, `comments.jsonl`, `metadata.json`, and
  `scrape_report.json`.
- Resilient report-first behavior when transcripts, comments, thumbnails, or
  metadata are unavailable.
- Dockerfile for API deployment.
- Pytest and Ruff checks.
