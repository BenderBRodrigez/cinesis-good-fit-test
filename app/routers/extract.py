from pathlib import Path

from fastapi import HTTPException

from fastapi import APIRouter
from app.models.driver import DriverProfile
from app.services.extraction_service import extract_driver_profile

router = APIRouter()

_TRANSCRIPT_PATH = Path(__file__).parent.parent.parent / "data" / "transcript.txt"


@router.post("/extract", response_model=DriverProfile)
def extract() -> DriverProfile:
    if not _TRANSCRIPT_PATH.exists():
        raise HTTPException(status_code=404, detail="transcript.txt not found in data dir")
    try:
        return extract_driver_profile(_TRANSCRIPT_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
