# API v1

Local host and API Gateway HTTP API share three routes. No account or saved user schedule.

- GET /health returns status and service name.
- GET /locations returns supported GeoNames entries, live dates and replay dates.
- POST /recommendations takes JSON (up to 4096 bytes). Use a location ID from the catalogue. All clock fields are IST on a single date in 24-hour format. Start times fall on a 15-minute grid. A preferred start is optional.

```json
{"location_id":1269843,"date":"2026-12-18","activity":"Cricket","duration":90,"earliest":"06:00","latest":"18:00","preferred":"07:00","max_precip_mm":0.5,"max_wind_kmh":30,"mode":"replay"}
```

200 returns request_id, request, location, status (recommended or abstained), reason, best (nullable), alternatives, baselines, counts, series, provenance, warnings, explanation, provider and processing_ms. Windows carry ISO timestamps, mean_pm25, proxy, peak_wind and peak_precip. Exposure uses µg·h/m³. Baseline delta is baseline minus best. Missing or infeasible baselines have no numeric comparison. Upstream outages should abstain, never substitute a replay for a live request.

Malformed or invalid requests return 4xx with an error string and request_id. Unexpected errors use 500 and omit internals.
