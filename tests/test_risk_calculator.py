"""Tests for risk calculator.

Tests cover:
- RISK-01: 0-100 risk score calculation
- RISK-04: UHI adjustment via surface temperature
- RISK-05: Confidence level calculation
- RISK-06: Risk factors breakdown
"""

from dataclasses import dataclass
from datetime import date
from typing import Any

import pytest

from app.services.risk_calculator import (
    BENCHMARKS,
    HEALTH_CATEGORIES,
    MODEL_VERSION,
    WEIGHTS,
    RiskAssessmentResult,
    RiskCalculator,
    get_risk_calculator,
)


# Test data classes matching the real structures
@dataclass
class ExtremeHeatDays:
    """Extreme heat day counts at each threshold (test version)."""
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
    """Heat wave event (test version)."""
    start_date: date
    end_date: date
    duration_days: int
    peak_temp_celsius: float
    avg_temp_celsius: float


@dataclass
class TemperatureTrend:
    """Temperature trend (test version)."""
    warming_rate_per_decade: float
    baseline_avg_max: float
    recent_avg_max: float
    years_analyzed: int
    trend_significant: bool


@dataclass
class HeatMetrics:
    """Complete heat metrics (test version)."""
    extreme_heat_days: ExtremeHeatDays
    temperature_trend: TemperatureTrend
    heat_waves: list[HeatWave]
    hottest_day: Any
    data_quality: str


@dataclass
class SurfaceTemperatureResult:
    """Surface temperature result (test version)."""
    latitude: float
    longitude: float
    surface_temp_celsius: float
    measurement_date: date
    cloud_coverage: float | None = None
    data_quality: str = "unknown"


class TestWeightsAndConstants:
    """Tests for constants and weights."""

    def test_weights_sum_to_one(self):
        """Weights must sum to 1.0 for proper scoring."""
        assert sum(WEIGHTS.values()) == 1.0

    def test_health_categories_cover_full_range(self):
        """Health categories should cover 0-100."""
        ranges = list(HEALTH_CATEGORIES.keys())
        assert ranges[0][0] == 0
        assert ranges[-1][1] == 101  # >= 100 covered by last category

    def test_benchmarks_have_low_and_high(self):
        """Each benchmark should have both low and high values."""
        for key in ["days_above_45c", "heat_waves", "trend", "surface_anomaly"]:
            assert f"{key}_low" in BENCHMARKS
            assert f"{key}_high" in BENCHMARKS


class TestNormalization:
    """Tests for score normalization."""

    def test_normalize_at_low_benchmark_returns_zero(self):
        """Value at low benchmark should return 0."""
        calc = RiskCalculator()
        score = calc._normalize_to_score(30, 30, 90)
        assert score == 0.0

    def test_normalize_at_high_benchmark_returns_hundred(self):
        """Value at high benchmark should return 100."""
        calc = RiskCalculator()
        score = calc._normalize_to_score(90, 30, 90)
        assert score == 100.0

    def test_normalize_below_low_clamps_to_zero(self):
        """Value below low benchmark should clamp to 0."""
        calc = RiskCalculator()
        score = calc._normalize_to_score(10, 30, 90)
        assert score == 0.0

    def test_normalize_above_high_clamps_to_hundred(self):
        """Value above high benchmark should clamp to 100."""
        calc = RiskCalculator()
        score = calc._normalize_to_score(150, 30, 90)
        assert score == 100.0

    def test_normalize_midpoint_returns_fifty(self):
        """Value at midpoint should return 50."""
        calc = RiskCalculator()
        score = calc._normalize_to_score(60, 30, 90)  # Midpoint of 30-90
        assert score == 50.0

    def test_normalize_handles_equal_bounds(self):
        """Should handle edge case where low equals high."""
        calc = RiskCalculator()
        score = calc._normalize_to_score(50, 50, 50)
        assert score == 0.0  # Avoid division by zero


