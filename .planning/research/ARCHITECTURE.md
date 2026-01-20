# Architecture Research: SCRI Climate Risk API

**Researched:** 2026-01-20
**Domain:** Climate Risk Assessment API with External Data Integrations
**Confidence:** HIGH (patterns verified with official documentation)

## Summary

This document defines the architecture for the SCRI MVP -- a FastAPI backend that calculates Heat Risk Scores for Riyadh properties. The system orchestrates three external APIs (Nominatim for geocoding, Sentinel Hub for surface temperature, Open-Meteo for weather history), persists data in PostgreSQL via Supabase, and exposes a single primary endpoint.

**Primary recommendation:** Use a layered service architecture with dedicated API clients, aggressive caching, and circuit breaker patterns to handle the inherent unreliability of external dependencies.

---

## Data Flow

```
                                    SCRI Climate Risk API

User Request                        Internal Flow                         External APIs
-----------                         -------------                         -------------

POST /assess
  { address }
      |
      v
+------------------+
|  API Layer       |
|  (FastAPI Route) |
+------------------+
      |
      v
+------------------+     cache?     +------------------+
|  Geocoding       | ------------> |    Nominatim     |
|  Service         | <------------ |    (OSM)         |
+------------------+    coords      +------------------+
      |
      | (lat, lon)
      v
+------------------+     cache?     +------------------+
|  Climate Data    | ------------> |   Sentinel Hub   |
|  Service         |               |   (Surface Temp) |
|                  | <------------ +------------------+
|                  |
|                  |     cache?     +------------------+
|                  | ------------> |   Open-Meteo     |
|                  | <------------ |   (40yr History) |
+------------------+                +------------------+
      |
      | (temp data, history)
      v
+------------------+
|  Risk Calculator |
|  Service         |
+------------------+
      |
      | (risk score)
      v
+------------------+                +------------------+
|  Repository      | <-----------> |   PostgreSQL     |
|  Layer           |               |   (Supabase)     |
+------------------+                +------------------+
      |
      v
+------------------+
|  Response        |
|  { score, data } |
+------------------+
```

### Detailed Flow Steps

1. **Request Receipt**: FastAPI endpoint receives address string
2. **Geocoding**: Address -> Nominatim -> (latitude, longitude)
3. **Property Check**: Query database for existing property at coordinates
4. **Data Freshness**: If property exists, check if data is stale (>24h for surface temp, >7d for historical)
5. **Climate Fetch**: If stale or new, fetch from Sentinel Hub and Open-Meteo
6. **Risk Calculation**: Apply risk algorithm to climate data
7. **Persistence**: Store/update property, heat_data, risk_assessment
8. **Response**: Return risk score with supporting data

---

## Component Boundaries

### Layer 1: API Layer (Routers)

**Responsibility:** HTTP handling, request validation, response serialization

```
app/
  api/
    v1/
      routes/
        assess.py      # POST /assess endpoint
        properties.py  # GET /properties/{id} (optional)
        health.py      # GET /health
      __init__.py      # Router aggregation
```

**Boundaries:**
- Receives Pydantic request models
- Returns Pydantic response models
- Catches service exceptions, returns appropriate HTTP status
- No business logic -- only orchestrates service calls

### Layer 2: Service Layer

**Responsibility:** Business logic, external API orchestration, data transformation

```
app/
  services/
    geocoding.py       # Nominatim integration
    climate_data.py    # Sentinel Hub + Open-Meteo
    risk_calculator.py # Heat Risk Score algorithm
    assessment.py      # Orchestrates full flow
```

**Service Boundaries:**

| Service | Responsibility | Dependencies |
|---------|---------------|--------------|
| `GeocodingService` | Address -> coordinates | Nominatim client, cache |
| `ClimateDataService` | Coordinates -> temperature data | Sentinel Hub client, Open-Meteo client, cache |
| `RiskCalculatorService` | Temperature data -> risk score | Pure calculation, no I/O |
| `AssessmentService` | Full orchestration | All above services, repository |

### Layer 3: External API Clients

