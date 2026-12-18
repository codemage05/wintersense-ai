import React, { useRef, useState } from "react";
import {
  SlidersHorizontal,
  X,
  Check,
  ArrowLeftRight,
  Equal,
} from "lucide-react";
import { compareShift } from "./sensitivity.js";

const time = (w) => w.start.slice(11, 16);
const amount = (value) =>
  Math.abs(value) < 0.005 && value !== 0 ? "<0.01" : Math.abs(value).toFixed(2);

function Outcome({ label, other, best, gap }) {
  const stays = gap.minimum > 0;
  const flips = gap.minimum < 0;
  const Icon = stays ? Check : flips ? ArrowLeftRight : Equal;
  return (
    <div className="outcome">
      <div className="row">
        <strong>
          {time(other)} · {label}
        </strong>
        <span className={stays ? "stable" : "sensitive"}>
          <Icon size={15} />
          {stays ? "Order holds" : flips ? "Could reverse" : "Could tie"}
        </span>
      </div>
      <p>
        {stays ? (
          <>
            {time(best)} stays lower by at least{" "}
            <b>{amount(gap.minimum)} µg·h/m³</b>.
          </>
        ) : flips ? (
          <>
            {time(other)} could be lower by up to{" "}
            <b>{amount(gap.minimum)} µg·h/m³</b>.
          </>
        ) : gap.maximum === 0 ? (
          "These two sessions have equal scores throughout this test."
        ) : (
          "These two sessions could have equal scores."
        )}
      </p>
      <small>Original difference · {amount(gap.original)} µg·h/m³</small>
    </div>
  );
}

export default function Sensitivity({ r, alternatives }) {
  const panel = useRef(null);
  const [bound, setBound] = useState(5);
  if (r.request.max_pm25 != null) return null;
  const comparisons = alternatives.map(([label, other]) => ({
    label,
    other,
    gap: compareShift(r.best, other, r.series, bound),
  }));
  if (!comparisons.length || comparisons.some((item) => !item.gap)) return null;
  return (
    <>
      <button
        type="button"
        className="link test-shifts"
        aria-haspopup="dialog"
        onClick={() => panel.current.showModal()}
      >
        <SlidersHorizontal size={15} />
        Test forecast changes
      </button>
      <dialog className="sensitivity" aria-labelledby="shift-title" ref={panel}>
        <div className="row">
          <h2 id="shift-title">Could the better time change?</h2>
          <button
            type="button"
            aria-label="Close"
            onClick={() => panel.current.close()}
          >
            <X size={20} />
          </button>
        </div>
        <p>
          {r.location.name} · {r.request.duration} min · Comparing the{" "}
          {time(r.best)} start with each alternative.
        </p>
        <div className="shift-control">
          <label className="row" htmlFor="shift">
            Hourly PM2.5 change
            <output htmlFor="shift">±{bound} µg/m³</output>
          </label>
          <input
            id="shift"
            aria-label="Hourly PM2.5 change"
            type="range"
            min="0"
            max="25"
            step="0.25"
            value={bound}
            aria-valuetext={
              "plus or minus " + bound + " micrograms per cubic metre"
            }
            onChange={(e) => setBound(e.target.valueAsNumber)}
          />
          <div className="row">
            <small>0 · Original</small>
            <small>±25 µg/m³</small>
          </div>
        </div>
        <div aria-live="polite" aria-atomic="true">
          {comparisons.map((item) => (
            <Outcome key={item.label} {...item} best={r.best} />
          ))}
        </div>
        <p className="assumption">
          <b>What-if test only.</b> Each hour can move up or down within your
          limit, down to zero. Both sessions use the same change for a shared
          hour. Weather stays fixed.
        </p>
        <small>
          These are hypothetical changes. They carry no probability and leave
          your recommendation unchanged.
        </small>
      </dialog>
    </>
  );
}
