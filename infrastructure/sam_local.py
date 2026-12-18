"""Offline SAM staging, invocation checks and loopback-only acceptance tests."""

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import httpx

from . import release

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".aws-sam"
BUILD = WORK / "local-build"
EVENTS = WORK / "events"
TEMPLATE = ROOT / "sam-local/template.yaml"
API = "http://127.0.0.1:3000"


class Failure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Failure(message)


def cases():
    data = json.loads((ROOT / "frontend/scenarios.json").read_text())
    for case in data["cases"]:
        yield (
            case["id"],
            data["plan"] | {key: case[key] for key in ("location_id", "max_pm25")},
        )


def event_for(plan):
    return {
        "version": "2.0",
        "routeKey": "POST /recommendations",
        "rawPath": "/recommendations",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "requestContext": {
            "stage": "$default",
            "routeKey": "POST /recommendations",
            "http": {
                "method": "POST",
                "path": "/recommendations",
                "protocol": "HTTP/1.1",
            },
        },
        "isBase64Encoded": False,
        "body": json.dumps(plan),
    }


def checked_package():
    try:
        package = release.package()
    except (OSError, KeyError, BadZipFile, release.Stop) as exc:
        raise Failure(
            "Missing, invalid or stale ZIP. Run bash infrastructure/package.sh and retry."
        ) from exc
    with ZipFile(io.BytesIO(package)) as archive:
        require(
            all(
                not Path(name).is_absolute() and ".." not in Path(name).parts
                for name in archive.namelist()
            ),
            "Unsafe ZIP entry.",
        )
    return package


def stage():
    checked_package()
    EVENTS.mkdir(exist_ok=True)
    for name, plan in cases():
        (EVENTS / f"{name}.json").write_text(
            json.dumps(event_for(plan), indent=2) + "\n"
        )
    print(
        "Staged verified planner ZIP and three HTTP API v2 replay events.", flush=True
    )


def sam(*args, capture=False):
    cli = shutil.which("sam")
    require(cli, "SAM CLI is missing from PATH.")
    print("→ sam", *args, flush=True)
    proc = subprocess.run(
        [cli, *args], cwd=ROOT, stdout=subprocess.PIPE if capture else None
    )
    require(
        proc.returncode == 0,
        "SAM command failed. Check the preceding output and docs/SAM.md.",
    )
    return proc.stdout


def build():
    require(
        shutil.which("make"),
        "SAM needs GNU Make. On Pop!_OS install it with sudo apt install make.",
    )
    require(
        sys.version_info[:2] == (3, 12), "Activate the Python 3.12 project environment."
    )
    stage()
    os.environ["WINTERSENSE_ROOT"] = str(ROOT)
    sam("validate", "--template-file", str(TEMPLATE))
    sam("validate", "--lint", "--template-file", str(TEMPLATE))
    sam("build", "--template-file", str(TEMPLATE), "--build-dir", str(BUILD))
    verify_build()


def verify_build():
    require((BUILD / "template.yaml").is_file(), "Run bash sam.sh build first.")
    target = BUILD / "Planner"
    with ZipFile(io.BytesIO(checked_package())) as archive:
        for entry in archive.infolist():
            if not entry.is_dir():
                artifact = target / entry.filename
                require(
                    artifact.is_file() and artifact.read_bytes() == archive.read(entry),
                    f"SAM artifact missing or changed: {entry.filename}. Rebuild with bash sam.sh build.",
                )
    require(
        (target / "sam_entry.py").read_bytes()
        == TEMPLATE.with_name("sam_entry.py").read_bytes(),
        "Local adapter changed. Rebuild with bash sam.sh build.",
    )
    scenarios = list(cases())
    events = [event_for(plan) for _, plan in scenarios]
    for (name, _), event in zip(scenarios, events, strict=True):
        require(
            json.loads((EVENTS / f"{name}.json").read_text()) == event,
            "Replay input changed. Rebuild with bash sam.sh build.",
        )
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-B",
            str(TEMPLATE.with_name("check_artifact.py")),
        ],
        cwd=target,
        input=json.dumps(events),
        text=True,
        stdout=subprocess.PIPE,
    )
    require(result.returncode == 0, "SAM build failed its isolated Python check.")
    for (name, plan), line in zip(scenarios, result.stdout.splitlines(), strict=True):
        verify_case(name, plan, json.loads(line))
    print(
        "Artifact verified | ZIP contents match | 3 isolated Python replays passed (host only)",
        flush=True,
    )


def verify_transport(headers):
    headers = {k.lower(): v for k, v in headers.items()}
    require(
        headers.get("x-wintersense-runtime") == "sam-local"
        and headers.get("x-wintersense-invocation"),
        "Expected a WinterSense SAM invocation. Check port 3000.",
    )


def verify_case(name, plan, data):
    require(
        data["provider"] == "Deterministic"
        and data["request"] == plan
        and data["provenance"]["source"] == "Recorded forecast"
        and data["counts"]["total"] == 43,
        f"{name} input, forecast or provider changed.",
    )
    best = data["best"]
    if name == "strict":
        require(
            data["status"] == "abstained"
            and data["reason"] == "pm_limit"
            and best is None
            and not data["alternatives"]
            and data["counts"]["feasible"] == 0
            and data["counts"]["pm_limit"] == 43,
            "Strict limit must exclude all 43 starts.",
        )
        return "New Delhi | abstained | 43/43 exceed PM2.5 ceiling"
    start, end, proxy, preferred, lowest = {
        "hyderabad": ("11:30", "13:00", 51.90, 66.55, 51.90),
        "delhi": ("15:00", "16:30", 51.75, 114.30, 53.50),
    }[name]
    require(
        data["status"] == "recommended"
        and data["counts"]["feasible"] == 43
        and best["start"] == f"2026-12-18T{start}:00+05:30"
        and best["end"] == f"2026-12-18T{end}:00+05:30"
        and best["proxy"] == proxy
        and data["baselines"]["preferred"]["window"]["proxy"] == preferred
        and data["baselines"]["lowest_start"]["window"]["proxy"] == lowest,
        f"{name} window or comparison mismatch.",
    )
    return f"{data['location']['name']} | {start}–{end} IST | {proxy:.2f} vs {preferred:.2f} at 07:00"


