"""Tests for API routes."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.exceptions import (
    AddressNotFoundError,
    ClimateDataError,
    DatabaseError,
    GeocodingError,
    OutOfBoundsError,
    RateLimitError,
)
from app.services.geocoding import GeocodeResponse
from app.models.domain.assessment import RiskAssessment


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_geocode_result():
    """Create mock geocode result."""
    return GeocodeResponse(
        latitude=24.7136,
        longitude=46.6753,
        address_normalized="king fahd road riyadh",
        cached=False,
        source="nominatim",
        property_id=str(uuid4()),
    )


@pytest.fixture
def mock_assessment():
    """Create mock risk assessment."""
    return RiskAssessment(
        id=uuid4(),
        property_id=uuid4(),
        heat_data_ids=[],
        score=65,
        risk_level="high",
        health_impact_category="High",
        components={
            "extreme_heat_days": {"40C": 45, "45C": 12},
            "trend_per_decade": 0.15,
            "heat_wave_count": 3,
            "surface_temp_celsius": 42.5,
        },
        confidence=0.85,
        model_version="1.0.0",
        calculated_at=datetime.utcnow(),
    )


class TestAssessEndpoint:
    """Tests for POST /api/v1/assess endpoint."""

    def test_assess_valid_address_returns_200(
        self, client, mock_geocode_result, mock_assessment
    ):
        """Valid address returns 200 with full response."""
        with patch(
            "app.api.dependencies._get_geocoding"
        ) as mock_geo_service, patch(
            "app.api.dependencies._get_risk"
        ) as mock_risk_service:
            # Setup mocks
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(return_value=mock_geocode_result)
            mock_geo_service.return_value = geo_service

            risk_service = MagicMock()
            mock_assessment.property_id = uuid4()
            risk_service.assess_property = AsyncMock(return_value=mock_assessment)
            mock_risk_service.return_value = risk_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 200
            data = response.json()
            assert "property_id" in data
            assert "heat_risk_score" in data
            assert "risk_level" in data
            assert "coordinates" in data
            assert data["coordinates"]["latitude"] == 24.7136
            assert data["coordinates"]["longitude"] == 46.6753

    def test_assess_response_contains_all_fields(
        self, client, mock_geocode_result, mock_assessment
    ):
        """Response contains all required fields."""
        with patch(
            "app.api.dependencies._get_geocoding"
        ) as mock_geo_service, patch(
            "app.api.dependencies._get_risk"
        ) as mock_risk_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(return_value=mock_geocode_result)
            mock_geo_service.return_value = geo_service

            risk_service = MagicMock()
            risk_service.assess_property = AsyncMock(return_value=mock_assessment)
            mock_risk_service.return_value = risk_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 200
            data = response.json()

            # Check all required fields
            assert "property_id" in data
            assert "address" in data
            assert "coordinates" in data
            assert "heat_risk_score" in data
            assert "risk_level" in data
            assert "health_impact_category" in data
            assert "confidence" in data
            assert "components" in data
            assert "assessed_at" in data
            assert "model_version" in data
            assert "data_sources" in data

            # Check components structure
            components = data["components"]
            assert "extreme_heat_days" in components
            assert "temperature_trend_per_decade" in components
            assert "heat_wave_count" in components

    def test_assess_empty_address_returns_422(self, client):
        """Empty address returns 422 validation error."""
        response = client.post(
            "/api/v1/assess",
            json={"address": ""},
        )

        assert response.status_code == 422

    def test_assess_short_address_returns_422(self, client):
        """Address shorter than 5 chars returns 422."""
        response = client.post(
            "/api/v1/assess",
            json={"address": "test"},
        )

        assert response.status_code == 422

    def test_assess_missing_address_returns_422(self, client):
        """Missing address field returns 422."""
        response = client.post(
            "/api/v1/assess",
            json={},
        )

        assert response.status_code == 422

    def test_assess_address_not_found_returns_400(self, client):
        """Address not found returns 400 with error message."""
        with patch("app.api.dependencies._get_geocoding") as mock_geo_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(
                side_effect=AddressNotFoundError("Could not geocode address")
            )
            mock_geo_service.return_value = geo_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "Unknown Place XYZ123"},
            )

            assert response.status_code == 400
            data = response.json()
            assert data["error"] == "address_not_found"
            assert "message" in data

    def test_assess_out_of_bounds_returns_400(self, client):
        """Address outside Riyadh returns 400."""
        with patch("app.api.dependencies._get_geocoding") as mock_geo_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(
                side_effect=OutOfBoundsError("Address outside Riyadh bounds")
            )
            mock_geo_service.return_value = geo_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "Jeddah, Saudi Arabia"},
            )

            assert response.status_code == 400
            data = response.json()
            assert data["error"] == "out_of_bounds"

    def test_assess_geocoding_error_returns_502(self, client):
        """Geocoding service failure returns 502."""
        with patch("app.api.dependencies._get_geocoding") as mock_geo_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(
                side_effect=GeocodingError("Service unavailable")
            )
            mock_geo_service.return_value = geo_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 502
            data = response.json()
            assert data["error"] == "geocoding_error"

    def test_assess_climate_data_error_returns_502(
        self, client, mock_geocode_result
    ):
        """Climate data service failure returns 502."""
        with patch(
            "app.api.dependencies._get_geocoding"
        ) as mock_geo_service, patch(
            "app.api.dependencies._get_risk"
        ) as mock_risk_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(return_value=mock_geocode_result)
            mock_geo_service.return_value = geo_service

            risk_service = MagicMock()
            risk_service.assess_property = AsyncMock(
                side_effect=ClimateDataError("API unavailable")
            )
            mock_risk_service.return_value = risk_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 502
            data = response.json()
            assert data["error"] == "climate_data_error"

    def test_assess_rate_limit_returns_429_with_retry_after(self, client):
        """Rate limit exceeded returns 429 with Retry-After header."""
        with patch("app.api.dependencies._get_geocoding") as mock_geo_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(
                side_effect=RateLimitError("Rate limit exceeded", retry_after=60)
            )
            mock_geo_service.return_value = geo_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 429
            data = response.json()
            assert data["error"] == "rate_limit_exceeded"
            assert response.headers.get("Retry-After") == "60"

    def test_assess_database_error_returns_503(self, client, mock_geocode_result):
        """Database error returns 503."""
        with patch(
            "app.api.dependencies._get_geocoding"
        ) as mock_geo_service, patch(
            "app.api.dependencies._get_risk"
        ) as mock_risk_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(return_value=mock_geocode_result)
            mock_geo_service.return_value = geo_service

            risk_service = MagicMock()
            risk_service.assess_property = AsyncMock(
                side_effect=DatabaseError("Connection failed")
            )
            mock_risk_service.return_value = risk_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 503
            data = response.json()
            assert data["error"] == "database_error"

    def test_assess_generic_exception_returns_500(self):
        """Generic exception returns 500."""
        # Use raise_server_exceptions=False to test exception handling
        test_client = TestClient(app, raise_server_exceptions=False)
        with patch("app.api.dependencies._get_geocoding") as mock_geo_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(
                side_effect=Exception("Unexpected error")
            )
            mock_geo_service.return_value = geo_service

            response = test_client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 500
            data = response.json()
            assert data["error"] == "internal_error"

    def test_assess_value_error_returns_400(self, client, mock_geocode_result):
        """Value error returns 400."""
        with patch(
            "app.api.dependencies._get_geocoding"
        ) as mock_geo_service, patch(
            "app.api.dependencies._get_risk"
        ) as mock_risk_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(return_value=mock_geocode_result)
            mock_geo_service.return_value = geo_service

            risk_service = MagicMock()
            risk_service.assess_property = AsyncMock(
                side_effect=ValueError("Invalid input data")
            )
            mock_risk_service.return_value = risk_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 400
            data = response.json()
            assert data["error"] == "invalid_input"


class TestHealthEndpoint:
    """Tests for GET /api/v1/health endpoint."""

    def test_health_returns_200_when_healthy(self, client):
        """Health check returns 200 with status healthy."""
        with patch("app.api.routes.get_supabase_client") as mock_client:
            mock_db = MagicMock()
            mock_table = MagicMock()
            mock_table.select.return_value.limit.return_value.execute.return_value = (
                MagicMock()
            )
            mock_db.table.return_value = mock_table
            mock_client.return_value = mock_db

            response = client.get("/api/v1/health")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert "version" in data
            assert data["database"] == "connected"

    def test_health_returns_503_when_database_unavailable(self, client):
        """Health check returns 503 when database is unreachable."""
        with patch("app.api.routes.get_supabase_client") as mock_client:
            mock_client.side_effect = Exception("Connection refused")

            response = client.get("/api/v1/health")

            assert response.status_code == 503
            data = response.json()
            assert data["error"] == "database_unavailable"

    def test_health_response_contains_version(self, client):
        """Health response contains version field."""
        with patch("app.api.routes.get_supabase_client") as mock_client:
            mock_db = MagicMock()
            mock_table = MagicMock()
            mock_table.select.return_value.limit.return_value.execute.return_value = (
                MagicMock()
            )
            mock_db.table.return_value = mock_table
            mock_client.return_value = mock_db

            response = client.get("/api/v1/health")

            assert response.status_code == 200
            data = response.json()
            assert data["version"] == "1.0.0"


class TestRootHealthEndpoint:
    """Tests for root health endpoint (deprecated)."""

    def test_root_health_returns_200(self, client):
        """Root /health returns 200."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestDataSources:
    """Tests for data sources in response."""

    def test_includes_sentinel_hub_when_surface_temp_available(
        self, client, mock_geocode_result, mock_assessment
    ):
        """Response includes sentinel_hub when surface temp is present."""
        with patch(
            "app.api.dependencies._get_geocoding"
        ) as mock_geo_service, patch(
            "app.api.dependencies._get_risk"
        ) as mock_risk_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(return_value=mock_geocode_result)
            mock_geo_service.return_value = geo_service

            # Assessment with surface temp
            mock_assessment.components["surface_temp_celsius"] = 42.5
            risk_service = MagicMock()
            risk_service.assess_property = AsyncMock(return_value=mock_assessment)
            mock_risk_service.return_value = risk_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 200
            data = response.json()
            assert "open_meteo" in data["data_sources"]
            assert "sentinel_hub" in data["data_sources"]

    def test_excludes_sentinel_hub_when_no_surface_temp(
        self, client, mock_geocode_result, mock_assessment
    ):
        """Response excludes sentinel_hub when no surface temp."""
        with patch(
            "app.api.dependencies._get_geocoding"
        ) as mock_geo_service, patch(
            "app.api.dependencies._get_risk"
        ) as mock_risk_service:
            geo_service = MagicMock()
            geo_service.geocode = AsyncMock(return_value=mock_geocode_result)
            mock_geo_service.return_value = geo_service

            # Assessment without surface temp
            mock_assessment.components["surface_temp_celsius"] = None
            risk_service = MagicMock()
            risk_service.assess_property = AsyncMock(return_value=mock_assessment)
            mock_risk_service.return_value = risk_service

            response = client.post(
                "/api/v1/assess",
                json={"address": "King Fahd Road, Riyadh"},
            )

            assert response.status_code == 200
            data = response.json()
            assert "open_meteo" in data["data_sources"]
            assert "sentinel_hub" not in data["data_sources"]
