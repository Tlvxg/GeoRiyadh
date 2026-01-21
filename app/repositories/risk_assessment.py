"""Repository for risk_assessments table operations."""

from datetime import datetime, timedelta
from uuid import UUID
from typing import Any

from app.db.client import get_supabase_client
from app.models.domain.assessment import RiskAssessment
from app.core.exceptions import DatabaseError


class RiskAssessmentRepository:
    """Repository for risk assessment storage and retrieval.

    Manages risk_assessments table with caching support.
    """

    TABLE_NAME = "risk_assessments"

    def __init__(self):
        self._client = get_supabase_client()

    async def save(self, assessment: RiskAssessment) -> RiskAssessment:
        """Save a risk assessment to the database.

        Args:
            assessment: RiskAssessment to save

        Returns:
            Saved RiskAssessment with generated ID and timestamp
        """
        try:
            data = {
                "property_id": str(assessment.property_id),
                "heat_data_ids": [str(hd_id) for hd_id in assessment.heat_data_ids],
                "score": assessment.score,
                "risk_level": assessment.risk_level,
                "health_impact_category": assessment.health_impact_category,
                "components": assessment.components,
                "confidence": assessment.confidence,
                "model_version": assessment.model_version,
                "calculated_at": datetime.utcnow().isoformat(),
            }

            response = self._client.table(self.TABLE_NAME).insert(data).execute()

            if not response.data:
                raise DatabaseError("Insert returned no data")

            return self._row_to_model(response.data[0])

        except Exception as e:
            if isinstance(e, DatabaseError):
                raise
            raise DatabaseError(f"Failed to save risk assessment: {e}")

    async def find_by_property(
        self,
        property_id: UUID,
        max_age_hours: int | None = None
    ) -> RiskAssessment | None:
        """Find most recent assessment for a property.

        Args:
            property_id: Property UUID
            max_age_hours: Optional max age in hours (for cache check)

        Returns:
            Most recent RiskAssessment or None if not found/expired
        """
        try:
            query = self._client.table(self.TABLE_NAME).select("*").eq(
                "property_id", str(property_id)
            )

            if max_age_hours is not None:
                cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)
                query = query.gte("calculated_at", cutoff.isoformat())

            response = query.order(
                "calculated_at", desc=True
            ).limit(1).execute()

            if not response.data:
                return None

            return self._row_to_model(response.data[0])

        except Exception as e:
            raise DatabaseError(f"Failed to query risk_assessments: {e}")

    async def find_by_id(self, assessment_id: UUID) -> RiskAssessment | None:
        """Find assessment by its ID.

        Args:
            assessment_id: Assessment UUID

        Returns:
            RiskAssessment or None if not found
        """
        try:
            response = self._client.table(self.TABLE_NAME).select("*").eq(
                "id", str(assessment_id)
            ).limit(1).execute()

            if not response.data:
                return None

            return self._row_to_model(response.data[0])

        except Exception as e:
            raise DatabaseError(f"Failed to query risk_assessments: {e}")

    async def list_by_property(
        self,
        property_id: UUID,
        limit: int = 10
    ) -> list[RiskAssessment]:
        """List recent assessments for a property.

        Args:
            property_id: Property UUID
            limit: Maximum number of results

        Returns:
            List of RiskAssessments, newest first
        """
        try:
            response = self._client.table(self.TABLE_NAME).select("*").eq(
                "property_id", str(property_id)
            ).order(
                "calculated_at", desc=True
            ).limit(limit).execute()

            return [self._row_to_model(row) for row in response.data]

        except Exception as e:
            raise DatabaseError(f"Failed to query risk_assessments: {e}")

    def _row_to_model(self, row: dict) -> RiskAssessment:
        """Convert database row to domain model."""
        return RiskAssessment(
            id=UUID(row["id"]),
            property_id=UUID(row["property_id"]),
            heat_data_ids=[UUID(hd_id) for hd_id in row.get("heat_data_ids", [])],
            score=row["score"],
            risk_level=row["risk_level"],
            health_impact_category=row["health_impact_category"],
            components=row.get("components", {}),
            confidence=row["confidence"],
            model_version=row["model_version"],
            calculated_at=datetime.fromisoformat(
                row["calculated_at"].replace("Z", "+00:00")
            ) if row.get("calculated_at") else None
        )


# Module-level singleton
_repository: RiskAssessmentRepository | None = None


def get_risk_assessment_repository() -> RiskAssessmentRepository:
    """Get the singleton RiskAssessmentRepository."""
    global _repository
    if _repository is None:
        _repository = RiskAssessmentRepository()
    return _repository
