# WinterSense AI • 17 December 2026

New local Git project in ChatGPT Work. Confirmed the Winter Hacks rules and inspected real Hyderabad data from all three Open-Meteo services. Riyaz has confirmed event check-in. Target submission on 20 December by 20:00 IST.

Decisions: Python 3.12, one local/Lambda JSON service, React + Vite, fixed Indian city catalogue, UTC hourly joins, IST scheduling. Keep Nova optional. No resources created in Work and no AWS credentials here. Live deployment pending. The following log records successive checkpoints.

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

**Account review on the laptop** • The hackathon profile verified hackathon-dev in us-east-1. The two roles, stack, function, table and log group were absent. Neither CreateChangeSet nor PassRole simulation established an allow or deny. SAM CLI was absent and the package had not yet been built there.

**Updated deployment plan** • The previous SAM proposal is superseded. The new infrastructure/template.yaml is plain CloudFormation. An authorised administrator would create one stack with a dedicated runtime role and a narrow managed policy for hackathon-dev. No developer PassRole, stack write permission, deployment bucket or SAM installation. Signed HTTP API routes only. The local signer on 8788 uses temporary credentials. Port 8787 remains local. The app has not been deployed and no IAM grants have been applied.

**Checks in Work** • 69 tests passed. cfn-lint passed for us-east-1. Local packaging verified the signed-stage event shape and returned 51.90 in replay. Chromium verified recommendation and abstention on both the original local server and the new signer with a simulated AWS endpoint. The browser sent no AWS credentials. No real IAM, Gateway or cloud runtime test has been performed.

**17 December • Local build.** Template validation, Linux ZIP and Hyderabad replay passed. Avoid unapproved costs and leave provisioning on hold.

**Verification tools** • infrastructure/credits.py reports plan and relevant credit details without IDs. infrastructure/release.py performs an offline package check by default. Its explicit upload mode checks the target, code hash and revision and verifies six signed responses. 84 tests passed locally with simulated cloud responses. No live deployment, Bedrock inference, external publication or account changes were made here.

**17 December • Service coverage reviewed.** Model access and deployment remain unverified.

**CloudShell handoff** • infrastructure/stage.py checks the existing package and creates a local, ignored script with the reviewed template and a developer fingerprint. infrastructure/admin.py checks account, identity, active Free plan and template before an explicit create command. No change to the reviewed template or IAM grant. Tests in tests/test_stage.py include the generated script, blocked writes, sanitised failures and rollback handling. All 102 tests passed locally with AWS responses simulated. ZIP check, Ruff and cfn-lint passed. See docs/AWS.md for the deployment and teardown instructions.

**Next milestone** • Use sections 3–5 of docs/AWS.md for the administrative stack and laptop release. Record actual CREATE_COMPLETE, the Lambda hash check and all signed responses, including a live DynamoDB hit. The cloud inventory remains unconfirmed since the earlier read-only check. No repeat approval is needed within the agreed scope.

**Schedule in IST** • Dec 17 evening verify the laptop and review IAM. Dec 18 test the approved AWS route and decide on Nova based on actual access. Dec 19 verify cache and failure paths, rehearse and freeze features. Dec 20 morning regress and record, afternoon review links and submit before 20:00. Preserve overnight breaks.
