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


class RateLimitError(ExternalAPIError):
    """Hit API rate limit."""

    def __init__(self, message: str, retry_after: int = 60):
        super().__init__(message)
        self.retry_after = retry_after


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
