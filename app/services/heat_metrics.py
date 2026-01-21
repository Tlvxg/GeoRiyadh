"""Heat metrics calculation from historical weather data.

Implements:
- RISK-02: Extreme heat day counting at Riyadh thresholds (40C, 45C, 48C, 50C)
- RISK-03: Temperature trend calculation (C per decade)
- RISK-07: Heat wave detection (3+ consecutive days above 45C)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.clients.open_meteo import DailyTemperature, HistoricalWeatherResult


@dataclass
class ExtremeHeatDays:
    """Extreme heat day counts at each temperature threshold.

    Attributes:
        days_above_40c: Total days where max temp >= 40C.
        days_above_45c: Total days where max temp >= 45C.
        days_above_48c: Total days where max temp >= 48C.
        days_above_50c: Total days where max temp >= 50C.
        total_days_analyzed: Number of valid days (non-NaN) in dataset.
        avg_days_above_40c_per_year: Annual average of 40C+ days.
        avg_days_above_45c_per_year: Annual average of 45C+ days.
        avg_days_above_48c_per_year: Annual average of 48C+ days.
        avg_days_above_50c_per_year: Annual average of 50C+ days.
    """

    days_above_40c: int
    days_above_45c: int
    days_above_48c: int
    days_above_50c: int
    total_days_analyzed: int

    avg_days_above_40c_per_year: float
    avg_days_above_45c_per_year: float
    avg_days_above_48c_per_year: float
    avg_days_above_50c_per_year: float


@dataclass
class HeatWave:
    """A detected heat wave event.

    A heat wave is defined as 3+ consecutive days where the maximum
    temperature exceeds a threshold (default: 45C).

    Attributes:
        start_date: First day of the heat wave.
        end_date: Last day of the heat wave.
        duration_days: Number of consecutive days.
        peak_temp_celsius: Highest temperature during the wave.
        avg_temp_celsius: Average max temperature during the wave.
    """

    start_date: date
    end_date: date
    duration_days: int
    peak_temp_celsius: float
    avg_temp_celsius: float


@dataclass
class TemperatureTrend:
    """Long-term temperature trend analysis.

    Uses linear regression on annual average maximum temperatures
    to determine warming rate.

    Attributes:
        warming_rate_per_decade: Temperature change in C per decade.
            Positive values indicate warming.
        baseline_avg_max: Average max temp for first decade of data.
        recent_avg_max: Average max temp for most recent decade.
        years_analyzed: Number of complete years in the analysis.
        trend_significant: True if warming rate exceeds 0.1C/decade.
    """

    warming_rate_per_decade: float
    baseline_avg_max: float
    recent_avg_max: float
    years_analyzed: int
    trend_significant: bool


@dataclass
class HeatMetrics:
    """Complete heat metrics for a location.

    Aggregates all heat-related metrics calculated from historical
    weather data.

    Attributes:
        extreme_heat_days: Counts of days exceeding each threshold.
        temperature_trend: Long-term warming analysis.
        heat_waves: List of detected heat wave events.
        hottest_day: The single hottest day in the dataset.
        data_quality: Assessment of data sufficiency:
            - 'good': 30+ years of data
            - 'partial': 10-30 years of data
            - 'insufficient': <10 years of data
    """

    extreme_heat_days: ExtremeHeatDays
    temperature_trend: TemperatureTrend
    heat_waves: list[HeatWave]
    hottest_day: "DailyTemperature | None"
    data_quality: str
