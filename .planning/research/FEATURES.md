# Features Research: Heat Risk Score API

**Researched:** 2026-01-20
**Domain:** Climate Risk Assessment / Extreme Heat
**Confidence:** HIGH (based on First Street, ClimateCheck, Jupiter Intelligence documentation)

---

## Executive Summary

Heat risk assessment products from industry leaders (First Street, ClimateCheck, Jupiter Intelligence) converge on a consistent set of core metrics and features. For a Heat Risk Score API targeting Riyadh properties, the MVP must deliver: a normalized risk score, extreme heat day counts at multiple temperature thresholds, trend analysis over time, and clear health impact categorization. The 0-100 scale (ClimateCheck) or 1-10 scale (First Street) are both industry-accepted; a 0-100 scale provides more granularity for a single-hazard focused API.

**Key insight for Riyadh:** Standard US/European thresholds (35C/95F for "extreme") are *baseline normal* in Riyadh summers. The system must use locally-calibrated thresholds appropriate for a 45C+ climate.

---

## Industry Standard Heat Risk Metrics

These metrics are used across First Street, ClimateCheck, Jupiter Intelligence, and other climate risk platforms.

### Core Temperature Metrics

| Metric | Description | Industry Usage | Source |
|--------|-------------|----------------|--------|
| **Extreme Heat Days** | Count of days exceeding temperature threshold | Universal | First Street, ClimateCheck, Jupiter |
| **Heat Index / "Feels Like"** | Combined temperature + humidity | First Street primary metric | NWS, First Street |
| **Wet Bulb Temperature** | Temperature accounting for evaporative cooling limit | ClimateCheck, academic research | ClimateCheck, MIT studies |
| **Dry Bulb Temperature** | Ambient air temperature | ClimateCheck, standard weather | Universal |
| **Land Surface Temperature (LST)** | Satellite-derived ground temperature | Urban heat island analysis | Sentinel Hub, Landsat |

### Standard Temperature Thresholds (US-centric)

| Category | Threshold | Health Impact | Source |
|----------|-----------|---------------|--------|
| Health Caution | 80F / 27C | Fatigue possible | First Street, NWS |
| Extreme Caution | 90F / 32C | Heat cramps, exhaustion possible | NWS |
| Dangerous | 100-103F / 38-40C | Heat exhaustion likely | First Street, NWS |
| Extreme Danger | 125F+ / 52C+ | Heat stroke, life-threatening | NWS |

### Time-Based Metrics

| Metric | Description | Industry Usage |
|--------|-------------|----------------|
| **Cooling Degree Days (CDD)** | Cumulative degrees above 65F/18C | Energy cost modeling |
| **Heat Wave Duration** | Consecutive days above threshold | Jupiter Intelligence |
| **Nighttime Minimum** | Overnight low temperatures | NWS HeatRisk (critical for recovery) |
| **30-Year Projection** | Future risk under climate scenarios | First Street, ClimateCheck |

### Comparative/Benchmark Metrics

| Metric | Description | Industry Usage |
|--------|-------------|----------------|
| **Percentile Ranking** | Risk relative to region/country | ClimateCheck (1-100 scale) |
| **Historical Baseline** | Comparison to 1980-2005 average | ClimateCheck |
| **Local Hot Days** | Days in top 2% of historical temps | First Street |
| **Heat Trend** | Change in score over time period | Jupiter Intelligence |

---

## Table Stakes Features

**Must have for MVP credibility.** Without these, the API lacks value compared to free weather data.

### 1. Normalized Heat Risk Score (0-100)

**What:** Single numeric score summarizing overall heat risk for a property location.

**Industry standard:**
- ClimateCheck: 1-100 scale (higher = more risk)
- First Street: 1-10 scale (1 = minimal, 10 = extreme)

**Complexity:** MEDIUM
- Requires weighting multiple factors
- Must be explainable/defensible
- Needs calibration against industry benchmarks

