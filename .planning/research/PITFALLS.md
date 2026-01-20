# Pitfalls Research: SCRI Climate Risk API

**Researched:** 2026-01-20
**Domain:** Climate Data APIs, Heat Risk Calculation, Geospatial Integration
**Confidence:** MEDIUM (verified against official documentation where available)

## Summary

Building a Heat Risk Score API for Riyadh requires careful navigation of API limitations, data quality issues, and calculation complexities. The three external APIs (Sentinel Hub, Open-Meteo, Nominatim) each have distinct pitfalls that can silently degrade results or cause service failures. Arabic address geocoding is particularly unreliable, coordinate system confusion is common, and heat risk calculations can be invalidated by improper satellite temperature interpretation.

---

## API-Specific Pitfalls

### Sentinel Hub

#### P1: Processing Unit Exhaustion on Trial Tier

**What goes wrong:** A single 2000x2000px thermal image request can consume 20+ processing units. Trial accounts have limited PU quotas that reset monthly with no rollover. Developers often exhaust quotas during development/testing, leaving nothing for production.

**Warning signs:**
- HTTP 429 responses with "quota exceeded" message
- Unexpectedly high PU consumption in dashboard
- Requests succeeding in development but failing in production

**Prevention strategy:**
- Request smaller images (500x500px = ~1.27 PU vs 2000x2000px = ~20 PU)
- Cache satellite data aggressively (thermal patterns change slowly)
- Monitor PU consumption via Sentinel Hub dashboard
- Calculate expected monthly PU needs before building features

**Phase to address:** Phase 1 (Core API Setup) - Implement PU monitoring from day one

