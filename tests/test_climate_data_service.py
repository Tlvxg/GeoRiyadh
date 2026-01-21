"""Tests for ClimateDataService."""

import pytest
from datetime import date
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.climate_data import (
    ClimateDataService,
    ClimateDataResult,
    get_climate_data_service,
    SURFACE_TEMP_TTL_HOURS,
    HISTORICAL_WEATHER_TTL_HOURS,
)
from app.clients.open_meteo import HistoricalWeatherResult, DailyTemperature
from app.clients.sentinel_hub import SurfaceTemperatureResult
from app.models.domain.heat_data import HeatData


@pytest.fixture
def mock_open_meteo():
    """Mock Open-Meteo client."""
    with patch('app.services.climate_data.get_open_meteo_client') as mock:
        client = AsyncMock()
        mock.return_value = client
        yield client


@pytest.fixture
def mock_sentinel_hub():
    """Mock Sentinel Hub client."""
    with patch('app.services.climate_data.get_sentinel_hub_client') as mock:
        client = MagicMock()
        client.is_configured.return_value = True
        client.get_surface_temperature = AsyncMock()
        mock.return_value = client
        yield client


@pytest.fixture
def mock_repo():
    """Mock HeatDataRepository."""
    with patch('app.services.climate_data.get_heat_data_repository') as mock:
        repo = MagicMock()
        repo.find_recent = AsyncMock(return_value=None)
        repo.save = AsyncMock()
        mock.return_value = repo
        yield repo


@pytest.fixture
def sample_surface_temp():
    """Sample surface temperature result."""
    return SurfaceTemperatureResult(
        latitude=24.7,
        longitude=46.7,
        surface_temp_celsius=45.5,
        measurement_date=date(2024, 7, 15),
        data_quality="good"
    )


@pytest.fixture
def sample_historical():
    """Sample historical weather result."""
    return HistoricalWeatherResult(
        latitude=24.7,
        longitude=46.7,
        timezone="Asia/Riyadh",
        start_date=date(1984, 7, 1),
        end_date=date(2024, 7, 1),
        daily_temperatures=[
            DailyTemperature(date=date(2024, 7, 1), temp_max_celsius=46.0, temp_min_celsius=32.0)
        ]
    )


class TestClimateDataService:
    """Tests for ClimateDataService."""

    @pytest.mark.asyncio
    async def test_get_climate_data_fetches_both_sources(
        self, mock_open_meteo, mock_sentinel_hub, mock_repo,
        sample_surface_temp, sample_historical
    ):
        """Test fetching both surface temp and historical weather."""
        mock_sentinel_hub.get_surface_temperature.return_value = sample_surface_temp
        mock_open_meteo.get_historical_weather.return_value = sample_historical

        service = ClimateDataService()
        property_id = uuid4()

        result = await service.get_climate_data(
            property_id=property_id,
            latitude=24.7,
            longitude=46.7
        )

        assert isinstance(result, ClimateDataResult)
        assert result.surface_temp is not None
        assert result.historical_weather is not None
        assert not result.surface_temp_from_cache
        assert not result.historical_from_cache

    @pytest.mark.asyncio
    async def test_uses_cached_surface_temp(
        self, mock_open_meteo, mock_sentinel_hub, mock_repo,
        sample_surface_temp, sample_historical
    ):
        """Test cache hit for surface temperature."""
        # Setup cache hit
        cached_heat_data = MagicMock()
        cached_heat_data.value_json = {
            "latitude": 24.7,
            "longitude": 46.7,
            "surface_temp_celsius": 45.5,
            "measurement_date": "2024-07-15",
            "data_quality": "good"
        }

        mock_repo.find_recent.side_effect = [
            cached_heat_data,  # First call for surface temp - cache hit
            None  # Second call for historical - cache miss
        ]
        mock_open_meteo.get_historical_weather.return_value = sample_historical

        service = ClimateDataService()

        result = await service.get_climate_data(
            property_id=uuid4(),
            latitude=24.7,
            longitude=46.7
        )

        assert result.surface_temp_from_cache
        assert not result.historical_from_cache
        # Sentinel Hub should not be called on cache hit
        mock_sentinel_hub.get_surface_temperature.assert_not_called()

    @pytest.mark.asyncio
    async def test_graceful_degradation_on_api_failure(
        self, mock_open_meteo, mock_sentinel_hub, mock_repo, sample_historical
    ):
        """Test returns partial results when one API fails."""
        from app.core.exceptions import ClimateDataError

        mock_sentinel_hub.get_surface_temperature.side_effect = ClimateDataError("API down")
        mock_open_meteo.get_historical_weather.return_value = sample_historical

        service = ClimateDataService()

        result = await service.get_climate_data(
            property_id=uuid4(),
            latitude=24.7,
            longitude=46.7
        )

        # Should still have historical weather
        assert result.surface_temp is None
        assert result.historical_weather is not None

    @pytest.mark.asyncio
    async def test_saves_fetched_data_to_cache(
        self, mock_open_meteo, mock_sentinel_hub, mock_repo,
        sample_surface_temp, sample_historical
    ):
        """Test that fetched data is saved to cache."""
        mock_sentinel_hub.get_surface_temperature.return_value = sample_surface_temp
        mock_open_meteo.get_historical_weather.return_value = sample_historical

        service = ClimateDataService()

        await service.get_climate_data(
            property_id=uuid4(),
            latitude=24.7,
            longitude=46.7
        )

        # Should save both to cache
        assert mock_repo.save.call_count == 2

    @pytest.mark.asyncio
    async def test_skips_sentinel_when_unconfigured(
        self, mock_open_meteo, mock_sentinel_hub, mock_repo, sample_historical
    ):
        """Test gracefully handles unconfigured Sentinel Hub."""
        mock_sentinel_hub.is_configured.return_value = False
        mock_open_meteo.get_historical_weather.return_value = sample_historical

        service = ClimateDataService()

        result = await service.get_climate_data(
            property_id=uuid4(),
            latitude=24.7,
            longitude=46.7
        )

        assert result.surface_temp is None
        assert result.historical_weather is not None
        mock_sentinel_hub.get_surface_temperature.assert_not_called()


class TestClimateDataResult:
    """Tests for ClimateDataResult dataclass."""

    def test_creation_with_defaults(self):
        """Test dataclass with default values."""
        result = ClimateDataResult(property_id=uuid4())
        assert result.surface_temp is None
        assert result.historical_weather is None
        assert not result.surface_temp_from_cache
        assert not result.historical_from_cache


def test_ttl_constants():
    """Test TTL constants are set correctly."""
    assert SURFACE_TEMP_TTL_HOURS == 24
    assert HISTORICAL_WEATHER_TTL_HOURS == 168  # 7 days
