"""API package for FastAPI routes, dependencies, and middleware."""

from app.api.dependencies import (
    GeocodingDep,
    RiskAssessmentDep,
    get_geocoding,
    get_risk_assessment,
)
from app.api.middleware import RateLimitMiddleware
from app.api.routes import router

__all__ = [
    "GeocodingDep",
    "RateLimitMiddleware",
    "RiskAssessmentDep",
    "get_geocoding",
    "get_risk_assessment",
    "router",
]
