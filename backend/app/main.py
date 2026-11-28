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

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("abm_horoscope")

app = FastAPI(
    title="ABM Horoscope API",
    version=ENGINE_VERSION,
    description="Stateless Parashari chart calculations using Swiss Ephemeris.",
    docs_url="/docs",
    redoc_url="/redoc",
)

origins = [value.strip() for value in os.getenv(
    "CORS_ORIGINS", "https://abm-horoscope-frontend.onrender.com,http://localhost:5173"
).split(",") if value.strip()]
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
        "node_options": ["mean", "true"],
        "house_systems": ["whole_sign"],
        "divisional_charts": ["D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27"],
        "dasha_systems": ["Vimshottari Mahadasha", "Vimshottari Antardasha"],
        "ephemeris": "Swiss Ephemeris",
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
        )
        result = JyotishCalculator(settings).generate_horoscope(birth)
        return result.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception:
        logger.exception("Horoscope calculation failed")
        raise HTTPException(status_code=500, detail="Horoscope calculation failed; check server logs")
