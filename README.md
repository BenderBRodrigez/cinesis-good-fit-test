# Cinesis Good Fit Test

FastAPI pipeline that extracts a driver profile from a phone call transcript and ranks available loads by effective rate per mile.

## Quick start

```bash
cp .env.example .env          # add your ANTHROPIC_API_KEY
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

## Endpoints

| Method | Path | Body | Description |
|--------|------|------|-------------|
| POST | `/upload` | `.xlsx` file | Parse XLSX, write `data/transcript.txt` + `data/loads.json` |
| POST | `/extract` | — | Extract `DriverProfile` from `data/transcript.txt` via Claude |
| POST | `/match` | `DriverProfile` JSON | Rank loads from `data/loads.json` against the driver profile |

### Typical workflow

1. `POST /upload` — upload the XLSX to populate the data directory
2. `POST /extract` — extract the driver profile from the transcript
3. `POST /match` — pass the extracted profile to get ranked loads

## Data files

| File | Written by | Read by |
|------|-----------|---------|
| `data/transcript.txt` | `/upload` | `/extract` |
| `data/loads.json` | `/upload` | `/match` |
| `data/extraction_prompt.txt` | (manual) | `/extract` at import time |

The XLSX must have two sheets named **"Sample Conversation"** and **"Loads"**. Column headers are normalised to snake_case automatically (`Load ID` → `load_id`, `Price ($)` → `price`, etc.). Cells containing `"MISSING"` are treated as null.

## Key assumptions

- **Equipment & capacity**: driver operates a hotshot gooseneck; standard max payload ~16,500 lb. The 44,000 lb figure in the transcript is a Van/semi load offered by dispatch — not the driver's own capacity.
- **Min rate**: driver says "above $2 per mile" → `min_rate_per_mile = 2.0`.
- **Effective rate formula**: `price ÷ (deadhead_to_origin + loaded_miles + deadhead_home)`, distances via haversine great-circle.
- **Trailer matching**: case-insensitive (`"hotshot"` matches `"Hotshot"`).

## Extraction approach

`POST /extract` calls `claude-opus-4-8` with adaptive thinking, using the system prompt in `data/extraction_prompt.txt`. The model returns plain JSON; the service strips any accidental code fences and validates via Pydantic.

## Missing / ineligible load handling

Loads are skipped — not crashed on — with an explicit reason returned in the response:
- Missing `price` or destination coordinates → skipped
- Trailer type not in driver's equipment list → skipped
- Weight exceeds driver capacity → skipped
- Effective rate below driver's minimum → skipped

## Tests

```bash
pytest
```
