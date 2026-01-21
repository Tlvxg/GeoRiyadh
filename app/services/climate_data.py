"""Climate data service with caching."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID
from typing import Any
import logging

from app.clients.open_meteo import (
    get_open_meteo_client,
    HistoricalWeatherResult,
    DailyTemperature,
)
from app.clients.sentinel_hub import (
    get_sentinel_hub_client,
    SurfaceTemperatureResult,
)
from app.repositories.heat_data import get_heat_data_repository
from app.core.exceptions import ClimateDataError


logger = logging.getLogger(__name__)


# Cache TTLs in hours
SURFACE_TEMP_TTL_HOURS = 24
HISTORICAL_WEATHER_TTL_HOURS = 168  # 7 days


@dataclass
class ClimateDataResult:
    """Combined climate data for a location.

    Contains both surface temperature and historical weather data.
    Either field may be None if data unavailable.
    """

    property_id: UUID
    surface_temp: SurfaceTemperatureResult | None = None
    historical_weather: HistoricalWeatherResult | None = None
    surface_temp_from_cache: bool = False
    historical_from_cache: bool = False


class ClimateDataService:
    """Service for fetching and caching climate data.

    Implements cache-through pattern:
    1. Check database for fresh cached data
    2. On miss, fetch from external API
    3. Store result in database
    4. Return data

    TTLs:
    - Surface temperature: 24 hours
    - Historical weather: 7 days
    """

    def __init__(self):
        self._open_meteo = get_open_meteo_client()
        self._sentinel_hub = get_sentinel_hub_client()
        self._repo = get_heat_data_repository()

    async def get_climate_data(
        self,
        property_id: UUID,
        latitude: float,
        longitude: float,
        historical_years: int = 40
    ) -> ClimateDataResult:
        """Get all climate data for a property location.

        Fetches both surface temperature and historical weather,
        using cached data when available.

        Args:
            property_id: Property UUID for cache association
            latitude: Location latitude
            longitude: Location longitude
            historical_years: Years of historical data (default 40)

        Returns:
            ClimateDataResult with available data
        """
        result = ClimateDataResult(property_id=property_id)

        # Fetch surface temperature (with caching)
        try:
            surface_temp, from_cache = await self._get_surface_temp(
                property_id, latitude, longitude
            )
            result.surface_temp = surface_temp
            result.surface_temp_from_cache = from_cache
        except ClimateDataError as e:
            logger.warning(f"Surface temp unavailable: {e}")

        # Fetch historical weather (with caching)
        try:
            historical, from_cache = await self._get_historical_weather(
                property_id, latitude, longitude, historical_years
            )
            result.historical_weather = historical
            result.historical_from_cache = from_cache
        except ClimateDataError as e:
            logger.warning(f"Historical weather unavailable: {e}")

        return result

    async def _get_surface_temp(
        self,
        property_id: UUID,
        latitude: float,
        longitude: float
    ) -> tuple[SurfaceTemperatureResult | None, bool]:
        """Get surface temperature with caching.

        Returns:
            Tuple of (result, from_cache)
        """
        # Check cache first
        cached = await self._repo.find_recent(
            property_id=property_id,
            source="sentinel_hub",
            data_type="surface_temp",
            max_age_hours=SURFACE_TEMP_TTL_HOURS
        )

        if cached:
            logger.debug(f"Surface temp cache hit for property {property_id}")
            return self._heat_data_to_surface_temp(cached), True

        # Cache miss - fetch from API
        if not self._sentinel_hub.is_configured():
            logger.info("Sentinel Hub not configured, skipping surface temp")
            return None, False

        result = await self._sentinel_hub.get_surface_temperature(
            latitude=latitude,
            longitude=longitude
        )

        if result:
            # Store in cache
            await self._repo.save(
                property_id=property_id,
                source="sentinel_hub",
                data_type="surface_temp",
                value_json=self._surface_temp_to_json(result),
                period_start=datetime.combine(result.measurement_date, datetime.min.time()),
                period_end=datetime.combine(result.measurement_date, datetime.max.time())
            )

        return result, False

    async def _get_historical_weather(
        self,
        property_id: UUID,
        latitude: float,
        longitude: float,
        years: int
    ) -> tuple[HistoricalWeatherResult | None, bool]:
        """Get historical weather with caching.

        Returns:
            Tuple of (result, from_cache)
        """
        # Check cache first
        cached = await self._repo.find_recent(
            property_id=property_id,
            source="open_meteo",
            data_type="historical_weather",
            max_age_hours=HISTORICAL_WEATHER_TTL_HOURS
        )

        if cached:
            logger.debug(f"Historical weather cache hit for property {property_id}")
            return self._heat_data_to_historical(cached), True

        # Cache miss - fetch from API
        end_date = date.today() - timedelta(days=5)  # ERA5 has 5-day delay
        start_date = date(end_date.year - years, end_date.month, end_date.day)

        result = await self._open_meteo.get_historical_weather(
            latitude=latitude,
            longitude=longitude,
            start_date=start_date,
            end_date=end_date
        )

        if result:
            # Store in cache
            await self._repo.save(
                property_id=property_id,
                source="open_meteo",
                data_type="historical_weather",
                value_json=self._historical_to_json(result),
                period_start=datetime.combine(result.start_date, datetime.min.time()),
                period_end=datetime.combine(result.end_date, datetime.max.time())
            )

        return result, False

    def _surface_temp_to_json(self, result: SurfaceTemperatureResult) -> dict[str, Any]:
        """Convert SurfaceTemperatureResult to JSON for storage."""
        return {
            "latitude": result.latitude,
            "longitude": result.longitude,
            "surface_temp_celsius": result.surface_temp_celsius,
            "measurement_date": result.measurement_date.isoformat(),
            "cloud_coverage": result.cloud_coverage,
            "data_quality": result.data_quality
        }

    def _heat_data_to_surface_temp(self, data: Any) -> SurfaceTemperatureResult:
        """Convert cached HeatData to SurfaceTemperatureResult."""
        json_data = data.value_json
        return SurfaceTemperatureResult(
            latitude=json_data["latitude"],
            longitude=json_data["longitude"],
            surface_temp_celsius=json_data["surface_temp_celsius"],
            measurement_date=date.fromisoformat(json_data["measurement_date"]),
            cloud_coverage=json_data.get("cloud_coverage"),
            data_quality=json_data.get("data_quality", "unknown")
        )

    def _historical_to_json(self, result: HistoricalWeatherResult) -> dict[str, Any]:
        """Convert HistoricalWeatherResult to JSON for storage."""
        return {
            "latitude": result.latitude,
            "longitude": result.longitude,
            "timezone": result.timezone,
            "start_date": result.start_date.isoformat(),
            "end_date": result.end_date.isoformat(),
            "daily_temperatures": [
                {
                    "date": dt.date.isoformat(),
                    "temp_max_celsius": dt.temp_max_celsius,
                    "temp_min_celsius": dt.temp_min_celsius
                }
                for dt in result.daily_temperatures
            ]
        }

    def _heat_data_to_historical(self, data: Any) -> HistoricalWeatherResult:
        """Convert cached HeatData to HistoricalWeatherResult."""
        json_data = data.value_json
        daily_temps = [
            DailyTemperature(
                date=date.fromisoformat(dt["date"]),
                temp_max_celsius=dt["temp_max_celsius"],
                temp_min_celsius=dt["temp_min_celsius"]
            )
            for dt in json_data.get("daily_temperatures", [])
        ]

        return HistoricalWeatherResult(
            latitude=json_data["latitude"],
            longitude=json_data["longitude"],
            timezone=json_data.get("timezone", ""),
            start_date=date.fromisoformat(json_data["start_date"]),
            end_date=date.fromisoformat(json_data["end_date"]),
            daily_temperatures=daily_temps
        )


# Module-level singleton
_service: ClimateDataService | None = None


def get_climate_data_service() -> ClimateDataService:
    """Get the singleton ClimateDataService."""
    global _service
    if _service is None:
        _service = ClimateDataService()
    return _service
