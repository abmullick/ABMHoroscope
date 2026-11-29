"""Small, independently retryable Groq report sections."""
from __future__ import annotations
import json, logging, os
from typing import Any
from groq import Groq, APIStatusError, APIConnectionError, RateLimitError
logger=logging.getLogger("abm_horoscope.ai")
DEFAULT_MODEL="openai/gpt-oss-120b"
DEFAULT_FALLBACK_MODEL="openai/gpt-oss-20b"
STAGES=("overview","nakshatra","personality","planets_1","planets_2","planets_3","life_areas_1","life_areas_2","dasha","synthesis","houses_1","houses_2","houses_3","houses_4","remedies")
# Budgets include reasoning and visible JSON tokens. The former 950-token
# ceiling was too small for GPT-OSS to finish even compact JSON responses.
TOKENS={
    "overview":2400, "nakshatra":1800, "personality":2800,
    "planets_1":1800, "planets_2":1800, "planets_3":1800,
    "houses_1":2200, "houses_2":2200, "houses_3":2200, "houses_4":2200,
    "life_areas_1":2400, "life_areas_2":2400, "dasha":2800, "synthesis":2200, "remedies":3200,
}
class AIProviderError(RuntimeError):
    def __init__(self,code:str): super().__init__(code); self.code=code
def _lang(language:str)->str:
    return {
        "en": "Write concise, fluent English. All user-facing values must be in English.",
        "bn": (
            "Write concise, natural, idiomatic Bengali using Bengali script ONLY. "
            "Every user-facing JSON string value must be Bengali, including planet/sign/nakshatra "
            "names, headings, labels, and explanations. Do not write English sentences or headings. "
            "Use established Bengali Jyotish terminology; retain only unavoidable technical notation "
            "such as D1, D9, dates, and numerals. Explain Sanskrit Jyotish terms in Bengali."
        ),
        "both": (
            "For every user-facing JSON string value, provide English followed by its complete, "
            "natural Bengali equivalent. Never omit either language."
        ),
    }[language]
def _facts(chart:dict[str,Any],stage:str)->dict[str,Any]:
    if not isinstance(chart,dict): raise ValueError("chart must be an object")
    planets,houses,charts,dasha=chart.get("planets",[]),chart.get("houses",[]),chart.get("charts",{}),chart.get("vimshottari",{})
    if not isinstance(planets,list) or not isinstance(houses,list) or not isinstance(charts,dict): raise ValueError("invalid calculated chart")
    if not chart.get("ascendant") or len(planets)!=9 or len(houses)!=12: raise ValueError("chart is missing essential placements")
    base={"ascendant":chart["ascendant"],"janma_nakshatra":chart.get("nakshatra",{})}
    if stage=="overview": return {**base,"moon":next((p for p in planets if p.get("name")=="Moon"),{}),"D1":charts.get("D1",{})}
    if stage=="nakshatra": return {**base,"moon":next((p for p in planets if p.get("name")=="Moon"),{})}
    if stage=="personality": return {**base,"planets":planets,"D9":charts.get("D9",{})}
    if stage.startswith("planets_"):
        n=int(stage[-1]); return {**base,"planets":planets[(n-1)*3:n*3]}
    if stage.startswith("houses_"):
        n=int(stage[-1]); return {**base,"planets":planets,"whole_sign_houses":houses[(n-1)*3:n*3]}
    if stage=="life_areas_1": return {**base,"planets":planets,"divisional_charts":{k:charts.get(k,{}) for k in ("D9","D10")}}
    if stage=="life_areas_2": return {**base,"planets":planets,"divisional_charts":{k:charts.get(k,{}) for k in ("D2","D7")}}
    if stage=="dasha": return {"vimshottari":dasha}
    if stage=="synthesis": return {**base,"planets":planets,"divisional_charts":{k:charts.get(k,{}) for k in ("D1","D9","D10")},"vimshottari":{"starting_lord":dasha.get("starting_lord"),"balance_at_birth_years":dasha.get("balance_at_birth_years"),"mahadashas":dasha.get("mahadashas",[])[:3]}}
    if stage=="remedies":
        return {
            **base, "planets": planets, "whole_sign_houses": houses,
            "bhava_chalit": chart.get("bhava_chalit", {}),
            "divisional_charts": {k: charts.get(k, {}) for k in ("D1", "D9", "D10")},
            "vimshottari": {"current": dasha.get("current", {}), "mahadashas": dasha.get("mahadashas", [])[:4]},
        }
    raise ValueError("unknown report stage")
