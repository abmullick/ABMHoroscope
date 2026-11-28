"""Stage-based Groq report generation for ABM Horoscope."""
from __future__ import annotations
import json, logging, os
from typing import Any
from groq import Groq, APIStatusError, APIConnectionError, RateLimitError
logger = logging.getLogger("abm_horoscope.ai")
DEFAULT_MODEL = "openai/gpt-oss-120b"
STAGES = ("overview", "planets", "houses", "life_areas", "dasha", "synthesis")
STAGE_TOKENS = {"overview":1800,"planets":1800,"houses":2200,"life_areas":1800,"dasha":1800,"synthesis":1400}
class AIProviderError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code); self.code = code
def _language_instruction(language: str) -> str:
    return {"en":"Write fluent English.","bn":"Write natural Bengali script and explain Sanskrit Jyotish terms in Bengali.","both":"For every paragraph, write English followed by its complete Bengali equivalent."}[language]
def _facts_for_stage(chart: dict[str, Any], stage: str) -> dict[str, Any]:
    if not isinstance(chart,dict): raise ValueError("chart must be an object")
    planets,houses,charts,dasha=chart.get("planets",[]),chart.get("houses",[]),chart.get("charts",{}),chart.get("vimshottari",{})
    if not isinstance(planets,list) or not isinstance(houses,list) or not isinstance(charts,dict): raise ValueError("invalid calculated chart")
    base={"ascendant":chart.get("ascendant",{}),"janma_nakshatra":chart.get("nakshatra",{})}
    if not base["ascendant"] or len(planets)!=9 or len(houses)!=12: raise ValueError("chart is missing essential placements")
    if stage=="overview": return {**base,"moon":next((p for p in planets if p.get("name")=="Moon"),{}),"divisional_charts":{k:charts[k] for k in ("D1","D9","D10") if k in charts}}
    if stage=="planets": return {**base,"planets":planets}
    if stage=="houses": return {**base,"planets":planets,"whole_sign_houses":houses}
    if stage=="life_areas": return {**base,"planets":planets,"divisional_charts":{k:charts[k] for k in ("D1","D9","D10","D2","D7") if k in charts}}
    if stage=="dasha": return {"vimshottari":dasha}
    if stage=="synthesis": return {**base,"planets":planets,"divisional_charts":{k:charts[k] for k in ("D1","D9","D10") if k in charts},"vimshottari":{"starting_lord":dasha.get("starting_lord"),"balance_at_birth_years":dasha.get("balance_at_birth_years"),"mahadashas":dasha.get("mahadashas",[])[:3]}}
    raise ValueError("unknown report stage")
def _prompt(stage: str) -> str:
    common=("You are a careful traditional Vedic Jyotish interpreter. Supplied placements and dates are immutable; never recalculate or invent placements, dates, aspects, Shadbala, Ashtakavarga, yogas or unprovided calculations. Explain chart factors. Avoid deterministic medical, financial, legal or fatalistic claims. Never invent scripture quotes, citations or remedies. Astrology is cultural and belief-based, not scientifically established. Return ONLY valid JSON. ")
    instructions={
    "overview":"Create executive_summary, chart_foundation, nakshatra_analysis, personality_and_temperament, divisional_chart_analysis, strengths_and_challenges. D9 and D10 are supplementary lenses. Strengths items: theme, supporting_factors, balancing_factors, interpretation. Return JSON keys exactly matching those names.",
    "planets":"Interpret all nine supplied planets. Return planetary_analysis with exactly nine objects: planet, placement, interpretation.",
    "houses":"Interpret all twelve whole-sign houses individually. Return house_analysis with exactly twelve objects: house, signification, interpretation, chart_basis. No invented aspects.",
    "life_areas":"Discuss career, finances, relationships, family, education, health/wellbeing and spiritual interests. Return life_areas objects (area, interpretation, chart_basis) and yoga_observations. Only state yogas fully verifiable from supplied facts.",
    "dasha":"Interpret Vimshottari periods. Return dasha_analysis and timing_outlook objects (period, interpretation, dates_basis). Use only supplied names and dates.",
    "synthesis":"Return overall_synthesis, practical_guidance (non-harmful reflective suggestions), and limitations. Integrate chart factors without asserting uncomputed strengths."
    }
    return common+instructions[stage]
def generate_report_stage(chart: dict[str,Any], stage: str, language: str="en", focus: str="general", question: str="") -> dict[str,Any]:
    if stage not in STAGES: raise ValueError("invalid report stage")
    if language not in {"en","bn","both"}: raise ValueError("invalid report language")
    key=os.getenv("GROQ_API_KEY","").strip()
    if not key: raise AIProviderError("not_configured")
    model=os.getenv("GROQ_MODEL",DEFAULT_MODEL).strip() or DEFAULT_MODEL
    facts=_facts_for_stage(chart,stage)
    user={"language_instruction":_language_instruction(language),"focus":focus,"question":question[:800],"stage":stage,"calculated_facts":facts}
    client=Groq(api_key=key,timeout=120.0,max_retries=1)
    try:
        completion=client.chat.completions.create(model=model,messages=[{"role":"system","content":_prompt(stage)},{"role":"user","content":json.dumps(user,ensure_ascii=False,separators=(",",":"))}],response_format={"type":"json_object"},max_completion_tokens=STAGE_TOKENS[stage],temperature=0.25)
        choice=completion.choices[0]; content=choice.message.content or ""
        if not content.strip(): raise AIProviderError("empty_provider_response")
        data=json.loads(content)
        if not isinstance(data,dict): raise AIProviderError("invalid_model_schema")
        if choice.finish_reason=="length": raise AIProviderError("stage_truncated")
        return {"stage":stage,"data":data,"provider":"Groq","model":model}
    except RateLimitError as exc:
        logger.warning("Groq rate limit during stage %s",stage); raise AIProviderError("provider_rate_limited") from exc
    except APIStatusError as exc:
        try:
            body=getattr(exc,"body",None); detail=body.get("error",{}).get("message") if isinstance(body,dict) else str(exc)
        except Exception: detail="unreadable provider error"
        logger.warning("Groq stage %s rejected: HTTP %s: %s",stage,getattr(exc,"status_code","unknown"),str(detail)[:500])
        raise AIProviderError("provider_http_error") from exc
    except APIConnectionError as exc:
        logger.warning("Groq connection failure during stage %s",stage); raise AIProviderError("provider_unreachable") from exc
    except (KeyError,IndexError,TypeError,json.JSONDecodeError):
        raise AIProviderError("invalid_provider_response") from None
