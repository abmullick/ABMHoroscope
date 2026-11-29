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
from .bengali_calendar import bengali_solar_date

ENGINE_VERSION = "0.4.0"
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


def _forward_arc(start, end):
    return (end - start) % 360.0


def _sripati_bhava_chalit(cusps, planets, asc_sign_index):
    if len(cusps) != 12:
        raise ValueError('Swiss Ephemeris did not return twelve Sripati cusps')
    boundaries = [float(value) % 360.0 for value in cusps]
    spans = [_forward_arc(boundaries[i], boundaries[(i + 1) % 12]) for i in range(12)]
    if any(span <= 0.0 for span in spans) or abs(sum(spans) - 360.0) > 1e-5:
        raise ValueError('Invalid Sripati house boundaries returned by Swiss Ephemeris')
    placements = []
    occupants = {house: [] for house in range(1, 13)}
    for planet in planets:
        longitude = float(planet['longitude']) % 360.0
        bhava_house = next((i + 1 for i, (start, span) in enumerate(zip(boundaries, spans))
                            if _forward_arc(start, longitude) < span), None)
        if bhava_house is None:
            raise ValueError('Unable to assign a planet to a Sripati bhava')
        whole_sign_house = ((int(planet['sign_index']) - asc_sign_index) % 12) + 1
        occupants[bhava_house].append(planet['name'])
        placements.append({'planet': planet['name'], 'longitude': round(longitude, 8),
            'sign_index': int(planet['sign_index']), 'sign': planet['sign'],
            'degree_in_sign': round(float(planet['degree_in_sign']), 8),
            'retrograde': bool(planet['retrograde']), 'bhava_house': bhava_house,
            'whole_sign_house': whole_sign_house, 'shifted': bhava_house != whole_sign_house})
    houses = []
    for i, (start, span) in enumerate(zip(boundaries, spans)):
        madhya = (start + span / 2.0) % 360.0
        sign_index, degree = _sign(madhya)
        houses.append({'house': i + 1, 'start_longitude': round(start, 8),
            'end_longitude': round(boundaries[(i + 1) % 12], 8),
            'span_degrees': round(span, 8), 'madhya_longitude': round(madhya, 8),
            'madhya_sign_index': sign_index, 'madhya_sign': SIGNS[sign_index],
            'madhya_degree_in_sign': round(degree, 8), 'planets': occupants[i + 1]})
    return {'method': 'sripati', 'method_label': 'Sripati Paddhati',
            'boundary_convention': 'Bhava sandhi; half-open arcs [start, end)',
            'houses': houses, 'placements': placements}


PANCHANGA_YOGAS = (
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
    "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", "Parigha",
    "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
)
KARANA_MOVABLE = ("Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti")
KARANA_FIXED = ("Kimstughna", "Shakuni", "Chatushpada", "Naga")


def _panchanga(sun_longitude: float, moon_longitude: float) -> dict[str, Any]:
    """Traditional five-limb Panchanga at the exact birth instant."""
    elongation = (moon_longitude - sun_longitude) % 360.0
    tithi_index = min(29, int(elongation / 12.0))
    tithi_number = (tithi_index % 15) + 1
    paksha = "Shukla" if tithi_index < 15 else "Krishna"
    yoga_index = min(26, int(((sun_longitude + moon_longitude) % 360.0) / (360.0 / 27.0)))
    karana_index = min(59, int(elongation / 6.0))
    if karana_index == 0:
        karana = KARANA_FIXED[0]
    elif karana_index >= 57:
        karana = KARANA_FIXED[karana_index - 56]
    else:
        karana = KARANA_MOVABLE[(karana_index - 1) % 7]
    return {
        "tithi": {"number": tithi_number, "name": f"{paksha} {tithi_number}",
                  "paksha": paksha, "elapsed_fraction": round((elongation % 12.0) / 12.0, 8)},
        "yoga": {"index": yoga_index + 1, "name": PANCHANGA_YOGAS[yoga_index]},
        "karana": {"index": karana_index + 1, "name": karana},
        "elongation_degrees": round(elongation, 8),
        "sum_longitude_degrees": round((sun_longitude + moon_longitude) % 360.0, 8),
    }


