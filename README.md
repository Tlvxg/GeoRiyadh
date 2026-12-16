# SCRI - Saudi Climate Risk Intelligence

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)
![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-orange.svg)
![Tests](https://img.shields.io/badge/Tests-188%20passing-brightgreen.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

**Heat Risk Score API for Riyadh Properties**

[Features](#features) • [Quick Start](#quick-start) • [API Reference](#api-reference) • [Examples](#examples) • [Architecture](#architecture)

</div>

---

## Overview

SCRI calculates **Heat Risk Scores (0-100)** for properties in Riyadh, Saudi Arabia by analyzing 40 years of climate data and satellite imagery. Given an address, it returns a comprehensive risk assessment with health impact categories.

```
Address → Geocoding → Climate Data → Risk Calculation → Score + Breakdown
```

## Features

- **Geocoding** - Arabic & English address support with Nominatim + Google Maps fallback
- **Historical Weather** - 40-year temperature data from Open-Meteo Archive API
- **Satellite Data** - Land Surface Temperature from Sentinel Hub (Sentinel-3 SLSTR)
- **Risk Scoring** - Weighted algorithm with extreme heat days, heat waves, trends
- **Health Categories** - Low / Moderate / High / Very High / Extreme
- **Caching** - Multi-layer caching to minimize API calls
- **Rate Limiting** - 60 requests/minute per client IP

## Quick Start

### Prerequisites

- Python 3.10+
- Supabase account (free tier works)
- Optional: Google Maps API key, Sentinel Hub credentials

### Installation

```bash
# Clone the repository
git clone https://github.com/Tlvxg/GeoRiyadh.git
cd GeoRiyadh

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Copy environment template
cp .env.example .env
# Edit .env with your Supabase credentials
```

### Configuration

Edit `.env` with your credentials:

```env
# Required
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key

# Optional (for enhanced features)
GOOGLE_MAPS_API_KEY=your-google-key
SENTINEL_HUB_CLIENT_ID=your-sentinel-id
SENTINEL_HUB_CLIENT_SECRET=your-sentinel-secret
```

### Run the Server

```bash
uvicorn app.main:app --reload
```

Server starts at `http://localhost:8000`

### Run Tests

```bash
pytest tests/ -v
```

---

## API Reference

### POST /api/v1/assess

Calculate heat risk score for an address.

**Request:**
```json
{
  "address": "King Fahd Road, Riyadh"
}
```

**Response:**
```json
{
  "property_id": "550e8400-e29b-41d4-a716-446655440000",
  "address": "King Fahd Road, Riyadh",
  "coordinates": {
    "latitude": 24.7136,
    "longitude": 46.6753
  },
  "heat_risk_score": 72,
  "risk_level": "high",
  "health_impact_category": "High",
  "confidence": 0.85,
  "components": {
    "extreme_heat_days": {
      "days_above_40c": 120,
      "days_above_45c": 45,
      "days_above_48c": 12,
      "days_above_50c": 2
    },
    "temperature_trend_per_decade": 0.42,
    "heat_wave_count": 8,
    "surface_temperature_celsius": 52.3
  },
  "assessed_at": "2026-01-22T12:00:00Z",
  "model_version": "1.0.0",
  "data_sources": ["open_meteo", "sentinel_hub"]
}
```

### GET /api/v1/health

Check service health status.

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected"
}
```

### Error Responses

| Status | Error | Description |
|--------|-------|-------------|
| 400 | `address_not_found` | Address could not be geocoded |
| 400 | `out_of_bounds` | Coordinates outside Riyadh |
| 422 | Validation Error | Invalid request format |
| 429 | `rate_limit_exceeded` | Too many requests |
| 502 | `external_api_error` | External service failure |
| 503 | `database_unavailable` | Database connection failed |

---

## Examples

### Example 1: Assessing a Residential Address

```bash
curl -X POST http://localhost:8000/api/v1/assess \
  -H "Content-Type: application/json" \
  -d '{"address": "Al Olaya District, Riyadh"}'
```

**Response:**
```json
{
  "heat_risk_score": 68,
  "risk_level": "high",
  "health_impact_category": "High",
  "components": {
    "extreme_heat_days": {
      "days_above_40c": 115,
      "days_above_45c": 42,
      "days_above_48c": 10,
      "days_above_50c": 1
    },
    "temperature_trend_per_decade": 0.38,
    "heat_wave_count": 7,
    "surface_temperature_celsius": 48.5
  }
}
```

### Example 2: Arabic Address

```bash
curl -X POST http://localhost:8000/api/v1/assess \
  -H "Content-Type: application/json" \
  -d '{"address": "شارع الملك فهد، الرياض"}'
```

### Example 3: Python Client

```python
import httpx

async def assess_property(address: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/v1/assess",
            json={"address": address}
        )
        return response.json()

# Usage
result = await assess_property("King Abdullah Road, Riyadh")
print(f"Risk Score: {result['heat_risk_score']}/100")
print(f"Category: {result['health_impact_category']}")
```

---

## Risk Score Interpretation

| Score | Risk Level | Health Impact | Description |
|-------|------------|---------------|-------------|
| 0-20 | Very Low | Low | Minimal heat stress concern |
| 21-40 | Low | Low | Occasional heat discomfort |
| 41-60 | Moderate | Moderate | Regular heat precautions needed |
| 61-80 | High | High | Significant heat exposure risk |
| 81-100 | Very High | Extreme | Severe heat danger, outdoor activity limited |

### Score Components

The Heat Risk Score is calculated from weighted components:

| Component | Weight | Description |
|-----------|--------|-------------|
| Extreme Heat Days | 35% | Days exceeding 45°C threshold |
| Heat Waves | 25% | Events of 3+ consecutive days >45°C |
| Temperature Trend | 20% | Warming rate (°C per decade) |
| Surface Temperature | 20% | Satellite-derived land surface temp |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                       │
├─────────────────────────────────────────────────────────────────┤
│  POST /assess          GET /health          Rate Limiting       │
│       │                     │                    │               │
│       ▼                     ▼                    ▼               │
│  ┌─────────┐          ┌─────────┐         ┌──────────┐          │
│  │ Routes  │          │ Routes  │         │Middleware│          │
│  └────┬────┘          └────┬────┘         └──────────┘          │
│       │                    │                                     │
│       ▼                    ▼                                     │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                    Service Layer                         │    │
│  │  ┌──────────────┐  ┌─────────────────┐  ┌────────────┐  │    │
│  │  │  Geocoding   │  │ Risk Assessment │  │  Climate   │  │    │
│  │  │   Service    │  │    Service      │  │   Data     │  │    │
│  │  └──────┬───────┘  └────────┬────────┘  └─────┬──────┘  │    │
│  └─────────┼───────────────────┼─────────────────┼─────────┘    │
│            │                   │                 │               │
│            ▼                   ▼                 ▼               │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                   External APIs                          │    │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐  │    │
│  │  │Nominatim │  │ Google   │  │Open-Meteo│  │Sentinel │  │    │
│  │  │  (OSM)   │  │  Maps    │  │ Archive  │  │   Hub   │  │    │
│  │  └──────────┘  └──────────┘  └──────────┘  └─────────┘  │    │
│  └─────────────────────────────────────────────────────────┘    │
│                              │                                   │
│                              ▼                                   │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Supabase / PostgreSQL + PostGIS             │    │
│  │  ┌────────────┐  ┌────────────┐  ┌──────────────────┐   │    │
│  │  │ properties │  │ heat_data  │  │ risk_assessments │   │    │
│  │  └────────────┘  └────────────┘  └──────────────────┘   │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
geoRiyadh/
├── app/
│   ├── api/
│   │   ├── dependencies.py    # FastAPI dependency injection
│   │   ├── middleware.py      # Rate limiting
│   │   └── routes.py          # API endpoints
│   ├── clients/
│   │   ├── google_maps.py     # Google Maps geocoding
│   │   ├── nominatim.py       # OSM Nominatim geocoding
│   │   ├── open_meteo.py      # Historical weather data
│   │   └── sentinel_hub.py    # Satellite surface temps
│   ├── core/
│   │   ├── config.py          # Pydantic settings
│   │   └── exceptions.py      # Custom exceptions
│   ├── db/
│   │   └── client.py          # Supabase client
│   ├── models/
│   │   ├── domain/            # Business objects
│   │   └── schemas/           # API request/response
│   ├── repositories/
│   │   ├── heat_data.py       # Climate data storage
│   │   ├── property.py        # Property storage
│   │   └── risk_assessment.py # Assessment storage
│   ├── services/
│   │   ├── climate_data.py    # Climate data orchestration
│   │   ├── geocoding.py       # Address resolution
│   │   ├── heat_metrics.py    # Heat calculations
│   │   ├── normalizer.py      # Address normalization
│   │   ├── risk_assessment.py # Full assessment workflow
│   │   ├── risk_calculator.py # Scoring algorithm
│   │   └── validator.py       # Coordinate validation
│   └── main.py                # FastAPI application
├── tests/                     # 188 tests
├── .planning/                 # GSD planning docs
├── pyproject.toml
└── README.md
```

---

## Data Sources

### Open-Meteo Historical Weather Archive
- **Data**: Daily max/min temperatures
- **Range**: 1984-present (40 years)
- **Resolution**: ~9km grid
- **Rate Limit**: Fair use (no explicit limit)

### Sentinel Hub (Optional)
- **Satellite**: Sentinel-3 SLSTR
- **Data**: Land Surface Temperature
- **Resolution**: 1km
- **API**: Statistical API with OAuth2
- **Rate Limit**: Based on Processing Units

### Nominatim (OpenStreetMap)
- **Service**: Geocoding
- **Coverage**: Global
- **Rate Limit**: 1 request/second

### Google Maps (Fallback)
- **Service**: Geocoding API
- **Usage**: Arabic addresses, Nominatim failures
- **Requires**: API key with Geocoding enabled

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_KEY` | Yes | Supabase anon/service key |
| `GOOGLE_MAPS_API_KEY` | No | Google Maps Geocoding API key |
| `SENTINEL_HUB_CLIENT_ID` | No | Sentinel Hub OAuth client ID |
| `SENTINEL_HUB_CLIENT_SECRET` | No | Sentinel Hub OAuth secret |
| `APP_NAME` | No | Application name (default: SCRI) |
| `DEBUG` | No | Enable debug mode (default: false) |

---

## Development

### Running Tests

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=app --cov-report=html

# Specific test file
pytest tests/test_risk_calculator.py -v
```

### Code Quality

```bash
# Linting
ruff check app/ tests/

# Formatting
ruff format app/ tests/
```

### Database Migrations

Migrations are managed via Supabase MCP or SQL files in `.planning/`.

---

## API Screenshots

### Successful Assessment Response

```
┌────────────────────────────────────────────────────────────────┐
│ POST /api/v1/assess                                            │
├────────────────────────────────────────────────────────────────┤
│ Request:                                                       │
│ {                                                              │
│   "address": "King Fahd Road, Riyadh"                         │
│ }                                                              │
├────────────────────────────────────────────────────────────────┤
│ Response: 200 OK                                               │
│ {                                                              │
│   "heat_risk_score": 72,                                       │
│   "risk_level": "high",                                        │
│   "health_impact_category": "High",                            │
│   "confidence": 0.85,                                          │
│   "components": {                                              │
│     "extreme_heat_days": {                                     │
│       "days_above_45c": 45                                     │
│     },                                                         │
│     "temperature_trend_per_decade": 0.42,                      │
│     "heat_wave_count": 8                                       │
│   }                                                            │
│ }                                                              │
└────────────────────────────────────────────────────────────────┘
```

### Health Check

```
┌────────────────────────────────────────────────────────────────┐
│ GET /api/v1/health                                             │
├────────────────────────────────────────────────────────────────┤
│ Response: 200 OK                                               │
│ {                                                              │
│   "status": "healthy",                                         │
│   "version": "1.0.0",                                          │
│   "database": "connected"                                      │
│ }                                                              │
└────────────────────────────────────────────────────────────────┘
```

### Rate Limit Exceeded

```
┌────────────────────────────────────────────────────────────────┐
│ POST /api/v1/assess (61st request in 1 minute)                 │
├────────────────────────────────────────────────────────────────┤
│ Response: 429 Too Many Requests                                │
│ Headers: Retry-After: 42                                       │
│ {                                                              │
│   "error": "rate_limit_exceeded",                              │
│   "message": "Rate limit exceeded. Try again in 42 seconds.",  │
│   "details": { "retry_after": 42 }                             │
│ }                                                              │
└────────────────────────────────────────────────────────────────┘
```

---

## Riyadh Coverage Area

The API only accepts addresses within the Riyadh bounding box:

```
┌─────────────────────────────────────────┐
│           RIYADH BOUNDING BOX           │
│                                         │
│   North: 25.0°N  ─────────────────────  │
│          │                         │    │
│          │      ┌───────────┐      │    │
│          │      │  RIYADH   │      │    │
│          │      │   CITY    │      │    │
│          │      │  CENTER   │      │    │
│          │      └───────────┘      │    │
│          │                         │    │
│   South: 24.5°N ─────────────────────   │
│                                         │
│        West: 46.5°E    East: 47.0°E     │
└─────────────────────────────────────────┘
```

Addresses outside this area return a `400 out_of_bounds` error.

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

## Acknowledgments

- **Open-Meteo** - Free historical weather data
- **Sentinel Hub** - Satellite imagery access
- **OpenStreetMap/Nominatim** - Geocoding services
- **Supabase** - Database hosting

---

<div align="center">

**Built with [GSD](https://github.com/anthropics/claude-code) workflow**

*Shipped in 2 days: 5 phases, 12 plans, 188 tests*

</div>

## How it was built

This project was built with an AI coding agent (Claude Code) using a spec-driven workflow. Each milestone was broken into phases, and every phase has a written plan, a summary and a verification step. They are kept in [`.planning/`](./.planning) so you can follow how the project went from requirements to a tested API.
