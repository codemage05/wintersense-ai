import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { nearbyAnalysis, startLabels } from "../sensitivity.js";

const series = JSON.parse(
  readFileSync(
    new URL("../../backend/snapshots/1261481.json", import.meta.url),
  ),
).hours;

const time = (s) => "2026-12-18T" + s + ":00+05:30";

const best = {
  start: time("15:00"),
  end: time("16:30"),
  proxy: 51.75
};

const low = {
  start: time("15:30"),
  end: time("17:00"),
  proxy: 53.5
};

const pref = {
  start: time("07:00"),
  end: time("08:30"),
  proxy: 114.3
};

const nearby = {
  start: time("14:30"),
  end: time("16:00"),
  proxy: 52.05
};

const slot1445 = {
  start: time("14:45"),
  end: time("16:15"),
  proxy: 51.90
};

const response = {
  status: "recommended",

  request: {
    max_pm25: null
  },

  best: best,

  baselines: {
    preferred: {
      window: pref
    }
  },

  series: series,

  nearby: [nearby, slot1445, best, low]
};

test("Missing scheduling slots should not appear in nearby results", () => {

  const result = nearbyAnalysis(response, 5.5);

  // 1. Check whether the result exists
  assert.ok(result);

  // 2. Check whether exactly four candidates were examined
  assert.equal(result.checked, 4);

  // 3. Check the four qualifying timestamps in order
  assert.deepEqual(result.qualifying, [
    time("14:30"),
    time("14:45"),
    time("15:00"),
    time("15:30")
  ]);

  // 4. Check that 15:15 is missing
  assert.ok(!result.qualifying.includes(time("15:15")));

  // 5. Check the exact formatted output
  assert.equal(
    startLabels(result.qualifying),
    "14:30 · 14:45 · 15:00 · 15:30"
  );

});