**Recommendation:** Use 0-100 scale for granularity. Clear thresholds:
- 0-20: Low risk
- 21-40: Moderate risk
- 41-60: High risk
- 61-80: Very high risk
- 81-100: Extreme risk

### 2. Extreme Heat Day Counts

**What:** Number of days per year exceeding defined temperature thresholds.

**Industry standard:**
- First Street: "Dangerous Days" (>100F/38C), "Health Caution Days" (>80F/27C)
- ClimateCheck: Days exceeding top 2% historical threshold
- Jupiter: Days above 35C (customizable thresholds)

**Complexity:** LOW
- Direct calculation from weather data
- Multiple thresholds needed

**Riyadh-specific thresholds (CRITICAL):**
| Threshold | Description | Rationale |
|-----------|-------------|-----------|
| >40C (104F) | Hot days | Common summer baseline |
| >45C (113F) | Very hot days | Significant health risk |
| >48C (118F) | Extreme days | Dangerous exposure |
| >50C (122F) | Record-breaking | Near habitability limit |

### 3. Temperature Trend Analysis

**What:** How heat metrics are changing over historical period (e.g., 40-year trend).

**Industry standard:**
- Jupiter: "Heat Trend" metric showing change over time
- ClimateCheck: Historical (1980-2005) vs projected (2050)
- First Street: Current vs 30-year projection

**Complexity:** MEDIUM
- Requires statistical trend calculation
- Linear regression or similar analysis
- Confidence intervals helpful

**Metrics to include:**
- Average annual temperature trend (C/decade)
- Extreme heat days trend (days/decade)
- Direction: Increasing/Stable/Decreasing

### 4. Risk Factor Breakdown

**What:** Transparency into what contributes to the score.

**Industry standard:**
- First Street: Shows current temp, projected temp, contributing factors
- ClimateCheck: Separates dry bulb vs wet bulb risk

**Complexity:** LOW
- Present underlying metrics that feed into score
- No additional calculation needed

**Required breakdown:**
- Current annual extreme heat days
- Temperature trend magnitude
- Baseline comparison (hotter/cooler than historical)

### 5. Health Impact Categorization

**What:** Translation of technical metrics into health risk levels.

**Industry standard:**
- NWS HeatRisk: 0-4 scale with health guidance
- First Street: Health Caution / Dangerous / Extreme Danger days
- OSHA: Work/rest ratios by heat index

**Complexity:** LOW
- Mapping temperature thresholds to health categories
- Based on established NWS/OSHA guidelines

**Categories:**
| Level | Meaning | Action |
|-------|---------|--------|
| Minimal | Normal conditions | No special precautions |
| Moderate | Some risk for sensitive groups | Limit prolonged exposure |
| High | Risk for general population | Reduce outdoor activity |
| Very High | Significant health risk | Avoid outdoor exposure |
| Extreme | Life-threatening | Emergency conditions |

---

## Nice to Have (Post-MVP)

**Adds value but can wait for v1.1+.** These features differentiate premium products.

### 1. Future Projections (2030, 2050)

**What:** Projected heat risk under climate change scenarios.

**Industry standard:**
- ClimateCheck: Projects to 2050 using CMIP5/LOCA
- First Street: 30-year projections using RCP 4.5
- Jupiter: Multiple time horizons and scenarios

**Complexity:** HIGH
- Requires climate model data (CMIP6, downscaled)
- Multiple emissions scenarios (SSP2-4.5, SSP5-8.5)
- Significant data storage/processing

**Why defer:** Core value is current/historical analysis. Projections add complexity and uncertainty that can distract from MVP validation.

### 2. Cooling Cost Estimates

**What:** Estimated annual cooling energy cost based on heat exposure.

**Industry standard:**
- First Street: Includes cooling cost estimates in Heat Factor
- Climate Central: Reports on CDD and cooling demand

**Complexity:** MEDIUM-HIGH
- Requires Cooling Degree Days calculation
- Building type/size assumptions
- Energy price data

**Why defer:** Useful but requires additional data sources and assumptions. Focus MVP on risk assessment, not financial modeling.

