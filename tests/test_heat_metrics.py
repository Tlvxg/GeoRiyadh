"""Tests for heat metrics calculation.

Tests cover:
- RISK-02: Extreme heat day counting at thresholds (40C, 45C, 48C, 50C)
- RISK-03: Temperature trend calculation (C per decade)
- RISK-07: Heat wave detection (3+ consecutive days above 45C)
"""

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import pytest

from app.services.heat_metrics import (
    ExtremeHeatDays,
    HeatMetrics,
    HeatMetricsCalculator,
    HeatWave,
    TemperatureTrend,
    get_heat_metrics_calculator,
)


# Re-define DailyTemperature and HistoricalWeatherResult for testing
# to avoid importing from open_meteo which may trigger settings
@dataclass
class DailyTemperature:
    """Single day temperature record (test version)."""
    date: date
    temp_max_celsius: float
    temp_min_celsius: float


@dataclass
class HistoricalWeatherResult:
    """Result from Open-Meteo (test version)."""
    latitude: float = 24.7
    longitude: float = 46.7
    timezone: str = "Asia/Riyadh"
    start_date: date = field(default_factory=lambda: date(2020, 1, 1))
    end_date: date = field(default_factory=lambda: date(2020, 12, 31))
    daily_temperatures: list[DailyTemperature] = field(default_factory=list)
    raw_response: dict[str, Any] = field(default_factory=dict)


class TestExtremeHeatDays:
    """Tests for extreme heat day counting."""

    def test_counts_days_at_all_thresholds(self):
        """Should count days above each threshold correctly."""
        temps = [
            DailyTemperature(date(2023, 6, 1), 42.0, 28.0),  # above 40
            DailyTemperature(date(2023, 6, 2), 46.0, 30.0),  # above 40, 45
            DailyTemperature(date(2023, 6, 3), 49.0, 32.0),  # above 40, 45, 48
            DailyTemperature(date(2023, 6, 4), 51.0, 33.0),  # above all
            DailyTemperature(date(2023, 6, 5), 38.0, 25.0),  # below all
        ]

        calc = HeatMetricsCalculator()
        result = calc.count_extreme_heat_days(temps)

        assert result.days_above_40c == 4
        assert result.days_above_45c == 3
        assert result.days_above_48c == 2
        assert result.days_above_50c == 1
        assert result.total_days_analyzed == 5

    def test_skips_nan_values(self):
        """Should skip NaN temperature values in counting."""
        temps = [
            DailyTemperature(date(2023, 6, 1), 42.0, 28.0),
            DailyTemperature(date(2023, 6, 2), float('nan'), 30.0),
            DailyTemperature(date(2023, 6, 3), 46.0, 32.0),
        ]

        calc = HeatMetricsCalculator()
        result = calc.count_extreme_heat_days(temps)

        assert result.total_days_analyzed == 2
        assert result.days_above_40c == 2
        assert result.days_above_45c == 1

    def test_empty_list_returns_zeros(self):
        """Should return zeros for empty input."""
        calc = HeatMetricsCalculator()
        result = calc.count_extreme_heat_days([])

        assert result.days_above_40c == 0
        assert result.total_days_analyzed == 0
        assert result.avg_days_above_40c_per_year == 0.0

    def test_calculates_annual_averages(self):
        """Should calculate correct annual averages."""
        # 2 years of data with 4 hot days total
        temps = []
        for year in [2022, 2023]:
            for month in range(1, 13):
                for day in [1, 15]:
                    d = date(year, month, day)
                    # 2 days above 40C each year
                    temp = 45.0 if month in [7, 8] and day == 1 else 35.0
                    temps.append(DailyTemperature(d, temp, temp - 10))

        calc = HeatMetricsCalculator()
        result = calc.count_extreme_heat_days(temps)

        # 4 days above 40C over ~2 years
        assert result.days_above_40c == 4
        assert 1.5 <= result.avg_days_above_40c_per_year <= 2.5

    def test_boundary_values(self):
        """Should include days exactly at threshold."""
        temps = [
            DailyTemperature(date(2023, 6, 1), 40.0, 28.0),  # exactly 40
            DailyTemperature(date(2023, 6, 2), 45.0, 30.0),  # exactly 45
            DailyTemperature(date(2023, 6, 3), 48.0, 32.0),  # exactly 48
            DailyTemperature(date(2023, 6, 4), 50.0, 33.0),  # exactly 50
        ]

        calc = HeatMetricsCalculator()
        result = calc.count_extreme_heat_days(temps)

        # >= threshold includes exact values
        assert result.days_above_40c == 4
        assert result.days_above_45c == 3
        assert result.days_above_48c == 2
        assert result.days_above_50c == 1


