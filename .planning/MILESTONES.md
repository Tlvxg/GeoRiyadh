# Project Milestones: SCRI

## v1.0 MVP (Shipped: 2026-01-22)

**Delivered:** Heat Risk Score API for Riyadh properties — geocodes addresses, fetches climate data, calculates risk scores.

**Phases completed:** 1-5 (12 plans total)

**Key accomplishments:**

- Supabase/PostGIS database with properties, heat_data, risk_assessments tables
- Geocoding pipeline with Nominatim primary + Google Maps fallback, Arabic support
- Climate data integration: 40-year historical weather (Open-Meteo) + satellite surface temps (Sentinel Hub)
- Heat Risk Score algorithm: weighted component scoring (extreme heat days, heat waves, trends, surface temp)
- REST API with rate limiting, caching, and comprehensive error handling

**Stats:**

- 95 files created/modified
- 7,420 lines of Python
- 5 phases, 12 plans, ~50 tasks
- 2 days from start to ship (2026-01-20 → 2026-01-22)

**Git range:** Initial commit → `docs(audit): v1.0 milestone audit passed`

**What's next:** Production deployment, user validation, potential v1.1 enhancements (projections, urban heat island adjustment)

---
