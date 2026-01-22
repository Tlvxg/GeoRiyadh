"""FastAPI dependencies for service injection."""

from typing import Annotated

from fastapi import Depends

from app.services.geocoding import (
    get_geocoding_service as _get_geocoding,
    GeocodingService,
)
from app.services.risk_assessment import (
    get_risk_assessment_service as _get_risk,
    RiskAssessmentService,
)


def get_geocoding() -> GeocodingService:
    """Dependency that provides the geocoding service singleton."""
    return _get_geocoding()


def get_risk_assessment() -> RiskAssessmentService:
    """Dependency that provides the risk assessment service singleton."""
    return _get_risk()


# Type-annotated dependencies for cleaner route signatures
GeocodingDep = Annotated[GeocodingService, Depends(get_geocoding)]
RiskAssessmentDep = Annotated[RiskAssessmentService, Depends(get_risk_assessment)]