class TestTemperatureTrend:
    """Tests for temperature trend calculation."""

    def test_calculates_warming_trend(self):
        """Should detect warming trend with synthetic data."""
        # Create 20 years of data with 0.5C/decade warming
        temps = []
        base_temp = 40.0
        warming_per_year = 0.05  # 0.5C/decade

        for year in range(2000, 2020):
            year_temp = base_temp + (year - 2000) * warming_per_year
            for month in range(1, 13):
                for day in range(1, 29):
                    try:
                        d = date(year, month, day)
                        temps.append(DailyTemperature(d, year_temp, year_temp - 10))
                    except ValueError:
                        pass

        calc = HeatMetricsCalculator()
        result = calc.calculate_trend(temps)

        assert result.years_analyzed == 20
        assert 0.4 <= result.warming_rate_per_decade <= 0.6
        assert result.trend_significant is True

    def test_detects_cooling_trend(self):
        """Should detect cooling trend (negative warming rate)."""
        temps = []
        base_temp = 45.0
        cooling_per_year = -0.03  # -0.3C/decade

        for year in range(2000, 2020):
            year_temp = base_temp + (year - 2000) * cooling_per_year
            for month in range(1, 13):
                for day in range(1, 29):
                    try:
                        d = date(year, month, day)
                        temps.append(DailyTemperature(d, year_temp, year_temp - 10))
                    except ValueError:
                        pass

        calc = HeatMetricsCalculator()
        result = calc.calculate_trend(temps)

        assert result.warming_rate_per_decade < 0
        assert -0.4 <= result.warming_rate_per_decade <= -0.2
        assert result.trend_significant is True

    def test_insignificant_trend(self):
        """Should mark trend as insignificant when < 0.1C/decade."""
        temps = []
        for year in range(2000, 2020):
            for month in range(1, 13):
                for day in range(1, 29):
                    try:
                        d = date(year, month, day)
                        # No trend - constant temperature
                        temps.append(DailyTemperature(d, 42.0, 30.0))
                    except ValueError:
                        pass

        calc = HeatMetricsCalculator()
        result = calc.calculate_trend(temps)

        assert abs(result.warming_rate_per_decade) < 0.1
        assert result.trend_significant is False

    def test_insufficient_data(self):
        """Should handle insufficient data gracefully."""
        # Only 1 year of data
        temps = [
            DailyTemperature(date(2023, 6, d), 42.0, 30.0)
            for d in range(1, 29)
        ]

        calc = HeatMetricsCalculator()
        result = calc.calculate_trend(temps)

        assert result.years_analyzed <= 1
        assert result.warming_rate_per_decade == 0.0
        assert result.trend_significant is False

    def test_skips_nan_values(self):
        """Should skip NaN values in trend calculation."""
        temps = []
        for year in range(2000, 2010):
            for month in range(1, 13):
                for day in range(1, 29):
                    try:
                        d = date(year, month, day)
                        temp = 42.0 if day % 3 != 0 else float('nan')
                        temps.append(DailyTemperature(d, temp, 30.0))
                    except ValueError:
                        pass

        calc = HeatMetricsCalculator()
        result = calc.calculate_trend(temps)

        # Should still calculate with valid values
        assert result.years_analyzed > 0


