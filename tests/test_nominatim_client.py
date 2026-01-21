"""Tests for Nominatim geocoding client."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.clients.nominatim import NominatimClient, GeocodingResult
from app.core.exceptions import GeocodingError


class TestNominatimClient:
    """Tests for NominatimClient."""

    @pytest.fixture
    def client(self):
        """Create a fresh client for each test."""
        return NominatimClient()

    @pytest.mark.asyncio
    async def test_geocode_success(self, client):
        """Test successful geocoding returns coordinates."""
        # Mock the geolocator
        mock_location = MagicMock()
        mock_location.latitude = 24.7136
        mock_location.longitude = 46.6753
        mock_location.address = "King Fahd Road, Riyadh, Saudi Arabia"
        mock_location.raw = {"place_id": 123}

        with patch.object(client, '_get_geolocator') as mock_get:
            mock_geolocator = AsyncMock()
            mock_geolocator.geocode = AsyncMock(return_value=mock_location)
            mock_get.return_value = mock_geolocator

            result = await client.geocode("King Fahd Road")

            assert result is not None
            assert result.latitude == 24.7136
            assert result.longitude == 46.6753
            assert "King Fahd Road" in result.display_name

    @pytest.mark.asyncio
    async def test_geocode_not_found(self, client):
        """Test geocoding returns None for unknown address."""
        with patch.object(client, '_get_geolocator') as mock_get:
            mock_geolocator = AsyncMock()
            mock_geolocator.geocode = AsyncMock(return_value=None)
            mock_get.return_value = mock_geolocator

            result = await client.geocode("NonexistentStreet12345XYZ")

            assert result is None

    @pytest.mark.asyncio
    async def test_geocode_timeout_raises_error(self, client):
        """Test that timeout raises GeocodingError."""
        from geopy.exc import GeocoderTimedOut

        with patch.object(client, '_get_geolocator') as mock_get:
            mock_geolocator = AsyncMock()
            mock_geolocator.geocode = AsyncMock(side_effect=GeocoderTimedOut("timeout"))
            mock_get.return_value = mock_geolocator

            with pytest.raises(GeocodingError) as exc_info:
                await client.geocode("King Fahd Road")

            assert "timeout" in str(exc_info.value).lower()

    def test_user_agent_is_set(self, client):
        """Test that client has proper User-Agent."""
        assert "SCRI" in client.USER_AGENT
        assert "HeatRisk" in client.USER_AGENT

    @pytest.mark.asyncio
    async def test_rate_limiting_enforced(self, client):
        """Test that rate limiting delays requests."""
        import time

        with patch.object(client, '_get_geolocator') as mock_get:
            mock_location = MagicMock()
            mock_location.latitude = 24.7136
            mock_location.longitude = 46.6753
            mock_location.address = "Test Address"
            mock_location.raw = {}

            mock_geolocator = AsyncMock()
            mock_geolocator.geocode = AsyncMock(return_value=mock_location)
            mock_get.return_value = mock_geolocator

            # Make two requests
            start = time.monotonic()
            await client.geocode("Address 1")
            await client.geocode("Address 2")
            elapsed = time.monotonic() - start

            # Should take at least 1 second due to rate limiting
            assert elapsed >= 1.0


class TestGeocodingResult:
    """Tests for GeocodingResult dataclass."""

    def test_result_creation(self):
        """Test creating a geocoding result."""
        result = GeocodingResult(
            latitude=24.7136,
            longitude=46.6753,
            display_name="King Fahd Road, Riyadh",
            raw_response={"place_id": 123}
        )

        assert result.latitude == 24.7136
        assert result.longitude == 46.6753
