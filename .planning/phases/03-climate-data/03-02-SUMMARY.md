# Phase 3 Plan 2: Sentinel Hub Client Summary

**One-liner:** Async Sentinel Hub client with OAuth2 token caching, Statistical API for LST data, graceful degradation without credentials

## What Was Built

### Files Created
- `app/clients/sentinel_hub.py` - Full Sentinel Hub client implementation
- `tests/test_sentinel_hub_client.py` - Comprehensive test suite (12 tests)

### Files Modified
- `app/clients/__init__.py` - Added Sentinel Hub exports (also added missing GoogleMapsClient exports)

## Technical Decisions

| Decision | Rationale |
|----------|-----------|
| Use Statistical API instead of Process API | Returns JSON directly, avoids TIFF parsing, lower PU consumption |
| 5-minute token refresh buffer | Prevents edge cases where token expires mid-request |
| 0.5km bounding box buffer | Small enough for point queries, large enough for valid data |
| Coverage-based data quality | >80% = good, 50-80% = partial, <50% = cloudy |

## Key Implementation Details

### OAuth2 Token Management (SentinelHubAuth)
- Token caching with asyncio.Lock for thread safety
- Automatic refresh 5 minutes before 1-hour expiry
- Rate limit handling (429 -> RateLimitError)

### Statistical API Integration
- Uses `/api/v1/statistics` endpoint for JSON response
- Evalscript returns LST in Kelvin from Sentinel-3 SLSTR
- Aggregation interval of P1D (daily)
- Requests P50 percentile for robust median

### Graceful Degradation
- `is_configured()` checks for credentials
- Returns `None` when unconfigured (no errors)
- Warning logged when credentials missing

## Commits

| Hash | Type | Description |
|------|------|-------------|
| 145dfc7 | feat | Add SurfaceTemperatureResult dataclass |
| 4fbf809 | feat | Implement OAuth2 token management |
| 2bf707a | feat | Implement SentinelHubClient with Process API |
| 53ddf5a | feat | Switch to Statistical API for JSON response |
| bee983f | feat | Export Sentinel Hub client from clients package |
| 0a386b1 | test | Add unit tests for Sentinel Hub client |

## Deviations from Plan

### Additional Work Done

**[Rule 2 - Missing Critical] Added missing GoogleMapsClient exports**
- **Found during:** Task 5
- **Issue:** Plan showed GoogleMapsClient in exports but it was missing from __init__.py
- **Fix:** Added GoogleMapsClient and get_google_maps_client to exports
- **Files modified:** app/clients/__init__.py
- **Commit:** bee983f

## Verification Results

```
All 12 tests passing:
- TestSentinelHubAuth: 3 tests (token acquisition, caching, rate limits)
- TestSentinelHubClient: 6 tests (config, unconfigured, success, rate limit, bbox)
- TestSurfaceTemperatureResult: 2 tests (creation, defaults)
- test_singleton_returns_same_instance: 1 test
```

## Requirements Delivered

| Requirement | Status | Notes |
|-------------|--------|-------|
| DATA-02 | Complete | Fetches surface temperature from Sentinel Hub |
| DATA-04 (partial) | Complete | Rate limit handling with RateLimitError |
| DATA-06 | Complete | Converts Kelvin to Celsius |

## Performance

- Duration: ~5 minutes
- Tasks: 6/6 complete
- Tests: 12/12 passing

## Next Phase Readiness

Ready for 03-03 (Heat Risk Calculation):
- SentinelHubClient available via `get_sentinel_hub_client()`
- SurfaceTemperatureResult dataclass ready for service layer
- All climate data clients (OpenMeteo, SentinelHub) ready
