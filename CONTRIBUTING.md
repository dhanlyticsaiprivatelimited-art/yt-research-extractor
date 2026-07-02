# Contributing

Thanks for considering a contribution to `yt-research-extractor`.

The project goal is simple: make public YouTube research extraction local-first,
clear, resilient, and useful for AI workflows.

## Development Setup

```bash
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

## Checks

Run these before opening a pull request:

```bash
pytest
ruff check .
```

## Contribution Guidelines

- Keep V1 behavior focused on public single-video YouTube URLs.
- Do not add bypasses for login, private videos, paywalls, DRM, member-only
  content, or other access restrictions.
- Do not download video or audio by default.
- Keep extractors independent so one failure does not break the whole run.
- Always preserve `scrape_report.json` behavior.
- Prefer small, beginner-readable modules over large clever abstractions.

## Good First Issues

- Improve transcript format parsing.
- Add more tests around failure reports.
- Add batch extraction from a text file of URLs.
- Improve docs for real-world research workflows.
- Add examples for using `summary_ready.md` with AI tools.
