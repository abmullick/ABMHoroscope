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
        "health", "children", "marriage", "love_life", "financials", "wealth_accumulation", "income",
    }
    expected_periods = {
        "আগামী 1 বছরের সময়চিত্র", "আগামী 3 বছরের সময়চিত্র",
        "আগামী 5 বছরের সময়চিত্র", "আগামী 10 বছরের সময়চিত্র",
        "Next 1-year outlook", "Next 3-year outlook",
        "Next 5-year outlook", "Next 10-year outlook",
    }
    if not isinstance(topics, list) or len(topics) != 18:
        raise ValueError("Expected all 18 deterministic topic predictions")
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
        if not isinstance(item, dict) or not {"period", "interpretation", "dates_basis", "evidence"}.issubset(item):
            raise ValueError("A deterministic forecast horizon is incomplete")
        if not isinstance(item["evidence"], list):
            raise ValueError("Forecast horizon evidence must be a list")
        for period in item["evidence"]:
            required_period_fields = {
                "mahadasha", "antardasha", "start_date_utc", "end_date_utc",
                "mahadasha_lord_profile", "antardasha_lord_profile", "connected_topics",
            }
            if not isinstance(period, dict) or not required_period_fields.issubset(period):
                raise ValueError("Forecast horizon is missing natal dasha-lord evidence")
            for profile_key in ("mahadasha_lord_profile", "antardasha_lord_profile"):
                profile = period[profile_key]
                if not isinstance(profile, dict) or not {
                    "planet", "available", "owned_houses", "functional_role",
                    "placement_house", "dignity", "direct_topic_connections",
                    "natural_significator_for",
                }.issubset(profile):
                    raise ValueError("A dasha-lord natal profile is incomplete")
    # Forward the exact deterministic output; do not reconstruct or recalculate it.
    return {
        "life_areas": topics,
        "timing_outlook": horizons,
        "method_note": str(predictions.get("method_note", "")),
    }


