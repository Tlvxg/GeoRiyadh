"""HeatData domain model for climate data from external sources."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID


@dataclass
class HeatData:
    """Represents climate data fetched from external APIs."""

    id: UUID
    property_id: UUID
    source: str  # 'sentinel_hub', 'open_meteo'
    data_type: str  # 'surface_temp', 'historical_weather'
    value_json: dict[str, Any]
    period_start: date | None = None
    period_end: date | None = None
    fetched_at: datetime | None = None
