"""Risk assessment service for calculating and storing heat risk scores.

Orchestrates the full risk assessment workflow:
1. Fetch climate data (cached)
2. Calculate heat metrics
3. Calculate risk score
4. Store assessment
5. Return result
"""

from datetime import datetime
from uuid import UUID, uuid4
from typing import Any
import logging

from app.models.domain.assessment import RiskAssessment
from app.services.climate_data import get_climate_data_service, ClimateDataResult
from app.services.heat_metrics import get_heat_metrics_calculator, HeatMetrics
from app.services.risk_calculator import get_risk_calculator, RiskAssessmentResult
from app.repositories.risk_assessment import get_risk_assessment_repository


logger = logging.getLogger(__name__)


class RiskAssessmentService:
    """Service for calculating and storing risk assessments.

    Ties together climate data fetching, heat metrics calculation,
    and risk scoring into a single workflow.

    Example:
        service = get_risk_assessment_service()
        assessment = await service.assess_property(
            property_id=uuid4(),
            latitude=24.7136,
            longitude=46.6753
        )
    """

    def __init__(self):
        self._climate_service = get_climate_data_service()
        self._metrics_calculator = get_heat_metrics_calculator()
        self._risk_calculator = get_risk_calculator()
        self._repo = get_risk_assessment_repository()

    async def assess_property(
        self,
        property_id: UUID,
        latitude: float,
        longitude: float,
        cache_hours: int | None = 24
    ) -> RiskAssessment:
        """Calculate and store risk assessment for a property.

        Full workflow:
        1. Check for recent cached assessment (optional)
        2. Fetch climate data (with internal caching)
        3. Calculate heat metrics from historical weather
        4. Calculate risk score from metrics
        5. Store assessment in database
        6. Return result

        Args:
            property_id: Property UUID to assess
            latitude: Property latitude
            longitude: Property longitude
            cache_hours: Hours to consider cached assessment fresh.
                         None to always recalculate.

        Returns:
            RiskAssessment domain model with score and components
        """
        # Check for cached assessment
        if cache_hours is not None:
            cached = await self._repo.find_by_property(
                property_id=property_id,
                max_age_hours=cache_hours
            )
            if cached:
                logger.debug(f"Using cached assessment for property {property_id}")
                return cached

        # Fetch climate data
        climate_data = await self._climate_service.get_climate_data(
            property_id=property_id,
            latitude=latitude,
            longitude=longitude
        )

        # Calculate heat metrics from historical weather
        if climate_data.historical_weather is None:
            raise ValueError("No historical weather data available for assessment")

        heat_metrics = self._metrics_calculator.calculate(climate_data.historical_weather)

        # Calculate risk score
        risk_result = self._risk_calculator.calculate_risk(
            heat_metrics=heat_metrics,
            surface_temp=climate_data.surface_temp
        )

        # Track heat_data_ids for audit (from cache if available)
        heat_data_ids: list[UUID] = []

        # Build and save assessment
        assessment = RiskAssessment(
            id=uuid4(),  # Will be overwritten by DB
            property_id=property_id,
            heat_data_ids=heat_data_ids,
            score=risk_result.score,
            risk_level=risk_result.risk_level,
            health_impact_category=risk_result.health_impact_category,
            components=risk_result.components,
            confidence=risk_result.confidence,
            model_version=risk_result.model_version,
            calculated_at=datetime.utcnow(),
        )

        # Save to database
        saved_assessment = await self._repo.save(assessment)

        logger.info(
            f"Calculated risk assessment for property {property_id}: "
            f"score={saved_assessment.score}, level={saved_assessment.risk_level}"
        )

        return saved_assessment

    async def get_assessment(
        self,
        assessment_id: UUID
    ) -> RiskAssessment | None:
        """Get an assessment by its ID.

        Args:
            assessment_id: Assessment UUID

        Returns:
            RiskAssessment or None if not found
        """
        return await self._repo.find_by_id(assessment_id)

    async def get_property_assessments(
        self,
        property_id: UUID,
        limit: int = 10
    ) -> list[RiskAssessment]:
        """Get recent assessments for a property.

        Args:
            property_id: Property UUID
            limit: Maximum number of results

        Returns:
            List of RiskAssessments, newest first
        """
        return await self._repo.list_by_property(property_id, limit)

    def calculate_risk_only(
        self,
        heat_metrics: HeatMetrics,
        surface_temp: Any | None = None
    ) -> RiskAssessmentResult:
        """Calculate risk without storing to database.

        Useful for testing or preview calculations.

        Args:
            heat_metrics: Pre-calculated heat metrics
            surface_temp: Optional surface temperature result

        Returns:
            RiskAssessmentResult (not stored)
        """
        return self._risk_calculator.calculate_risk(
            heat_metrics=heat_metrics,
            surface_temp=surface_temp
        )


# Module-level singleton
_service: RiskAssessmentService | None = None


def get_risk_assessment_service() -> RiskAssessmentService:
    """Get the singleton RiskAssessmentService."""
    global _service
    if _service is None:
        _service = RiskAssessmentService()
    return _service