def interpret_prediction_outlook(predictions: dict[str, Any], language: str = "en", selected_topic_key: str | None = None, selected_horizon_period: str | None = None) -> dict[str, Any]:
    if language not in {"en", "bn", "both"}:
        raise ValueError("invalid report language")
    source = _validate_predictions(predictions)
    if selected_topic_key is not None and selected_horizon_period is not None:
        raise ValueError("Select either one topic or one forecast period, not both")
    if selected_topic_key is not None:
        matches = [item for item in source["life_areas"] if item["key"] == selected_topic_key]
        if len(matches) != 1:
            raise ValueError("Unknown deterministic topic key")
        source = {"life_areas": matches, "timing_outlook": [], "method_note": source["method_note"]}
    if selected_horizon_period is not None:
        matches = [item for item in source["timing_outlook"] if item["period"] == selected_horizon_period]
        if len(matches) != 1:
            raise ValueError("Unknown deterministic forecast period")
        source = {"life_areas": [], "timing_outlook": matches, "method_note": source["method_note"]}
    # Large forecast horizons are processed in bounded evidence batches below.
    # Do not reject an otherwise valid 1/3/5/10-year report because its combined
    # serialized evidence is larger than a single provider request.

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
        "Interpret the supplied calculations in context and explain their practical significance in clear, natural language. Consider the available chart factors and timing evidence together, including relevant relationships, supporting indications, limitations and uncertainty. Use only information present in the supplied records, distinguish direct evidence from weaker associations, and do not assume that a planet or period is favourable or challenging merely from its name. If the available evidence does not support a clear conclusion, state that plainly. "
        "Where evidence is limited or mixed, say so. Do not claim certainty or add a new event/timing. "
        "Return ONLY a valid JSON object with exactly two arrays: "
        "topic_interpretations: one object for every input topic, containing only key and interpretation; "
        "horizon_interpretations: one object for every input horizon, containing only period and interpretation. "
        "Copy every key and period exactly from the input, preserve input order, omit no item, add no item. "
        + _language_instruction(language)
    )
    client = Groq(api_key=api_key, timeout=120.0, max_retries=1)

    def explain_batch(kind: str, records: list[dict[str, Any]]) -> list[dict[str, str]]:
        # Keep provider requests small: some charts contain many exact dasha windows.
        # Splitting changes only transport size; every deterministic record is sent intact.
        # Send only decision-relevant evidence. The deterministic source remains
        # unchanged; trimming duplicate prose reduces input tokens and focuses the model.
        if kind == "topics":
            compact_records = [{
                "key": item["key"],
                "area": item["area"],
                "assessment": item["assessment"],
                "evidence": item.get("evidence", [])[:5],
                "dasha_windows": item.get("dasha_windows", [])[:3],
            } for item in records]
            compact_source = {"life_areas": compact_records, "timing_outlook": []}
        else:
            compact_records = [{
                "period": item["period"],
                "dates_basis": item["dates_basis"],
                "evidence": item.get("evidence", []),
            } for item in records]
            compact_source = {"life_areas": [], "timing_outlook": compact_records}
        user_payload = {
            "language": language,
            "deterministic_prediction_outlook": compact_source,
            "task": "Explain only these records; do not create predictions.",
        }
        batch_prompt = (
            "Provide a balanced, evidence-based interpretation of each supplied record. "
            "Bring together the relevant information naturally, explaining what the available evidence suggests "
            "and what it does not establish. Avoid generic statements, unsupported assumptions and repetition. "
            "Keep the interpretation proportionate to the strength and completeness of the supplied evidence. "
            "Do not add facts, calculations, events, dates or recommendations that are not in the input. "
            "For forecast periods, use the supplied chronology and context as a whole and explain meaningful "
            "patterns or changes without forcing a positive or negative conclusion. Preserve all source assessments "
            "and dates exactly. "
            "Return only JSON with one array named "
            + ("topic_interpretations" if kind == "topics" else "horizon_interpretations")
            + ". Each item must contain exactly "
            + ('key and interpretation; copy each key exactly and preserve order.' if kind == "topics"
               else 'period and interpretation; copy each period exactly and preserve order.')
            + " Include every input record exactly once. " + _language_instruction(language)
        )
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": batch_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, separators=(",", ":"))},
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=900 if kind == "topics" else 1800,
            reasoning_effort="low",
            temperature=0.1,
        )
        message = completion.choices[0].message.content or ""
        if not message.strip() or completion.choices[0].finish_reason == "length":
            raise PredictionInterpretationError("response_truncated")
        result = json.loads(message)
        field = "topic_interpretations" if kind == "topics" else "horizon_interpretations"
        identity = "key" if kind == "topics" else "period"
        expected = [item[identity] for item in records]

        # OpenAI-compatible providers/models may wrap the requested array under
        # a different JSON key, or return the single requested record directly.
        # Since horizon requests contain exactly one identified period, safely
        # restore that identity when the model returns only its explanation.
        items = result.get(field) if isinstance(result, dict) else None
        if not isinstance(items, list) and isinstance(result, dict):
            for candidate in ("interpretations", "results", "items", "data"):
                value = result.get(candidate)
                if isinstance(value, list):
                    items = value
                    break
        if not isinstance(items, list) and isinstance(result, list):
            items = result
        if not isinstance(items, list) and len(records) == 1 and isinstance(result, dict):
            for text_key in ("interpretation", "explanation", "text", "summary", "content"):
                if isinstance(result.get(text_key), str) and result[text_key].strip():
                    items = [result]
                    break

        if not isinstance(items, list):
            logger.warning(
                "AI interpretation schema mismatch kind=%s keys=%s expected_records=%d actual_type=%s finish_reason=%s",
                kind, sorted(result.keys()) if isinstance(result, dict) else type(result).__name__,
                len(records), type(items).__name__, completion.choices[0].finish_reason,
            )
            raise PredictionInterpretationError("invalid_response_schema")

        # A singleton horizon call can occasionally receive several objects,
        # or an object whose period label was omitted. Recover only an unambiguous
        # non-empty explanation; never combine unrelated records or guess a period.
        if len(records) == 1 and len(items) != 1:
            candidates = []
            for item in items:
                if not isinstance(item, dict):
                    continue
                explanation = item.get("interpretation") or item.get("explanation") or item.get("text")
                supplied_identity = item.get(identity)
                if isinstance(explanation, str) and explanation.strip() and (
                    supplied_identity is None or supplied_identity == expected[0]
                ):
                    candidates.append(explanation.strip())
            if len(candidates) == 1:
                items = [{identity: expected[0], "interpretation": candidates[0]}]
            elif len(candidates) > 1:
                # Multiple fragments for the same requested period are safe to
                # combine in returned order, as the request contains one period.
                items = [{identity: expected[0], "interpretation": "\\n\\n".join(candidates)}]
            else:
                logger.warning(
                    "AI interpretation schema mismatch kind=%s keys=%s array_length=%d item_shapes=%s expected_records=%d finish_reason=%s",
                    kind, sorted(result.keys()) if isinstance(result, dict) else type(result).__name__,
                    len(items), [
                        sorted(item.keys()) if isinstance(item, dict) else type(item).__name__
                        for item in items[:4]
                    ], len(records), completion.choices[0].finish_reason,
                )
                raise PredictionInterpretationError("invalid_response_schema")
        elif len(items) != len(records):
            logger.warning(
                "AI interpretation schema mismatch kind=%s keys=%s array_length=%d item_shapes=%s expected_records=%d finish_reason=%s",
                kind, sorted(result.keys()) if isinstance(result, dict) else type(result).__name__,
                len(items), [
                    sorted(item.keys()) if isinstance(item, dict) else type(item).__name__
                    for item in items[:4]
                ], len(records), completion.choices[0].finish_reason,
            )
            raise PredictionInterpretationError("invalid_response_schema")

        normalized = []
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                raise PredictionInterpretationError("invalid_response_schema")
            explanation = item.get("interpretation") or item.get("explanation") or item.get("text")
            if not isinstance(explanation, str) or not explanation.strip():
                raise PredictionInterpretationError("invalid_response_schema")
            supplied_identity = item.get(identity)
            if supplied_identity is not None and supplied_identity != expected[index]:
                raise PredictionInterpretationError("record_alignment_failed")
            normalized.append({identity: expected[index], "interpretation": explanation.strip()})
        return normalized

    try:
        topic_results = []
        # Three topics per request; no source fields are dropped or summarized.
        for offset in range(0, len(source["life_areas"]), 3):
            topic_results.extend(explain_batch("topics", source["life_areas"][offset:offset + 3]))
        horizon_results = []
        # Each horizon is interpreted across ALL of its chronological dasha pairs.
        # Bounded batches prevent long 5/10-year timelines from exceeding provider
        # context/output limits. Their interpretations are combined in source order,
        # preserving one user-facing explanation per requested horizon.
        for horizon in source["timing_outlook"]:
            evidence = horizon.get("evidence", [])
            if not evidence:
                horizon_results.extend(explain_batch("horizons", [horizon]))
                continue
            chunk_size = 5
            parts = []
            for offset in range(0, len(evidence), chunk_size):
                chunk = {
                    **horizon,
                    "evidence": evidence[offset:offset + chunk_size],
                }
                explained = explain_batch("horizons", [chunk])
                parts.append(explained[0]["interpretation"])
            horizon_results.append({
                "period": horizon["period"],
                "interpretation": "\n\n".join(parts),
            })
        return {
            "provider": "Groq",
            "model": model,
            "language": language,
            "topic_interpretations": topic_results,
            "horizon_interpretations": horizon_results,
            "source": "prediction_outlook.py",
            "source_is_immutable": True,
            "selected_topic_key": selected_topic_key,
            "selected_horizon_period": selected_horizon_period,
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
