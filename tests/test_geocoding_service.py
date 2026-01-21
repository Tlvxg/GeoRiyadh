"""Tests for geocoding service with caching."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from uuid import uuid4

from app.services.geocoding import GeocodingService, GeocodeResponse
from app.clients.nominatim import GeocodingResult
from app.models.domain import Property
from app.core.exceptions import AddressNotFoundError


class TestGeocodingService:
    """Tests for GeocodingService."""

    @pytest.fixture
    def service(self):
        """Create service with mocked dependencies."""
        service = GeocodingService.__new__(GeocodingService)
        service._client = MagicMock()
        service._repo = MagicMock()
        return service

    @pytest.mark.asyncio
    async def test_geocode_cache_hit(self, service):
        """Test that cached results are returned without API call."""
        # Setup: property exists in cache
        cached_prop = Property(
            id=uuid4(),
            address="King Fahd Road",
            address_normalized="king fahd road",
            latitude=24.7136,
            longitude=46.6753,
        )
        service._repo.find_by_normalized_address = AsyncMock(return_value=cached_prop)

        # Execute
        result = await service.geocode("King Fahd Road")

        # Verify
        assert result.cached is True
        assert result.latitude == 24.7136
        assert result.longitude == 46.6753
        # Nominatim should NOT be called
        service._client.geocode.assert_not_called()

    @pytest.mark.asyncio
    async def test_geocode_cache_miss_calls_nominatim(self, service):
        """Test that cache miss results in Nominatim call."""
        # Setup: no cached property
        service._repo.find_by_normalized_address = AsyncMock(return_value=None)
        service._client.geocode = AsyncMock(return_value=GeocodingResult(
            latitude=24.7136,
            longitude=46.6753,
            display_name="King Fahd Road, Riyadh",
            raw_response={}
        ))
        service._repo.create = AsyncMock(return_value=Property(
            id=uuid4(),
            address="King Fahd Road",
            address_normalized="king fahd road",
            latitude=24.7136,
            longitude=46.6753,
        ))

        # Execute
        result = await service.geocode("King Fahd Road")

        # Verify
        assert result.cached is False
        assert result.latitude == 24.7136
        service._client.geocode.assert_called()
        service._repo.create.assert_called()

    @pytest.mark.asyncio
    async def test_geocode_not_found_raises_error(self, service):
        """Test that unfound address raises AddressNotFoundError."""
        service._repo.find_by_normalized_address = AsyncMock(return_value=None)
        service._client.geocode = AsyncMock(return_value=None)

        with pytest.raises(AddressNotFoundError):
            await service.geocode("NonexistentAddress12345")

    @pytest.mark.asyncio
    async def test_geocode_normalizes_address(self, service):
        """Test that address is normalized before cache lookup."""
        service._repo.find_by_normalized_address = AsyncMock(return_value=None)
        service._client.geocode = AsyncMock(return_value=GeocodingResult(
            latitude=24.7136,
            longitude=46.6753,
            display_name="Test",
            raw_response={}
        ))
        service._repo.create = AsyncMock(return_value=Property(
            id=uuid4(),
            address="Test",
            address_normalized="king fahd road",
            latitude=24.7136,
            longitude=46.6753,
        ))

        await service.geocode("  King   Fahd   Road  ")

        # Should lookup with normalized address
        call_args = service._repo.find_by_normalized_address.call_args[0][0]
        assert call_args == "king fahd road"

    @pytest.mark.asyncio
    async def test_geocode_empty_address_raises_error(self, service):
        """Test that empty address raises AddressNotFoundError."""
        with pytest.raises(AddressNotFoundError):
            await service.geocode("")

    @pytest.mark.asyncio
    async def test_geocode_stores_result_in_cache(self, service):
        """Test that new geocoding results are stored in database."""
        service._repo.find_by_normalized_address = AsyncMock(return_value=None)
        service._client.geocode = AsyncMock(return_value=GeocodingResult(
            latitude=24.7136,
            longitude=46.6753,
            display_name="King Fahd Road, Riyadh",
            raw_response={}
        ))
        created_prop = Property(
            id=uuid4(),
            address="King Fahd Road",
            address_normalized="king fahd road",
            latitude=24.7136,
            longitude=46.6753,
        )
        service._repo.create = AsyncMock(return_value=created_prop)

        result = await service.geocode("King Fahd Road")

        # Verify create was called with a Property
        service._repo.create.assert_called_once()
        call_arg = service._repo.create.call_args[0][0]
        assert isinstance(call_arg, Property)
        assert call_arg.address_normalized == "king fahd road"
        assert result.property_id == str(created_prop.id)
