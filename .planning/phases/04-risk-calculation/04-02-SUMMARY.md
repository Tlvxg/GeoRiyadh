# Phase 4 Plan 2: Risk Score Algorithm and Health Categories Summary

**One-liner:** RiskCalculator with weighted component scoring (0.35 heat/0.25 wave/0.20 trend/0.20 surface), health category mapping, and confidence-based data quality assessment.

## What Was Built

### RiskCalculator (`app/services/risk_calculator.py`)
- **Component scoring methods:** Four scorers normalize raw metrics to 0-100 scale
  - `_score_extreme_heat_frequency()` - Uses days above 45C/year
  - `_score_heat_wave_severity()` - Uses waves per year
  - `_score_temperature_trend()` - Uses C/decade warming rate
  - `_score_surface_temperature()` - Uses LST anomaly above regional mean
- **Weighted aggregation:** Final score = sum of (component_score * weight)
- **Health category mapping:** Score mapped to Low/Moderate/High/Very High/Extreme
- **Confidence calculation:** 0.60-1.0 based on data quality and surface temp availability
- **RiskAssessmentResult dataclass:** Complete output with breakdown

### RiskAssessmentRepository (`app/repositories/risk_assessment.py`)
- `save()` - Persist assessment to database
- `find_by_property()` - Get latest assessment with optional TTL
- `find_by_id()` - Get specific assessment
- `list_by_property()` - Get assessment history

### RiskAssessmentService (`app/services/risk_assessment.py`)
- `assess_property()` - Full workflow: fetch climate data, calculate metrics, score, store
- `calculate_risk_only()` - Stateless calculation for testing/preview
- Caching support with configurable TTL

### Test Suite (`tests/test_risk_calculator.py`)
- 42 comprehensive tests covering:
  - Weight and constant validation
  - Normalization edge cases
  - Each component scorer in isolation
  - Confidence calculation scenarios
  - Health category boundary values
  - Full calculate_risk integration
  - Low/high risk scenarios

## Key Files

| File | Purpose |
|------|---------|
| `app/services/risk_calculator.py` | Core scoring algorithm with WEIGHTS, BENCHMARKS, HEALTH_CATEGORIES |
| `app/services/risk_assessment.py` | Orchestration service for full workflow |
| `app/repositories/risk_assessment.py` | Database operations for risk_assessments table |
| `tests/test_risk_calculator.py` | Comprehensive test suite (42 tests) |
| `app/services/__init__.py` | Updated exports |
| `app/repositories/__init__.py` | Updated exports |

## Decisions Made

| Decision | Rationale |
|----------|-----------|
| Weighted component scoring (35/25/20/20) | Heat frequency most health-relevant, surface temp optional |
| Riyadh-specific benchmarks | 45C threshold common, 30-90 days/year typical range |
| Linear normalization | Simple, interpretable, easy to adjust |
| Confidence based on data quality | More data = more confidence (0.60-0.90 base + bonuses) |
| Absolute warming rate for trend | Both warming and cooling trends indicate climate variability |

## Requirements Delivered

| Requirement | Implementation |
|-------------|---------------|
| RISK-01: 0-100 risk score | `calculate_risk()` returns clamped integer score |
| RISK-02: Extreme heat days | Via `HeatMetrics.extreme_heat_days` from 04-01 |
| RISK-03: Temperature trend | Via `HeatMetrics.temperature_trend` from 04-01 |
| RISK-04: Health impact category | `HEALTH_CATEGORIES` mapping (Low/Moderate/High/Very High/Extreme) |
| RISK-05: Risk factor breakdown | `components` dict with all weighted contributions |
| RISK-06: Confidence level | `_calculate_confidence()` returns 0.0-1.0 |
| RISK-07: Heat wave detection | Via `HeatMetrics.heat_waves` from 04-01 |

## Verification Results

```
python -m pytest tests/test_risk_calculator.py tests/test_heat_metrics.py -v
66 passed in 0.55s
```

- Score calculation produces 0-100 integer
- Health categories map correctly at boundaries
- Confidence varies based on data quality
- Component breakdown includes all weighted factors
- Missing surface temp handled gracefully (scores 0)
- RiskAssessment domain model populated correctly

## Deviations from Plan

None - plan executed exactly as written.

## Commits

| Commit | Description |
|--------|-------------|
| 1c18b22 | feat(04-02): define risk calculation constants and weights |
| e0a2b17 | feat(04-02): implement component score calculations |
| fd7700d | feat(04-02): implement confidence score calculation |
| ae36d17 | feat(04-02): implement main calculate_risk method |
| ca57734 | feat(04-02): create RiskAssessmentService and tests |
| e663bd6 | feat(04-02): update package exports and verify integration |

## Next Phase Readiness

Phase 4 complete. Ready for Phase 5 (API Endpoints).

**Prerequisites met:**
- Risk calculation algorithm complete and tested
- All RISK requirements (01-07) delivered
- RiskAssessment domain model populated correctly
- Services exported and available for API layer

**Dependencies provided for Phase 5:**
- `get_risk_assessment_service()` for assess_property workflow
- `RiskAssessment` domain model for API responses
- `RiskAssessmentResult` for structured scoring output

## Duration

Start: 2026-01-21T15:35:56Z
End: 2026-01-21T15:41:41Z
Duration: ~6 minutes