### 3. Urban Heat Island Adjustment

**What:** Property-level adjustment for urban vs rural heat differences.

**Industry standard:**
- First Street: Factors in "urbanization" and "distance to water"
- Sentinel Hub: LST data at 100m resolution for UHI detection

**Complexity:** HIGH
- Requires high-resolution satellite LST data
- Land cover classification
- Property-specific adjustments

**Why defer:** Sentinel Hub LST can be integrated later. MVP can use weather station data which already reflects some urban effects.

### 4. Humidity/Wet Bulb Temperature

**What:** Combined heat-humidity stress metric critical for Gulf region.

**Industry standard:**
- ClimateCheck: Includes wet bulb analysis
- MIT/Academic: Wet bulb >35C = unsurvivable threshold
- Gulf research: Evening humid-heat maxima along coast

**Complexity:** MEDIUM
- Requires humidity data alongside temperature
- Wet bulb calculation from temp + humidity
- Critical for coastal/humid areas

**Why defer for Riyadh MVP:** Riyadh is inland desert with low humidity. Dry bulb temperature is primary concern. Wet bulb becomes critical for Jeddah/coastal expansion.

### 5. Nighttime Temperature Analysis

**What:** Overnight minimum temperatures affecting recovery from daytime heat.

**Industry standard:**
- NWS HeatRisk: Uses overnight lows in risk calculation
- First Street: "Hottest month" includes both highs and humidity

**Complexity:** LOW-MEDIUM
- Data available from Open-Meteo
- Adds another dimension to analysis

**Why defer:** Important for health risk but adds complexity. MVP can focus on daytime maximums.

### 6. Property-Level LST (Satellite)

**What:** Actual measured surface temperature at property location from satellite.

**Industry standard:**
- Sentinel Hub: 100m resolution LST
- First Street: Uses surface temperature in model

**Complexity:** MEDIUM
- Sentinel Hub API integration
- Cloud-free image selection
- Seasonal averaging

**Why include in scope but simplify:** You have Sentinel Hub in your data sources. Provide as supplementary data point, not primary score driver.

### 7. Heat Wave Frequency/Duration

**What:** Number and length of consecutive extreme heat periods.

**Industry standard:**
- Jupiter: "Relative heat wave" metric (3+ days above 95th percentile)
- WMO: Heat wave = 5+ consecutive days >5C above normal

**Complexity:** MEDIUM
- Requires consecutive day analysis
- Definition varies by region

**Why defer:** Adds nuance but not essential for property-level MVP.

---

## Anti-Features (Don't Build)

**Deliberately exclude from MVP.** These add complexity without proportional value for Riyadh use case.

### 1. Multi-Hazard Assessment

**What:** Combined flood, fire, wind, heat scores.

**Why NOT:**
- First Street and ClimateCheck do this, but it's their core business
- Riyadh has minimal flood/fire risk
- Focus on doing heat *exceptionally well*

**Build instead:** Single-hazard excellence. Let users integrate with other risk sources if needed.

### 2. Insurance/Financial Loss Modeling

**What:** Projected financial losses from heat damage.

**Why NOT:**
- Requires building characteristics, insurance data
- High liability risk if estimates are wrong
- ClimateCheck/Jupiter charge enterprise pricing for this

**Build instead:** Provide risk scores that insurers can use with their own models.

### 3. Real-Time Heat Alerts

**What:** Push notifications when dangerous heat conditions occur.

**Why NOT:**
- Requires real-time monitoring infrastructure
- Operational burden (uptime, alerting)
- Free from meteorological services (NCM Saudi Arabia)

**Build instead:** Historical/trend analysis that weather services don't provide.

### 4. Global Coverage

**What:** Heat risk for any location worldwide.

**Why NOT:**
- Massive data requirements
- Competition with well-funded players (First Street, Jupiter)
- Dilutes Riyadh expertise

**Build instead:** Deep Riyadh/Saudi expertise. Expand regionally later.

### 5. Indoor Temperature Modeling

