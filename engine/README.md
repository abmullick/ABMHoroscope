# AMB Jyotish Engine

Framework-independent Python package for Parashari Vedic horoscope calculations.

The engine accepts timezone-aware birth datetimes and geographic coordinates. It has no dependency on FastAPI, persistence, HTTP, or frontend code.

## Current Phase 1 scope

- Swiss Ephemeris sidereal planetary longitudes using Lahiri ayanamsa.
- Mean or true lunar node selection.
- Ascendant and whole-sign house mapping.
- Nakshatra and Pada.
- D1 Rashi and D9 Navamsa placements.
- Vimshottari Mahadasha sequence framework.

## Important validation status

This is an initial implementation scaffold. Before relying on it for client horoscopes, validate Swiss Ephemeris house/Ascendant conventions, divisional-chart rules, dasha start/balance/date calculations, and boundary cases against independently verified references. Antardasha, Pratyantardasha, Shadbala, Ashtakavarga, yogas and interpretation rules are not yet implemented.

## Install

```bash
pip install -e .
```

## Use without a web server

```python
from datetime import datetime
from jyotish_engine import AstrologySettings, BirthDetails, JyotishCalculator

birth = BirthDetails(
    name="Example",
    birth_datetime=datetime.fromisoformat("2000-01-01T12:00:00+05:30"),
    latitude=22.5726,
    longitude=88.3639,
    place_name="Kolkata, India",
)
chart = JyotishCalculator(AstrologySettings()).generate_horoscope(birth)
print(chart.to_dict())
```
