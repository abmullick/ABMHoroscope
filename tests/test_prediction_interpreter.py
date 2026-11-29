from copy import deepcopy

import pytest

from backend.app.prediction_interpreter import _validate_predictions

TOPIC_KEYS = [
    "education", "career_growth", "business", "foreign_travel", "investment",
    "property", "relationships", "family", "competition", "inheritance", "spirituality", "health", "children",
]


def sample_predictions():
    return {
        "life_areas": [
            {
                "key": key,
                "area": key.replace("_", " ").title(),
                "interpretation": "Deterministic result",
                "chart_basis": "Calculated basis",
                "assessment": "mixed",
                "dasha_windows": [],
            }
            for key in TOPIC_KEYS
        ],
        "timing_outlook": [
            {
                "period": f"Next {years}-year outlook",
                "interpretation": "Calculated period",
                "dates_basis": "Exact dates",
                "evidence": [{
                    "mahadasha": "Jupiter", "antardasha": "Saturn",
                    "start_date_utc": "2026-01-01T00:00:00Z",
                    "end_date_utc": "2027-01-01T00:00:00Z",
                    "connected_topics": ["career_growth"],
                    "mahadasha_lord_profile": {
                        "planet": "Jupiter", "available": True, "owned_houses": [9, 12],
                        "functional_role": "trikona_lord", "placement_house": 4,
                        "dignity": "ordinary", "direct_topic_connections": [],
                        "natural_significator_for": ["education"],
                    },
                    "antardasha_lord_profile": {
                        "planet": "Saturn", "available": True, "owned_houses": [10, 11],
                        "functional_role": "mixed_or_kendra_lord", "placement_house": 6,
                        "dignity": "ordinary",
                        "direct_topic_connections": [{"topic": "career_growth", "connection": "house_lordship", "houses": [10, 11]}],
                        "natural_significator_for": ["career_growth"],
                    },
                }],
            }
            for years in (1, 3, 5, 10)
        ],
        "method_note": "Rule-based source",
    }


def test_prediction_interpreter_accepts_exact_engine_output_without_rewriting():
    predictions = sample_predictions()
    validated = _validate_predictions(predictions)
    assert validated["life_areas"] is predictions["life_areas"]
    assert validated["timing_outlook"] is predictions["timing_outlook"]
    assert validated["method_note"] == "Rule-based source"


@pytest.mark.parametrize("field", ["life_areas", "timing_outlook"])
def test_prediction_interpreter_rejects_incomplete_engine_output(field):
    predictions = sample_predictions()
    predictions[field] = predictions[field][:-1]
    with pytest.raises(ValueError):
        _validate_predictions(predictions)


def test_prediction_interpreter_rejects_duplicate_or_unknown_topic_keys():
    predictions = sample_predictions()
    predictions["life_areas"][-1]["key"] = predictions["life_areas"][0]["key"]
    with pytest.raises(ValueError):
        _validate_predictions(predictions)


def test_prediction_interpreter_rejects_unknown_assessment():
    predictions = sample_predictions()
    predictions["life_areas"][0]["assessment"] = "AI invented"
    with pytest.raises(ValueError):
        _validate_predictions(predictions)


def test_prediction_interpreter_does_not_accept_raw_chart_as_source():
    with pytest.raises(ValueError):
        _validate_predictions({"planets": [], "houses": []})


def test_prediction_interpreter_rejects_horizon_without_natal_lord_profiles():
    predictions = sample_predictions()
    predictions["timing_outlook"][0]["evidence"] = [{
        "mahadasha": "Jupiter", "antardasha": "Saturn",
        "start_date_utc": "2026-01-01T00:00:00Z",
        "end_date_utc": "2027-01-01T00:00:00Z",
        "connected_topics": ["career_growth"],
    }]
    with pytest.raises(ValueError, match="natal dasha-lord evidence"):
        _validate_predictions(predictions)
