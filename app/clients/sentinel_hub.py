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
