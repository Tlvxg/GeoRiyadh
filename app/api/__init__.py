"""API package for FastAPI routes and dependencies."""

from app.api.dependencies import (
    GeocodingDep,
    RiskAssessmentDep,
    get_geocoding,
    get_risk_assessment,
)

__all__ = [
    "GeocodingDep",
    "RiskAssessmentDep",
    "get_geocoding",
    "get_risk_assessment",
]
