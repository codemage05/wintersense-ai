import { test } from "node:test";
import assert from "node:assert/strict";
import { nearbyAnalysis } from "../sensitivity.js";

// Synthetic one-hour sessions. The later two share half an hour.
const at = (t) => "2026-12-19T" + t + ":00+05:30";
const best = { start: at("10:30"), end: at("11:30"), proxy: 2 };
const next = { start: at("11:00"), end: at("12:00"), proxy: 3 };
const preferred = { start: at("09:30"), end: at("10:30"), proxy: 6 };
const response = {
  status: "recommended",
  request: { max_pm25: null },
  best,
  nearby: [best, next],
  baselines: { preferred: { window: preferred } },
  series: [
    { start: at("09:30"), pm25: 6 },
    { start: at("10:30"), pm25: 2 },
    { start: at("11:30"), pm25: 4 },
  ],
};

test("zero change returns strict nominal leads and no reversals", () => {
  assert.deepEqual(nearbyAnalysis(response, 0), {
    qualifying: [best.start, next.start],
    challengers: [],
    minimum: 3,
    checked: 2,
  });
});

test("a tie does not count as a reversal or a guaranteed advantage", () => {
  assert.deepEqual(nearbyAnalysis(response, 1).challengers, []);
  assert.deepEqual(nearbyAnalysis(response, 1.5).qualifying, [best.start]);
  const none = nearbyAnalysis(response, 2);
  assert.deepEqual(none.qualifying, []);
  assert.equal(none.minimum, null);
  assert.deepEqual(none.challengers, [next.start]);
});

test("reject invalid slots, missing data and inapplicable requests", () => {
  const series = response.series.slice(0, -1);
  for (const invalid of [
    { status: "abstained" },
    { request: { max_pm25: 0 } },
    { baselines: {} },
    { baselines: { preferred: { window: best } } },
    { nearby: undefined },
    { nearby: [next] },
    { nearby: [best, best] },
    { nearby: [null] },
    { nearby: [best, { ...next, proxy: 1 }] },
    { nearby: [next, best] },
    { nearby: [best, { ...next, start: at("11:15") }] },
    { series },
    { series: [...series, null] },
    { series: [...series, { start: at("11:30"), pm25: null }] },
  ])
    assert.equal(nearbyAnalysis({ ...response, ...invalid }, 5), null);
});