**Responsibility:** HTTP communication, rate limiting, retries, error translation

```
app/
  clients/
    base.py           # Abstract base with retry/circuit breaker
    nominatim.py      # Geocoding client
    sentinel_hub.py   # Surface temperature client
    open_meteo.py     # Weather history client
```

**Client Contract:**
- Each client wraps a single external API
- Handles authentication (Sentinel Hub)
- Implements rate limiting (Nominatim: 1 req/sec)
- Retries with exponential backoff
- Translates API errors to domain exceptions

### Layer 4: Repository Layer

**Responsibility:** Database operations, SQL queries, data mapping

```
app/
  repositories/
    base.py           # Abstract repository with common CRUD
    property.py       # Property table operations
    heat_data.py      # Heat data operations
    assessment.py     # Risk assessment operations
```

**Repository Boundaries:**
- Executes SQL via SQLAlchemy/asyncpg
- Returns domain models (not ORM objects to services)
- Handles connection pooling
- No business logic

### Layer 5: Domain Models

**Responsibility:** Data structures, validation rules

```
app/
  models/
    domain/
      property.py     # Property dataclass
      heat_data.py    # HeatData dataclass
      assessment.py   # RiskAssessment dataclass
    schemas/
      requests.py     # Pydantic request models
      responses.py    # Pydantic response models
    db/
      tables.py       # SQLAlchemy table definitions
```

---

## Database Schema

### Overview

Three core tables with PostGIS extension for geospatial queries.

```
+----------------+       +----------------+       +-------------------+
|   properties   |       |   heat_data    |       | risk_assessments  |
+----------------+       +----------------+       +-------------------+
| id (PK)        |<------| property_id(FK)|       | id (PK)           |
| address        |       | id (PK)        |<------| heat_data_id (FK) |
| location (geo) |       | source         |       | property_id (FK)  |
| city           |       | data_type      |       | score             |
| created_at     |       | value_json     |       | components        |
| updated_at     |       | period_start   |       | calculated_at     |
+----------------+       | period_end     |       | model_version     |
                         | fetched_at     |       +-------------------+
                         +----------------+
```

### Table: properties

Stores geocoded property information.

```sql
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE properties (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Address information
    address TEXT NOT NULL,
    address_normalized TEXT NOT NULL,  -- For deduplication
    city VARCHAR(100) NOT NULL DEFAULT 'Riyadh',
    country VARCHAR(100) NOT NULL DEFAULT 'Saudi Arabia',

    -- Geospatial (PostGIS)
    location GEOGRAPHY(POINT, 4326) NOT NULL,

    -- Metadata
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT unique_location UNIQUE (location)
);

-- Spatial index for proximity queries
CREATE INDEX idx_properties_location ON properties USING GIST (location);

-- Index for address lookups
CREATE INDEX idx_properties_address_normalized ON properties (address_normalized);
```

**Key Fields:**
- `location`: PostGIS GEOGRAPHY type stores lat/lon with SRID 4326 (WGS84)
- `address_normalized`: Lowercase, trimmed, standardized for deduplication
- Unique constraint on location prevents duplicate properties

### Table: heat_data

Stores raw climate data from external sources.

```sql
CREATE TABLE heat_data (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    property_id UUID NOT NULL REFERENCES properties(id) ON DELETE CASCADE,

    -- Source identification
    source VARCHAR(50) NOT NULL,  -- 'sentinel_hub', 'open_meteo'
    data_type VARCHAR(50) NOT NULL,  -- 'surface_temp', 'historical_weather'

    -- Data payload (flexible JSON for different sources)
    value_json JSONB NOT NULL,

    -- Time range this data covers
    period_start DATE,
    period_end DATE,

    -- Metadata
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    api_response_id VARCHAR(255),  -- For debugging/audit

    -- Constraints
    CONSTRAINT unique_property_source_type_period
        UNIQUE (property_id, source, data_type, period_start, period_end)
);

-- Index for freshness checks
CREATE INDEX idx_heat_data_property_fetched ON heat_data (property_id, fetched_at DESC);

-- Index for source-based queries
CREATE INDEX idx_heat_data_source ON heat_data (source, data_type);

-- GIN index for JSONB queries
CREATE INDEX idx_heat_data_value ON heat_data USING GIN (value_json);
```

