# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run all tests
.venv/bin/pytest

# Run a single test
.venv/bin/pytest tests/test_matching.py::test_top3_load_ids

# Start dev server
.venv/bin/uvicorn app.main:app --reload

# Type-check
npx basedpyright
```

Always use `.venv/bin/python` / `.venv/bin/pip` — the system Python on this machine is externally managed (macOS) and will reject global installs.

## Architecture

Three-step pipeline: **upload → extract → match**

```
POST /upload   XLSX file  →  writes data/transcript.txt + data/loads.json
POST /extract  (no body)  →  reads transcript.txt, calls Claude, returns DriverProfile
POST /match    DriverProfile JSON  →  reads loads.json, returns ranked RankedLoad list
```

Each endpoint reads its inputs from `data/` rather than accepting them in the request body. Upload populates the files; extract and match consume them independently.

### Service layer

- **`extraction_service.py`** — streams `claude-opus-4-8` with adaptive thinking; system prompt lives in `data/extraction_prompt.txt` (loaded once at module import). Parses the text block from the response, strips markdown fences, validates with Pydantic.
- **`matching_service.py`** — pure Python, no I/O. Filters loads via `_skip_reason` (trailer type case-insensitive, weight, price, destination presence), then ranks survivors by `price ÷ (deadhead_to_origin + loaded + deadhead_home)` using the internal haversine implementation.
- **`upload_service.py`** — openpyxl parsing for the two XLSX sheets. `normalize_header()` maps display column names (`Load ID`, `Price ($)`) to snake_case field names via regex + alias table. `"MISSING"` cells become `None`.

### Models

- `DriverProfile` — current + home lat/lon, equipment types (list[str]), weight capacity, min rate/mile.
- `Load` — origin/destination coords, trailer, weight, price (all optional fields nullable).
- `RankedLoad` — rank, load_id, effective_rate_per_mile.
- `MatchResponse` — `top3: list[RankedLoad]` + `skipped: list[dict[str, str]]` with reasons.

### Data directory

| File | Purpose |
|------|---------|
| `transcript.txt` | Raw call transcript; written by `/upload`, read by `/extract` |
| `loads.json` | Load records (snake_case keys); written by `/upload`, read by `/match` |
| `extraction_prompt.txt` | Claude system prompt; edit here to tune extraction behaviour |

## Key constraints

- `RankedLoad` only carries `rank`, `load_id`, and `effective_rate_per_mile` — the model was intentionally trimmed.
- Trailer matching is **case-insensitive** (`"hotshot"` matches `"Hotshot"`).
- The 44,000 lb in the sample transcript is a dispatcher's Van load, not the driver's capacity — the extraction prompt explicitly corrects for this.
