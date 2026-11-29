"""AI explanation layer for deterministic prediction_outlook results only.

The model receives no natal chart, planetary placements, raw dasha tree or free-form
user question. It can explain the supplied deterministic assessments, never replace
or extend them with new astrological claims.
"""
from __future__ import annotations
import json
import logging
import os
from typing import Any
from groq import Groq, APIStatusError, APIConnectionError, RateLimitError

logger = logging.getLogger("abm_horoscope.prediction_ai")
EXPECTED_TOPICS = {
    "education", "career_growth", "business", "foreign_travel", "investment",
    "property", "relationships", "family", "competition", "inheritance", "spirituality",
}
EXPECTED_HORIZONS = {
    "আগামী 1 বছরের সময়চিত্র", "আগামী 3 বছরের সময়চিত্র",
    "আগামী 5 বছরের সময়চিত্র", "আগামী 10 বছরের সময়চিত্র",
    "Next 1-year outlook", "Next 3-year outlook",
    "Next 5-year outlook", "Next 10-year outlook",
}
DEFAULT_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODEL = "openai/gpt-oss-20b"


class PredictionAIError(RuntimeError):
    pass


def _validate_predictions(predictions: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    if not isinstance(predictions, dict):
        raise ValueError("Deterministic predictions are required")
    topics = predictions.get("life_areas")
    horizons = predictions.get("timing_outlook")
    if not isinstance(topics, list) or not isinstance(horizons, list):
        raise ValueError("Prediction topics and time horizons are required")
    topic_keys = {str(x.get("key")) for x in topics if isinstance(x, dict)}
    horizon_names = {str(x.get("period")) for x in horizons if isinstance(x, dict)}
    if topic_keys != EXPECTED_TOPICS or len(topics) != len(EXPECTED_TOPICS):
        raise ValueError("The deterministic engine must supply all 11 expected topics")
    if len(horizons) != 4 or not horizon_names.issubset(EXPECTED_HORIZONS):
        raise ValueError("The deterministic engine must supply 1, 3, 5 and 10 year horizons")
    compact_topics = []
    for item in topics:
        if item.get("assessment") not in {"supportive", "mixed", "requires_attention"}:
            raise ValueError("Invalid deterministic assessment")
        compact_topics.append({
            "key": item["key"], "area": item.get("area", ""),
            "assessment": item["assessment"],
            "interpretation": item.get("interpretation", ""),
            "chart_basis": item.get("chart_basis", ""),
            "dasha_windows": [
                {k: w.get(k) for k in ("mahadasha", "antardasha", "start_date_utc", "end_date_utc")}
                for w in item.get("dasha_windows", [])[:8] if isinstance(w, dict)
            ],
        })
    compact_horizons = [
        {"period": x["period"], "interpretation": x.get("interpretation", ""),
         "dates_basis": x.get("dates_basis", "")}
        for x in horizons
    ]
    return compact_topics, compact_horizons


def interpret_deterministic_predictions(predictions: dict[str, Any], language: str = "bn") -> dict:
    if language not in {"en", "bn", "both"}:
        raise ValueError("Invalid report language")
    topics, horizons = _validate_predictions(predictions)
    language_rule = {
        "bn": "Write every explanation in natural Bengali script only.",
        "en": "Write every explanation in fluent English only.",
        "both": "For every explanation, write English followed by its full Bengali translation.",
    }[language]
    payload = {"topics": topics, "horizons": horizons}
    system = (
        "You are an explanatory assistant for a deterministic traditional Jyotish engine. "
        "The supplied JSON is the complete and exclusive source of astrological conclusions. "
        "Explain what each supplied assessment and its chart_basis mean in clear, useful language. "
        "You MUST preserve every topic key, assessment, period label, date and dasha window exactly. "
        "Do not calculate, infer or introduce any planet, house, yoga, aspect, transit, strength, "
        "dasha, date, event, remedy, probability, prediction or life outcome not explicitly present "
        "in the supplied input. Do not upgrade or downgrade supportive/mixed/requires_attention. "
        "Do not turn a general indication into a definite event. If evidence is limited, say so. "
        "For horizons, explain only the supplied period sequence and its stated limitations. "
        "Return ONLY JSON with exactly two arrays: topics [{key, explanation}] and "
        "horizons [{period, explanation}]. Include every input item exactly once, in input order. "
        + language_rule
    )
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    fallback = os.getenv("GROQ_FALLBACK_MODEL", FALLBACK_MODEL).strip() or FALLBACK_MODEL
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        raise PredictionAIError("AI interpretation is not configured")
    client = Groq(api_key=key, timeout=120.0, max_retries=1)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps({"language": language, "deterministic_results": payload}, ensure_ascii=False, separators=(",", ":"))},
    ]

    def call(model_name: str):
        completion = client.chat.completions.create(
            model=model_name, messages=messages,
            response_format={"type": "json_object"},
            max_completion_tokens=6000, reasoning_effort="low", temperature=0.1,
        )
        content = completion.choices[0].message.content or ""
        if not content.strip() or completion.choices[0].finish_reason == "length":
            raise PredictionAIError("AI explanation was incomplete")
        data = json.loads(content)
        if not isinstance(data, dict) or set(data) != {"topics", "horizons"}:
            raise PredictionAIError("AI returned an invalid explanation structure")
        got_topics = data["topics"]
        got_horizons = data["horizons"]
        if not isinstance(got_topics, list) or not isinstance(got_horizons, list):
            raise PredictionAIError("AI returned invalid explanation lists")
        if [x.get("key") for x in got_topics if isinstance(x, dict)] != [x["key"] for x in topics]:
            raise PredictionAIError("AI changed or omitted deterministic topic keys")
        if [x.get("period") for x in got_horizons if isinstance(x, dict)] != [x["period"] for x in horizons]:
            raise PredictionAIError("AI changed or omitted deterministic time periods")
        for item in got_topics:
            if set(item) != {"key", "explanation"} or not isinstance(item["explanation"], str):
                raise PredictionAIError("AI returned an invalid topic explanation")
        for item in got_horizons:
            if set(item) != {"period", "explanation"} or not isinstance(item["explanation"], str):
                raise PredictionAIError("AI returned an invalid horizon explanation")
        return {"provider": "Groq", "model": model_name, "language": language,
                "topics": got_topics, "horizons": got_horizons,
                "source": "prediction_outlook.py"}

    try:
        return call(model)
    except (APIStatusError, APIConnectionError, RateLimitError, json.JSONDecodeError, PredictionAIError) as exc:
        if fallback == model:
            if isinstance(exc, PredictionAIError): raise
            raise PredictionAIError("AI provider request failed") from exc
        logger.warning("Primary prediction explanation model failed; trying fallback: %s", str(exc)[:300])
        try:
            return call(fallback)
        except Exception as fallback_exc:
            logger.exception("Prediction explanation fallback failed")
            if isinstance(fallback_exc, PredictionAIError): raise
            raise PredictionAIError("AI provider request failed") from fallback_exc
