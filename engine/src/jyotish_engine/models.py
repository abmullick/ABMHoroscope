"""Typed domain models. This module has no web-framework dependency."""
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class BirthDetails:
    name: str
    birth_datetime: datetime
    latitude: float
    longitude: float
    place_name: str = ""

    def __post_init__(self) -> None:
        if self.birth_datetime.tzinfo is None or self.birth_datetime.utcoffset() is None:
            raise ValueError("birth_datetime must be timezone-aware")
        if not -90 <= self.latitude <= 90:
            raise ValueError("latitude must be between -90 and 90")
        if not -180 <= self.longitude <= 180:
            raise ValueError("longitude must be between -180 and 180")


@dataclass(frozen=True)
class AstrologySettings:
    ayanamsa: str = "lahiri"
    node_type: str = "mean"
    house_system: str = "whole_sign"
    ephemeris: str = "swisseph"
    dasha_year_days: float = 365.25
    calendar_method: str = "drik"

    def __post_init__(self) -> None:
        if self.ayanamsa.lower() != "lahiri":
            raise ValueError("Phase 1 currently supports Lahiri ayanamsa only")
        if self.node_type not in {"mean", "true"}:
            raise ValueError("node_type must be 'mean' or 'true'")
        if self.house_system != "whole_sign":
            raise ValueError("Phase 1 currently supports whole-sign houses only")
        if self.calendar_method not in {"drik", "surya_siddhanta"}:
            raise ValueError("calendar_method must be drik or surya_siddhanta")
        if self.dasha_year_days <= 0:
            raise ValueError("dasha_year_days must be positive")


@dataclass
class Horoscope:
    birth: dict[str, Any]
    settings: dict[str, Any]
    engine_version: str
    julian_day_ut: float
    ayanamsa_degrees: float
    ascendant: dict[str, Any]
    planets: list[dict[str, Any]]
    houses: list[dict[str, Any]]
    bhava_chalit: dict[str, Any]
    nakshatra: dict[str, Any]
    panchanga: dict[str, Any]
    bengali_calendar: dict[str, Any]
    charts: dict[str, Any]
    vimshottari: dict[str, Any]
    marriage_analysis: dict[str, Any]
    remedies: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        from dataclasses import asdict
        return asdict(self)
