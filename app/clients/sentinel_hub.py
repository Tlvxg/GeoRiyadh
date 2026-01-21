"""Sentinel Hub client for Land Surface Temperature data."""

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import ClimateDataError, RateLimitError


logger = logging.getLogger(__name__)


@dataclass
class SurfaceTemperatureResult:
    """Result from Sentinel Hub LST query.

    Surface temperature from Sentinel-3 SLSTR satellite.
    Note: This is LAND SURFACE temperature, not air temperature.
    LST can be 20-30C higher than air temperature.
    """

    latitude: float
    longitude: float
    surface_temp_celsius: float
    measurement_date: date
    cloud_coverage: float | None = None  # 0-1 scale
    data_quality: str = "unknown"  # 'good', 'partial', 'cloudy'
    raw_response: dict[str, Any] | None = None


class SentinelHubAuth:
    """OAuth2 token manager for Sentinel Hub.

    Tokens valid for 1 hour. Refresh 5 minutes before expiry.
    """

    TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"

    def __init__(self, client_id: str, client_secret: str):
        self._client_id = client_id
        self._client_secret = client_secret
        self._token: str | None = None
        self._token_expires_at: float = 0
        self._lock = asyncio.Lock()

    async def get_token(self, http_client: httpx.AsyncClient) -> str:
        """Get valid OAuth2 token, refreshing if needed.

        Returns:
            Bearer token string

        Raises:
            ClimateDataError: On authentication failure
        """
        async with self._lock:
            # Return cached token if still valid (with 5min buffer)
            if self._token and time.time() < (self._token_expires_at - 300):
                return self._token

            # Request new token
            try:
                response = await http_client.post(
                    self.TOKEN_URL,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self._client_id,
                        "client_secret": self._client_secret,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )

                if response.status_code == 429:
                    raise RateLimitError("Sentinel Hub auth rate limit", retry_after=60)

                response.raise_for_status()
                data = response.json()

                self._token = data["access_token"]
                # Token expires in 'expires_in' seconds (typically 3600)
                self._token_expires_at = time.time() + data.get("expires_in", 3600)

                return self._token

            except httpx.HTTPStatusError as e:
                raise ClimateDataError(f"Sentinel Hub auth failed: {e}")
            except Exception as e:
                if isinstance(e, (ClimateDataError, RateLimitError)):
                    raise
                raise ClimateDataError(f"Sentinel Hub auth error: {e}")


