"""Sentinel Hub client for Land Surface Temperature data."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any


@dataclass
class SurfaceTemperatureResult:
    """Result from Sentinel Hub LST query.

    Surface temperature from Sentinel-3 SLSTR satellite.
    Note: This is LAND SURFACE temperature, not air temperature.
    LST can be 20-30C higher than air temperature.
    """

    latitude: float
    longitude: float
    surface_temp_celsius: float
    measurement_date: date
    cloud_coverage: float | None = None  # 0-1 scale
    data_quality: str = "unknown"  # 'good', 'partial', 'cloudy'
    raw_response: dict[str, Any] | None = None
