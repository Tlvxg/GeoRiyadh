# Roadmap: SCRI MVP

## Overview

Build a backend API that calculates Heat Risk Scores for Riyadh properties. The journey: establish database foundation, add geocoding capability, integrate climate data APIs, implement risk calculation algorithm, then expose via REST API.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

- [x] **Phase 1: Foundation** - Database schema and project setup
- [x] **Phase 2: Geocoding** - Address to coordinates with caching
- [x] **Phase 3: Climate Data** - Weather and satellite data integration
- [x] **Phase 4: Risk Calculation** - Heat Risk Score algorithm
- [x] **Phase 5: API Endpoint** - REST API exposure

## Phase Details

### Phase 1: Foundation
**Goal**: Database schema and project setup with Supabase/PostGIS
**Depends on**: Nothing (first phase)
**Requirements**: DB-01, DB-02, DB-03, DB-04, DB-05
**Success Criteria** (what must be TRUE):
  1. Supabase project connected and accessible
  2. PostGIS extension enabled
  3. Tables exist: properties, heat_data, risk_assessments
  4. Domain models (Pydantic schemas) validate correctly
**Research**: Likely (Supabase setup, PostGIS configuration)
**Research topics**: Supabase Python client, PostGIS geography types, JSONB patterns
**Plans**: TBD

Plans:
- [x] 01-01: Project setup and Supabase connection
- [x] 01-02: Database schema and migrations

### Phase 2: Geocoding
**Goal**: Address to coordinates with caching and fallback
**Depends on**: Phase 1
**Requirements**: GEO-01, GEO-02, GEO-03, GEO-04, GEO-05, GEO-06
**Success Criteria** (what must be TRUE):
  1. Given a Riyadh address (Arabic or English), system returns coordinates
  2. Repeated geocoding requests return cached results (no API call)
  3. When Nominatim fails, system falls back to Google Maps
  4. Coordinates outside Riyadh bounding box are rejected
**Research**: Likely (Arabic geocoding, Google Maps fallback)
**Research topics**: Nominatim rate limiting with geopy, Arabic address normalization, Google Maps Geocoding API
**Plans**: TBD

Plans:
- [x] 02-01: Nominatim client with rate limiting
- [x] 02-02: Address normalization and caching
- [x] 02-03: Google Maps fallback and validation

### Phase 3: Climate Data
**Goal**: Fetch and store weather data from external APIs
**Depends on**: Phase 1
**Requirements**: DATA-01, DATA-02, DATA-03, DATA-04, DATA-05, DATA-06
**Success Criteria** (what must be TRUE):
  1. Given coordinates, system fetches 40-year weather history from Open-Meteo
  2. Given coordinates, system fetches surface temperature from Sentinel Hub
  3. Climate data is stored with timestamps and source tracking
  4. API rate limits are respected (no 429 errors under normal use)
  5. All temperatures stored in Celsius
**Research**: Likely (Sentinel Hub evalscript, Open-Meteo API)
**Research topics**: Sentinel Hub OAuth2 and evalscript for LST, Open-Meteo historical archive API, data caching strategy
**Plans**: TBD

Plans:
- [x] 03-01: Open-Meteo client for historical weather
- [x] 03-02: Sentinel Hub client for surface temperature
- [x] 03-03: Data storage and caching layer

### Phase 4: Risk Calculation
**Goal**: Calculate Heat Risk Score from climate data
**Depends on**: Phase 3
**Requirements**: RISK-01, RISK-02, RISK-03, RISK-04, RISK-05, RISK-06, RISK-07
**Success Criteria** (what must be TRUE):
  1. Given climate data, system produces Heat Risk Score (0-100)
  2. Score includes extreme heat day counts at 40/45/48/50C thresholds
  3. Score includes temperature trend (C/decade)
  4. Score maps to health impact category
  5. Response includes risk factor breakdown
  6. Heat waves (3+ days >45C) are detected and reported
**Research**: Unlikely (pure logic, industry benchmarks known from research)
**Plans**: 2 plans created

Plans:
- [x] 04-01: Heat metrics calculation (thresholds, trends, heat waves)
- [x] 04-02: Risk score algorithm and health categories

### Phase 5: API Endpoint
**Goal**: REST API that ties everything together
**Depends on**: Phase 2, Phase 4
**Requirements**: API-01, API-02, API-03, API-04, API-05
**Success Criteria** (what must be TRUE):
  1. POST /assess accepts address, returns risk assessment
  2. GET /health returns service status
  3. Errors return meaningful messages (not raw exceptions)
  4. Requests are rate limited per client
  5. Repeated assessments for same address return cached results
**Research**: Unlikely (standard FastAPI patterns)
**Plans**: 2 plans created

Plans:
- [x] 05-01: FastAPI routes and error handling
- [x] 05-02: Rate limiting and response caching

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 2/2 | Complete | 2026-01-21 |
| 2. Geocoding | 3/3 | Complete | 2026-01-21 |
| 3. Climate Data | 3/3 | Complete | 2026-01-21 |
| 4. Risk Calculation | 2/2 | Complete | 2026-01-21 |
| 5. API Endpoint | 2/2 | Complete | 2026-01-22 |

---
*Roadmap created: 2026-01-21*
*Last updated: 2026-01-22 after Phase 5 completion*