def _prompt(stage:str)->str:
    common=("You are a careful traditional Vedic Jyotish interpreter. Use only supplied calculated facts; never recalculate or invent placements, dates, aspects, Shadbala, Ashtakavarga, yogas or other calculations. Do not make deterministic medical, financial, legal or fatalistic claims. Do not invent scripture quotes, citations, botanical identities, ritual rules or remedies; distinguish lineage-dependent traditions and uncertainty. Follow the requested output language for EVERY JSON string value, not merely the main paragraphs. Return ONLY valid JSON. ")
    prompts={
    "overview":'Write a concise executive summary and chart foundation only. JSON keys executive_summary, chart_foundation.',
    "nakshatra":'Interpret birth Nakshatra and Moon only. JSON keys nakshatra_analysis.',
    "personality":'Give a concise personality and temperament reading using supplied placements and D9 only as supplementary lens. JSON keys personality_and_temperament, divisional_chart_analysis, strengths_and_challenges (max 2 objects with theme,supporting_factors,balancing_factors,interpretation).',
    "planets_1":'Interpret only supplied three planets. JSON key planetary_analysis, exactly one object per supplied planet with planet,placement,interpretation.',
    "planets_2":'Interpret only supplied three planets. JSON key planetary_analysis, exactly one object per supplied planet with planet,placement,interpretation.',
    "planets_3":'Interpret only supplied three planets. JSON key planetary_analysis, exactly one object per supplied planet with planet,placement,interpretation.',
    "houses_1":'Interpret only the three supplied houses. JSON key house_analysis, one object per supplied house with house,signification,interpretation,chart_basis.',
    "houses_2":'Interpret only the three supplied houses. JSON key house_analysis, one object per supplied house with house,signification,interpretation,chart_basis.',
    "houses_3":'Interpret only the three supplied houses. JSON key house_analysis, one object per supplied house with house,signification,interpretation,chart_basis.',
    "houses_4":'Interpret only the three supplied houses. JSON key house_analysis, one object per supplied house with house,signification,interpretation,chart_basis.',
    "life_areas_1":'Discuss career, finances, education and learning only. JSON key life_areas, objects with area,interpretation,chart_basis.',
    "life_areas_2":'Discuss relationships, family, health/wellbeing and spiritual interests. Do not give medical advice. JSON keys life_areas (area,interpretation,chart_basis) and yoga_observations. Do not claim formal yogas unless all conditions are verifiable; otherwise state verification is limited.',
    "dasha":'Interpret Vimshottari periods. Use only supplied period names and exact dates; do not invent event predictions. JSON keys dasha_analysis, timing_outlook (period,interpretation,dates_basis).',
    "synthesis":'Write concise integrated conclusions. JSON keys overall_synthesis, practical_guidance (non-harmful reflective suggestions), limitations.',
    "remedies":(
        "Prepare a cautious, prioritised traditional Jyotish remedies plan using ONLY supplied chart facts. "
        "Return JSON keys remedies (at most 5 objects) and overall_note. Each remedy object must have: priority "
        "(1-based integer), issue, chart_basis, recommended_focus, gemstone (string or empty), plant_root "
        "(string or empty), mantra, simple_alternative, caution, confidence (High/Moderate/Low). Order strictly "
        "from highest to lowest priority. Do not invent a problem merely to fill the list; if no specific remedy "
        "is justified, return an empty array and explain why in overall_note. "
        "GEMSTONES: never recommend a gemstone merely because a planet is weak, afflicted, or owns a difficult house. "
        "Only suggest strengthening a planet when its functional role for this ascendant and the complete supplied "
        "chart support that choice; state the rationale and uncertainty. Prefer no gemstone when evidence is mixed. "
        "PLANT ROOTS: root-wearing traditions differ by region and lineage. Name a root only when confident of a "
        "recognised traditional association; otherwise leave plant_root empty and say lineage-specific verification "
        "is needed. Never invent botanical species, scripture citations, ritual rules, weights, or dosages. Never "
        "recommend ingesting roots, applying them to skin, or collecting protected/wild plants. "
        "MANTRAS/ALTERNATIVES: keep optional, low-cost, non-coercive and culturally respectful. Do not prescribe "
        "medical treatment, harmful fasting, costly pujas, animal offerings, or guaranteed outcomes. Use current "
        "Mahadasha/Antardasha only as timing context, not proof of a permanent defect. Do not claim aspects, Shadbala, "
        "Ashtakavarga, yogas or house-lord strength unless supplied or transparently derivable from supplied sign/house "
        "data; mark derivations as interpretive, not computed metrics. State Jyotish remedies are traditional beliefs, "
        "not scientifically established interventions."
    ),
    }
    return common+prompts[stage]