**Source:** [Sentinel Hub FAQ - Processing Units](https://www.sentinel-hub.com/faq/how-can-i-know-how-many-processing-units-i-need/)

---

#### P2: Rate Limiting Complexity (Multi-Policy)

**What goes wrong:** Sentinel Hub enforces BOTH request rate limits AND processing unit rate limits simultaneously. Meeting one limit doesn't guarantee passing the other. Example: 100 requests/minute limit with 100 PU/minute limit - 50 requests at 2 PU each will rate-limit you despite only using half your request quota.

**Warning signs:**
- Intermittent HTTP 429 errors despite low request volume
- Some requests succeed while others fail in the same batch
- Rate limit errors that don't correlate with request counts

**Prevention strategy:**
- Track BOTH requests/minute AND PU/minute
- Implement exponential backoff on 429 responses
- Use Sentinel Hub's [rate-limiting-guard](https://github.com/sentinel-hub/rate-limiting-guard) library
- Spread requests over time rather than bursting

**Phase to address:** Phase 1 - Build rate limiter that tracks both metrics

**Source:** [Sentinel Hub Rate Limiting](https://docs.sentinel-hub.com/api/latest/api/overview/rate-limiting/)

---

#### P3: OAuth Token Spam Leading to Blocks

**What goes wrong:** Requesting new OAuth tokens for every API call instead of reusing them. Token endpoints are rate-limited separately. Excessive token requests trigger HTTP 429 and can lead to temporary blocks.

**Warning signs:**
- Token endpoint returning 429 while data endpoints work
- Authentication failures after high-volume operations
- More than 100 active authentication sessions

**Prevention strategy:**
- Cache tokens for their full 1-hour validity period
- Implement token refresh before expiry (not on every request)
- Never exceed 100 concurrent active sessions
- Use a single authentication session across requests

**Phase to address:** Phase 1 - Implement proper token caching in authentication layer

**Source:** [Sentinel Hub Authentication](https://docs.sentinel-hub.com/api/latest/api/overview/authentication/)

---

#### P4: Land Surface Temperature Emissivity Errors

**What goes wrong:** Sentinel-3 SLSTR provides brightness temperatures, not actual land surface temperatures. Without emissivity correction, desert/urban areas can be off by 4K or more. Riyadh's sand/concrete surfaces have different emissivity than the default assumptions.

**Warning signs:**
- Temperature readings seem too low for known hot areas
- Inconsistent temperatures between similar surface types
- Large discrepancies between satellite and ground measurements

**Prevention strategy:**
- Apply NDVI-based emissivity correction to thermal data
- Use Sentinel-3 SLSTR Level-2 LST products (pre-corrected) when possible
- Validate against Open-Meteo ground temperature data
- Document which LST retrieval algorithm is used

**Phase to address:** Phase 2 (Satellite Data Integration) - Research and implement emissivity correction

**Source:** [Sentinel-3 LST Custom Scripts](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-3/land_surface_temperature/), [MDPI LST Retrieval Study](https://www.mdpi.com/2072-4292/11/6/650)

---

#### P5: Cloud Cover Gaps in Thermal Data

**What goes wrong:** Sentinel satellites cannot see through clouds. Thermal imagery may have data gaps or be entirely unusable on cloudy days. While Riyadh is mostly clear, occasional cloud cover creates data gaps.

**Warning signs:**
- NaN or NoData pixels in thermal imagery
- Anomalously cool "temperatures" that are actually cloud tops
- Inconsistent data availability across time series

**Prevention strategy:**
- Implement cloud masking before LST calculation
- Use composite imagery (multiple days averaged)
- Have fallback to Open-Meteo data when satellite data unavailable
- Store "data quality" flag with each measurement

**Phase to address:** Phase 2 - Build cloud detection and data quality flagging

---

### Open-Meteo

#### P6: Free Tier Rate Limiting Inconsistency

**What goes wrong:** Open-Meteo's free tier nominally allows 10,000 calls/day for non-commercial use, but users report 429 errors well below this threshold. Rate limiting appears to use fractional API call counting (e.g., 2 weeks of data = 1.5 API calls).

**Warning signs:**
- 429 "Daily API request limit exceeded" with low apparent usage
- "Minutely API request limit exceeded" errors
- Inconsistent rate limiting behavior day-to-day

**Prevention strategy:**
- Calculate true API call cost: (days requested / 7) * (variables requested / 10)
- Cache weather data aggressively (historical data doesn't change)
- Batch requests to minimize call count
- Implement retry logic with exponential backoff
- Consider paid tier for production reliability

**Phase to address:** Phase 1 - Implement request costing and caching from start

**Source:** [Open-Meteo GitHub Issue #438](https://github.com/open-meteo/open-meteo/issues/438)

---

#### P7: Historical Data Delay (5 Days)

**What goes wrong:** ERA5 historical data has a 5-day processing delay. Requesting "yesterday's" data may return empty or stale results. Developers assume real-time data availability.

**Warning signs:**
- Empty responses for recent dates
- Stale data being returned as "current"
- Mismatch between expected and actual data timestamps

**Prevention strategy:**
- Use ECMWF IFS for recent data (2-day delay)
- Use ERA5 for historical analysis only (5-day delay)
- Clearly document data freshness in API responses
- Use forecast API for current/near-future data

**Phase to address:** Phase 2 (Weather Data Integration) - Design data freshness strategy

**Source:** [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)

---

#### P8: Data Format Changes Breaking Parsers

**What goes wrong:** Open-Meteo updated their underlying file format in January 2025. While API responses remained stable, the change indicates format evolution risk. Hardcoded parsers may break on schema changes.

**Warning signs:**
- Unexpected fields in API responses
- Missing expected fields
- Type changes (string to number, etc.)

**Prevention strategy:**
- Use defensive parsing (check field existence before access)
- Validate response schema on each request
- Monitor Open-Meteo GitHub for breaking change announcements
- Pin to specific API version if available

**Phase to address:** Phase 2 - Build schema validation layer

**Source:** [Open-Meteo GitHub](https://github.com/open-meteo/open-meteo)

---

### Nominatim

#### P9: Strict Rate Limit (1 Request/Second)

**What goes wrong:** Nominatim (free public instance) enforces an absolute maximum of 1 request per second across all users of your application. This is total application throughput, not per-user. Exceeding this consistently results in blocks.

**Warning signs:**
- HTTP 429 "Usage limit reached" responses
- IP address blocks lasting hours
- Responses mentioning "classified as faulty"

**Prevention strategy:**
- Implement strict rate limiting (1 req/sec max)
- Cache ALL geocoding results permanently (addresses don't move)
- Use a proxy/queue for geocoding requests
- Consider self-hosted Nominatim or commercial alternative (LocationIQ, MapTiler) for production

**Phase to address:** Phase 1 - Implement aggressive caching and rate limiting immediately

**Source:** [Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/)

---

#### P10: User-Agent/Referer Requirement

**What goes wrong:** Nominatim requires a valid, identifying User-Agent or Referer header. Using default library User-Agents (e.g., "python-requests/2.28") will result in blocks.

**Warning signs:**
- Requests blocked despite low volume
- Works from curl but not from code
- Different behavior between development and production

**Prevention strategy:**
- Set descriptive User-Agent: "SCRI-HeatRisk/1.0 (contact@example.com)"
- Include application email in User-Agent for contact
- Never use library defaults

**Phase to address:** Phase 1 - Configure proper headers from first API call

**Source:** [Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/)

---

#### P11: Arabic Address Geocoding Failures

**What goes wrong:** Nominatim/OSM data quality varies significantly by region. Arabic addresses in Saudi Arabia face multiple challenges:
- Non-standardized address formats (no universal postal system historically)
- Arabic script variations and transliterations
- Missing or outdated OSM data for Saudi Arabia
- Cultural differences in address structure (neighborhood-based vs street-based)

**Warning signs:**
- Low confidence scores on geocoding results
- Results returning city centroid instead of specific location
- Different results for Arabic vs transliterated addresses
- "Not found" for valid addresses

**Prevention strategy:**
- Accept both Arabic and English/transliterated addresses
- Implement fuzzy matching for address normalization
- Use multiple geocoding providers with fallback (Nominatim -> Google -> manual)
- Pre-validate addresses against known Riyadh neighborhoods
- Store successful geocoding results for reuse
- Consider Google Maps Geocoding API for better Arabic support (paid)

**Phase to address:** Phase 2 - Build address normalization and multi-provider fallback

**Source:** [ESRI Geocoding in Arab Region](https://proceedings.esri.com/library/userconf/proc97/proc97/to450/pap430/p430.htm)

---

#### P12: OSM Data Quality for Saudi Arabia

**What goes wrong:** OSM data for Saudi Arabia is incomplete:
- Admin boundaries are "somewhat accurate but fairly old"
- No governorate (Muhafazah) boundaries exist
- Some borders are off by 60-90 km
- Building footprints and POIs may be sparse

**Warning signs:**
- Geocoding returns unexpected administrative areas
- Reverse geocoding returns "unknown" for valid coordinates
- Boundary-based queries return incorrect results

**Prevention strategy:**
- Don't rely on OSM administrative boundaries for Riyadh
- Use coordinate-based lookups rather than boundary checks
- Validate critical locations manually
- Consider supplementing with official Saudi government data

**Phase to address:** Phase 2 - Validate data coverage for Riyadh specifically

**Source:** [OSM Wiki - Saudi Arabia](https://wiki.openstreetmap.org/wiki/Saudi_Arabia)

---

## Data Quality Pitfalls

### P13: Coordinate System Confusion (Lat/Lon Order)

**What goes wrong:** GeoJSON uses longitude-latitude (x,y) order, but many APIs and humans expect latitude-longitude (y,x). EPSG:4326 vs WGS84 have different axis order conventions. GDAL 3.0+ changed default behavior.

**Warning signs:**
- Coordinates appearing in the ocean or wrong continent
- Lat/lon swapped (coordinates in wrong hemisphere)
- Working code breaks after library updates
- Different results between libraries

**Prevention strategy:**
- Standardize on GeoJSON format (lon, lat) throughout codebase
- Explicitly document coordinate order in all interfaces
- Validate coordinates are within Riyadh bounding box: `lat: 24.5-25.0, lon: 46.5-47.0`
- Use CRS84 identifier for explicit lon-lat order
- Add coordinate sanity checks at API boundaries

**Phase to address:** Phase 1 - Establish coordinate convention in first data structure

**Source:** [MapScaping - WGS84 vs EPSG:4326](https://mapscaping.com/difference-between-wgs84-and-epsg4326/)

---

### P14: Temporal Alignment Between Data Sources

**What goes wrong:** Sentinel Hub provides satellite overpasses at specific times, Open-Meteo provides hourly data, and they may not align. Combining "2pm satellite temperature" with "daily average weather" produces meaningless results.

**Warning signs:**
- Heat scores that don't correlate with known hot/cold periods
- Unexplained variance in scores for similar conditions
- Different results for same location at "same time"

**Prevention strategy:**
- Store timestamps with all data points (not just dates)
- Align data to common temporal resolution (hourly or daily)
- Use satellite overpass time to fetch corresponding weather data
- Document temporal resolution in all calculations
- Prefer daily aggregates when exact timing is uncertain

**Phase to address:** Phase 3 (Heat Risk Calculation) - Design temporal alignment strategy

**Source:** [PMC Climate Data Integration](https://pmc.ncbi.nlm.nih.gov/articles/PMC9838203/)

---

### P15: Missing Data Propagation

**What goes wrong:** One missing value (cloud-covered pixel, API failure, geocoding miss) propagates through calculations, producing NaN or null heat risk scores. Users receive no score instead of partial information.

**Warning signs:**
- Increasing percentage of "unable to calculate" responses
- NaN values appearing in downstream calculations
- Scores that are valid for some properties but not others

**Prevention strategy:**
- Define fallback values for each data source
- Implement data quality tiers (high/medium/low confidence)
- Use interpolation for spatial/temporal gaps
- Return partial scores with quality flags rather than failures
- Log all data gaps for analysis

**Phase to address:** Phase 3 - Build graceful degradation into scoring

---

### P16: Unit Inconsistency

**What goes wrong:** Sentinel provides temperatures in Kelvin, Open-Meteo in Celsius, some APIs use Fahrenheit. Mixing units produces garbage calculations.

**Warning signs:**
- Temperatures over 300 appearing in "Celsius" calculations
- Heat scores that are always extremely high or low
- Negative temperatures in desert summer

**Prevention strategy:**
- Convert ALL temperatures to Celsius immediately on ingestion
- Validate temperature ranges (Riyadh: expect 15-50C air, 25-70C surface)
- Add unit annotations to all stored values
- Use type systems (TypeScript branded types) to prevent unit mixing

**Phase to address:** Phase 2 - Standardize units in data layer

---

## Calculation Pitfalls

### P17: Confusing Air Temperature with Surface Temperature

**What goes wrong:** Land Surface Temperature (LST) from satellites can be 20-30C higher than air temperature, especially in desert cities. Using LST as "temperature" in standard heat indices produces meaningless results.

**Warning signs:**
- "Air temperature" values over 60C
- Heat indices that exceed any published scale
- Results that don't match weather reports

**Prevention strategy:**
- Clearly separate LST and air temperature in data model
- Use Open-Meteo for air temperature (2m height standard)
- Use Sentinel for surface temperature analysis only
- Document which temperature type each calculation uses
- Create distinct heat risk components for air vs surface exposure

**Phase to address:** Phase 3 - Design separate thermal components in scoring model

**Source:** [EPA Measuring Heat Islands](https://www.epa.gov/heatislands/measuring-heat-islands)

---

### P18: Ignoring Humidity in Riyadh Heat Assessment

**What goes wrong:** Riyadh has low humidity (10-30% typical), which significantly affects heat stress calculations. Standard Heat Index formulas assume higher humidity ranges and may underestimate dry heat danger differently than wet heat.

**Warning signs:**
- Heat index showing "moderate" when conditions are known dangerous
- Scores that don't account for Riyadh's unique climate
- Results that match humid climates poorly

**Prevention strategy:**
- Use Wet Bulb Globe Temperature (WBGT) instead of Heat Index
- Include humidity as explicit factor in risk model
- Consider Apparent Temperature formulas designed for dry climates
- Validate against Saudi meteorological heat warnings

**Phase to address:** Phase 3 - Select appropriate heat stress formula for arid climate

**Source:** [NWS WBGT vs Heat Index](https://www.weather.gov/ict/WBGT)

---

### P19: Urban Heat Island Oversimplification

**What goes wrong:** Treating city as uniform ignores microclimates. A shaded park and asphalt parking lot in the same neighborhood have vastly different thermal properties. Grid-based analysis at too coarse resolution misses this.

**Warning signs:**
- Same heat score for obviously different environments
- Parks scoring as hot as parking lots
- No correlation between vegetation and temperature

**Prevention strategy:**
- Include NDVI (vegetation index) in heat risk calculation
- Use highest available spatial resolution for analysis
- Account for building shadows and materials where data available
- Consider land use classification in scoring

**Phase to address:** Phase 3 - Add land cover variables to heat model

**Source:** [MDPI Urban Heat Island Pitfalls](https://www.mdpi.com/2072-4292/13/18/3598)

---

### P20: Nighttime Heat Risk Underestimation

**What goes wrong:** Urban areas retain heat at night (storage heat flux). Focusing only on daytime maximums misses dangerous nighttime heat that prevents body recovery. Satellite thermal imagery is more accurate at night (no solar heating interference).

**Warning signs:**
- Low risk scores for areas with known heat-related health issues
- Night satellite data being discarded as "less relevant"
- Only daytime temperatures being used in calculations

**Prevention strategy:**
- Include nighttime minimum temperatures in heat risk
- Weight nighttime temperature in sustained heat scenarios
- Use Sentinel nighttime overpasses for UHI analysis
- Consider multi-day heat accumulation, not just daily peaks

**Phase to address:** Phase 3 - Design 24-hour thermal profile in scoring

**Source:** [CalEPA Urban Heat Island Index](https://calepa.ca.gov/climate/urban-heat-island-index-for-california/understanding-the-urban-heat-island-index/)

---

## Integration Pitfalls

### P21: No Fallback Strategy for API Failures

**What goes wrong:** Single points of failure. If Nominatim goes down, no geocoding. If Sentinel Hub quota exhausted, no satellite data. Users receive errors instead of degraded service.

**Warning signs:**
- Complete service outages when one external API fails
- No cached data to fall back on
- Error messages exposing internal API names

**Prevention strategy:**
- Implement multi-provider fallback for geocoding (Nominatim -> Google -> cached)
- Cache satellite data for common areas (Riyadh coverage zones)
- Use Open-Meteo as fallback for temperature when Sentinel unavailable
- Design "graceful degradation" modes with documented limitations

**Phase to address:** Phase 1 - Design resilience strategy before building

**Source:** [Radar.com Geocoding Guide](https://radar.com/blog/geocoding-apis)

---

### P22: Synchronous External API Calls Blocking Requests

**What goes wrong:** User requests wait on multiple external APIs sequentially. Total latency = sum of all API latencies. Timeout or slowdown in any API blocks the entire request.

**Warning signs:**
- API responses taking 10+ seconds
- Timeout errors during normal operation
- Latency variance correlated with external API performance

**Prevention strategy:**
- Make external API calls asynchronous/parallel where possible
- Implement background jobs for data fetching
- Pre-fetch and cache common data
- Set aggressive timeouts with fallback to cached data
- Return "calculating" status for complex requests, allow polling

**Phase to address:** Phase 1 - Design async architecture from start

---

### P23: Insufficient Error Context from External APIs

**What goes wrong:** External API errors (429, 500, timeout) are passed through without context. Users see cryptic errors. Debugging requires correlating timestamps across systems.

**Warning signs:**
- Error messages containing external API URLs or codes
- Unable to diagnose issues without external API logs
- Same error message for different root causes

**Prevention strategy:**
- Wrap all external API calls with error translation
- Log full request/response for debugging (scrubbing sensitive data)
- Return user-friendly errors with internal tracking IDs
- Distinguish between "try again" and "contact support" errors

**Phase to address:** Phase 1 - Build error handling layer early

---

## Prevention Strategies Summary

### Phase 1: Core API Setup

| Pitfall | Prevention Action |
|---------|-------------------|
| P1 (PU Exhaustion) | Implement PU monitoring dashboard |
| P2 (Rate Limiting) | Build dual-metric rate limiter |
| P3 (Token Spam) | Implement token caching (1hr) |
| P6 (Open-Meteo Limits) | Build request cost calculator |
| P9 (Nominatim Limits) | Strict 1 req/sec limiter + cache |
| P10 (User-Agent) | Configure identifying headers |
| P13 (Coordinates) | Establish lon-lat convention |
| P21 (No Fallback) | Design resilience architecture |
| P22 (Sync Blocking) | Design async data fetching |
| P23 (Error Context) | Build error translation layer |

### Phase 2: Data Integration

| Pitfall | Prevention Action |
|---------|-------------------|
| P4 (Emissivity) | Research LST correction for Riyadh |
| P5 (Cloud Gaps) | Build cloud masking + fallback |
| P7 (Data Delay) | Document data freshness strategy |
| P8 (Format Changes) | Add schema validation |
| P11 (Arabic Addresses) | Build multi-provider geocoder |
| P12 (OSM Quality) | Validate Riyadh coverage |
| P16 (Units) | Standardize to Celsius on ingest |

### Phase 3: Heat Risk Calculation

| Pitfall | Prevention Action |
|---------|-------------------|
| P14 (Temporal Alignment) | Design timestamp normalization |
| P15 (Missing Data) | Build graceful degradation |
| P17 (LST vs Air Temp) | Separate thermal components |
| P18 (Humidity) | Select arid-appropriate formula |
| P19 (UHI Oversimplification) | Include vegetation/land use |
| P20 (Nighttime Heat) | Add 24-hour thermal profile |

---

## Sources

### Primary (HIGH confidence)
- [Sentinel Hub Rate Limiting Documentation](https://docs.sentinel-hub.com/api/latest/api/overview/rate-limiting/)
- [Sentinel Hub Authentication Documentation](https://docs.sentinel-hub.com/api/latest/api/overview/authentication/)
- [Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/)
- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [EPA Measuring Heat Islands](https://www.epa.gov/heatislands/measuring-heat-islands)

### Secondary (MEDIUM confidence)
- [Sentinel Hub FAQ - Processing Units](https://www.sentinel-hub.com/faq/how-can-i-know-how-many-processing-units-i-need/)
- [Sentinel-3 LST Custom Scripts](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-3/land_surface_temperature/)
- [MDPI Urban Heat Island Pitfalls Study](https://www.mdpi.com/2072-4292/13/18/3598)
- [NWS WBGT vs Heat Index](https://www.weather.gov/ict/WBGT)
- [MapScaping WGS84 vs EPSG:4326](https://mapscaping.com/difference-between-wgs84-and-epsg4326/)
- [Open-Meteo GitHub Issues](https://github.com/open-meteo/open-meteo/issues/438)

### Tertiary (LOW confidence - needs validation)
- [OSM Wiki - Saudi Arabia](https://wiki.openstreetmap.org/wiki/Saudi_Arabia) - Data quality claims need verification
- [ESRI Geocoding in Arab Region](https://proceedings.esri.com/library/userconf/proc97/proc97/to450/pap430/p430.htm) - Study from 1997, may be outdated

---

## Metadata

**Confidence breakdown:**
- Sentinel Hub pitfalls: HIGH - verified against official documentation
- Open-Meteo pitfalls: MEDIUM - based on GitHub issues and user reports
- Nominatim pitfalls: HIGH - verified against official usage policy
- Arabic geocoding: MEDIUM - based on general Arab region research, not Saudi-specific
- Heat calculation pitfalls: MEDIUM - based on academic sources, needs Riyadh validation
- Riyadh-specific data quality: LOW - limited direct sources

**Research date:** 2026-01-20
**Valid until:** ~30 days for API limits (may change), ~6 months for calculation methodology
