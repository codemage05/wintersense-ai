"""Fetch UTC forecasts and align the interval semantics of each field."""

import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

ROOT = Path(__file__).parent
IST = ZoneInfo("Asia/Kolkata")
HOUR = timedelta(hours=1)
PLACES = {x["id"]: x for x in json.loads((ROOT / "locations.json").read_text())}
URLS = {
    "air": "https://air-quality-api.open-meteo.com/v1/air-quality",
    "weather": "https://api.open-meteo.com/v1/forecast",
}
UNITS = {
    "air": {"pm2_5": "μg/m³", "pm10": "μg/m³"},
    "weather": {
        "temperature_2m": "°C",
        "wind_speed_10m": "km/h",
        "precipitation": "mm",
    },
}


class Unavailable(Exception):
    """Public failure reason, without provider response or credentials."""


class Hour(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    start: AwareDatetime
    pm25: float | None = Field(default=None, ge=0)
    pm10: float | None = Field(default=None, ge=0)
    temp: float | None = None
    wind: float | None = Field(default=None, ge=0)
    precip: float | None = Field(default=None, ge=0)


class Forecast(BaseModel):
    location_id: int
    retrieval: dict[str, AwareDatetime]
    grid: dict[str, tuple[float, float]]
    hours: list[Hour]

    @property
    def fetched(self):
        return min(self.retrieval.values())


def parse(source, data, place):
    try:
        if data["utc_offset_seconds"] != 0 or data["hourly_units"]["time"] != "iso8601":
            raise ValueError
        grid = tuple(float(data[k]) for k in ("latitude", "longitude"))
        if not all(
            abs(x - place[k]) < 1 for x, k in zip(grid, ("latitude", "longitude"))
        ):
            raise ValueError
        values = data["hourly"]
        times = values["time"]
        if not isinstance(times, list) or not 1 <= len(times) <= 120:
            raise ValueError
        stamps = [
            datetime.strptime(v, "%Y-%m-%dT%H:%M").replace(tzinfo=UTC) for v in times
        ]
        if sorted(set(stamps)) != stamps or any(t.minute for t in stamps):
            raise ValueError
        rows = {t: {} for t in stamps}
        for key, unit in UNITS[source].items():
            col = values[key]
            if (
                data["hourly_units"][key].replace("µ", "μ") != unit
                or not isinstance(col, list)
                or len(col) != len(stamps)
            ):
                raise ValueError
            for t, val in zip(stamps, col):
                if val is not None and (
                    type(val) not in (int, float)
                    or not math.isfinite(val)
                    or (val < 0 and key != "temperature_2m")
                ):
                    val = None
                rows[t][key] = val
        return rows, grid
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError) as exc:
        raise Unavailable("invalid_" + source) from exc


def retrieve(client, source, place):
    params = {k: place[k] for k in ("latitude", "longitude")}
    params.update(hourly=",".join(UNITS[source]), timezone="GMT", forecast_days=4)
    if source == "air":
        params["domains"] = "cams_global"
    try:
        response = client.get(URLS[source], params=params)
        response.raise_for_status()
        stamp = datetime.now(UTC)
        rows, grid = parse(source, response.json(), place)
        return stamp, rows, grid
    except httpx.HTTPStatusError as exc:
        raise Unavailable(
            "rate_limited" if exc.response.status_code == 429 else "provider_error"
        ) from exc
    except httpx.TimeoutException as exc:
        raise Unavailable("timeout") from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise Unavailable("provider_error") from exc


def fetch(location_id, timeout=8):
    place = PLACES[location_id]
    with httpx.Client(timeout=timeout) as client, ThreadPoolExecutor(2) as pool:
        futures = {k: pool.submit(retrieve, client, k, place) for k in URLS}
        retrieved, grid, raw = {}, {}, {}
        for k, f in futures.items():
            retrieved[k], raw[k], grid[k] = f.result()
    air, weather = raw["air"], raw["weather"]
    hours = []
    for t in sorted(set(air) | set(weather)):
        a, w = air.get(t, {}), weather.get(t, {})
        hours.append(
            Hour(
                start=t,
                pm25=a.get("pm2_5"),
                pm10=a.get("pm10"),
                temp=w.get("temperature_2m"),
                wind=w.get("wind_speed_10m"),
                precip=weather.get(t + HOUR, {}).get("precipitation"),
            )
        )
    return Forecast(
        location_id=location_id, retrieval=retrieved, grid=grid, hours=hours
    )


def replay(location_id):
    path = ROOT / "snapshots" / f"{location_id}.json"
    if not path.exists():
        raise Unavailable("no_snapshot")
    return Forecast.model_validate_json(path.read_bytes())
