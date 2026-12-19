"""Check the actual API + JS against independent quarter-hour endpoint enumeration."""

import argparse
import json
import subprocess
from datetime import UTC, datetime, timedelta
from itertools import product
from pathlib import Path

import httpx

from backend.api import dispatch
from backend.forecast import IST, replay
from infrastructure.sam_local import API, isolate, verify_transport

from .benchmark import oracle

ROOT = Path(__file__).resolve().parents[1]
BOUNDS = (0, 0.5, 1.75, 5.5, 25)
QUARTER = timedelta(minutes=15)


def extremes(a, b, quarters, concentrations, bound):
    """Minimum b minus a, scoring every shared hour once per hypothetical world."""
    aa = [(a + i * QUARTER).astimezone(UTC).replace(minute=0) for i in range(quarters)]
    bb = [(b + i * QUARTER).astimezone(UTC).replace(minute=0) for i in range(quarters)]
    hours = sorted(set(aa + bb))
    edges = [
        (max(0, concentrations[h] - bound), concentrations[h] + bound) for h in hours
    ]
    gaps = []
    for values in product(*edges):
        pm = dict(zip(hours, values, strict=True))
        gaps.append((sum(pm[h] for h in bb) - sum(pm[h] for h in aa)) / 4)
    return round(min(gaps), 6)


def expected(p, r):
    f = replay(p["location_id"])
    ok = oracle(f, p["date"], p)
    pref = datetime.fromisoformat(p["date"] + "T" + p["preferred"]).replace(tzinfo=IST)
    assert len(ok) == r["counts"]["feasible"]
    if (
        not ok
        or p["max_pm25"] is not None
        or pref not in ok
        or ok[pref] == min(ok.values())
    ):
        assert "nearby" not in r
        return [None] * len(BOUNDS)
    best = min(ok, key=lambda t: (ok[t], abs(t - pref), t))
    assert best.isoformat() == r["best"]["start"]
    times = sorted(t for t in ok if abs(t - best) <= 2 * QUARTER)
    assert r["nearby"] == [
        dict(
            start=t.isoformat(),
            end=(t + timedelta(minutes=p["duration"])).isoformat(),
            proxy=ok[t],
        )
        for t in times
    ]
    pm = {h.start: h.pm25 for h in f.hours}
    checks = []
    for bound in BOUNDS:

        def gap(a, b):
            return extremes(a, b, p["duration"] // 15, pm, bound)

        leads = {t: gap(t, pref) for t in times}
        wins = [t for t in times if leads[t] > 0]
        checks.append(
            dict(
                checked=len(times),
                qualifying=[t.isoformat() for t in wins],
                minimum=min((leads[t] for t in wins), default=None),
                challengers=[t.isoformat() for t in times if gap(best, t) < 0],
            )
        )
    return checks


def verify(post):
    cases = json.loads((ROOT / "evaluation/results.json").read_text())["cases"]
    responses = []
    reference = []
    for c in cases:
        p = c["request"]
        r = post(p)
        assert r["request"] == {"activity": "Cricket", **p}
        assert r["best"] == c["answer"] and r["reason"] == c["reason"]
        responses.append(r)
        reference.append(expected(p, r))
    # Exercise the exact module React imports. No DOM or browser is required.
    script = """
    import {readFileSync} from 'node:fs';
    import {nearbyAnalysis} from './frontend/sensitivity.js';
    const [responses, bounds] = JSON.parse(readFileSync(0, 'utf8'));
    console.log(JSON.stringify(responses.map(r=>bounds.map(d=>nearbyAnalysis(r,d)))));
    """
    results = json.loads(
        subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps([responses, BOUNDS]),
            text=True,
            cwd=ROOT,
            check=True,
            stdout=subprocess.PIPE,
            timeout=30,
        ).stdout
    )
    for c, actual, target in zip(cases, results, reference, strict=True):
        assert actual == target, (c["city"], c["request"], actual, target)
    visible = [row[BOUNDS.index(5.5)] for row in results if row[0] is not None]
    assert len(cases) == 96 and len(visible) == 46
    print(
        f"Nearby | {len(visible)} eligible, {len(cases) - len(visible)} suppressed | {len(BOUNDS)} bounds matched"
    )
    plan = next(
        c["request"]
        for c in cases
        if c["city"] == "New Delhi"
        and c["request"]["date"] == "2026-12-18"
        and c["request"]["duration"] == 90
    )
    limited = plan | {"max_pm25": 34.5}
    long = post(limited)
    short = post(limited | {"duration": 60})
    assert "nearby" not in long and "nearby" not in short
    assert long["reason"] == "pm_limit" and long["best"] is None
    assert long["counts"]["pm_limit"] == long["counts"]["total"] == 43
    assert short["counts"]["total"] == 45 and short["counts"]["feasible"] == 1
    assert short["best"]["start"] == "2026-12-18T15:30:00+05:30"
    assert short["best"]["end"] == "2026-12-18T16:30:00+05:30"
    print("Delhi | ceiling 34.5 | 90 min 0/43 | 60 min 1/45 · 15:30–16:30 IST")


def main():
    if not __debug__:
        raise SystemExit("Run without -O to keep the checks enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--sam", action="store_true", help="Check the running SAM local API"
    )
    modes.add_argument(
        "--package", action="store_true", help="Check the running ZIP rehearsal"
    )
    args = parser.parse_args()
    isolate()
    if not (args.sam or args.package):

        def local(p):
            code, r = dispatch("POST", "/recommendations", json.dumps(p).encode())
            assert code == 200
            return r

        verify(local)
        print("PASS | host Python + Node")
        return
    url = API if args.sam else "http://127.0.0.1:8789"
    with httpx.Client(base_url=url, trust_env=False, timeout=35) as client:
        if args.package:
            assert (
                client.get("/locations").raise_for_status().json()["execution"]
                == "Local Lambda package"
            )

        def remote(p):
            r = client.post("/recommendations", json=p).raise_for_status()
            if args.sam:
                verify_transport(r.headers)
            return r.json()

        verify(remote)
    print(
        "PASS |", "SAM local HTTP + Node" if args.sam else "ZIP rehearsal HTTP + Node"
    )


if __name__ == "__main__":
    main()
