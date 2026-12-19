# API v1

Local host and API Gateway HTTP API share three routes. No account or saved user schedule.

- GET /health returns status and service name.
- GET /locations returns supported GeoNames entries, live dates and replay dates.
- POST /recommendations takes JSON (up to 4096 bytes). Use a location ID from the catalogue. All clock fields are IST on a single date in 24-hour format. Start times fall on a 15-minute grid. A preferred start is optional.

```json
{"location_id":1269843,"date":"2026-12-18","activity":"Cricket","duration":90,"earliest":"06:00","latest":"18:00","preferred":"07:00","max_precip_mm":0.5,"max_wind_kmh":30,"mode":"replay"}
```

200 returns request_id, request, location, status (recommended or abstained), reason, best (nullable), alternatives, baselines, counts, series, provenance, warnings, explanation, provider and processing_ms. Windows carry ISO timestamps, mean_pm25, proxy, peak_wind and peak_precip. Exposure uses µg·h/m³. Baseline delta is baseline minus best. Missing or infeasible baselines have no numeric comparison. Upstream outages should abstain, never substitute a replay for a live request.

An optional `nearby` array lists at most five feasible starts in chronological order, including the winner. Each supplies `start`, `end` and `proxy`. Unlike the distinct backups, entries may overlap. Only starts within 30 minutes of the winner qualify. The server omits this field for abstentions, active PM2.5 ceilings, absent or infeasible preferences and preferences already scoring the minimum. The UI checks each listed start separately. No range is implied by the first and last entry.

Malformed or invalid requests return 4xx with an error string and request_id. Unexpected errors use 500 and omit internals.

The live range is today in India and the following two dates. Replay supports 18–20 December 2026 only. Duration is 15–360 minutes in 15-minute steps. Choose Cricket, Football, Running or Other. Limits max_precip_mm (0–100) and max_wind_kmh (0–200) default to 0.5 and 30. The optional max_pm25 (0–5000 µg/m³) defaults to null. Missing preferred defaults to null. Unknown fields are rejected. Invalid bodies return 422 and oversized bodies return 413.

The weather and pollutant series uses start, pm25, pm10, temp, wind and precip. Missing readings use null. The provenance block carries source, cache state, units and model_run (null when unknown). When available it also gives per-source receipt times, grid centres, the data span and the decision clock. Failure responses may have empty counts and series. The live mode label identifies the requested source, so consult cache and warnings for actual freshness.

With the server running, verify from a second terminal

```bash
curl -fsS http://127.0.0.1:8787/health
curl -fsS http://127.0.0.1:8787/recommendations -H 'Content-Type: application/json' \
  -d '{"location_id":1269843,"date":"2026-12-18","mode":"replay","duration":90,"earliest":"06:00","latest":"18:00","preferred":"07:00"}' | python3 -m json.tool
```

## SAM local

The same paths are available on `http://127.0.0.1:3000` after starting [SAM](SAM.md). The local adapter expects an HTTP API v2 event. It adds `x-wintersense-runtime: sam-local` and `x-wintersense-invocation` from the Lambda context. The latter is distinct from the planner-generated `request_id` in the JSON body. The SAM UI checks both headers before displaying results. The original server, Python rehearsal and proposed cloud handler have no SAM-only header requirement.
