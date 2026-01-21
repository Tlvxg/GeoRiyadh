"""RiskAssessment domain model for calculated heat risk scores."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass
class RiskAssessment:
    """Represents a calculated heat risk assessment for a property."""

    id: UUID
    property_id: UUID
    heat_data_ids: list[UUID]
    score: int  # 0-100
    risk_level: str  # 'low', 'moderate', 'high', 'very_high', 'extreme'
    health_impact_category: str  # 'Low', 'Moderate', 'High', 'Very High', 'Extreme'
    components: dict[str, Any]
    confidence: float  # 0.0-1.0
    model_version: str
    calculated_at: datetime | None = None
