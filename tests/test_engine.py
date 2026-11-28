from datetime import datetime

import pytest

from jyotish_engine import AstrologySettings, BirthDetails, JyotishCalculator


def test_birth_details_requires_timezone():
    with pytest.raises(ValueError, match="timezone-aware"):
        BirthDetails("Test", datetime(2000, 1, 1, 12), 22.57, 88.36)


def test_birth_details_validates_coordinates():
    with pytest.raises(ValueError, match="latitude"):
        BirthDetails("Test", datetime.fromisoformat("2000-01-01T12:00:00+05:30"), 95, 88)


def test_phase_one_chart_shape_and_dasha_balance():
    birth = BirthDetails(
        name="Test",
        birth_datetime=datetime.fromisoformat("2000-01-01T12:00:00+05:30"),
        latitude=22.5726,
        longitude=88.3639,
        place_name="Kolkata, India",
    )
    chart = JyotishCalculator(AstrologySettings()).generate_horoscope(birth)
    result = chart.to_dict()

    assert len(result["planets"]) == 9
    assert len(result["houses"]) == 12
    assert len(result["charts"]["D1"]["placements"]) == 9
    assert len(result["charts"]["D9"]["placements"]) == 9
    assert len(result["vimshottari"]["mahadashas"]) == 9
    assert result["ascendant"]["sign"] in {
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    }
    first = result["vimshottari"]["mahadashas"][0]
    jd = result["julian_day_ut"]
    remaining_days = first["end_julian_day"] - jd
    expected_days = result["vimshottari"]["balance_at_birth_years"] * 365.25
    assert remaining_days == pytest.approx(expected_days, abs=1e-5)