class TestHeatWaveDetection:
    """Tests for heat wave detection."""

    def test_detects_heat_wave(self):
        """Should detect a 4-day heat wave."""
        temps = [
            DailyTemperature(date(2023, 7, 1), 46.0, 30.0),
            DailyTemperature(date(2023, 7, 2), 47.0, 31.0),
            DailyTemperature(date(2023, 7, 3), 48.0, 32.0),
            DailyTemperature(date(2023, 7, 4), 47.5, 31.0),
        ]

        calc = HeatMetricsCalculator()
        waves = calc.detect_heat_waves(temps)

        assert len(waves) == 1
        assert waves[0].duration_days == 4
        assert waves[0].start_date == date(2023, 7, 1)
        assert waves[0].end_date == date(2023, 7, 4)
        assert waves[0].peak_temp_celsius == 48.0

    def test_requires_minimum_days(self):
        """Should not count as heat wave if < 3 days."""
        temps = [
            DailyTemperature(date(2023, 7, 1), 46.0, 30.0),
            DailyTemperature(date(2023, 7, 2), 47.0, 31.0),  # Only 2 days
            DailyTemperature(date(2023, 7, 3), 40.0, 25.0),  # Break
        ]

        calc = HeatMetricsCalculator()
        waves = calc.detect_heat_waves(temps)

        assert len(waves) == 0

    def test_detects_multiple_heat_waves(self):
        """Should detect multiple separate heat waves."""
        temps = [
            # Heat wave 1
            DailyTemperature(date(2023, 7, 1), 46.0, 30.0),
            DailyTemperature(date(2023, 7, 2), 47.0, 31.0),
            DailyTemperature(date(2023, 7, 3), 48.0, 32.0),
            # Break
            DailyTemperature(date(2023, 7, 4), 40.0, 25.0),
            # Heat wave 2
            DailyTemperature(date(2023, 7, 5), 45.0, 29.0),
            DailyTemperature(date(2023, 7, 6), 46.0, 30.0),
            DailyTemperature(date(2023, 7, 7), 47.0, 31.0),
        ]

        calc = HeatMetricsCalculator()
        waves = calc.detect_heat_waves(temps)

        assert len(waves) == 2

    def test_custom_threshold(self):
        """Should use custom temperature threshold."""
        temps = [
            DailyTemperature(date(2023, 7, 1), 41.0, 28.0),
            DailyTemperature(date(2023, 7, 2), 42.0, 29.0),
            DailyTemperature(date(2023, 7, 3), 43.0, 30.0),
        ]

        calc = HeatMetricsCalculator()

        # With default 45C threshold - no heat wave
        waves_45 = calc.detect_heat_waves(temps, threshold_celsius=45.0)
        assert len(waves_45) == 0

        # With 40C threshold - heat wave detected
        waves_40 = calc.detect_heat_waves(temps, threshold_celsius=40.0)
        assert len(waves_40) == 1

    def test_handles_gap_in_data(self):
        """Should not count non-consecutive days as heat wave."""
        temps = [
            DailyTemperature(date(2023, 7, 1), 46.0, 30.0),
            DailyTemperature(date(2023, 7, 2), 47.0, 31.0),
            # Day 3 missing - gap
            DailyTemperature(date(2023, 7, 4), 48.0, 32.0),
        ]

        calc = HeatMetricsCalculator()
        waves = calc.detect_heat_waves(temps)

        # Should not count as a heat wave due to gap
        assert len(waves) == 0

    def test_heat_wave_at_end_of_data(self):
        """Should detect heat wave at end of data."""
        temps = [
            DailyTemperature(date(2023, 7, 1), 40.0, 25.0),
            DailyTemperature(date(2023, 7, 2), 46.0, 30.0),
            DailyTemperature(date(2023, 7, 3), 47.0, 31.0),
            DailyTemperature(date(2023, 7, 4), 48.0, 32.0),
        ]

        calc = HeatMetricsCalculator()
        waves = calc.detect_heat_waves(temps)

        assert len(waves) == 1
        assert waves[0].end_date == date(2023, 7, 4)

    def test_calculates_average_temperature(self):
        """Should calculate average temperature correctly."""
        temps = [
            DailyTemperature(date(2023, 7, 1), 45.0, 30.0),
            DailyTemperature(date(2023, 7, 2), 46.0, 31.0),
            DailyTemperature(date(2023, 7, 3), 47.0, 32.0),
        ]

        calc = HeatMetricsCalculator()
        waves = calc.detect_heat_waves(temps)

        assert len(waves) == 1
        assert waves[0].avg_temp_celsius == 46.0  # (45+46+47)/3


