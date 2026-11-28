"""Framework-independent Phase 1 Parashari chart calculator.

Astronomical longitudes are obtained from Swiss Ephemeris. Parashari-derived
structures are calculated here and can be invoked from CLI, API or desktop code.
"""
from __future__ import annotations

from datetime import timezone
from typing import Any

import swisseph as swe

from .models import AstrologySettings, BirthDetails, Horoscope

ENGINE_VERSION = "0.1.0"
SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
NAKSHATRAS = (
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha",
    "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha",
    "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati",
)
DASHA_LORDS = ("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu",
               "Jupiter", "Saturn", "Mercury")
DASHA_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10,
               "Mars": 7, "Rahu": 18, "Jupiter": 16, "Saturn": 19,
               "Mercury": 17}
PLANETS = (
    ("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS),
    ("Mercury", swe.MERCURY), ("Jupiter", swe.JUPITER),
    ("Venus", swe.VENUS), ("Saturn", swe.SATURN),
)


def _sign(longitude: float) -> tuple[int, float]:
    value = longitude % 360.0
    index = int(value // 30.0)
    return index, value % 30.0


def _nakshatra(longitude: float) -> dict[str, Any]:
    span = 360.0 / 27.0
    value = longitude % 360.0
    index = min(26, int(value / span))
    within = value - index * span
    pada = min(4, int(within / (span / 4.0)) + 1)
    return {
        "index": index,
        "name": NAKSHATRAS[index],
        "pada": pada,
        "longitude_within_nakshatra_degrees": round(within, 8),
    }


def _navamsa_sign(longitude: float) -> int:
    sign_index, _ = _sign(longitude)
    segment = int((longitude % 30.0) / (30.0 / 9.0))
    modality_start = (sign_index if sign_index % 3 == 0
                      else (sign_index + 8) % 12 if sign_index % 3 == 1
                      else (sign_index + 4) % 12)
    return (modality_start + segment) % 12


class JyotishCalculator:
    """Pure domain service; no FastAPI, database or HTTP imports."""

    def __init__(self, settings: AstrologySettings | None = None):
        self.settings = settings or AstrologySettings()
        swe.set_sid_mode(swe.SIDM_LAHIRI)

    def generate_horoscope(self, birth: BirthDetails) -> Horoscope:
        utc_birth = birth.birth_datetime.astimezone(timezone.utc)
        hour = (utc_birth.hour + utc_birth.minute / 60.0
                + utc_birth.second / 3600.0
                + utc_birth.microsecond / 3_600_000_000.0)
        jd = swe.julday(utc_birth.year, utc_birth.month, utc_birth.day, hour)
        flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
        ayanamsa = swe.get_ayanamsa_ut(jd)

        planet_rows: list[dict[str, Any]] = []
        longitudes: dict[str, float] = {}
        for name, planet_id in PLANETS:
            values, _retflags = swe.calc_ut(jd, planet_id, flags)
            longitude = float(values[0]) % 360.0
            speed = float(values[3])
            sign_index, degree = _sign(longitude)
            longitudes[name] = longitude
            planet_rows.append({
                "name": name,
                "longitude": round(longitude, 8),
                "sign_index": sign_index,
                "sign": SIGNS[sign_index],
                "degree_in_sign": round(degree, 8),
                "retrograde": speed < 0,
                "daily_motion_degrees": round(speed, 8),
                "nakshatra": _nakshatra(longitude),
            })

        node_id = swe.MEAN_NODE if self.settings.node_type == "mean" else swe.TRUE_NODE
        node_values, _ = swe.calc_ut(jd, node_id, flags)
        rahu = float(node_values[0]) % 360.0
        ketu = (rahu + 180.0) % 360.0
        for name, longitude in (("Rahu", rahu), ("Ketu", ketu)):
            sign_index, degree = _sign(longitude)
            planet_rows.append({
                "name": name, "longitude": round(longitude, 8),
                "sign_index": sign_index, "sign": SIGNS[sign_index],
                "degree_in_sign": round(degree, 8),
                "retrograde": True, "daily_motion_degrees": None,
                "nakshatra": _nakshatra(longitude),
            })
            longitudes[name] = longitude

        cusps, ascmc = swe.houses_ex(jd, birth.latitude, birth.longitude,
                                     b"W", swe.FLG_SIDEREAL)
        asc_longitude = float(ascmc[0]) % 360.0
        asc_sign, asc_degree = _sign(asc_longitude)
        houses = []
        for house_number in range(1, 13):
            sign_index = (asc_sign + house_number - 1) % 12
            occupants = [p["name"] for p in planet_rows
                         if p["sign_index"] == sign_index]
            houses.append({
                "house": house_number, "sign_index": sign_index,
                "sign": SIGNS[sign_index], "planets": occupants,
            })

        d1 = self._chart(longitudes, asc_longitude, "D1")
        d9 = self._chart(longitudes, asc_longitude, "D9")
        moon_nak = _nakshatra(longitudes["Moon"])
        dasha = self._vimshottari(longitudes["Moon"], jd)

        return Horoscope(
            birth={
                "name": birth.name,
                "birth_datetime": birth.birth_datetime.isoformat(),
                "birth_datetime_utc": utc_birth.isoformat(),
                "latitude": birth.latitude,
                "longitude": birth.longitude,
                "place_name": birth.place_name,
            },
            settings={
                "ayanamsa": self.settings.ayanamsa,
                "node_type": self.settings.node_type,
                "house_system": self.settings.house_system,
                "dasha_year_days": self.settings.dasha_year_days,
            },
            engine_version=ENGINE_VERSION,
            julian_day_ut=jd,
            ayanamsa_degrees=round(ayanamsa, 8),
            ascendant={
                "longitude": round(asc_longitude, 8),
                "sign_index": asc_sign, "sign": SIGNS[asc_sign],
                "degree_in_sign": round(asc_degree, 8),
                "nakshatra": _nakshatra(asc_longitude),
            },
            planets=planet_rows,
            houses=houses,
            nakshatra=moon_nak,
            charts={"D1": d1, "D9": d9},
            vimshottari=dasha,
        )

    @staticmethod
    def _chart(longitudes: dict[str, float], asc_longitude: float,
               chart_name: str) -> dict[str, Any]:
        def transform(value: float) -> int:
            return _sign(value)[0] if chart_name == "D1" else _navamsa_sign(value)
        asc_sign = transform(asc_longitude)
        placements = []
        for name, longitude in longitudes.items():
            sign_index = transform(longitude)
            placements.append({
                "planet": name, "sign_index": sign_index,
                "sign": SIGNS[sign_index],
                "house": ((sign_index - asc_sign) % 12) + 1,
            })
        return {
            "name": chart_name,
            "ascendant_sign_index": asc_sign,
            "ascendant_sign": SIGNS[asc_sign],
            "placements": placements,
        }

    def _vimshottari(self, moon_longitude: float, jd: float) -> dict[str, Any]:
        span = 360.0 / 27.0
        value = moon_longitude % 360.0
        nak_index = min(26, int(value / span))
        fraction_elapsed = (value - nak_index * span) / span
        first_lord_index = nak_index % 9
        first_lord = DASHA_LORDS[first_lord_index]
        first_years = DASHA_YEARS[first_lord]
        balance_years = first_years * (1.0 - fraction_elapsed)
        # Dates are UTC Julian-day based. Dasha year length is explicit in settings.
        start_jd = jd - (first_years - balance_years) * self.settings.dasha_year_days
        periods = []
        current_jd = start_jd
        for offset in range(9):
            lord = DASHA_LORDS[(first_lord_index + offset) % 9]
            # The first Mahadasha began before birth; retain its full duration
            # so its end date equals birth + the unexpired balance.
            years = first_years if offset == 0 else DASHA_YEARS[lord]
            end_jd = current_jd + years * self.settings.dasha_year_days
            periods.append({
                "lord": lord, "duration_years": round(years, 8),
                "remaining_at_birth_years": round(balance_years, 8) if offset == 0 else None,
                "start_julian_day": round(current_jd, 8),
                "end_julian_day": round(end_jd, 8),
                "birth_balance_period": offset == 0,
            })
            current_jd = end_jd
        return {
            "system": "Vimshottari",
            "birth_nakshatra": NAKSHATRAS[nak_index],
            "birth_nakshatra_index": nak_index,
            "starting_lord": first_lord,
            "balance_at_birth_years": round(balance_years, 8),
            "mahadashas": periods,
            "note": "Phase 1 Mahadasha framework; Antardasha and calendar-date rendering require further validation.",
        }
