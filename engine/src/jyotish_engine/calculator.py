"""Framework-independent Parashari chart calculator.

Swiss Ephemeris supplies astronomical positions. Varga mappings and Vimshottari
period arithmetic are implemented in this domain layer and exposed as data,
not as predictive or interpretive claims.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import swisseph as swe

from .models import AstrologySettings, BirthDetails, Horoscope

ENGINE_VERSION = "0.2.0"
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
# Supported commonly used Parashari divisional charts. D30 is intentionally
# omitted until its unequal, sign-dependent segments are independently tested.
VARGAS = (1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27)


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
    return {"index": index, "name": NAKSHATRAS[index], "pada": pada,
            "longitude_within_nakshatra_degrees": round(within, 8)}


def _varga_sign(longitude: float, division: int) -> int:
    sign_index, degree = _sign(longitude)
    part = min(division - 1, int(degree / (30.0 / division)))
    modality = sign_index % 3  # 0 movable, 1 fixed, 2 dual
    element = sign_index % 4   # fire, earth, air, water
    if division == 1:
        return sign_index
    if division == 2:  # Hora: Leo/Cancer, reversed for even signs
        first = 4 if sign_index % 2 == 0 else 3
        return first if part == 0 else (3 if first == 4 else 4)
    if division == 3:
        return (sign_index + part * 4) % 12
    if division == 4:
        return (sign_index + part * 3) % 12
    if division == 7:
        return (sign_index + part + (0 if sign_index % 2 == 0 else 6)) % 12
    if division == 9:
        start = sign_index if modality == 0 else (sign_index + 8) % 12 if modality == 1 else (sign_index + 4) % 12
        return (start + part) % 12
    if division == 10:
        return (sign_index + part + (0 if sign_index % 2 == 0 else 8)) % 12
    if division == 12:
        return (sign_index + part) % 12
    if division == 16:
        start = (0, 4, 8)[modality]
        return (start + part) % 12
    if division == 20:
        start = (0, 8, 4)[modality]
        return (start + part) % 12
    if division == 24:
        start = 4 if sign_index % 2 == 0 else 3
        return (start + part) % 12
    if division == 27:
        start = (0, 3, 6, 9)[element]
        return (start + part) % 12
    raise ValueError(f"Unsupported divisional chart D{division}")


def _jd_iso(jd: float) -> str:
    year, month, day, hour = swe.revjul(jd, swe.GREG_CAL)
    whole_seconds = round(hour * 3600)
    if whole_seconds >= 86400:
        # Round-off at midnight: use the next representable instant.
        from datetime import timedelta
        base = datetime(year, month, day, tzinfo=timezone.utc)
        return (base + timedelta(days=1)).isoformat().replace("+00:00", "Z")
    from datetime import timedelta
    value = datetime(year, month, day, tzinfo=timezone.utc) + timedelta(seconds=whole_seconds)
    return value.isoformat().replace("+00:00", "Z")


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
            longitude, speed = float(values[0]) % 360.0, float(values[3])
            sign_index, degree = _sign(longitude)
            longitudes[name] = longitude
            planet_rows.append({
                "name": name, "longitude": round(longitude, 8),
                "sign_index": sign_index, "sign": SIGNS[sign_index],
                "degree_in_sign": round(degree, 8), "retrograde": speed < 0,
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
                "degree_in_sign": round(degree, 8), "retrograde": True,
                "daily_motion_degrees": None, "nakshatra": _nakshatra(longitude),
            })
            longitudes[name] = longitude

        _cusps, ascmc = swe.houses_ex(jd, birth.latitude, birth.longitude,
                                      b"W", swe.FLG_SIDEREAL)
        asc_longitude = float(ascmc[0]) % 360.0
        asc_sign, asc_degree = _sign(asc_longitude)
        houses = []
        for house_number in range(1, 13):
            sign_index = (asc_sign + house_number - 1) % 12
            occupants = [p["name"] for p in planet_rows if p["sign_index"] == sign_index]
            houses.append({"house": house_number, "sign_index": sign_index,
                           "sign": SIGNS[sign_index], "planets": occupants})

        charts = {f"D{division}": self._chart(longitudes, asc_longitude, division)
                  for division in VARGAS}
        moon_nak = _nakshatra(longitudes["Moon"])
        dasha = self._vimshottari(longitudes["Moon"], jd)

        return Horoscope(
            birth={"name": birth.name, "birth_datetime": birth.birth_datetime.isoformat(),
                   "birth_datetime_utc": utc_birth.isoformat(), "latitude": birth.latitude,
                   "longitude": birth.longitude, "place_name": birth.place_name},
            settings={"ayanamsa": self.settings.ayanamsa, "node_type": self.settings.node_type,
                      "house_system": self.settings.house_system,
                      "dasha_year_days": self.settings.dasha_year_days},
            engine_version=ENGINE_VERSION, julian_day_ut=jd,
            ayanamsa_degrees=round(ayanamsa, 8),
            ascendant={"longitude": round(asc_longitude, 8), "sign_index": asc_sign,
                       "sign": SIGNS[asc_sign], "degree_in_sign": round(asc_degree, 8),
                       "nakshatra": _nakshatra(asc_longitude)},
            planets=planet_rows, houses=houses, nakshatra=moon_nak,
            charts=charts, vimshottari=dasha,
        )

    @staticmethod
    def _chart(longitudes: dict[str, float], asc_longitude: float,
               division: int) -> dict[str, Any]:
        transform = lambda value: _varga_sign(value, division)
        asc_sign = transform(asc_longitude)
        placements = []
        for name, longitude in longitudes.items():
            sign_index = transform(longitude)
            placements.append({"planet": name, "sign_index": sign_index,
                               "sign": SIGNS[sign_index],
                               "house": ((sign_index - asc_sign) % 12) + 1})
        return {"name": f"D{division}", "division": division,
                "ascendant_sign_index": asc_sign, "ascendant_sign": SIGNS[asc_sign],
                "placements": placements}

    def _vimshottari(self, moon_longitude: float, jd: float) -> dict[str, Any]:
        span = 360.0 / 27.0
        value = moon_longitude % 360.0
        nak_index = min(26, int(value / span))
        fraction_elapsed = (value - nak_index * span) / span
        first_lord_index = nak_index % 9
        first_lord = DASHA_LORDS[first_lord_index]
        first_years = DASHA_YEARS[first_lord]
        balance_years = first_years * (1.0 - fraction_elapsed)
        start_jd = jd - (first_years - balance_years) * self.settings.dasha_year_days
        periods = []
        current_jd = start_jd
        for offset in range(9):
            lord_index = (first_lord_index + offset) % 9
            lord = DASHA_LORDS[lord_index]
            years = DASHA_YEARS[lord]
            end_jd = current_jd + years * self.settings.dasha_year_days
            subperiods = []
            sub_jd = current_jd
            for sub_offset in range(9):
                sub_lord = DASHA_LORDS[(lord_index + sub_offset) % 9]
                sub_years = years * DASHA_YEARS[sub_lord] / 120.0
                sub_end = sub_jd + sub_years * self.settings.dasha_year_days
                subperiods.append({
                    "lord": sub_lord, "duration_years": round(sub_years, 8),
                    "start_julian_day": round(sub_jd, 8),
                    "end_julian_day": round(sub_end, 8),
                    "start_date_utc": _jd_iso(sub_jd), "end_date_utc": _jd_iso(sub_end),
                })
                sub_jd = sub_end
            periods.append({
                "lord": lord, "duration_years": round(years, 8),
                "remaining_at_birth_years": round(balance_years, 8) if offset == 0 else None,
                "start_julian_day": round(current_jd, 8), "end_julian_day": round(end_jd, 8),
                "start_date_utc": _jd_iso(current_jd), "end_date_utc": _jd_iso(end_jd),
                "birth_balance_period": offset == 0, "antardashas": subperiods,
            })
            current_jd = end_jd
        return {
            "system": "Vimshottari", "cycle_years": 120,
            "birth_nakshatra": NAKSHATRAS[nak_index],
            "birth_nakshatra_index": nak_index, "starting_lord": first_lord,
            "balance_at_birth_years": round(balance_years, 8),
            "mahadashas": periods,
            "note": "Mahadasha and Antardasha periods are astronomical time calculations; interpretive predictions are not generated.",
        }
