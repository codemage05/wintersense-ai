# Decision path

React sends same-origin requests. SAM local uses Vite on port 5173 and a loopback HTTP API on 3000. Its small transport adapter adds the Lambda invocation ID then returns the existing handler response. The standalone Python server and proposed signed cloud path share the same planner.

```mermaid
flowchart TD
  UI["React planner"] --> VITE["Vite proxy"]
  VITE --> SAM["SAM local HTTP API"]
  SAM --> DOCKER["Docker · Python 3.12"]
  DOCKER --> F
  UI --> L["Local Python server"]
  UI -. planned .-> PXY[Local SigV4 signer]
  PXY --> G[API Gateway with IAM]
  G --> F[Lambda handler]
  L --> D[Python dispatcher]
  F --> D
  D --> R{Mode}
  R -->|Replay| S[Recorded forecasts]
  R -->|Live| C{Fresh city cache?}
  C -->|Yes| H[Aligned UTC intervals]
  C -->|No| O[Open-Meteo air and weather]
  O --> V[Check units and timestamps]
  V --> H
  V --> W[Update memory or DynamoDB]
  S --> H
  H --> E[Rank windows]
  E --> A[Abstain with reason]
  E --> B[Best and alternatives]
  B --> X[Select evidence]
  X --> P[JSON response]
  A --> P
```

Lambda fits brief, sporadic requests. The API is stateless. A city cache can serve different activities and survive Lambda cold starts with DynamoDB. We keep a 15-minute refresh policy and allow cached forecasts up to 60 minutes old only after refresh failure. DynamoDB TTL aids storage cleanup. Application timestamps enforce freshness even when deletion lags. The provider client uses parallel calls with eight-second network timeouts and no automatic retries. The UI permits explicit retry.

## Time and optimisation

Use [start, end) intervals. Turn each UTC timestamp into a one-hour block. PM2.5 and wind are samples at the left edge, held constant until the next hour for scoring. Precipitation is a preceding-hour total, so attach the value at the right edge. A UTC hour starts at minute 30 in India. For example, 06:00–07:30 IST intersects 05:30–06:30 for 30 minutes and 06:30–07:30 for 60. If the PM2.5 samples are 10 and 40, the synthetic example gives 10 × 0.5 + 40 × 1 = 45 µg·h/m³. Its time-weighted mean is 30 µg/m³.

1. Validate the listed location, date, clock grid, duration and limits. Exclude past starts in live mode. The replay clock is the later receipt time of the pair.
2. Enumerate all starts in 15-minute steps with room to finish. Reject a start when any overlapping hour lacks PM2.5, wind or precipitation. Missing PM10 and temperature never affect ranking.
3. Compare each full hourly precipitation total and sampled wind against the user's limits, including partially overlapping hours. Check the optional PM2.5 ceiling per hour. These are organiser constraints.
4. Sum PM2.5 multiplied by overlap hours. Minimise this proxy, then distance to the requested start, then time. Show up to two non-overlapping backups chosen greedily in rank order. No valid start means abstention. Rejection counts reflect the first failure only.
5. Compare equal durations using preferred, earliest feasible and minimum starting PM2.5 baselines. A rejected preference gets a reason and no delta. Complexity is O(H + N × K + N log N) for H hourly samples, N candidate starts and K overlapping hours per session.

## Reliability and explanation

CAMS Global has about 45 km underlying spatial resolution and three-hour temporal resolution. Values served hourly can be interpolated. A 15-minute scheduling grid only represents organiser availability. Neither campus sensors nor quarter-hour forecasts are implied. Retrieval age is distinct from model issue age. Open-Meteo generationtime_ms measures API processing time. Model issue time stays unknown. No confidence percentage is calibrated. A full set of readings can still be wrong or elevated.

The deterministic provider renders verified evidence. The optional Amazon Nova 2 Lite provider uses Converse to select one extra fact by index from an allowlist. All numerical text comes from Python. Invalid outputs or exceptions yield an explicit deterministic fallback. The model never ranks sessions or writes arbitrary user-facing claims. Selection and failure paths have mock tests only. The current planner uses no trained local model and makes no claims of live generative AI.

