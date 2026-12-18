"""Independent quarter-hour enumeration and repeated local HTTP measurements."""

import json
import math
import os
import statistics
import threading
from datetime import UTC, datetime, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path
from time import perf_counter

import httpx

from backend.api import REPLAY_DATES
from backend.forecast import IST, PLACES, replay
from backend.local import Local


class Quiet(Local):
    def log_message(self, *args):
        pass


def oracle(f, day, p):
    start = datetime.fromisoformat(day + "T06:00:00").replace(tzinfo=IST)
    values = {}
    for h in f.hours:
        for i in range(4):
            values[h.start + timedelta(minutes=i * 15)] = h
    possible = {}
    for i in range((720 - p["duration"]) // 15 + 1):
        t = start + timedelta(minutes=15 * i)
        readings = [
            values.get(t + timedelta(minutes=m)) for m in range(0, p["duration"], 15)
        ]
        if all(
            h
            and h.pm25 is not None
            and h.precip is not None
            and h.wind is not None
            and h.wind <= p["max_wind_kmh"]
            and h.precip <= p["max_precip_mm"]
            and (p["max_pm25"] is None or h.pm25 <= p["max_pm25"])
            for h in readings
        ):
            possible[t] = round(sum(h.pm25 for h in readings) / 4, 6)
    return possible


def starting_ties(forecast, feasible):
    """Return all feasible starts with the minimum starting concentration."""
    values = {
        h.start + timedelta(minutes=m): h.pm25
        for h in forecast.hours
        for m in range(0, 60, 15)
    }
    lowest = min(values[t] for t in feasible)
    return sorted(t for t in feasible if values[t] == lowest)


def check_decision(r, ok, pref, duration, lowest):
    """Check every response including each displayed baseline on the fixed grid."""
    assert len(ok) == r["counts"]["feasible"]
    if not ok:
        assert r["status"] == "abstained" and r["reason"]
        assert r["best"] is None and not r["alternatives"] and not r["baselines"]
        return
    assert r["status"] == "recommended" and r["reason"] is None
    optimum = min(ok, key=lambda s: (ok[s], abs(s - pref), s))
    assert datetime.fromisoformat(r["best"]["start"]) == optimum
    span = timedelta(minutes=duration)

    def check_window(w):
        a, b = map(datetime.fromisoformat, (w["start"], w["end"]))
        assert a in ok and ok[a] == w["proxy"] and b - a == span
        return a

    seen = []
    for w in [r["best"], *r["alternatives"]]:
        a = check_window(w)
        assert all(abs(a - b) >= span for b in seen)
        seen.append(a)
    expected = {"preferred": pref, "earliest": min(ok), "lowest_start": lowest}
    assert r["baselines"].keys() == expected.keys()
    for key, t in expected.items():
        base = r["baselines"][key]
        if t not in ok:
            assert key == "preferred"
            assert base["window"] is None and base["delta"] is None and base["reason"]
        else:
            assert check_window(base["window"]) == t
            assert base["delta"] == round(ok[t] - ok[optimum], 6)


def measure(url, *, check_response=None, timeout=5):
    if not __debug__:
        raise SystemExit("Keep Python assertions enabled for the independent checks.")
    samples = []
    cases = []
    with httpx.Client(base_url=url, trust_env=False, timeout=timeout) as client:
        for city, place in PLACES.items():
            f = replay(city)
            for day in REPLAY_DATES:
                for duration, wind, precip, pm in [
                    (90, 30, 0.5, None),
                    (60, 10, 0, None),
                    (120, 20, 0.1, 40),
                    (90, 30, 0.5, 1),
                ]:
                    body = dict(
                        location_id=city,
                        mode="replay",
                        date=day,
                        duration=duration,
                        earliest="06:00",
                        latest="18:00",
                        preferred="07:00",
                        max_wind_kmh=wind,
                        max_precip_mm=precip,
                        max_pm25=pm,
                    )
                    ok = oracle(f, day, body)
                    pref = datetime.fromisoformat(day + "T07:00:00").replace(tzinfo=IST)
                    lowest = starting_ties(f, ok)[0] if ok else None
                    previous = None
                    for _ in range(3):
                        start = perf_counter()
                        response = client.post(
                            "/recommendations", json=body
                        ).raise_for_status()
                        if check_response:
                            check_response(response)
                        r = response.json()
                        samples.append((perf_counter() - start) * 1000)
                        check_decision(r, ok, pref, duration, lowest)
                        decision = {
                            k: r[k]
                            for k in (
                                "best",
                                "alternatives",
                                "reason",
                                "baselines",
                                "counts",
                            )
                        }
                        assert previous is None or decision == previous
                        previous = decision
                    cases.append(
                        dict(
                            city=place["name"],
                            request=body,
                            feasible=len(ok),
                            answer=r["best"],
                            reason=r["reason"],
                            deltas={k: v["delta"] for k, v in r["baselines"].items()},
                        )
                    )
    samples.sort()
    comparisons = {}
    for k in ("preferred", "earliest", "lowest_start"):
        vals = [c["deltas"][k] for c in cases if c["deltas"].get(k) is not None]
        assert all(v >= 0 for v in vals)
        comparisons[k] = dict(
            pairs=len(vals),
            mean_delta=round(statistics.mean(vals), 3),
            strictly_lower=sum(v > 0 for v in vals),
        )
    return dict(
        measured_at=datetime.now(UTC).isoformat(),
        cases_checked=len(cases),
        correct_recommendations=sum(bool(c["answer"]) for c in cases),
        correct_abstentions=sum(not c["answer"] for c in cases),
        comparisons=comparisons,
        local_http=dict(
            requests=len(samples),
            p50_ms=round(statistics.median(samples), 3),
            p95_ms=round(samples[math.ceil(len(samples) * 0.95) - 1], 3),
        ),
        cases=cases,
    )


def save_host_run(out):
    reference = Path(__file__).with_name("results.json")
    stored = json.loads(reference.read_text())
    for key in (
        "cases",
        "comparisons",
        "cases_checked",
        "correct_recommendations",
        "correct_abstentions",
    ):
        if out[key] != stored[key]:
            raise SystemExit(
                f"Host replay differs from reference in {key}. Investigate before reporting."
            )
    dest = reference.parent.parent / ".aws-sam" / "host-results.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, indent=2) + "\n")
    return dest


if __name__ == "__main__":
    os.environ["EXPLANATION_PROVIDER"] = "deterministic"
    with ThreadingHTTPServer(("127.0.0.1", 0), Quiet) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        out = measure("http://127.0.0.1:" + str(server.server_port))
        server.shutdown()
    print("Host Python only |", save_host_run(out))
    print({k: v for k, v in out.items() if k != "cases"})