**value_json Structure Examples:**

```json
// Sentinel Hub surface temperature
{
  "surface_temp_kelvin": 315.2,
  "surface_temp_celsius": 42.05,
  "measurement_date": "2024-07-15",
  "cloud_coverage": 0.05,
  "confidence": 0.92
}

// Open-Meteo historical weather
{
  "period_years": 40,
  "annual_summaries": [
    {
      "year": 2024,
      "days_above_40c": 145,
      "days_above_45c": 52,
      "days_above_50c": 8,
      "max_temp_c": 51.2,
      "avg_summer_temp_c": 44.3
    }
    // ... 40 years of data
  ],
  "extreme_events": [
    {
      "date": "2024-07-23",
      "max_temp_c": 51.2,
      "duration_hours": 6
    }
  ]
}
```

### Table: risk_assessments

Stores calculated risk scores with full audit trail.

```sql
CREATE TABLE risk_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    property_id UUID NOT NULL REFERENCES properties(id) ON DELETE CASCADE,

    -- Can link to specific heat_data snapshots used
    heat_data_ids UUID[] NOT NULL,

    -- Risk score (0-100)
    score INTEGER NOT NULL CHECK (score >= 0 AND score <= 100),
    risk_level VARCHAR(20) NOT NULL,  -- 'low', 'moderate', 'high', 'extreme'

    -- Score breakdown
    components JSONB NOT NULL,

    -- Calculation metadata
    calculated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    model_version VARCHAR(20) NOT NULL,  -- e.g., 'v1.0.0'

    -- Constraints
    CONSTRAINT valid_risk_level CHECK (
        risk_level IN ('low', 'moderate', 'high', 'extreme')
    )
);

-- Index for property history
CREATE INDEX idx_assessments_property_date ON risk_assessments (property_id, calculated_at DESC);

-- Index for risk level queries
CREATE INDEX idx_assessments_risk_level ON risk_assessments (risk_level);
```

**components JSON Structure:**

```json
{
  "threshold_scores": {
    "days_above_40c": { "value": 145, "weight": 0.2, "score": 72 },
    "days_above_45c": { "value": 52, "weight": 0.3, "score": 78 },
    "days_above_50c": { "value": 8, "weight": 0.3, "score": 85 }
  },
  "trend_score": {
    "40_year_trend_c_per_decade": 0.4,
    "score": 68
  },
  "extreme_event_score": {
    "events_last_5_years": 12,
    "score": 75
  },
  "surface_temp_score": {
    "current_surface_c": 42.05,
    "urban_heat_island_factor": 1.15,
    "score": 70
  },
  "final_calculation": {
    "weighted_average": 75.4,
    "rounded_score": 75
  }
}
```

### Migrations Strategy

Use Alembic for database migrations:

```
alembic/
  versions/
    001_initial_schema.py
    002_add_postgis.py
    003_create_tables.py
```

---

## External API Integration

### Nominatim (Geocoding)

**API Characteristics:**
- Free, no authentication required
- **Strict rate limit: 1 request/second**
- Must provide User-Agent
- Caching strongly recommended

**Integration Pattern:**

```python
class NominatimClient:
    BASE_URL = "https://nominatim.openstreetmap.org"

    def __init__(self, http_client: httpx.AsyncClient):
        self.client = http_client
        self._rate_limiter = AsyncLimiter(1, 1)  # 1 request per second

    async def geocode(self, address: str, city: str = "Riyadh") -> Coordinates:
        async with self._rate_limiter:
            response = await self.client.get(
                f"{self.BASE_URL}/search",
                params={
                    "q": f"{address}, {city}, Saudi Arabia",
                    "format": "json",
                    "limit": 1
                },
                headers={"User-Agent": "SCRI-MVP/1.0"}
            )
            # ... parse and return
```

