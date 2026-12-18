import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from backend.api import dispatch
from evaluation import benchmark
from evaluation.replay_audit import analyse


def reference():
    return json.loads(Path(benchmark.__file__).with_name("results.json").read_text())


def test_reference_effect_sizes():
    result = analyse(reference()["cases"])
    assert result == {
        "pairs": 61,
        "lower": 20,
        "equal": 41,
        "mean_gap": 0.377,
        "median_gap": 0,
        "maximum_gap": 4.15,
        "multiple_minimum_starts": 52,
        "lower_for_every_minimum_start": 19,
        "excluded_by_duration_ceiling_reason": {
            (90, 1, "pm_limit"): 24,
            (120, 40, "pm_limit"): 10,
            (60, None, "constraints"): 1,
        },
    }


@pytest.mark.parametrize("corrupt", ["delta", "window", "status", "overlap"])
def test_plausible_optimum_cannot_hide_invalid_comparisons(corrupt):
    p = reference()["cases"][0]["request"]
    f = benchmark.replay(p["location_id"])
    ok = benchmark.oracle(f, p["date"], p)
    _, r = dispatch("POST", "/recommendations", json.dumps(p).encode())
    pref = datetime.fromisoformat(p["date"] + "T07:00:00+05:30")
    args = (ok, pref, p["duration"], benchmark.starting_ties(f, ok)[0])
    benchmark.check_decision(r, *args)
    if corrupt == "delta":
        r["baselines"]["lowest_start"]["delta"] += 1
    elif corrupt == "window":
        r["baselines"]["preferred"]["window"]["end"] = (
            pref + timedelta(minutes=75)
        ).isoformat()
    elif corrupt == "status":
        r["status"] = "abstained"
    else:
        r["alternatives"].append(r["best"])
    with pytest.raises(AssertionError):
        benchmark.check_decision(r, *args)


def test_saving_host_does_not_replace_reference(monkeypatch, tmp_path):
    saved = reference()
    folder = tmp_path / "evaluation"
    folder.mkdir()
    original = folder / "results.json"
    original.write_text(json.dumps(saved))
    monkeypatch.setattr(benchmark, "__file__", str(folder / "benchmark.py"))
    out = json.loads(original.read_text())
    out["measured_at"] = "different time"
    dest = benchmark.save_host_run(out)
    assert dest == tmp_path / ".aws-sam" / "host-results.json"
    assert json.loads(dest.read_text()) == out
    out["cases"].pop()
    with pytest.raises(SystemExit, match="differs"):
        benchmark.save_host_run(out)
    assert json.loads(original.read_text()) == saved
