"""FastAPI routes for the Heat Risk Score API."""

import logging
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.api.dependencies import GeocodingDep, RiskAssessmentDep
from app.db.client import get_supabase_client
from app.models.schemas.requests import AssessRequest
from app.models.schemas.responses import (
    AssessResponse,
    Coordinates,
    ErrorResponse,
    HealthResponse,
    RiskComponents,
    ThresholdCount,
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["assessment"])


@router.post("/assess", response_model=AssessResponse)
async def assess_property(
    request: AssessRequest,
    geocoding_service: GeocodingDep,
    risk_service: RiskAssessmentDep,
) -> AssessResponse:
    """Calculate heat risk assessment for a property address.

    Args:
        request: Assessment request containing address
        geocoding_service: Injected geocoding service
        risk_service: Injected risk assessment service

    Returns:
        AssessResponse with risk score and components

    Raises:
        400: Invalid address, address not found, or outside Riyadh
        422: Validation error (missing/invalid fields)
        429: Rate limit exceeded
        502: External service failure
        503: Database unavailable
        500: Unexpected error
    """
    # Step 1: Geocode the address
    geocode_result = await geocoding_service.geocode(request.address)

    # Step 2: Parse property_id
    property_id = UUID(geocode_result.property_id)

    # Step 3: Calculate risk assessment
    assessment = await risk_service.assess_property(
        property_id=property_id,
        latitude=geocode_result.latitude,
        longitude=geocode_result.longitude,
    )

    # Step 4: Build response
    # Extract extreme heat days from components
    components = assessment.components
    extreme_heat_days = []
    if "extreme_heat_days" in components:
        for threshold, count in components["extreme_heat_days"].items():
            # Parse threshold like "40C" or "45C"
            threshold_val = int(threshold.rstrip("C"))
            extreme_heat_days.append(
                ThresholdCount(threshold_celsius=threshold_val, days_count=count)
            )

    # Determine data sources from components
    data_sources = ["open_meteo"]
    if components.get("surface_temp_celsius") is not None:
        data_sources.append("sentinel_hub")

    return AssessResponse(
        property_id=assessment.property_id,
        address=request.address,
        coordinates=Coordinates(
            latitude=geocode_result.latitude,
            longitude=geocode_result.longitude,
        ),
        heat_risk_score=assessment.score,
        risk_level=assessment.risk_level,
        health_impact_category=assessment.health_impact_category,
        confidence=assessment.confidence,
        components=RiskComponents(
            extreme_heat_days=extreme_heat_days,
            temperature_trend_per_decade=components.get("trend_per_decade", 0.0),
            heat_wave_count=components.get("heat_wave_count", 0),
            surface_temperature_celsius=components.get("surface_temp_celsius"),
        ),
        assessed_at=assessment.calculated_at,
        model_version=assessment.model_version,
        data_sources=data_sources,
    )


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse | JSONResponse:
    """Check API health status including database connectivity.

    Returns:
        HealthResponse with status and database connectivity

    Raises:
        503: Database unreachable
    """
    try:
        # Test database connectivity with a simple query
        client = get_supabase_client()
        # Execute a lightweight query to verify connection
        client.table("properties").select("id").limit(1).execute()
        db_status = "connected"
    except Exception as e:
        logger.warning(f"Database health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content=ErrorResponse(
                error="database_unavailable",
                message="Database connection failed",
            ).model_dump(),
        )

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        database=db_status,
    )