class TestExtremeHeatScoring:
    """Tests for extreme heat frequency scoring."""

    def test_low_heat_days_gives_low_score(self):
        """Few extreme heat days should give low score."""
        calc = RiskCalculator()
        extreme = ExtremeHeatDays(
            days_above_40c=100,
            days_above_45c=50,
            days_above_48c=10,
            days_above_50c=1,
            total_days_analyzed=3650,  # 10 years
            avg_days_above_40c_per_year=10,
            avg_days_above_45c_per_year=5,  # Below low benchmark of 30
            avg_days_above_48c_per_year=1,
            avg_days_above_50c_per_year=0.1,
        )

        score, breakdown = calc._score_extreme_heat_frequency(extreme)

        assert score == 0.0  # Below low benchmark
        assert "avg_days_above_45c_per_year" in breakdown
        assert breakdown["raw_score"] == 0.0

    def test_high_heat_days_gives_high_score(self):
        """Many extreme heat days should give high score."""
        calc = RiskCalculator()
        extreme = ExtremeHeatDays(
            days_above_40c=3000,
            days_above_45c=1800,
            days_above_48c=600,
            days_above_50c=100,
            total_days_analyzed=3650,
            avg_days_above_40c_per_year=300,
            avg_days_above_45c_per_year=180,  # Above high benchmark of 90
            avg_days_above_48c_per_year=60,
            avg_days_above_50c_per_year=10,
        )

        score, breakdown = calc._score_extreme_heat_frequency(extreme)

        assert score == 100.0  # Above high benchmark
        assert breakdown["raw_score"] == 100.0


class TestHeatWaveScoring:
    """Tests for heat wave severity scoring."""

    def test_no_heat_waves_gives_zero_score(self):
        """No heat waves should give zero score."""
        calc = RiskCalculator()
        score, breakdown = calc._score_heat_wave_severity([], years=10)

        assert score == 0.0
        assert breakdown["heat_wave_count"] == 0
        assert breakdown["waves_per_year"] == 0.0

    def test_many_heat_waves_gives_high_score(self):
        """Many heat waves per year should give high score."""
        calc = RiskCalculator()
        waves = [
            HeatWave(date(2023, 7, 1), date(2023, 7, 5), 5, 50.0, 48.0)
            for _ in range(100)  # 100 heat waves
        ]
        score, breakdown = calc._score_heat_wave_severity(waves, years=10)

        assert score == 100.0  # 10 waves/year is above high benchmark
        assert breakdown["heat_wave_count"] == 100
        assert breakdown["waves_per_year"] == 10.0

    def test_breakdown_includes_intensity_metrics(self):
        """Breakdown should include duration and peak temp."""
        calc = RiskCalculator()
        waves = [
            HeatWave(date(2023, 7, 1), date(2023, 7, 5), 5, 52.0, 48.0),
            HeatWave(date(2023, 8, 1), date(2023, 8, 3), 3, 49.0, 47.0),
        ]
        score, breakdown = calc._score_heat_wave_severity(waves, years=1)

        assert breakdown["avg_duration_days"] == 4.0  # (5+3)/2
        assert breakdown["max_peak_temp_celsius"] == 52.0
        assert breakdown["avg_peak_temp_celsius"] == 50.5  # (52+49)/2

    def test_zero_years_returns_zero_score(self):
        """Zero years should return zero score without error."""
        calc = RiskCalculator()
        score, breakdown = calc._score_heat_wave_severity([], years=0)

        assert score == 0.0


