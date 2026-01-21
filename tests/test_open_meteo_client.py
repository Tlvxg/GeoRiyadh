"""Tests for Open-Meteo client."""

import math
import pytest
from datetime import date
from unittest.mock import AsyncMock, patch, MagicMock

import httpx

from app.clients.open_meteo import (
    OpenMeteoClient,
    DailyTemperature,
    HistoricalWeatherResult,
    get_open_meteo_client,
)
from app.core.exceptions import ClimateDataError, RateLimitError


@pytest.fixture
def mock_response_data():
    """Sample Open-Meteo API response."""
    return {
        "latitude": 24.7,
        "longitude": 46.7,
        "timezone": "Asia/Riyadh",
        "daily": {
            "time": ["2024-07-01", "2024-07-02", "2024-07-03"],
            "temperature_2m_max": [45.2, 46.1, 44.8],
            "temperature_2m_min": [32.1, 33.5, 31.9]
        }
    }


@pytest.fixture
def client():
    """Create fresh client for each test."""
    return OpenMeteoClient()


class TestOpenMeteoClient:
    """Tests for OpenMeteoClient."""

    @pytest.mark.asyncio
    async def test_get_historical_weather_success(self, client, mock_response_data):
        """Test successful weather data fetch."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch.object(client, '_get_client') as mock_get_client:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_http

            result = await client.get_historical_weather(
                latitude=24.7,
                longitude=46.7,
                start_date=date(2024, 7, 1),
                end_date=date(2024, 7, 3)
            )

            assert isinstance(result, HistoricalWeatherResult)
            assert result.latitude == 24.7
            assert len(result.daily_temperatures) == 3
            assert result.daily_temperatures[0].temp_max_celsius == 45.2

    @pytest.mark.asyncio
    async def test_get_historical_weather_rate_limit(self, client):
        """Test rate limit handling raises RateLimitError."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "60"}

        with patch.object(client, '_get_client') as mock_get_client:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_http

            with pytest.raises(RateLimitError) as exc_info:
                await client.get_historical_weather(
                    latitude=24.7,
                    longitude=46.7,
                    start_date=date(2024, 7, 1),
                    end_date=date(2024, 7, 3),
                    max_retries=1
                )

            assert exc_info.value.retry_after == 60

    @pytest.mark.asyncio
    async def test_get_historical_weather_timeout(self, client):
        """Test timeout raises ClimateDataError."""
        with patch.object(client, '_get_client') as mock_get_client:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(side_effect=httpx.TimeoutException("Timeout"))
            mock_get_client.return_value = mock_http

            with pytest.raises(ClimateDataError) as exc_info:
                await client.get_historical_weather(
                    latitude=24.7,
                    longitude=46.7,
                    start_date=date(2024, 7, 1),
                    end_date=date(2024, 7, 3),
                    max_retries=1
                )

            assert "timeout" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_parse_handles_null_temperatures(self, client):
        """Test parsing handles null/missing values gracefully."""
        data = {
            "latitude": 24.7,
            "longitude": 46.7,
            "timezone": "Asia/Riyadh",
            "daily": {
                "time": ["2024-07-01", "2024-07-02"],
                "temperature_2m_max": [45.2, None],
                "temperature_2m_min": [32.1, None]
            }
        }

        result = client._parse_response(
            data,
            date(2024, 7, 1),
            date(2024, 7, 2)
        )

        assert len(result.daily_temperatures) == 2
        assert result.daily_temperatures[0].temp_max_celsius == 45.2
        # Second day has NaN for missing data
        assert math.isnan(result.daily_temperatures[1].temp_max_celsius)

    def test_singleton_returns_same_instance(self):
        """Test get_open_meteo_client returns singleton."""
        client1 = get_open_meteo_client()
        client2 = get_open_meteo_client()
        assert client1 is client2


class TestDailyTemperature:
    """Tests for DailyTemperature dataclass."""

    def test_creation(self):
        """Test dataclass creation."""
        dt = DailyTemperature(
            date=date(2024, 7, 15),
            temp_max_celsius=48.5,
            temp_min_celsius=35.2
        )
        assert dt.date == date(2024, 7, 15)
        assert dt.temp_max_celsius == 48.5
        assert dt.temp_min_celsius == 35.2


class TestHistoricalWeatherResult:
    """Tests for HistoricalWeatherResult dataclass."""

    def test_creation_with_defaults(self):
        """Test dataclass with default values."""
        result = HistoricalWeatherResult(
            latitude=24.7,
            longitude=46.7,
            timezone="Asia/Riyadh",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31)
        )
        assert result.daily_temperatures == []
        assert result.raw_response == {}