def generate_report_stage(chart:dict[str,Any],stage:str,language:str="en",focus:str="general",question:str="")->dict[str,Any]:
    if stage not in STAGES: raise ValueError("invalid report stage")
    if language not in {"en","bn","both"}: raise ValueError("invalid report language")
    key=os.getenv("GROQ_API_KEY","").strip()
    if not key: raise AIProviderError("not_configured")
    model=os.getenv("GROQ_MODEL",DEFAULT_MODEL).strip() or DEFAULT_MODEL
    fallback_model=os.getenv("GROQ_FALLBACK_MODEL",DEFAULT_FALLBACK_MODEL).strip() or DEFAULT_FALLBACK_MODEL
    user={"language_instruction":_lang(language),"focus":focus,"question":question[:800],"stage":stage,"calculated_facts":_facts(chart,stage)}
    client=Groq(api_key=key,timeout=120.0,max_retries=2)
    messages=[
        {"role":"system","content":_prompt(stage)+" "+_lang(language)+" Keep every requested field concise but complete. Do not add keys."},
        {"role":"user","content":json.dumps(user,ensure_ascii=False,separators=(",",":"))},
    ]

    def result_from(completion, used_model:str):
        choice=completion.choices[0]
        content=choice.message.content or ""
        if not content.strip() or choice.finish_reason=="length":
            raise AIProviderError("stage_truncated")
        data=json.loads(content)
        if not isinstance(data,dict):
            raise AIProviderError("invalid_model_schema")
        return {"stage":stage,"data":data,"provider":"Groq","model":used_model}

    def fallback_result(reason:str):
        if fallback_model==model:
            return None
        try:
            logger.warning("Trying secondary Groq model stage=%s primary=%s fallback=%s reason=%s",stage,model,fallback_model,reason)
            fallback_completion=client.chat.completions.create(
                model=fallback_model,messages=messages,response_format={"type":"json_object"},
                max_completion_tokens=min(TOKENS[stage]*2,5200),reasoning_effort="low",temperature=0.1,
            )
            return result_from(fallback_completion,fallback_model)
        except Exception as fallback_exc:
            logger.error("Secondary Groq model failed stage=%s model=%s error=%s",stage,fallback_model,str(fallback_exc)[:500])

        # Optional cross-provider failover. This activates only after a
        # GEMINI_API_KEY is configured in the API service environment.
        gemini_key=os.getenv("GEMINI_API_KEY","").strip()
        if not gemini_key:
            return None
        # GEMINI_MODEL selects the preferred model. GEMINI_FALLBACK_MODELS is
        # a comma-separated ordered list used if the preferred model is unavailable,
        # rate-limited, or returns an unusable response. Both current and legacy
        # Flash-Lite IDs are accepted without code changes.
        preferred=os.getenv("GEMINI_MODEL","gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
        alternates=os.getenv("GEMINI_FALLBACK_MODELS","gemini-2.5-flash-lite,gemini-3.5-flash-lite").split(",")
        gemini_models=[]
        for candidate in [preferred,*alternates]:
            candidate=candidate.strip()
            if candidate and candidate not in gemini_models:
                gemini_models.append(candidate)
        try:
            from google import genai
            from google.genai import types
            gemini=genai.Client(api_key=gemini_key)
            prompt=messages[0]["content"]+"\\n\\n"+messages[1]["content"]
            last_error=None
            for gemini_model in gemini_models:
                try:
                    response=gemini.models.generate_content(
                        model=gemini_model,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            max_output_tokens=min(TOKENS[stage]*2,5200),
                            temperature=0.2,
                        ),
                    )
                    gemini_text=response.text or ""
                    if not gemini_text.strip():
                        raise ValueError("empty Gemini response")
                    gemini_data=json.loads(gemini_text)
                    if not isinstance(gemini_data,dict):
                        raise ValueError("Gemini response was not a JSON object")
                    logger.warning("Gemini fallback succeeded stage=%s model=%s reason=%s",stage,gemini_model,reason)
                    return {"stage":stage,"data":gemini_data,"provider":"Google Gemini","model":gemini_model}
                except Exception as gemini_exc:
                    last_error=gemini_exc
                    logger.warning("Gemini model attempt failed stage=%s model=%s error=%s",stage,gemini_model,str(gemini_exc)[:400])
            raise last_error or RuntimeError("No Gemini model configured")
        except Exception as gemini_exc:
            logger.error("Gemini fallback failed stage=%s models=%s error=%s",stage,",".join(gemini_models),str(gemini_exc)[:500])
            return None

    try:
        try:
            completion=client.chat.completions.create(
                model=model,messages=messages,response_format={"type":"json_object"},
                max_completion_tokens=TOKENS[stage],reasoning_effort="low",temperature=0.2,
            )
        except APIStatusError as exc:
            body=str(getattr(exc,"message","") or exc)
            if getattr(exc,"status_code",None)!=400 or not any(
                marker in body.lower() for marker in ("json_validate_failed","max completion tokens","failed to generate json")
            ):
                raise
            logger.warning("JSON/token validation retry stage=%s model=%s budget=%s",stage,model,TOKENS[stage])
            retry_messages=[
                {"role":"system","content":_prompt(stage)+" "+_lang(language)+" Output compact valid JSON only. Keep each interpretation to 2-4 concise sentences, use short strings, include every required key and array item, and do not add keys."},
                {"role":"user","content":json.dumps(user,ensure_ascii=False,separators=(",",":"))},
            ]
            completion=client.chat.completions.create(
                model=model,messages=retry_messages,response_format={"type":"json_object"},
                max_completion_tokens=min(TOKENS[stage]*2,5200),reasoning_effort="low",temperature=0.1,
            )
        try:
            return result_from(completion,model)
        except (AIProviderError,json.JSONDecodeError) as exc:
            fallback=fallback_result(getattr(exc,"code","invalid_json"))
            if fallback is not None:
                return fallback
            if isinstance(exc,AIProviderError):
                raise
            raise AIProviderError("invalid_provider_response") from None

    except RateLimitError as exc:
        fallback=fallback_result("rate_limited")
        if fallback is not None:
            return fallback
        logger.warning("Groq rate limit in %s",stage)
        raise AIProviderError("provider_rate_limited") from exc
    except APIStatusError as exc:
        status = getattr(exc, "status_code", None)
        response_text = str(getattr(exc, "message", "") or exc)[:600]
        logger.error("Groq HTTP failure in stage=%s status=%s detail=%s", stage, status or "unknown", response_text)
        retryable = status in {400,403,404,408,409,429,498,500,502,503,504}
        if retryable:
            fallback=fallback_result(f"http_{status}")
            if fallback is not None:
                return fallback
        code = f"provider_http_error_{int(status)}" if status is not None else "provider_http_error"
        raise AIProviderError(code) from exc
    except APIConnectionError as exc:
        fallback=fallback_result("connection_error")
        if fallback is not None:
            return fallback
        logger.warning("Groq connection failure in %s",stage)
        raise AIProviderError("provider_unreachable") from exc
    except (KeyError,IndexError,TypeError,json.JSONDecodeError):
        raise AIProviderError("invalid_provider_response") from None