class TestTemperatureTrendScoring:
    """Tests for temperature trend scoring."""

    def test_low_warming_gives_low_score(self):
        """Low warming rate should give low score."""
        calc = RiskCalculator()
        trend = TemperatureTrend(
            warming_rate_per_decade=0.1,  # Below low benchmark
            baseline_avg_max=42.0,
            recent_avg_max=42.3,
            years_analyzed=30,
            trend_significant=True,
        )

        score, breakdown = calc._score_temperature_trend(trend)

        assert score == 0.0  # Below low benchmark of 0.2
        assert breakdown["warming_rate_c_per_decade"] == 0.1

    def test_high_warming_gives_high_score(self):
        """High warming rate should give high score."""
        calc = RiskCalculator()
        trend = TemperatureTrend(
            warming_rate_per_decade=0.8,  # Above high benchmark
            baseline_avg_max=40.0,
            recent_avg_max=42.4,
            years_analyzed=30,
            trend_significant=True,
        )

        score, breakdown = calc._score_temperature_trend(trend)

        assert score == 100.0
        assert breakdown["trend_significant"] is True

    def test_negative_trend_uses_absolute_value(self):
        """Cooling trend should use absolute value for risk."""
        calc = RiskCalculator()
        trend = TemperatureTrend(
            warming_rate_per_decade=-0.5,  # Strong cooling
            baseline_avg_max=45.0,
            recent_avg_max=43.5,
            years_analyzed=30,
            trend_significant=True,
        )

        score, breakdown = calc._score_temperature_trend(trend)

        # Absolute value 0.5 normalized between 0.2 and 0.6 = 75%
        assert 70 <= score <= 80
        assert breakdown["warming_rate_c_per_decade"] == -0.5


class TestSurfaceTemperatureScoring:
    """Tests for surface temperature scoring."""

    def test_none_surface_temp_gives_zero_score(self):
        """Missing surface temp should give zero score."""
        calc = RiskCalculator()
        score, breakdown = calc._score_surface_temperature(None)

        assert score == 0.0
        assert breakdown["surface_temp_celsius"] is None
        assert breakdown["data_quality"] == "unavailable"

    def test_high_anomaly_gives_high_score(self):
        """High temperature anomaly should give high score."""
        calc = RiskCalculator()
        surface_temp = SurfaceTemperatureResult(
            latitude=24.7,
            longitude=46.7,
            surface_temp_celsius=45.0,  # 10C above mean of 35
            measurement_date=date(2023, 7, 15),
            data_quality="good",
        )

        score, breakdown = calc._score_surface_temperature(surface_temp)

        assert score == 100.0  # 10C anomaly is above 5C high benchmark
        assert breakdown["anomaly_celsius"] == 10.0

    def test_at_regional_mean_gives_zero_score(self):
        """Temperature at regional mean should give zero score."""
        calc = RiskCalculator()
        surface_temp = SurfaceTemperatureResult(
            latitude=24.7,
            longitude=46.7,
            surface_temp_celsius=35.0,  # Equal to mean
            measurement_date=date(2023, 7, 15),
            data_quality="good",
        )

        score, breakdown = calc._score_surface_temperature(surface_temp)

        assert score == 0.0
        assert breakdown["anomaly_celsius"] == 0.0


class TestConfidenceCalculation:
    """Tests for confidence score calculation."""

    def test_good_data_quality_gives_high_confidence(self):
        """Good data quality should give high confidence."""
        calc = RiskCalculator()
        metrics = HeatMetrics(
            extreme_heat_days=None,
            temperature_trend=None,
            heat_waves=[],
            hottest_day=None,
            data_quality="good",
        )

        confidence = calc._calculate_confidence(metrics, None)

        assert confidence == 0.90

    def test_partial_data_quality_gives_medium_confidence(self):
        """Partial data quality should give medium confidence."""
        calc = RiskCalculator()
        metrics = HeatMetrics(
            extreme_heat_days=None,
            temperature_trend=None,
            heat_waves=[],
            hottest_day=None,
            data_quality="partial",
        )

        confidence = calc._calculate_confidence(metrics, None)

        assert confidence == 0.80

    def test_insufficient_data_gives_low_confidence(self):
        """Insufficient data should give low confidence."""
        calc = RiskCalculator()
        metrics = HeatMetrics(
            extreme_heat_days=None,
            temperature_trend=None,
            heat_waves=[],
            hottest_day=None,
            data_quality="insufficient",
        )

        confidence = calc._calculate_confidence(metrics, None)

        assert confidence == 0.60

    def test_surface_temp_adds_confidence(self):
        """Having surface temp should add 0.05 to confidence."""
        calc = RiskCalculator()
        metrics = HeatMetrics(
            extreme_heat_days=None,
            temperature_trend=None,
            heat_waves=[],
            hottest_day=None,
            data_quality="good",
        )
        surface_temp = SurfaceTemperatureResult(
            latitude=24.7,
            longitude=46.7,
            surface_temp_celsius=40.0,
            measurement_date=date(2023, 7, 15),
            data_quality="partial",
        )

        confidence = calc._calculate_confidence(metrics, surface_temp)

        assert abs(confidence - 0.95) < 0.001  # 0.90 + 0.05 (allow float tolerance)

    def test_good_surface_temp_quality_adds_more_confidence(self):
        """Good surface temp quality should add another 0.05."""
        calc = RiskCalculator()
        metrics = HeatMetrics(
            extreme_heat_days=None,
            temperature_trend=None,
            heat_waves=[],
            hottest_day=None,
            data_quality="good",
        )
        surface_temp = SurfaceTemperatureResult(
            latitude=24.7,
            longitude=46.7,
            surface_temp_celsius=40.0,
            measurement_date=date(2023, 7, 15),
            data_quality="good",
        )

        confidence = calc._calculate_confidence(metrics, surface_temp)

        assert confidence == 1.0  # 0.90 + 0.05 + 0.05, capped at 1.0


