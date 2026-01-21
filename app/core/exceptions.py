"""Custom exception hierarchy for SCRI API."""


class SCRIException(Exception):
    """Base exception for all SCRI errors."""

    pass


class ExternalAPIError(SCRIException):
    """External API failure."""

    pass


class GeocodingError(ExternalAPIError):
    """Geocoding service failed."""

    pass


class ClimateDataError(ExternalAPIError):
    """Climate data service failed."""

    pass


class DataError(SCRIException):
    """Data-related errors."""

    pass


class AddressNotFoundError(DataError):
    """Address could not be geocoded."""

    pass


class OutOfBoundsError(DataError):
    """Coordinates outside Riyadh bounding box."""

    pass


class DatabaseError(SCRIException):
    """Database operation failed."""

    pass
