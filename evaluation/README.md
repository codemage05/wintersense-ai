# Scheduling validation

Run `python -m evaluation.benchmark` with the development environment active. This replaces the local results file. It uses the real loopback HTTP server on an ephemeral port and the December 17 forecast captures. No external service is called.

Eight cities × three forecast dates × four scenarios produce 96 inputs. All use 06:00–18:00 IST with a 07:00 preference. Each case runs three times. The four variants cover standard 90-minute practice, 60 minutes with stricter weather limits, 120 minutes with a PM2.5 ceiling of 40, and an intentionally restrictive ceiling of 1. The ceilings are stress tests, without medical meaning.

The reference algorithm splits every UTC hour into four pieces and sums one quarter of each reading. It independently enumerates feasible starts and checks the optimum, tie breaks, duration, proxy and alternatives against the API. The service instead computes interval overlaps directly. The two approaches share the same normalised inputs, so the benchmark cannot validate the forecast provider.

## Recorded run on 17 December

All 61 recommendations met the constraints and matched the reference optimum. All 35 abstentions matched an empty feasible set. All 96 cases agreed with the reference. This result tests deterministic scheduling only.

| Equal duration baseline | Valid pairs | Lower proxy | Mean difference in µg·h/m³ |
|---|---:|---:|---:|
| Preferred | 49 | 49 | 46.912 |
| Earliest feasible | 61 | 52 | 36.813 |
| Lowest starting PM2.5 | 61 | 20 | 0.377 |

Positive differences mean the baseline proxy was greater. Infeasible preferences are excluded. These averages mix cities and durations and are sensitive to high forecast concentrations. The optimizer explicitly minimizes this metric. The figures do not measure real-world health outcomes or predictive accuracy.

The 288 sequential local HTTP replay requests had a median of 2.570 ms and p95 of 3.847 ms. The figures exclude external APIs, the cloud network and cold starts. The raw scenarios and measurements summary are in results.json. A separate live Hyderabad smoke test wrote to Amazon DynamoDB Local 3.3.2, then read that item after restarting Python. One pair cannot establish typical cache latency.