class TestDataQuality:
    """Tests for data quality assessment."""

    def test_good_quality_30_plus_years(self):
        """Should mark as 'good' with 30+ years of data."""
        temps = []
        for year in range(1990, 2025):  # 35 years
            temps.append(DailyTemperature(date(year, 6, 15), 42.0, 30.0))

        calc = HeatMetricsCalculator()
        quality = calc._assess_data_quality(temps)

        assert quality == "good"

    def test_partial_quality_10_to_30_years(self):
        """Should mark as 'partial' with 10-30 years of data."""
        temps = []
        for year in range(2005, 2025):  # 20 years
            temps.append(DailyTemperature(date(year, 6, 15), 42.0, 30.0))

        calc = HeatMetricsCalculator()
        quality = calc._assess_data_quality(temps)

        assert quality == "partial"

    def test_insufficient_quality_under_10_years(self):
        """Should mark as 'insufficient' with <10 years of data."""
        temps = []
        for year in range(2020, 2025):  # 5 years
            temps.append(DailyTemperature(date(year, 6, 15), 42.0, 30.0))

        calc = HeatMetricsCalculator()
        quality = calc._assess_data_quality(temps)

        assert quality == "insufficient"


class TestCalculateMethod:
    """Tests for the main calculate method."""

    def test_calculates_all_metrics(self):
        """Should calculate all metrics in one call."""
        temps = []
        for year in range(2000, 2020):
            for month in range(1, 13):
                for day in range(1, 29):
                    try:
                        d = date(year, month, day)
                        # Summer months are hotter
                        temp = 48.0 if month in [6, 7, 8] else 35.0
                        temps.append(DailyTemperature(d, temp, temp - 10))
                    except ValueError:
                        pass

        historical_weather = HistoricalWeatherResult(
            start_date=date(2000, 1, 1),
            end_date=date(2019, 12, 31),
            daily_temperatures=temps,
        )

        calc = HeatMetricsCalculator()
        metrics = calc.calculate(historical_weather)

        assert isinstance(metrics, HeatMetrics)
        assert isinstance(metrics.extreme_heat_days, ExtremeHeatDays)
        assert isinstance(metrics.temperature_trend, TemperatureTrend)
        assert isinstance(metrics.heat_waves, list)
        assert metrics.data_quality == "partial"

    def test_finds_hottest_day(self):
        """Should identify the hottest day."""
        temps = [
            DailyTemperature(date(2023, 7, 1), 45.0, 30.0),
            DailyTemperature(date(2023, 7, 2), 52.0, 35.0),  # Hottest
            DailyTemperature(date(2023, 7, 3), 48.0, 32.0),
        ]

        historical_weather = HistoricalWeatherResult(daily_temperatures=temps)

        calc = HeatMetricsCalculator()
        metrics = calc.calculate(historical_weather)

        assert metrics.hottest_day is not None
        assert metrics.hottest_day.temp_max_celsius == 52.0
        assert metrics.hottest_day.date == date(2023, 7, 2)


class TestSingleton:
    """Tests for singleton pattern."""

    def test_get_heat_metrics_calculator_returns_same_instance(self):
        """Should return the same calculator instance."""
        calc1 = get_heat_metrics_calculator()
        calc2 = get_heat_metrics_calculator()

        assert calc1 is calc2

    def test_calculator_is_usable(self):
        """Should return a working calculator."""
        calc = get_heat_metrics_calculator()

        temps = [
            DailyTemperature(date(2023, 7, 1), 45.0, 30.0),
        ]
        result = calc.count_extreme_heat_days(temps)

        assert result.days_above_40c == 1
