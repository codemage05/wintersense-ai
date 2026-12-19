# WinterSense AI • 19 December 2026

> Read the latest entry first. Earlier deployment instructions and counts are historical. The current demo uses SAM locally. Cloud changes remain paused.

New local Git project in ChatGPT Work. Confirmed the Winter Hacks rules and inspected real Hyderabad data from all three Open-Meteo services. Riyaz has confirmed event check-in. Target submission on 20 December by 20:00 IST.

Decisions: Python 3.12, one local/Lambda JSON service, React + Vite, fixed Indian city catalogue, UTC hourly joins, IST scheduling. Keep Nova optional. No resources created in Work and no AWS credentials here. Live deployment pending. The following log records successive checkpoints.

Ingestion milestone • eight Indian cities geocoded and fetched successfully, 96 hourly timestamps per city. Saved actual forecast replays with separate receipt times. 11 provider tests passed. Next implement interval ranking.

Engine milestone • backend/engine.py ranks 15-minute starts using full-window overlap and reports three baselines where feasible. 35 tests passed. Next connect the service and local UI.

API milestone • backend/api.py serves local and Lambda requests, with cache.py and explain.py. 50 tests passed. A real Open-Meteo request wrote to DynamoDB Local 3.3.2 and a restarted Python server read the same record. No AWS cloud calls or Nova inference. Next verify the React planner.

UI milestone • React/Vite production build passed. Chromium verified the saved Hyderabad scenario, PM ceiling abstention, reset, help and live request. Reviewed layouts at 1360 and 390 pixels. Next cross-check schedules against an independent implementation.

Evaluation milestone • 96 replay scenarios matched independent quarter-hour enumeration. 288 local HTTP requests. See evaluation/results.json. Next prepare the AWS deployment review.

AWS milestone • infrastructure/template.yaml passed cfn-lint in us-east-1. Built the Linux Lambda package locally and verified the replay response in isolation. See docs/AWS.md for estimates, role boundaries and cleanup. No upload, provisioned resources or permission changes.

## Prior milestones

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

## Earlier handoff • 18 December IST

**Cloud status** • Riyaz reported that CloudShell environment creation and Bedrock inference are blocked by account verification. The existing Pop!_OS CLI profile hackathon is authenticated as hackathon-dev. Do not repeat authentication setup. No evidence of a resource creation attempt in this account. Last observed AWS inventory was empty for the project. Never describe a simulated check as deployment evidence.

**Local deployment change** • The historical CloudShell section above is superseded. Generate the new ignored launcher using infrastructure/stage.py. Infrastructure code now lives in infrastructure/deploy.py and infrastructure/policies.py. One customer-managed user policy goes from a tightly scoped tagged API create grant to an API ID-specific stack policy and finally signed demo access. The administrator creates the restricted Lambda runtime role manually. The revised infrastructure/template.yaml creates nine resources without creating IAM policies or roles. The HTTP API, runtime role and user policy need separate cleanup. See docs/AWS.md for the exact permissions, console instructions, local commands, cost estimate and deletion order. No new cloud service is needed for explanations.

**Checks** • Deployment tests exercise the regenerated launcher against mocked CLI calls, including verification failure, denial, an expired plan, mismatched identity, nonempty gateway, role mismatch and stack rollback. The release and signed client check the saved API, identity and Free plan. No live IAM policy test has run. User approval covered restricted AWS access and eligible usage. The revised design requires temporary PassRole for just WinterSenseRuntime to Lambda and is presented for explicit administrator review before application. No administrator rights or IAM editing for the developer.

**Next** • Keep developing on the laptop while verification is pending. If provisioning is available, follow the staged instructions in docs/AWS.md and capture actual stack status, code digest verification and signed cache results. Remove deployment grants after release. If creation is blocked, preserve the local evidence, do not claim cloud deployment and check the event requirements before final recording.

**Schedule in IST** • Dec 17 evening verify the laptop and review IAM. Dec 18 test the approved AWS route and decide on Nova based on actual access. Dec 19 verify cache and failure paths, rehearse and freeze features. Dec 20 morning regress and record, afternoon review links and submit before 20:00. Preserve overnight breaks.

