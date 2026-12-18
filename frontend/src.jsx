import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Wind,
  Info,
  Clock3,
  MapPin,
  CalendarDays,
  SlidersHorizontal,
  ArrowRight,
  ArrowDownRight,
  ChevronDown,
  CloudRain,
  Check,
  History,
  Radio,
  ChartNoAxesColumn,
  RotateCcw,
  TriangleAlert,
  X,
  CloudSun,
  ArrowUpRight,
} from "lucide-react";
import "@fontsource-variable/manrope";
import "./style.css";

import scenarios from "./scenarios.json";
import Sensitivity from "./Sensitivity.jsx";
import Benchmark from "./Benchmark.jsx";

const sam = import.meta.env.MODE === "sam";
const base = sam ? "" : import.meta.env.VITE_API_BASE || "";
const preset = ({ location_id, max_pm25 }) => ({
  ...scenarios.plan,
  location_id,
  max_pm25: max_pm25 ?? "",
});
const defaults = preset(scenarios.cases[0]);
const connectionError = sam
  ? "SAM local did not respond as expected. Check Terminal 1 on port 3000 and retry."
  : "Could not reach the planner. Check the connection and retry.";

async function planner(path, options = {}) {
  const response = await fetch(base + path, {
    ...options,
    signal: AbortSignal.timeout(sam ? 35000 : 26000),
  });
  const invocation = response.headers.get("x-wintersense-invocation");
  if (
    sam &&
    (response.headers.get("x-wintersense-runtime") !== "sam-local" ||
      !invocation)
  )
    throw new Error(connectionError);
  const data = await response.json();
  if (!response.ok && !data.error) throw new Error(connectionError);
  return sam ? { ...data, invocation } : data;
}
const stamp = (s) =>
  new Date(s).toLocaleString("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
const day = (s) =>
  new Date(s + "T12:00:00+05:30").toLocaleDateString("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    weekday: "short",
    month: "short",
    year: "numeric",
  });
const hh = (s) => s.slice(11, 16);
const range = (w) => hh(w.start) + " – " + hh(w.end);
const clock = (m) =>
  String(Math.floor(m / 60)).padStart(2, "0") +
  ":" +
  String(m % 60).padStart(2, "0");
const times = Array.from({ length: 96 }, (_, i) => clock(i * 15));
const reasons = {
  wind: "wind limit",
  precipitation: "precipitation limit",
  pm_limit: "PM2.5 limit",
  outside_hours: "outside availability",
  missing: "incomplete forecasts",
  past: "start already passed",
};

