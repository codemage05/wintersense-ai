import json
from datetime import timedelta

import pytest

from backend import api, cache, explain
from backend.engine import Decision
from backend.forecast import Unavailable, replay

P = {
    "location_id": 1269843,
    "date": "2026-12-18",
    "duration": 90,
    "earliest": "06:00",
    "latest": "18:00",
    "mode": "replay",
    "preferred": "07:00",
}


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.delenv("FORECAST_TABLE", raising=False)
    monkeypatch.delenv("EXPLANATION_PROVIDER", raising=False)
    monkeypatch.setattr(cache, "MEMORY", {})


def post(**kw):
    return api.dispatch("POST", "/recommendations", json.dumps(P | kw).encode())


def test_lambda():
    result = api.handler(
        {
            "requestContext": {"http": {"method": "POST"}},
            "rawPath": "/recommendations",
            "body": json.dumps(P),
        },
        None,
    )
    data = json.loads(result["body"])
    assert result["statusCode"] == 200 and data["best"]["proxy"] == 51.9
    assert (
        data["provider"] == "Deterministic" and data["provenance"]["model_run"] is None
    )


def test_size():
    assert api.dispatch("POST", "/recommendations", b" " * 4097)[0] == 413


def test_json():
    assert api.dispatch("POST", "/recommendations", b"[]")[0] == 422


def test_date():
    assert post(date="2000-01-01")[0] == 422


def test_locations():
    assert len(api.dispatch("GET", "/locations")[1]["locations"]) == 8


def test_unknown():
    assert api.dispatch("GET", "/bad")[0] == 404


def test_pm_limit():
    assert post(max_pm25=1)[1]["reason"] == "pm_limit"


@pytest.mark.parametrize(
    "age,expected", [(5, "Memory hit"), (20, "Refresh failed · cached"), (61, "stale")]
)
def test_cache(monkeypatch, age, expected):
    f = replay(P["location_id"])
    cache.MEMORY[f.location_id] = f

    def down(_):
        raise Unavailable("timeout")

    monkeypatch.setattr(cache, "fetch", down)
    try:
        _, out = cache.cached(f.location_id, f.fetched + timedelta(minutes=age))
    except Unavailable as e:
        out = str(e)
    assert out == expected


def test_no_silent_replay(monkeypatch):
    def down(*args):
        raise Unavailable("rate_limited")

    monkeypatch.setattr(api, "cached", down)
    r = post(mode="live", date=api.dispatch("GET", "/locations")[1]["live"][1])[1]
    assert r["best"] is None and r["reason"] == "rate_limited"


@pytest.mark.parametrize("response", ["safe", "99", None])
def test_bedrock_failure(monkeypatch, response):
    class Mock:
        def converse(self, **kw):
            if response is None:
                raise RuntimeError()
            return {"output": {"message": {"content": [{"text": response}]}}}

    provider = explain.BedrockExplanationProvider(Mock())
    monkeypatch.setattr(explain, "BedrockExplanationProvider", lambda: provider)
    monkeypatch.setenv("EXPLANATION_PROVIDER", "bedrock")
    r = post()[1]
    assert r["provider"] == "Deterministic fallback" and "safe" not in r["explanation"]


def test_bedrock_selection():
    class Mock:
        def converse(self, **kw):
            return {"output": {"message": {"content": [{"text": "2"}]}}}

    d = Decision.model_validate(post()[1])
    assert "66.55" in explain.BedrockExplanationProvider(Mock()).explain(d)


def test_outside_preference_explained():
    pref = post(preferred="17:00")[1]["baselines"]["preferred"]
    assert pref["reason"] == "outside_hours" and pref["window"] is None


def test_bad_date_format():
    assert post(date="2026-12-18T00:00:00")[0] == 422
