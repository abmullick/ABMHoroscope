"""Constrained AI explanation of deterministic prediction_outlook results.

The model receives only the prediction_outlook output. It never receives a raw
birth chart and cannot create or modify Jyotish calculations, assessments,
timing windows, or forecast horizons.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any

from groq import Groq, APIStatusError, APIConnectionError, RateLimitError

logger = logging.getLogger("abm_horoscope.prediction_interpreter")
DEFAULT_MODEL = "openai/gpt-oss-120b"


class PredictionInterpretationError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _language_instruction(language: str) -> str:
    return {
        "en": "Write fluent, concise English only.",
        "bn": "Write natural, idiomatic Bengali using Bengali script only. Do not use English prose.",
        "both": "For every explanation, write English first, followed by its complete Bengali equivalent.",
    }[language]


def _validate_predictions(predictions: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(predictions, dict):
        raise ValueError("predictions must be an object")
    topics = predictions.get("life_areas")
    horizons = predictions.get("timing_outlook")
    expected_keys = {
        "education", "career_growth", "business", "foreign_travel", "investment",
        "property", "relationships", "family", "competition", "inheritance", "spirituality",
    }
    expected_periods = {
        "আগামী 1 বছরের সময়চিত্র", "আগামী 3 বছরের সময়চিত্র",
        "আগামী 5 বছরের সময়চিত্র", "আগামী 10 বছরের সময়চিত্র",
        "Next 1-year outlook", "Next 3-year outlook",
        "Next 5-year outlook", "Next 10-year outlook",
    }
    if not isinstance(topics, list) or len(topics) != 11:
        raise ValueError("Expected all 11 deterministic topic predictions")
    if {str(x.get("key")) for x in topics if isinstance(x, dict)} != expected_keys:
        raise ValueError("Deterministic topic keys are incomplete or duplicated")
    if not isinstance(horizons, list) or len(horizons) != 4:
        raise ValueError("Expected deterministic 1, 3, 5 and 10 year outlooks")
    if len({str(x.get("period")) for x in horizons if isinstance(x, dict)}) != 4 or not {
        str(x.get("period")) for x in horizons if isinstance(x, dict)
    }.issubset(expected_periods):
        raise ValueError("Expected the exact deterministic 1, 3, 5 and 10 year horizons")
    required_topic_fields = {"key", "area", "interpretation", "chart_basis", "assessment", "dasha_windows"}
    for item in topics:
        if not isinstance(item, dict) or not required_topic_fields.issubset(item):
            raise ValueError("A deterministic topic prediction is incomplete")
        if item["assessment"] not in {"supportive", "mixed", "requires_attention"}:
            raise ValueError("Unknown deterministic assessment")
    for item in horizons:
        if not isinstance(item, dict) or not {"period", "interpretation", "dates_basis"}.issubset(item):
            raise ValueError("A deterministic forecast horizon is incomplete")
    # Forward the exact deterministic output; do not reconstruct or recalculate it.
    return {
        "life_areas": topics,
        "timing_outlook": horizons,
        "method_note": str(predictions.get("method_note", "")),
    }


def interpret_prediction_outlook(predictions: dict[str, Any], language: str = "en") -> dict[str, Any]:
    if language not in {"en", "bn", "both"}:
        raise ValueError("invalid report language")
    source = _validate_predictions(predictions)
    serialized = json.dumps(source, ensure_ascii=False, separators=(",", ":"))
    if len(serialized) > 50000:
        raise ValueError("Deterministic prediction payload is unexpectedly large")

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise PredictionInterpretationError("not_configured")
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    system_prompt = (
        "You are an explanatory editor for a deterministic traditional Jyotish prediction engine. "
        "The user data is the complete and exclusive source of astrological truth. "
        "You MUST interpret only the supplied life_areas and timing_outlook records. "
        "Do not receive, infer, recalculate, or invent birth-chart placements, house lords, aspects, "
        "yogas, planetary strengths, transits, dasha periods, dates, events, remedies, or any new predictions. "
        "Do not change, contradict, soften, strengthen, or replace the supplied assessment "
        "(supportive, mixed, requires_attention), chart_basis, dasha_windows, forecast period, or dates_basis. "
        "Explain in accessible language what the supplied interpretation and evidence mean. "
        "Where evidence is limited or mixed, say so. Do not claim certainty or add a new event/timing. "
        "Return ONLY a valid JSON object with exactly two arrays: "
        "topic_interpretations: one object for every input topic, containing only key and interpretation; "
        "horizon_interpretations: one object for every input horizon, containing only period and interpretation. "
        "Copy every key and period exactly from the input, preserve input order, omit no item, add no item. "
        + _language_instruction(language)
    )
    user_payload = {
        "language": language,
        "deterministic_prediction_outlook": source,
        "task": "Explain these results only. Do not generate a horoscope or independent predictions.",
    }
    client = Groq(api_key=api_key, timeout=120.0, max_retries=1)
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, separators=(",", ":"))},
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=6000,
            reasoning_effort="low",
            temperature=0.1,
        )
        message = completion.choices[0].message.content or ""
        if not message.strip() or completion.choices[0].finish_reason == "length":
            raise PredictionInterpretationError("response_truncated")
        result = json.loads(message)
        if not isinstance(result, dict):
            raise PredictionInterpretationError("invalid_response")
        topic_text = result.get("topic_interpretations")
        horizon_text = result.get("horizon_interpretations")
        if not isinstance(topic_text, list) or not isinstance(horizon_text, list):
            raise PredictionInterpretationError("invalid_response_schema")
        expected_keys = [item["key"] for item in source["life_areas"]]
        expected_periods = [item["period"] for item in source["timing_outlook"]]
        if len(topic_text) != len(expected_keys) or any(
            not isinstance(item, dict) or set(item) != {"key", "interpretation"}
            for item in topic_text
        ) or [item["key"] for item in topic_text] != expected_keys:
            raise PredictionInterpretationError("topic_alignment_failed")
        if len(horizon_text) != len(expected_periods) or any(
            not isinstance(item, dict) or set(item) != {"period", "interpretation"}
            for item in horizon_text
        ) or [item["period"] for item in horizon_text] != expected_periods:
            raise PredictionInterpretationError("horizon_alignment_failed")
        if any(not isinstance(item.get("interpretation"), str) or not item["interpretation"].strip() for item in topic_text + horizon_text):
            raise PredictionInterpretationError("empty_interpretation")
        return {
            "provider": "Groq",
            "model": model,
            "language": language,
            "topic_interpretations": topic_text,
            "horizon_interpretations": horizon_text,
            "source": "prediction_outlook.py",
            "source_is_immutable": True,
        }
    except PredictionInterpretationError:
        raise
    except RateLimitError as exc:
        logger.warning("Groq rate limit while explaining deterministic predictions")
        raise PredictionInterpretationError("provider_rate_limited") from exc
    except APIStatusError as exc:
        status = getattr(exc, "status_code", None)
        logger.error("Groq prediction interpretation HTTP failure status=%s", status or "unknown")
        raise PredictionInterpretationError(f"provider_http_error_{status}" if status else "provider_http_error") from exc
    except APIConnectionError as exc:
        raise PredictionInterpretationError("provider_unreachable") from exc
    except (json.JSONDecodeError, KeyError, TypeError, IndexError) as exc:
        raise PredictionInterpretationError("invalid_provider_response") from exc
