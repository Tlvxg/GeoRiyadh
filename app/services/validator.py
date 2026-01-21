"""Coordinate validation for Riyadh bounding box."""

from dataclasses import dataclass

from app.core.config import settings
from app.core.exceptions import OutOfBoundsError


@dataclass
class RiyadhBounds:
    """Riyadh metropolitan area bounding box."""

    lat_min: float = 24.5
    lat_max: float = 25.0
    lon_min: float = 46.5
    lon_max: float = 47.0

    def contains(self, latitude: float, longitude: float) -> bool:
        """Check if coordinates are within Riyadh bounds.

        Args:
            latitude: Latitude to check
            longitude: Longitude to check

        Returns:
            True if within bounds
        """
        return (
            self.lat_min <= latitude <= self.lat_max and
            self.lon_min <= longitude <= self.lon_max
        )

    def distance_from_bounds(self, latitude: float, longitude: float) -> float:
        """Calculate how far outside bounds a point is.

        Args:
            latitude: Latitude
            longitude: Longitude

        Returns:
            Distance in degrees (0 if inside bounds)
        """
        lat_dist = max(0, self.lat_min - latitude, latitude - self.lat_max)
        lon_dist = max(0, self.lon_min - longitude, longitude - self.lon_max)
        return (lat_dist ** 2 + lon_dist ** 2) ** 0.5


# Use settings for bounds (allows override via env)
RIYADH_BOUNDS = RiyadhBounds(
    lat_min=settings.riyadh_lat_min,
    lat_max=settings.riyadh_lat_max,
    lon_min=settings.riyadh_lon_min,
    lon_max=settings.riyadh_lon_max,
)


def validate_riyadh_coordinates(latitude: float, longitude: float) -> None:
    """Validate that coordinates are within Riyadh.

    Args:
        latitude: Latitude to validate
        longitude: Longitude to validate

    Raises:
        OutOfBoundsError: If coordinates outside Riyadh
    """
    if not RIYADH_BOUNDS.contains(latitude, longitude):
        raise OutOfBoundsError(
            f"Coordinates ({latitude}, {longitude}) are outside Riyadh bounds. "
            f"Expected lat: {RIYADH_BOUNDS.lat_min}-{RIYADH_BOUNDS.lat_max}, "
            f"lon: {RIYADH_BOUNDS.lon_min}-{RIYADH_BOUNDS.lon_max}"
        )


def is_within_riyadh(latitude: float, longitude: float) -> bool:
    """Check if coordinates are within Riyadh (non-raising).

    Args:
        latitude: Latitude
        longitude: Longitude

    Returns:
        True if within Riyadh bounds
    """
    return RIYADH_BOUNDS.contains(latitude, longitude)
