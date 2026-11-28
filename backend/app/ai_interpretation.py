"""Groq-backed interpretation adapter; calculation logic stays in jyotish_engine."""
from __future__ import annotations

import json
import logging
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger("abm_horoscope.ai")

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"


class AIProviderError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _chart_facts(chart: dict[str, Any]) -> dict[str, Any]:
    """Allow-list astrological facts; never forward names, birth time or coordinates."""
    if not isinstance(chart, dict):
        raise ValueError("chart must be a JSON object")
    planets = chart.get("planets", [])
    houses = chart.get("houses", [])
    charts = chart.get("charts", {})
    dasha = chart.get("vimshottari", {})
    if not isinstance(planets, list) or not isinstance(houses, list) or not isinstance(charts, dict):
        raise ValueError("chart has an invalid structure")
    facts = {
        "calculation": {
            "engine_version": chart.get("engine_version"),
            "ayanamsa_degrees": chart.get("ayanamsa_degrees"),
            "settings": chart.get("settings", {}),
        },
        "ascendant": chart.get("ascendant", {}),
        "janma_nakshatra": chart.get("nakshatra", {}),
        "planets": planets,
        "houses": houses,
        "divisional_charts": {key: charts[key] for key in ("D1", "D9", "D10") if key in charts},
        "vimshottari": {
            "system": dasha.get("system"),
            "birth_nakshatra": dasha.get("birth_nakshatra"),
            "starting_lord": dasha.get("starting_lord"),
            "balance_at_birth_years": dasha.get("balance_at_birth_years"),
            "mahadashas": dasha.get("mahadashas", []),
        } if isinstance(dasha, dict) else {},
    }
    encoded = json.dumps(facts, ensure_ascii=False, separators=(",", ":"))
    if len(encoded) > 30000:
        raise ValueError("chart data is too large for interpretation")
    if not facts["ascendant"] or not facts["planets"]:
        raise ValueError("chart is missing essential calculated placements")
    return facts


def _language_instruction(language: str) -> str:
    return {
        "en": "Write the entire response in clear English.",
        "bn": "Write the entire response in natural, fluent Bengali (বাংলা). Keep standard Sanskrit Jyotish terms where appropriate and explain them in Bengali.",
        "both": "For every section, provide English first and then its Bengali equivalent. Do not omit either language.",
    }[language]


def _parse_content(content: str) -> dict[str, Any]:
    try:
        data = json.loads(content)
    except (TypeError, json.JSONDecodeError) as exc:
        raise AIProviderError("invalid_model_json") from exc
    required = ("overview", "key_themes", "dasha_context", "practical_guidance", "limitations")
    if not isinstance(data, dict) or any(key not in data for key in required):
        raise AIProviderError("invalid_model_schema")
    if not isinstance(data["overview"], str) or not isinstance(data["key_themes"], list):
        raise AIProviderError("invalid_model_schema")
    if not isinstance(data["dasha_context"], str) or not isinstance(data["practical_guidance"], list) or not isinstance(data["limitations"], str):
        raise AIProviderError("invalid_model_schema")
    themes = []
    for item in data["key_themes"][:8]:
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) for k in ("area", "interpretation", "chart_factors")):
            raise AIProviderError("invalid_model_schema")
        themes.append({k: item[k][:2500] for k in ("area", "interpretation", "chart_factors")})
    return {
        "overview": data["overview"][:5000],
        "key_themes": themes,
        "dasha_context": data["dasha_context"][:5000],
        "practical_guidance": [str(item)[:1200] for item in data["practical_guidance"][:8]],
        "limitations": data["limitations"][:2500],
    }


def interpret_chart(chart: dict[str, Any], language: str = "en",
                    focus: str = "general", question: str = "") -> dict[str, Any]:
    if language not in {"en", "bn", "both"}:
        raise ValueError("language must be en, bn or both")
    facts = _chart_facts(chart)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise AIProviderError("not_configured")
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    system = (
        "You are the interpretation layer of ABM Horoscope, a Vedic Jyotish application. "
        "The supplied chart facts were calculated separately by Swiss Ephemeris and ABM's deterministic engine. "
        "Treat them as immutable source data. Never recalculate, correct, infer or invent planetary positions, "
        "houses, divisional placements, nakshatras or Dasha dates. Do not claim a Yoga exists unless its complete "
        "conditions are explicitly verifiable from supplied facts; if not verified, say so. Do not invent scripture, "
        "shloka, citations, remedies, certainty or external facts. Explain traditional interpretations as cultural "
        "and belief-based, not scientifically established predictions. Distinguish chart facts from interpretation. "
        "Be balanced, specific to the supplied factors, avoid fatalistic claims, and explicitly note missing data. "
        "Return ONLY valid JSON with keys: overview (string), key_themes (array of objects with area, interpretation, "
        "chart_factors strings), dasha_context (string), practical_guidance (array of strings), limitations (string)."
    )
    user = {
        "language_instruction": _language_instruction(language),
        "focus": focus,
        "user_question": question[:1200],
        "calculated_chart_facts": facts,
    }
    payload = {
        "model": model,
        "temperature": 0.25,
        "max_tokens": 2200,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        ],
    }
    request = Request(
        GROQ_ENDPOINT,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
        content = result["choices"][0]["message"]["content"]
        parsed = _parse_content(content)
    except HTTPError as exc:
        # Do not expose provider response bodies or credentials to clients.
        logger.warning("Groq returned HTTP %s", exc.code)
        raise AIProviderError("provider_http_error") from exc
    except (URLError, TimeoutError, OSError):
        raise AIProviderError("provider_unreachable") from None
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise AIProviderError("invalid_provider_response") from None
    return {
        "provider": "Groq",
        "model": model,
        "language": language,
        "interpretation": parsed,
        "disclaimer": "Astrological interpretations are traditional and belief-based, not scientifically established predictions.",
    }
