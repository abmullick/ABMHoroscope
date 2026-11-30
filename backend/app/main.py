"""FastAPI adapter for the ABM Horoscope calculation engine."""
from datetime import datetime, timezone, timedelta
import base64
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "engine"
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from jyotish_engine import ENGINE_VERSION, AstrologySettings, BirthDetails, JyotishCalculator
from .prediction_interpreter import interpret_prediction_outlook, PredictionInterpretationError
from .complete_report_adapter import generate_complete_report
from .prediction_outlook import add_prediction_outlook
from .matchmaking import calculate_match

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("abm_horoscope")

app = FastAPI(
    title="ABM Horoscope API",
    version=ENGINE_VERSION,
    description="Stateless Parashari chart calculations using Swiss Ephemeris.",
    docs_url="/docs",
    redoc_url="/redoc",
)

configured_origins = [value.strip() for value in os.getenv(
    "CORS_ORIGINS", "https://abm-horoscope-frontend.onrender.com,http://localhost:5173"
).split(",") if value.strip()]
# The production frontend is also served from this custom Render domain.
# Keep it allowed even when CORS_ORIGINS is set to a narrower legacy list.
origins = list(dict.fromkeys(configured_origins + [
    "https://abmhoroscope.onrender.com",
    "https://abm-horoscope-frontend.onrender.com",
    "http://localhost:5173",
]))
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


class HoroscopeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(default="Guest", min_length=1, max_length=120)
    birth_datetime: datetime
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    place_name: str = Field(default="", max_length=200)
    node_type: str = Field(default="mean", pattern="^(mean|true)$")
    dasha_year_days: float = Field(default=365.25, ge=360, le=366)
    calendar_method: str = Field(default="drik", pattern="^(drik|surya_siddhanta)$")
    language: str = Field(default="bn", pattern="^(en|bn|both)$")


class MatchMakingRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    person_a: HoroscopeRequest
    person_b: HoroscopeRequest
    language: str = Field(default="en", pattern="^(en|bn|both)$")


class MatchMakingInterpretationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    match_report: dict
    language: str = Field(default="en", pattern="^(en|bn|both)$")
    section: str = Field(default="overall", pattern="^(overall|kootas|manglik|relationship)$")


class AIInterpretationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    chart: dict = Field(...)
    language: str = Field(default="en", pattern="^(en|bn|both)$")
    focus: str = Field(default="general", max_length=80)
    question: str = Field(default="", max_length=1200)


def _auth_credentials():
    username=os.getenv("USER","")
    password=os.getenv("PASSWORD","")
    return username,password


def _token_signature(payload: str) -> str:
    username,password=_auth_credentials()
    secret=hashlib.sha256((username+"::"+password+"::ABMHoroscope-session-v1").encode()).digest()
    return hmac.new(secret,payload.encode(),hashlib.sha256).hexdigest()


def _issue_session_token() -> str:
    payload={"sub":"web-user","exp":int((datetime.now(timezone.utc)+timedelta(hours=12)).timestamp())}
    encoded=base64.urlsafe_b64encode(json.dumps(payload,separators=(",",":")).encode()).decode().rstrip("=")
    return encoded+"."+_token_signature(encoded)


def _valid_session_token(token: str) -> bool:
    try:
        payload,signature=token.split(".",1)
        if not hmac.compare_digest(signature,_token_signature(payload)):
            return False
        decoded=base64.urlsafe_b64decode(payload+"="*((4-len(payload)%4)%4))
        data=json.loads(decoded)
        return data.get("sub")=="web-user" and int(data.get("exp",0))>int(datetime.now(timezone.utc).timestamp())
    except (ValueError,TypeError,json.JSONDecodeError):
        return False


@app.middleware("http")
async def require_web_login(request: Request, call_next):
    # Browser CORS preflight requests do not carry the bearer token.
    # Let CORSMiddleware handle OPTIONS before enforcing application authentication.
    if request.method == "OPTIONS":
        return await call_next(request)
    public_paths={"/","/health","/api/v1/metadata","/api/v1/auth/login"}
    if request.url.path not in public_paths and not request.url.path.startswith(("/docs","/redoc","/openapi.json")):
        auth=request.headers.get("authorization","")
        token=auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        if not token or not _valid_session_token(token):
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=401,content={"detail":"Login required or session expired"})
    return await call_next(request)


