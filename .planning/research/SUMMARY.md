# Research Summary: SCRI MVP

**Researched:** 2026-01-20
**Domain:** Climate Risk API for Riyadh Properties
**Overall Confidence:** HIGH

---

## Executive Summary

Research confirms the SCRI MVP is achievable with a minimal stack. **Climate libraries are NOT needed** — the external APIs (Sentinel Hub, Open-Meteo, Nominatim) return simple JSON that standard Python can handle. The main engineering challenge is orchestrating three external APIs with their respective rate limits and failure modes.

### Key Findings

| Dimension | Finding | Confidence |
|-----------|---------|------------|
| **Stack** | 10 core dependencies. No xarray/netCDF4/climate-indices needed. | HIGH |
| **Features** | Heat Risk Score (0-100) + extreme heat day counts + trend analysis | HIGH |
| **Architecture** | Layered services, aggressive caching, circuit breakers | HIGH |
| **Pitfalls** | 23 specific issues identified. Arabic geocoding is unreliable. | MEDIUM |

---

## Answer to Your Question: Do We Need Climate Libraries?

**NO.** Climate libraries exist for:
- Multi-dimensional gridded data (NetCDF, GRIB files)
- Complex climate convention handling
- Large-scale reanalysis that exceeds RAM

**Our use case is different:**
- APIs return simple JSON arrays
- Single-point time series (one property at a time)
- Basic statistics (percentiles, averages, trends)
- NumPy + Pandas handle everything

**Minimal viable stack (10 dependencies):**
```
fastapi, uvicorn, pydantic, pydantic-settings
httpx (async HTTP)
geopy (Nominatim rate limiting)
sentinelhub (OAuth2 token management)
numpy, pandas (calculations)
supabase (database)
```

**Do NOT include:** xarray, netCDF4, climate-indices, geopandas, rasterio

---

## Critical Discoveries

### 1. Riyadh Temperature Thresholds

Standard US "extreme heat" (35°C) is **baseline normal** in Riyadh summers. Use calibrated thresholds:

| Category | Temperature | Meaning |
|----------|-------------|---------|
| Hot | >40°C | Common summer day |
| Very Hot | >45°C | Significant health risk |
| Dangerous | >48°C | Limit outdoor exposure |
| Extreme | >50°C | Near habitability limit |

### 2. API Rate Limits Are Critical

| API | Limit | Strategy |
|-----|-------|----------|
| Nominatim | 1 req/sec ABSOLUTE | Cache forever, use geopy RateLimiter |
| Sentinel Hub | Request + PU limits | Small images, monitor dashboard |
| Open-Meteo | ~10k/day (inconsistent) | Cache 7 days, batch requests |

### 3. Arabic Address Geocoding Is Unreliable

Nominatim/OSM has poor Saudi Arabia coverage. Plan for:
- Multi-provider fallback (Nominatim → Google → cached)
- Accept both Arabic and transliterated addresses
- Pre-validate against known Riyadh neighborhoods

### 4. Land Surface Temperature ≠ Air Temperature

Satellite LST can be 20-30°C higher than air temperature in desert cities. Keep them separate:
- **Open-Meteo** → Air temperature (for standard heat indices)
- **Sentinel Hub** → Surface temperature (for urban heat island analysis)

---

## Implications for Roadmap

Based on research, suggested phase structure:

### Phase 1: Foundation & Data Layer
**Rationale:** Everything depends on database schema and coordinate conventions. Rate limiting must be built in from day one.

**Addresses:**
- P9, P10 (Nominatim limits/headers)
- P13 (Coordinate confusion)
- P21-23 (Error handling, async design)

**Delivers:**
- PostgreSQL schema with PostGIS
- Domain models and Pydantic schemas
- Configuration and environment setup

---

### Phase 2: Geocoding Service
**Rationale:** Simplest external API, validates HTTP patterns before tackling complex integrations.

**Addresses:**
- P11-12 (Arabic geocoding, OSM quality)
- Caching strategy

**Delivers:**
- Nominatim client with rate limiting
- Address normalization
- Geocoding cache in database

---

### Phase 3: Climate Data Services
**Rationale:** Build Open-Meteo first (simpler), then Sentinel Hub (OAuth complexity).

**Addresses:**
- P1-5 (Sentinel Hub: PU, rate limits, tokens, LST, clouds)
- P6-8 (Open-Meteo: rate limits, delays, formats)
- P14, P16 (Temporal alignment, unit consistency)

**Delivers:**
- Open-Meteo client for 40-year weather history
- Sentinel Hub client for surface temperature
- Data storage in heat_data table

---

### Phase 4: Risk Calculation Engine
**Rationale:** Pure logic, no I/O. Depends on data layer being complete.

**Addresses:**
- P15 (Missing data graceful degradation)
- P17-20 (LST vs air temp, humidity, UHI, nighttime)

**Delivers:**
- Heat Risk Score algorithm (0-100)
- Riyadh-calibrated thresholds
- Score component breakdown

---

### Phase 5: API Endpoint
**Rationale:** Thin layer over services. Build last once all components work.

**Delivers:**
- POST /assess endpoint
- GET /health endpoint
- Error handlers and response formatting

---

### Phase ordering rationale:

1. **Foundation first** — Database schema defines contracts. Coordinate conventions prevent bugs.
2. **Nominatim before climate APIs** — Simplest, validates patterns, required for all lookups.
3. **Open-Meteo before Sentinel Hub** — No auth, easier testing, provides fallback data.
4. **Calculation after data** — Can't calculate without data. Pure logic is easy to unit test.
5. **API last** — Just wiring. Services already work.

### Research flags for phases:

- **Phase 3 (Sentinel Hub):** Likely needs deeper research on evalscript for LST calculation specific to Sentinel-3 SLSTR.
- **Phase 4 (Risk Calculation):** Recommended hybrid scoring approach needs validation against Saudi meteorological data.
- **Phase 2 (Geocoding):** Consider testing Google Maps API as fallback for Arabic addresses.

---

## Files Created

| File | Contents |
|------|----------|
| `STACK.md` | 10-dependency stack recommendation, code examples, anti-patterns |
| `FEATURES.md` | Table stakes (5), nice-to-have (7), anti-features (7), Riyadh thresholds |
| `ARCHITECTURE.md` | Data flow, component boundaries, database schema, caching, error handling |
| `PITFALLS.md` | 23 specific pitfalls with prevention strategies and phase assignments |

---

## Confidence Assessment

| Area | Confidence | Reason |
|------|------------|--------|
| Stack recommendation | HIGH | Official docs, library analysis |
| Feature requirements | HIGH | Industry benchmarks (First Street, ClimateCheck) |
| Architecture patterns | HIGH | Standard FastAPI practices |
| API rate limits | HIGH | Official documentation |
| Arabic geocoding challenges | MEDIUM | General research, needs Riyadh testing |
| Risk calculation methodology | MEDIUM | Synthesized from industry, needs validation |

---

## Open Questions for Implementation

1. **Sentinel Hub Pricing:** Commercial use requires subscription. Verify pricing before production.
2. **Exact Riyadh Bounding Box:** Need coordinates for geographic constraint (approx: 24.5-25.0 lat, 46.5-47.0 lon).
3. **Risk Score Weights:** Component weights are placeholders. May need domain expert input.
4. **Google Maps Fallback:** Consider as paid backup for Arabic address geocoding.

---

*Research completed: 2026-01-20*
*Valid until: ~60 days (verify API versions and rate limits)*
