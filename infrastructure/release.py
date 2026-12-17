"""Local ZIP check by default. Upload only after a billing review and successful stack creation."""

import argparse
import base64
import hashlib
import io
import json
import time
import zipfile

import boto3
import httpx
from botocore.exceptions import BotoCoreError, ClientError

from .cloud import Gateway, discover
from .preflight import PROFILE, REGION, ROOT

FUNCTION = "wintersense-planner"


class Stop(Exception):
    """Fixed messages, safe to share."""


def package():
    data = (ROOT / ".aws-sam/planner.zip").read_bytes()
    expected = {
        "backend/" + f + ".py"
        for f in ("__init__", "api", "cache", "engine", "explain", "forecast")
    }
    expected.add("backend/locations.json")
    expected.update(
        f.relative_to(ROOT).as_posix()
        for f in (ROOT / "backend/snapshots").glob("*.json")
    )
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(data) >= 50000000 or sum(x.file_size for x in z.infolist()) >= 250000000:
            raise Stop("ZIP too large.")
        if z.testzip() or len(z.namelist()) != len(set(z.namelist())):
            raise Stop("Corrupt or duplicate ZIP entries.")
        if z.read("index.py").strip() != b"from backend.api import handler":
            raise Stop("Unexpected entry point.")
        if {p for p in z.namelist() if p.startswith("backend/")} != expected or any(
            z.read(p) != (ROOT / p).read_bytes() for p in expected
        ):
            raise Stop("Source mismatch. Rebuild with bash infrastructure/prepare.sh.")
    return data


def publish(client, data):
    def config():
        return client.get_function_configuration(FunctionName=FUNCTION)

    current = config()
    settings = current.get("Environment", {}).get("Variables", {})
    if (
        current.get("Handler") != "index.handler"
        or current.get("Runtime") != "python3.12"
        or not current.get("Role", "").endswith(":role/WinterSenseRuntime")
        or current.get("State") != "Active"
        or current.get("LastUpdateStatus") == "InProgress"
        or settings.get("FORECAST_TABLE") != "WinterSenseForecast"
        or settings.get("EXPLANATION_PROVIDER") != "deterministic"
    ):
        raise Stop("Unexpected Lambda configuration or update in progress. No upload.")
    digest = base64.b64encode(hashlib.sha256(data).digest()).decode()
    if current.get("CodeSha256") != digest:
        client.update_function_code(
            FunctionName=FUNCTION,
            ZipFile=data,
            RevisionId=current["RevisionId"],
            Publish=False,
        )
        client.get_waiter("function_updated").wait(
            FunctionName=FUNCTION, WaiterConfig={"Delay": 3, "MaxAttempts": 40}
        )
    after = config()
    if (
        after.get("CodeSha256") != digest
        or after.get("LastUpdateStatus") != "Successful"
    ):
        raise Stop("Upload not verified. Check Lambda update status before retrying.")
    print("Lambda code hash verified.")


def smoke(gateway):
    def call(path, plan=None):
        code, body = gateway.dispatch(
            "GET" if plan is None else "POST",
            path,
            b"" if plan is None else json.dumps(plan).encode(),
        )
        if code != 200:
            raise Stop(f"Cloud check failed on {path} (HTTP {code}).")
        return body

    if call("/health").get("service") != "WinterSense AI":
        raise Stop("Unexpected health response.")
    dates = call("/locations")
    plan = dict(
        mode="replay",
        date="2026-12-18",
        location_id=1269843,
        duration=90,
        earliest="06:00",
        latest="18:00",
    )
    sample = call("/recommendations", plan)
    if (sample.get("best") or {}).get("proxy") != 51.9:
        raise Stop("Replay mismatch.")
    if call("/recommendations", plan | dict(max_pm25=1)).get("reason") != "pm_limit":
        raise Stop("Expected abstention missing.")
    print("Signed health, locations, replay and abstention passed.")
    plan.update(mode="live", date=dates["live"][1])
    for i in range(2):
        time.sleep(1.5)
        decision = call("/recommendations", plan)
        cache = decision.get("provenance", {}).get("cache")
        if cache not in ("DynamoDB write", "DynamoDB hit") or (
            i and cache != "DynamoDB hit"
        ):
            raise Stop(
                "DynamoDB reuse not confirmed. Check live data and runtime permissions."
            )
        print("Live response |", cache)
    print("Cloud check passed. Start the UI with python -m infrastructure.cloud")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--upload-and-test",
        action="store_true",
        help="After credit verification only. Updates the project Lambda and issues six signed calls.",
    )
    args = parser.parse_args()
    try:
        data = package()
        print("Local ZIP verified against backend sources.")
        if not args.upload_and_test:
            print("No upload. No AWS calls.")
            return
        session = boto3.Session(profile_name=PROFILE, region_name=REGION)
        api = discover(session)
        with httpx.Client(timeout=28, trust_env=False) as client:
            gateway = Gateway(api, session.get_credentials(), client)
            publish(session.client("lambda"), data)
            smoke(gateway)
    except Stop as exc:
        raise SystemExit(str(exc)) from None
    except (
        BotoCoreError,
        ClientError,
        ValueError,
        KeyError,
        IndexError,
        OSError,
        zipfile.BadZipFile,
    ) as exc:
        raise SystemExit(
            f"Stopped ({type(exc).__name__}). Check package, profile, stack and permissions."
        ) from None


if __name__ == "__main__":
    main()
