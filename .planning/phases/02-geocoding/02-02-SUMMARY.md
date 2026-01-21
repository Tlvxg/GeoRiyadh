---
phase: 2
plan: 2
subsystem: geocoding
tags: [normalization, caching, repository, arabic, unicode]

dependency-graph:
  requires: [02-01]
  provides: [GEO-02-partial, GEO-03, GEO-04]
  affects: [02-03, phase-4-api]

tech-stack:
  added: []
  patterns: [repository-pattern, singleton, cache-through]

key-files:
  created:
    - app/services/__init__.py
    - app/services/normalizer.py
    - app/services/geocoding.py
    - app/repositories/__init__.py
    - app/repositories/property.py
    - tests/test_normalizer.py
    - tests/test_geocoding_service.py
  modified:
    - tests/conftest.py

decisions:
  - id: D006
    decision: Use Unicode NFC normalization for address keys
    rationale: Consistent encoding ensures cache hits for equivalent addresses
  - id: D007
    decision: Repository layer for database operations
    rationale: Separates data access from business logic, enables mocking in tests

metrics:
  duration: 3.6 minutes
  completed: 2026-01-21
---

# Phase 2 Plan 2: Address Normalization and Caching Summary

**One-liner:** Unicode-normalized address caching with repository pattern bypasses Nominatim rate limits.

## What Was Built

### Address Normalizer (`app/services/normalizer.py`)
- Unicode NFC normalization for consistent encoding
- Lowercase and whitespace standardization
- Riyadh-specific term expansion (rd -> road, st -> street)
- Arabic character preservation (U+0600-U+06FF range)
- District extraction helper for Riyadh neighborhoods
- Arabic detection for language-specific handling

### Property Repository (`app/repositories/property.py`)
- CRUD operations for properties table
- `find_by_normalized_address()` - cache lookup by normalized key
- `find_by_coordinates()` - spatial query with tolerance
- Row-to-Property domain model conversion
- Module-level singleton pattern (consistent with Phase 1 patterns)

### Geocoding Service (`app/services/geocoding.py`)
- Orchestrates normalizer + cache + Nominatim client
- Cache-through pattern: check cache first, API on miss
- Stores new results for future cache hits
- Handles duplicate race conditions gracefully
- Arabic fallback placeholder for 02-03

### Test Suite
- 14 normalizer tests covering Arabic, English, edge cases
- 6 service tests with mocked dependencies
- Updated conftest.py with test environment variables

## Commits

| Commit | Type | Description |
|--------|------|-------------|
| ab49361 | feat | Address normalizer module |
| 2e79ec9 | feat | Property repository for cache |
| 5677887 | feat | Geocoding service with caching |
| faa26b4 | test | Normalizer unit tests |
| e2c3ce1 | test | Geocoding service unit tests |

## Requirements Delivered

- **GEO-02** (partial): Arabic address handling via normalization and detection
- **GEO-03**: Address normalization before geocoding (complete)
- **GEO-04**: Permanent caching in properties table (complete)

## Verification Results

- [x] `normalize_address` handles Arabic and English
- [x] Cache hit returns immediately (no Nominatim call) - verified via mocked test
- [x] Cache miss stores result for future lookups - verified via mocked test
- [x] `pytest tests/test_normalizer.py -v` passes (14 tests)
- [x] `pytest tests/test_geocoding_service.py -v` passes (6 tests)
- [x] All 36 project tests pass

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Test conftest.py needed environment variables**
- **Found during:** Task 5
- **Issue:** Test imports triggered Settings validation requiring SUPABASE_URL/KEY
- **Fix:** Added `os.environ.setdefault()` calls in conftest.py for test isolation
- **Files modified:** tests/conftest.py
- **Commit:** e2c3ce1

## What's NOT Included (Deferred to 02-03)

- Google Maps fallback when Nominatim fails
- Coordinate validation (Riyadh bounds checking)
- Arabic transliteration attempts

## Next Phase Readiness

**02-03 can proceed.** This plan provides:
- `GeocodingService.geocode_with_arabic_fallback()` placeholder ready for Google fallback
- `is_arabic_address()` helper for detecting Arabic input
- Repository infrastructure for coordinate validation queries

**No blockers identified.**