function Form({ p, set, catalog, run, busy }) {
  const change = (k) => (e) => set({ ...p, [k]: e.target.value });
  function select(k, label, options, icon) {
    return (
      <label>
        {label}
        <span className="field">
          {icon}
          <select value={p[k]} onChange={change(k)}>
            {options.map((o) => {
              const [value, text] = Array.isArray(o) ? o : [o, o];
              return (
                <option key={value} value={value}>
                  {text}
                </option>
              );
            })}
          </select>
          <ChevronDown size={15} />
        </span>
      </label>
    );
  }
  function num(k, label, max) {
    return (
      <label>
        {label}
        <input
          placeholder="No limit"
          type="number"
          min="0"
          step="0.1"
          max={max}
          required={k !== "max_pm25"}
          value={p[k]}
          onChange={change(k)}
        />
      </label>
    );
  }
  return (
    <form
      className="card form"
      onSubmit={(e) => {
        e.preventDefault();
        run(p);
      }}
    >
      <div className="row">
        <h2>Session details</h2>
        <button
          type="button"
          className="link"
          onClick={() => {
            set(defaults);
            run(defaults);
          }}
        >
          <RotateCcw size={14} />
          Reset
        </button>
      </div>
      <fieldset disabled={busy}>
        {select(
          "location_id",
          "City",
          catalog.locations.map((l) => [l.id, l.name]),
          <MapPin size={17} />,
        )}
        {select(
          "date",
          "Practice date",
          catalog[p.mode].map((d) => [d, day(d)]),
          <CalendarDays size={17} />,
        )}
        <div className="pair">
          {select("activity", "Activity", [
            "Cricket",
            "Football",
            "Running",
            "Other",
          ])}
          {select(
            "duration",
            "Duration",
            Array.from({ length: 24 }, (_, i) => [
              (i + 1) * 15,
              (i + 1) * 15 + " min",
            ]),
          )}
        </div>
        <div className="pair">
          {select("earliest", "Earliest start", times)}
          {select("latest", "Latest finish", times)}
        </div>
        {select(
          "preferred",
          "Preferred start (optional)",
          [["", "No preference"], ...times],
          <Clock3 size={17} />,
        )}
        <details open={p.max_pm25 !== "" || undefined}>
          <summary>
            <SlidersHorizontal size={16} />
            Weather & air limits
            <ChevronDown size={16} />
          </summary>
          <div className="pair">
            {num("max_precip_mm", "Precip. (mm/h)", 100)}
            {num("max_wind_kmh", "Wind (km/h)", 200)}
          </div>
          {num("max_pm25", "PM2.5 ceiling (µg/m³)", 5000)}
          <small>
            These are planning preferences. Each limit applies to every
            overlapping hour.
          </small>
        </details>
        <button className="primary">
          {busy ? "Comparing windows…" : "Find best window"}
          <ArrowRight size={19} />
        </button>
      </fieldset>
      <small className="zone">All times in India Standard Time (IST)</small>
    </form>
  );
}

function Landscape() {
  return (
    <svg
      className="scene"
      viewBox="0 0 480 240"
      preserveAspectRatio="xMaxYMax slice"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="ridge" x2="1" y2="0">
          <stop stopColor="#123e46" />
          <stop offset="1" stopColor="#74b5af" />
        </linearGradient>
        <radialGradient id="light">
          <stop stopColor="#ffdf9f" stopOpacity=".6" />
          <stop offset="1" stopColor="#ffdf9f" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="veil" x2="1" y2="0">
          <stop stopColor="#103f46" />
          <stop offset="1" stopColor="#103f46" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path fill="url(#ridge)" d="M0 0H480V240H0z" />
      <circle cx="371" cy="100" r="126" fill="url(#light)" />
      <circle cx="371" cy="100" r="36" fill="#ffe0a5" />
      <path
        fill="#eff5e5"
        opacity=".35"
        d="M255 82l106 -1 50 2-92 1zM370 94l110 -3v4zM230 110l108 -3 56 4z"
      />
      <path
        fill="#90bcb2"
        d="M0 160 135 95 205 140 293 91 323 116 337 111 374 136 401 117 420 123 480 89V240H0Z"
      />
      <path
        fill="#548d8a"
        d="M0 171 136 119 195 160 263 135 311 151 351 137 387 157 431 131 480 120V240H0Z"
      />
      <path
        fill="#306a70"
        d="M0 150 188 181 257 150 330 173 406 149 480 158V240H0Z"
      />
      <path fill="#18505a" d="M0 224 241 178 315 188 403 169 480 148V240H0Z" />
      <g stroke="#164652" strokeWidth="2">
        <path d="M437 185V86m-4 99 4-67 4 67M267 199v-70" />
        <path strokeWidth="12" d="M423 87h28m-193 41h18" />
      </g>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <path
          key={i}
          stroke="#fae3b8"
          strokeWidth="2.5"
          d={"M" + (425 + i * 4.6) + " 85v1m0 2v1"}
        />
      ))}
      <path fill="#407f78" d="M110 240Q250 178 480 182V240Z" />
      <ellipse
        cx="427"
        cy="224"
        rx="184"
        ry="33"
        stroke="#a1ceae"
        fill="#37746d"
        strokeWidth="1.3"
      />
      <path fill="#d2c293" d="M363 211h79l14 6h-84z" opacity=".75" />
      <path
        stroke="#e1dcb8"
        d="M375 215v-8m3 8v-8m3 8v-8m54 6v-7m3 7v-7m3 7v-7"
        strokeWidth="1.25"
      />
      <path fill="url(#veil)" d="M0 0h305v240H0z" />
    </svg>
  );
}

