"""Pydantic request schemas for API endpoints."""

from pydantic import BaseModel, Field


class AssessRequest(BaseModel):
    """Request schema for POST /assess endpoint."""

    address: str = Field(
        ...,
        min_length=5,
        description="Property address in Riyadh (Arabic or English)",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"address": "King Fahd Road, Al Olaya, Riyadh"},
                {"address": "طريق الملك فهد، العليا، الرياض"},
            ]
        }
    }
