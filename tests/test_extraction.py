import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.models.driver import DriverProfile

TRANSCRIPT = (Path(__file__).parent.parent / "data" / "transcript.txt").read_text()

EXPECTED_JSON = {
    "current_location": "Dallas, TX",
    "current_lat": 32.7767,
    "current_lon": -96.7970,
    "home_base": "San Antonio, TX",
    "home_lat": 29.4241,
    "home_lon": -98.4936,
    "min_rate_per_mile": 2.0,
    "equipment_types": ["Hotshot", "Gooseneck"],
    "weight_capacity_lb": 16500.0,
}


def _make_mock_stream(text_content: str):
    """Build a mock that mimics anthropic streaming context manager."""
    text_block = MagicMock()
    text_block.type = "text"
    text_block.text = text_content

    message = MagicMock()
    message.content = [text_block]

    stream_ctx = MagicMock()
    stream_ctx.__enter__ = MagicMock(return_value=stream_ctx)
    stream_ctx.__exit__ = MagicMock(return_value=False)
    stream_ctx.get_final_message = MagicMock(return_value=message)
    return stream_ctx


def test_extract_returns_driver_profile():
    with patch("app.services.extraction_service._get_client") as mock_get:
        client = MagicMock()
        client.messages.stream.return_value = _make_mock_stream(
            json.dumps(EXPECTED_JSON)
        )
        mock_get.return_value = client

        from app.services.extraction_service import extract_driver_profile

        profile = extract_driver_profile(TRANSCRIPT)

    assert isinstance(profile, DriverProfile)
    assert profile.current_location == "Dallas, TX"
    assert profile.home_base == "San Antonio, TX"
    assert profile.min_rate_per_mile == 2.0
    assert "Hotshot" in profile.equipment_types
    assert "Gooseneck" in profile.equipment_types
    assert profile.weight_capacity_lb == 16500.0


def test_extract_strips_markdown_fences():
    wrapped = "```json\n" + json.dumps(EXPECTED_JSON) + "\n```"
    with patch("app.services.extraction_service._get_client") as mock_get:
        client = MagicMock()
        client.messages.stream.return_value = _make_mock_stream(wrapped)
        mock_get.return_value = client

        from app.services.extraction_service import extract_driver_profile

        profile = extract_driver_profile(TRANSCRIPT)

    assert profile.current_location == "Dallas, TX"


def test_extract_skips_thinking_blocks():
    thinking_block = MagicMock()
    thinking_block.type = "thinking"
    thinking_block.thinking = "Let me reason through this..."

    text_block = MagicMock()
    text_block.type = "text"
    text_block.text = json.dumps(EXPECTED_JSON)

    message = MagicMock()
    message.content = [thinking_block, text_block]

    stream_ctx = MagicMock()
    stream_ctx.__enter__ = MagicMock(return_value=stream_ctx)
    stream_ctx.__exit__ = MagicMock(return_value=False)
    stream_ctx.get_final_message = MagicMock(return_value=message)

    with patch("app.services.extraction_service._get_client") as mock_get:
        client = MagicMock()
        client.messages.stream.return_value = stream_ctx
        mock_get.return_value = client

        from app.services.extraction_service import extract_driver_profile

        profile = extract_driver_profile(TRANSCRIPT)

    assert profile.min_rate_per_mile == 2.0


def test_extract_invalid_json_raises():
    with patch("app.services.extraction_service._get_client") as mock_get:
        client = MagicMock()
        client.messages.stream.return_value = _make_mock_stream("not valid json")
        mock_get.return_value = client

        from app.services.extraction_service import extract_driver_profile

        with pytest.raises(Exception):
            extract_driver_profile(TRANSCRIPT)
