import pytest
from app.models.driver import DriverProfile
from app.models.load import Load
from app.services.matching_service import rank_loads

# Driver located in Dallas TX, home San Antonio TX, hotshot/gooseneck, 16500 lb, $2/mi min
DRIVER = DriverProfile(
    current_location="Dallas, TX",
    current_lat=32.7767,
    current_lon=-96.7970,
    home_base="San Antonio, TX",
    home_lat=29.4241,
    home_lon=-98.4936,
    min_rate_per_mile=2.0,
    equipment_types=["Hotshot", "Gooseneck"],
    weight_capacity_lb=16500.0,
)

LOADS = [
    Load(load_id="L01", origin="Fort Worth", origin_lat=32.7555, origin_lon=-97.3308,
         destination="Oklahoma City", dest_lat=35.4676, dest_lon=-97.5164,
         trailer="Van", weight=42000, price=620),
    Load(load_id="L02", origin="Houston", origin_lat=29.7604, origin_lon=-95.3698,
         destination="Laredo", dest_lat=27.5306, dest_lon=-99.4803,
         trailer="Hotshot", weight=11500, price=1600),
    Load(load_id="L03", origin="Austin", origin_lat=30.2672, origin_lon=-97.7431,
         destination="Corpus Christi", dest_lat=27.8006, dest_lon=-97.3964,
         trailer="Gooseneck", weight=14200, price=1500),
    Load(load_id="L04", origin="Plano", origin_lat=33.0198, origin_lon=-96.6989,
         destination="Memphis", dest_lat=35.1495, dest_lon=-90.049,
         trailer="Van", weight=38000, price=1500),
    Load(load_id="L05", origin="Waco", origin_lat=31.5493, origin_lon=-97.1467,
         destination="San Antonio", dest_lat=29.4241, dest_lon=-98.4936,
         trailer="Flatbed", weight=9800, price=640),
    Load(load_id="L06", origin="Shreveport", origin_lat=32.5252, origin_lon=-93.7502,
         destination="Atlanta", dest_lat=33.749, dest_lon=-84.388,
         trailer="Van", weight=46500, price=None),
    Load(load_id="L07", origin="Tulsa", origin_lat=36.154, origin_lon=-95.9928,
         destination=None, dest_lat=None, dest_lon=None,
         trailer="Hotshot", weight=13400, price=1100),
    Load(load_id="L08", origin="Dallas", origin_lat=32.7767, origin_lon=-96.797,
         destination="McAllen", dest_lat=26.2034, dest_lon=-98.23,
         trailer="Hotshot", weight=12600, price=1700),
]


def test_skipped_count():
    result = rank_loads(LOADS, DRIVER)
    # L01 Van, L04 Van, L05 Flatbed, L06 no price, L07 no destination = 5 skipped
    assert len(result.skipped) == 5


def test_skipped_load_ids():
    result = rank_loads(LOADS, DRIVER)
    skipped_ids = {s["load_id"] for s in result.skipped}
    assert skipped_ids == {"L01", "L04", "L05", "L06", "L07"}


def test_skip_reason_wrong_trailer():
    result = rank_loads(LOADS, DRIVER)
    skipped = {s["load_id"]: s["reason"] for s in result.skipped}
    assert "trailer type" in skipped["L01"]
    assert "Van" in skipped["L01"]


def test_skip_reason_missing_price():
    result = rank_loads(LOADS, DRIVER)
    skipped = {s["load_id"]: s["reason"] for s in result.skipped}
    assert "missing price" in skipped["L06"]


def test_skip_reason_missing_destination():
    result = rank_loads(LOADS, DRIVER)
    skipped = {s["load_id"]: s["reason"] for s in result.skipped}
    assert "missing destination" in skipped["L07"]


def test_top3_load_ids():
    result = rank_loads(LOADS, DRIVER)
    top_ids = {r.load_id for r in result.top3}
    assert top_ids == {"L02", "L03", "L08"}


def test_ranked_descending_by_rate():
    result = rank_loads(LOADS, DRIVER)
    rates = [r.effective_rate_per_mile for r in result.top3]
    assert rates == sorted(rates, reverse=True)


def test_rank_fields_are_sequential():
    result = rank_loads(LOADS, DRIVER)
    ranks = [r.rank for r in result.top3]
    assert ranks == list(range(1, len(result.top3) + 1))



def test_all_ranked_loads_meet_min_rate():
    result = rank_loads(LOADS, DRIVER)
    for r in result.top3:
        assert r.effective_rate_per_mile >= DRIVER.min_rate_per_mile


def test_weight_over_capacity_skipped():
    heavy_load = Load(
        load_id="L99", origin="Dallas", origin_lat=32.7767, origin_lon=-96.797,
        destination="Austin", dest_lat=30.2672, dest_lon=-97.7431,
        trailer="Hotshot", weight=20000, price=5000,
    )
    result = rank_loads([heavy_load], DRIVER)
    assert len(result.top3) == 0
    assert result.skipped[0]["load_id"] == "L99"
    assert "capacity" in result.skipped[0]["reason"]


def test_empty_loads_returns_empty():
    result = rank_loads([], DRIVER)
    assert result.top3 == []
    assert result.skipped == []


def test_loads_below_min_rate_skipped():
    cheap_load = Load(
        load_id="L98", origin="Dallas", origin_lat=32.7767, origin_lon=-96.797,
        destination="Austin", dest_lat=30.2672, dest_lon=-97.7431,
        trailer="Hotshot", weight=5000, price=1,
    )
    result = rank_loads([cheap_load], DRIVER)
    assert len(result.top3) == 0
    assert "below minimum" in result.skipped[0]["reason"]