**Caching Strategy:**
- Cache geocoding results indefinitely (addresses don't move)
- Key: normalized address string
- Storage: PostgreSQL (query properties table first)

### Sentinel Hub (Surface Temperature)

**API Characteristics:**
- Requires OAuth2 authentication
- Rate limits based on subscription tier
- Processing Units (PU) consumption model
- Returns raster data, needs evalscript

**Integration Pattern:**

```python
class SentinelHubClient:
    def __init__(
        self,
        client_id: str,
        client_secret: str,
        http_client: httpx.AsyncClient
    ):
        self.auth = SentinelHubAuth(client_id, client_secret)
        self.client = http_client

    async def get_surface_temperature(
        self,
        lat: float,
        lon: float,
        date_range: tuple[date, date]
    ) -> SurfaceTemperatureData:
        token = await self.auth.get_token()

        # Build request with evalscript for Land Surface Temperature
        request_payload = {
            "input": {
                "bounds": self._create_bbox(lat, lon, buffer_km=1),
                "data": [{
                    "type": "sentinel-3-slstr",
                    "dataFilter": {
                        "timeRange": {
                            "from": date_range[0].isoformat(),
                            "to": date_range[1].isoformat()
                        }
                    }
                }]
            },
            "evalscript": SURFACE_TEMP_EVALSCRIPT
        }
        # ... execute and parse
```

**Caching Strategy:**
- Cache for 24 hours (surface temp varies daily)
- Key: (lat, lon, date)
- Consider: Cache recent 7 days to reduce API calls

### Open-Meteo (Historical Weather)

**API Characteristics:**
- Free tier: 10,000 calls/day (no auth needed)
- Historical archive: 1940-present
- Efficient bulk data (40 years in one call)

**Integration Pattern:**

```python
class OpenMeteoClient:
    BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

    def __init__(self, http_client: httpx.AsyncClient):
        self.client = http_client
        # Optional: Use requests-cache for automatic caching

    async def get_historical_weather(
        self,
        lat: float,
        lon: float,
        start_date: date,
        end_date: date
    ) -> HistoricalWeatherData:
        response = await self.client.get(
            self.BASE_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "daily": "temperature_2m_max,temperature_2m_min",
                "timezone": "Asia/Riyadh"
            }
        )
        # ... parse 40 years of daily data
```

**Caching Strategy:**
- Cache for 7 days (historical data doesn't change often)
- Key: (lat, lon rounded to 2 decimals, year range)
- Large payload: Consider compressing in cache

### Shared HTTP Client Pattern

All clients share a configured httpx.AsyncClient:

```python
# app/core/http.py
from contextlib import asynccontextmanager

@asynccontextmanager
async def get_http_client():
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(30.0, connect=10.0),
        limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
        http2=True
    ) as client:
        yield client

# In FastAPI lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with get_http_client() as client:
        app.state.http_client = client
        yield
```

---

## Caching Strategy

### Cache Hierarchy

```
Request → In-Memory (L1) → PostgreSQL (L2) → External API
```

| Layer | Technology | TTL | Use Case |
|-------|------------|-----|----------|
| L1 | `cachetools.TTLCache` | 5 min | Hot data, repeated requests |
| L2 | PostgreSQL tables | Varies | Persistent, cross-instance |

### Cache TTLs by Data Type

| Data | Cache Location | TTL | Rationale |
|------|---------------|-----|-----------|
| Geocoding | PostgreSQL (properties table) | Forever | Addresses don't move |
| Surface Temp | PostgreSQL (heat_data) | 24 hours | Daily satellite passes |
| Historical Weather | PostgreSQL (heat_data) | 7 days | Data rarely updated |
| Risk Score | PostgreSQL (assessments) | Recalculate on new data | Derived value |

### In-Memory Cache Implementation

```python
from cachetools import TTLCache
from functools import wraps

# Simple TTL cache for hot paths
geocode_cache = TTLCache(maxsize=1000, ttl=300)  # 5 min, 1000 entries

def cached_geocode(func):
    @wraps(func)
    async def wrapper(address: str, *args, **kwargs):
        normalized = normalize_address(address)
        if normalized in geocode_cache:
            return geocode_cache[normalized]
        result = await func(address, *args, **kwargs)
        geocode_cache[normalized] = result
        return result
    return wrapper
```

### PostgreSQL as L2 Cache

The database doubles as a cache -- before calling external APIs:

```python
async def get_or_fetch_heat_data(
    property_id: UUID,
    source: str,
    max_age_hours: int = 24
) -> HeatData:
    # Check L2 cache (PostgreSQL)
    existing = await heat_data_repo.get_recent(
        property_id=property_id,
        source=source,
        since=datetime.utcnow() - timedelta(hours=max_age_hours)
    )

    if existing:
        return existing

    # Cache miss -- fetch from external API
    fresh_data = await external_client.fetch(...)
    await heat_data_repo.save(fresh_data)
    return fresh_data
```

### Redis (Future Enhancement)

For horizontal scaling (multiple FastAPI instances), upgrade L1 to Redis:

```python
# Only needed if scaling beyond single instance
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend

@asynccontextmanager
async def lifespan(app: FastAPI):
    redis = aioredis.from_url("redis://localhost")
    FastAPICache.init(RedisBackend(redis), prefix="scri-cache")
    yield
```

**Decision:** Start with in-memory + PostgreSQL. Add Redis only when:
- Running multiple FastAPI instances
- Need sub-second response times at scale
- Database becoming a bottleneck

---

## Error Handling

### Exception Hierarchy

```python
# app/core/exceptions.py

class SCRIException(Exception):
    """Base exception for all SCRI errors"""
    pass

# External API errors
class ExternalAPIError(SCRIException):
    """Base for external API failures"""
    pass

class GeocodingError(ExternalAPIError):
    """Nominatim failed"""
    pass

class ClimateDataError(ExternalAPIError):
    """Sentinel Hub or Open-Meteo failed"""
    pass

class RateLimitError(ExternalAPIError):
    """Hit API rate limit"""
    retry_after: int  # seconds

# Data errors
class DataError(SCRIException):
    """Base for data-related errors"""
    pass

class AddressNotFoundError(DataError):
    """Could not geocode address"""
    pass

class InsufficientDataError(DataError):
    """Not enough climate data for assessment"""
    pass

# Business logic errors
class AssessmentError(SCRIException):
    """Risk calculation failed"""
    pass
```

### Circuit Breaker Pattern

Prevent cascade failures when external APIs are down:

```python
from pybreaker import CircuitBreaker

# One breaker per external service
nominatim_breaker = CircuitBreaker(
    fail_max=5,           # Open after 5 failures
    reset_timeout=60,     # Try again after 60 seconds
    exclude=[RateLimitError]  # Don't count rate limits as failures
)

sentinel_breaker = CircuitBreaker(
    fail_max=3,
    reset_timeout=120     # Sentinel Hub needs longer recovery
)

open_meteo_breaker = CircuitBreaker(
    fail_max=5,
    reset_timeout=60
)

# Usage in client
class NominatimClient:
    @nominatim_breaker
    async def geocode(self, address: str) -> Coordinates:
        # ... actual implementation
```

### Retry with Backoff

For transient failures, retry with exponential backoff:

```python
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

class SentinelHubClient:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.HTTPStatusError))
    )
    async def get_surface_temperature(self, lat: float, lon: float) -> SurfaceTemperatureData:
        # ... implementation
```

### Graceful Degradation

When external APIs fail, return partial results:

```python
async def assess_property(address: str) -> AssessmentResponse:
    try:
        coords = await geocoding_service.geocode(address)
    except GeocodingError:
        raise AddressNotFoundError(f"Could not locate: {address}")

    # Fetch climate data with fallbacks
    surface_temp = None
    historical = None

    try:
        surface_temp = await climate_service.get_surface_temp(coords)
    except ClimateDataError as e:
        logger.warning(f"Surface temp unavailable: {e}")

    try:
        historical = await climate_service.get_historical(coords)
    except ClimateDataError as e:
        logger.warning(f"Historical data unavailable: {e}")

    if not surface_temp and not historical:
        raise InsufficientDataError("No climate data available")

    # Calculate with available data
    score = risk_calculator.calculate(
        surface_temp=surface_temp,
        historical=historical,
        partial=True  # Flag that data is incomplete
    )

    return AssessmentResponse(
        score=score,
        data_completeness="partial" if not (surface_temp and historical) else "full",
        missing_sources=[...] if partial else []
    )
```

### HTTP Error Responses

Map exceptions to HTTP status codes:

```python
# app/api/error_handlers.py

@app.exception_handler(AddressNotFoundError)
async def address_not_found_handler(request: Request, exc: AddressNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"error": "address_not_found", "message": str(exc)}
    )

@app.exception_handler(RateLimitError)
async def rate_limit_handler(request: Request, exc: RateLimitError):
    return JSONResponse(
        status_code=429,
        content={"error": "rate_limited", "retry_after": exc.retry_after},
        headers={"Retry-After": str(exc.retry_after)}
    )

@app.exception_handler(ExternalAPIError)
async def external_api_handler(request: Request, exc: ExternalAPIError):
    return JSONResponse(
        status_code=503,
        content={"error": "service_unavailable", "message": "External service temporarily unavailable"}
    )
```

---

## Build Order

Dependencies flow downward -- build bottom-up.

```
Phase 1: Foundation
  |
  +-- Database schema (migrations)
  +-- Domain models (dataclasses, Pydantic)
  +-- Configuration (settings, env vars)

Phase 2: Data Layer
  |
  +-- Repository layer (CRUD operations)
  +-- Database connection pooling

Phase 3: External Clients
  |
  +-- Base HTTP client with retry/circuit breaker
  +-- Nominatim client (simplest, test first)
  +-- Open-Meteo client (no auth, good for testing)
  +-- Sentinel Hub client (auth complexity)

Phase 4: Services
  |
  +-- Geocoding service (wraps Nominatim + caching)
  +-- Climate data service (wraps both climate APIs)
  +-- Risk calculator service (pure logic)
  +-- Assessment service (orchestration)

Phase 5: API Layer
  |
  +-- Health endpoint
  +-- Assessment endpoint
  +-- Error handlers

Phase 6: Integration
  |
  +-- End-to-end testing
  +-- Performance tuning
```

### Build Order Rationale

| Order | Component | Rationale |
|-------|-----------|-----------|
| 1 | Database schema | Everything persists here; needed for testing |
| 2 | Domain models | Defines contracts between layers |
| 3 | Repositories | Required before services can store data |
| 4 | Nominatim client | Simplest API, no auth, validates HTTP patterns |
| 5 | Open-Meteo client | Also simple, bulk data tests parsing |
| 6 | Sentinel Hub client | Most complex (auth, evalscript), build last |
| 7 | Services | Can now integrate clients + repos |
| 8 | API endpoints | Thin layer over services |

### Testing Strategy per Phase

| Phase | Test Type | Focus |
|-------|-----------|-------|
| 1-2 | Unit | Model validation, SQL correctness |
| 3 | Integration (mocked) | HTTP client behavior, retry logic |
| 4 | Unit + Integration | Service logic, cache behavior |
| 5 | E2E | Full request flow |

---

## Project Structure

Recommended directory layout:

```
scri-api/
  app/
    __init__.py
    main.py                    # FastAPI app creation

    api/
      __init__.py
      v1/
        __init__.py
        routes/
          __init__.py
          assess.py            # POST /v1/assess
          health.py            # GET /v1/health
        dependencies.py        # Route-level DI

    core/
      __init__.py
      config.py               # Settings from env
      exceptions.py           # Exception hierarchy
      http.py                 # Shared HTTP client

    clients/
      __init__.py
      base.py                 # Abstract client with retry
      nominatim.py
      sentinel_hub.py
      open_meteo.py

    services/
      __init__.py
      geocoding.py
      climate_data.py
      risk_calculator.py
      assessment.py

    repositories/
      __init__.py
      base.py
      property.py
      heat_data.py
      assessment.py

    models/
      __init__.py
      domain/                 # Business objects
        __init__.py
        property.py
        heat_data.py
        assessment.py
      schemas/                # API contracts
        __init__.py
        requests.py
        responses.py
      db/                     # SQLAlchemy models
        __init__.py
        tables.py

    db/
      __init__.py
      session.py              # Async session management
      migrations/             # Alembic

  tests/
    __init__.py
    conftest.py               # Fixtures
    unit/
    integration/
    e2e/

  alembic/
    env.py
    versions/

  alembic.ini
  pyproject.toml
  .env.example
```

---

## Key Architectural Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Architecture | Layered (Clean Architecture lite) | Clear boundaries, testable, not over-engineered for MVP |
| HTTP Client | httpx async | Native async, HTTP/2, good timeout/retry support |
| Database | PostgreSQL + PostGIS via Supabase | Managed, geospatial support, familiar SQL |
| Caching L1 | In-memory (cachetools) | Simple, fast, sufficient for single instance |
| Caching L2 | PostgreSQL (heat_data table) | Persistent, queryable, no extra infrastructure |
| Resilience | Circuit breaker (pybreaker) + retry (tenacity) | Industry standard patterns, well-tested libraries |
| Schema | JSONB for flexible climate data | Different sources return different shapes |
| ORM | SQLAlchemy 2.0 async | Mature, type-safe, Alembic migrations |

---

## Sources

### Primary (HIGH confidence)
- [Supabase PostGIS Documentation](https://supabase.com/docs/guides/database/extensions/postgis) - Geospatial setup and queries
- [Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/) - Rate limits and requirements
- [Open-Meteo Python Library](https://github.com/open-meteo/python-requests) - Official caching patterns
- [Sentinel Hub Python Documentation](https://sentinelhub-py.readthedocs.io/) - API integration patterns

### Secondary (MEDIUM confidence)
- [FastAPI Service Layer Architecture](https://medium.com/@abhinav.dobhal/building-production-ready-fastapi-applications-with-service-layer-architecture-in-2025-f3af8a6ac563) - Layered architecture patterns
- [Circuit Breaker in FastAPI](https://blog.stackademic.com/system-design-1-implementing-the-circuit-breaker-pattern-in-fastapi-e96e8864f342) - Resilience patterns
- [HTTPX Async Patterns](https://medium.com/@sparknp1/8-httpx-asyncio-patterns-for-safer-faster-clients-f27bc82e93e6) - HTTP client best practices
- [FastAPI Caching Strategies](https://dev.to/sivakumarmanoharan/caching-in-fastapi-unlocking-high-performance-development-20ej) - Cache implementation

### Tertiary (LOW confidence - verify before implementing)
- [Heat Factor Methodology](https://help.firststreet.org/hc/en-us/articles/7928501959447-The-methodology-behind-the-model-used-by-Heat-Factor) - Risk score calculation approach
- [ClimateCheck Methodology](https://climatecheck.com/our-methodologies) - Climate risk data methodology

---

## Open Questions

1. **Sentinel Hub Evalscript**: Exact evalscript for Land Surface Temperature needs verification with Sentinel Hub documentation during implementation.

2. **Risk Score Weights**: The component weights (0.2, 0.3, etc.) in the risk calculator are placeholder values. Need domain expert input or reference to validated methodology.

3. **Riyadh Bounding Box**: Exact coordinates for "Riyadh only" constraint need to be defined (approximate: 24.5-25.0 lat, 46.5-47.0 lon).

4. **Supabase Connection Pooling**: Verify if Supabase's connection pooler (Supavisor) is enabled and what pool size to configure.

---

## Metadata

**Confidence breakdown:**
- Data flow and component boundaries: HIGH - Standard patterns, well-documented
- Database schema: HIGH - PostGIS patterns verified with Supabase docs
- External API integration: HIGH - Official documentation consulted
- Caching strategy: HIGH - Established patterns
- Error handling: HIGH - Industry standard patterns (circuit breaker, retry)
- Build order: HIGH - Follows dependency graph

**Research date:** 2026-01-20
**Valid until:** Approximately 60 days (stable patterns, but verify API versions)
