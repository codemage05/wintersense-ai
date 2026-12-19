"""Deterministic schedule search. All external IO lives outside this module."""

from datetime import UTC, datetime, time, timedelta
from datetime import date as Day
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from .forecast import HOUR, IST, PLACES, Forecast, Hour

STEP = timedelta(minutes=15)
Clock = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):(00|15|30|45)$")]


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    location_id: int = Field(strict=True)
    date: Day = Field(strict=True)
    earliest: Clock
    latest: Clock
    preferred: Clock | None = None
    duration: int = Field(ge=15, le=360, multiple_of=15, strict=True)
    activity: Literal["Cricket", "Football", "Running", "Other"] = "Cricket"
    mode: Literal["live", "replay"] = "live"
    max_precip_mm: float = Field(default=0.5, ge=0, le=100, strict=True)
    max_wind_kmh: float = Field(default=30, ge=0, le=200, strict=True)
    max_pm25: float | None = Field(default=None, ge=0, le=5000, strict=True)

    @model_validator(mode="after")
    def check(self):
        if self.location_id not in PLACES:
            raise ValueError("Choose a listed city.")
        if self.earliest >= self.latest:
            raise ValueError("End must follow start on the same day.")
        return self

    def at(self, clock):
        return datetime.combine(self.date, time.fromisoformat(clock), IST)


class ScoredStart(BaseModel):
    start: AwareDatetime
    end: AwareDatetime
    proxy: float


class Window(ScoredStart):
    mean_pm25: float
    peak_wind: float
    peak_precip: float
    start_pm25: float


class Baseline(BaseModel):
    reason: str | None = None
    window: Window | None = None
    delta: float | None = None


class Decision(BaseModel):
    status: Literal["recommended", "abstained"] = "abstained"
    reason: str | None = None
    best: Window | None = None
    alternatives: list[Window] = []
    nearby: list[ScoredStart] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    baselines: dict[str, Baseline] = {}
    counts: dict[str, int] = {}
    series: list[Hour] = []
    warnings: list[str] = []


def assess(plan, start, rows):
    end = start + timedelta(minutes=plan.duration)
    if start < plan.at(plan.earliest) or end > plan.at(plan.latest):
        return "outside_hours", None
    # Hourly UTC boundaries are at :30 IST. Never round to a local whole hour.
    tick = start.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    parts = []
    while tick < end:
        h = rows.get(tick)
        if h is None or None in (h.pm25, h.wind, h.precip):
            return "missing", None
        seconds = (min(end, tick + HOUR) - max(start, tick)).total_seconds()
        parts.append((h, seconds))
        tick += HOUR
    wind = max(h.wind for h, _ in parts)
    rain = max(h.precip for h, _ in parts)
    if rain > plan.max_precip_mm:
        return "precipitation", None
    if wind > plan.max_wind_kmh:
        return "wind", None
    if plan.max_pm25 is not None and max(h.pm25 for h, _ in parts) > plan.max_pm25:
        return "pm_limit", None
    total = sum(h.pm25 * s for h, s in parts)
    return None, Window(
        start=start,
        end=end,
        mean_pm25=round(total / (plan.duration * 60), 4),
        proxy=round(total / 3600, 6),
        peak_wind=wind,
        peak_precip=rain,
        start_pm25=parts[0][0].pm25,
    )


def rank(plan: Plan, forecast: Forecast, now: datetime) -> Decision:
    if forecast.location_id != plan.location_id:
        return Decision(reason="wrong_location")
    if now - forecast.fetched > timedelta(minutes=60) or max(
        forecast.retrieval.values()
    ) > now + timedelta(minutes=1):
        return Decision(reason="stale")
    rows = {h.start: h for h in forecast.hours}
    first, stop = plan.at(plan.earliest), plan.at(plan.latest)
    span = timedelta(minutes=plan.duration)
    pref = plan.at(plan.preferred) if plan.preferred else None
    series = []
    t = first.astimezone(UTC).replace(minute=0)
    while t < stop:
        series.append(
            rows.get(t, Hour(start=t)).model_copy(update={"start": t.astimezone(IST)})
        )
        t += HOUR
    counts = dict(
        total=0, feasible=0, past=0, missing=0, wind=0, precipitation=0, pm_limit=0
    )
    result = Decision(series=series, counts=counts)
    counts = result.counts
    feasible = []
    start = first
    while start + span <= stop:
        counts["total"] += 1
        reason, w = ("past", None) if start < now else assess(plan, start, rows)
        counts[reason or "feasible"] += 1
        if w:
            feasible.append(w)
        start += STEP
    if counts["missing"]:
        result.warnings.append(
            "Some windows lack complete PM2.5, wind or precipitation data."
        )
    if not feasible:
        if not counts["total"]:
            result.reason = "too_short"
        elif counts["past"] == counts["total"]:
            result.reason = "past"
        elif counts["missing"] + counts["past"] == counts["total"]:
            result.reason = "missing"
        elif counts["pm_limit"] + counts["past"] == counts["total"]:
            result.reason = "pm_limit"
        else:
            result.reason = "constraints"
        return result
    ranked = sorted(
        feasible, key=lambda w: (w.proxy, abs(w.start - (pref or first)), w.start)
    )
    result.status = "recommended"
    result.best = best = ranked[0]
    # Prefer distinct choices so organisers have genuinely different backup times.
    for w in ranked[1:]:
        if all(
            w.end <= x.start or x.end <= w.start for x in [best, *result.alternatives]
        ):
            result.alternatives.append(w)
        if len(result.alternatives) == 2:
            break

    def baseline(w, reason=None):
        return Baseline(
            window=w, reason=reason, delta=round(w.proxy - best.proxy, 6) if w else None
        )

    result.baselines = {
        "earliest": baseline(feasible[0]),
        "lowest_start": baseline(min(feasible, key=lambda w: w.start_pm25)),
    }
    if pref:
        reason, w = ("past", None) if pref < now else assess(plan, pref, rows)
        result.baselines["preferred"] = baseline(w, reason)
        # Feasibility is fixed for this PM-only stress test. A ceiling could
        # change feasibility, and a tied preference has no lead to preserve.
        if plan.max_pm25 is None and w and w.proxy > best.proxy:
            result.nearby = [
                ScoredStart(start=x.start, end=x.end, proxy=x.proxy)
                for x in feasible
                if abs(x.start - best.start) <= timedelta(minutes=30)
            ]
    return result
