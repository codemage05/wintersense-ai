import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { compareShift } from "../sensitivity.js";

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

test("Delhi nearby start can beat the original recommendation under forecast changes", () => {

  // Compare recommended time against morning
  const morning = compareShift(best, pref, series, 0.5);

  // Compare against lowest starting pollution time
  const afternoon = compareShift(best, low, series, 0.5);

  // Compare against nearby 14:30 session
  const nearbyResult = compareShift(best, nearby, series, 0.5);

  // Verify that all comparisons returned valid results
  assert.ok(
    morning && afternoon && nearbyResult,
    "Expected all three comparisons to be valid"
  );

  // Morning remains worse than 15:00
  assert.equal(morning.minimum, 61.05);

  // 15:30 remains worse than 15:00
  assert.equal(afternoon.minimum, 1.25);

  // Originally 14:30 was worse by 0.30
  assert.equal(nearbyResult.original, 0.30);

  // Forecast changes can make 14:30 better by 0.20
  assert.equal(nearbyResult.minimum, -0.20);

});