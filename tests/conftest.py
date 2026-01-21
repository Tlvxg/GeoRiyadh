"""Pytest configuration and shared fixtures."""

import pytest


@pytest.fixture
def riyadh_coordinates():
    """Sample coordinates within Riyadh bounding box."""
    return {
        "lat": 24.7136,
        "lon": 46.6753,
    }


@pytest.fixture
def riyadh_address():
    """Sample Riyadh address for testing."""
    return "King Fahd Road, Riyadh, Saudi Arabia"
