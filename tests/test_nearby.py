"""The new field is an optional projection, independent of ordinary backups."""

import json

import pytest

from backend.api import dispatch
from infrastructure.sam_local import cases


def request(**changes):
    p = dict(cases())["delhi"] | changes
    status, response = dispatch("POST", "/recommendations", json.dumps(p).encode())
    assert status == 200
    return response


def test_compact_projection_keeps_existing_non_overlapping_backups():
    result = request()
    assert [w["start"][11:16] for w in result["alternatives"]] == ["13:30", "16:30"]
    assert result["best"]["start"][11:16] == "15:00"
    assert [x["start"][11:16] for x in result["nearby"]] == [
        "14:30",
        "14:45",
        "15:00",
        "15:15",
        "15:30",
    ]
    assert all(set(x) == {"start", "end", "proxy"} for x in result["nearby"])
    assert [x["proxy"] for x in result["nearby"]] == [52.05, 51.9, 51.75, 52.625, 53.5]


@pytest.mark.parametrize(
    "changes",
    [
        {"preferred": None},
        {"preferred": "15:00"},
        {"preferred": "03:00"},
        {"max_pm25": 100},
        {"max_pm25": 1},
        {"max_wind_kmh": 6},
        {"latest": "06:15"},
    ],
)
def test_suppress_when_inapplicable(changes):
    assert "nearby" not in request(**changes)


def test_end_of_availability_removes_later_starts():
    limited = request(latest="16:30")
    assert len(limited["nearby"]) == 3
    assert limited["nearby"][-1]["end"][11:16] == "16:30"


def test_shortening_keeps_same_ceiling():
    long = request(max_pm25=34.5)
    assert long["reason"] == "pm_limit" and long["counts"]["pm_limit"] == 43
    short = request(max_pm25=34.5, duration=60)
    assert short["counts"]["total"] == 45 and short["counts"]["feasible"] == 1
    assert short["best"]["start"][11:16] == "15:30"
    assert short["best"]["end"][11:16] == "16:30"
    assert "nearby" not in short
