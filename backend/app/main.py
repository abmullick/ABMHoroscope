"""Thin HTTP adapter. Astrology rules live in jyotish_engine, not here."""
from datetime import datetime
from pathlib import Path
import sys

# Allows Render's backend rootDir deployment to import the sibling engine package.
ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "engine"
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from jyotish_engine import AstrologySettings, BirthDetails, JyotishCalculator

app = FastAPI(title="ABM Horoscope API", version="0.1.0",
              description="Stateless Parashari horoscope calculation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to the deployed frontend domain before production.
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class HoroscopeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(default="Guest", max_length=120)
    birth_datetime: datetime
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    place_name: str = Field(default="", max_length=200)
    node_type: str = Field(default="mean", pattern="^(mean|true)$")


@app.get("/")
def health():
    return {"service": "ABM Horoscope API", "status": "ok", "storage": "stateless"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/api/v1/horoscope")
def generate_horoscope(request: HoroscopeRequest):
    if request.birth_datetime.tzinfo is None or request.birth_datetime.utcoffset() is None:
        raise HTTPException(422, "birth_datetime must include a timezone offset")
    try:
        birth = BirthDetails(
            name=request.name,
            birth_datetime=request.birth_datetime,
            latitude=request.latitude,
            longitude=request.longitude,
            place_name=request.place_name,
        )
        settings = AstrologySettings(node_type=request.node_type)
        result = JyotishCalculator(settings).generate_horoscope(birth)
        return result.to_dict()
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(500, "Horoscope calculation failed") from exc
