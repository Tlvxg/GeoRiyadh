"""Service layer for business logic."""

from app.services.normalizer import normalize_address
from app.services.validator import (
    RiyadhBounds,
    is_within_riyadh,
    validate_riyadh_coordinates,
)
from app.services.geocoding import (
    GeocodingService,
    GeocodeResponse,
    get_geocoding_service,
)
from app.services.climate_data import (
    ClimateDataService,
    ClimateDataResult,
    get_climate_data_service,
    SURFACE_TEMP_TTL_HOURS,
    HISTORICAL_WEATHER_TTL_HOURS,
)

__all__ = [
    "normalize_address",
    "RiyadhBounds",
    "is_within_riyadh",
    "validate_riyadh_coordinates",
    "GeocodingService",
    "GeocodeResponse",
    "get_geocoding_service",
    "ClimateDataService",
    "ClimateDataResult",
    "get_climate_data_service",
    "SURFACE_TEMP_TTL_HOURS",
    "HISTORICAL_WEATHER_TTL_HOURS",
]
