"""Command-line interface for yt-research-extractor."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from app.schemas import ExtractRequest
from app.services.youtube_service import extract_youtube
from app.utils import ExtractionFailedError

app = typer.Typer(
    name="yt-research-extractor",
    help="Free, local-first extractor for public YouTube video research.",
    no_args_is_help=True,
)


@app.callback()
def main() -> None:
    """Free, local-first extractor for public YouTube video research."""


@app.command()
def extract(
    url: Annotated[str, typer.Option("--url", help="Public YouTube video URL.")],
    output_dir: Annotated[
        Path,
        typer.Option("--output-dir", help="Directory where output job folders are saved."),
    ] = Path("outputs"),
    comments_limit: Annotated[
        int,
        typer.Option("--comments-limit", min=0, help="Maximum number of comments to save."),
    ] = 300,
    skip_comments: Annotated[
        bool,
        typer.Option("--skip-comments", help="Skip comment extraction."),
    ] = False,
    skip_transcript: Annotated[
        bool,
        typer.Option("--skip-transcript", help="Skip transcript extraction."),
    ] = False,
    prefer_auto_captions: Annotated[
        bool,
        typer.Option("--prefer-auto-captions", help="Try auto captions before manual captions."),
    ] = False,
    lang: Annotated[str, typer.Option("--lang", help="Preferred transcript language.")] = "en",
    output_format: Annotated[
        str,
        typer.Option("--format", help="Output format. V1 supports 'all'."),
    ] = "all",
) -> None:
    """Extract metadata, transcript, comments, thumbnail, and AI-ready exports."""

    request = ExtractRequest(
        url=url,
        output_dir=str(output_dir),
        comments_limit=comments_limit,
        skip_comments=skip_comments,
        skip_transcript=skip_transcript,
        prefer_auto_captions=prefer_auto_captions,
        lang=lang,
        format=output_format,
    )

    try:
        result = extract_youtube(request)
    except ExtractionFailedError as exc:
        typer.secho(f"Extraction failed: {exc}", fg=typer.colors.RED)
        if exc.report_path:
            typer.echo(f"Report: {exc.report_path}")
        raise typer.Exit(code=1) from exc

    typer.secho("Extraction complete", fg=typer.colors.GREEN)
    typer.echo(f"Job ID: {result.job_id}")
    typer.echo(f"Output folder: {result.output_dir}")
    typer.echo(f"Report: {result.report_path}")
    typer.echo(f"Metadata: {result.report.metadata_status}")
    typer.echo(f"Transcript: {result.report.transcript_status}")
    typer.echo(f"Comments: {result.report.comments_status}")
    typer.echo(f"Thumbnail: {result.report.thumbnail_status}")


if __name__ == "__main__":
    app()