class TestHealthCategoryMapping:
    """Tests for health category mapping."""

    def test_score_0_is_low(self):
        """Score 0 should map to Low."""
        calc = RiskCalculator()
        display, level = calc._get_health_category(0)
        assert display == "Low"
        assert level == "low"

    def test_score_19_is_low(self):
        """Score 19 should map to Low."""
        calc = RiskCalculator()
        display, level = calc._get_health_category(19)
        assert display == "Low"
        assert level == "low"

    def test_score_20_is_moderate(self):
        """Score 20 should map to Moderate."""
        calc = RiskCalculator()
        display, level = calc._get_health_category(20)
        assert display == "Moderate"
        assert level == "moderate"

    def test_score_40_is_high(self):
        """Score 40 should map to High."""
        calc = RiskCalculator()
        display, level = calc._get_health_category(40)
        assert display == "High"
        assert level == "high"

    def test_score_60_is_very_high(self):
        """Score 60 should map to Very High."""
        calc = RiskCalculator()
        display, level = calc._get_health_category(60)
        assert display == "Very High"
        assert level == "very_high"

    def test_score_80_is_extreme(self):
        """Score 80 should map to Extreme."""
        calc = RiskCalculator()
        display, level = calc._get_health_category(80)
        assert display == "Extreme"
        assert level == "extreme"

    def test_score_100_is_extreme(self):
        """Score 100 should map to Extreme."""
        calc = RiskCalculator()
        display, level = calc._get_health_category(100)
        assert display == "Extreme"
        assert level == "extreme"