def _solar_event(jd: float, geopos: tuple[float, float, float], event: int,
                 direction: str) -> float | None:
    """Find the nearest requested sunrise/sunset Julian day around the birth instant."""
    candidates: list[float] = []
    for offset in (-1.0, 0.0, 1.0):
        try:
            _status, times = swe.rise_trans(
                jd + offset, swe.SUN, event, geopos,
                0.0, 15.0, swe.FLG_SWIEPH,
            )
            value = float(times[0])
            if value > 0:
                candidates.append(value)
        except Exception:
            continue
    if direction == "previous":
        valid = [value for value in candidates if value <= jd]
        return max(valid) if valid else None
    valid = [value for value in candidates if value >= jd]
    return min(valid) if valid else None


def _panchanga_sun_times(jd: float, latitude: float, longitude: float,
                         birth_timezone: Any) -> dict[str, Any]:
    geopos = (longitude, latitude, 0.0)
    sunrise = _solar_event(jd, geopos, swe.CALC_RISE, "previous")
    sunset = _solar_event(jd, geopos, swe.CALC_SET, "next")
    result: dict[str, Any] = {"sunrise_utc": _jd_iso(sunrise) if sunrise else None,
                              "sunset_utc": _jd_iso(sunset) if sunset else None,
                              "sunrise_local": None, "sunset_local": None,
                              "ishtakaal_ghati": None, "ishtakaal_pala": None}
    if sunrise is not None:
        from datetime import timedelta
        sunrise_utc = datetime.fromisoformat(_jd_iso(sunrise).replace("Z", "+00:00"))
        local_sunrise = sunrise_utc.astimezone(birth_timezone)
        result["sunrise_local"] = local_sunrise.isoformat()
        elapsed_seconds = max(0.0, (jd - sunrise) * 86400.0)
        ghati_total = elapsed_seconds / 1440.0
        result["ishtakaal_ghati"] = int(ghati_total)
        result["ishtakaal_pala"] = round((ghati_total % 1.0) * 60.0, 2)
    if sunset is not None:
        sunset_utc = datetime.fromisoformat(_jd_iso(sunset).replace("Z", "+00:00"))
        result["sunset_local"] = sunset_utc.astimezone(birth_timezone).isoformat()
    return result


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



