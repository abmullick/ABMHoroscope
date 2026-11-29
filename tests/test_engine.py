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
    assert result["bhava_chalit"]["method"] == "sripati"
    assert len(result["bhava_chalit"]["houses"]) == 12
    assert len(result["bhava_chalit"]["placements"]) == 9
    assert all(1 <= item["bhava_house"] <= 12 for item in result["bhava_chalit"]["placements"])
    assert all(item["shifted"] == (item["bhava_house"] != item["whole_sign_house"])
               for item in result["bhava_chalit"]["placements"])
    assert set(result["charts"]) == {"D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27"}
    for chart in result["charts"].values():
        assert len(chart["placements"]) == 9
        assert all(1 <= item["house"] <= 12 for item in chart["placements"])
    assert len(result["vimshottari"]["mahadashas"]) == 9
    marriage = result["marriage_analysis"]
    assert 0 <= marriage["score"] <= 100
    assert marriage["assessment"] in {"supportive", "mixed", "challenging"}
    assert marriage["seventh_house"]["lord"] in {p["name"] for p in result["planets"]}
    assert marriage["navamsa"]["seventh_lord"] in {p["name"] for p in result["planets"]}
    assert marriage["evidence"]
    assert all(item["start_date_utc"] < item["end_date_utc"] for item in marriage["timing_windows"])
    assert all(len(period["antardashas"]) == 9 for period in result["vimshottari"]["mahadashas"])
    assert all(len(sub["pratyantardashas"]) == 9
               for period in result["vimshottari"]["mahadashas"]
               for sub in period["antardashas"])
    dasha = result["vimshottari"]
    assert 0 <= dasha["elapsed_fraction"] < 1
    assert dasha["elapsed_fraction_percent"] == pytest.approx(dasha["elapsed_fraction"] * 100)
    assert dasha["elapsed_at_birth_years"] + dasha["balance_at_birth_years"] == pytest.approx(
        {"Ketu":7,"Venus":20,"Sun":6,"Moon":10,"Mars":7,"Rahu":18,"Jupiter":16,"Saturn":19,"Mercury":17}[dasha["starting_lord"]]
    )
    assert len(dasha["dasha_sandhi"]) == 8
    assert dasha["current"]["as_of_utc"].endswith("Z")
    for maha in dasha["mahadashas"]:
        assert len(maha["antardashas"]) == 9
        assert maha["antardashas"][0]["start_julian_day"] == pytest.approx(maha["start_julian_day"])
        assert maha["antardashas"][-1]["end_julian_day"] == pytest.approx(maha["end_julian_day"])
        for antar in maha["antardashas"]:
            assert antar["pratyantardashas"][0]["start_julian_day"] == pytest.approx(antar["start_julian_day"])
            assert antar["pratyantardashas"][-1]["end_julian_day"] == pytest.approx(antar["end_julian_day"])
    first = result["vimshottari"]["mahadashas"][0]
    remaining_days = first["end_julian_day"] - result["julian_day_ut"]
    expected_days = result["vimshottari"]["balance_at_birth_years"] * 365.25
    assert remaining_days == pytest.approx(expected_days, abs=1e-5)



def test_rule_based_remedies_are_deterministic_and_show_traditional_candidates():
    birth = BirthDetails(
        name="Test",
        birth_datetime=datetime.fromisoformat("2000-01-01T12:00:00+05:30"),
        latitude=22.5726,
        longitude=88.3639,
        place_name="Kolkata, India",
    )
    calculator = JyotishCalculator(AstrologySettings())
    first = calculator.generate_horoscope(birth).to_dict()["remedies"]
    second = calculator.generate_horoscope(birth).to_dict()["remedies"]
    assert first == second
    assert first["method"] == "deterministic_rules_v2"
    active = [item for item in first["remedies"] if item["category"] == "dasha_focus"]
    assert active
    assert all(item["gemstone"] and item["plant_root"] for item in active)
    assert all(item["period_type"] in {"mahadasha", "antardasha"} for item in active)
    assert all("not a prescription to wear" in item["gemstone"] for item in active)
    assert [item["priority"] for item in first["remedies"]] == list(
        range(1, len(first["remedies"]) + 1)
    )

def test_varga_mapping_returns_valid_signs():
    for division in (1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27):
        for sign in range(12):
            for degree in (0.0, 7.5, 15.0, 29.999999):
                longitude = sign * 30.0 + degree
                assert 0 <= _varga_sign(longitude, division) < 12


def test_settings_validation():
    with pytest.raises(ValueError, match="node_type"):
        AstrologySettings(node_type="invalid")


def test_ai_chart_context_excludes_personal_birth_details():
    from backend.app.ai_interpretation import _facts

    chart = {
        "birth": {"name": "Private Name", "birth_datetime": "1983-01-18T00:00:00+05:30", "latitude": 22.5, "longitude": 88.3},
        "ascendant": {"sign": "Aquarius"},
        "planets": [{"name": name, "sign": "Aquarius"} for name in
                    ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")],
        "houses": [{"house": number, "sign": "Aquarius"} for number in range(1, 13)],
        "charts": {"D1": {"placements": []}, "D9": {"placements": []}, "D10": {"placements": []}},
        "vimshottari": {"system": "Vimshottari", "mahadashas": []},
    }
    facts = _facts(chart, "overview")
    serialized = str(facts)
    assert "Private Name" not in serialized
    assert "birth_datetime" not in serialized
    assert "latitude" not in serialized
    assert "Aquarius" in serialized


def test_ai_chart_context_requires_core_facts():
    from backend.app.ai_interpretation import _facts

    with pytest.raises(ValueError, match="essential"):
        _facts({"ascendant": {}, "planets": [], "houses": [], "charts": {}}, "overview")


def test_sripati_house_assignment_wraps_at_zero_and_respects_boundaries():
    from jyotish_engine.calculator import _sripati_bhava_chalit

    cusps = tuple((15.0 + index * 30.0) % 360.0 for index in range(12))
    planets = [
        {"name":"Sun", "longitude":15.0, "sign_index":0, "sign":"Aries", "degree_in_sign":15.0, "retrograde":False},
        {"name":"Moon", "longitude":44.999, "sign_index":1, "sign":"Taurus", "degree_in_sign":14.999, "retrograde":False},
        {"name":"Mars", "longitude":45.0, "sign_index":1, "sign":"Taurus", "degree_in_sign":15.0, "retrograde":False},
        {"name":"Rahu", "longitude":359.0, "sign_index":11, "sign":"Pisces", "degree_in_sign":29.0, "retrograde":True},
    ]
    result = _sripati_bhava_chalit(cusps, planets, 0)
    by_name = {item["planet"]: item for item in result["placements"]}
    assert by_name["Sun"]["bhava_house"] == 1
    assert by_name["Moon"]["bhava_house"] == 1
    assert by_name["Mars"]["bhava_house"] == 2
    assert by_name["Rahu"]["bhava_house"] == 12
    assert all(item["span_degrees"] == pytest.approx(30.0) for item in result["houses"])