**Rehearsal and resilience** • infrastructure/rehearse.py loads the existing verified Linux ZIP in an isolated Python worker on 127.0.0.1:8789. The UI labels the simulation, reports percent differences and offers an explicit dated replay after live data failure. evaluation/check_package.py compares the running ZIP to the independent reference and the stored results. On 17 December IST all 96 cases matched through 288 local HTTP requests, including 61 recommendations and 35 abstentions. A live request timed out, another succeeded and wrote a forecast to DynamoDB Local, and a restarted Python process reported a DynamoDB Local hit. Chromium passed at widths 1360 and 390 with simulated provider failure and replay recovery. On 18 December, 115 local tests passed including the deployment and local preview coverage. The recorded local tests do not establish real AWS authorisation, performance or event eligibility.

**18 December • Pop!_OS laptop confirmation** • Riyaz ran evaluation.check_package successfully. All 96 scenarios matched with 61 recommendations and 35 abstentions. The 288 loopback HTTP calls measured 4.007 ms p50 and 5.148 ms p95. These are laptop replay timings only. infrastructure.stage verified the local package and developer identity, regenerated the launcher and prepared the first policy. It changed no AWS resources. 27 staging and policy tests passed again in Work. The next cloud step is administrative review and attachment of only the 01-start policy, then the local read-only check and empty HTTP API creation in us-east-1. IAM attachment, Free plan API read and creation are still unconfirmed.

## Earlier handoff • paid-plan finding, 18 December IST

The plan check superseded the earlier Free-plan assumption. The deployment guard stopped the operation before resource creation.

Updated infrastructure/deploy.py, tests/test_stage.py and docs/AWS.md. The default launcher now inspects an active paid account without writing. The approved creation test is available separately with the default endpoint disabled, no integration, no routes and no stage. It requires a positive USD plan balance and never enables the stack. Already-attached grants are independent of the local checks. Ordinary deployment, publishing, the signed client and Bedrock remain on hold. Continue local work on 8789. Next evidence is the read-only result and, if used, the single disabled API test. Remove temporary access and clean up any idle API per docs/AWS.md.

**Local regression** • 127 tests passed with mocked AWS calls, including the paid account response, zero and malformed balances, denial, verification blocks, repeat attempts and uncertain endpoint status. Ruff and offline ZIP verification passed.

**18 December • AWS denied the disabled API request** • On Pop!_OS, the launcher reported a paid plan and no project API before attempting creation. The explicit CreateApi request returned an access denial. The launcher suppressed the underlying error and stopped. Creation is unconfirmed. No subsequent stack deployment, release or Bedrock request is evidenced. Do not infer the cause from CloudShell verification or widen permissions. Next use infrastructure/diagnose.py to check inventory, starter policy, service role and CloudTrail. Current regression count 135 passed with simulated AWS replies. No further AWS writes from Work.

## 18 December IST • SAM local takes priority

The laptop now has working Docker Engine 29.1.3 without sudo and SAM CLI 1.175.0. The laptop's earlier read-only diagnostic saw no project API, a matching starter policy, an absent service-linked role and a generic CloudTrail denial. Leave cloud writes paused. No change to the paid-plan protections or cloud infrastructure.

Added the local SAM template, ZIP-based Makefile target, HTTP API v2 transport metadata and a loopback acceptance runner. The initial Python copy workflow omitted a native Pydantic library. The final Makefile workflow preserves every file in the release ZIP. The build now checks every ZIP member, then uses isolated host Python with site packages disabled for three replays. The checked-in forecast snapshots, planner, package, Python rehearsal and stored benchmark remain unchanged. Work ran SAM CLI 1.175.0 validation, lint and build. Both Docker commands reached the missing container runtime in Work. Laptop container verification is pending.

**React integration** • Vite SAM mode proxies the three application routes to port 3000, requires local invocation metadata and offers Hyderabad, Delhi and strict-limit replay shortcuts. The comparison panel exposes why a lower PM2.5 at the start can lose over the entire session. The production UI built successfully and the original packaged rehearsal passed desktop and mobile Chromium checks including live failure recovery. 147 Python tests passed. The development-only test harness used SAM CLI’s API provider and HTTP event/response code with a host Python runner and synthetic invocation context. All 96 reference cases matched through that harness. Chromium verified those routes via Vite at widths 1360, 850, 390 and 320, including wrong-server rejection and retry. No harness timings or synthetic request IDs are submission evidence.

**Read-only cloud follow-up** • Reviewed the actual CreateApi arguments and starter conditions against AWS's API Gateway V2 permissions reference. No static mismatch identified. The optional `python3 -I infrastructure/diagnose.py --related` adds a recorded tag check, user boundary indicator and narrowly timed service-linked-role event search. Tested with synthetic AWS responses only. The reason for denial remains unknown. No grants, charges, account calls or resource creation from Work. The original CloudFormation, release checks and account protections are unchanged.

