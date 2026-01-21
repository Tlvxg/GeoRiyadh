"""Open-Meteo Historical Weather API client."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass
class DailyTemperature:
    """Single day temperature record."""

    date: date
    temp_max_celsius: float
    temp_min_celsius: float


@dataclass
class HistoricalWeatherResult:
    """Result from Open-Meteo historical weather query.

    Contains daily temperature data for the requested period.
    """

    latitude: float
    longitude: float
    timezone: str
    start_date: date
    end_date: date
    daily_temperatures: list[DailyTemperature] = field(default_factory=list)
    raw_response: dict[str, Any] = field(default_factory=dict)
