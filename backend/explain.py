"""Only return text assembled from independently computed facts."""

import json
import logging
import os
from typing import Protocol

from .engine import Decision


class ExplanationProvider(Protocol):
    def explain(self, decision: Decision) -> str: ...


REASONS = {
    "constraints": "No complete window passes all limits. Try another date or an indoor session.",
    "too_short": "The session is longer than your available time. Extend the range or shorten practice.",
    "past": "All possible starts have passed. Choose a later date.",
    "missing": "Every remaining window has missing readings. Try a different date or check again later.",
    "stale": "The forecast is too old or has inconsistent timestamps. Refresh before planning.",
    "pm_limit": "Every remaining window exceeds your PM2.5 limit. Consider postponing or practising indoors.",
    "rate_limited": "The data provider is limiting requests. Try again later.",
    "timeout": "The forecast service timed out. Please try again.",
}


def facts(d):
    w = d.best
    statements = [
        f"Of {d.counts['feasible']} feasible starts, this window has the lowest predicted PM2.5 exposure proxy.",
        f"Peak hourly precipitation is {w.peak_precip:g} mm and peak wind is {w.peak_wind:g} km/h.",
    ]
    pref = d.baselines.get("preferred")
    if pref and pref.delta is not None:
        statements.append(
            f"The preferred start has a proxy of {pref.window.proxy:.2f} µg·h/m³."
        )
    if d.counts["missing"]:
        statements.append(f"Missing data ruled out {d.counts['missing']} starts.")
    return statements


class DeterministicExplanationProvider:
    def explain(self, decision):
        if not decision.best:
            return REASONS.get(
                decision.reason,
                "Complete forecasts are unavailable. Retry later or change the date.",
            )
        return " ".join(facts(decision)[:2])


class BedrockExplanationProvider:
    """Let Nova select the most useful supporting fact. Reject all free text."""

    def __init__(self, client=None):
        self.client = client

    def explain(self, decision):
        if self.client is None:
            import boto3
            from botocore.config import Config

            self.client = boto3.client(
                "bedrock-runtime",
                region_name="us-east-1",
                config=Config(
                    connect_timeout=2, read_timeout=5, retries={"total_max_attempts": 1}
                ),
            )
        lines = facts(decision)
        prompt = (
            "Select the most useful supporting fact for a sports organiser after the first sentence. "
            "Return just one index from 1 through "
            + str(len(lines) - 1)
            + ". "
            + json.dumps(dict(enumerate(lines)))
        )
        response = self.client.converse(
            modelId="us.amazon.nova-2-lite-v1:0",
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"temperature": 0.0, "maxTokens": 64},
        )
        answer = response["output"]["message"]["content"][0]["text"].strip()
        if answer not in {str(i) for i in range(1, len(lines))}:
            raise ValueError("Invalid evidence index")
        return lines[0] + " " + lines[int(answer)]


def explain(decision):
    if os.getenv("EXPLANATION_PROVIDER") == "bedrock" and decision.best:
        try:
            return BedrockExplanationProvider().explain(
                decision
            ), "Nova 2 Lite · evidence selection"
        except Exception:
            logging.warning(
                "Bedrock selection unavailable. Using deterministic evidence."
            )
            return DeterministicExplanationProvider().explain(
                decision
            ), "Deterministic fallback"
    return DeterministicExplanationProvider().explain(decision), "Deterministic"
