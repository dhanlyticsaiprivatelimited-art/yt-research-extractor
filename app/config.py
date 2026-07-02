"""Application configuration."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional until dependencies are installed
    load_dotenv = None

if load_dotenv:
    load_dotenv()


class Settings:
    """Small settings object kept simple for beginner-friendly local use."""

    def __init__(self) -> None:
        self.output_dir = Path(os.getenv("YT_RESEARCH_OUTPUT_DIR", "outputs"))


settings = Settings()
