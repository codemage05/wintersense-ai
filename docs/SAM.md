# Run WinterSense through AWS SAM locally

SAM CLI runs a Python 3.12 Lambda runtime in Docker on your computer. Vite serves React on 5173 and forwards three same-origin routes to SAM on 3000. Both listeners bind to 127.0.0.1. The scheduler, input validation, replay data and explanations come from the same Lambda ZIP used by the separate Python rehearsal.

If this is your first run, complete [Clean checkout only](#clean-checkout-only) first.

## Prepared checkout

Open separate Bash terminals in the root of the **same checkout**. Use the first two to run the application. Start Terminal 1 first. The launcher activates the project virtual environment automatically.

**Terminal 1 · SAM**

```bash
bash sam.sh start
```

Leave it running. Expect both template checks, a successful build, three isolated host checks, then three individual Docker invocations with PASS lines. Wait for SAM to mount the routes and listen on port 3000. The first run may need time and internet to download the public Python 3.12 image. A message about no current session and a default account ID is expected. Ignore SAM’s generic deploy and sync suggestions.

**Terminal 2 · browser application**

```bash
bash sam.sh ui
```

This checks health, the catalogue, all three decisions and an intentionally invalid body before starting Vite. A single 422 in Terminal 1 is expected for that invalid request. Open [the React planner](http://127.0.0.1:5173/). Port 3000 serves only the API. Keep both terminals running.

**Terminal 3 · optional benchmark before recording**

```bash
bash sam.sh benchmark
```

Let it finish before using the UI again. It runs six acceptance requests, then 288 measured requests over 96 scenarios. Expect 61 recommendations and 35 abstentions. A success writes `.aws-sam/sam-results.json` with a UTC timestamp, cases, comparisons and local latency. Never substitute a previous receipt for a failed run. This file stays outside Git and `evaluation/results.json` stays unchanged. Use only timings from the specific environment you are describing.

### Updating a working SAM session

For a different checkout or release, stop the previous Vite and SAM listeners with Ctrl+C first. Build from the new checkout, start the two terminals, and run the benchmark there. Use the new timestamp. Never copy a report between revisions.

Open **Benchmark** in the SAM bar to check the saved run time, baseline comparisons and latency. The panel reads a fixed local report through a Vite-only route. It makes no Lambda invocation. If the report is unavailable or differs from the checked-in cases, the panel explains how to create another. A new run is only needed for a missing report or new measurements.

Select **Compare Delhi → Test forecast changes** below the comparison bars. Move the slider to zero, then ±1.75 and ±5.5 µg/m³. The close afternoon comparison can tie and reverse. The morning comparison holds at these settings. This calculation runs in the browser on the returned hourly data and does not change the original forecast or recommendation. [Method and assumptions](ARCHITECTURE.md#how-sensitive-is-the-choice).

## Clean checkout only

On Linux x86_64, use Python 3.12 with venv, GNU Make, Node.js 22.24 or a compatible release, npm, Docker Engine running as your user and AWS SAM CLI. The local launcher needs no AWS CLI, cloud credentials, IAM policy, CloudShell, Java, Bedrock or external database. The reference laptop has SAM CLI 1.175.0 and Docker Engine 29.1.3. If `command -v make` is empty, install GNU Make with `sudo apt install make` on Pop!_OS.

Run these once from the root of a fresh clone. Internet is needed for packages and the initial Docker image.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci --no-audit --no-fund
python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run build
python -m evaluation.benchmark
python -m evaluation.replay_audit
bash infrastructure/package.sh
```

Then follow [Prepared checkout](#prepared-checkout) in that same directory. Benchmark in Terminal 3 to populate the saved report. The host benchmark in the setup block writes its own separate report. Rebuild the ZIP with `source .venv/bin/activate && bash infrastructure/package.sh` after backend, snapshot or dependency changes. Restart Terminal 1. The UI uses Vite development mode and does not need a separate frontend build.

## Three reproducible examples

Select the numbered buttons above the form. Each restores the same 90-minute cricket practice on 18 December 2026, 06:00–18:00 IST, with a 07:00 preference. They load saved forecasts captured on 17 December. The buttons submit inputs and the handler calculates every result. All proxies below are in µg·h/m³.

| Button | Result | What to show |
| --- | --- | --- |
| Hyderabad | 11:30–13:00, 51.90 vs 66.55 at 07:00 | All 43 starts fit. The predicted proxy falls 22.0%. |
| Compare Delhi | 15:00–16:30, 51.75 vs 114.30 at 07:00 | A 54.7% reduction in the proxy. The lowest starting value at 15:30 leads to 53.50 over the full session. |
| Strict limit | New Delhi, 0 of 43 fit, `pm_limit` | The intentionally restrictive 1 µg/m³ ceiling excludes all windows. There is no best or alternative window. |

The ceiling is a test input. These are regional forecast comparisons. They cannot certify safety or measure inhaled dose. Live forecast is a separate, explicit network request to Open-Meteo and may use an in-memory cache. The SAM template selects deterministic explanations. It requests no model inference.

## What the launcher executes

`sam.sh` uses the installed SAM CLI. The shell environment outside the launcher is unaffected. The launcher removes inherited AWS variables, isolates config and credentials with `/dev/null`, disables metadata lookup and SAM telemetry, preserves the Docker context and fixes the local region to us-east-1. It removes conflicting forecast table, provider and API settings. The SAM environment marker is supplied by the local runtime.

| Command | Behaviour |
| --- | --- |
| `bash sam.sh build` | Check the original ZIP against the backend. Write three v2 events under `.aws-sam/events/` from `frontend/scenarios.json`. Run `sam validate`, `sam validate --lint` and `sam build` for `sam-local/template.yaml`. Compare every ZIP entry with the built function and run isolated Python replays. |
| `bash sam.sh invoke` | Check the build and execute `sam local invoke Planner` for hyderabad.json, delhi.json and strict.json. Verify the response envelope, invocation headers, replay source, deterministic provider and expected values. |
| `bash sam.sh api` | Check the build then run `sam local start-api --template .aws-sam/local-build/template.yaml --host 127.0.0.1 --port 3000 --warm-containers EAGER`. Use this to restart the server after a successful build and invoke. |
| `bash sam.sh start` | Build, invoke and start the HTTP API in sequence. A failed step stops the sequence. |
| `bash sam.sh smoke` | Run the six loopback checks without opening Vite. |
| `bash sam.sh ui` | Run smoke checks, then Vite in SAM mode with a fixed proxy and strict port 5173. |
| `bash sam.sh benchmark` | Validate the transport on every response and compare against both the independent reference implementation and the saved cases. |

`sam-local/Makefile` extracts the verified ZIP into SAM's artifacts directory. It preserves the native Pydantic library that the default Python source copy can omit. The build adds one small adapter, `sam_entry.handler`. It requires SAM's local flag and HTTP API payload version 2.0, then calls `index.handler` unchanged. The two additional response headers report the transport and Lambda context request ID. Match the short ID in React with the full ID under **Forecast sources & decision details** and the request ID in Terminal 1. These headers help detect accidental misrouting. They provide no authentication.

For a direct single invocation after building, the launcher runs the equivalent of the following in its isolated environment. Prefer `bash sam.sh invoke` to keep your cloud profile out of the local runtime.

```bash
sam local invoke Planner --template .aws-sam/local-build/template.yaml --event .aws-sam/events/delhi.json
```

## Recovery and cleanup

- **ZIP missing or changed** — Activate the virtual environment, run `bash infrastructure/package.sh` and retry `bash sam.sh start`. Use only your own build of the trusted source.
- **No container runtime** — Confirm Docker is running for your current user. A missing public image needs an internet connection for the initial pull. Leave AWS credentials alone.
- **Port busy or missing SAM header** — Stop the old process using that port and retry. Check `curl -i http://127.0.0.1:3000/health` for HTTP 200 and both WinterSense headers. Port 8787 is the plain Python server, 8789 is the package rehearsal and 8788 is reserved for the signed client.
- **Invalid request or failed replay** — Check Terminal 1, rebuild if inputs changed and rerun the acceptance checks. Do not record a failed invocation as a success. The default demo uses replay and makes no weather-provider requests.
- **Stop** — Press Ctrl+C in Terminal 2, then Terminal 1. If interrupted, inspect `docker ps` and stop only a confirmed leftover project container. Generated `.aws-sam/local-build/`, `.aws-sam/events/` and `.aws-sam/sam-results.json` are disposable. Preserve `.aws-sam/planner.zip` for the other rehearsal. There is no cloud cleanup for the local commands.

The local template has unauthenticated routes for loopback use. Never deploy or sync it. The separate [cloud design and restrictions](AWS.md) use `infrastructure/template.yaml`, IAM-authorised routes and the original billing checks.

[AWS SAM validate](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-validate.html) · [Build](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-build.html) · [Invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-local-invoke.html) · [Start API](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-local-start-api.html)

## Nearby start verification

Stop any previous SAM or Vite listener before switching checkouts. Run the clean checkout block once for the new directory. In Terminal 1 run `bash sam.sh start`, which includes both build and local invoke. In Terminal 2 run `bash sam.sh ui`. In Terminal 3 use the same project directory and run the following.

```bash
.venv/bin/python -m evaluation.nearby --sam && bash sam.sh benchmark
```

The first check calls only loopback port 3000. It requires SAM transport headers and checks the actual API data with Node and an independent reference. Expect 46 eligible, 50 suppressed, five bounds, and the Delhi 34.5 example. The second check remains the original 96-case benchmark with separate timings. Stop if either check fails. Click Compare Delhi again to get a fresh Lambda invocation. Verify the eight characters with Terminal 1 and check the new benchmark timestamp.

For the fallback, stop both listeners and start them in the previously verified checkout. The original build supports the duration demonstration but has no nearby list. Never use a report from another checkout.
