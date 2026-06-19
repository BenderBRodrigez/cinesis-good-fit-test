import io
import json
from pathlib import Path

import openpyxl
from fastapi import APIRouter, HTTPException, UploadFile

from app.services.upload_service import (
    LOADS_SHEET,
    TRANSCRIPT_SHEET,
    parse_loads,
    parse_transcript,
)

router = APIRouter()

_DATA_DIR = Path(__file__).parent.parent.parent / "data"


@router.post("/upload")
def upload_xlsx(file: UploadFile) -> dict[str, str | int]:
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="File must be an .xlsx file")

    content = file.file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Could not parse XLSX: {exc}"
        ) from exc

    missing = [s for s in (TRANSCRIPT_SHEET, LOADS_SHEET) if s not in wb.sheetnames]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Missing sheet(s): {missing}. Found: {wb.sheetnames}",
        )

    try:
        transcript = parse_transcript(wb[TRANSCRIPT_SHEET])
        loads = parse_loads(wb[LOADS_SHEET])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    transcript_path = _DATA_DIR / "transcript.txt"
    loads_path = _DATA_DIR / "loads.json"

    transcript_path.write_text(transcript, encoding="utf-8")
    loads_path.write_text(
        json.dumps(loads, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return {
        "transcript_lines": transcript.count("\n") + 1,
        "loads_count": len(loads),
        "transcript_path": str(transcript_path),
        "loads_path": str(loads_path),
    }