Key limitations include correlated forecasts, a single-day IST form, eight fixed cities, no personal exposure model, no direct observation validation and no absolute pollution warning threshold. The UI shows the predicted range and whether a user ceiling is set. Consider postponing or moving indoors if options are unsuitable.

## How sensitive is the choice?

The comparison panel stress-tests two fixed, equal-duration sessions at a time. It uses the returned hourly series, without requesting another forecast. The slider sets a hypothetical maximum change in PM2.5 for each hour. The initial 5 µg/m³ is an example, with no assumed likelihood or calibration. Wind, rain, the schedule and the planner’s answer stay fixed. The control is hidden for an active PM2.5 ceiling because a change could invalidate a previously feasible session. It also requires a distinct feasible preferred start, complete coverage and agreement with the returned proxies.

For hour i let cᵢ be its PM2.5 concentration, aᵢ the chosen session's overlap in hours, and bᵢ the comparison session's overlap. The margin is the comparison proxy minus the chosen proxy. Each term is (bᵢ − aᵢ) × cᵢ. For a slider value q the allowed concentration in an hour runs from max(0, cᵢ − q) to cᵢ + q. To minimise the margin, use the lower endpoint for positive coefficients and the upper endpoint for negative coefficients. This is exact for independent bounded changes because every summand is linear. Shared minutes cancel. A positive minimum preserves the ordering, zero permits a tie and a negative minimum permits the other session to score lower.

For New Delhi at 15:00 versus 15:30 the hour from 15:30 to 16:30 cancels entirely. The two remaining half-hours give a nominal margin of 1.75 µg·h/m³. A ±1.75 µg/m³ change can produce a tie. At ±5 µg/m³ a reversal of up to 3.25 µg·h/m³ is possible. Against the non-overlapping 07:00 start the 15:00 session retains a margin of at least 47.55 µg·h/m³ under the same assumption. At the ±5.5 setting in the walkthrough the two worst-case margins become −3.75 and +46.05 µg·h/m³ respectively. The 15:00 score uses 0.5 × 34.9 + 1 × 34.3 = 51.75. The 15:30 score uses 1 × 34.3 + 0.5 × 38.4 = 53.50. The morning score uses 0.5 × 72.6 + 1 × 78.0 = 114.30. The identical 34.3 term cancels even if perturbed.

Each comparison is independent. A positive margin against one baseline cannot prove that the chosen start stays globally optimal.

## Nearby starts

If the preferred session scores strictly higher, the ranker projects the same feasible list onto the 15-minute grid within 30 minutes of the best start, including the best start itself. Thirty minutes is a scheduling convenience. These slots may overlap. The existing disjoint backups and ranking remain unchanged.

For every checked slot S the browser minimises the signed difference between the preferred score and S using the same shared-hour calculation. Only positive minima qualify. The displayed lower bound is the smallest of the qualifying minima. The list spells out the actual times so a gap stays visible. An empty list means no checked start has a strict advantage throughout the test. An invalid comparison suppresses the analysis. With a PM2.5 ceiling we skip this calculation because a perturbation could change feasibility.

A separate check minimises S minus the nominal winner. A negative value means this challenger can beat the winner under an allowed change. Zero permits a tie. Different challengers may win in different scenarios. No claim about unchecked starts follows.

For fixed feasibility, simply raising every concentration by the same amount adds that amount times the duration to every equal-length score. Optimising those upper scores would preserve their ranking. The comparison instead allows hours to differ within the hypothetical bound while applying each hour consistently to all sessions.

## Next engineering questions

1. How often do later forecast runs change the recommendation? Retain successive, timestamped forecasts and measure start-time changes before considering a re-planning alert.
2. How well do forecasts describe the field? Compare against independently sourced, time-aligned monitors where licence and station coverage permit. Report missingness and spatial separation alongside errors.
3. Would generated wording help organisers? First compare the deterministic explanation with a bounded evidence selector for factual correctness, latency and readability. The scheduler retains final authority.
