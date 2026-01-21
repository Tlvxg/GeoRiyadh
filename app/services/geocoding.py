"""Geocoding service with caching, fallback, and validation."""

from dataclasses import dataclass
from uuid import uuid4

from app.clients.nominatim import get_nominatim_client, GeocodingResult
from app.clients.google_maps import get_google_maps_client
from app.repositories.property import get_property_repository
from app.services.normalizer import normalize_address, is_arabic_address
from app.services.validator import validate_riyadh_coordinates, is_within_riyadh
from app.models.domain import Property
from app.core.exceptions import GeocodingError, AddressNotFoundError, OutOfBoundsError


@dataclass
class GeocodeResponse:
    """Response from geocoding service."""

    latitude: float
    longitude: float
    address_normalized: str
    cached: bool
    source: str  # 'cache', 'nominatim', 'google'
    property_id: str | None = None


class GeocodingService:
    """Service for geocoding addresses with caching, fallback, and validation.

    Flow:
    1. Normalize address
    2. Check database cache
    3. If miss, try Nominatim
    4. If Nominatim fails, try Google Maps
    5. Validate coordinates are in Riyadh
    6. Store result in database
    7. Return coordinates
    """

    def __init__(self):
        self._nominatim = get_nominatim_client()
        self._google = get_google_maps_client()
        self._repo = get_property_repository()

    async def geocode(self, address: str, validate_bounds: bool = True) -> GeocodeResponse:
        """Geocode an address to coordinates with fallback.

        Args:
            address: Address string (Arabic or English)
            validate_bounds: If True, reject coordinates outside Riyadh

        Returns:
            GeocodeResponse with coordinates

        Raises:
            AddressNotFoundError: If address cannot be geocoded
            OutOfBoundsError: If coordinates outside Riyadh (when validate_bounds=True)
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
                source="cache",
                property_id=str(cached_property.id)
            )

        # Step 3: Try Nominatim first
        result = await self._try_nominatim(address, normalized)
        source = "nominatim"

        # Step 4: Fallback to Google if Nominatim failed
        if result is None and self._google.is_configured():
            result = await self._try_google(address)
            source = "google"

        if result is None:
            raise AddressNotFoundError(f"Could not geocode address: {address}")

        # Step 5: Validate Riyadh bounds
        if validate_bounds:
            if not is_within_riyadh(result.latitude, result.longitude):
                raise OutOfBoundsError(
                    f"Address '{address}' resolved to coordinates outside Riyadh: "
                    f"({result.latitude}, {result.longitude})"
                )

        # Step 6: Store in database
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
            existing = await self._repo.find_by_normalized_address(normalized)
            property_id = str(existing.id) if existing else None

        # Step 7: Return
        return GeocodeResponse(
            latitude=result.latitude,
            longitude=result.longitude,
            address_normalized=normalized,
            cached=False,
            source=source,
            property_id=property_id
        )

    async def _try_nominatim(self, address: str, normalized: str) -> GeocodingResult | None:
        """Try geocoding with Nominatim.

        Args:
            address: Original address
            normalized: Normalized address

        Returns:
            GeocodingResult or None
        """
        try:
            result = await self._nominatim.geocode(address)
            if result is None:
                result = await self._nominatim.geocode(normalized)
            return result
        except GeocodingError:
            return None

    async def _try_google(self, address: str) -> GeocodingResult | None:
        """Try geocoding with Google Maps.

        Args:
            address: Address to geocode

        Returns:
            GeocodingResult or None
        """
        try:
            return await self._google.geocode(address)
        except GeocodingError:
            return None


# Module-level singleton
_service: GeocodingService | None = None


def get_geocoding_service() -> GeocodingService:
    """Get the singleton geocoding service."""
    global _service
    if _service is None:
        _service = GeocodingService()
    return _service
