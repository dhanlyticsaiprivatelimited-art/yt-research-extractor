"""FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI

from app import __version__
from app.api.routes import router

app = FastAPI(
    title="yt-research-extractor",
    description="Free, local-first extractor for public YouTube research workflows.",
    version=__version__,
)

app.include_router(router)