## SAM handoff • 18 December 2026 IST

**Ready for laptop verification** • See [SAM.md](SAM.md) for the exact terminal order and [DEMO.md](DEMO.md) for the 2 minute 40 second recording plan. Use the existing project and ZIP. Run `bash sam.sh start`, then `bash sam.sh ui` in a second terminal once the API listens. Run `bash sam.sh benchmark` in a third. Await evidence from actual Docker invocations, the live SAM HTTP listener, the React request ID match and the independent SAM benchmark before claiming those results.

**Work verification** • From a separate clean checkout, installed the locked Python and Node dependencies, passed 150 tests, recreated the Linux ZIP, passed both forms of SAM validation and the Makefile build, verified ZIP contents and all three isolated host replays, built the standard React UI and passed 96 cases over 288 requests on the original Python rehearsal. Ruff passed. The two SAM Docker commands stopped because Work has no container runtime. The earlier SAM routing harness used host Python only. No public release, video upload, AWS write or submission. The separate cloud path remains paused.

**Laptop SAM HTTP evidence · 21:39 IST** • Riyaz ran all three terminals. The Terminal 1 excerpt starts mid-stream. It contains 100 successful POST /recommendations responses on loopback and 99 distinct, complete START/END/REPORT sequences for the warm Python 3.12 Planner. No failures appear in the excerpt. This confirms the SAM local HTTP handler ran on the laptop. Startup lines and the individual CLI invocation results are outside the excerpt. Check Terminal 3's final summary for the full 96-case comparison and match a fresh React request ID in Terminal 1. No rerun needed if those results are available. Cloud status remains unchanged.

## Laptop verification • 18 December 2026 IST

**End-to-end SAM local confirmed.** Riyaz's Terminal 2 passed health, locations, Hyderabad, Delhi, the strict ceiling and invalid-request checks before Vite started in SAM mode on 5173. The screenshot shows the New Delhi forecast replay, a Lambda invocation ID, 15:00–16:30 and the expected 51.75 versus 114.30 and 53.50. The earlier log covers a different time, so the exact screenshot ID has not been paired with a terminal line. No standalone CLI invocation transcript was supplied.

**Terminal 3** • The laptop SAM benchmark matched 96 of 96 scheduling cases, 61 recommendations and 35 abstentions. 288 warm loopback requests measured 25.051 ms p50 and 34.094 ms p95. The user's local report remains in the ignored .aws-sam directory. The terminal summary is the source for the measurements here. Work did not run a Docker engine. Keep this successful version available during further UI work. No cloud deployment, paid resources, Nova inference, external publication or submission in this step.

**Forecast sensitivity** • Added an optional client-side stress test of each fixed pair in the comparison panel. It uses the returned hourly series and overlap differences, shares the same perturbation within an hour and floors concentrations at zero. With a hypothetical ±5 µg/m³ in the Delhi replay, the 15:00 start retains at least 47.55 µg·h/m³ over 07:00. The result versus 15:30 can reverse by up to 3.25. This changes no rankings and estimates no forecast probabilities. Five Node tests passed, including a separate exhaustive quarter-hour oracle. The existing Lambda ZIP is unchanged.

**Benchmark panel** • The SAM-only Vite middleware checks the local report against the recorded scheduling cases before sending a timestamp and summary metrics to React. No raw request archive or credentials are served. The panel reads the saved run on demand and handles a missing or mismatched report without disabling the planner. Work checked both dialogs and the existing planner via Chromium at 320, 390, 850, 930 and 1360 pixels using the host test harness with a separate test report. 150 Python and seven Node tests passed. Vite production build passed. The new panels still need a visual check with the original report on Pop!_OS. No change to the original Lambda package or to the SAM API.

## Laptop panel verification • 18 December 2026, 21:58 IST

Both new panels were verified on Pop!_OS. At ±5.5 µg/m³ in the 90-minute New Delhi example, the chosen 15:00 session stays at least 46.05 µg·h/m³ below the 07:00 proxy. The 15:30 session could become lower by 3.75. This is a bounded what-if comparison, with no assigned probability. The saved 21:39 IST run shows 96/96 matches, 61 recommendations, 35 abstentions, 288 warm local API requests and 25.051/34.094 ms median/p95. The numbers of strictly lower scores were 49/49 versus a feasible preference, 52/61 versus the earliest start and 20/61 versus the lowest starting concentration.

