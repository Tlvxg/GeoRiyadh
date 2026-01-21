"""Property domain model for geocoded property information."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Property:
    """Represents a geocoded property in Riyadh."""

    id: UUID
    address: str
    address_normalized: str
    latitude: float
    longitude: float
    city: str = "Riyadh"
    country: str = "Saudi Arabia"
    created_at: datetime | None = None
    updated_at: datetime | None = None
