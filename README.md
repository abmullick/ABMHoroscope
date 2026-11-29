# ABM Horoscope

A stateless, Python-based Parashari Vedic astrology application.

## Architecture

- `engine/`: framework-independent Python calculation package.
- `backend/`: FastAPI HTTP adapter; imports the engine but contains no astrology formulas.
- `frontend/`: React + TypeScript + Vite single-page application.
- No database, Redis, server-side profile storage, or persistent file storage.

## Development status

This repository starts with the Phase 1 foundation. The engine exposes typed birth inputs and calculation settings, and uses Swiss Ephemeris through `pyswisseph` for astronomical calculations. Parashari-derived outputs are versioned and tested separately from the API.

**Licensing gate:** Swiss Ephemeris is dual-licensed. Before offering a closed-source commercial public service, obtain and configure the appropriate professional licence or choose a compliant AGPL distribution model. Review the licences of all dependencies before launch.

## Local development

### Backend

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ./engine
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL=http://localhost:8000` in `frontend/.env.local` if needed.

## Render

The root `render.yaml` defines a free static frontend and free Python web service. Configure the frontend's API URL to the deployed backend URL in the Render dashboard.

Free web services sleep when idle and have ephemeral filesystems. This app intentionally does not rely on server-side persistence.

## Accuracy and scope

Phase 1 is a calculation foundation, not a claim of professionally certified predictions. Validate outputs against independently sourced reference charts using identical birth-time, ayanamsa, node, ephemeris, and house conventions before public release. Birth time and historical timezone accuracy are essential.


## Bhava Chalit

The horoscope response and UI include a separate Sripati Bhava Chalit chart alongside the unchanged D1 Rashi chart. Swiss Ephemeris calculates the Sripati house boundaries; the response includes bhava madhya, sandhi boundaries, house spans, graha house assignments, and shifts relative to the D1 whole-sign houses.
