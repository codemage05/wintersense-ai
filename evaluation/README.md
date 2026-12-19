# Scheduling validation

Run `python -m evaluation.benchmark` with the development environment active. It compares all decisions and aggregate counts against the checked-in [reference](results.json). A successful run writes only to the ignored `.aws-sam/host-results.json`. On mismatch, inspect the cause. Keep the original reference intact. It uses the real loopback HTTP server on an ephemeral port and the December 17 forecast captures. No external service is called.

Eight cities × three forecast dates × four scenarios produce 96 inputs. All use 06:00–18:00 IST with a 07:00 preference. Each case runs three times. The four variants cover standard 90-minute practice, 60 minutes with stricter weather limits, 120 minutes with a PM2.5 ceiling of 40, and an intentionally restrictive ceiling of 1. The ceilings are stress tests, without medical meaning.

The reference algorithm splits every UTC hour into four pieces and sums one quarter of each reading. It independently enumerates feasible starts and checks the optimum, tie breaks, duration, proxy and alternatives against the API. The service instead computes interval overlaps directly. The checker validates each baseline start, proxy and difference and detects inconsistent repeat decisions. Run with normal Python assertions enabled. The two approaches share the same normalised inputs, so the benchmark cannot validate the forecast provider.

## Recorded run on 17 December

All 61 recommendations met the constraints and matched the reference optimum. All 35 abstentions matched an empty feasible set. All 96 cases agreed with the reference. This result tests deterministic scheduling only.

| Equal duration baseline | Valid pairs | Lower proxy | Mean difference in µg·h/m³ |
|---|---:|---:|---:|
| Preferred | 49 | 49 | 46.912 |
| Earliest feasible | 61 | 52 | 36.813 |
| Lowest starting PM2.5 | 61 | 20 | 0.377 |

Run `python -m evaluation.replay_audit` to reproduce the following breakdown from the saved cases and forecast snapshots.

- The lowest-start heuristic takes the earliest feasible start among those with minimum starting PM2.5. Of 61 decisions, 20 had a lower score and 41 tied. The median difference was zero, the maximum was 4.15 µg·h/m³. There were multiple minimum starts in 52 cases. Even if each tie were settled in favour of the best full-session score among those minimum starts, 19 comparisons still favour the planner.
- Of the 35 empty feasible sets, 24 came from the intentionally severe ceiling of 1. Another 10 came from the two-hour setting with a ceiling of 40. One came from the tighter weather setting. The ordinary 90-minute setting yielded 24 recommendations. These counts reflect the test design. They cannot estimate a field rejection rate.
- These dates share a single collection of forecasts. There is no independent observation set. The 288 calls repeat the same 96 inputs. Twelve infeasible preferences contribute no pair. The 07:00 preference is a scenario assumption.

Positive differences mean the baseline proxy was greater. Infeasible preferences are excluded. These averages mix cities and durations and are sensitive to high forecast concentrations. The optimizer explicitly minimizes this metric. The figures do not measure real-world health outcomes or predictive accuracy.

The 288 sequential local HTTP replay requests had a median of 2.570 ms and p95 of 3.847 ms. The figures exclude external APIs, the cloud network and cold starts. The scenarios and summary are in results.json. The individual latency samples were not retained. Timings include local request handling and client processing. The SAM check also validates transport headers. Percentiles use the median and nearest-rank p95. A separate live Hyderabad smoke test wrote to Amazon DynamoDB Local 3.3.2, then read that item after restarting Python. One pair cannot establish typical cache latency.

## Local Lambda ZIP comparison

Run `python3 -m infrastructure.rehearse` and then `python3 -m evaluation.check_package` in a second project terminal with the virtual environment active. This exercises the packaged handler behind a local adapter for HTTP API events. All 96 scenarios are checked against the independent enumeration and compared with the stored case records, without changing them. Loopback timings exclude Lambda cold starts, API Gateway authorisation and network latency.

