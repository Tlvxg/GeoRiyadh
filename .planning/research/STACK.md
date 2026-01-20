# Stack Research: Climate Risk API

**Researched:** 2026-01-20
**Domain:** Climate/Geospatial Data Processing
**Confidence:** HIGH

---

## Core Question: Do We Need Climate Libraries?

**Answer: NO for this MVP.**

Climate libraries like `xarray`, `netCDF4`, `icclim`, and `climate-indices` are designed for:
- Multi-dimensional gridded data (lat/lon/time/pressure grids)
- NetCDF/GRIB/HDF5 file formats
- Complex climate convention handling (CF conventions, non-standard calendars)
- Large-scale reanalysis datasets that exceed RAM

**Our use case is fundamentally different:**
- We call REST APIs that return **simple JSON**
- We process **single-point time series** (one property at a time)
- We calculate **basic statistics** (percentiles, averages, comparisons)
- We store results in PostgreSQL, not climate-specific formats

The APIs (Open-Meteo, Sentinel Hub, Nominatim) have already done the heavy lifting of extracting point data from their gridded sources. We receive clean JSON arrays, not raw satellite imagery or NetCDF files.

**Verdict:** Use `numpy`/`pandas` for calculations. Climate libraries are overkill.

---

## Recommended Stack

### Core Framework

| Library | Version | Purpose | Confidence |
|---------|---------|---------|------------|
| `fastapi` | ^0.115.0 | API framework | HIGH |
| `uvicorn[standard]` | ^0.30.0 | ASGI server with uvloop | HIGH |
| `pydantic` | ^2.7.0 | Data validation (comes with FastAPI) | HIGH |
| `pydantic-settings` | ^2.0.0 | Environment config | HIGH |

**Rationale:** FastAPI is the standard for modern Python APIs. Uvicorn with `uvloop` provides production-grade performance (15-20k req/sec). Pydantic v2 is significantly faster than v1.

### HTTP Client

| Library | Version | Purpose | Confidence |
|---------|---------|---------|------------|
| `httpx` | ^0.27.0 | Async HTTP client | HIGH |

**Rationale:** HTTPX is the modern choice over `requests` for async applications:
- Native async/await support (essential for FastAPI)
- HTTP/2 support for better connection multiplexing
- Connection pooling by default
- Drop-in replacement for requests API

**Not recommended:** `requests` - blocks the event loop, no async support. Would require thread pools to avoid blocking FastAPI.

### Geocoding

| Library | Version | Purpose | Confidence |
|---------|---------|---------|------------|
| `geopy` | ^2.4.1 | Nominatim geocoding | HIGH |

**Rationale:** GeoPy provides critical value over raw HTTP:
- Built-in rate limiting (`RateLimiter`) - Nominatim requires 1 req/sec max
- Automatic User-Agent handling (required by Nominatim)
- Structured response parsing
- Error handling for geocoding edge cases

**Why not raw httpx?** Nominatim's rate limiting is strict. GeoPy's `RateLimiter` class handles this properly. Building it yourself adds complexity for no benefit.

### Sentinel Hub

| Library | Version | Purpose | Confidence |
|---------|---------|---------|------------|
| `sentinelhub` | ^3.11.3 | Satellite data API client | HIGH |

**Rationale:** The official library provides essential functionality:
- **OAuth2 token management:** Automatic token acquisition and refresh (tokens expire hourly)
- **Rate limiting:** Built-in retry logic for 429 responses
- **Coordinate handling:** CRS transformations, bounding box utilities
- **Evalscript support:** Server-side processing scripts for LST calculation
- **Response parsing:** Direct numpy array output

**Why not raw httpx?** OAuth2 token management alone justifies the library. You would need to:
1. Implement OAuth2 client credentials flow
2. Track token expiration
3. Refresh tokens automatically
4. Handle 429 responses with exponential backoff
5. Parse image responses into numpy arrays

This is exactly what libraries are for.

### Data Processing

| Library | Version | Purpose | Confidence |
|---------|---------|---------|------------|
| `numpy` | ^1.26.0 | Numerical operations | HIGH |
| `pandas` | ^2.2.0 | Time series handling | HIGH |

**Rationale:** These are sufficient for our Heat Risk Score calculations:

```python
# What we actually need to calculate:
import numpy as np
import pandas as pd

# Percentile calculation for historical temperature
historical_temps = np.array([...])  # 40 years of data
current_temp = 45.2
percentile = np.percentile(historical_temps, 90)  # 90th percentile
is_extreme = current_temp > percentile

# Simple statistics
avg_summer_temp = np.mean(summer_temps)
max_temp_trend = np.max(annual_maxes)

# Time series with pandas
df = pd.DataFrame({'date': dates, 'temp': temps})
monthly_avg = df.resample('M', on='date').mean()
```

This is basic statistics, not climate science. NumPy's `percentile()` and Pandas' aggregation methods are all we need.

