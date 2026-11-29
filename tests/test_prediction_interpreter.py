from copy import deepcopy

import pytest

from backend.app.prediction_interpreter import _validate_predictions


def sample_predictions():
    return {
        "life_areas": [
            {
                "key": f"topic_{index}",
                "area": f"Topic {index}",
                "interpretation": "Deterministic result",
                "chart_basis": "Calculated basis",
                "assessment": "mixed",
                "dasha_windows": [],
            }
            for index in range(11)
        ],
        "timing_outlook": [
            {"period": f"Next {years}-year outlook", "interpretation": "Calculated period", "dates_basis": "Exact dates"}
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


def test_prediction_interpreter_rejects_unknown_assessment():
    predictions = sample_predictions()
    predictions["life_areas"][0]["assessment"] = "AI invented"
    with pytest.raises(ValueError):
        _validate_predictions(predictions)


def test_prediction_interpreter_does_not_accept_raw_chart_as_source():
    with pytest.raises(ValueError):
        _validate_predictions({"planets": [], "houses": []})