**What:** Estimated indoor temperatures based on building characteristics.

**Why NOT:**
- Requires building data (insulation, AC, etc.)
- Complex thermal modeling
- Not available from satellite/weather data

**Build instead:** Outdoor exposure risk. Indoor is property owner's responsibility.

### 6. Personalized Health Risk

**What:** Risk adjusted for individual health conditions (age, medications).

**Why NOT:**
- Medical/liability concerns
- Requires health data
- Out of scope for property API

**Build instead:** General health impact categories. Let healthcare providers personalize.

### 7. Carbon Footprint / Emissions Data

**What:** Property's contribution to climate change.

**Why NOT:**
- Different domain (mitigation vs adaptation)
- Requires energy usage data
- ClimateCheck and others don't include this in heat risk

**Build instead:** Stay focused on heat exposure risk.

---

## Riyadh-Specific Considerations

**Critical factors for a Riyadh-focused heat risk system.**

### Temperature Context

| Fact | Implication |
|------|-------------|
| Riyadh regularly exceeds 45C in summer | Standard "extreme heat" thresholds (35C/95F) are meaningless |
| Record temperatures approaching 50C | Must model tail risk at 48-52C range |
| 4+ months of 40C+ weather | "Extreme heat days" count would be 100+ using US thresholds |
| Warming trend: +0.85C/decade | Among fastest-warming cities globally |

### Threshold Calibration

**Standard US thresholds do NOT apply:**

| US Threshold | Riyadh Reality | Recommended Riyadh Threshold |
|--------------|----------------|------------------------------|
| >35C (95F) "Hot" | Normal summer | Ignore this threshold |
| >38C (100F) "Dangerous" | Daily occurrence May-Sep | Baseline "Hot" |
| >40C (104F) | Common occurrence | "Very Hot" |
| >45C (113F) | Significant events | "Dangerous" |
| >48C (118F) | Extreme events | "Extreme" |
| >50C (122F) | Record-breaking | "Critical" |

### Humidity Factor

| Consideration | Approach |
|---------------|----------|
| Riyadh is low humidity (desert) | Dry bulb temperature is primary metric |
| Wet bulb less critical than coastal | Defer wet bulb for Jeddah expansion |
| Nighttime cooling possible | Night temps provide some relief |

### Urban Heat Island

| Consideration | Approach |
|---------------|----------|
| Riyadh is highly urbanized | Urban heat island effect significant |
| Concrete/asphalt surfaces | LST from satellite valuable |
| Limited vegetation | Expect higher LST than weather stations |

### Seasonal Pattern

| Season | Temp Range | Risk Level |
|--------|------------|------------|
| Dec-Feb | 15-25C | Low |
| Mar-Apr | 25-35C | Moderate |
| May-Jun | 35-45C | High |
| Jul-Aug | 40-50C | Very High to Extreme |
| Sep-Oct | 35-42C | High |
| Nov | 25-32C | Moderate |

### Data Quality Considerations

| Issue | Mitigation |
|-------|------------|
| Weather station coverage | Use Open-Meteo reanalysis (9km resolution) |
| Satellite cloud cover | Desert = excellent satellite coverage |
| Historical data depth | 40+ years available from ERA5 reanalysis |

---

## Risk Score Calculation Approaches

**How industry leaders calculate their scores.**

### Approach 1: Percentile-Based (ClimateCheck)

```
Score = Percentile ranking relative to coverage area (US + Canada)

1. Calculate extreme heat days for location
2. Rank against all other locations in dataset
3. Convert rank to 1-100 percentile

Pros: Simple, relative comparison
Cons: Score depends on comparison set, not absolute risk
```

### Approach 2: Threshold-Based (First Street)

```
Score = Function of temperature thresholds crossed

1-2: Max temp < 83F
3-4: Max temp 83-90F
5-6: Max temp 90-100F
7-8: Max temp 100-110F
9-10: Max temp > 110F

Pros: Absolute risk levels, easy to understand
Cons: Less nuanced, doesn't capture frequency
```

