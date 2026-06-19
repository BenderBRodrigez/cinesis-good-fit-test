import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.models.driver import DriverProfile
from app.models.load import Load, MatchResponse
from app.services.matching_service import rank_loads

router = APIRouter()

_LOADS_PATH = Path(__file__).parent.parent.parent / "data" / "loads.json"


@router.post("/match", response_model=MatchResponse)
def match(driver: DriverProfile) -> MatchResponse:
    if not _LOADS_PATH.exists():
        raise HTTPException(status_code=404, detail="loads.json not found in data dir")
    loads = [Load.model_validate(item) for item in json.loads(_LOADS_PATH.read_text(encoding="utf-8"))]
    return rank_loads(loads, driver)
