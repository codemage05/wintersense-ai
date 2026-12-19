# Engineering decisions

## Decision

I examined how a college sports captain could adjust outdoor
practice timings when the recommended slot is unavailable.
Even if the optimal starting time cannot be booked, nearby
alternatives may still provide lower predicted pollution
exposure than the preferred morning session.

WinterSense examines feasible starting times within 30
minutes on either side of the recommendation. This gives
the captain flexibility while preserving the original
scheduling recommendation.

## Derivation

I compared two 90-minute practice sessions starting at
14:30 and 15:00 using the saved Delhi forecast.

Both sessions share 30 minutes in each of the two forecast
intervals. These shared contributions cancel when calculating
the difference between their exposure scores.

The remaining difference depends on the unmatched half-hour
of each session.

Original difference:
0.5 × (34.9 - 34.3) = +0.30 µg·h/m³

After hypothetical forecast changes:
0.5 × (34.4 - 34.8) = -0.20 µg·h/m³

The positive difference originally favours 15:00. When the
difference becomes negative, 14:30 becomes preferable because
its predicted exposure proxy is now lower.

## Counterexample

I examined hypothetical hourly PM2.5 changes within a bound
of ±0.5 µg/m³. The 14:30 reading decreased from 34.9 to 34.4,
while the 15:30 reading increased from 34.3 to 34.8.

The minimum signed margins against the original 15:00
recommendation were:

07:00 = +61.05 µg·h/m³
15:30 = +1.25 µg·h/m³
14:30 = -0.20 µg·h/m³

Each minimum represents a separate worst-case comparison
within the same perturbation bound.

The original recommendation remains preferable to both
previously displayed alternatives, but another feasible
start at 14:30 can outperform it. This demonstrates why
checking only two alternatives is insufficient to establish
that a recommendation remains optimal.

## Trade-offs

I retained the original forecast-based recommendation because
the sensitivity analysis uses hypothetical changes without
calibrated probabilities. The nearby-start analysis provides
additional flexibility without replacing the original
optimisation algorithm.

If every hourly PM2.5 concentration increases uniformly by
0.5 µg/m³, every 90-minute session receives the same additional
exposure score of 0.5 × 1.5 = 0.75 µg·h/m³.

Therefore, the ranking remains unchanged for equal-duration
sessions when feasibility remains fixed.

I also examined why qualifying starts should be displayed
individually. If 15:15 is unavailable, displaying a continuous
range from 14:30 to 15:30 could incorrectly suggest that
15:15 is available. Listing the exact qualifying times
prevents this misunderstanding.

## Checks and limitations

I ran two regression tests locally, and both passed.

The first test verifies that a nearby practice session can
outperform the original recommendation under bounded forecast
changes, even when the previously displayed comparisons
remain favourable.

The second test verifies that an unavailable scheduling
candidate is excluded from both the qualifying timestamps
and the formatted output.

ChatGPT Work independently executed all 13 frontend tests
and performed temporary mutation checks. The regression
tests detected incorrect sensitivity calculations and
missing-slot handling.

The forecast changes are hypothetical and do not establish
actual prediction accuracy. Weather and scheduling feasibility
remain fixed during this analysis.

The exposure score represents an ambient concentration-time
proxy. It does not measure actual inhaled pollution or
guarantee medical safety.

On 19 December 2026, I ran the updated planner locally using AWS SAM
CLI and Docker. The HTTP checks passed, including the invalid request.
The nearby analysis matched the independent calculation at all five
bounds across 96 cases (46 eligible, 50 suppressed). The automated
Delhi replay held the ceiling at 34.5 µg/m³. No 90-minute start fit
out of 43. Shortening practice to 60 minutes left one of 45 starts,
15:30–16:30 IST.

The separate scheduling benchmark matched all 96 replay decisions.
The 288 warm requests measured local HTTP latency on my laptop.
These checks did not measure cloud performance or forecast accuracy.

## My role and assistance

I am the sole participant and project maintainer. I configured
the local development environment, installed Docker and AWS
SAM CLI, ran the application locally and reviewed the
scheduling recommendations and benchmark results.

I worked through the Delhi exposure calculations and examined
how hypothetical forecast changes can reverse the ranking of
nearby practice sessions.

ChatGPT provided the JavaScript implementations for both
regression tests, including the response objects, assertion
structure and expected values. I incorporated the code into
my local project, ran the tests and reviewed the results.

ChatGPT Work and Codex provided substantial assistance with
architecture, implementation, frontend development, testing,
documentation and independent verification. ChatGPT also
helped me understand the mathematical reasoning and draft
this engineering decision record.

I am responsible for reviewing the implementation, validating
its behaviour and understanding the system's assumptions,
limitations and engineering trade-offs.
