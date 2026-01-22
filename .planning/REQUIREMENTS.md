# Requirements: SCRI MVP

**Defined:** 2026-01-21
**Core Value:** Accurate Heat Risk Score calculation from real climate data

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Geocoding

- [x] **GEO-01**: System geocodes Riyadh addresses to coordinates via Nominatim
- [x] **GEO-02**: System accepts both Arabic and transliterated English addresses
- [x] **GEO-03**: System normalizes addresses before geocoding
- [x] **GEO-04**: System caches geocoding results permanently to avoid re-fetching
- [x] **GEO-05**: System falls back to Google Maps API when Nominatim fails
- [x] **GEO-06**: System validates coordinates are within Riyadh bounding box

### Climate Data

- [x] **DATA-01**: System fetches 40-year historical weather data from Open-Meteo
- [x] **DATA-02**: System fetches surface temperature from Sentinel Hub satellite data
- [x] **DATA-03**: System stores temperature data with timestamps and source tracking
- [x] **DATA-04**: System handles API rate limits gracefully (retry with backoff)
- [x] **DATA-05**: System caches climate data to minimize API calls (24h surface temp, 7d historical)
- [x] **DATA-06**: System converts all temperatures to Celsius on ingestion

### Risk Calculation

- [x] **RISK-01**: System calculates Heat Risk Score (0-100 scale)
- [x] **RISK-02**: System counts extreme heat days at Riyadh thresholds (40C, 45C, 48C, 50C)
- [x] **RISK-03**: System calculates temperature trend (C per decade)
- [x] **RISK-04**: System assigns health impact category (Low/Moderate/High/Very High/Extreme)
- [x] **RISK-05**: System provides risk factor breakdown (what contributes to score)
- [x] **RISK-06**: System provides confidence score for each assessment
- [x] **RISK-07**: System detects heat waves (3+ consecutive days above 45C threshold)

### Data Storage

- [x] **DB-01**: System stores properties with coordinates in PostgreSQL
- [x] **DB-02**: System uses PostGIS extension for geospatial queries
- [x] **DB-03**: System stores heat data with source tracking in JSONB
- [x] **DB-04**: System stores risk assessments with model version
- [x] **DB-05**: System connects to Supabase managed PostgreSQL

### API Endpoint

- [x] **API-01**: POST /assess accepts address and returns risk assessment
- [x] **API-02**: GET /health returns service health status
- [x] **API-03**: System returns meaningful error messages (not raw API errors)
- [x] **API-04**: System rate limits requests per client
- [x] **API-05**: System caches responses to avoid redundant calculations

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Projections

- **PROJ-01**: System projects heat risk to 2030 and 2050
- **PROJ-02**: System uses climate scenarios (SSP2-4.5, SSP5-8.5)

### Enhanced Analysis

- **ENH-01**: System calculates cooling cost estimates
- **ENH-02**: System applies urban heat island adjustment
- **ENH-03**: System calculates wet bulb temperature
- **ENH-04**: System analyzes nighttime minimum temperatures

### Expanded Coverage

- **EXP-01**: System supports cities beyond Riyadh
- **EXP-02**: System supports multiple geocoding providers (HERE, MapBox)

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Frontend/UI | MVP is backend API only |
| Property value depreciation | Financial modeling deferred to post-MVP |
| Multi-hazard assessment | Focus on heat risk excellence first |
| Insurance/loss modeling | High liability, enterprise feature |
| Real-time heat alerts | Free from meteorological services (NCM Saudi Arabia) |
| Indoor temperature modeling | Requires building data not available |
| Personalized health risk | Medical/liability concerns |
| User authentication | Public API for MVP validation |
| Global coverage | Focus on Riyadh expertise, expand later |
| Carbon footprint/emissions | Different domain (mitigation vs adaptation) |

## Traceability

Which phases cover which requirements. Updated by create-roadmap.

| Requirement | Phase | Status |
|-------------|-------|--------|
| GEO-01 | Phase 2 | Complete |
| GEO-02 | Phase 2 | Complete |
| GEO-03 | Phase 2 | Complete |
| GEO-04 | Phase 2 | Complete |
| GEO-05 | Phase 2 | Complete |
| GEO-06 | Phase 2 | Complete |
| DATA-01 | Phase 3 | Complete |
| DATA-02 | Phase 3 | Complete |
| DATA-03 | Phase 3 | Complete |
| DATA-04 | Phase 3 | Complete |
| DATA-05 | Phase 3 | Complete |
| DATA-06 | Phase 3 | Complete |
| RISK-01 | Phase 4 | Complete |
| RISK-02 | Phase 4 | Complete |
| RISK-03 | Phase 4 | Complete |
| RISK-04 | Phase 4 | Complete |
| RISK-05 | Phase 4 | Complete |
| RISK-06 | Phase 4 | Complete |
| RISK-07 | Phase 4 | Complete |
| DB-01 | Phase 1 | Complete |
| DB-02 | Phase 1 | Complete |
| DB-03 | Phase 1 | Complete |
| DB-04 | Phase 1 | Complete |
| DB-05 | Phase 1 | Complete |
| API-01 | Phase 5 | Complete |
| API-02 | Phase 5 | Complete |
| API-03 | Phase 5 | Complete |
| API-04 | Phase 5 | Complete |
| API-05 | Phase 5 | Complete |

**Coverage:**
- v1 requirements: 29 total
- Mapped to phases: 29
- Unmapped: 0 ✓

---
*Requirements defined: 2026-01-21*
*Last updated: 2026-01-22 after Phase 5 completion*
