# WinterSense AI • 17 December 2026

New local Git project in ChatGPT Work. Confirmed the Winter Hacks rules and inspected real Hyderabad data from all three Open-Meteo services. Separate event check-in remains for Riyaz to confirm. Target submission on 20 December by 20:00 IST.

Decisions: Python 3.12, one local/Lambda JSON service, React + Vite, fixed Indian city catalogue, UTC hourly joins, IST scheduling. Keep Nova optional. No resources created, no AWS credentials here, verification pending. The following log records successive checkpoints.

Ingestion milestone • eight Indian cities geocoded and fetched successfully, 96 hourly timestamps per city. Saved actual forecast replays with separate receipt times. 11 provider tests passed. Next implement interval ranking.

Engine milestone • backend/engine.py ranks 15-minute starts using full-window overlap and reports three baselines where feasible. 35 tests passed. Next connect the service and local UI.

API milestone • backend/api.py serves local and Lambda requests, with cache.py and explain.py. 50 tests passed. A real Open-Meteo request wrote to DynamoDB Local 3.3.2 and a restarted Python server read the same record. No AWS cloud calls or Nova inference. Next verify the React planner.

UI milestone • React/Vite production build passed. Chromium verified the saved Hyderabad scenario, PM ceiling abstention, reset, help and live request. Reviewed layouts at 1360 and 390 pixels. Next cross-check schedules against an independent implementation.

Evaluation milestone • 96 replay scenarios matched independent quarter-hour enumeration. 288 local HTTP requests. See evaluation/results.json. Next prepare the AWS deployment review.

AWS milestone • infrastructure/template.yaml passed cfn-lint in us-east-1. Built the Linux Lambda package locally and verified the replay response in isolation. See docs/AWS.md for estimates, role boundaries and cleanup. No upload, provisioned resources or permission changes.

## Current handoff

53 tests passed including explicit precipitation alignment, strict date format and unavailable preferences. Clean startup verified in a separate directory using bash start.sh, Python 3.12.16 and Node 24.24.0. The laptop build subsequently passed on Pop!_OS with all 53 original tests. Vite reports non-fatal client directive warnings in Lucide. The browser tests passed. There is no public repository, public URL, uploaded video or submission yet. The runtime account has not been accessed from Work.

**Laptop verified, 17 December around 18:06 IST** • Riyaz confirmed a working Hyderabad replay and supplied New Delhi screenshots. The live request used forecasts retrieved at 18:04 IST from process memory. All 43 candidate starts fit the initial limits. The 90-minute optimum scored 51.75 µg·h/m³ compared with 114.30 for 07:00 and 53.50 for the lowest starting concentration. With a 1 µg/m³ ceiling all windows failed. These are forecast comparisons. The memory hit establishes local cache use only. No provider snapshots or laptop data were added to the benchmark.

**Read-only readiness check** • Added infrastructure/preflight.py and tests/test_preflight.py. All 56 tests passed in Work, including three simulated CLI tests. No live AWS access from this workspace. See docs/AWS.md for the laptop check and permission boundaries.

**Next milestone** • Run the AWS review under the local hackathon profile, confirm event check-in and review a tightly scoped cloud deployment. Before any billable action confirm credit eligibility, expiry, account plan, relevant roles and explicit approval. Bedrock verification remains pending. Keep the existing 19:12 IST reminder. Never commit credentials.

**Schedule in IST** • Dec 17 evening verify the laptop and review IAM. Dec 18 test the approved AWS route and decide on Nova based on actual access. Dec 19 verify cache and failure paths, rehearse and freeze features. Dec 20 morning regress and record, afternoon review links and submit before 20:00. Preserve overnight breaks.
