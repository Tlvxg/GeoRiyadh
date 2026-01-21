"""Repository for heat_data table operations."""

from datetime import datetime, timedelta
from uuid import UUID
from typing import Any

from app.db.client import get_supabase_client
from app.models.domain.heat_data import HeatData
from app.core.exceptions import DatabaseError


class HeatDataRepository:
    """Repository for climate data storage and retrieval.

    Manages heat_data table with caching TTL support.
    """

    TABLE_NAME = "heat_data"

    def __init__(self):
        self._client = get_supabase_client()

    async def find_recent(
        self,
        property_id: UUID,
        source: str,
        data_type: str,
        max_age_hours: int
    ) -> HeatData | None:
        """Find recent cached data within TTL.

        Args:
            property_id: Property UUID
            source: Data source ('sentinel_hub', 'open_meteo')
            data_type: Type of data ('surface_temp', 'historical_weather')
            max_age_hours: Maximum age in hours (TTL)

        Returns:
            HeatData if found and fresh, None otherwise
        """
        try:
            cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)

            response = self._client.table(self.TABLE_NAME).select("*").eq(
                "property_id", str(property_id)
            ).eq(
                "source", source
            ).eq(
                "data_type", data_type
            ).gte(
                "fetched_at", cutoff.isoformat()
            ).order(
                "fetched_at", desc=True
            ).limit(1).execute()

            if not response.data:
                return None

            row = response.data[0]
            return self._row_to_model(row)

        except Exception as e:
            raise DatabaseError(f"Failed to query heat_data: {e}")

    async def save(
        self,
        property_id: UUID,
        source: str,
        data_type: str,
        value_json: dict[str, Any],
        period_start: datetime | None = None,
        period_end: datetime | None = None
    ) -> HeatData:
        """Save climate data to database.

        Args:
            property_id: Property UUID
            source: Data source identifier
            data_type: Type of climate data
            value_json: Raw data as JSON
            period_start: Start of data period
            period_end: End of data period

        Returns:
            Saved HeatData with generated ID
        """
        try:
            data = {
                "property_id": str(property_id),
                "source": source,
                "data_type": data_type,
                "value_json": value_json,
                "fetched_at": datetime.utcnow().isoformat()
            }

            if period_start:
                data["period_start"] = period_start.isoformat()[:10]  # date only
            if period_end:
                data["period_end"] = period_end.isoformat()[:10]

            response = self._client.table(self.TABLE_NAME).insert(data).execute()

            if not response.data:
                raise DatabaseError("Insert returned no data")

            return self._row_to_model(response.data[0])

        except Exception as e:
            if isinstance(e, DatabaseError):
                raise
            raise DatabaseError(f"Failed to save heat_data: {e}")

    async def find_by_property(
        self,
        property_id: UUID,
        source: str | None = None,
        data_type: str | None = None
    ) -> list[HeatData]:
        """Find all heat data for a property.

        Args:
            property_id: Property UUID
            source: Optional source filter
            data_type: Optional type filter

        Returns:
            List of HeatData records
        """
        try:
            query = self._client.table(self.TABLE_NAME).select("*").eq(
                "property_id", str(property_id)
            )

            if source:
                query = query.eq("source", source)
            if data_type:
                query = query.eq("data_type", data_type)

            response = query.order("fetched_at", desc=True).execute()

            return [self._row_to_model(row) for row in response.data]

        except Exception as e:
            raise DatabaseError(f"Failed to query heat_data: {e}")

    def _row_to_model(self, row: dict) -> HeatData:
        """Convert database row to domain model."""
        from datetime import date as date_type

        return HeatData(
            id=UUID(row["id"]),
            property_id=UUID(row["property_id"]),
            source=row["source"],
            data_type=row["data_type"],
            value_json=row["value_json"],
            period_start=date_type.fromisoformat(row["period_start"]) if row.get("period_start") else None,
            period_end=date_type.fromisoformat(row["period_end"]) if row.get("period_end") else None,
            fetched_at=datetime.fromisoformat(row["fetched_at"].replace("Z", "+00:00")) if row.get("fetched_at") else None
        )


# Module-level singleton
_repository: HeatDataRepository | None = None


def get_heat_data_repository() -> HeatDataRepository:
    """Get the singleton HeatDataRepository."""
    global _repository
    if _repository is None:
        _repository = HeatDataRepository()
    return _repository
