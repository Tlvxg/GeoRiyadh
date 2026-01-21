"""Nominatim geocoding client with rate limiting."""

from dataclasses import dataclass
from geopy.geocoders import Nominatim
from geopy.adapters import AioHTTPAdapter
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
import asyncio

from app.core.exceptions import GeocodingError


@dataclass
class GeocodingResult:
    """Result from geocoding operation."""

    latitude: float
    longitude: float
    display_name: str
    raw_response: dict


class NominatimClient:
    """Async Nominatim client with 1 req/sec rate limiting.

    Per Nominatim usage policy:
    - Max 1 request per second
    - Must provide identifying User-Agent
    - Cache results to minimize requests
    """

    USER_AGENT = "SCRI-HeatRisk/1.0 (climate-risk-api)"

    def __init__(self):
        self._geolocator: Nominatim | None = None
        self._lock = asyncio.Lock()
        self._last_request_time: float = 0
        self._min_delay = 1.0  # 1 second between requests

    async def _get_geolocator(self) -> Nominatim:
        """Get or create the geolocator instance."""
        if self._geolocator is None:
            self._geolocator = Nominatim(
                user_agent=self.USER_AGENT,
                adapter_factory=AioHTTPAdapter,
                timeout=10
            )
        return self._geolocator

    async def _rate_limit(self) -> None:
        """Enforce 1 request per second rate limit."""
        import time

        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_request_time
            if elapsed < self._min_delay:
                await asyncio.sleep(self._min_delay - elapsed)
            self._last_request_time = time.monotonic()

    async def geocode(self, address: str, city: str = "Riyadh") -> GeocodingResult | None:
        """Geocode an address to coordinates.

        Args:
            address: Street address or location name
            city: City to append for context (default: Riyadh)

        Returns:
            GeocodingResult if found, None if not found

        Raises:
            GeocodingError: On API failure or timeout
        """
        await self._rate_limit()

        geolocator = await self._get_geolocator()
        query = f"{address}, {city}, Saudi Arabia"

        try:
            location = await geolocator.geocode(
                query,
                exactly_one=True,
                language="en",
                addressdetails=True
            )

            if location is None:
                return None

            return GeocodingResult(
                latitude=location.latitude,
                longitude=location.longitude,
                display_name=location.address,
                raw_response=location.raw
            )

        except GeocoderTimedOut as e:
            raise GeocodingError(f"Nominatim timeout: {e}")
        except GeocoderServiceError as e:
            raise GeocodingError(f"Nominatim service error: {e}")
        except Exception as e:
            raise GeocodingError(f"Unexpected geocoding error: {e}")

    async def close(self) -> None:
        """Clean up resources."""
        if self._geolocator is not None:
            # geopy async adapter cleanup
            pass


# Module-level singleton
_client: NominatimClient | None = None


def get_nominatim_client() -> NominatimClient:
    """Get the singleton Nominatim client."""
    global _client
    if _client is None:
        _client = NominatimClient()
    return _client
