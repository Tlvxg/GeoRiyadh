"""Tests for Google Maps geocoding client."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from app.clients.google_maps import GoogleMapsClient
from app.core.exceptions import GeocodingError


class TestGoogleMapsClient:
    """Tests for GoogleMapsClient."""

    @pytest.fixture
    def client(self):
        """Create client with test API key."""
        return GoogleMapsClient(api_key="test-api-key")

    @pytest.fixture
    def client_no_key(self):
        """Create client without API key."""
        return GoogleMapsClient(api_key="")

    def test_is_configured_with_key(self, client):
        """Test is_configured returns True with API key."""
        assert client.is_configured() is True

    def test_is_configured_without_key(self, client_no_key):
        """Test is_configured returns False without API key."""
        assert client_no_key.is_configured() is False

    @pytest.mark.asyncio
    async def test_geocode_without_key_raises(self, client_no_key):
        """Test that geocoding without API key raises error."""
        with pytest.raises(GeocodingError) as exc_info:
            await client_no_key.geocode("Test Address")

        assert "not configured" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_geocode_success(self, client):
        """Test successful geocoding."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "status": "OK",
            "results": [{
                "formatted_address": "King Fahd Road, Riyadh, Saudi Arabia",
                "geometry": {
                    "location": {
                        "lat": 24.7136,
                        "lng": 46.6753
                    }
                }
            }]
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(client, '_get_client') as mock_get:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_get.return_value = mock_http

            result = await client.geocode("King Fahd Road, Riyadh")

            assert result is not None
            assert result.latitude == 24.7136
            assert result.longitude == 46.6753

    @pytest.mark.asyncio
    async def test_geocode_zero_results(self, client):
        """Test that ZERO_RESULTS returns None."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"status": "ZERO_RESULTS"}
        mock_response.raise_for_status = MagicMock()

        with patch.object(client, '_get_client') as mock_get:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_get.return_value = mock_http

            result = await client.geocode("NonexistentPlace12345")

            assert result is None

    @pytest.mark.asyncio
    async def test_geocode_api_error(self, client):
        """Test that API errors raise GeocodingError."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"status": "INVALID_REQUEST"}
        mock_response.raise_for_status = MagicMock()

        with patch.object(client, '_get_client') as mock_get:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_get.return_value = mock_http

            with pytest.raises(GeocodingError) as exc_info:
                await client.geocode("Test")

            assert "INVALID_REQUEST" in str(exc_info.value)