function Graph({ r }) {
  const [active, hover] = useState(null);
  const values = r.series.filter((h) => h.pm25 != null).map((h) => h.pm25);
  if (!values.length) return <p>No PM2.5 readings in this range.</p>;
  const minute = (s) => Number(s.slice(0, 2)) * 60 + Number(s.slice(3));
  const a = minute(r.request.earliest),
    b = minute(r.request.latest);
  const x = (m) => (100 * (m - a)) / (b - a);
  const top = Math.max(5, Math.ceil(Math.max(...values) / 5) * 5);
  const step = [15, 30, 60, 120, 180, 240, 360].find((m) => (b - a) / m <= 6);
  const points = r.series.map((h) => ({
    ...h,
    t:
      (Date.parse(h.start) - Date.parse(r.request.date + "T00:00:00+05:30")) /
      60000,
  }));
  const best = r.best,
    pref = r.request.preferred;
  const left = best ? x(minute(hh(best.start))) : 0;
  const right = best ? x(minute(hh(best.end))) : 0;
  const markers = Array.from(
    { length: Math.ceil((b - a) / step) },
    (_, i) => a + i * step,
  )
    .filter((m) => b - m >= step * 0.7)
    .concat(b);
  return (
    <section className="card chart">
      <div className="row">
        <h2>Hourly PM2.5</h2>
        <small>µg/m³</small>
      </div>
      <div className="legend">
        {best && (
          <span>
            <i />
            Recommended
          </span>
        )}
        {pref && minute(pref) >= a && minute(pref) < b && (
          <span>
            <i className="dot" />
            Preferred start
          </span>
        )}
      </div>
      <div className="plot">
        {[0, 1, 2].map((i) => (
          <div key={i} className="grid" style={{ bottom: i * 50 + "%" }}>
            <span>{(i * top) / 2}</span>
          </div>
        ))}
        {best && (
          <div
            className="highlight"
            style={{ left: left + "%", width: right - left + "%" }}
          />
        )}
        {points.map((h, i) => {
          const l = Math.max(0, x(h.t)),
            w = Math.min(100, x(h.t + 60)) - l;
          const missing = h.pm25 == null;
          const edge = (point) =>
            Math.max(
              0,
              Math.min(100, (100 * ((point - l) / w - 0.09)) / 0.82),
            ) + "%";
          const fill =
            "linear-gradient(to right,#a4c9c6 " +
            edge(left) +
            ",#087f76 " +
            edge(left) +
            " " +
            edge(right) +
            ",#a4c9c6 " +
            edge(right) +
            ")";
          return (
            <button
              className="column"
              style={{ left: l + "%", width: w + "%" }}
              key={i}
              onFocus={() => hover(i)}
              onBlur={() => hover(null)}
              onClick={() => hover(i)}
              onKeyDown={(e) => {
                if (e.key === "Escape") hover(null);
              }}
              onMouseEnter={() => hover(i)}
              onMouseLeave={() => hover(null)}
              aria-label={
                hh(h.start) +
                " " +
                (h.pm25 ?? "missing") +
                " micrograms per cubic metre"
              }
            >
              <span
                className={"bar " + (missing ? "absent" : "")}
                style={{
                  height: missing ? "100%" : (h.pm25 / top) * 100 + "%",
                  background: missing
                    ? undefined
                    : best && l < right - 0.001 && l + w > left + 0.001
                      ? fill
                      : "#a4c9c6",
                }}
              />
              {active === i && (
                <span
                  className="tooltip"
                  style={{ left: l < 15 ? "100%" : l > 80 ? "0" : "50%" }}
                >
                  {hh(h.start)} · {h.pm25 ?? "Gap"}
                </span>
              )}
            </button>
          );
        })}
        {pref && minute(pref) >= a && minute(pref) < b && (
          <div className="marker" style={{ left: x(minute(pref)) + "%" }} />
        )}
        {markers.map((m) => (
          <small key={m} className="tick" style={{ left: x(m) + "%" }}>
            {clock(m)}
          </small>
        ))}
      </div>
      <div className="footnote">
        Hourly range {Math.min(...values)}–{Math.max(...values)} µg/m³.{" "}
        {best && r.explanation}
      </div>
    </section>
  );
}
function Comparison({ r }) {
  const pref = r.baselines.preferred?.window;
  const low = r.baselines.lowest_start?.window;
  if (!pref || pref.start === r.best.start) return null;
  const rows = [["Preferred", pref]];
  if (low && low.start !== r.best.start && low.start !== pref.start)
    rows.push(["Lowest at start", low]);
  rows.push(["Recommended", r.best]);
  const scale = Math.max(...rows.map(([, w]) => w.proxy));
  return (
    <section className="card comparison">
      <div className="row">
        <h2>Session exposure proxy</h2>
        <small>µg·h/m³</small>
      </div>
      {rows.map(([label, w]) => (
        <div className="baseline" key={label}>
          <span>{label}</span>
          <time>{hh(w.start)}</time>
          <span className="track" aria-hidden="true">
            <span
              style={{ width: (scale ? (100 * w.proxy) / scale : 0) + "%" }}
            />
          </span>
          <b>{w.proxy.toFixed(2)}</b>
        </div>
      ))}
      {rows.length === 3 &&
        low.start_pm25 < r.best.start_pm25 &&
        low.proxy > r.best.proxy && (
          <p>
            PM2.5 starts lower at {hh(low.start)}, but over {r.request.duration}{" "}
            minutes the {hh(r.best.start)} session scores{" "}
            {(low.proxy - r.best.proxy).toFixed(2)} µg·h/m³ lower.
          </p>
        )}
      <Sensitivity r={r} alternatives={rows.slice(0, -1)} />
    </section>
  );
}
function Evidence({ r }) {
  const p = r.provenance,
    c = r.counts;
  return (
    <details className="card evidence">
      <summary>
        <Info size={17} />
        Forecast sources & decision details
        <ChevronDown size={17} />
      </summary>
      <p>
        {p.source} · {p.cache === "None" ? "No cache" : p.cache} · {r.provider}{" "}
        explanation
      </p>
      {p.retrieved && (
        <>
          <p>
            Air retrieved {stamp(p.retrieved.air)} IST · Weather retrieved{" "}
            {stamp(p.retrieved.weather)} IST. The underlying model issue time is
            unavailable.
          </p>
          <p>
            Data span {stamp(p.valid_from)} to {stamp(p.valid_until)} IST.{" "}
            {p.resolution} Hourly intervals start at half past the hour in IST.
          </p>
          <p>
            Of {c.total ?? 0} starts, {c.feasible ?? 0} fit. Excluded by first
            failing check
            {Object.entries(c)
              .filter(([k, v]) => v && !["feasible", "total"].includes(k))
              .map(([k, v]) => " · " + v + " " + reasons[k])}
            {c.total === c.feasible ? " · none" : ""}.
          </p>
        </>
      )}
      {r.best && (
        <p>
          At {r.request.duration} minutes, mean PM2.5 × duration in hours gives{" "}
          {r.best.proxy.toFixed(2)} µg·h/m³. The proxy describes ambient
          concentration over time. Actual inhaled dose depends on other factors.
        </p>
      )}
      <p>
        Precipitation limit {r.request.max_precip_mm} mm per hour · Wind limit{" "}
        {r.request.max_wind_kmh} km/h · PM2.5 limit{" "}
        {r.request.max_pm25 ?? "unset"} {r.request.max_pm25 != null && "µg/m³"}
      </p>
      {r.best && (
        <div>
          {Object.entries(r.baselines).map(([k, v]) => (
            <p key={k}>
              {
                {
                  preferred: "Preferred",
                  earliest: "Earliest feasible",
                  lowest_start: "Lowest PM2.5 at start",
                }[k]
              }{" "}
              ·{" "}
              {v.window
                ? range(v.window) +
                  " · " +
                  v.window.proxy.toFixed(2) +
                  " µg·h/m³"
                : reasons[v.reason]}
            </p>
          ))}
        </div>
      )}
      <small>
        Planner request {r.request_id} · {r.processing_ms} ms
        {sam && (
          <>
            <br />
            SAM local · Lambda request {r.invocation} · HTTP API v2
          </>
        )}
      </small>
    </details>
  );
}
function Result({ r, run, replay }) {
  const canReplay =
    r.request.mode === "live" &&
    ["timeout", "rate_limited", "stale", "provider_error", "missing"].includes(
      r.reason,
    );
  const w = r.best,
    c = r.counts,
    pref = r.baselines.preferred,
    comp = pref ?? r.baselines.earliest;
  const suffix = pref
    ? "your " + r.request.preferred + " start"
    : "the earliest feasible start";
  return (
    <>
      {w ? (
        <section className="card result">
          <div className="cover">
            <Landscape />
            <div className="copy">
              <div className="eyebrow">
                <Check size={16} />
                Recommended window
              </div>
              <h2>
                {range(w)} <span>IST</span>
              </h2>
              <p>
                {r.location.name} · {day(r.request.date)}
              </p>
              <div className="compare">
                {comp.delta != null ? (
                  <>
                    {comp.delta > 0 && <ArrowDownRight size={17} />}
                    {comp.delta === 0
                      ? "Same exposure proxy as "
                      : comp.delta.toFixed(2) + " µg·h/m³ lower than "}
                    {suffix}
                    {comp.delta > 0 &&
                      comp.window.proxy > 0 &&
                      " (" +
                        ((100 * comp.delta) / comp.window.proxy).toFixed(1) +
                        "%)"}
                  </>
                ) : (
                  <>Preferred time excluded · {reasons[comp.reason]}</>
                )}
              </div>
            </div>
          </div>
          <div className="metrics">
            {[
              [Wind, "Mean PM2.5", w.mean_pm25.toFixed(1), "µg/m³"],
              [
                ChartNoAxesColumn,
                "Exposure proxy",
                w.proxy.toFixed(2),
                "µg·h/m³",
              ],
              [CloudRain, "Peak precip.", w.peak_precip, "mm/h"],
              [Wind, "Peak wind", w.peak_wind, "km/h"],
            ].map(([Icon, n, v, u]) => (
              <div key={n}>
                <small>
                  <Icon size={15} />
                  {n}
                </small>
                <strong>{v}</strong> <span>{u}</span>
              </div>
            ))}
          </div>
        </section>
      ) : (
        <section className="card empty">
          <TriangleAlert size={28} />
          <h2>
            {canReplay ? "Live forecast unavailable" : "No recommendation"}
          </h2>
          <p>{r.explanation}</p>
          {r.reason === "pm_limit" && c.pm_limit === c.total && (
            <p className="exclusion">
              <strong>0 of {c.total} starts fit</strong> · PM2.5 ceiling{" "}
              {r.request.max_pm25} µg/m³
            </p>
          )}
          <div className="retry-actions">
            <button className="link" onClick={run}>
              Try again <RotateCcw size={15} />
            </button>
            {canReplay && replay}
          </div>
        </section>
      )}
      {r.warnings.map((s) => (
        <p role="alert" className="warning" key={s}>
          {s}
        </p>
      ))}
      <div className="note">
        <Info size={16} />
        <span>
          Lower predicted exposure does not guarantee safe conditions.{" "}
          {r.request.max_pm25 == null ? "No PM2.5 ceiling is set." : ""}
        </span>
      </div>
      {w && <Comparison r={r} />}
      {r.series.length > 0 && <Graph r={r} />}
      {w && (
        <section className="card alt">
          <div className="row">
            <h2>Other options</h2>
            <small>
              {c.feasible} of {c.total} starts fit
            </small>
          </div>
          {r.alternatives.length === 0 && (
            <p>No other non-overlapping window fits.</p>
          )}
          {r.alternatives.map((x) => (
            <div className="option" key={x.start}>
              <strong>{range(x)}</strong>
              <span>{x.mean_pm25.toFixed(1)} µg/m³</span>
              <span>{x.proxy.toFixed(2)} µg·h/m³</span>
            </div>
          ))}
        </section>
      )}
      <Evidence r={r} />
    </>
  );
}

