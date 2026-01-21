"""Google Maps Geocoding client for fallback."""

from dataclasses import dataclass
import httpx

from app.core.config import settings
from app.core.exceptions import GeocodingError
from app.clients.nominatim import GeocodingResult


class GoogleMapsClient:
    """Google Maps Geocoding API client.

    Used as fallback when Nominatim fails, especially for Arabic addresses.
    Requires API key with Geocoding API enabled.
    """

    BASE_URL = "https://maps.googleapis.com/maps/api/geocode/json"

    def __init__(self, api_key: str | None = None):
        self._api_key = api_key or settings.google_maps_api_key
        self._http_client: httpx.AsyncClient | None = None

    def is_configured(self) -> bool:
        """Check if Google Maps API key is configured."""
        return bool(self._api_key)

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=10.0)
        return self._http_client

    async def geocode(self, address: str, region: str = "sa") -> GeocodingResult | None:
        """Geocode an address using Google Maps API.

        Args:
            address: Address string (Arabic or English)
            region: Country code for biasing (default: Saudi Arabia)

        Returns:
            GeocodingResult if found, None if not found

        Raises:
            GeocodingError: On API failure
        """
        if not self.is_configured():
            raise GeocodingError("Google Maps API key not configured")

        client = await self._get_client()

        try:
            response = await client.get(
                self.BASE_URL,
                params={
                    "address": address,
                    "key": self._api_key,
                    "region": region,
                    "language": "en",  # Prefer English display names
                    "bounds": "24.5,46.5|25.0,47.0",  # Riyadh bounding box
                }
            )
            response.raise_for_status()
            data = response.json()

            if data["status"] == "ZERO_RESULTS":
                return None

            if data["status"] != "OK":
                raise GeocodingError(f"Google Maps API error: {data['status']}")

            result = data["results"][0]
            location = result["geometry"]["location"]

            return GeocodingResult(
                latitude=location["lat"],
                longitude=location["lng"],
                display_name=result["formatted_address"],
                raw_response=result
            )

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                raise GeocodingError("Google Maps API key invalid or quota exceeded")
            raise GeocodingError(f"Google Maps API error: {e}")
        except httpx.RequestError as e:
            raise GeocodingError(f"Google Maps request failed: {e}")
        except KeyError as e:
            raise GeocodingError(f"Unexpected Google Maps response format: {e}")

    async def close(self) -> None:
        """Clean up HTTP client."""
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None


# Module-level singleton
_client: GoogleMapsClient | None = None


def get_google_maps_client() -> GoogleMapsClient:
    """Get the singleton Google Maps client."""
    global _client
    if _client is None:
        _client = GoogleMapsClient()
    return _client
