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
    assert len(data["life_areas"]) >= 27
    topics = {item["key"]: item for item in data["requested_topic_analysis"]}
    assert set(topics) == {"personality", "career", "wealth", "marriage", "health", "children"}
    assert topics["career"]["houses"] == [10] and topics["career"]["karakas"] == ["Saturn", "Sun"]
    assert topics["wealth"]["houses"] == [2, 11] and topics["wealth"]["karakas"] == ["Jupiter"]
    assert topics["health"]["houses"] == [6, 8, 12]
    assert topics["marriage"]["houses"] == [7] and topics["marriage"]["karakas"] == ["Venus", "Jupiter"]
    assert topics["children"]["houses"] == [5] and topics["children"]["karakas"] == ["Jupiter"]
    prediction_keys = {item["key"] for item in data["life_areas"] if item.get("key")}
    assert {"education", "career_growth", "business", "foreign_travel", "investment",
            "property", "relationships", "family", "competition", "inheritance",
            "spirituality", "health", "children"}.issubset(prediction_keys)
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
    horizon_items = [item for item in data["timing_outlook"] if "বছরের" in item["period"]]
    assert len(horizon_items) == 4
    for horizon in horizon_items:
        assert isinstance(horizon["evidence"], list)
        for period in horizon["evidence"]:
            assert period["mahadasha_lord_profile"]["planet"] == period["mahadasha"]
            assert period["antardasha_lord_profile"]["planet"] == period["antardasha"]
            assert "owned_houses" in period["mahadasha_lord_profile"]
            assert "functional_role" in period["antardasha_lord_profile"]
            assert "direct_topic_connections" in period["mahadasha_lord_profile"]
            assert period["start_date_utc"] and period["end_date_utc"]
    assert {item["period"] for item in data["timing_outlook"] if "year" in item["period"] or "বছরের" in item["period"]} >= {
        "আগামী 1 বছরের সময়চিত্র", "আগামী 3 বছরের সময়চিত্র",
        "আগামী 5 বছরের সময়চিত্র", "আগামী 10 বছরের সময়চিত্র"
    }
    assert isinstance(data["chart_foundation"], str)
    assert isinstance(data["divisional_chart_analysis"], str)
    assert all(isinstance(item, str) for item in data["yoga_observations"])
    assert "নিশ্চিত ভবিষ্যৎ" in data["prediction_method_note"]


def test_complete_rule_report_supports_english_and_bengali():
    chart = _chart()
    bn = generate_complete_report(chart, "bn")["data"]
    en = generate_complete_report(chart, "en")["data"]
    assert "লগ্ন" in bn["chart_foundation"]
    assert "Ascendant" in en["chart_foundation"]
    assert len(en["life_areas"]) == len(bn["life_areas"])
    assert any(item["area"] == "foreign travel, overseas work and settlement" for item in en["life_areas"])
    assert any(item["area"] == "বিদেশযাত্রা, বিদেশে কাজ ও প্রবাস" for item in bn["life_areas"])
