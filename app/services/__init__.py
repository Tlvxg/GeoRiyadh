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
from app.services.heat_metrics import (
    HeatMetricsCalculator,
    HeatMetrics,
    ExtremeHeatDays,
    HeatWave,
    TemperatureTrend,
    get_heat_metrics_calculator,
)
from app.services.risk_calculator import (
    RiskCalculator,
    RiskAssessmentResult,
    get_risk_calculator,
    WEIGHTS,
    BENCHMARKS,
    HEALTH_CATEGORIES,
    MODEL_VERSION,
)
from app.services.risk_assessment import (
    RiskAssessmentService,
    get_risk_assessment_service,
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
    # Heat metrics
    "HeatMetricsCalculator",
    "HeatMetrics",
    "ExtremeHeatDays",
    "HeatWave",
    "TemperatureTrend",
    "get_heat_metrics_calculator",
    # Risk calculator
    "RiskCalculator",
    "RiskAssessmentResult",
    "get_risk_calculator",
    "WEIGHTS",
    "BENCHMARKS",
    "HEALTH_CATEGORIES",
    "MODEL_VERSION",
    # Risk assessment service
    "RiskAssessmentService",
    "get_risk_assessment_service",
]
