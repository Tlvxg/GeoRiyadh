---
phase: 05-api-endpoint
plan: 01
subsystem: api
tags: [fastapi, rest, endpoints, exception-handling]
dependencies:
  requires: [04-02, geocoding-service, risk-assessment-service]
  provides: [api-routes, health-endpoint, assess-endpoint]
  affects: [frontend-integration, deployment]
tech-stack:
  added: []
  patterns: [dependency-injection, exception-handlers, CORS]
files:
  key-files:
    created:
      - app/api/__init__.py
      - app/api/dependencies.py
      - app/api/routes.py
      - tests/test_api_routes.py
    modified:
      - app/main.py
decisions:
  - id: D022
    decision: "Router-level exception handlers not supported by FastAPI APIRouter"
    rationale: "Exception handlers must be registered at app level, not router level"
    alternatives: ["Middleware approach", "Per-route try/catch"]
metrics:
  tasks: 5/5
  tests-added: 19
  tests-total: 173
  duration: ~5 minutes
  completed: 2026-01-22
---

# Phase 5 Plan 1: API Endpoints Summary

FastAPI routes for POST /assess and GET /health with exception handling and CORS.

## What Was Built

### 1. API Dependencies Module (`app/api/dependencies.py`)
- `GeocodingDep` - Type-annotated dependency for geocoding service injection
- `RiskAssessmentDep` - Type-annotated dependency for risk assessment service injection
- Singleton getter functions wrapping service factories

### 2. API Routes (`app/api/routes.py`)
- **POST /api/v1/assess** - Main endpoint accepting address, returning full risk assessment
  - Geocodes address via GeocodingService
  - Calculates risk via RiskAssessmentService
  - Maps domain models to API response schema
  - Tracks data sources (open_meteo, sentinel_hub)
- **GET /api/v1/health** - Enhanced health check with database connectivity test
  - Tests Supabase connection with lightweight query
  - Returns 503 if database unreachable

### 3. FastAPI App Wiring (`app/main.py`)
- Router included at `/api/v1` prefix
- CORS middleware configured (open for MVP)
- Exception handlers mapping domain exceptions to HTTP status codes:
  - `AddressNotFoundError` -> 400
  - `OutOfBoundsError` -> 400
  - `GeocodingError` -> 502
  - `ClimateDataError` -> 502
  - `RateLimitError` -> 429 (with Retry-After header)
  - `DatabaseError` -> 503
  - `ValueError` -> 400
  - Generic `Exception` -> 500 (with logging)

### 4. Comprehensive Tests (`tests/test_api_routes.py`)
- 19 tests covering:
  - Success scenarios (valid address returns full response)
  - Validation errors (empty/short/missing address -> 422)
  - Domain errors (not found -> 400, out of bounds -> 400)
  - External service failures (geocoding/climate -> 502)
  - Rate limiting (429 with Retry-After header)
  - Database errors (503)
  - Generic exceptions (500)
  - Health endpoint (200 healthy, 503 database unavailable)
  - Data sources logic (sentinel_hub included when surface temp available)

## Requirements Satisfied

| Requirement | Description | Status |
|-------------|-------------|--------|
| API-01 | POST /assess endpoint | Complete |
| API-02 | GET /health with DB check | Complete |
| API-03 | Exception handling | Complete |

## Commits

| Hash | Message |
|------|---------|
| 253302b | feat(05-01): create API dependencies module |
| 23375ce | feat(05-01): create API routes for assess and health |
| 7f6868a | feat(05-01): wire routes into FastAPI app with exception handlers |
| dac6afd | test(05-01): add comprehensive API route tests |
| c17332c | chore(05-01): update API package exports |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Wrong Supabase client import path**
- **Found during:** Task 2
- **Issue:** Plan specified `app.core.db` but actual location is `app.db.client`
- **Fix:** Updated import to `from app.db.client import get_supabase_client`
- **Files modified:** `app/api/routes.py`

**2. [Rule 1 - Bug] Router exception handlers not supported**
- **Found during:** Task 2
- **Issue:** FastAPI APIRouter doesn't have `exception_handler` method
- **Fix:** Moved all exception handlers to app level in main.py
- **Files modified:** `app/api/routes.py`, `app/main.py`

## Integration Points

- **GeocodingService** - Injected via `GeocodingDep`, geocodes addresses
- **RiskAssessmentService** - Injected via `RiskAssessmentDep`, calculates risk scores
- **AssessRequest/AssessResponse** - Pydantic schemas for request/response validation
- **ErrorResponse** - Standard error response schema for all error cases

## Next Phase Readiness

Phase 5 complete. All API requirements delivered:
- POST /assess accepts address and returns risk assessment
- GET /health returns service status with database connectivity
- Invalid address returns 400 with meaningful error message
- Address outside Riyadh returns 400 with OutOfBounds error
- Missing required fields return 422 validation error

The API is ready for:
- Frontend integration
- Deployment configuration
- Load testing
