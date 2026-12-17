import httpx
import pytest

from backend.forecast import PLACES, Unavailable, parse, retrieve

CITY = PLACES[1269843]


def sample():
    return {
        **CITY,
        "utc_offset_seconds": 0,
        "hourly_units": {"time": "iso8601", "pm2_5": "μg/m³", "pm10": "μg/m³"},
        "hourly": {
            "time": ["2026-12-18T00:00", "2026-12-18T01:00"],
            "pm2_5": [12, None],
            "pm10": [17, 19],
        },
    }


@pytest.mark.parametrize(
    "fault", ["length", "units", "order", "offset", "location", "duplicate", "empty"]
)
def test_bad_schema(fault):
    data = sample()
    match fault:
        case "length":
            data["hourly"]["pm10"].pop()
        case "units":
            data["hourly_units"]["pm2_5"] = "ppm"
        case "order":
            data["hourly"]["time"].reverse()
        case "offset":
            data["utc_offset_seconds"] = 19800
        case "location":
            data["latitude"] = 49
        case "duplicate":
            data["hourly"]["time"][1] = data["hourly"]["time"][0]
        case "empty":
            data["hourly"]["time"] = []
    with pytest.raises(Unavailable):
        parse("air", data, CITY)


def test_invalid_values_are_missing():
    d = sample()
    d["hourly"]["pm2_5"] = [-1, float("nan")]
    rows, _ = parse("air", d, CITY)
    assert all(r["pm2_5"] is None for r in rows.values())


@pytest.mark.parametrize(
    "code,reason", [(429, "rate_limited"), (500, "provider_error"), (0, "timeout")]
)
def test_outage(code, reason):
    def reply(request):
        if not code:
            raise httpx.ReadTimeout("test")
        return httpx.Response(code)

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        with pytest.raises(Unavailable, match=reason):
            retrieve(client, "air", CITY)


def test_precipitation_is_for_preceding_hour(monkeypatch):
    from datetime import UTC, datetime, timedelta

    from backend import forecast

    t = datetime(2026, 12, 18, 0, tzinfo=UTC)
    one = t + timedelta(hours=1)

    def fake(client, source, place):
        rows = (
            {t: {"pm2_5": 10}, one: {"pm2_5": 20}}
            if source == "air"
            else {t: {"precipitation": 10}, one: {"precipitation": 0.1}}
        )
        return t, rows, (17, 78)

    monkeypatch.setattr(forecast, "retrieve", fake)
    f = forecast.fetch(1269843)
    assert f.hours[0].pm25 == 10 and f.hours[0].precip == 0.1
    assert f.hours[1].precip is None
