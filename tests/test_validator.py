"""Tests for coordinate validation."""

import pytest
from app.services.validator import (
    RiyadhBounds,
    validate_riyadh_coordinates,
    is_within_riyadh,
    RIYADH_BOUNDS,
)
from app.core.exceptions import OutOfBoundsError


class TestRiyadhBounds:
    """Tests for RiyadhBounds class."""

    def test_contains_valid_riyadh_coords(self):
        """Test that central Riyadh coordinates are valid."""
        bounds = RiyadhBounds()
        # Central Riyadh
        assert bounds.contains(24.7136, 46.6753) is True

    def test_rejects_coords_north_of_riyadh(self):
        """Test that coordinates north of Riyadh are rejected."""
        bounds = RiyadhBounds()
        assert bounds.contains(26.0, 46.7) is False  # Too far north

    def test_rejects_coords_south_of_riyadh(self):
        """Test that coordinates south of Riyadh are rejected."""
        bounds = RiyadhBounds()
        assert bounds.contains(23.0, 46.7) is False  # Too far south

    def test_rejects_coords_west_of_riyadh(self):
        """Test that coordinates west of Riyadh are rejected."""
        bounds = RiyadhBounds()
        assert bounds.contains(24.7, 45.0) is False  # Too far west

    def test_rejects_coords_east_of_riyadh(self):
        """Test that coordinates east of Riyadh are rejected."""
        bounds = RiyadhBounds()
        assert bounds.contains(24.7, 48.0) is False  # Too far east

    def test_boundary_coords_are_valid(self):
        """Test that coordinates exactly on boundary are valid."""
        bounds = RiyadhBounds()
        assert bounds.contains(24.5, 46.5) is True  # SW corner
        assert bounds.contains(25.0, 47.0) is True  # NE corner

    def test_distance_from_bounds_inside(self):
        """Test distance is 0 for points inside bounds."""
        bounds = RiyadhBounds()
        assert bounds.distance_from_bounds(24.7, 46.7) == 0

    def test_distance_from_bounds_outside(self):
        """Test distance calculation for points outside bounds."""
        bounds = RiyadhBounds()
        # 1 degree north of bounds
        dist = bounds.distance_from_bounds(26.0, 46.7)
        assert dist > 0


class TestValidateRiyadhCoordinates:
    """Tests for validate_riyadh_coordinates function."""

    def test_valid_coords_pass(self):
        """Test that valid coordinates don't raise."""
        # Should not raise
        validate_riyadh_coordinates(24.7136, 46.6753)

    def test_invalid_coords_raise(self):
        """Test that invalid coordinates raise OutOfBoundsError."""
        with pytest.raises(OutOfBoundsError) as exc_info:
            validate_riyadh_coordinates(40.7128, -74.0060)  # New York

        assert "outside Riyadh" in str(exc_info.value)


class TestIsWithinRiyadh:
    """Tests for is_within_riyadh function."""

    def test_returns_true_for_riyadh(self):
        """Test true for Riyadh coordinates."""
        assert is_within_riyadh(24.7136, 46.6753) is True

    def test_returns_false_outside(self):
        """Test false for non-Riyadh coordinates."""
        assert is_within_riyadh(40.7128, -74.0060) is False


class TestRiyadhBoundsConfig:
    """Tests for bounds configuration."""

    def test_bounds_use_settings(self):
        """Test that bounds can be configured via settings."""
        # RIYADH_BOUNDS should use values from settings
        assert RIYADH_BOUNDS.lat_min == 24.5
        assert RIYADH_BOUNDS.lat_max == 25.0
        assert RIYADH_BOUNDS.lon_min == 46.5
        assert RIYADH_BOUNDS.lon_max == 47.0