class LoginRequest(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid")
    username:str=Field(min_length=1,max_length=200)
    password:str=Field(min_length=1,max_length=500)


@app.post("/api/v1/auth/login")
def login(request: LoginRequest):
    username,password=_auth_credentials()
    if not username or not password:
        raise HTTPException(status_code=503,detail="Login is not configured on the server")
    if not hmac.compare_digest(request.username,username) or not hmac.compare_digest(request.password,password):
        raise HTTPException(status_code=401,detail="Incorrect username or password")
    return {"access_token":_issue_session_token(),"token_type":"bearer","expires_in":43200}


@app.get("/")
def root():
    return {"service": "ABM Horoscope API", "status": "ok", "engine_version": ENGINE_VERSION}


@app.get("/health")
def health():
    return {"status": "healthy", "engine_version": ENGINE_VERSION}


@app.get("/api/v1/metadata")
def metadata():
    return {
        "api_version": app.version,
        "engine_version": ENGINE_VERSION,
        "ayanamsa_options": ["lahiri"],
        "bengali_calendar_methods": ["drik", "surya_siddhanta"],
        "node_options": ["mean", "true"],
        "house_systems": ["whole_sign", "sripati"],
        "divisional_charts": ["D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27"],
        "dasha_systems": ["Vimshottari Mahadasha", "Vimshottari Antardasha"],
        "ephemeris": "Swiss Ephemeris",
        "ai_interpretation_enabled": bool(os.getenv("GROQ_API_KEY")),
        "ai_interpretation_mode": "deterministic_prediction_explanation",
        "rule_interpretation_enabled": True,
        "interpretation_provider": "ABM Rule Engine",
        "ai_provider": "Groq" if os.getenv("GROQ_API_KEY") else None,
        "ai_model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b") if os.getenv("GROQ_API_KEY") else None,
        "ai_fallback_model": os.getenv("GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b") if os.getenv("GROQ_API_KEY") else None,
        "ai_secondary_provider": "Google Gemini" if os.getenv("GEMINI_API_KEY") else None,
        "ai_secondary_model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite") if os.getenv("GEMINI_API_KEY") else None,
        "ai_secondary_fallback_models": [
            value.strip() for value in os.getenv(
                "GEMINI_FALLBACK_MODELS", "gemini-2.5-flash-lite,gemini-3.5-flash-lite"
            ).split(",") if value.strip()
        ] if os.getenv("GEMINI_API_KEY") else [],
    }


def _calculate_horoscope(request: HoroscopeRequest):
    if request.birth_datetime.tzinfo is None or request.birth_datetime.utcoffset() is None:
        raise ValueError("birth_datetime must include a timezone offset")
    birth = BirthDetails(name=request.name, birth_datetime=request.birth_datetime,
        latitude=request.latitude, longitude=request.longitude, place_name=request.place_name)
    settings = AstrologySettings(node_type=request.node_type, dasha_year_days=request.dasha_year_days,
        calendar_method=request.calendar_method)
    result = JyotishCalculator(settings).generate_horoscope(birth)
    return result.to_dict()


@app.post("/api/v1/horoscope")
def generate_horoscope(request: HoroscopeRequest):
    try:
        chart = _calculate_horoscope(request)
        # Deterministic outlook is part of chart generation, not the optional AI report.
        prediction_report = {"data": {"life_areas": [], "timing_outlook": []}}
        add_prediction_outlook(chart, prediction_report, request.language)
        chart["predictions"] = {
            "life_areas": prediction_report["data"]["life_areas"],
            "timing_outlook": prediction_report["data"]["timing_outlook"],
            "method_note": prediction_report["data"].get("prediction_method_note", ""),
        }
        chart["love_life_analysis"] = prediction_report["data"].get("love_life_analysis")
        return chart
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception:
        logger.exception("Horoscope calculation failed")
        raise HTTPException(status_code=500, detail="Horoscope calculation failed; check server logs")


class AIPredictionInterpretationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    predictions: dict = Field(...)
    language: str = Field(default="en", pattern="^(en|bn|both)$")
    selected_topic_key: str | None = Field(default=None, pattern="^(education|career_growth|business|foreign_travel|investment|property|relationships|family|competition|inheritance|spirituality|health|children|marriage|love_life|financials|wealth_accumulation|income)$")
    selected_horizon_period: str | None = Field(default=None, pattern="^(আগামী 1 বছরের সময়চিত্র|আগামী 3 বছরের সময়চিত্র|আগামী 5 বছরের সময়চিত্র|আগামী 10 বছরের সময়চিত্র|Next 1-year outlook|Next 3-year outlook|Next 5-year outlook|Next 10-year outlook)$")


