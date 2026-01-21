"""External API clients package."""

from app.clients.nominatim import (
    GeocodingResult,
    NominatimClient,
    get_nominatim_client,
)
from app.clients.open_meteo import (
    DailyTemperature,
    HistoricalWeatherResult,
    OpenMeteoClient,
    get_open_meteo_client,
)

__all__ = [
    "GeocodingResult",
    "NominatimClient",
    "get_nominatim_client",
    "DailyTemperature",
    "HistoricalWeatherResult",
    "OpenMeteoClient",
    "get_open_meteo_client",
]
