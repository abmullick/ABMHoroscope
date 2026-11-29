from datetime import datetime

from jyotish_engine import AstrologySettings, BirthDetails, JyotishCalculator
from backend.app.complete_report_adapter import generate_complete_report


def _chart():
    birth = BirthDetails(
        name="Test",
        birth_datetime=datetime.fromisoformat("2000-01-01T12:00:00+05:30"),
        latitude=22.5726,
        longitude=88.3639,
        place_name="Kolkata, India",
    )
    return JyotishCalculator(AstrologySettings()).generate_horoscope(birth).to_dict()


def test_complete_rule_report_has_all_life_topics_and_timing_context():
    chart = _chart()
    report = generate_complete_report(chart, "bn")
    data = report["data"]
    assert report["provider"] == "ABM Rule Engine"
    assert len(data["planetary_analysis"]) == 9
    assert len(data["house_analysis"]) == 12
    assert len(data["life_areas"]) >= 16
    topics = {item["key"]: item for item in data["requested_topic_analysis"]}
    assert set(topics) == {"personality", "career", "wealth", "marriage", "health", "children"}
    assert topics["career"]["houses"] == [10] and topics["career"]["karakas"] == ["Saturn", "Sun"]
    assert topics["wealth"]["houses"] == [2, 11] and topics["wealth"]["karakas"] == ["Jupiter"]
    assert topics["health"]["houses"] == [6, 8, 12]
    assert topics["marriage"]["houses"] == [7] and topics["marriage"]["karakas"] == ["Venus", "Jupiter"]
    assert topics["children"]["houses"] == [5] and topics["children"]["karakas"] == ["Jupiter"]
    assert "combined_dasha_transit_analysis" in data
    for topic in topics.values():
        for window in topic["dasha_windows"]:
            assert "transit_snapshot" in window
            assert "combined_relevance_score" in window
            assert window["transit_snapshot"]["Jupiter"]["house"] in range(1, 13)
    assert data["transit_analysis"]["positions"]["Jupiter"]["house"] in range(1, 13)
    assert data["current_dasha"]["mahadasha"] == chart["vimshottari"]["current"]["mahadasha"]
    assert all(item["period"] and item["interpretation"] and item["dates_basis"]
               for item in data["timing_outlook"])
    assert isinstance(data["chart_foundation"], str)
    assert isinstance(data["divisional_chart_analysis"], str)
    assert all(isinstance(item, str) for item in data["yoga_observations"])


def test_complete_rule_report_supports_english_and_bengali():
    chart = _chart()
    bn = generate_complete_report(chart, "bn")["data"]
    en = generate_complete_report(chart, "en")["data"]
    assert "লগ্ন" in bn["chart_foundation"]
    assert "Ascendant" in en["chart_foundation"]
    assert len(en["life_areas"]) == len(bn["life_areas"])
