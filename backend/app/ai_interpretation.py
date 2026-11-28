"""Groq-backed long-form Jyotish report; calculations remain deterministic and separate."""
from __future__ import annotations
import json
import logging
import os
from typing import Any
from groq import Groq, APIStatusError, APIConnectionError, RateLimitError

logger = logging.getLogger("abm_horoscope.ai")
GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"

class AIProviderError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code

def _chart_facts(chart: dict[str, Any]) -> dict[str, Any]:
    """Allow-list chart data; exclude identity, exact birth time and coordinates."""
    if not isinstance(chart, dict):
        raise ValueError("chart must be a JSON object")
    planets, houses, charts = chart.get("planets", []), chart.get("houses", []), chart.get("charts", {})
    dasha = chart.get("vimshottari", {})
    if not isinstance(planets, list) or not isinstance(houses, list) or not isinstance(charts, dict):
        raise ValueError("chart has an invalid structure")
    facts = {
        "calculation": {"engine_version": chart.get("engine_version"),
                        "ayanamsa_degrees": chart.get("ayanamsa_degrees"),
                        "settings": chart.get("settings", {})},
        "ascendant": chart.get("ascendant", {}),
        "janma_nakshatra": chart.get("nakshatra", {}),
        "planets": planets,
        "whole_sign_houses": houses,
        "divisional_charts": {key: charts[key] for key in ("D1", "D9", "D10", "D2", "D7") if key in charts},
        "vimshottari": {
            "system": dasha.get("system"), "birth_nakshatra": dasha.get("birth_nakshatra"),
            "starting_lord": dasha.get("starting_lord"),
            "balance_at_birth_years": dasha.get("balance_at_birth_years"),
            "mahadashas": dasha.get("mahadashas", []),
        } if isinstance(dasha, dict) else {},
    }
    if len(json.dumps(facts, ensure_ascii=False, separators=(",", ":"))) > 42000:
        raise ValueError("chart data is too large for interpretation")
    if not facts["ascendant"] or not planets or len(houses) != 12:
        raise ValueError("chart is missing essential calculated placements")
    return facts

def _language_instruction(language: str) -> str:
    return {
        "en": "Write all report content in fluent, clear English.",
        "bn": "Write all report content in natural, fluent Bengali script (বাংলা). Preserve standard Sanskrit Jyotish terms where useful and explain them in Bengali.",
        "both": "For EVERY heading and paragraph, write English first followed immediately by its complete Bengali equivalent. Never omit either language.",
    }[language]

