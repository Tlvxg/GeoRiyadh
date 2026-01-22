# SCRI MVP

## What This Is

Backend API that calculates Heat Risk Scores for properties in Riyadh, Saudi Arabia. Given an address, it geocodes, fetches 40-year climate history plus satellite surface temperatures, and returns a comprehensive risk assessment with health impact categories.

## Core Value

Accurate Heat Risk Score calculation from real climate data. Everything else (UI, reports, projections) builds on this foundation.

## Current State (v1.0 shipped)

**Stack:** Python 3.10 + FastAPI + Supabase/PostGIS
**LOC:** 7,420 Python
**Tests:** 188 passing

**Deployed capabilities:**
- POST /api/v1/assess — address in, risk score + components out
- GET /api/v1/health — service status with DB connectivity check

## Requirements

### Validated

- ✓ Geocode Riyadh addresses to coordinates (Nominatim + Google fallback) — v1.0
- ✓ Fetch surface temperature data (Sentinel Hub Statistical API) — v1.0
- ✓ Fetch 40-year weather history (Open-Meteo Archive API) — v1.0
- ✓ Store property, heat data, and assessments in PostgreSQL — v1.0
- ✓ Calculate Heat Risk Score 0-100 from climate data — v1.0
- ✓ API endpoint: address in → risk score out — v1.0

### Active

(None — define requirements for v1.1)

### Out of Scope

- Frontend/UI — MVP is backend only
- Property value depreciation — financial modeling deferred
- Cities outside Riyadh — expand after validation
- User authentication — public API for MVP validation
- Real-time monitoring — batch/on-demand only

## Context

**Target region:** Riyadh, Saudi Arabia — extreme heat climate, growing real estate market

**Data sources integrated:**
- Sentinel Hub: Satellite-derived land surface temperature (Sentinel-3 SLSTR)
- Open-Meteo: Historical weather archive (40 years daily max/min temps)
- Nominatim: OpenStreetMap geocoding with Google Maps fallback

**Risk model (validated):**
- Heat Risk Score (0-100) with weighted components:
  - Extreme heat days: 35% (days above 45°C threshold)
  - Heat waves: 25% (3+ consecutive days above 45°C)
  - Temperature trend: 20% (°C warming per decade)
  - Surface temperature: 20% (LST anomaly above regional mean)
- Health impact categories: Low / Moderate / High / Very High / Extreme
- Confidence scoring based on data quality (0.60-1.0)

## Constraints

- **Database**: PostgreSQL via Supabase — managed, PostGIS enabled
- **Backend**: Python 3.10+ FastAPI — data science friendly
- **APIs**: Sentinel Hub (requires credentials), Open-Meteo (free), Nominatim (free)
- **Geography**: Riyadh bounding box (24.5-25.0°N, 46.5-47.0°E)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| No frontend for MVP | Focus on data accuracy first | ✓ Good — API-first enables multiple consumers |
| Supabase for database | Managed PostgreSQL, easy setup | ✓ Good — PostGIS worked well |
| Three external APIs | Each covers different data needs | ✓ Good — graceful degradation when Sentinel Hub unconfigured |
| Weighted risk scoring | Health impact most relevant to users | ✓ Good — produces meaningful differentiation |
| In-memory rate limiting | Simple for MVP single-instance | ⚠️ Revisit — needs Redis for horizontal scaling |

---
*Last updated: 2026-01-22 after v1.0 milestone*
