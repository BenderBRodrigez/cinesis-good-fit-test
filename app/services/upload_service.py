import re

from openpyxl.worksheet.worksheet import Worksheet

TRANSCRIPT_SHEET = "Sample Conversation"
LOADS_SHEET = "Loads"

_HEADER_WORDS = {"speaker", "role", "name", "from", "text", "message", "content", "dialogue", "line"}

_HEADER_ALIASES: dict[str, str] = {
    "load_id": "load_id",
    "id": "load_id",
    "origin_lat": "origin_lat",
    "origin_latitude": "origin_lat",
    "origin_lon": "origin_lon",
    "origin_longitude": "origin_lon",
    "dest_lat": "dest_lat",
    "destination_lat": "dest_lat",
    "destination_latitude": "dest_lat",
    "dest_lon": "dest_lon",
    "destination_lon": "dest_lon",
    "destination_longitude": "dest_lon",
    "trailer_type": "trailer",
    "weight_lb": "weight",
    "weight_lbs": "weight",
    "price_usd": "price",
}


def normalize_header(raw: str) -> str:
    key = re.sub(r"[^a-z0-9]+", "_", raw.lower()).strip("_")
    return _HEADER_ALIASES.get(key, key)


def parse_transcript(ws: Worksheet) -> str:
    """Convert a Sample Conversation worksheet to plain text.

    Handles two layouts:
    - Two columns (Speaker, Text) → "Speaker: Text" per row
    - One column → each cell value as its own line

    Skips the first row if all values match known header label words.
    """
    rows = ws.iter_rows(values_only=True)
    first = next(rows, None)
    if first is None:
        return ""

    def _cells(row: tuple[object, ...]) -> list[str]:
        return [str(c).strip() for c in row if c is not None and str(c).strip()]

    first_cells = _cells(first)
    is_header = bool(first_cells) and all(c.lower() in _HEADER_WORDS for c in first_cells)

    lines: list[str] = []
    if not is_header:
        if len(first_cells) >= 2:
            lines.append(f"{first_cells[0]}: {first_cells[1]}")
        elif first_cells:
            lines.append(first_cells[0])

    for row in rows:
        cells = _cells(row)
        if not cells:
            continue
        lines.append(f"{cells[0]}: {cells[1]}" if len(cells) >= 2 else cells[0])

    return "\n".join(lines)


def parse_loads(ws: Worksheet) -> list[dict[str, object]]:
    """Convert a Loads worksheet to a list of dicts keyed by snake_case field names."""
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError(f"'{LOADS_SHEET}' sheet is empty")

    headers = [normalize_header(str(h).strip()) if h is not None else "" for h in rows[0]]

    loads: list[dict[str, object]] = []
    for row in rows[1:]:
        if all(c is None for c in row):
            continue
        entry: dict[str, object] = {}
        for header, cell in zip(headers, row):
            if not header:
                continue
            if cell is None or cell == "" or (isinstance(cell, str) and cell.strip().upper() == "MISSING"):
                entry[header] = None
            else:
                entry[header] = cell
        loads.append(entry)
    return loads
