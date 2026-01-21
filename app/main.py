"""FastAPI application entry point."""

from fastapi import FastAPI
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="Heat Risk Score API for Riyadh properties",
    version="0.1.0"
)


@app.get("/health")
async def health_check():
    """Health check endpoint.

    Returns:
        dict: Status and version information.
    """
    return {"status": "healthy", "version": "0.1.0"}
