# Sample Output Structure

Each extraction creates one local job folder under `outputs/`.

```text
outputs/
└── dQw4w9WgXcQ/
    ├── metadata.json
    ├── transcript.txt
    ├── transcript_segments.json
    ├── comments.jsonl
    ├── thumbnail.jpg
    ├── summary_ready.md
    └── scrape_report.json
```

The thumbnail file may be `thumbnail.jpg`, `thumbnail.webp`, or `thumbnail.png`.
If a thumbnail cannot be downloaded, the rest of the job still completes and
the issue is recorded in `scrape_report.json`.

`transcript.txt`, `transcript_segments.json`, and `comments.jsonl` are still
created when transcripts or comments are unavailable. They will simply be empty,
and `summary_ready.md` will include a clear unavailable note.
