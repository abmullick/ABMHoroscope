"""FastAPI adapter for the ABM Horoscope calculation engine."""
from datetime import datetime
import logging
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "engine"
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from jyotish_engine import ENGINE_VERSION, AstrologySettings, BirthDetails, JyotishCalculator
from .prediction_interpreter import interpret_prediction_outlook, PredictionInterpretationError
from .complete_report_adapter import generate_complete_report
from .prediction_outlook import add_prediction_outlook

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
    allow_headers=["Content-Type"],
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


class AIInterpretationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    chart: dict = Field(...)
    language: str = Field(default="en", pattern="^(en|bn|both)$")
    focus: str = Field(default="general", max_length=80)
    question: str = Field(default="", max_length=1200)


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


@app.post("/api/v1/horoscope")
def generate_horoscope(request: HoroscopeRequest):
    if request.birth_datetime.tzinfo is None or request.birth_datetime.utcoffset() is None:
        raise HTTPException(status_code=422, detail="birth_datetime must include a timezone offset")
    try:
        birth = BirthDetails(
            name=request.name, birth_datetime=request.birth_datetime,
            latitude=request.latitude, longitude=request.longitude,
            place_name=request.place_name,
        )
        settings = AstrologySettings(
            node_type=request.node_type, dasha_year_days=request.dasha_year_days,
            calendar_method=request.calendar_method,
        )
        result = JyotishCalculator(settings).generate_horoscope(birth)
        chart = result.to_dict()
        # Deterministic outlook is part of chart generation, not the optional AI report.
        prediction_report = {"data": {"life_areas": [], "timing_outlook": []}}
        add_prediction_outlook(chart, prediction_report, request.language)
        chart["predictions"] = {
            "life_areas": prediction_report["data"]["life_areas"],
            "timing_outlook": prediction_report["data"]["timing_outlook"],
            "method_note": prediction_report["data"].get("prediction_method_note", ""),
        }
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
    selected_topic_key: str | None = Field(default=None, pattern="^(education|career_growth|business|foreign_travel|investment|property|relationships|family|competition|inheritance|spirituality)$")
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
