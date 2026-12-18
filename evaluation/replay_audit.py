"""Inspect effect size, tie sensitivity and abstentions on the recorded cases."""

import json
from collections import Counter
from pathlib import Path
from statistics import mean, median

from .benchmark import oracle, replay, starting_ties


def analyse(cases):
    excluded = Counter()
    gaps = []
    tied_starts = robust_wins = 0
    for case in cases:
        plan = case["request"]
        f = replay(plan["location_id"])
        feasible = oracle(f, plan["date"], plan)
        if len(feasible) != case["feasible"] or bool(feasible) != bool(case["answer"]):
            raise ValueError("Recorded feasibility differs from the replay.")
        if not feasible:
            excluded[(plan["duration"], plan["max_pm25"], case["reason"])] += 1
            continue
        optimum = min(feasible.values())
        tied = starting_ties(f, feasible)
        gap = round(feasible[tied[0]] - optimum, 6)
        if optimum != case["answer"]["proxy"] or gap != case["deltas"]["lowest_start"]:
            raise ValueError("Recorded optimum or start-only difference has changed.")
        gaps.append(gap)
        tied_starts += len(tied) > 1
        robust_wins += all(feasible[t] > optimum for t in tied)
    return {
        "pairs": len(gaps),
        "lower": sum(g > 0 for g in gaps),
        "equal": gaps.count(0),
        "mean_gap": round(mean(gaps), 3),
        "median_gap": median(gaps),
        "maximum_gap": max(gaps),
        "multiple_minimum_starts": tied_starts,
        "lower_for_every_minimum_start": robust_wins,
        "excluded_by_duration_ceiling_reason": dict(excluded),
    }


if __name__ == "__main__":
    stored = json.loads(Path(__file__).with_name("results.json").read_text())
    for name, value in analyse(stored["cases"]).items():
        print(name, "|", value)