The verified planner, SAM template, ZIP, snapshots and benchmark are unchanged. The current milestone is release preparation. Use [the recording guide](DEMO.md) for a fresh request-ID match and a continuous walkthrough. The account-side API creation denial remains unresolved. No further provisioning is required for the local demonstration. Public repository, recorded video and submission are pending. Keep the full working history private pending review of personal billing information.

## Pre-submission audit • 18 December 2026 IST

The review snapshot ending at `a442087` has 29 commits. Every one lists Codex as both author and committer. The audit commit uses the same workspace identity. The README and recording draft disclose substantial AI assistance. The 28 earlier event commits retained their messages, order, identities and timestamps in the privacy-filtered history. Keep the separate private working repository private. Review the retained participant name, generic IAM naming and historical account status notes before publication. At the time of that audit the original-code licence was undecided.

The host benchmark now protects the recorded reference and checks baseline arithmetic and repeat consistency. The offline audit found 20 lower scores and 41 ties versus the earliest minimum-start heuristic. In 19 cases the planner beats every tied minimum start. An extreme test accounts for 24 of 35 abstentions. Added a mobile result link, clearer rule-based and regional scope, benchmark context, and tests for the ±5.5 example. No planner, replay, SAM template, cloud policy or deployment changes.

Work passed 156 Python tests and eight Node tests. Host Python and the packaged rehearsal reproduced all 96 decisions. SAM CLI validation, lint, build and isolated artifact checks passed. Docker runtime commands could not run here. Browser checks used the Python rehearsal and a local SAM routing harness with a host test double. The earlier laptop measurements are historical. Rebuild this checkout and record fresh laptop evidence before release. No publication, cloud write, inference, video upload or submission in this audit.

## Laptop release verification · 19 December 2026 IST

Riyaz tested the audited release at `7ff76db` in a separate checkout. The SAM HTTP checks passed. The terminal summary and the report panel for the 11:30 IST run agreed on 96 matches, 61 recommendations and 35 abstentions. The 288 warm loopback calls measured 27.775 ms median and 35.062 ms p95. After the local server restarted, the Hyderabad click showed the same eight-character Lambda request prefix in React and the SAM log. This verifies a local request path. The earlier timing summaries describe different runs.

The approved MIT terms for original code and separate data and package credits are recorded in [LICENSE](../LICENSE) and [THIRD_PARTY.md](../THIRD_PARTY.md). The README identifies Riyaz as the sole participant and describes the use of ChatGPT Work and Codex. Historical commit identities are preserved.


## 19 December · Nearby-start release candidate

The published fallback is `cab89d3`. The isolated feature branch is `feature/nearby-starts`. It uses existing feasible sessions, preserves rankings and backups, and adds only an optional response projection and local comparison. Cloud provisioning and inference remain paused.

Work checks on the implementation passed 166 Python tests and 11 frontend tests, the React build, ZIP packaging, SAM validation, template lint, SAM build and three isolated host replays. All 96 prior decision responses matched the fallback after excluding timing, request IDs and the optional field. Host and ZIP HTTP benchmarks each matched 61 recommendations and 35 abstentions. The independent [nearby audit](../evaluation/README.md#nearby-start-audit) matched both paths. The packaged rehearsal passed the 34.5 duration change and invalid HTTP check. Browser checks covered 1440, 1024, 390 and 320 px widths, including a deliberately omitted intermediate slot.

The Work environment lacked Docker. Its checks above used the host and packaged rehearsal. No participant observations have been assumed.

## 19 December · Nearby starts verified on the laptop

Riyaz ran the [SAM checks](SAM.md#nearby-start-verification) on the feature checkout based on `7180f4c` with two additional regression tests. The local API passed health, locations, three replays and invalid-request handling. The Lambda request prefixes in the React screenshots matched the SAM terminal. The independent Node comparison matched all five bounds across 46 eligible and 50 suppressed scenarios. At a fixed 34.5 µg/m³ ceiling the automated Delhi test reproduced 0/43 starts for 90 minutes and 1/45 for 60 minutes, at 15:30–16:30 IST.

The saved SAM local benchmark at 18:52 IST agreed with the terminal on 96 matches, 61 recommendations and 35 abstentions. Across 288 warm loopback HTTP requests, p50 was 27.034 ms and p95 was 38.614 ms. These timings apply only to this laptop run. The two added regression tests and [decision record](ENGINEERING_DECISIONS.md) document the ranking reversal, the missing-slot example and the assistance used.
