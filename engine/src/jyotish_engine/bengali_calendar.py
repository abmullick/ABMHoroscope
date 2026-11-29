"""Bengali solar calendar calculations with explicitly separated traditions.

Drik uses Swiss Ephemeris sidereal solar longitude.
The Surya Siddhanta path uses the classical mean-motion/manda model and the
solar equation documented by the Indian Calendar Reform Committee. This is
a bounded solar-calendar implementation, not a complete reconstruction of
every historical Siddhanta procedure (e.g. local sunrise corrections).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import math
from typing import Any

import swisseph as swe

BENGALI_MONTHS = (
    "Boishakh", "Joishtho", "Asharh", "Srabon", "Bhadro", "Ashwin",
    "Kartik", "Ogrohayon", "Poush", "Magh", "Falgun", "Chaitra",
)
# Kali epoch: 18 February 3102 BCE (Julian), represented as a Julian day.
KALI_EPOCH_JD = 588465.5
KALI_SOLAR_REVOLUTIONS = 4_320_000
KALI_CIVIL_DAYS = 1_577_917_828
SUN_APOGEE_DEGREES = 77.3333333333


def _surya_siddhanta_sun_longitude(jd: float) -> float:
    """Approximate classical sidereal true solar longitude, degrees.

    Mean motion follows the Surya Siddhanta mahayuga revolution count.
    The manda equation follows the Calendar Reform Committee's compact
    solar equation (arcminutes): -133.68 sin(K) + 3.18 sin(K)^2.
    """
    elapsed = jd - KALI_EPOCH_JD
    mean = (elapsed * KALI_SOLAR_REVOLUTIONS / KALI_CIVIL_DAYS * 360.0) % 360.0
    k = math.radians((mean - SUN_APOGEE_DEGREES) % 360.0)
    equation_arcminutes = -133.68 * math.sin(k) + 3.18 * (math.sin(k) ** 2)
    return (mean + equation_arcminutes / 60.0) % 360.0


def _drik_sun_longitude(jd: float) -> float:
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    values, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
    return float(values[0]) % 360.0


def _longitude(method: str, jd: float) -> float:
    return _drik_sun_longitude(jd) if method == "drik" else _surya_siddhanta_sun_longitude(jd)


def _month_index(longitude: float) -> int:
    return int((longitude % 360.0) // 30.0)


def _solar_ingress_jd(method: str, year: int, target: float) -> float:
    """Find a solar ingress in the given Gregorian year by bisection."""
    lo = swe.julday(year, 1, 1, 0.0)
    hi = swe.julday(year + 1, 1, 1, 0.0)
    # Unwrap longitude continuously across the year.
    def progress(jd: float) -> float:
        return (_longitude(method, jd) - target) % 360.0
    # Locate the first crossing by daily scan.
    previous_jd = lo
    previous = progress(lo)
    bracket = None
    jd = lo + 1.0
    while jd <= hi:
        current = progress(jd)
        if current < previous:
            bracket = (previous_jd, jd)
            break
        previous_jd, previous = jd, current
        jd += 1.0
    if bracket is None:
        raise ValueError("Unable to locate solar ingress in requested year")
    left, right = bracket
    left_value = progress(left)
    for _ in range(48):
        mid = (left + right) / 2.0
        value = progress(mid)
        if value > left_value:
            left = mid
        else:
            right = mid
    return (left + right) / 2.0


def _jd_to_local_date(jd: float, tz: Any) -> date:
    y, m, d, hour = swe.revjul(jd, swe.GREG_CAL)
    seconds = round(hour * 3600)
    utc = datetime(y, m, d, tzinfo=timezone.utc) + timedelta(seconds=seconds)
    return utc.astimezone(tz).date()


def bengali_solar_date(instant: datetime, method: str = "drik") -> dict[str, Any]:
    """Return West Bengal-style solar month/day and Bangabda year.

    Bengali month starts on the civil day after the relevant ingress. The
    exact local sunrise/midnight boundary convention remains identified in
    metadata so this calculation is not confused with Bangladesh's fixed
    civil calendar.
    """
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("instant must be timezone-aware")
    if method not in {"drik", "surya_siddhanta"}:
        raise ValueError("calendar_method must be 'drik' or 'surya_siddhanta'")
    local_day = instant.date()
    jd = swe.julday(instant.astimezone(timezone.utc).year,
                    instant.astimezone(timezone.utc).month,
                    instant.astimezone(timezone.utc).day,
                    instant.astimezone(timezone.utc).hour
                    + instant.astimezone(timezone.utc).minute / 60
                    + instant.astimezone(timezone.utc).second / 3600)
    longitude = _longitude(method, jd)
    year = local_day.year
    candidates = []
    for ingress_year in (year - 1, year):
        for month in range(12):
            ingress = _solar_ingress_jd(method, ingress_year, month * 30.0)
            start = _jd_to_local_date(ingress, instant.tzinfo) + timedelta(days=1)
            if start <= local_day:
                candidates.append((start, month, ingress))
    if not candidates:
        raise ValueError("Unable to determine Bengali solar month")
    start, month, ingress_jd = max(candidates, key=lambda item: item[0])
    boishakh_starts = []
    for ingress_year in (year - 1, year):
        ingress = _solar_ingress_jd(method, ingress_year, 0.0)
        boishakh_starts.append(_jd_to_local_date(ingress, instant.tzinfo) + timedelta(days=1))
    latest_boishakh = max((value for value in boishakh_starts if value <= local_day), default=None)
    bangabda = (local_day.year - 593) if latest_boishakh and latest_boishakh.year == local_day.year else (local_day.year - 594)
    return {
        "method": method,
        "calendar": "West Bengal traditional solar",
        "month_index": month,
        "month": BENGALI_MONTHS[month],
        "day": (local_day - start).days + 1,
        "bangabda_year": bangabda,
        "solar_longitude_degrees": round(longitude, 8),
        "month_start_local": start.isoformat(),
        "ingress_julian_day_ut": round(ingress_jd, 8),
        "boundary_rule": "month begins on the local civil day after solar ingress; sunrise-near ingress exceptions require traditional panjika validation",
        "calculation_scope": (
            "Swiss Ephemeris Lahiri sidereal Sun" if method == "drik"
            else "Surya Siddhanta mean motion with Calendar Reform Committee solar manda equation; approximate traditional model"
        ),
    }
