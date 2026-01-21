"""Tests for domain models and Pydantic schemas."""

import pytest
from uuid import uuid4
from datetime import datetime

from app.models.domain import Property, HeatData, RiskAssessment
from app.models.schemas import AssessRequest


class TestPropertyModel:
    """Tests for Property domain model."""

    def test_property_creation(self):
        """Test basic property creation with required fields."""
        prop = Property(
            id=uuid4(),
            address="King Fahd Road, Riyadh",
            address_normalized="king fahd road riyadh",
            latitude=24.7136,
            longitude=46.6753,
        )
        assert prop.city == "Riyadh"
        assert prop.country == "Saudi Arabia"

    def test_property_within_riyadh_bounds(self):
        """Test property coordinates are within Riyadh bounding box."""
        prop = Property(
            id=uuid4(),
            address="Al Olaya District, Riyadh",
            address_normalized="al olaya district riyadh",
            latitude=24.7136,
            longitude=46.6753,
        )
        # Riyadh bounds: lat 24.5-25.0, lon 46.5-47.0
        assert 24.5 <= prop.latitude <= 25.0
        assert 46.5 <= prop.longitude <= 47.0


class TestHeatDataModel:
    """Tests for HeatData domain model."""

    def test_heat_data_creation(self):
        """Test basic heat data creation."""
        property_id = uuid4()
        heat_data = HeatData(
            id=uuid4(),
            property_id=property_id,
            source="open_meteo",
            data_type="historical_weather",
            value_json={
                "days_above_40c": 145,
                "days_above_45c": 52,
                "max_temp_c": 51.2,
            },
        )
        assert heat_data.source == "open_meteo"
        assert heat_data.value_json["days_above_40c"] == 145


class TestRiskAssessmentModel:
    """Tests for RiskAssessment domain model."""

    def test_risk_assessment_creation(self):
        """Test basic risk assessment creation."""
        assessment = RiskAssessment(
            id=uuid4(),
            property_id=uuid4(),
            heat_data_ids=[uuid4(), uuid4()],
            score=75,
            risk_level="high",
            health_impact_category="High",
            components={
                "threshold_scores": {"days_above_45c": 78},
                "trend_score": 68,
            },
            confidence=0.85,
            model_version="v1.0.0",
        )
        assert 0 <= assessment.score <= 100
        assert 0.0 <= assessment.confidence <= 1.0
        assert assessment.risk_level in ["low", "moderate", "high", "very_high", "extreme"]


class TestAssessRequestSchema:
    """Tests for AssessRequest Pydantic schema."""

    def test_valid_english_address(self):
        """Test valid English address."""
        req = AssessRequest(address="King Fahd Road, Riyadh")
        assert req.address == "King Fahd Road, Riyadh"

    def test_valid_arabic_address(self):
        """Test valid Arabic address."""
        req = AssessRequest(address="طريق الملك فهد، الرياض")
        assert "الرياض" in req.address

    def test_address_too_short(self):
        """Test that short addresses are rejected."""
        with pytest.raises(ValueError):
            AssessRequest(address="abc")  # min_length=5

    def test_empty_address(self):
        """Test that empty addresses are rejected."""
        with pytest.raises(ValueError):
            AssessRequest(address="")
