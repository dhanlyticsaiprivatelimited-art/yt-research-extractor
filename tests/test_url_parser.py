from __future__ import annotations

import pytest

from app.utils import InvalidYouTubeUrlError, parse_youtube_url


def test_normal_youtube_watch_url_parsing() -> None:
    parsed = parse_youtube_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s")

    assert parsed.video_id == "dQw4w9WgXcQ"
    assert parsed.normalized_url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert parsed.source == "watch"


def test_youtu_be_short_url_parsing() -> None:
    parsed = parse_youtube_url("https://youtu.be/dQw4w9WgXcQ?si=abc123")

    assert parsed.video_id == "dQw4w9WgXcQ"
    assert parsed.normalized_url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert parsed.source == "short"


def test_shorts_url_parsing() -> None:
    parsed = parse_youtube_url("https://www.youtube.com/shorts/aqz-KE-bpKQ?feature=share")

    assert parsed.video_id == "aqz-KE-bpKQ"
    assert parsed.normalized_url == "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
    assert parsed.source == "shorts"


def test_invalid_url_handling() -> None:
    with pytest.raises(InvalidYouTubeUrlError):
        parse_youtube_url("https://example.com/watch?v=dQw4w9WgXcQ")


def test_playlist_url_returns_v2_message() -> None:
    with pytest.raises(InvalidYouTubeUrlError) as exc_info:
        parse_youtube_url("https://www.youtube.com/playlist?list=PL123")

    assert "Playlist/channel extraction is planned for V2" in str(exc_info.value)