@app.post("/api/v1/interpretation/predictions")
def interpret_deterministic_predictions(request: AIPredictionInterpretationRequest):
    """AI may explain only the deterministic prediction_outlook output."""
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(status_code=503, detail="AI interpretation is not configured")
    try:
        return interpret_prediction_outlook(request.predictions, request.language, request.selected_topic_key, request.selected_horizon_period)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PredictionInterpretationError as exc:
        logger.warning("Deterministic prediction interpretation failed: %s", exc.code)
        raise HTTPException(status_code=502, detail=f"AI interpretation failed ({exc.code})") from exc


@app.post("/api/v1/matchmaking")
def generate_matchmaking(request: MatchMakingRequest):
    try:
        chart_a = _calculate_horoscope(request.person_a)
        chart_b = _calculate_horoscope(request.person_b)
        report = calculate_match(chart_a, chart_b)
        report["people"] = {
            "person_a": {"name": request.person_a.name, "birth": chart_a.get("birth", {})},
            "person_b": {"name": request.person_b.name, "birth": chart_b.get("birth", {})},
        }
        report["chart_details"] = {"person_a": chart_a, "person_b": chart_b}
        report["calculation_settings"] = {
            "ayanamsa": "Lahiri",
            "node_type": request.person_a.node_type,
            "dasha_year_days": request.person_a.dasha_year_days,
            "calendar_method": request.person_a.calendar_method,
            "language": request.language,
        }
        return report
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception:
        logger.exception("Match-making calculation failed")
        raise HTTPException(status_code=500, detail="Match-making calculation failed; check server logs")


@app.post("/api/v1/interpretation/matchmaking")
def interpret_matchmaking(request: MatchMakingInterpretationRequest):
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="AI interpretation is not configured")
    from groq import Groq
    instructions = {
        "en": "Write fluent English only.",
        "bn": "Write natural Bengali in Bengali script only. Avoid English prose.",
        "both": "Write English first, then a complete Bengali equivalent.",
    }[request.language]
    source = request.match_report
    if not isinstance(source, dict) or not isinstance(source.get("kootas"), list) or len(source["kootas"]) != 8:
        raise HTTPException(status_code=422, detail="A complete deterministic eight-koota report is required")
    # AI receives the calculated report only. It may explain but must not recalculate or alter scores.
    payload = {
        "method": source.get("method"), "total": source.get("total"),
        "traditional_band": source.get("traditional_band"), "kootas": source.get("kootas"),
        "nadi_dosha": source.get("nadi_dosha"), "bhakoot_dosha": source.get("bhakoot_dosha"),
        "manglik": source.get("manglik"), "exceptions": source.get("traditional_exceptions_to_review"),
        "limitations": source.get("limitations"), "section": request.section,
    }
    prompt = (f"You explain the {request.section} section of a deterministic traditional Vedic compatibility report. Focus only on that section and use other supplied fields only as context. Treat the supplied JSON as the only source of astrological facts. "
        "Do not calculate, change, infer, add, or omit scores, placements, doshas, exceptions, or dates. Explain the meaning in balanced, respectful language. "
        "Do not describe this score as scientific, a probability, or a guarantee of marital success. Do not make deterministic claims about divorce, infertility, health, or death. "
        + instructions)
    try:
        client = Groq(api_key=api_key, timeout=90.0, max_retries=1)
        completion = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            messages=[{"role":"system","content":prompt},{"role":"user","content":json.dumps(payload,ensure_ascii=False)}],
            max_completion_tokens=1300, temperature=0.1,
        )
        return {"interpretation": completion.choices[0].message.content or "", "source_is_deterministic": True,
                "provider":"Groq", "model":os.getenv("GROQ_MODEL","openai/gpt-oss-120b"), "section":request.section}
    except Exception:
        logger.exception("Match-making AI interpretation failed")
        raise HTTPException(status_code=502, detail="AI interpretation failed; deterministic report remains available")


@app.post("/api/v1/interpretation/report")
def generate_rule_interpretation(request: AIInterpretationRequest):
    """Generate a complete deterministic interpretation without external AI."""
    try:
        return generate_complete_report(request.chart, request.language)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception:
        logger.exception("Rule-based interpretation failed")
        raise HTTPException(status_code=500, detail="Rule-based interpretation failed; check server logs")
