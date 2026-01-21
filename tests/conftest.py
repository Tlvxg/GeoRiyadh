"""Pytest configuration and shared fixtures."""

import os
import pytest

# Set test environment variables before any app imports
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_KEY", "test-key")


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
