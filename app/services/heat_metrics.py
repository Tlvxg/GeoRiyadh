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
from collections import defaultdict
from datetime import timedelta

import numpy as np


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

    def calculate_trend(
        self,
        daily_temps: list[DailyTemperature]
    ) -> TemperatureTrend:
        """Calculate temperature trend over the analysis period.

        Uses linear regression on annual max temperature averages.
        Requires at least 10 years of data for meaningful trend.

        Args:
            daily_temps: List of daily temperature records.

        Returns:
            TemperatureTrend with warming rate and significance indicator.
        """
        # Filter out NaN values
        valid_temps = [
            t for t in daily_temps
            if not math.isnan(t.temp_max_celsius)
        ]

        if not valid_temps:
            return TemperatureTrend(
                warming_rate_per_decade=0.0,
                baseline_avg_max=0.0,
                recent_avg_max=0.0,
                years_analyzed=0,
                trend_significant=False,
            )

        # Group temperatures by year and calculate annual averages
        by_year: dict[int, list[float]] = defaultdict(list)
        for t in valid_temps:
            by_year[t.date.year].append(t.temp_max_celsius)

        # Calculate annual average max temperatures
        annual_avgs: dict[int, float] = {
            year: sum(temps) / len(temps)
            for year, temps in by_year.items()
            if len(temps) >= 30  # Require at least 30 days for meaningful annual avg
        }

        years_analyzed = len(annual_avgs)

        if years_analyzed < 2:
            # Not enough data for trend
            avg_temp = sum(t.temp_max_celsius for t in valid_temps) / len(valid_temps)
            return TemperatureTrend(
                warming_rate_per_decade=0.0,
                baseline_avg_max=avg_temp,
                recent_avg_max=avg_temp,
                years_analyzed=years_analyzed,
                trend_significant=False,
            )

        # Prepare data for linear regression
        sorted_years = sorted(annual_avgs.keys())
        x = np.array([y - sorted_years[0] for y in sorted_years])  # Years from start
        y = np.array([annual_avgs[yr] for yr in sorted_years])

        # Linear regression: y = mx + b
        # Using numpy polyfit with degree 1
        slope, intercept = np.polyfit(x, y, 1)

        # Convert slope from C/year to C/decade
        warming_rate_per_decade = float(slope * 10)

        # Calculate baseline (first decade) and recent (last decade) averages
        first_decade_years = sorted_years[:min(10, len(sorted_years))]
        last_decade_years = sorted_years[-min(10, len(sorted_years)):]

        baseline_avg_max = sum(annual_avgs[y] for y in first_decade_years) / len(first_decade_years)
        recent_avg_max = sum(annual_avgs[y] for y in last_decade_years) / len(last_decade_years)

        # Trend is significant if warming > 0.1C/decade
        trend_significant = abs(warming_rate_per_decade) > 0.1

        return TemperatureTrend(
            warming_rate_per_decade=warming_rate_per_decade,
            baseline_avg_max=baseline_avg_max,
            recent_avg_max=recent_avg_max,
            years_analyzed=years_analyzed,
            trend_significant=trend_significant,
        )

    def detect_heat_waves(
        self,
        daily_temps: list[DailyTemperature],
        threshold_celsius: float = 45.0,
        min_consecutive_days: int = 3
    ) -> list[HeatWave]:
        """Detect heat wave events.

        A heat wave is defined as min_consecutive_days or more consecutive days
        where temp_max_celsius exceeds the threshold.

        Args:
            daily_temps: List of daily temperature records.
            threshold_celsius: Temperature threshold for heat wave (default: 45C).
            min_consecutive_days: Minimum consecutive days (default: 3).

        Returns:
            List of detected HeatWave events, sorted by start date.
        """
        # Filter out NaN values and sort by date
        valid_temps = sorted(
            [t for t in daily_temps if not math.isnan(t.temp_max_celsius)],
            key=lambda t: t.date
        )

        if not valid_temps:
            return []

        heat_waves: list[HeatWave] = []
        streak: list[DailyTemperature] = []

        for i, temp in enumerate(valid_temps):
            is_hot = temp.temp_max_celsius >= threshold_celsius

            # Check if this day is consecutive with the streak
            is_consecutive = (
                len(streak) == 0 or
                (temp.date - streak[-1].date) == timedelta(days=1)
            )

            if is_hot and is_consecutive:
                streak.append(temp)
            else:
                # Streak broken - record heat wave if long enough
                if len(streak) >= min_consecutive_days:
                    heat_waves.append(self._create_heat_wave(streak))
                # Start new streak if current day is hot
                streak = [temp] if is_hot else []

        # Handle streak at end of data
        if len(streak) >= min_consecutive_days:
            heat_waves.append(self._create_heat_wave(streak))

        return heat_waves

    def _create_heat_wave(self, streak: list[DailyTemperature]) -> HeatWave:
        """Create a HeatWave object from a streak of hot days."""
        temps = [t.temp_max_celsius for t in streak]
        return HeatWave(
            start_date=streak[0].date,
            end_date=streak[-1].date,
            duration_days=len(streak),
            peak_temp_celsius=max(temps),
            avg_temp_celsius=sum(temps) / len(temps),
        )

    def _find_hottest_day(
        self,
        daily_temps: list[DailyTemperature]
    ) -> DailyTemperature | None:
        """Find the single hottest day in the dataset."""
        valid_temps = [
            t for t in daily_temps
            if not math.isnan(t.temp_max_celsius)
        ]
        if not valid_temps:
            return None
        return max(valid_temps, key=lambda t: t.temp_max_celsius)

    def _assess_data_quality(
        self,
        daily_temps: list[DailyTemperature]
    ) -> str:
        """Assess data quality based on years of data.

        Returns:
            'good': 30+ years of data
            'partial': 10-30 years of data
            'insufficient': <10 years of data
        """
        valid_temps = [
            t for t in daily_temps
            if not math.isnan(t.temp_max_celsius)
        ]
        if not valid_temps:
            return "insufficient"

        first_date = min(t.date for t in valid_temps)
        last_date = max(t.date for t in valid_temps)
        years = (last_date - first_date).days / 365.25

        if years >= 30:
            return "good"
        elif years >= 10:
            return "partial"
        else:
            return "insufficient"

    def calculate(
        self,
        historical_weather: HistoricalWeatherResult
    ) -> HeatMetrics:
        """Calculate all heat metrics from historical weather data.

        Orchestrates all metric calculations and returns a complete
        HeatMetrics object.

        Args:
            historical_weather: HistoricalWeatherResult from Open-Meteo.

        Returns:
            HeatMetrics with all calculated metrics and data quality indicator.
        """
        daily_temps = historical_weather.daily_temperatures

        return HeatMetrics(
            extreme_heat_days=self.count_extreme_heat_days(daily_temps),
            temperature_trend=self.calculate_trend(daily_temps),
            heat_waves=self.detect_heat_waves(daily_temps),
            hottest_day=self._find_hottest_day(daily_temps),
            data_quality=self._assess_data_quality(daily_temps),
        )


# Module-level singleton
_calculator: HeatMetricsCalculator | None = None


def get_heat_metrics_calculator() -> HeatMetricsCalculator:
    """Get the singleton HeatMetricsCalculator instance."""
    global _calculator
    if _calculator is None:
        _calculator = HeatMetricsCalculator()
    return _calculator