### Approach 3: Multi-Factor Weighted (Jupiter Intelligence)

```
Score = Weighted combination of:
- Current extreme heat days
- Projected change in extreme heat days
- Uncertainty in projections
- Comparison to regional benchmark

Pros: Comprehensive, accounts for change
Cons: Complex, harder to explain
```

### Approach 4: Health-Impact Based (NWS HeatRisk)

```
Score (0-4) based on:
- Temperature relative to local historical percentile
- Overnight low temperatures
- Duration of heat event
- Relationship to health outcomes

Pros: Directly tied to health impacts
Cons: Requires health outcome data for calibration
```

### Recommended Approach for SCRI MVP

**Hybrid: Threshold-based with trend modifier**

```
Base Score (0-70 points):
- Days >40C: 1 point per day (cap 30)
- Days >45C: 2 points per day (cap 25)
- Days >48C: 5 points per day (cap 15)

Trend Modifier (0-30 points):
- Strong cooling trend: 0 points
- Stable: 10 points
- Moderate warming: 20 points
- Strong warming: 30 points

Final Score = Base + Trend (0-100)
```

**Rationale:**
- Thresholds calibrated to Riyadh climate
- Captures both current exposure and trajectory
- Simple to explain and validate
- Can refine weights based on feedback

---

## Sources

### Primary (HIGH Confidence)
- [First Street Heat Factor Methodology](https://help.firststreet.org/hc/en-us/articles/7928501959447-The-methodology-behind-the-model-used-by-Heat-Factor)
- [First Street Heat Factor FAQ](https://help.firststreet.org/hc/en-us/articles/7947841217175-Heat-Factor-FAQ)
- [ClimateCheck Methodologies](https://climatecheck.com/our-methodologies)
- [NWS HeatRisk Overview](https://www.wpc.ncep.noaa.gov/heatrisk/)
- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [Sentinel Hub LST Documentation](https://docs.sentinel-hub.com/api/latest/data/planet/planetary-variables/land-surface-temp/)

### Secondary (MEDIUM Confidence)
- [Jupiter Intelligence ClimateScore Global](https://www.jupiterintel.com/climatescore-global)
- [World Bank Climate Knowledge Portal - Saudi Arabia](https://climateknowledgeportal.worldbank.org/country/saudi-arabia/heat-risk)
- [MIT Research on Saudi Arabia Heat](https://news.mit.edu/2020/saudi-arabia-faces-increased-heat-humidity-precipitation-extremes-mid-century-1029)
- [EPA Urban Heat Island Measurement](https://www.epa.gov/heatislands/measuring-heat-islands)
- [NASA ARSET Urban Heat Island Training](https://appliedsciences.nasa.gov/get-involved/training/english/arset-satellite-remote-sensing-measuring-urban-heat-islands-and)

### Tertiary (Context Only)
- [Nature - Middle East Heat Stress Research](https://www.nature.com/articles/s43247-024-01763-3)
- [Al Jazeera - Middle East Heat Risk](https://www.aljazeera.com/news/2023/5/23/middle-east-countries-face-extreme-heat-risk-study-finds)
- [Arab News - Riyadh Heat Warnings](https://www.arabnews.com/node/2542111/saudi-arabia)

---

## Quality Gate Checklist

- [x] Categories are clear (Table Stakes / Nice to Have / Anti-Features)
- [x] Complexity noted for each feature (LOW/MEDIUM/HIGH)
- [x] Real-world examples cited (First Street, ClimateCheck, Jupiter, NWS)
- [x] Riyadh-specific considerations noted (thresholds, humidity, UHI)

---

## Metadata

**Research confidence:**
- Industry standard metrics: HIGH (multiple authoritative sources)
- Table stakes features: HIGH (consistent across industry)
- Riyadh-specific thresholds: MEDIUM (adapted from research, needs validation)
- Score calculation approach: MEDIUM (recommendation based on analysis)

**Valid until:** 2026-04-20 (3 months - climate risk industry evolving)
