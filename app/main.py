"""FastAPI application entry point with exception handlers."""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.middleware import RateLimitMiddleware
from app.api.routes import router
from app.core.config import settings
from app.core.exceptions import (
    AddressNotFoundError,
    ClimateDataError,
    DatabaseError,
    GeocodingError,
    OutOfBoundsError,
    RateLimitError,
)
from app.models.schemas.responses import ErrorResponse


logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    description="Heat Risk Score API for Riyadh properties",
    version="1.0.0",
)

# CORS middleware (outermost)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware (after CORS, before routes)
app.add_middleware(
    RateLimitMiddleware,
    requests_per_minute=60,  # 1 request per second average
    exempt_paths=["/health", "/docs", "/openapi.json", "/redoc"],
)

# Include API router
app.include_router(router)


# Exception handlers at app level for domain exceptions
@app.exception_handler(AddressNotFoundError)
async def address_not_found_handler(
    request: Request, exc: AddressNotFoundError
) -> JSONResponse:
    """Handle address not found errors."""
    return JSONResponse(
        status_code=400,
        content=ErrorResponse(
            error="address_not_found",
            message=str(exc),
        ).model_dump(),
    )


@app.exception_handler(OutOfBoundsError)
async def out_of_bounds_handler(
    request: Request, exc: OutOfBoundsError
) -> JSONResponse:
    """Handle coordinates outside Riyadh bounds."""
    return JSONResponse(
        status_code=400,
        content=ErrorResponse(
            error="out_of_bounds",
            message=str(exc),
        ).model_dump(),
    )


@app.exception_handler(GeocodingError)
async def geocoding_error_handler(
    request: Request, exc: GeocodingError
) -> JSONResponse:
    """Handle geocoding service failures."""
    return JSONResponse(
        status_code=502,
        content=ErrorResponse(
            error="geocoding_error",
            message="Geocoding service temporarily unavailable",
        ).model_dump(),
    )


@app.exception_handler(ClimateDataError)
async def climate_data_error_handler(
    request: Request, exc: ClimateDataError
) -> JSONResponse:
    """Handle climate data service failures."""
    return JSONResponse(
        status_code=502,
        content=ErrorResponse(
            error="climate_data_error",
            message="Climate data service temporarily unavailable",
        ).model_dump(),
    )


@app.exception_handler(RateLimitError)
async def rate_limit_handler(
    request: Request, exc: RateLimitError
) -> JSONResponse:
    """Handle rate limit exceeded errors."""
    return JSONResponse(
        status_code=429,
        content=ErrorResponse(
            error="rate_limit_exceeded",
            message=str(exc),
        ).model_dump(),
        headers={"Retry-After": str(exc.retry_after)},
    )


@app.exception_handler(DatabaseError)
async def database_error_handler(
    request: Request, exc: DatabaseError
) -> JSONResponse:
    """Handle database errors."""
    return JSONResponse(
        status_code=503,
        content=ErrorResponse(
            error="database_error",
            message="Database service temporarily unavailable",
        ).model_dump(),
    )


@app.exception_handler(ValueError)
async def value_error_handler(
    request: Request, exc: ValueError
) -> JSONResponse:
    """Handle value errors as bad requests."""
    return JSONResponse(
        status_code=400,
        content=ErrorResponse(
            error="invalid_input",
            message=str(exc),
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def generic_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Handle all other unhandled exceptions."""
    logger.exception("Unhandled exception in API request")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="internal_error",
            message="An unexpected error occurred",
        ).model_dump(),
    )


@app.get("/health")
async def root_health_check():
    """Root health check endpoint (deprecated, use /api/v1/health).

    Returns:
        dict: Basic status information.
    """
    return {"status": "healthy", "version": "1.0.0"}