### Database

| Library | Version | Purpose | Confidence |
|---------|---------|---------|------------|
| `supabase` | ^2.0.0 | Supabase Python client | HIGH |

**Rationale:** Since we're using Supabase (PostgreSQL), the official client provides:
- Direct integration with Supabase auth/storage
- Connection pooling compatible with serverless
- Type-safe query building

**Alternative considered:** `asyncpg` is 5x faster than psycopg3, but:
- Has issues with Supabase's pgbouncer pooling (prepared statement conflicts)
- The official Supabase client handles these edge cases
- For an MVP, developer experience > raw performance

---

## NOT Recommended (Overkill for MVP)

### Climate-Specific Libraries

| Library | Why NOT to Use |
|---------|----------------|
| `xarray` | For multi-dimensional gridded data (NetCDF, GRIB). Our APIs return simple JSON arrays. Adds memory management complexity. |
| `netCDF4` | For reading NetCDF files. We don't have any NetCDF files - APIs return JSON. |
| `climate-indices` | For drought indices (SPI, SPEI, PET). We're calculating heat risk, not drought. These are different metrics. |
| `icclim` | For standardized climate indices on gridded data. We have point data, not grids. |
| `rasterio` | For reading geospatial raster files. Sentinel Hub returns processed data, not raw rasters. |
| `geopandas` | For geospatial DataFrames. We geocode one address at a time, not process shapefiles. |

**Key insight:** These libraries exist because raw climate data is complex (NetCDF format, multiple dimensions, CF conventions, non-standard calendars). Our APIs abstract all of that away. We're downstream consumers of already-processed data.

### Heavy ORM Solutions

| Library | Why NOT to Use |
|---------|----------------|
| `sqlalchemy` | Overkill for Supabase integration. The official client is simpler. |
| `tortoise-orm` | Adds async ORM complexity. We have simple CRUD, not complex relationships. |

### Alternative HTTP Libraries

| Library | Why NOT to Use |
|---------|----------------|
| `requests` | Synchronous only. Blocks FastAPI's event loop. |
| `aiohttp` | Viable but HTTPX is more modern, has HTTP/2, and simpler API. |

---

## API Client Approach

### Nominatim (Geocoding)

```python
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

geolocator = Nominatim(user_agent="scri-mvp-v1")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)

# Usage
location = geocode("King Fahd Road, Riyadh, Saudi Arabia")
lat, lon = location.latitude, location.longitude
```

**Key requirement:** Must set unique `user_agent`. Nominatim blocks requests without one.

### Sentinel Hub (Surface Temperature)

```python
from sentinelhub import (
    SHConfig,
    SentinelHubRequest,
    BBox,
    CRS,
    DataCollection,
    MimeType
)

config = SHConfig()
config.sh_client_id = "YOUR_CLIENT_ID"
config.sh_client_secret = "YOUR_CLIENT_SECRET"

# Request Land Surface Temperature
request = SentinelHubRequest(
    evalscript="""
        // Evalscript for LST from Sentinel-3 SLSTR
        function setup() { return { input: ["LST"], output: { bands: 1 } }; }
        function evaluatePixel(sample) { return [sample.LST]; }
    """,
    input_data=[SentinelHubRequest.input_data(
        data_collection=DataCollection.SENTINEL3_SLSTR,
        time_interval=("2024-01-01", "2024-01-31")
    )],
    responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
    bbox=BBox(bbox=[lon-0.01, lat-0.01, lon+0.01, lat+0.01], crs=CRS.WGS84),
    size=[100, 100],
    config=config
)

data = request.get_data()  # Returns list of numpy arrays
```

**Note:** Sentinel Hub requires paid subscription for commercial use. Verify pricing before committing.

### Open-Meteo (Historical Weather)

```python
import httpx
import pandas as pd

async def fetch_historical_weather(lat: float, lon: float) -> pd.DataFrame:
    """Fetch 40 years of historical temperature data."""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://archive-api.open-meteo.com/v1/archive",
            params={
                "latitude": lat,
                "longitude": lon,
                "start_date": "1984-01-01",
                "end_date": "2024-12-31",
                "daily": "temperature_2m_max,temperature_2m_min,temperature_2m_mean",
                "timezone": "auto"
            }
        )
        data = response.json()

    # Convert to pandas DataFrame - that's it, no special parsing needed
    return pd.DataFrame({
        "date": pd.to_datetime(data["daily"]["time"]),
        "temp_max": data["daily"]["temperature_2m_max"],
        "temp_min": data["daily"]["temperature_2m_min"],
        "temp_mean": data["daily"]["temperature_2m_mean"]
    })
```

**Key point:** Open-Meteo returns clean JSON. No special libraries needed. The response is:
```json
{
    "daily": {
        "time": ["1984-01-01", "1984-01-02", ...],
        "temperature_2m_max": [32.1, 33.4, ...],
        "temperature_2m_min": [18.2, 19.1, ...]
    }
}
```

