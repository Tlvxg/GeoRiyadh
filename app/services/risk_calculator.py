"""Risk calculator for Heat Risk Score.

Implements:
- RISK-01: Calculate Heat Risk Score (0-100 scale)
- RISK-04: Urban Heat Island (UHI) adjustment via surface temperature
- RISK-05: Confidence score based on data quality
- RISK-06: Risk factor breakdown with weighted components
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.services.heat_metrics import (
        ExtremeHeatDays,
        HeatMetrics,
        HeatWave,
        TemperatureTrend,
    )
    from app.clients.sentinel_hub import SurfaceTemperatureResult


# Risk component weights (must sum to 1.0)
WEIGHTS = {
    "extreme_heat_frequency": 0.35,  # Days above thresholds
    "heat_wave_severity": 0.25,      # Heat wave frequency and duration
    "temperature_trend": 0.20,       # Warming rate
    "surface_temperature": 0.20,     # Current LST anomaly (UHI indicator)
}

# Health impact category thresholds
# (min_score, max_score): (display_name, risk_level)
HEALTH_CATEGORIES = {
    (0, 20): ("Low", "low"),
    (20, 40): ("Moderate", "moderate"),
    (40, 60): ("High", "high"),
    (60, 80): ("Very High", "very_high"),
    (80, 101): ("Extreme", "extreme"),
}

# Riyadh-specific benchmarks for normalization
# These represent typical ranges for Riyadh's climate
BENCHMARKS = {
    # Days above 45C per year (Riyadh typical range)
    "days_above_45c_low": 30,
    "days_above_45c_high": 90,

    # Heat waves per year
    "heat_waves_low": 2,
    "heat_waves_high": 8,

    # Warming trend (C/decade)
    "trend_low": 0.2,
    "trend_high": 0.6,

    # Surface temp anomaly (C above regional mean)
    "surface_anomaly_low": 0,
    "surface_anomaly_high": 5,
}

# Model version for tracking algorithm changes
MODEL_VERSION = "1.0.0"

# Riyadh summer mean LST (Land Surface Temperature) for anomaly calculation
RIYADH_SUMMER_MEAN_LST = 35.0


class RiskCalculator:
    """Calculates Heat Risk Score from climate metrics.

    Uses weighted component scoring to produce a 0-100 risk score,
    with breakdown by factor and confidence assessment.

    Example:
        calculator = get_risk_calculator()
        result = calculator.calculate_risk(heat_metrics, surface_temp)
    """

    def _normalize_to_score(
        self,
        value: float,
        low: float,
        high: float
    ) -> float:
        """Normalize a value to 0-100 scale using benchmarks.

        Values at or below 'low' map to 0.
        Values at or above 'high' map to 100.
        Values in between scale linearly.

        Args:
            value: The raw value to normalize
            low: Low benchmark (maps to score 0)
            high: High benchmark (maps to score 100)

        Returns:
            Normalized score clamped to [0, 100]
        """
        if high <= low:
            return 0.0

        normalized = (value - low) / (high - low) * 100
        return max(0.0, min(100.0, normalized))

    def _score_extreme_heat_frequency(
        self,
        extreme_heat_days: "ExtremeHeatDays"
    ) -> tuple[float, dict]:
        """Score based on extreme heat day frequency.

        Uses days above 45C as the primary metric since this is the
        most health-relevant threshold for Riyadh.

        Args:
            extreme_heat_days: ExtremeHeatDays from HeatMetrics

        Returns:
            Tuple of (score 0-100, breakdown dict)
        """
        # Primary metric: average days per year above 45C
        days_45c = extreme_heat_days.avg_days_above_45c_per_year

        score = self._normalize_to_score(
            days_45c,
            BENCHMARKS["days_above_45c_low"],
            BENCHMARKS["days_above_45c_high"]
        )

        breakdown = {
            "avg_days_above_45c_per_year": round(days_45c, 1),
            "days_above_40c_total": extreme_heat_days.days_above_40c,
            "days_above_45c_total": extreme_heat_days.days_above_45c,
            "days_above_48c_total": extreme_heat_days.days_above_48c,
            "days_above_50c_total": extreme_heat_days.days_above_50c,
            "total_days_analyzed": extreme_heat_days.total_days_analyzed,
            "raw_score": round(score, 1),
        }

        return score, breakdown

    def _score_heat_wave_severity(
        self,
        heat_waves: list["HeatWave"],
        years: int
    ) -> tuple[float, dict]:
        """Score based on heat wave frequency and intensity.

        Considers both annual frequency and average intensity of heat waves.

        Args:
            heat_waves: List of detected heat waves
            years: Number of years of data

        Returns:
            Tuple of (score 0-100, breakdown dict)
        """
        if years <= 0:
            return 0.0, {"waves_per_year": 0, "raw_score": 0}

        waves_per_year = len(heat_waves) / years

        # Primary score based on frequency
        score = self._normalize_to_score(
            waves_per_year,
            BENCHMARKS["heat_waves_low"],
            BENCHMARKS["heat_waves_high"]
        )

        # Calculate average duration and peak temp if waves exist
        if heat_waves:
            avg_duration = sum(w.duration_days for w in heat_waves) / len(heat_waves)
            max_peak = max(w.peak_temp_celsius for w in heat_waves)
            avg_peak = sum(w.peak_temp_celsius for w in heat_waves) / len(heat_waves)
        else:
            avg_duration = 0
            max_peak = 0
            avg_peak = 0

        breakdown = {
            "heat_wave_count": len(heat_waves),
            "waves_per_year": round(waves_per_year, 2),
            "avg_duration_days": round(avg_duration, 1),
            "max_peak_temp_celsius": round(max_peak, 1),
            "avg_peak_temp_celsius": round(avg_peak, 1),
            "raw_score": round(score, 1),
        }

        return score, breakdown

    def _score_temperature_trend(
        self,
        trend: "TemperatureTrend"
    ) -> tuple[float, dict]:
        """Score based on warming rate.

        Higher warming trends indicate accelerating climate risk.

        Args:
            trend: TemperatureTrend from HeatMetrics

        Returns:
            Tuple of (score 0-100, breakdown dict)
        """
        # Use absolute warming rate (cooling doesn't reduce risk from heat)
        warming_rate = abs(trend.warming_rate_per_decade)

        score = self._normalize_to_score(
            warming_rate,
            BENCHMARKS["trend_low"],
            BENCHMARKS["trend_high"]
        )

        breakdown = {
            "warming_rate_c_per_decade": round(trend.warming_rate_per_decade, 3),
            "baseline_avg_max_celsius": round(trend.baseline_avg_max, 1),
            "recent_avg_max_celsius": round(trend.recent_avg_max, 1),
            "years_analyzed": trend.years_analyzed,
            "trend_significant": trend.trend_significant,
            "raw_score": round(score, 1),
        }

        return score, breakdown

    def _score_surface_temperature(
        self,
        surface_temp: "SurfaceTemperatureResult | None",
        regional_mean: float = RIYADH_SUMMER_MEAN_LST
    ) -> tuple[float, dict]:
        """Score based on surface temperature anomaly.

        Surface temperature above regional mean indicates Urban Heat Island
        effect, increasing local heat risk.

        Args:
            surface_temp: SurfaceTemperatureResult or None if unavailable
            regional_mean: Regional summer mean LST (default: Riyadh's 35C)

        Returns:
            Tuple of (score 0-100, breakdown dict)
        """
        if surface_temp is None:
            return 0.0, {
                "surface_temp_celsius": None,
                "anomaly_celsius": None,
                "data_quality": "unavailable",
                "raw_score": 0,
            }

        anomaly = surface_temp.surface_temp_celsius - regional_mean

        score = self._normalize_to_score(
            anomaly,
            BENCHMARKS["surface_anomaly_low"],
            BENCHMARKS["surface_anomaly_high"]
        )

        breakdown = {
            "surface_temp_celsius": round(surface_temp.surface_temp_celsius, 1),
            "regional_mean_celsius": round(regional_mean, 1),
            "anomaly_celsius": round(anomaly, 1),
            "measurement_date": surface_temp.measurement_date.isoformat(),
            "data_quality": surface_temp.data_quality,
            "raw_score": round(score, 1),
        }

        return score, breakdown

    def _calculate_confidence(
        self,
        heat_metrics: "HeatMetrics",
        surface_temp: "SurfaceTemperatureResult | None"
    ) -> float:
        """Calculate confidence score (0.0-1.0).

        Confidence based on:
        - Historical data quality (primary factor)
        - Surface temperature availability and quality (secondary)

        Args:
            heat_metrics: HeatMetrics with data_quality field
            surface_temp: Optional surface temperature result

        Returns:
            Confidence score between 0.0 and 1.0
        """
        # Base confidence from historical data quality
        data_quality = heat_metrics.data_quality
        if data_quality == "good":
            confidence = 0.90  # 30+ years of data
        elif data_quality == "partial":
            confidence = 0.80  # 10-30 years of data
        else:
            confidence = 0.60  # <10 years of data

        # Bonus for surface temperature data
        if surface_temp is not None:
            confidence += 0.05  # +0.05 for having surface temp

            # Additional bonus for good quality surface temp
            if surface_temp.data_quality == "good":
                confidence += 0.05

        # Cap at 1.0
        return min(1.0, confidence)

    def _get_health_category(self, score: int) -> tuple[str, str]:
        """Map score to health impact category.

        Args:
            score: Risk score 0-100

        Returns:
            Tuple of (display_name, risk_level)
        """
        for (min_score, max_score), (display_name, risk_level) in HEALTH_CATEGORIES.items():
            if min_score <= score < max_score:
                return display_name, risk_level
        # Fallback for score >= 100
        return "Extreme", "extreme"

    def calculate_risk(
        self,
        heat_metrics: "HeatMetrics",
        surface_temp: "SurfaceTemperatureResult | None" = None
    ) -> "RiskAssessmentResult":
        """Calculate complete risk assessment.

        Orchestrates all component calculations, applies weights,
        and returns a comprehensive risk assessment result.

        Args:
            heat_metrics: HeatMetrics from HeatMetricsCalculator
            surface_temp: Optional surface temperature data from Sentinel Hub

        Returns:
            RiskAssessmentResult with score, category, breakdown, and confidence
        """
        # Get years analyzed for heat wave calculation
        years = heat_metrics.temperature_trend.years_analyzed
        if years <= 0:
            years = 1  # Prevent division by zero

        # Calculate each component score
        heat_score, heat_breakdown = self._score_extreme_heat_frequency(
            heat_metrics.extreme_heat_days
        )
        wave_score, wave_breakdown = self._score_heat_wave_severity(
            heat_metrics.heat_waves,
            years
        )
        trend_score, trend_breakdown = self._score_temperature_trend(
            heat_metrics.temperature_trend
        )
        surface_score, surface_breakdown = self._score_surface_temperature(
            surface_temp
        )

        # Calculate weighted final score
        weighted_sum = (
            heat_score * WEIGHTS["extreme_heat_frequency"]
            + wave_score * WEIGHTS["heat_wave_severity"]
            + trend_score * WEIGHTS["temperature_trend"]
            + surface_score * WEIGHTS["surface_temperature"]
        )

        # Round and clamp to [0, 100]
        final_score = int(round(max(0, min(100, weighted_sum))))

        # Map to health category
        health_impact_category, risk_level = self._get_health_category(final_score)

        # Calculate confidence
        confidence = self._calculate_confidence(heat_metrics, surface_temp)

        # Build comprehensive components breakdown
        components = {
            "extreme_heat_frequency": {
                "weight": WEIGHTS["extreme_heat_frequency"],
                "weighted_contribution": round(heat_score * WEIGHTS["extreme_heat_frequency"], 1),
                **heat_breakdown,
            },
            "heat_wave_severity": {
                "weight": WEIGHTS["heat_wave_severity"],
                "weighted_contribution": round(wave_score * WEIGHTS["heat_wave_severity"], 1),
                **wave_breakdown,
            },
            "temperature_trend": {
                "weight": WEIGHTS["temperature_trend"],
                "weighted_contribution": round(trend_score * WEIGHTS["temperature_trend"], 1),
                **trend_breakdown,
            },
            "surface_temperature": {
                "weight": WEIGHTS["surface_temperature"],
                "weighted_contribution": round(surface_score * WEIGHTS["surface_temperature"], 1),
                **surface_breakdown,
            },
            "data_quality": heat_metrics.data_quality,
        }

        return RiskAssessmentResult(
            score=final_score,
            risk_level=risk_level,
            health_impact_category=health_impact_category,
            confidence=round(confidence, 2),
            components=components,
            model_version=MODEL_VERSION,
        )


@dataclass
class RiskAssessmentResult:
    """Result of risk calculation.

    Contains the calculated risk score with full breakdown
    and metadata for audit purposes.

    Attributes:
        score: Risk score 0-100
        risk_level: 'low', 'moderate', 'high', 'very_high', 'extreme'
        health_impact_category: Human-readable category name
        confidence: Confidence in the assessment (0.0-1.0)
        components: Detailed breakdown of each component's contribution
        model_version: Version of the scoring algorithm used
    """
    score: int
    risk_level: str
    health_impact_category: str
    confidence: float
    components: dict[str, Any]
    model_version: str


# Module-level singleton
_calculator: RiskCalculator | None = None


def get_risk_calculator() -> RiskCalculator:
    """Get the singleton RiskCalculator instance."""
    global _calculator
    if _calculator is None:
        _calculator = RiskCalculator()
    return _calculator