class TestCalculateRisk:
    """Tests for the main calculate_risk method."""

    def _create_test_metrics(
        self,
        days_45c_per_year: float = 60.0,
        warming_rate: float = 0.4,
        num_waves: int = 5,
        data_quality: str = "good"
    ) -> HeatMetrics:
        """Create test HeatMetrics with controllable parameters."""
        extreme = ExtremeHeatDays(
            days_above_40c=1000,
            days_above_45c=600,
            days_above_48c=200,
            days_above_50c=20,
            total_days_analyzed=3650,
            avg_days_above_40c_per_year=100,
            avg_days_above_45c_per_year=days_45c_per_year,
            avg_days_above_48c_per_year=20,
            avg_days_above_50c_per_year=2,
        )

        trend = TemperatureTrend(
            warming_rate_per_decade=warming_rate,
            baseline_avg_max=42.0,
            recent_avg_max=42.0 + warming_rate * 3,
            years_analyzed=30,
            trend_significant=True,
        )

        waves = [
            HeatWave(date(2023, 7, (i % 28) + 1), date(2023, 7, (i % 28) + 1), 4, 50.0, 48.0)
            for i in range(num_waves)
        ]

        return HeatMetrics(
            extreme_heat_days=extreme,
            temperature_trend=trend,
            heat_waves=waves,
            hottest_day=None,
            data_quality=data_quality,
        )

    def test_returns_valid_score_range(self):
        """Score should be between 0 and 100."""
        calc = RiskCalculator()
        metrics = self._create_test_metrics()

        result = calc.calculate_risk(metrics)

        assert 0 <= result.score <= 100

    def test_returns_all_fields(self):
        """Result should have all required fields."""
        calc = RiskCalculator()
        metrics = self._create_test_metrics()

        result = calc.calculate_risk(metrics)

        assert isinstance(result.score, int)
        assert result.risk_level in ["low", "moderate", "high", "very_high", "extreme"]
        assert result.health_impact_category in ["Low", "Moderate", "High", "Very High", "Extreme"]
        assert 0.0 <= result.confidence <= 1.0
        assert result.model_version == MODEL_VERSION
        assert "extreme_heat_frequency" in result.components
        assert "heat_wave_severity" in result.components
        assert "temperature_trend" in result.components
        assert "surface_temperature" in result.components

    def test_components_have_weights(self):
        """Each component should have weight and weighted contribution."""
        calc = RiskCalculator()
        metrics = self._create_test_metrics()

        result = calc.calculate_risk(metrics)

        for key in ["extreme_heat_frequency", "heat_wave_severity", "temperature_trend", "surface_temperature"]:
            assert "weight" in result.components[key]
            assert "weighted_contribution" in result.components[key]
            assert result.components[key]["weight"] == WEIGHTS[key]

    def test_weighted_contributions_sum_to_score(self):
        """Weighted contributions should approximately sum to final score."""
        calc = RiskCalculator()
        metrics = self._create_test_metrics()

        result = calc.calculate_risk(metrics)

        total = sum(
            result.components[key]["weighted_contribution"]
            for key in ["extreme_heat_frequency", "heat_wave_severity", "temperature_trend", "surface_temperature"]
        )

        # Allow for rounding differences
        assert abs(total - result.score) <= 2

    def test_low_risk_scenario(self):
        """Low risk inputs should give low score."""
        calc = RiskCalculator()
        metrics = self._create_test_metrics(
            days_45c_per_year=10,  # Very low
            warming_rate=0.1,  # Minimal
            num_waves=1,  # Few heat waves
        )

        result = calc.calculate_risk(metrics)

        assert result.score < 20
        assert result.risk_level == "low"

    def test_high_risk_scenario(self):
        """High risk inputs should give high score."""
        calc = RiskCalculator()
        metrics = self._create_test_metrics(
            days_45c_per_year=150,  # Very high
            warming_rate=0.8,  # High warming
            num_waves=100,  # Many heat waves
        )
        surface_temp = SurfaceTemperatureResult(
            latitude=24.7,
            longitude=46.7,
            surface_temp_celsius=45.0,  # Hot
            measurement_date=date(2023, 7, 15),
            data_quality="good",
        )

        result = calc.calculate_risk(metrics, surface_temp)

        assert result.score > 80
        assert result.risk_level == "extreme"

    def test_missing_surface_temp_handled(self):
        """Missing surface temp should be handled gracefully."""
        calc = RiskCalculator()
        metrics = self._create_test_metrics()

        result = calc.calculate_risk(metrics, surface_temp=None)

        assert result.components["surface_temperature"]["raw_score"] == 0
        assert result.components["surface_temperature"]["data_quality"] == "unavailable"


class TestSingleton:
    """Tests for singleton pattern."""

    def test_get_risk_calculator_returns_same_instance(self):
        """Should return the same calculator instance."""
        calc1 = get_risk_calculator()
        calc2 = get_risk_calculator()

        assert calc1 is calc2

    def test_calculator_is_usable(self):
        """Should return a working calculator."""
        calc = get_risk_calculator()

        # Create minimal test data
        extreme = ExtremeHeatDays(
            days_above_40c=100,
            days_above_45c=50,
            days_above_48c=10,
            days_above_50c=1,
            total_days_analyzed=365,
            avg_days_above_40c_per_year=100,
            avg_days_above_45c_per_year=50,
            avg_days_above_48c_per_year=10,
            avg_days_above_50c_per_year=1,
        )

        score, breakdown = calc._score_extreme_heat_frequency(extreme)
        assert isinstance(score, float)
        assert isinstance(breakdown, dict)
