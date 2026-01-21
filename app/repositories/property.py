"""Repository for property CRUD operations with geocoding cache."""

from uuid import UUID
from datetime import datetime

from app.db.client import get_supabase_client
from app.models.domain import Property
from app.core.exceptions import DatabaseError


class PropertyRepository:
    """Repository for property database operations.

    Properties table serves dual purpose:
    1. Store assessed properties
    2. Cache geocoding results (address -> coordinates)
    """

    def __init__(self):
        self._client = get_supabase_client()

    async def find_by_normalized_address(self, address_normalized: str) -> Property | None:
        """Find property by normalized address (cache lookup).

        Args:
            address_normalized: Normalized address string

        Returns:
            Property if found, None otherwise
        """
        try:
            response = self._client.table("properties").select("*").eq(
                "address_normalized", address_normalized
            ).limit(1).execute()

            if not response.data:
                return None

            row = response.data[0]
            return self._row_to_property(row)

        except Exception as e:
            raise DatabaseError(f"Failed to query properties: {e}")

    async def find_by_coordinates(
        self,
        latitude: float,
        longitude: float,
        tolerance: float = 0.0001
    ) -> Property | None:
        """Find property by coordinates within tolerance.

        Args:
            latitude: Latitude to search
            longitude: Longitude to search
            tolerance: Coordinate tolerance (default ~10m)

        Returns:
            Property if found within tolerance, None otherwise
        """
        try:
            # PostGIS query for nearby point
            response = self._client.rpc(
                "find_property_by_coords",
                {
                    "lat": latitude,
                    "lon": longitude,
                    "tolerance": tolerance
                }
            ).execute()

            if not response.data:
                return None

            return self._row_to_property(response.data[0])

        except Exception:
            # Fallback if RPC not available - simple bounds query
            try:
                response = self._client.table("properties").select("*").gte(
                    "latitude", latitude - tolerance
                ).lte(
                    "latitude", latitude + tolerance
                ).gte(
                    "longitude", longitude - tolerance
                ).lte(
                    "longitude", longitude + tolerance
                ).limit(1).execute()

                if not response.data:
                    return None

                return self._row_to_property(response.data[0])
            except Exception as e2:
                raise DatabaseError(f"Failed to query by coordinates: {e2}")

    async def create(self, prop: Property) -> Property:
        """Create a new property record.

        Args:
            prop: Property to create

        Returns:
            Created property with ID
        """
        try:
            data = {
                "address": prop.address,
                "address_normalized": prop.address_normalized,
                "latitude": prop.latitude,
                "longitude": prop.longitude,
                "city": prop.city,
                "country": prop.country,
            }

            response = self._client.table("properties").insert(data).execute()

            if not response.data:
                raise DatabaseError("Insert returned no data")

            return self._row_to_property(response.data[0])

        except Exception as e:
            raise DatabaseError(f"Failed to create property: {e}")

    async def get_by_id(self, property_id: UUID) -> Property | None:
        """Get property by ID.

        Args:
            property_id: Property UUID

        Returns:
            Property if found, None otherwise
        """
        try:
            response = self._client.table("properties").select("*").eq(
                "id", str(property_id)
            ).limit(1).execute()

            if not response.data:
                return None

            return self._row_to_property(response.data[0])

        except Exception as e:
            raise DatabaseError(f"Failed to get property: {e}")

    def _row_to_property(self, row: dict) -> Property:
        """Convert database row to Property domain model."""
        return Property(
            id=UUID(row["id"]),
            address=row["address"],
            address_normalized=row["address_normalized"],
            latitude=row["latitude"],
            longitude=row["longitude"],
            city=row.get("city", "Riyadh"),
            country=row.get("country", "Saudi Arabia"),
            created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else None,
            updated_at=datetime.fromisoformat(row["updated_at"]) if row.get("updated_at") else None,
        )


# Module-level singleton
_repo: PropertyRepository | None = None


def get_property_repository() -> PropertyRepository:
    """Get the singleton property repository."""
    global _repo
    if _repo is None:
        _repo = PropertyRepository()
    return _repo
