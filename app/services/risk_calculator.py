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
