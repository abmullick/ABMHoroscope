from datetime import datetime

import pytest

from jyotish_engine import AstrologySettings, BirthDetails, JyotishCalculator
from jyotish_engine.calculator import _varga_sign


def test_birth_details_requires_timezone():
    with pytest.raises(ValueError, match="timezone-aware"):
        BirthDetails("Test", datetime(2000, 1, 1, 12), 22.57, 88.36)


def test_birth_details_validates_coordinates():
    with pytest.raises(ValueError, match="latitude"):
        BirthDetails("Test", datetime.fromisoformat("2000-01-01T12:00:00+05:30"), 95, 88)


def test_phase_two_chart_shape_and_dasha_balance():
    birth = BirthDetails(
        name="Test",
        birth_datetime=datetime.fromisoformat("2000-01-01T12:00:00+05:30"),
        latitude=22.5726,
        longitude=88.3639,
        place_name="Kolkata, India",
    )
    result = JyotishCalculator(AstrologySettings()).generate_horoscope(birth).to_dict()
    assert len(result["planets"]) == 9
    assert len(result["houses"]) == 12
    assert set(result["charts"]) == {"D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27"}
    for chart in result["charts"].values():
        assert len(chart["placements"]) == 9
        assert all(1 <= item["house"] <= 12 for item in chart["placements"])
    assert len(result["vimshottari"]["mahadashas"]) == 9
    assert all(len(period["antardashas"]) == 9 for period in result["vimshottari"]["mahadashas"])
    first = result["vimshottari"]["mahadashas"][0]
    remaining_days = first["end_julian_day"] - result["julian_day_ut"]
    expected_days = result["vimshottari"]["balance_at_birth_years"] * 365.25
    assert remaining_days == pytest.approx(expected_days, abs=1e-5)


def test_varga_mapping_returns_valid_signs():
    for division in (1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27):
        for sign in range(12):
            for degree in (0.0, 7.5, 15.0, 29.999999):
                longitude = sign * 30.0 + degree
                assert 0 <= _varga_sign(longitude, division) < 12


def test_settings_validation():
    with pytest.raises(ValueError, match="node_type"):
        AstrologySettings(node_type="invalid")
