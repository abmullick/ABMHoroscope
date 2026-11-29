"""Independent Vimshottari reference vectors and arithmetic conformance tests.

The published chart vector is transcribed from Jatakaveda's worked example:
15 Aug 1990, Moon 18°55' Taurus (48°55' sidereal), Rohini/Moon.
Source: https://jatakaveda.com/library/study/vimshottari-dasha/

The source gives an approximate birth balance (~3.31 years) and sequence.
The exact balance below is independently derived from 535/800 arc-minutes
elapsed in Rohini. These tests validate Dasha arithmetic from a supplied
sidereal longitude; they do NOT validate Swiss Ephemeris or Lahiri positions.
Convention: 365.25 days per Dasha year.
"""
from datetime import datetime, timezone

import pytest
import swisseph as swe

from jyotish_engine import AstrologySettings, JyotishCalculator
from jyotish_engine.calculator import DASHA_LORDS, DASHA_YEARS, NAKSHATRAS


YEAR_DAYS = 365.25
NAKSHATRA_SPAN = 360.0 / 27.0
TOTAL_YEARS = 120


def reference_nakshatra(longitude):
    """Small independent oracle: derive star and lord from the canonical order."""
    normalized = longitude % 360.0
    index = int(normalized / NAKSHATRA_SPAN)
    fraction_elapsed = (normalized - index * NAKSHATRA_SPAN) / NAKSHATRA_SPAN
    lord_index = index % len(DASHA_LORDS)
    return index, fraction_elapsed, DASHA_LORDS[lord_index]


def reference_subperiod_years(parent_years, sublord):
    return parent_years * DASHA_YEARS[sublord] / TOTAL_YEARS


@pytest.fixture
def calculator():
    return JyotishCalculator(AstrologySettings(dasha_year_days=YEAR_DAYS))


@pytest.mark.parametrize("nak_index", range(27))
@pytest.mark.parametrize("position", [0.0, 0.5, 1.0 - 1e-9])
def test_all_27_nakshatras_start_midpoint_and_near_end(calculator, nak_index, position):
    longitude = (nak_index + position) * NAKSHATRA_SPAN
    expected_index, expected_elapsed, expected_lord = reference_nakshatra(longitude)
    jd = swe.julday(2000, 1, 1, 12.0)

    result = calculator._vimshottari(longitude, jd)

    assert result["birth_nakshatra_index"] == expected_index
    assert result["birth_nakshatra"] == NAKSHATRAS[expected_index]
    assert result["starting_lord"] == expected_lord
    assert result["elapsed_fraction"] == pytest.approx(expected_elapsed, abs=1e-9)
    assert result["balance_at_birth_years"] == pytest.approx(
        DASHA_YEARS[expected_lord] * (1.0 - expected_elapsed), abs=1e-8
    )


def test_exact_nakshatra_boundaries_switch_lord_cleanly(calculator):
    jd = swe.julday(2000, 1, 1, 12.0)
    for boundary in range(1, 27):
        longitude = boundary * NAKSHATRA_SPAN
        just_before = calculator._vimshottari(longitude - 1e-8, jd)
        exactly_at = calculator._vimshottari(longitude, jd)
        assert just_before["birth_nakshatra_index"] == boundary - 1
        assert exactly_at["birth_nakshatra_index"] == boundary
        assert exactly_at["elapsed_fraction"] == pytest.approx(0.0, abs=1e-10)


def test_published_rohini_reference_chart_birth_balance(calculator):
    # Jatakaveda worked example: 15 Aug 1990, Moon at 18°55' Taurus.
    # Taurus begins at 30°, so the sidereal longitude is 48°55'.
    birth = datetime(1990, 8, 15, tzinfo=timezone.utc)
    moon_longitude = 48.0 + 55.0 / 60.0
    jd = swe.julday(birth.year, birth.month, birth.day, 0.0)

    result = calculator._vimshottari(moon_longitude, jd)

    # Rohini begins at 40°; 8°55' = 535 arcminutes of 800.
    elapsed_fraction = 535.0 / 800.0
    expected_balance = 10.0 * (1.0 - elapsed_fraction)
    assert result["birth_nakshatra"] == "Rohini"
    assert result["starting_lord"] == "Moon"
    assert result["elapsed_fraction"] == pytest.approx(elapsed_fraction)
    assert result["elapsed_at_birth_years"] == pytest.approx(6.6875)
    assert result["balance_at_birth_years"] == pytest.approx(3.3125)
    assert result["mahadashas"][0]["end_julian_day"] - jd == pytest.approx(
        expected_balance * YEAR_DAYS, abs=1e-7
    )
    assert [p["lord"] for p in result["mahadashas"]] == [
        "Moon", "Mars", "Rahu", "Jupiter", "Saturn",
        "Mercury", "Ketu", "Venus", "Sun",
    ]


def test_nine_mahadashas_cover_exactly_one_120_year_cycle(calculator):
    jd = swe.julday(2000, 1, 1, 12.0)
    result = calculator._vimshottari(123.456, jd)
    periods = result["mahadashas"]

    assert len(periods) == 9
    assert sum(p["duration_years"] for p in periods) == pytest.approx(120.0)
    assert periods[-1]["end_julian_day"] - periods[0]["start_julian_day"] == pytest.approx(
        120.0 * YEAR_DAYS, abs=1e-7
    )
    for previous, following in zip(periods, periods[1:]):
        assert previous["end_julian_day"] == pytest.approx(following["start_julian_day"], abs=1e-8)


def test_antardasha_and_pratyantardasha_match_independent_proportions(calculator):
    jd = swe.julday(2000, 1, 1, 12.0)
    result = calculator._vimshottari(123.456, jd)

    for maha in result["mahadashas"]:
        maha_index = DASHA_LORDS.index(maha["lord"])
        expected_antar_lords = [DASHA_LORDS[(maha_index + i) % 9] for i in range(9)]
        antars = maha["antardashas"]
        assert [p["lord"] for p in antars] == expected_antar_lords
        assert sum(p["duration_years"] for p in antars) == pytest.approx(
            maha["duration_years"], abs=1e-8
        )
        for antar in antars:
            antar_index = DASHA_LORDS.index(antar["lord"])
            expected_years = reference_subperiod_years(maha["duration_years"], antar["lord"])
            assert antar["duration_years"] == pytest.approx(expected_years, abs=1e-8)
            praty = antar["pratyantardashas"]
            assert [p["lord"] for p in praty] == [
                DASHA_LORDS[(antar_index + i) % 9] for i in range(9)
            ]
            assert sum(p["duration_years"] for p in praty) == pytest.approx(
                antar["duration_years"], abs=1e-8
            )
            assert praty[0]["start_julian_day"] == pytest.approx(antar["start_julian_day"])
            assert praty[-1]["end_julian_day"] == pytest.approx(antar["end_julian_day"])
            for previous, following in zip(praty, praty[1:]):
                assert previous["end_julian_day"] == pytest.approx(
                    following["start_julian_day"], abs=1e-8
                )


def test_configured_year_length_is_respected():
    year_days = 360.0
    calculator = JyotishCalculator(AstrologySettings(dasha_year_days=year_days))
    jd = swe.julday(2000, 1, 1, 12.0)
    result = calculator._vimshottari(10.0, jd)
    assert result["year_length_days"] == year_days
    assert result["mahadashas"][-1]["end_julian_day"] - result["mahadashas"][0]["start_julian_day"] == pytest.approx(
        120.0 * year_days, abs=1e-7
    )