This is trivially parsed with standard Python.

---

## Data Processing: What We Actually Need

### Heat Risk Score Calculation

```python
import numpy as np
import pandas as pd

def calculate_heat_risk_score(
    current_lst: float,           # Land surface temp from Sentinel Hub
    historical_temps: pd.Series,  # 40 years from Open-Meteo
    coordinates: tuple[float, float]
) -> dict:
    """
    Calculate Heat Risk Score (1-10 scale).

    This uses basic statistics, not climate science libraries.
    """
    # 1. Historical percentile position
    percentile_90 = np.percentile(historical_temps, 90)
    percentile_95 = np.percentile(historical_temps, 95)
    percentile_99 = np.percentile(historical_temps, 99)

    # 2. Current temperature relative to historical
    historical_rank = (historical_temps < current_lst).mean() * 100

    # 3. Trend analysis (are summers getting hotter?)
    annual_maxes = historical_temps.resample('Y').max()
    trend_slope = np.polyfit(range(len(annual_maxes)), annual_maxes.values, 1)[0]

    # 4. Extreme heat day count (days > 90th percentile in recent years)
    recent_years = historical_temps.last('10Y')
    extreme_days = (recent_years > percentile_90).sum()

    # 5. Composite score (weighted formula)
    score = (
        (historical_rank / 100) * 4 +           # Max 4 points
        (1 if current_lst > percentile_95 else 0) * 2 +  # 2 points if extreme
        min(trend_slope * 10, 2) +               # Max 2 points for trend
        min(extreme_days / 365, 2)               # Max 2 points for frequency
    )

    return {
        "score": round(min(score, 10), 1),
        "percentile_rank": round(historical_rank, 1),
        "trend_c_per_decade": round(trend_slope * 10, 2),
        "extreme_days_per_year": round(extreme_days / 10, 0)
    }
```

**Everything here uses numpy and pandas.** No climate libraries required.

---

## Key Decision: Minimal Viable Stack

### Final Recommendation

```toml
# pyproject.toml dependencies

[project]
dependencies = [
    # Framework
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "pydantic>=2.7.0",
    "pydantic-settings>=2.0.0",

    # HTTP
    "httpx>=0.27.0",

    # Geocoding
    "geopy>=2.4.1",

    # Satellite Data
    "sentinelhub>=3.11.3",

    # Data Processing
    "numpy>=1.26.0",
    "pandas>=2.2.0",

    # Database
    "supabase>=2.0.0",
]
```

**Total: 10 dependencies** (plus their sub-dependencies)

### What We're NOT Including

- `xarray` - Not needed, our data is simple JSON arrays
- `netCDF4` - Not needed, no NetCDF files
- `climate-indices` - Not needed, we calculate our own heat risk score
- `geopandas` - Not needed, single-point geocoding only
- `rasterio` - Not needed, Sentinel Hub handles raster processing

### Why This Works

1. **APIs do the heavy lifting:** Open-Meteo already extracted temperature time series from reanalysis datasets. Sentinel Hub already processed satellite imagery into LST values. Nominatim already geocoded the address.

2. **We're a consumer, not a processor:** We're not running climate models or processing raw satellite imagery. We're calling APIs and doing basic math on the results.

3. **Simple statistics suffice:** Heat risk calculation is percentiles, trends, and averages. NumPy and Pandas handle this trivially.

4. **Complexity comes from integration, not computation:** The engineering challenge is orchestrating three APIs, handling rate limits, and caching results - not the actual calculations.

---

## Sources

### HIGH Confidence (Official Documentation)
- [Sentinel Hub Python Package Documentation](https://sentinelhub-py.readthedocs.io/en/latest/)
- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [GeoPy Documentation](https://geopy.readthedocs.io/)
- [FastAPI Official](https://fastapi.tiangolo.com/)
- [HTTPX Official](https://www.python-httpx.org/)
- [NumPy percentile documentation](https://numpy.org/doc/stable/reference/generated/numpy.percentile.html)

### MEDIUM Confidence (Verified WebSearch)
- [Xarray vs Pandas comparison](https://docs.xarray.dev/en/stable/get-help/faq.html) - Verified with official docs
- [HTTPX vs Requests 2025 comparison](https://www.python-httpx.org/async/) - Verified with official docs
- [Supabase Python Client](https://supabase.com/docs/reference/python/introduction) - Official docs

### Version Sources
- sentinelhub 3.11.3: [PyPI](https://pypi.org/project/sentinelhub/)
- geopy 2.4.1: [PyPI](https://pypi.org/project/geopy/)
- FastAPI 0.115+: [GitHub Releases](https://github.com/fastapi/fastapi/releases)
- httpx 0.27+: [PyPI](https://pypi.org/project/httpx/)
