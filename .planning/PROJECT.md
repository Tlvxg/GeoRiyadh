# SCRI MVP

## What This Is

Backend service that calculates Heat Risk Scores for properties in Riyadh, Saudi Arabia. Given an address, it geocodes, fetches climate data from multiple sources, and returns a risk assessment. No frontend — API only.

## Core Value

Accurate Heat Risk Score calculation from real climate data. Everything else (UI, reports, projections) builds on this foundation.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Geocode Riyadh addresses to coordinates (Nominatim)
- [ ] Fetch surface temperature data (Sentinel Hub)
- [ ] Fetch 40-year weather history (Open-Meteo)
- [ ] Store property, heat data, and assessments in PostgreSQL
- [ ] Calculate Heat Risk Score from climate data
- [ ] API endpoint: address in → risk score out

### Out of Scope

- Frontend/UI — MVP is backend only
- Property value depreciation — future feature
- Cities outside Riyadh — expand after MVP
- User authentication — public API for now
- Real-time monitoring — batch/on-demand only

## Context

**Target region:** Riyadh, Saudi Arabia — extreme heat climate, growing real estate market

**Data sources:**
- Sentinel Hub: Satellite-derived surface temperature
- Open-Meteo: Historical weather data (40 years)
- Nominatim: OpenStreetMap geocoding

**Risk model:** Heat Risk Score (0-100) based on:
- Days above temperature thresholds (40°C, 45°C, 50°C)
- Historical temperature trends
- Extreme heat event frequency

## Constraints

- **Database**: PostgreSQL via Supabase — managed, scalable
- **Backend**: Python + FastAPI — data science friendly
- **APIs**: Free tiers of Sentinel Hub, Open-Meteo, Nominatim
- **Geography**: Riyadh bounding box only

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| No frontend for MVP | Focus on data accuracy first | — Pending |
| Supabase for database | Managed PostgreSQL, easy setup | — Pending |
| Three external APIs | Each covers different data needs | — Pending |

---
*Last updated: 2025-01-20 after milestone v1.0 initialization*
