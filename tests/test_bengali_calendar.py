from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from jyotish_engine.bengali_calendar import bengali_solar_date


KOLKATA = ZoneInfo("Asia/Kolkata")

# West Bengal traditional solar-calendar month starts for Kolkata, 2026.
# Reference cross-check: Drik Panchang and published Kolkata month tables.
# These are Drik/Lahiri validation fixtures; they are not Surya Siddhanta
# expected values and must not be used to claim both traditions are identical.
DRIK_2026_MONTH_STARTS = [
    (date(2026, 1, 15), "Magh", 1432),
    (date(2026, 2, 14), "Falgun", 1432),
    (date(2026, 3, 16), "Chaitra", 1432),
    (date(2026, 4, 15), "Boishakh", 1433),
    (date(2026, 5, 16), "Joishtho", 1433),
    (date(2026, 6, 16), "Asharh", 1433),
    (date(2026, 7, 17), "Srabon", 1433),
    (date(2026, 8, 18), "Bhadro", 1433),
    (date(2026, 9, 18), "Ashwin", 1433),
    (date(2026, 10, 18), "Kartik", 1433),
    (date(2026, 11, 17), "Ogrohayon", 1433),
    (date(2026, 12, 17), "Poush", 1433),
]


@pytest.mark.parametrize("start, expected_month, expected_year", DRIK_2026_MONTH_STARTS)
def test_drik_kolkata_2026_month_starts(start, expected_month, expected_year):
    instant = datetime(start.year, start.month, start.day, 12, 0, tzinfo=KOLKATA)
    result = bengali_solar_date(instant, "drik")
    assert result["month"] == expected_month
    assert result["day"] == 1
    assert result["bangabda_year"] == expected_year
    assert result["month_start_local"] == start.isoformat()


@pytest.mark.parametrize("method", ["drik", "surya_siddhanta"])
def test_bengali_calendar_result_is_well_formed(method):
    instant = datetime(2026, 11, 28, 12, 0, tzinfo=KOLKATA)
    result = bengali_solar_date(instant, method)
    assert result["method"] == method
    assert 0 <= result["month_index"] <= 11
    assert 1 <= result["day"] <= 32
    assert 1432 <= result["bangabda_year"] <= 1434
    assert 0.0 <= result["solar_longitude_degrees"] < 360.0
    assert result["month_start_local"] <= instant.date().isoformat()
    assert result["calculation_scope"]


def test_calendar_rejects_naive_datetime():
    with pytest.raises(ValueError, match="timezone-aware"):
        bengali_solar_date(datetime(2026, 4, 15, 12, 0), "drik")


def test_calendar_rejects_unknown_method():
    with pytest.raises(ValueError, match="calendar_method"):
        bengali_solar_date(datetime(2026, 4, 15, 12, 0, tzinfo=KOLKATA), "unknown")
