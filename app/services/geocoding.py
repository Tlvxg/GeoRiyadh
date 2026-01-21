"""Geocoding service with caching and normalization."""

from dataclasses import dataclass
from uuid import uuid4

from app.clients.nominatim import get_nominatim_client, GeocodingResult
from app.repositories.property import get_property_repository
from app.services.normalizer import normalize_address, is_arabic_address
from app.models.domain import Property
from app.core.exceptions import GeocodingError, AddressNotFoundError


@dataclass
class GeocodeResponse:
    """Response from geocoding service."""

    latitude: float
    longitude: float
    address_normalized: str
    cached: bool  # True if result came from cache
    property_id: str | None = None  # If property already exists


class GeocodingService:
    """Service for geocoding addresses with caching.

    Flow:
    1. Normalize address
    2. Check database cache
    3. If miss, call Nominatim
    4. Store result in database
    5. Return coordinates
    """

    def __init__(self):
        self._client = get_nominatim_client()
        self._repo = get_property_repository()

    async def geocode(self, address: str) -> GeocodeResponse:
        """Geocode an address to coordinates.

        Args:
            address: Address string (Arabic or English)

        Returns:
            GeocodeResponse with coordinates

        Raises:
            AddressNotFoundError: If address cannot be geocoded
            GeocodingError: On service failure
        """
        # Step 1: Normalize
        normalized = normalize_address(address)
        if not normalized:
            raise AddressNotFoundError("Empty address provided")

        # Step 2: Check cache
        cached_property = await self._repo.find_by_normalized_address(normalized)
        if cached_property:
            return GeocodeResponse(
                latitude=cached_property.latitude,
                longitude=cached_property.longitude,
                address_normalized=normalized,
                cached=True,
                property_id=str(cached_property.id)
            )

        # Step 3: Call Nominatim
        result = await self._client.geocode(address)
        if result is None:
            # Try with just the normalized version
            result = await self._client.geocode(normalized)

        if result is None:
            raise AddressNotFoundError(f"Could not geocode address: {address}")

        # Step 4: Store in database
        new_property = Property(
            id=uuid4(),
            address=address,
            address_normalized=normalized,
            latitude=result.latitude,
            longitude=result.longitude,
        )

        try:
            saved = await self._repo.create(new_property)
            property_id = str(saved.id)
        except Exception:
            # If save fails (e.g., duplicate), try to fetch existing
            existing = await self._repo.find_by_normalized_address(normalized)
            property_id = str(existing.id) if existing else None

        # Step 5: Return
        return GeocodeResponse(
            latitude=result.latitude,
            longitude=result.longitude,
            address_normalized=normalized,
            cached=False,
            property_id=property_id
        )

    async def geocode_with_arabic_fallback(self, address: str) -> GeocodeResponse:
        """Geocode with special handling for Arabic addresses.

        If the address is Arabic and Nominatim fails, tries common
        transliteration patterns.

        Args:
            address: Address string

        Returns:
            GeocodeResponse with coordinates

        Raises:
            AddressNotFoundError: If all attempts fail
        """
        try:
            return await self.geocode(address)
        except AddressNotFoundError:
            if not is_arabic_address(address):
                raise

            # Arabic address failed - will try fallback in 02-03
            # For now, re-raise
            raise


# Module-level singleton
_service: GeocodingService | None = None


def get_geocoding_service() -> GeocodingService:
    """Get the singleton geocoding service."""
    global _service
    if _service is None:
        _service = GeocodingService()
    return _service
