# Launch Plan

`yt-research-extractor` is useful because it turns one public YouTube URL into
clean research files for AI workflows: metadata, transcripts, comments,
thumbnail, and a single `summary_ready.md`.

## Positioning

Free, local-first YouTube extractor for AI research, creator research, video
summarization, transcript extraction, comment analysis, and structured exports.

## Who It Helps

- AI builders who need clean inputs for summarization and RAG.
- Creators researching hooks, audience pain points, comments, and competitors.
- Researchers collecting transcripts and metadata from public videos.
- Open-source users who want a local tool with no paid API keys.

## Star-Worthy Hooks

- No paid API key required.
- Does not download video or audio by default.
- Always writes a `scrape_report.json`.
- Keeps going when transcripts, comments, or thumbnails fail.
- Outputs a ready-to-paste `summary_ready.md` file.

## First Launch Checklist

- Publish `v0.1.0` on GitHub.
- Pin a short demo command near the top of the README.
- Add the live smoke test result to a launch post.
- Share on LinkedIn, X, Reddit, and relevant AI builder communities.
- Ask for stars only after showing the exact problem solved.

## Suggested Launch Post

I built `yt-research-extractor`, a free local-first YouTube extractor for AI
research workflows.

Paste a public YouTube URL and it saves:

- metadata
- transcript text and segments
- comments as JSONL
- thumbnail
- `summary_ready.md` for AI tools
- `scrape_report.json` so failures are never silent

No paid API key. No video or audio download by default. Public YouTube videos
only.

GitHub: https://github.com/dhanlyticsaiprivatelimited-art/yt-research-extractor

If you do creator research, video summarization, comment analysis, or AI content
workflows, I would love feedback.

## v0.2.0 Idea

Batch extraction from `urls.txt`:

```bash
python -m app.cli batch --input urls.txt --comments-limit 100
```

This should create one folder per video plus a `batch_report.json`.
