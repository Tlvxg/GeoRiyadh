"""Pydantic response schemas for API endpoints."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class Coordinates(BaseModel):
    """Geographic coordinates."""

    latitude: float
    longitude: float


class ThresholdCount(BaseModel):
    """Count of days exceeding a temperature threshold."""

    threshold_celsius: int
    days_count: int


class RiskComponents(BaseModel):
    """Breakdown of risk score components."""

    extreme_heat_days: list[ThresholdCount]
    temperature_trend_per_decade: float
    heat_wave_count: int
    surface_temperature_celsius: float | None = None


class AssessResponse(BaseModel):
    """Response schema for POST /assess endpoint."""

    property_id: UUID
    address: str
    coordinates: Coordinates

    # Risk assessment
    heat_risk_score: int = Field(..., ge=0, le=100)
    risk_level: str
    health_impact_category: str
    confidence: float = Field(..., ge=0.0, le=1.0)

    # Components
    components: RiskComponents

    # Metadata
    assessed_at: datetime
    model_version: str
    data_sources: list[str]


class HealthResponse(BaseModel):
    """Response schema for GET /health endpoint."""

    status: str
    version: str
    database: str = "connected"


class ErrorResponse(BaseModel):
    """Standard error response schema."""

    error: str
    message: str
    details: dict | None = None
