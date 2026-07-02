# yt-research-extractor

Free, local-first YouTube extractor for AI research, creator research, video
summarization, transcript extraction, comment analysis, and structured exports.

`yt-research-extractor` takes a public YouTube video URL and saves clean,
AI-ready research files on your machine: metadata, transcript/caption text,
transcript segments, comments, thumbnail image, a markdown research brief, and a
run report.

```bash
python -m app.cli extract --url "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --comments-limit 300
```

The main output is `summary_ready.md`, a clean research file you can use for
summarization, content research, hook extraction, sentiment analysis, and
audience pain point analysis.

## Why Star This Project

- No paid API keys.
- No video or audio download by default.
- Public YouTube videos only, with clear responsible-use boundaries.
- Works as both a CLI and FastAPI app.
- Creates structured files that are ready for AI workflows.
- Never silently fails: every run writes `scrape_report.json`.

## What It Does

- Extracts metadata from public YouTube video URLs with `yt-dlp`.
- Extracts manual captions first, auto captions second, and falls back to
  `youtube-transcript-api`.
- Extracts comments with `youtube-comment-downloader`.
- Downloads only the thumbnail image.
- Writes local files under `outputs/<video_id>/`.
- Always creates `scrape_report.json`, including warnings and errors.
- Keeps going when transcripts, comments, or thumbnails are unavailable.

## What It Does Not Do

- It does not download video or audio by default.
- It does not support Instagram or other platforms.
- It does not bypass login, DRM, paywalls, private videos, member-only videos,
  or access restrictions.
- It does not extract full playlists or channels in V1.
- It does not include a frontend in V1.

## Free And Local-First

This project runs locally and does not require paid API keys. Output files are
saved to your machine so you can use them with local scripts, notebooks, LLM
tools, research workflows, or content analysis pipelines.

## Installation

```bash
git clone https://github.com/dhanlyticsaiprivatelimited-art/yt-research-extractor.git
cd yt-research-extractor
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## CLI Usage

```bash
python -m app.cli extract --url "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --comments-limit 300
```

Useful flags:

```bash
python -m app.cli extract \
  --url "https://youtu.be/dQw4w9WgXcQ" \
  --output-dir outputs \
  --comments-limit 100 \
  --lang en \
  --prefer-auto-captions
```

Skip slower or unavailable extractors:

```bash
python -m app.cli extract --url "YOUTUBE_URL" --skip-comments
python -m app.cli extract --url "YOUTUBE_URL" --skip-transcript
```

## API Usage

Start the API:

```bash
uvicorn app.main:app --reload
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Run extraction:

```bash
curl -X POST http://127.0.0.1:8000/extract \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "comments_limit": 300,
    "skip_comments": false,
    "skip_transcript": false,
    "lang": "en"
  }'
```

Check a job:

```bash
curl http://127.0.0.1:8000/jobs/dQw4w9WgXcQ
```

Download a job as a zip:

```bash
curl -L -o dQw4w9WgXcQ.zip http://127.0.0.1:8000/download/dQw4w9WgXcQ
```

## Docker Usage

```bash
docker build -t yt-research-extractor .
docker run --rm -p 8000:8000 -v "$PWD/outputs:/app/outputs" yt-research-extractor
```

The container runs:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Output Files

Every successful run creates:

```text
outputs/<video_id>/
├── metadata.json
├── transcript.txt
├── transcript_segments.json
├── comments.jsonl
├── thumbnail.jpg or thumbnail.webp
├── summary_ready.md
└── scrape_report.json
```

`metadata.json` includes title, channel, URL, upload date, duration, counts when
available, description, tags, categories, chapters, thumbnail metadata, extractor
name, and extraction timestamp.

`transcript_segments.json` contains normalized transcript segments:

```json
[
  {
    "text": "Example caption text",
    "start": 0.0,
    "duration": 4.2,
    "source": "manual"
  }
]
```

`comments.jsonl` stores one JSON comment per line:

```json
{"cid":"...","text":"...","author":"...","time":"...","votes":"...","reply":false,"parent":null}
```

`summary_ready.md` is the easiest file to paste into AI tools. It contains
metadata, description, transcript text, comment samples, and suggested research
uses.

`scrape_report.json` records the outcome of every extractor:

```json
{
  "job_id": "dQw4w9WgXcQ",
  "video_id": "dQw4w9WgXcQ",
  "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "metadata_status": "success",
  "transcript_status": "success_manual",
  "comments_status": "success",
  "thumbnail_status": "success",
  "files_created": [],
  "warnings": [],
  "errors": [],
  "started_at": "2026-01-01T00:00:00+00:00",
  "finished_at": "2026-01-01T00:00:01+00:00",
  "duration_seconds": 1.0
}
```

## Supported URLs

- `https://www.youtube.com/watch?v=...`
- `https://youtu.be/...`
- `https://www.youtube.com/shorts/...`
- Video URLs with extra query parameters

V1 does not extract playlists or channels. For playlist or channel URLs, the app
returns:

```text
Playlist/channel extraction is planned for V2. Please provide a single video URL for V1.
```

## Responsible Use

This tool is for public YouTube videos and research workflows. It does not
bypass login, DRM, paywalls, private videos, or access restrictions. YouTube may
change behavior, so extraction tools may need updates.

Use the output responsibly and respect YouTube's terms, creator rights, privacy,
and applicable law.

## Troubleshooting

If metadata fails, update `yt-dlp`:

```bash
pip install -U yt-dlp
```

If transcripts are empty, the video may not have captions, captions may not be
available for your selected language, or YouTube may be blocking caption access.
Try:

```bash
python -m app.cli extract --url "YOUTUBE_URL" --lang en --prefer-auto-captions
```

If comments are empty, comments may be disabled, unavailable, or temporarily
blocked. The app still writes `comments.jsonl` and records the reason in
`scrape_report.json`.

If a thumbnail is missing, check `scrape_report.json`. The rest of the output
should still be usable.

## Development

Run tests:

```bash
pytest
```

Run linting:

```bash
ruff check .
```

## Roadmap

- V2 playlist extraction.
- V2 channel extraction.
- Optional SQLite job index.
- Richer comment sorting and reply controls.
- Batch URL extraction.
- Export presets for specific research workflows.
