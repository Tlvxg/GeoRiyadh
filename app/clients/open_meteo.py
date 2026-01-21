"""Open-Meteo Historical Weather API client."""

import asyncio
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import httpx

from app.core.exceptions import ClimateDataError, RateLimitError


@dataclass
class DailyTemperature:
    """Single day temperature record."""

    date: date
    temp_max_celsius: float
    temp_min_celsius: float


@dataclass
class HistoricalWeatherResult:
    """Result from Open-Meteo historical weather query.

    Contains daily temperature data for the requested period.
    """

    latitude: float
    longitude: float
    timezone: str
    start_date: date
    end_date: date
    daily_temperatures: list[DailyTemperature] = field(default_factory=list)
    raw_response: dict[str, Any] = field(default_factory=dict)


class OpenMeteoClient:
    """Async client for Open-Meteo Historical Weather API.

    Fetches daily temperature data (max/min) for any location.
    Free tier: 10,000 calls/day, no authentication required.

    Note: ERA5 historical data has 5-day delay. For recent data,
    use the forecast API instead.
    """

    BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

    def __init__(self):
        self._client: httpx.AsyncClient | None = None
        self._lock = asyncio.Lock()

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0, connect=10.0),
                headers={"User-Agent": "SCRI-HeatRisk/1.0"}
            )
        return self._client

    async def get_historical_weather(
        self,
        latitude: float,
        longitude: float,
        start_date: date,
        end_date: date,
        max_retries: int = 3
    ) -> HistoricalWeatherResult:
        """Fetch historical daily temperature data with retry.

        Implements exponential backoff on transient failures.

        Args:
            latitude: Location latitude (e.g., 24.7)
            longitude: Location longitude (e.g., 46.7)
            start_date: Start of period (inclusive)
            end_date: End of period (inclusive)
            max_retries: Maximum retry attempts (default: 3)

        Returns:
            HistoricalWeatherResult with daily max/min temperatures

        Raises:
            ClimateDataError: On API failure
            RateLimitError: When rate limit exceeded
        """
        client = await self._get_client()

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "daily": "temperature_2m_max,temperature_2m_min",
            "timezone": "Asia/Riyadh"
        }

        last_error = None
        for attempt in range(max_retries):
            try:
                async with self._lock:  # Serialize requests
                    response = await client.get(self.BASE_URL, params=params)

                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 60))
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_after)
                        continue
                    raise RateLimitError(
                        "Open-Meteo rate limit exceeded",
                        retry_after=retry_after
                    )

                response.raise_for_status()
                data = response.json()

                return self._parse_response(data, start_date, end_date)

            except httpx.TimeoutException as e:
                last_error = ClimateDataError(f"Open-Meteo timeout: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    continue
                raise last_error
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 500:
                    last_error = ClimateDataError(f"Open-Meteo server error: {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(2 ** attempt)
                        continue
                raise ClimateDataError(f"Open-Meteo HTTP error: {e}")
            except Exception as e:
                if isinstance(e, (ClimateDataError, RateLimitError)):
                    raise
                raise ClimateDataError(f"Open-Meteo error: {e}")

        raise last_error or ClimateDataError("Max retries exceeded")

    def _parse_response(
        self,
        data: dict,
        start_date: date,
        end_date: date
    ) -> HistoricalWeatherResult:
        """Parse Open-Meteo JSON response into typed result."""
        daily = data.get("daily", {})
        dates = daily.get("time", [])
        max_temps = daily.get("temperature_2m_max", [])
        min_temps = daily.get("temperature_2m_min", [])

        daily_temps = []
        for i, date_str in enumerate(dates):
            if i < len(max_temps) and i < len(min_temps):
                # Handle None values (missing data)
                temp_max = max_temps[i] if max_temps[i] is not None else float('nan')
                temp_min = min_temps[i] if min_temps[i] is not None else float('nan')

                daily_temps.append(DailyTemperature(
                    date=date.fromisoformat(date_str),
                    temp_max_celsius=temp_max,
                    temp_min_celsius=temp_min
                ))

        return HistoricalWeatherResult(
            latitude=data.get("latitude", 0),
            longitude=data.get("longitude", 0),
            timezone=data.get("timezone", ""),
            start_date=start_date,
            end_date=end_date,
            daily_temperatures=daily_temps,
            raw_response=data
        )

    async def close(self) -> None:
        """Clean up HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None


# Module-level singleton
_client: OpenMeteoClient | None = None


def get_open_meteo_client() -> OpenMeteoClient:
    """Get the singleton Open-Meteo client."""
    global _client
    if _client is None:
        _client = OpenMeteoClient()
    return _client