def _validate_report(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise AIProviderError("invalid_model_schema")
    strings = ("executive_summary", "chart_foundation", "personality_and_temperament",
               "dasha_analysis", "overall_synthesis", "limitations")
    arrays = ("planetary_analysis", "house_analysis", "life_areas", "yoga_observations",
              "timing_outlook", "practical_guidance")
    if any(not isinstance(data.get(k), str) for k in strings):
        raise AIProviderError("invalid_model_schema")
    if any(not isinstance(data.get(k), list) for k in arrays):
        raise AIProviderError("invalid_model_schema")
    def text_items(key: str, limit: int, maxlen: int = 3200) -> list[str]:
        return [str(x)[:maxlen] for x in data[key][:limit]]
    def objects(key: str, required: tuple[str, ...], limit: int) -> list[dict[str, str]]:
        result = []
        for item in data[key][:limit]:
            if not isinstance(item, dict) or any(not isinstance(item.get(k), str) for k in required):
                raise AIProviderError("invalid_model_schema")
            result.append({k: item[k][:3200] for k in required})
        return result
    return {
        "executive_summary": data["executive_summary"][:6000],
        "chart_foundation": data["chart_foundation"][:5000],
        "personality_and_temperament": data["personality_and_temperament"][:5000],
        "planetary_analysis": objects("planetary_analysis", ("planet", "placement", "interpretation"), 9),
        "house_analysis": objects("house_analysis", ("house", "signification", "interpretation", "chart_basis"), 12),
        "life_areas": objects("life_areas", ("area", "interpretation", "chart_basis"), 8),
        "yoga_observations": text_items("yoga_observations", 12),
        "dasha_analysis": data["dasha_analysis"][:6500],
        "timing_outlook": objects("timing_outlook", ("period", "interpretation", "dates_basis"), 12),
        "overall_synthesis": data["overall_synthesis"][:5000],
        "practical_guidance": text_items("practical_guidance", 12, 1800),
        "limitations": data["limitations"][:3500],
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
        "You are the long-form traditional Vedic Jyotish report writer for ABM Horoscope. "
        "All supplied placements, signs, houses, divisional chart values and Dasha dates are immutable "
        "outputs of a separate Swiss Ephemeris-based calculation engine. Never recalculate, change or invent them. "
        "Write a substantial, detailed, readable personal report, not a short summary. Use the whole-sign house "
        "list and supplied D1/D9/D10/D2/D7 data. Give a careful reading of the Moon's birth Nakshatra and Pada. "
        "Explain Navamsa (D9) as a supplementary traditional lens and Dasamsa (D10) as a career-related lens, "
        "without treating either as a standalone verdict. Compare relevant D1 and divisional placements explicitly. "
        "Explain the reasoning and name the chart factors behind each "
        "interpretation. Cover all 9 supplied planets, all 12 houses individually, and life areas including career, "
        "finances, relationships/marriage, family, education/learning, health/wellbeing and spiritual interests "
        "where relevant. Do not make deterministic medical, financial, legal or fatalistic claims. "
        "Do not claim Shadbala, Ashtakavarga, exact Yoga, combustion, aspects, planetary war, or other calculations "
        "unless the necessary computed values and rule conditions are explicitly present in the supplied data. "
        "For yoga_observations, list only combinations whose full conditions can be verified from the supplied "
        "placements; otherwise explicitly say that a formal yoga assessment requires additional rules/data. "
        "For strengths_and_challenges, show supporting and balancing chart factors; do not label a planet strong or weak "
        "without a formal strength calculation. Include a methodology note describing what was and was not computed. "
        "For timing_outlook, use only the actual supplied Vimshottari period dates; do not predict events or "
        "fabricate dates. Clearly distinguish chart facts, traditional interpretation and uncertainty. "
        "Never invent Sanskrit quotations, scripture references, remedies or citations. Offer practical, non-harmful "
        "reflection rather than expensive rituals or prescriptions. Interpretations are cultural/belief-based, "
        "not scientifically established predictions. If data is insufficient, say so rather than filling gaps. "
        "Return ONLY valid JSON with keys: executive_summary (string), chart_foundation (string), nakshatra_analysis (string), "
        "personality_and_temperament (string), divisional_chart_analysis (string), strengths_and_challenges (array of {theme,supporting_factors,balancing_factors,interpretation}), planetary_analysis (array of {planet,placement,interpretation}), "
        "house_analysis (array of 12 {house,signification,interpretation,chart_basis}), "
        "life_areas (array of {area,interpretation,chart_basis}), yoga_observations (array of strings), "
        "dasha_analysis (string), timing_outlook (array of {period,interpretation,dates_basis}), "
        "overall_synthesis (string), practical_guidance (array of strings), limitations (string)."
    )
    user = {"language_instruction": _language_instruction(language), "report_depth": "comprehensive",
            "focus": focus, "user_question": question[:1200], "calculated_chart_facts": facts}
    client = Groq(api_key=api_key, timeout=120.0, max_retries=2)
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=10500,
            temperature=0.25,
        )
        choice = completion.choices[0]
        content = choice.message.content or ""
        if not content.strip():
            raise AIProviderError("empty_provider_response")
        report = _validate_report(json.loads(content))
        if choice.finish_reason == "length":
            raise AIProviderError("report_truncated")
    except RateLimitError as exc:
        logger.warning("Groq rate limit: status=%s", getattr(exc, "status_code", None))
        raise AIProviderError("provider_rate_limited") from exc
    except APIStatusError as exc:
        # Match the Groq SDK integration used by the retirement planner.
        # Log only provider response text; never log the API key or request headers.
        try:
            body = getattr(exc, "body", None)
            if isinstance(body, dict):
                detail = body.get("error", {}).get("message") or json.dumps(body, ensure_ascii=False)
            else:
                detail = getattr(getattr(exc, "response", None), "text", "") or str(exc)
        except Exception:
            detail = "Provider did not return a readable error"
        logger.warning("Groq SDK rejected request: HTTP %s: %s",
                       getattr(exc, "status_code", "unknown"), str(detail)[:700])
        raise AIProviderError("provider_http_error") from exc
    except APIConnectionError as exc:
        logger.warning("Groq SDK connection failure: %s", type(exc).__name__)
        raise AIProviderError("provider_unreachable") from exc
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise AIProviderError("invalid_provider_response") from None
    return {"provider": "Groq", "model": model, "language": language,
            "report_version": "3.0", "interpretation": report,
            "disclaimer": "Astrological interpretations are traditional and belief-based, not scientifically established predictions."}