class SentinelHubClient:
    """Async client for Sentinel Hub Land Surface Temperature.

    Uses Sentinel-3 SLSTR Level-2 LST data via Process API.
    Requires OAuth2 credentials (client_id, client_secret).

    If credentials not configured, client operates in disabled mode
    and returns None for all queries.
    """

    PROCESS_URL = "https://sh.dataspace.copernicus.eu/api/v1/process"
    STATISTICAL_URL = "https://sh.dataspace.copernicus.eu/api/v1/statistics"

    # Evalscript for Land Surface Temperature (LST)
    # Returns temperature in Kelvin from SLSTR Level-2 product
    LST_EVALSCRIPT = '''
//VERSION=3
function setup() {
    return {
        input: [{
            bands: ["LST"],
            units: "DN"
        }],
        output: {
            bands: 1,
            sampleType: "FLOAT32"
        }
    };
}

function evaluatePixel(sample) {
    // LST is in Kelvin, scale factor 1.0
    return [sample.LST];
}
'''

    def __init__(self):
        self._client: httpx.AsyncClient | None = None
        self._auth: SentinelHubAuth | None = None
        self._configured = bool(
            settings.sentinel_hub_client_id and
            settings.sentinel_hub_client_secret
        )

        if self._configured:
            self._auth = SentinelHubAuth(
                settings.sentinel_hub_client_id,
                settings.sentinel_hub_client_secret
            )
        else:
            logger.warning(
                "Sentinel Hub credentials not configured. "
                "Set SENTINEL_HUB_CLIENT_ID and SENTINEL_HUB_CLIENT_SECRET in .env"
            )

    def is_configured(self) -> bool:
        """Check if client has valid credentials."""
        return self._configured

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(60.0, connect=10.0),
                headers={"User-Agent": "SCRI-HeatRisk/1.0"}
            )
        return self._client

    def _create_bbox(self, lat: float, lon: float, buffer_km: float = 0.5) -> list[float]:
        """Create bounding box around point.

        Args:
            lat: Center latitude
            lon: Center longitude
            buffer_km: Buffer in kilometers (default 0.5km = 500m)

        Returns:
            [min_lon, min_lat, max_lon, max_lat] in EPSG:4326
        """
        # Approximate degrees per km at Riyadh latitude
        km_per_deg_lat = 111.0
        km_per_deg_lon = 111.0 * 0.9  # Adjust for latitude ~25N

        delta_lat = buffer_km / km_per_deg_lat
        delta_lon = buffer_km / km_per_deg_lon

        return [
            lon - delta_lon,  # min_lon
            lat - delta_lat,  # min_lat
            lon + delta_lon,  # max_lon
            lat + delta_lat   # max_lat
        ]

    async def get_surface_temperature(
        self,
        latitude: float,
        longitude: float,
        target_date: date | None = None
    ) -> SurfaceTemperatureResult | None:
        """Fetch land surface temperature for location using Statistical API.

        Uses Statistical API to get mean LST value, avoiding TIFF parsing.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            target_date: Date for measurement (default: recent)

        Returns:
            SurfaceTemperatureResult or None if not configured/no data

        Raises:
            ClimateDataError: On API failure
            RateLimitError: When rate limit exceeded
        """
        if not self._configured:
            return None

        client = await self._get_client()

        # Use target_date or recent (5 days ago due to data delay)
        if target_date is None:
            from datetime import timedelta
            target_date = date.today() - timedelta(days=5)

        bbox = self._create_bbox(latitude, longitude)
        from_date = target_date.isoformat() + "T00:00:00Z"
        to_date = target_date.isoformat() + "T23:59:59Z"

        payload = {
            "input": {
                "bounds": {
                    "bbox": bbox,
                    "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"}
                },
                "data": [{
                    "type": "sentinel-3-slstr",
                    "dataFilter": {
                        "timeRange": {
                            "from": from_date,
                            "to": to_date
                        }
                    }
                }]
            },
            "aggregation": {
                "timeRange": {
                    "from": from_date,
                    "to": to_date
                },
                "aggregationInterval": {"of": "P1D"},
                "evalscript": self.LST_EVALSCRIPT
            },
            "calculations": {
                "default": {
                    "statistics": {
                        "default": {
                            "percentiles": {"k": [50]}
                        }
                    }
                }
            }
        }

        try:
            token = await self._auth.get_token(client)

            response = await client.post(
                self.STATISTICAL_URL,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                }
            )

            if response.status_code == 429:
                raise RateLimitError("Sentinel Hub rate limit", retry_after=60)

            if response.status_code == 404:
                logger.info(f"No Sentinel data for {latitude},{longitude} on {target_date}")
                return None

            response.raise_for_status()
            data = response.json()

            return self._parse_statistical_response(data, latitude, longitude, target_date)

        except httpx.TimeoutException as e:
            raise ClimateDataError(f"Sentinel Hub timeout: {e}")
        except httpx.HTTPStatusError as e:
            raise ClimateDataError(f"Sentinel Hub HTTP error: {e}")
        except Exception as e:
            if isinstance(e, (ClimateDataError, RateLimitError)):
                raise
            raise ClimateDataError(f"Sentinel Hub error: {e}")

    def _parse_statistical_response(
        self,
        data: dict,
        latitude: float,
        longitude: float,
        target_date: date
    ) -> SurfaceTemperatureResult | None:
        """Parse Statistical API response."""
        try:
            # Navigate response structure
            stats_data = data.get("data", [])
            if not stats_data:
                return None

            outputs = stats_data[0].get("outputs", {})
            default_output = outputs.get("default", {})
            bands = default_output.get("bands", {})
            b0_stats = bands.get("B0", {}).get("stats", {})

            # Get mean or median (p50)
            temp_kelvin = b0_stats.get("mean") or b0_stats.get("percentiles", {}).get("50.0")

            if temp_kelvin is None or temp_kelvin == 0:
                return None

            temp_celsius = temp_kelvin - 273.15

            # Check sample count for data quality
            sample_count = b0_stats.get("sampleCount", 0)
            no_data_count = b0_stats.get("noDataCount", 0)
            total = sample_count + no_data_count

            if total > 0:
                coverage = sample_count / total
                if coverage >= 0.8:
                    quality = "good"
                elif coverage >= 0.5:
                    quality = "partial"
                else:
                    quality = "cloudy"
            else:
                quality = "unknown"
                coverage = 0

            return SurfaceTemperatureResult(
                latitude=latitude,
                longitude=longitude,
                surface_temp_celsius=round(temp_celsius, 2),
                measurement_date=target_date,
                cloud_coverage=1 - coverage if total > 0 else None,
                data_quality=quality,
                raw_response=data
            )

        except Exception as e:
            logger.error(f"Failed to parse Sentinel Hub stats: {e}")
            return None

    async def close(self) -> None:
        """Clean up HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None


# Module-level singleton
_client: SentinelHubClient | None = None


def get_sentinel_hub_client() -> SentinelHubClient:
    """Get the singleton Sentinel Hub client."""
    global _client
    if _client is None:
        _client = SentinelHubClient()
    return _client