In the 17 December 2026 run, the packaged handler matched all 96 stored cases, including 61 recommendations and 35 abstentions. A separate live request timed out, the next succeeded, and the DynamoDB Local record was reused after restarting Python. A single successful cache pair cannot establish typical performance.

## AWS SAM local comparison

Start the [SAM API](../docs/SAM.md) and run `bash sam.sh benchmark` from a different terminal. The same independent reference runs over the same 96 inputs. The client checks each response for the local runtime marker and an invocation ID before comparing the schedule. It checks all stored case records for equality before writing a separate timestamped report in `.aws-sam/sam-results.json`. The 288 measured requests exclude the preceding smoke checks. These warm loopback timings include SAM emulation overhead. They do not estimate deployed latency. Keep host-only, Python rehearsal, SAM Docker and cloud measurements separate.

### Recorded laptop run · 18 December 2026

On Pop!_OS with SAM CLI 1.175.0 and Docker Engine 29.1.3, the acceptance checks passed and the benchmark reproduced all 96 reference decisions. Of 61 recommendations, all met the encoded scheduling constraints. Each of the 35 abstentions matched an empty feasible set. The 288 warm local API calls measured p50 of 25.051 ms and p95 of 34.094 ms. These numbers come from the laptop terminal summary. The full local report is ignored by Git.

This tests the HTTP integration, scheduling and abstention rules on recorded forecasts. The reference and planner share normalised input data. Agreement cannot tell us whether the regional forecast predicted actual air quality at a field, how much anyone inhaled or what deployed latency would be.

### Audited checkout on the laptop · 19 December 2026

The laptop terminal summary and the saved SAM panel at 11:30 IST both showed 96 matches, 61 recommendations and 35 abstentions for `7ff76db`. For 288 warm local requests, p50 was 27.775 ms and p95 was 35.062 ms. The local JSON remains outside Git. The later side-by-side request demonstration is separate from these timings.

### Interactive checks

Click **Benchmark** beside the SAM indicator. The Vite server reads the saved local report each time. It checks its runtime label, case records, baseline summaries, decision counts, timestamp format, number of requests and latency ordering. It returns only aggregates. This is a consistency check on a local file, with no claim of independent attestation. A failed subsequent benchmark may leave an older valid file. Read the timestamp and use the terminal summary for the run being presented.

Run `npm --prefix frontend test` to exercise the local report reader and the pairwise forecast test. The latter checks the Delhi replay, ties, zero floor, missing hours and inconsistent proxies. A separate quarter-hour calculation compares the analytic endpoints to every high/low combination for four synthetic hours across 294 pairs of sessions and four slider values. The 18,816 combinations are mathematical checks and do not increase the 96-case forecast benchmark.

## Nearby start audit

With Python 3.12 and Node installed, run `python -m evaluation.nearby` for host dispatch. Use `--package` against the running ZIP rehearsal or `--sam` against SAM local. These checks are separate from the timed benchmark. The HTTP versions make 96 replay calls plus two duration cases. They do not update the saved report.

The Python reference enumerates feasible starts in quarter-hour cells, confirms the exact compact list and recomputes both sessions for every high/low combination of their distinct hourly samples. A shared sample takes one value in each scenario. Concentrations are floored at zero. Compare these extrema with the actual JS module at 0, 0.5, 1.75, 5.5 and 25 µg/m³. These checks reuse the same inputs. Only 46 cases are eligible for nearby comparison. The other 50 check suppression. At ±5.5, the 18 December Delhi replay has five qualifying starts with a minimum lead of 44.30 µg·h/m³. Hyderabad has none.

The two additional calls test an unchanged 34.5 µg/m³ planning ceiling in Delhi. Only the duration changes. At 90 minutes, 0 of 43 starts fit. At 60 minutes, 1 of 45 fits. These examples do not change the original 96-case evaluation.