def invoke():
    for name, plan in cases():
        raw = sam(
            "local",
            "invoke",
            "Planner",
            "--template",
            str(BUILD / "template.yaml"),
            "--event",
            str(EVENTS / f"{name}.json"),
            capture=True,
        )
        payload = json.loads(raw)
        require(
            payload.get("statusCode") == 200,
            f"{name} invocation failed. Inspect Lambda logs.",
        )
        verify_transport(payload["headers"])
        print(
            "PASS |", verify_case(name, plan, json.loads(payload["body"])), flush=True
        )


def smoke():
    with httpx.Client(base_url=API, trust_env=False, timeout=35) as client:

        def request(method, path, code=200, **kw):
            response = client.request(method, path, **kw)
            verify_transport(response.headers)
            require(
                response.status_code == code,
                f"{path} unexpected HTTP {response.status_code}",
            )
            return response.json()

        require(
            request("GET", "/health") == {"status": "ok", "service": "WinterSense AI"},
            "Wrong service.",
        )
        catalog = request("GET", "/locations")
        require(
            len(catalog["locations"]) == 8 and "2026-12-18" in catalog["replay"],
            "Check the bundled catalogue.",
        )
        for name, plan in cases():
            print(
                "PASS |",
                verify_case(name, plan, request("POST", "/recommendations", json=plan)),
            )
        require(
            request("POST", "/recommendations", 422, json={}).get("error"),
            "Missing validation error.",
        )
        print(
            "SAM local HTTP checks passed | health, locations, 3 replays, invalid request",
            flush=True,
        )


def benchmark():
    from evaluation.benchmark import measure

    require(__debug__, "Enable Python assertions for the independent checks.")
    smoke()
    out = measure(API, check_response=lambda r: verify_transport(r.headers), timeout=35)
    stored = json.loads((ROOT / "evaluation/results.json").read_text())
    require(
        out["cases"] == stored["cases"], "SAM results differ from the recorded cases."
    )
    out["runtime"] = "SAM CLI local HTTP API, replay only"
    dest = WORK / "sam-results.json"
    dest.write_text(json.dumps(out, indent=2) + "\n")
    print(
        f"SAM local | {out['cases_checked']} scenarios | {out['correct_recommendations']} recommendations | {out['correct_abstentions']} abstentions"
    )
    print("Loopback HTTP only |", out["local_http"], "|", dest)


def isolate():
    # Keep the caller's Docker context. Discard AWS identity sources in this process only.
    for key in list(os.environ):
        if key.startswith("AWS_") or key in (
            "BOTO_CONFIG",
            "FORECAST_TABLE",
            "DYNAMODB_LOCAL",
            "VITE_API_BASE",
        ):
            os.environ.pop(key)
    os.environ.update(
        AWS_CONFIG_FILE=os.devnull,
        AWS_SHARED_CREDENTIALS_FILE=os.devnull,
        BOTO_CONFIG=os.devnull,
        AWS_EC2_METADATA_DISABLED="true",
        AWS_DEFAULT_REGION="us-east-1",
        SAM_CLI_TELEMETRY="0",
        EXPLANATION_PROVIDER="deterministic",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=["build", "invoke", "api", "start", "smoke", "ui", "benchmark"],
    )
    cmd = parser.parse_args().command
    os.chdir(ROOT)
    isolate()
    if cmd in ("build", "start"):
        build()
    if cmd in ("invoke", "api"):
        verify_build()
    if cmd in ("invoke", "start"):
        invoke()
    if cmd in ("api", "start"):
        args = [
            "sam",
            "local",
            "start-api",
            "--template",
            str(BUILD / "template.yaml"),
            "--host",
            "127.0.0.1",
            "--port",
            "3000",
            "--warm-containers",
            "EAGER",
        ]
        print("→", *args, flush=True)
        os.execvp("sam", args)
    if cmd in ("smoke", "ui"):
        smoke()
    if cmd == "ui":
        os.execvp(
            "npm",
            [
                "npm",
                "--prefix",
                "frontend",
                "run",
                "dev",
                "--",
                "--mode",
                "sam",
                "--host",
                "127.0.0.1",
                "--port",
                "5173",
                "--strictPort",
            ],
        )
    if cmd == "benchmark":
        benchmark()


if __name__ == "__main__":
    try:
        main()
    except Failure as exc:
        sys.exit(f"Stopped. {exc}")
    except httpx.HTTPError:
        sys.exit(
            "Local API unavailable. Wait for SAM on 127.0.0.1:3000, then retry. See docs/SAM.md."
        )
    except (KeyError, TypeError, ValueError, AttributeError, AssertionError):
        sys.exit(
            "Unexpected SAM response or benchmark mismatch. Check the Lambda logs and rebuild."
        )
    except OSError as exc:
        sys.exit(f"Check local files, SAM and npm. {exc}")
    except KeyboardInterrupt:
        sys.exit(130)
