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
const best = { start: time("15:00"), end: time("16:30"), proxy: 51.75 };
const low = { start: time("15:30"), end: time("17:00"), proxy: 53.5 };
const pref = { start: time("07:00"), end: time("08:30"), proxy: 114.3 };

test("Delhi morning advantage survives a hypothetical five-unit change", () => {
  assert.deepEqual(compareShift(best, pref, series, 5), {
    minimum: 47.55,
    maximum: 77.55,
    original: 62.55,
  });
});
test("Delhi afternoon comparison cancels the shared hour and can reverse", () => {
  assert.deepEqual(compareShift(best, low, series, 5), {
    minimum: -3.25,
    maximum: 6.75,
    original: 1.75,
  });
  assert.equal(compareShift(best, low, series, 1.75).minimum, 0);
  assert.equal(compareShift(best, low, series, 1.5).minimum, 0.25);
  assert.deepEqual(compareShift(best, low, series, 0), {
    minimum: 1.75,
    maximum: 1.75,
    original: 1.75,
  });
});
test("Delhi demonstration at ±5.5 keeps the morning margin but can reverse the afternoon pair", () => {
  assert.equal(compareShift(best, pref, series, 5.5).minimum, 46.05);
  assert.equal(compareShift(best, low, series, 5.5).minimum, -3.75);
});
test("A session compared with itself always ties", () => {
  assert.deepEqual(compareShift(best, best, series, 25), {
    minimum: 0,
    maximum: 0,
    original: 0,
  });
});
test("Invalid changes and incomplete or inconsistent data suppress a claim", () => {
  for (const bound of [-1, NaN, Infinity])
    assert.equal(compareShift(best, pref, series, bound), null);
  for (const pm25 of [null, undefined, NaN, -1, 1]) {
    const rows = series.map((h) =>
      h.start === "2026-12-18T10:00:00Z" ? { ...h, pm25 } : h,
    );
    assert.equal(compareShift(best, low, rows, 5), null);
  }
  assert.equal(compareShift(best, low, [series[0], ...series], 5), null);
  assert.equal(compareShift(best, low, [], 5), null);
  assert.equal(
    compareShift(best, { ...low, end: time("18:00") }, series, 5),
    null,
  );
});

// Separate oracle: score literal 15-minute cells for every endpoint combination.
// Include small concentrations to test the zero floor.
test("Analytic bounds agree with exhaustive quarter-hour scenarios", () => {
  const origin = Date.parse(time("05:30"));
  const stamp = (q) => new Date(origin + q * 900000).toISOString();
  const values = [0.1, 3, 9, 2.4];
  const rows = values.map((pm25, i) => ({ start: stamp(4 * i), pm25 }));
  for (const duration of [1, 3, 6, 9]) {
    const score = (i, pm) => {
      let sum = 0;
      for (let q = i; q < i + duration; q++) sum += pm[Math.floor(q / 4)] / 4;
      return sum;
    };
    const window = (i) => ({
      start: stamp(i),
      end: stamp(i + duration),
      proxy: score(i, values),
    });
    for (let i = 0; i <= 16 - duration; i++)
      for (let j = i + 1; j <= 16 - duration; j++)
        for (const delta of [0, 0.25, 5, 25]) {
          const gaps = Array.from({ length: 16 }, (_, mask) => {
            const pm = values.map((v, k) =>
              Math.max(0, v + (mask & (1 << k) ? delta : -delta)),
            );
            return score(j, pm) - score(i, pm);
          });
          const actual = compareShift(window(i), window(j), rows, delta);
          assert.ok(Math.abs(Math.min(...gaps) - actual.minimum) < 1e-6);
          assert.ok(Math.abs(Math.max(...gaps) - actual.maximum) < 1e-6);
        }
  }
});
