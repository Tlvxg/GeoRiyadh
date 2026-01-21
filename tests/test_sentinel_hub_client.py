"""Tests for Sentinel Hub client."""

import pytest
from datetime import date
from unittest.mock import AsyncMock, patch, MagicMock

from app.clients.sentinel_hub import (
    SentinelHubClient,
    SentinelHubAuth,
    SurfaceTemperatureResult,
    get_sentinel_hub_client,
)
from app.core.exceptions import ClimateDataError, RateLimitError


@pytest.fixture
def mock_settings():
    """Mock settings with credentials."""
    with patch('app.clients.sentinel_hub.settings') as mock:
        mock.sentinel_hub_client_id = "test_id"
        mock.sentinel_hub_client_secret = "test_secret"
        yield mock


@pytest.fixture
def mock_token_response():
    """Sample OAuth token response."""
    return {
        "access_token": "test_token_abc123",
        "expires_in": 3600,
        "token_type": "Bearer"
    }


@pytest.fixture
def mock_stats_response():
    """Sample Statistical API response."""
    return {
        "data": [{
            "interval": {"from": "2024-07-15T00:00:00Z", "to": "2024-07-15T23:59:59Z"},
            "outputs": {
                "default": {
                    "bands": {
                        "B0": {
                            "stats": {
                                "mean": 315.2,  # ~42C
                                "sampleCount": 90,
                                "noDataCount": 10
                            }
                        }
                    }
                }
            }
        }]
    }


class TestSentinelHubAuth:
    """Tests for OAuth token management."""

    @pytest.mark.asyncio
    async def test_get_token_success(self, mock_token_response):
        """Test successful token acquisition."""
        auth = SentinelHubAuth("client_id", "client_secret")

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_token_response
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        token = await auth.get_token(mock_client)

        assert token == "test_token_abc123"
        mock_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_token_caching(self, mock_token_response):
        """Test that tokens are cached and reused."""
        auth = SentinelHubAuth("client_id", "client_secret")

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_token_response
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        # First call gets token
        token1 = await auth.get_token(mock_client)
        # Second call should use cached token
        token2 = await auth.get_token(mock_client)

        assert token1 == token2
        assert mock_client.post.call_count == 1  # Only called once

    @pytest.mark.asyncio
    async def test_rate_limit_on_auth(self):
        """Test rate limit handling on token endpoint."""
        auth = SentinelHubAuth("client_id", "client_secret")

        mock_response = MagicMock()
        mock_response.status_code = 429

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)

        with pytest.raises(RateLimitError):
            await auth.get_token(mock_client)


class TestSentinelHubClient:
    """Tests for SentinelHubClient."""

    def test_is_configured_without_credentials(self):
        """Test client reports unconfigured without credentials."""
        with patch('app.clients.sentinel_hub.settings') as mock_settings:
            mock_settings.sentinel_hub_client_id = ""
            mock_settings.sentinel_hub_client_secret = ""

            client = SentinelHubClient()
            assert not client.is_configured()

    def test_is_configured_with_credentials(self, mock_settings):
        """Test client reports configured with credentials."""
        client = SentinelHubClient()
        assert client.is_configured()

    @pytest.mark.asyncio
    async def test_returns_none_when_unconfigured(self):
        """Test graceful handling when credentials missing."""
        with patch('app.clients.sentinel_hub.settings') as mock_settings:
            mock_settings.sentinel_hub_client_id = ""
            mock_settings.sentinel_hub_client_secret = ""

            client = SentinelHubClient()
            result = await client.get_surface_temperature(24.7, 46.7)

            assert result is None

    @pytest.mark.asyncio
    async def test_get_surface_temperature_success(
        self, mock_settings, mock_token_response, mock_stats_response
    ):
        """Test successful temperature fetch."""
        client = SentinelHubClient()

        # Mock token response
        token_resp = MagicMock()
        token_resp.status_code = 200
        token_resp.json.return_value = mock_token_response
        token_resp.raise_for_status = MagicMock()

        # Mock stats response
        stats_resp = MagicMock()
        stats_resp.status_code = 200
        stats_resp.json.return_value = mock_stats_response
        stats_resp.raise_for_status = MagicMock()

        with patch.object(client, '_get_client') as mock_get_client:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(side_effect=[token_resp, stats_resp])
            mock_get_client.return_value = mock_http

            result = await client.get_surface_temperature(
                latitude=24.7,
                longitude=46.7,
                target_date=date(2024, 7, 15)
            )

            assert isinstance(result, SurfaceTemperatureResult)
            assert result.latitude == 24.7
            # 315.2K - 273.15 = 42.05C
            assert abs(result.surface_temp_celsius - 42.05) < 0.1
            assert result.data_quality == "good"

    @pytest.mark.asyncio
    async def test_rate_limit_handling(self, mock_settings, mock_token_response):
        """Test rate limit error raised correctly."""
        client = SentinelHubClient()

        token_resp = MagicMock()
        token_resp.status_code = 200
        token_resp.json.return_value = mock_token_response
        token_resp.raise_for_status = MagicMock()

        rate_limit_resp = MagicMock()
        rate_limit_resp.status_code = 429

        with patch.object(client, '_get_client') as mock_get_client:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(side_effect=[token_resp, rate_limit_resp])
            mock_get_client.return_value = mock_http

            with pytest.raises(RateLimitError):
                await client.get_surface_temperature(24.7, 46.7)

    def test_create_bbox(self, mock_settings):
        """Test bounding box creation."""
        client = SentinelHubClient()
        bbox = client._create_bbox(24.7, 46.7, buffer_km=1.0)

        # Should be [min_lon, min_lat, max_lon, max_lat]
        assert len(bbox) == 4
        assert bbox[0] < 46.7 < bbox[2]  # longitude range
        assert bbox[1] < 24.7 < bbox[3]  # latitude range


class TestSurfaceTemperatureResult:
    """Tests for result dataclass."""

    def test_creation(self):
        """Test dataclass creation."""
        result = SurfaceTemperatureResult(
            latitude=24.7,
            longitude=46.7,
            surface_temp_celsius=45.5,
            measurement_date=date(2024, 7, 15),
            data_quality="good"
        )
        assert result.surface_temp_celsius == 45.5
        assert result.data_quality == "good"

    def test_optional_fields(self):
        """Test optional fields have defaults."""
        result = SurfaceTemperatureResult(
            latitude=24.7,
            longitude=46.7,
            surface_temp_celsius=45.5,
            measurement_date=date(2024, 7, 15)
        )
        assert result.cloud_coverage is None
        assert result.raw_response is None


def test_singleton_returns_same_instance():
    """Test get_sentinel_hub_client returns singleton."""
    # Reset singleton for test
    import app.clients.sentinel_hub as module
    module._client = None

    with patch('app.clients.sentinel_hub.settings') as mock_settings:
        mock_settings.sentinel_hub_client_id = ""
        mock_settings.sentinel_hub_client_secret = ""

        client1 = get_sentinel_hub_client()
        client2 = get_sentinel_hub_client()
        assert client1 is client2
