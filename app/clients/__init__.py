"""External API clients package."""

from app.clients.nominatim import (
    GeocodingResult,
    NominatimClient,
    get_nominatim_client,
)
from app.clients.google_maps import (
    GoogleMapsClient,
    get_google_maps_client,
)
from app.clients.open_meteo import (
    DailyTemperature,
    HistoricalWeatherResult,
    OpenMeteoClient,
    get_open_meteo_client,
)
from app.clients.sentinel_hub import (
    SurfaceTemperatureResult,
    SentinelHubClient,
    get_sentinel_hub_client,
)

__all__ = [
    "GeocodingResult",
    "NominatimClient",
    "get_nominatim_client",
    "GoogleMapsClient",
    "get_google_maps_client",
    "DailyTemperature",
    "HistoricalWeatherResult",
    "OpenMeteoClient",
    "get_open_meteo_client",
    "SurfaceTemperatureResult",
    "SentinelHubClient",
    "get_sentinel_hub_client",
]
