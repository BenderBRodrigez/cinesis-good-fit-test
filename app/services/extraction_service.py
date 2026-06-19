import json
import os
from pathlib import Path

from anthropic import Anthropic

from app.models.driver import DriverProfile

_client: Anthropic | None = None
_PROMPT_PATH = Path(__file__).parent.parent.parent / "data" / "extraction_prompt.txt"
_SYSTEM = _PROMPT_PATH.read_text(encoding="utf-8").strip()


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _client


def extract_driver_profile(transcript: str) -> DriverProfile:
    client = _get_client()
    with client.messages.stream(
        model="claude-opus-4-8",
        max_tokens=1024,
        thinking={"type": "adaptive"},
        system=_SYSTEM,
        messages=[{"role": "user", "content": transcript}],
    ) as stream:
        message = stream.get_final_message()

    text = next(block.text for block in message.content if block.type == "text")
    text = text.strip()
    if text.startswith("```"):
        text = text[text.index("\n") + 1 :]
        text = text[: text.rindex("```")].strip()

    data = json.loads(text)
    if isinstance(data.get("equipment_types"), list):
        data["equipment_types"] = [
            word for entry in data["equipment_types"] for word in str(entry).split()
        ]
    return DriverProfile(**data)
