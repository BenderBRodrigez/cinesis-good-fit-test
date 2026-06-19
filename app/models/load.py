from pydantic import BaseModel, Field


class Load(BaseModel):
    load_id: str
    origin: str
    origin_lat: float
    origin_lon: float
    destination: str | None = None
    dest_lat: float | None = None
    dest_lon: float | None = None
    trailer: str
    weight: float
    price: float | None = None


class RankedLoad(BaseModel):
    rank: int
    load_id: str
    effective_rate_per_mile: float


class MatchResponse(BaseModel):
    top3: list[RankedLoad]
    skipped: list[dict[str, str]] = Field(description="Loads skipped and why")
