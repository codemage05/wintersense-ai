from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from backend.engine import Plan, rank
from backend.forecast import HOUR, Forecast, Hour, replay

T = datetime(2026, 12, 18, 0, tzinfo=UTC)
BASE = dict(
    date="2026-12-18",
    location_id=1269843,
    duration=90,
    earliest="06:00",
    latest="09:00",
)


def plan(**kw):
    import json

    return Plan.model_validate_json(json.dumps(BASE | kw))


def data(pm=(10, 40, 20, 25)):
    return Forecast(
        location_id=1269843,
        grid={},
        retrieval={"air": T, "weather": T},
        hours=[
            Hour(start=T + i * HOUR, pm25=p, wind=10, precip=0)
            for i, p in enumerate(pm)
        ],
    )


def run(f=None, **kw):
    return rank(plan(**kw), f or data(), T)


def test_partial_hours():
    result = run(preferred="06:00")
    early = result.baselines["earliest"].window
    assert early.proxy == 45 and early.mean_pm25 == 30
    assert result.best.start.isoformat() == "2026-12-18T07:30:00+05:30"
    assert result.best.proxy == 32.5 and result.baselines["preferred"].delta == 12.5
    assert result.counts["total"] == 7
    assert result.baselines["lowest_start"].window == early


def test_boundary():
    assert (
        run(
            data([None, 0, None]), earliest="06:30", latest="07:30", duration=60
        ).best.proxy
        == 0
    )


@pytest.mark.parametrize("field", ["wind", "precip", "pm25"])
def test_missing(field):
    f = data()
    setattr(f.hours[1], field, None)
    assert run(f, latest="07:30").reason == "missing"
    assert run(f).best.start.hour == 7


def test_gap():
    f = data()
    del f.hours[1]
    assert run(f).counts["missing"] == 6


def test_tie():
    assert run(data([1] * 4), preferred="06:45").best.start.minute == 45
    assert run(data([1] * 4)).best.start.hour == 6


@pytest.mark.parametrize(
    "kw",
    [
        dict(duration=0),
        dict(duration=17),
        dict(duration=600),
        dict(location_id=666),
        dict(earliest="25:00"),
        dict(latest="05:00"),
        dict(max_precip_mm=-1),
        dict(date="2026-02-30"),
    ],
)
def test_invalid(kw):
    with pytest.raises(ValidationError):
        plan(**kw)


def test_short():
    assert run(duration=240).reason == "too_short"


def test_elevated():
    assert run(data([200] * 4), max_pm25=80).reason == "pm_limit"


def test_stale():
    assert rank(plan(), data(), T + timedelta(minutes=61)).reason == "stale"


def test_partial_past():
    assert rank(plan(), data(), T + timedelta(minutes=50)).counts["past"] == 2


def test_infeasible_preference():
    f = data()
    f.hours[0].precip = 1
    pref = run(f, preferred="06:00").baselines["preferred"]
    assert pref.reason == "precipitation" and pref.delta is None


def test_wind_and_rain():
    f = data()
    f.hours[2].wind = 31
    f.hours[1].precip = 2
    assert run(f).reason == "constraints"


def test_midnight_ist():
    f = data()
    for h in f.hours:
        h.start -= 6 * HOUR
    f.retrieval = {"air": T - 7 * HOUR}
    assert (
        rank(plan(earliest="00:00", latest="01:30"), f, T - 7 * HOUR).best.proxy == 45
    )


def test_refresh():
    assert run().best.start != run(data([0, 0, 10, 20])).best.start


def test_actual_capture():
    f = replay(1269843)
    r = rank(plan(latest="18:00"), f, max(f.retrieval.values()))
    assert r.counts["total"] == 43 and r.best and len(r.alternatives) == 2
    assert all(x.proxy >= r.best.proxy for x in r.alternatives)
