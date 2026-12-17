"""Shared HTTP service for the local server and HTTP API payload v2."""

import json
import logging
import uuid
from datetime import UTC, datetime, timedelta
from time import perf_counter

from pydantic import ValidationError

from .cache import cached
from .engine import Decision, Plan, rank
from .explain import explain
from .forecast import IST, PLACES, Unavailable, replay


def dates(now):
    return [
        (now.astimezone(IST).date() + timedelta(days=n)).isoformat() for n in range(3)
    ]


REPLAY_DATES = ["2026-12-18", "2026-12-19", "2026-12-20"]


def recommend(plan, now):
    source = "Recorded forecast" if plan.mode == "replay" else "Live request"
    provenance = dict(
        source=source,
        model_run=None,
        cache="None",
        timezone="Asia/Kolkata",
        resolution="CAMS Global · about 45 km / 3 h, served hourly. Regional forecasts only.",
        units=dict(
            pm25="µg/m³",
            pm10="µg/m³",
            proxy="µg·h/m³",
            wind="km/h",
            precip="mm",
            temp="°C",
        ),
    )
    try:
        if plan.mode == "replay":
            f = replay(plan.location_id)
            now = max(f.retrieval.values())
        else:
            f, cache = cached(plan.location_id, now)
            provenance.update(cache=cache)
            now = datetime.now(UTC)
        provenance.update(
            retrieved={k: t.isoformat() for k, t in f.retrieval.items()},
            grid=f.grid,
            as_of=now.isoformat(),
            age_minutes=round((now - f.fetched).total_seconds() / 60, 1),
            valid_from=min(h.start for h in f.hours).isoformat(),
            valid_until=(
                max(h.start for h in f.hours) + timedelta(hours=1)
            ).isoformat(),
        )
        decision = rank(plan, f, now)
        if "failed" in provenance["cache"]:
            decision.warnings.append(
                "Refresh failed. Using a cached forecast up to 60 minutes old."
            )
    except Unavailable as e:
        decision = Decision(reason=str(e))
    text, provider = explain(decision)
    return dict(
        **decision.model_dump(mode="json"),
        request=plan.model_dump(mode="json"),
        location=PLACES[plan.location_id],
        provenance=provenance,
        explanation=text,
        provider=provider,
    )


def dispatch(method, path, body=b""):
    start = perf_counter()
    now = datetime.now(UTC)
    request_id = uuid.uuid4().hex

    def error(code, message):
        return code, {"error": message, "request_id": request_id}

    if len(body) > 4096:
        return error(413, "Request exceeds 4096 bytes.")
    if method == "GET" and path == "/health":
        return 200, dict(status="ok", service="WinterSense AI")
    if method == "GET" and path == "/locations":
        return 200, dict(
            locations=list(PLACES.values()), live=dates(now), replay=REPLAY_DATES
        )
    if method != "POST" or path != "/recommendations":
        return error(404, "Route not found.")
    try:
        plan = Plan.model_validate_json(body)
        if plan.date.isoformat() not in (
            REPLAY_DATES if plan.mode == "replay" else dates(now)
        ):
            return error(422, "Choose a date in the available forecast range.")
        data = recommend(plan, now)
        data.update(
            request_id=request_id,
            processing_ms=round((perf_counter() - start) * 1000, 2),
        )
        logging.info(
            "request=%s status=%s ms=%s",
            request_id,
            data["status"],
            data["processing_ms"],
        )
        return 200, data
    except ValidationError as exc:
        issue = exc.errors()[0]
        return error(422, " ".join(map(str, issue["loc"])) + " " + issue["msg"])
    except Exception:
        logging.error("Request failed %s", request_id)
        return error(500, "Could not calculate a recommendation.")


def handler(event, context):
    if event.get("isBase64Encoded"):
        return {"statusCode": 415, "body": '{"error":"Send JSON text."}'}
    path = event["rawPath"]
    if event["requestContext"].get("stage") == "demo" and path.startswith("/demo/"):
        path = path.removeprefix("/demo")
    code, result = dispatch(
        event["requestContext"]["http"]["method"],
        path,
        (event.get("body") or "").encode(),
    )
    return {
        "statusCode": code,
        "headers": {"content-type": "application/json", "cache-control": "no-store"},
        "body": json.dumps(result, default=str, allow_nan=False),
    }
