# WinterSense AI

**Find a lower-exposure time for a whole outdoor practice session.**

Solo AWS Winter Hacks project by [Riyaz Dudekula](https://github.com/codemage05). [My role and AI assistance](#solo-participation-and-ai-assistance) · [MIT licence](LICENSE) · [Third-party credits](THIRD_PARTY.md)

[Watch the demo](https://youtu.be/vf7ZG2D2sSc) · [How I checked the Delhi decision](docs/ENGINEERING_DECISIONS.md) · [Benchmark and limits](evaluation/README.md)

**My contribution.** I scoped the scheduling problem, ran the planner locally with Docker and AWS SAM, and checked how forecast changes could reverse the ranking of nearby starts. The [decision record](docs/ENGINEERING_DECISIONS.md) walks through my calculations and the tests I ran. ChatGPT and Codex assisted substantially with implementation, tests and documentation.

**One scheduling example.** In a saved Delhi forecast, a PM2.5 ceiling of 34.5 µg/m³ ruled out all 43 starts for a 90-minute session. Keeping the ceiling fixed and shortening practice to an hour left one option, 15:30–16:30 IST.

A college captain has one ground and needs 90 minutes of cricket practice between 06:00 and 18:00. WinterSense checks regional PM2.5, precipitation and wind forecasts for every overlapping hour. It ranks feasible starts, compares the preferred time and explains when no window qualifies.

This is a timing-focused variation on [Winter Hacks’ Clear Air Window](https://www.wemakedevs.org/aws/winter). We use one regional forecast per city. We cannot compare grounds or report station freshness. WinterSense AI is the project name. The application uses deterministic scheduling on external model forecasts. It trains no model and calls no generative model in this demo.

**Why the full session matters** · In the 18 December New Delhi forecast replay, the earliest feasible start with the lowest starting PM2.5 is 15:30. Starting half an hour earlier gives a lower 90-minute exposure proxy of 51.75 versus 53.50 µg·h/m³. The preferred 07:00 start scores 114.30. This comparison uses a saved regional forecast and cannot establish safety.

## AWS SAM local demo

Eight Indian cities, labelled forecast replays and optional live Open-Meteo data. AWS SAM CLI builds the existing Python 3.12 Lambda package and provides local HTTP API v2 routes. Vite forwards React requests to the local runtime. The local mode uses deterministic explanations. Cloud deployment and Bedrock inference remain on hold.

Start with [the clean checkout steps](docs/SAM.md#clean-checkout-only) for first-time setup, including GNU Make, Docker and the Lambda ZIP. For a prepared checkout, run each command in a separate terminal at the project root.

| Terminal | Command | Purpose |
| --- | --- | --- |
| 1 | `bash sam.sh start` | Validate, build, invoke three replays and start SAM on 3000. Leave running. |
| 2 | `bash sam.sh ui` | Check the API and launch [React](http://127.0.0.1:5173/). |
| 3 | `bash sam.sh benchmark` | Optional independent replay evaluation against the running API. |

Use **Hyderabad**, **Compare Delhi** and **Strict limit** to reproduce the three decisions. No AWS account is required. The [project log](docs/PROJECT_STATE.md) records the Pop!_OS Docker run and separates it from the host-only development checks.

**SAM local on 19 December 2026, 18:52 IST** · All 96 scheduling cases matched a second calculation on the same inputs, with 61 recommendations and 35 abstentions. This checks the scheduling logic. Forecast accuracy and cloud performance were outside the evaluation. Of those abstentions, 24 used a deliberately extreme ceiling. Across 288 warm loopback HTTP requests, median latency was 27.034 ms and p95 was 38.614 ms. The planner beat the earliest minimum-PM2.5 start in 20 of 61 feasible cases and tied in 41. The mean reduction was 0.377 µg·h/m³, with a median of zero. [Evaluation and limits](evaluation/README.md).

The separate nearby-start check matched the reference at five hypothetical bounds across 46 eligible and 50 suppressed cases. [Engineering decisions and test authorship](docs/ENGINEERING_DECISIONS.md).

### Explore the decision

- Select **Compare Delhi → Test forecast changes**. Try ±1.75 and ±5.5 µg/m³. The 15:00 choice can trade places with 15:30 while retaining a large advantage over 07:00. These are hypothetical changes to hourly forecasts, with no probability attached.
- At ±5.5, **Nearby starts** lists five actual times, including the recommendation. Even the smallest lead over 07:00 in this test is 44.30 µg·h/m³. The ranking within those five can change. [How the comparison works](docs/ARCHITECTURE.md#nearby-starts).
- Still on Compare Delhi, set a planning ceiling of **34.5 µg/m³**. All 43 starts for 90 minutes fail. Change only the duration to 60 minutes. Exactly one start fits, 15:30. This example tests a constraint, without assigning medical meaning to the number.
- Select **Benchmark** beside the SAM indicator to see the last matching local report. The timestamp, measurements and baseline counts come from your saved run. No login or hosted backend is needed.

## Python-only run on Pop!_OS

From the extracted project folder, use Python 3.12 with venv, Node 22.24 or compatible and npm. No AWS credentials are needed. The first run needs internet for dependencies.

```bash
bash start.sh
```

Open [the planner](http://127.0.0.1:8787). The script creates a virtual environment, installs pinned packages, runs tests, builds the UI and starts a loopback server. Stop with Ctrl+C. For subsequent runs without dependency or UI changes use `.venv/bin/python -m backend.local`. Replay works offline after setup. Live requests require internet. If venv reports that ensurepip is missing on Pop!_OS, install the matching python3.12-venv package.

## Three checks to try

1. Open the default Hyderabad replay for 18 December. The preferred 07:00 session has a predicted concentration-time proxy of 66.55 µg·h/m³. The 11:30–13:00 window scores 51.90 across the full 90 minutes. Open the evidence panel to see all three baselines.
2. Expand Weather & air limits. Set the PM2.5 ceiling to 1 and select Find best window. The engine abstains. This deliberately restrictive setting is a test input, not health advice.
3. Reset and switch to Live forecast. Choose a listed city and date. Repeat the request and check the cache label. A failed provider never triggers a silent switch to replay.

## Development

```bash
source .venv/bin/activate
python -m pytest -q
npm --prefix frontend test
ruff check backend tests evaluation infrastructure sam-local
python -m evaluation.benchmark
python -m evaluation.replay_audit
python -m evaluation.nearby
git log --oneline
```

For React hot reload, leave the Python server running and use `npm --prefix frontend run dev` in another terminal. Open the URL Vite prints. Production builds use `npm --prefix frontend run build`. The default API origin is same-origin.

## How it works

The activity label records organiser intent. All activities use the same environmental calculation. Only required duration, availability, preference and explicit limits affect the choice. An organiser can optionally supply a PM2.5 ceiling. No medical thresholds are built in. A comparatively lower exposure proxy cannot establish safety.

- [Architecture and algorithm](docs/ARCHITECTURE.md) covers time alignment, missing data, assumptions, tie breaks and limitations.
- [API](docs/API.md) defines the HTTP contract. [Data](docs/DATA.md) records provenance, attribution and terms.
- [Evaluation](evaluation/README.md) documents 96 scenarios and the actual independent checks.
- [AWS review](docs/AWS.md) describes local DynamoDB, CloudFormation configuration and signed API access, runtime permissions, cost assumptions and cleanup.
- [Project state](docs/PROJECT_STATE.md) and [demo checklist](docs/DEMO.md) support handoff.

## Solo participation and AI assistance

**Sole participant and maintainer** — Riyaz Dudekula ([@codemage05](https://github.com/codemage05)). Riyaz scoped the scheduling problem, chose local AWS SAM when cloud provisioning was blocked, configured Docker and SAM on Pop!_OS, ran the release benchmark and checked a React request against its Lambda invocation in the SAM log.

**AI tools** — OpenAI ChatGPT Work and Codex generated substantial portions of the design, implementation, UI, tests and documentation. They also assisted with research and review. All 31 commits through `cab89d3` record Codex as both Git author and committer. The nearby-start implementation, its automated checks and accompanying release documentation also used Codex. See the Git log for individual contributions. That identity records tool use. Riyaz entered the event alone.

## Licence and data

The [MIT licence](LICENSE) covers original project code. Forecasts, city data and third-party packages retain their own terms. Data adapted from Open-Meteo, Copernicus CAMS Global and GeoNames under CC BY 4.0. CAMS ENSEMBLE credited as requested by Open-Meteo. See [third-party credits](THIRD_PARTY.md) and [data provenance](docs/DATA.md).

## Rehearse with the actual Lambda package

From the project root with the virtual environment active and the UI and ZIP already built, run `python3 -m infrastructure.rehearse`. Open [the local rehearsal](http://127.0.0.1:8789). Use `python3 -m evaluation.check_package` in a second terminal to verify all 96 scheduling cases. No AWS credentials, inference or hosted services are needed for replay. Only live forecasts call Open-Meteo. See [AWS.md](docs/AWS.md) for the local terminal deployment, IAM review and teardown. The standard UI on port 8787 and the signed AWS client on port 8788 are separate modes.

## About this review copy

The event history was filtered in a separate checkout for privacy. It preserves the original order, authors, dates and commit messages. Affected Git identifiers differ. Account amounts and personal expiry dates were removed from the notes, corresponding tests use example amounts and dates, and the optional deployment check uses the earlier event close as its review cutoff. The privacy pass did not change the planner, local SAM implementation, frontend, evaluation data or weather replays. Subsequent audit changes to the UI, test harness and documentation are recorded separately in Git. Cloud deployment remains on hold.
