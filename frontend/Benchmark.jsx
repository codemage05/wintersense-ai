import React, { useRef, useState } from "react";
import { ChartNoAxesColumn, X } from "lucide-react";

function Report({ data }) {
  const low = data.comparisons.lowest_start;
  const when = new Date(data.measuredAt).toLocaleString("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
  return (
    <>
      <p>Saved SAM local run · {when} IST</p>
      <div className="report-total">
        <strong>
          {data.cases} / {data.cases} matched
        </strong>
        <div>
          {data.recommendations} recommendations · {data.abstentions}{" "}
          abstentions
        </div>
      </div>
      <h3>When did the planner score lower?</h3>
      <p>
        Predicted exposure proxy for equal-length sessions. Only feasible pairs
        count.
      </p>
      {[
        ["preferred", "Preferred start"],
        ["earliest", "Earliest start"],
        ["lowest_start", "Lowest PM2.5 at start"],
      ].map(([key, label]) => {
        const c = data.comparisons[key];
        return (
          <div key={key} className="win-count">
            <div className="row">
              <span>{label}</span>
              <b>
                {c.strictly_lower} of {c.pairs}
              </b>
            </div>
            <span className="track" aria-hidden="true">
              <span
                style={{
                  width:
                    (c.pairs ? (100 * c.strictly_lower) / c.pairs : 0) + "%",
                }}
              />
            </span>
          </div>
        );
      })}
      <p>
        Against the earliest start with minimum PM2.5, the remaining{" "}
        {low.pairs - low.strictly_lower} pairs tied. Mean reduction across all{" "}
        {low.pairs} pairs was {low.mean_delta.toFixed(3)} µg·h/m³.
      </p>
      <h3>Warm local API · {data.requests} requests</h3>
      <div className="latency">
        <span>
          Median <b>{data.median.toFixed(3)} ms</b>
        </span>
        <span>
          p95 <b>{data.p95.toFixed(3)} ms</b>
        </span>
      </div>
      <small>
        Eight cities, three dates, four settings. These replays check scheduling
        against a separate calculation. Forecast accuracy and cloud latency
        remain unmeasured.
      </small>
    </>
  );
}

export default function Benchmark() {
  const panel = useRef(null);
  const [data, setData] = useState(undefined);
  async function open() {
    setData(undefined);
    panel.current.showModal();
    try {
      const r = await fetch("/__sam-benchmark", {
        cache: "no-store",
        signal: AbortSignal.timeout(4000),
      });
      setData(r.ok ? await r.json() : null);
    } catch {
      setData(null);
    }
  }
  return (
    <>
      <button
        className="link report-open"
        onClick={open}
        aria-haspopup="dialog"
      >
        <ChartNoAxesColumn size={16} /> Benchmark
      </button>
      <dialog className="report" ref={panel} aria-labelledby="report-title">
        <div className="row">
          <h2 id="report-title">Replay benchmark</h2>
          <button
            type="button"
            aria-label="Close"
            onClick={() => panel.current.close()}
          >
            <X size={20} />
          </button>
        </div>
        {data === undefined ? (
          <p>Checking saved results…</p>
        ) : data ? (
          <Report data={data} />
        ) : (
          <p>
            No matching local benchmark found. With SAM running, use{" "}
            <code>bash sam.sh benchmark</code> in Terminal 3 and reopen this
            panel.
          </p>
        )}
      </dialog>
    </>
  );
}
