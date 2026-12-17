"""Replay the benchmark through the running local Lambda package (loopback only)."""

import json
from pathlib import Path

import httpx

from .benchmark import measure

URL = "http://127.0.0.1:8789"


def main():
    if not __debug__:
        raise SystemExit("Keep Python assertions enabled for the independent checks.")
    try:
        with httpx.Client(base_url=URL, trust_env=False) as client:
            catalog = client.get("/locations").raise_for_status().json()
            if catalog.get("execution") != "Local Lambda package":
                raise SystemExit("Unexpected server on the rehearsal port.")
        result = measure(URL)
    except httpx.HTTPError:
        raise SystemExit(
            "Start python3 -m infrastructure.rehearse in the first terminal."
        ) from None
    stored = json.loads(Path(__file__).with_name("results.json").read_text())
    if result["cases"] != stored["cases"]:
        raise SystemExit(
            "Package differs from recorded scheduling results. Investigate the inputs."
        )
    print(
        f"ZIP replay passed | {result['cases_checked']} scenarios | "
        f"{result['correct_recommendations']} recommendations | "
        f"{result['correct_abstentions']} abstentions"
    )
    print("Loopback HTTP only |", result["local_http"])


if __name__ == "__main__":
    main()