function App() {
  const [catalog, load] = useState(null),
    [p, setPlan] = useState(defaults),
    [r, result] = useState(null),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  const help = useRef(null),
    seq = useRef(0);
  async function run(plan) {
    const n = ++seq.current;
    wait(true);
    result(null);
    fail("");
    const body = { ...plan, preferred: plan.preferred || null };
    for (const k of [
      "location_id",
      "duration",
      "max_precip_mm",
      "max_wind_kmh",
      "max_pm25",
    ])
      body[k] = plan[k] === "" ? null : Number(plan[k]);
    try {
      const json = await planner("/recommendations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (n !== seq.current) return;
      if (json.error) fail(json.error);
      else result(json);
    } catch {
      if (n === seq.current) fail(connectionError);
    } finally {
      if (n === seq.current) wait(false);
    }
  }
  function set(next) {
    seq.current += 1;
    wait(false);
    setPlan(next);
    result(null);
    fail("");
  }
  useEffect(() => {
    planner("/locations")
      .then((c) => {
        if (!c.locations?.length) throw new Error();
        load(c);
        run(defaults);
      })
      .catch(() => fail(sam ? connectionError : "Unable to load city list."));
  }, []);
  const replayDate = catalog?.replay?.includes(p.date)
    ? p.date
    : catalog?.replay?.[0];
  const replayAction = replayDate && p.mode === "live" && (
    <button
      className="link"
      onClick={() => {
        const next = { ...p, mode: "replay", date: replayDate };
        set(next);
        run(next);
      }}
    >
      <History size={15} />
      View replay for {day(replayDate)}
    </button>
  );
  return (
    <>
      <header>
        <div className="wrap row">
          <div className="logo">
            <span>
              <Wind size={24} />
            </span>
            WinterSense <b>AI</b>
          </div>
          <button className="link" onClick={() => help.current.showModal()}>
            <Info size={17} />
            How it works
          </button>
        </div>
      </header>
      <main className="wrap">
        <div className="top row">
          <div>
            <h1>Practice planner</h1>
            <p>Plan with regional forecasts and rule-based scoring.</p>
            {catalog?.execution === "Local Lambda package" && (
              <small className="preview-label">
                Local Lambda package · simulated API Gateway
              </small>
            )}
          </div>
          <div className="switch">
            {[
              ["replay", History, "Forecast replay"],
              ["live", Radio, "Live forecast"],
            ].map(([mode, I, label]) => (
              <button
                disabled={!catalog || busy}
                key={mode}
                aria-pressed={p.mode === mode}
                onClick={() => {
                  const next = {
                    ...p,
                    mode,
                    date: catalog[mode][mode === "live" ? 1 : 0],
                  };
                  set(next);
                  run(next);
                }}
              >
                <I size={15} />
                {label}
              </button>
            ))}
          </div>
        </div>
        {sam && (
          <section className="sam-bar" aria-label="Local SAM demonstration">
            <div className="sam-status">
              <span className={error ? "problem" : catalog ? "ready" : ""} />
              <strong>AWS SAM local</strong>
              <span>
                {error
                  ? "Check request"
                  : !catalog
                    ? "Connecting…"
                    : busy
                      ? "Invoking…"
                      : r
                        ? "Lambda · " + r.invocation.slice(0, 8)
                        : "HTTP API v2"}
              </span>
            </div>
            <Benchmark />
            <div className="presets" role="group" aria-label="Replay examples">
              {scenarios.cases.map((item, i) => {
                const next = preset(item);
                return (
                  <button
                    key={item.id}
                    disabled={!catalog || busy}
                    aria-pressed={Object.keys(next).every(
                      (k) => String(p[k]) === String(next[k]),
                    )}
                    onClick={() => {
                      set(next);
                      run(next);
                    }}
                  >
                    <span aria-hidden="true">0{i + 1}</span>
                    {item.label}
                  </button>
                );
              })}
            </div>
          </section>
        )}
        <div className="layout">
          <div className="result-shortcut">
            <span role="status">
              {busy
                ? "Checking the forecast…"
                : r?.best
                  ? r.location.name + " · " + range(r.best) + " IST"
                  : r
                    ? r.explanation
                    : ""}
            </span>
            {(r || error) && (
              <a href="#decision">{error ? "View error" : "View result"}</a>
            )}
          </div>
          {catalog && <Form {...{ p, set, catalog, run, busy }} />}
          <div className="results" id="decision" tabIndex={-1}>
            {p.mode === "replay" && (
              <div className="flag">
                <History size={15} />
                Replay · Forecasts captured 17 Dec 2026
              </div>
            )}
            {error ? (
              <section className="card empty" role="alert">
                <p>{error}</p>
                <button
                  className="link"
                  onClick={() => (catalog ? run(p) : location.reload())}
                >
                  Retry
                </button>
                {replayAction}
              </section>
            ) : r ? (
              <Result r={r} run={() => run(p)} replay={replayAction} />
            ) : (
              <section className="card empty">
                <CloudSun size={36} />
                <h2>
                  {busy || !catalog
                    ? "Comparing forecasts…"
                    : "Ready to compare"}
                </h2>
                <p>
                  {busy
                    ? "Checking air quality, wind and precipitation."
                    : "Select Find best window to update your results."}
                </p>
              </section>
            )}
          </div>
        </div>
        <footer>
          Forecasts from <a href="https://open-meteo.com/">Open-Meteo</a> ·{" "}
          <a href="https://doi.org/10.24381/04a0b097">Copernicus CAMS Global</a>
          {" · "}
          <a href="https://confluence.ecmwf.int/spaces/CKB/pages/202173092/CAMS+Regional+European+air+quality+analysis+and+forecast+data+documentation">
            CAMS ENSEMBLE credit
          </a>{" "}
          · Cities by <a href="https://www.geonames.org/">GeoNames</a> · Adapted
          under{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/">
            CC BY 4.0 <ArrowUpRight size={12} />
          </a>
        </footer>
      </main>
      <dialog ref={help} aria-labelledby="help-title">
        <div className="row">
          <h2 id="help-title">How it works</h2>
          <button aria-label="Close" onClick={() => help.current.close()}>
            <X size={20} />
          </button>
        </div>
        <p>
          We test starts every 15 minutes. Each session must fit your hours and
          limits. Missing PM2.5, wind or precipitation excludes that entire
          window.
        </p>
        <p>
          Each hour contributes its forecast PM2.5 multiplied by the time you
          spend in it. We pick the lowest total, then the closest to your
          preference, then the earliest start.
        </p>
        <p>
          We compare times for one city. The regional model cannot distinguish
          nearby grounds. A 15-minute start grid uses hourly estimates, held
          fixed until the next hour. The score describes concentration over
          time, not the amount a player breathes in.
        </p>
        <p>
          Forecast replay uses saved regional forecasts. Live mode requests
          fresh data and can reuse cached data for 15 minutes, or up to an hour
          during an outage. The forecast model can be older.
        </p>
        <p>
          Check local guidance before going outside. If conditions are
          unsuitable, consider moving indoors or postponing.
        </p>
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
