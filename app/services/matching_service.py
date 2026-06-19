import math

from app.models.driver import DriverProfile
from app.models.load import Load, MatchResponse, RankedLoad


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    EARTH_RADIUS_MI = 3958.8

    """Straight-line distance between two lat/lon points in miles."""
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(a))


def _skip_reason(load: Load, driver: DriverProfile) -> str | None:
    """Return a human-readable reason why a load is ineligible, or None if eligible."""
    if load.price is None:
        return "missing price"
    if load.destination is None or load.dest_lat is None or load.dest_lon is None:
        return "missing destination coordinates"
    if load.trailer.lower() not in {e.lower() for e in driver.equipment_types}:
        return f"trailer type '{load.trailer}' not in driver equipment {driver.equipment_types}"
    if load.weight > driver.weight_capacity_lb:
        return f"weight {load.weight:,.0f} lb exceeds capacity {driver.weight_capacity_lb:,.0f} lb"
    return None


def rank_loads(loads: list[Load], driver: DriverProfile) -> MatchResponse:
    ranked: list[RankedLoad] = []
    skipped: list[dict[str, str]] = []

    for load in loads:
        reason = _skip_reason(load, driver)
        if reason:
            skipped.append({"load_id": load.load_id, "reason": reason})
            continue

        assert load.price is not None
        assert load.destination is not None
        assert load.dest_lat is not None
        assert load.dest_lon is not None

        dh_origin = _haversine(
            driver.current_lat, driver.current_lon, load.origin_lat, load.origin_lon
        )
        loaded = _haversine(
            load.origin_lat, load.origin_lon, load.dest_lat, load.dest_lon
        )
        dh_home = _haversine(
            load.dest_lat, load.dest_lon, driver.home_lat, driver.home_lon
        )
        total = dh_origin + loaded + dh_home
        rate = load.price / total

        if rate < driver.min_rate_per_mile:
            skipped.append(
                {
                    "load_id": load.load_id,
                    "reason": f"effective rate ${rate:.3f}/mi below minimum ${driver.min_rate_per_mile}/mi",
                }
            )
            continue

        ranked.append(
            RankedLoad(
                rank=0,
                load_id=load.load_id,
                effective_rate_per_mile=round(rate, 3),
            )
        )

    ranked.sort(key=lambda r: r.effective_rate_per_mile, reverse=True)
    for i, r in enumerate(ranked, start=1):
        r.rank = i

    return MatchResponse(top3=ranked[:3], skipped=skipped)