def _rule_based_remedies(asc_sign: int, planets: list[dict[str, Any]],
                         bhava_chalit: dict[str, Any], dasha: dict[str, Any]) -> dict[str, Any]:
    """Deterministic, chart-grounded traditional remedy reference candidates.

    Gemstone/root pairs are cultural associations, not personalised prescriptions.
    Active Dasha is a timing context, never proof of affliction.
    """
    by_name = {p["name"]: p for p in planets}
    placements = {p["planet"]: p for p in bhava_chalit.get("placements", [])}
    current = dasha.get("current", {})
    catalogue = {
        "Sun": ("Ruby", "বেলমূল", "Aegle marmelos"),
        "Moon": ("Natural pearl", "ক্ষীরিণী মূল", "Manilkara hexandra"),
        "Mars": ("Red coral", "অনন্তমূল", "Hemidesmus indicus"),
        "Mercury": ("Emerald", "বৃদ্ধদারক / বিধারা মূল", "Argyreia speciosa"),
        "Jupiter": ("Yellow sapphire", "হলুদের মূল", "Curcuma longa"),
        "Venus": ("Diamond", "খস / ভেটিভার মূল", "Chrysopogon zizanioides"),
        "Saturn": ("Blue sapphire", "শমী মূল", "Prosopis cineraria"),
        "Rahu": ("Hessonite garnet", "দূর্বামূল", "Cynodon dactylon"),
        "Ketu": ("Cat's eye chrysoberyl", "কুশমূল", "Desmostachya bipinnata"),
    }
    bengali_planets = {"Sun":"সূর্য","Moon":"চন্দ্র","Mars":"মঙ্গল","Mercury":"বুধ",
        "Jupiter":"বৃহস্পতি","Venus":"শুক্র","Saturn":"শনি","Rahu":"রাহু","Ketu":"কেতু"}
    findings: list[dict[str, Any]] = []
    active_periods = (
        ("mahadasha", current.get("mahadasha"), "Mahadasha"),
        ("antardasha", current.get("antardasha"), "Antardasha"),
    )
    seen: set[str] = set()
    for period_type, lord, period_label in active_periods:
        if not lord or lord not in by_name or lord in seen:
            continue
        seen.add(lord)
        planet = by_name[lord]
        bhava = placements.get(lord, {}).get("bhava_house")
        gemstone, root_name, botanical_name = catalogue[lord]
        findings.append({
            "priority": len(findings) + 1, "category": "dasha_focus",
            "planet": lord, "period_type": period_type,
            "issue": f"{period_label} focus: {lord} ({bengali_planets[lord]})",
            "chart_basis": f"Current Vimshottari {period_label}: {lord}; sign {planet['sign']}"
                + (f", Sripati Bhava {bhava}" if bhava else "")
                + ". This is timing context, not an affliction.",
            "recommended_focus": f"Review the {period_label.lower()} lord's functional role, dignity, aspects and Navamsha before considering any strengthening remedy. Use this period for measured, practical decisions.",
            "gemstone": f"{gemstone} (traditional association only; not a prescription to wear)",
            "plant_root": f"{root_name} ({botanical_name}; traditional association only)",
            "mantra": f"Om {lord} Namah (optional traditional nama-mantra; pronunciation and lineage practice may vary)",
            "simple_alternative": "A brief daily reflection and one constructive action; no gemstone or root is required.",
            "caution": "Do not wear this gemstone solely because its planet rules the current period. Confirm functional beneficence, strength, affliction and divisional-chart support with a qualified practitioner. Plant identification and ritual practice vary by region; never ingest or apply a root medicinally based on this display.",
            "confidence": "High for current period calculation; traditional association only for gemstone/root",
        })
    for planet_name, place in placements.items():
        house = place.get("bhava_house")
        if house not in {6, 8, 12} or planet_name not in by_name:
            continue
        if any(x.get("planet") == planet_name and x.get("category") == "bhava_observation" for x in findings):
            continue
        planet = by_name[planet_name]
        findings.append({
            "priority": len(findings) + 1, "category": "bhava_observation",
            "planet": planet_name, "issue": f"Bhava {house} placement to review",
            "chart_basis": f"{planet_name} is placed in Sripati Bhava {house}; sign {planet['sign']}. House occupancy alone is not proof of affliction.",
            "recommended_focus": "Review the house lord, planetary dignity, aspects, functional role and Navamsha before selecting any remedial measure.",
            "gemstone": None, "plant_root": None, "mantra": "",
            "simple_alternative": "Optional no-cost reflective or charitable practice; no specific ritual is required.",
            "caution": "Do not strengthen this planet with a gemstone solely because it occupies this house.",
            "confidence": "High for calculated house placement; interpretive significance requires further review",
        })
    findings = findings[:5]
    for index, item in enumerate(findings, 1):
        item["priority"] = index
    return {
        "method": "deterministic_rules_v2",
        "status": "traditional_reference_candidates",
        "remedies": findings,
        "overall_note": "This section is generated by fixed rules, not AI. The first entries identify the active Vimshottari Mahadasha and Antardasha; lower entries flag selected Sripati placements for review. Gemstone and plant-root names are traditional planetary associations, not personalised prescriptions. Regional and lineage catalogues vary. A full functional-benefic, dignity, aspect and divisional-chart review is required before wearing anything. Jyotish remedies are cultural beliefs, not scientifically established interventions.",
    }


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

        sripati_cusps, _sripati_ascmc = swe.houses_ex(
            jd, birth.latitude, birth.longitude, b"S", swe.FLG_SIDEREAL
        )
        bhava_chalit = _sripati_bhava_chalit(sripati_cusps, planet_rows, asc_sign)

        charts = {f"D{division}": self._chart(longitudes, asc_longitude, division)
                  for division in VARGAS}
        moon_nak = _nakshatra(longitudes["Moon"])
        panchanga = _panchanga(longitudes["Sun"], longitudes["Moon"])
        bengali_calendar = bengali_solar_date(birth.birth_datetime, self.settings.calendar_method)
        panchanga.update(_panchanga_sun_times(
            jd, birth.latitude, birth.longitude, birth.birth_datetime.tzinfo
        ))
        dasha = self._vimshottari(longitudes["Moon"], jd)
        marriage = self._marriage_analysis(planet_rows, asc_sign, charts["D9"], dasha)
        remedies = _rule_based_remedies(asc_sign, planet_rows, bhava_chalit, dasha)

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
            planets=planet_rows, houses=houses, bhava_chalit=bhava_chalit, nakshatra=moon_nak,
            panchanga=panchanga, bengali_calendar=bengali_calendar, charts=charts, vimshottari=dasha, marriage_analysis=marriage, remedies=remedies,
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


    @staticmethod
    def _marriage_analysis(planets: list[dict[str, Any]], asc_sign: int,
                           navamsa: dict[str, Any], dasha: dict[str, Any]) -> dict[str, Any]:
        """Rule-based marriage indicators; descriptive tradition, not certainty."""
        sign_lords = {
            0: "Mars", 1: "Venus", 2: "Mercury", 3: "Moon",
            4: "Sun", 5: "Mercury", 6: "Venus", 7: "Mars",
            8: "Jupiter", 9: "Saturn", 10: "Saturn", 11: "Jupiter",
        }
        own_signs = {
            "Sun": {4}, "Moon": {3}, "Mars": {0, 7},
            "Mercury": {2, 5}, "Jupiter": {8, 11},
            "Venus": {1, 6}, "Saturn": {9, 10},
        }
        exalted = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5,
                   "Jupiter": 3, "Venus": 11, "Saturn": 6}
        debilitated = {"Sun": 6, "Moon": 7, "Mars": 3, "Mercury": 11,
                       "Jupiter": 9, "Venus": 5, "Saturn": 0}
        by_name = {p["name"]: p for p in planets}
        seventh_sign = (asc_sign + 6) % 12
        seventh_lord = sign_lords[seventh_sign]
        lord = by_name[seventh_lord]
        occupants = [p for p in planets if p["sign_index"] == seventh_sign]
        aspects: list[dict[str, str]] = []
        aspect_houses = {
            "Mars": {4, 7, 8}, "Jupiter": {5, 7, 9},
            "Saturn": {3, 7, 10},
        }
        for planet in planets:
            distance = ((seventh_sign - planet["sign_index"]) % 12) + 1
            houses_aspected = aspect_houses.get(planet["name"], {7})
            if distance in houses_aspected:
                aspects.append({"planet": planet["name"], "kind": "aspect"})
        score = 50
        evidence: list[dict[str, str]] = []
        if lord["sign_index"] in own_signs.get(seventh_lord, set()):
            score += 12
            evidence.append({"factor": "Seventh lord in own sign", "effect": "supportive", "detail": seventh_lord})
        elif exalted.get(seventh_lord) == lord["sign_index"]:
            score += 14
            evidence.append({"factor": "Seventh lord exalted", "effect": "supportive", "detail": seventh_lord})
        elif debilitated.get(seventh_lord) == lord["sign_index"]:
            score -= 12
            evidence.append({"factor": "Seventh lord debilitated", "effect": "challenging", "detail": seventh_lord})
        lord_house = ((lord["sign_index"] - asc_sign) % 12) + 1
        if lord_house in {1, 4, 5, 7, 9, 10}:
            score += 7
            evidence.append({"factor": "Seventh lord in a kendra/trikona", "effect": "supportive", "detail": f"House {lord_house}"})
        for p in occupants:
            if p["name"] in {"Jupiter", "Venus", "Mercury", "Moon"}:
                score += 7
                effect = "supportive"
            else:
                score -= 7
                effect = "challenging"
            evidence.append({"factor": "Planet occupying seventh house", "effect": effect, "detail": p["name"]})
        for item in aspects:
            name = item["planet"]
            if name in {"Jupiter", "Venus", "Mercury", "Moon"}:
                score += 6
                effect = "supportive"
            elif name in {"Saturn", "Mars", "Rahu", "Ketu", "Sun"}:
                score -= 5
                effect = "challenging"
            else:
                continue
            evidence.append({"factor": "Planetary aspect on seventh house", "effect": effect, "detail": name})
        venus = by_name["Venus"]
        if venus["sign_index"] in own_signs["Venus"] or exalted["Venus"] == venus["sign_index"]:
            score += 6
            evidence.append({"factor": "Venus in own/exalted sign", "effect": "supportive", "detail": venus["sign"]})
        elif debilitated["Venus"] == venus["sign_index"]:
            score -= 6
            evidence.append({"factor": "Venus debilitated", "effect": "challenging", "detail": venus["sign"]})
        d9_seventh_sign = (navamsa["ascendant_sign_index"] + 6) % 12
        d9_occupants = [p for p in navamsa["placements"] if p["sign_index"] == d9_seventh_sign]
        d9_lord = sign_lords[d9_seventh_sign]
        d9_lord_placement = next(p for p in navamsa["placements"] if p["planet"] == d9_lord)
        if d9_lord_placement["house"] in {1, 4, 5, 7, 9, 10}:
            score += 7
            evidence.append({"factor": "Navamsa seventh lord in kendra/trikona", "effect": "supportive", "detail": d9_lord})
        else:
            evidence.append({"factor": "Navamsa seventh lord placement", "effect": "mixed", "detail": f'{d9_lord} in house {d9_lord_placement["house"]}'})
        if any(p["planet"] in {"Jupiter", "Venus", "Mercury", "Moon"} for p in d9_occupants):
            score += 5
            evidence.append({"factor": "Benefic influence in Navamsa seventh house", "effect": "supportive", "detail": ", ".join(p["planet"] for p in d9_occupants)})
        if any(p["planet"] in {"Saturn", "Mars", "Rahu", "Ketu"} for p in d9_occupants):
            score -= 5
            evidence.append({"factor": "Malefic influence in Navamsa seventh house", "effect": "challenging", "detail": ", ".join(p["planet"] for p in d9_occupants)})
        score = max(0, min(100, score))
        category = "supportive" if score >= 62 else "mixed" if score >= 42 else "challenging"

        significators = {seventh_lord, "Venus", "Jupiter"}
        significators.update(p["name"] for p in occupants)
        significators.update(item["planet"] for item in aspects)
        # Include planets joined to the seventh lord by sign.
        significators.update(p["name"] for p in planets if p["sign_index"] == lord["sign_index"])
        windows = []
        for maha in dasha.get("mahadashas", []):
            for antar in maha.get("antardashas", []):
                active = [name for name in (maha["lord"], antar["lord"]) if name in significators]
                if active:
                    windows.append({
                        "mahadasha": maha["lord"], "antardasha": antar["lord"],
                        "start_date_utc": antar["start_date_utc"],
                        "end_date_utc": antar["end_date_utc"],
                        "duration_years": antar["duration_years"],
                        "significators": active,
                    })
        return {
            "method": "Parashari rule-based indicators",
            "score": score, "assessment": category,
            "seventh_house": {"sign_index": seventh_sign, "lord": seventh_lord,
                              "occupants": [p["name"] for p in occupants]},
            "seventh_lord": {"planet": seventh_lord, "sign": lord["sign"],
                             "house": lord_house, "degree_in_sign": lord["degree_in_sign"]},
            "venus": {"sign": venus["sign"], "house": ((venus["sign_index"] - asc_sign) % 12) + 1},
            "navamsa": {"seventh_sign": ("Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces")[d9_seventh_sign],
                        "seventh_lord": d9_lord, "seventh_lord_house": d9_lord_placement["house"],
                        "seventh_house_occupants": [p["planet"] for p in d9_occupants]},
            "evidence": evidence,
            "timing_windows": windows[:24],
            "timing_basis": "Vimshottari Mahadasha–Antardasha periods of the seventh lord, Venus, Jupiter and planets connected with the seventh house.",
            "limitations": "Traditional astrological indicators only; not a scientifically validated prediction. Dasha windows are candidate periods, not guaranteed marriage dates. Transit confirmation and birth-time accuracy require separate assessment.",
        }

    def _vimshottari(self, moon_longitude: float, jd: float) -> dict[str, Any]:
        """Calculate Vimshottari Mahadasha, Antardasha and Pratyantardasha."""
        span = 360.0 / 27.0
        value = moon_longitude % 360.0
        nak_index = min(26, int(value / span))
        within_degrees = value - nak_index * span
        fraction_elapsed = within_degrees / span
        first_lord_index = nak_index % 9
        first_lord = DASHA_LORDS[first_lord_index]
        first_years = DASHA_YEARS[first_lord]
        elapsed_years = first_years * fraction_elapsed
        balance_years = first_years - elapsed_years
        start_jd = jd - elapsed_years * self.settings.dasha_year_days
        periods: list[dict[str, Any]] = []
        transitions: list[dict[str, Any]] = []
        current_jd = start_jd
        for offset in range(9):
            lord_index = (first_lord_index + offset) % 9
            lord = DASHA_LORDS[lord_index]
            years = DASHA_YEARS[lord]
            end_jd = current_jd + years * self.settings.dasha_year_days
            subperiods: list[dict[str, Any]] = []
            sub_jd = current_jd
            for sub_offset in range(9):
                sub_lord = DASHA_LORDS[(lord_index + sub_offset) % 9]
                sub_years = years * DASHA_YEARS[sub_lord] / 120.0
                sub_end = sub_jd + sub_years * self.settings.dasha_year_days
                pratyantardashas: list[dict[str, Any]] = []
                praty_jd = sub_jd
                for praty_offset in range(9):
                    praty_lord = DASHA_LORDS[(lord_index + sub_offset + praty_offset) % 9]
                    praty_years = sub_years * DASHA_YEARS[praty_lord] / 120.0
                    praty_end = praty_jd + praty_years * self.settings.dasha_year_days
                    pratyantardashas.append({
                        "lord": praty_lord, "duration_years": round(praty_years, 10),
                        "start_julian_day": round(praty_jd, 10),
                        "end_julian_day": round(praty_end, 10),
                        "start_date_utc": _jd_iso(praty_jd), "end_date_utc": _jd_iso(praty_end),
                    })
                    praty_jd = praty_end
                subperiods.append({
                    "lord": sub_lord, "duration_years": round(sub_years, 10),
                    "start_julian_day": round(sub_jd, 10), "end_julian_day": round(sub_end, 10),
                    "start_date_utc": _jd_iso(sub_jd), "end_date_utc": _jd_iso(sub_end),
                    "pratyantardashas": pratyantardashas,
                })
                sub_jd = sub_end
            if offset:
                transitions.append({
                    "from_lord": periods[-1]["lord"], "to_lord": lord,
                    "transition_date_utc": _jd_iso(current_jd),
                    "transition_julian_day": round(current_jd, 10),
                })
            periods.append({
                "lord": lord, "duration_years": round(years, 8),
                "remaining_at_birth_years": round(balance_years, 8) if offset == 0 else None,
                "start_julian_day": round(current_jd, 10), "end_julian_day": round(end_jd, 10),
                "start_date_utc": _jd_iso(current_jd), "end_date_utc": _jd_iso(end_jd),
                "birth_balance_period": offset == 0, "antardashas": subperiods,
            })
            current_jd = end_jd

        now = datetime.now(timezone.utc)
        now_hour = now.hour + now.minute / 60.0 + now.second / 3600.0 + now.microsecond / 3_600_000_000.0
        now_jd = swe.julday(now.year, now.month, now.day, now_hour)
        current_maha = next((p for p in periods if p["start_julian_day"] <= now_jd < p["end_julian_day"]), None)
        current_antar = next((p for p in current_maha["antardashas"] if p["start_julian_day"] <= now_jd < p["end_julian_day"]), None) if current_maha else None
        current_praty = next((p for p in current_antar["pratyantardashas"] if p["start_julian_day"] <= now_jd < p["end_julian_day"]), None) if current_antar else None
        current = {
            "as_of_utc": now.isoformat().replace("+00:00", "Z"),
            "mahadasha": current_maha["lord"] if current_maha else None,
            "antardasha": current_antar["lord"] if current_antar else None,
            "pratyantardasha": current_praty["lord"] if current_praty else None,
            "mahadasha_start_utc": current_maha["start_date_utc"] if current_maha else None,
            "mahadasha_end_utc": current_maha["end_date_utc"] if current_maha else None,
            "antardasha_start_utc": current_antar["start_date_utc"] if current_antar else None,
            "antardasha_end_utc": current_antar["end_date_utc"] if current_antar else None,
        }
        return {
            "system": "Vimshottari", "cycle_years": 120,
            "birth_nakshatra": NAKSHATRAS[nak_index], "birth_nakshatra_index": nak_index,
            "moon_longitude_degrees": round(value, 10),
            "nakshatra_span_degrees": round(span, 10),
            "elapsed_degrees_in_nakshatra": round(within_degrees, 10),
            "elapsed_fraction": round(fraction_elapsed, 12),
            "elapsed_fraction_percent": round(fraction_elapsed * 100.0, 8),
            "starting_lord": first_lord,
            "elapsed_at_birth_years": round(elapsed_years, 10),
            "balance_at_birth_years": round(balance_years, 10),
            "mahadashas": periods, "current": current, "dasha_sandhi": transitions,
            "year_length_days": self.settings.dasha_year_days,
            "note": "Dates use the configured dasha-year length. Current periods are evaluated at report-generation time (UTC).",
        }
