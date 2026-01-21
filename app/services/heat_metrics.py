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


import math


class HeatMetricsCalculator:
    """Calculates heat metrics from historical weather data.

    This calculator processes daily temperature data to extract:
    - Extreme heat day counts at Riyadh-calibrated thresholds
    - Long-term temperature trends
    - Heat wave detection

    Example:
        calculator = get_heat_metrics_calculator()
        metrics = calculator.calculate(historical_weather_result)
    """

    # Riyadh-calibrated temperature thresholds in Celsius
    THRESHOLDS = [40.0, 45.0, 48.0, 50.0]

    def count_extreme_heat_days(
        self,
        daily_temps: list[DailyTemperature]
    ) -> ExtremeHeatDays:
        """Count days exceeding each temperature threshold.

        Uses temp_max_celsius for threshold comparison.
        Filters out NaN values before counting.

        Args:
            daily_temps: List of daily temperature records.

        Returns:
            ExtremeHeatDays with counts and annual averages.
        """
        # Filter out NaN values
        valid_temps = [
            t for t in daily_temps
            if not math.isnan(t.temp_max_celsius)
        ]

        if not valid_temps:
            return ExtremeHeatDays(
                days_above_40c=0,
                days_above_45c=0,
                days_above_48c=0,
                days_above_50c=0,
                total_days_analyzed=0,
                avg_days_above_40c_per_year=0.0,
                avg_days_above_45c_per_year=0.0,
                avg_days_above_48c_per_year=0.0,
                avg_days_above_50c_per_year=0.0,
            )

        # Count days above each threshold
        above_40 = sum(1 for t in valid_temps if t.temp_max_celsius >= 40.0)
        above_45 = sum(1 for t in valid_temps if t.temp_max_celsius >= 45.0)
        above_48 = sum(1 for t in valid_temps if t.temp_max_celsius >= 48.0)
        above_50 = sum(1 for t in valid_temps if t.temp_max_celsius >= 50.0)

        # Calculate number of years from date range
        if len(valid_temps) >= 2:
            first_date = min(t.date for t in valid_temps)
            last_date = max(t.date for t in valid_temps)
            days_span = (last_date - first_date).days + 1
            years = max(days_span / 365.25, 1.0)  # At least 1 year for division
        else:
            years = 1.0

        return ExtremeHeatDays(
            days_above_40c=above_40,
            days_above_45c=above_45,
            days_above_48c=above_48,
            days_above_50c=above_50,
            total_days_analyzed=len(valid_temps),
            avg_days_above_40c_per_year=above_40 / years,
            avg_days_above_45c_per_year=above_45 / years,
            avg_days_above_48c_per_year=above_48 / years,
            avg_days_above_50c_per_year=above_50 / years,
        )
