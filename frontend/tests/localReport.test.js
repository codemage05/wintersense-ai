import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { summary } from "../localReport.js";

const reference = JSON.parse(
  readFileSync(new URL("../../evaluation/results.json", import.meta.url)),
);
const sample = () => ({
  ...structuredClone(reference),
  runtime: "SAM CLI local HTTP API, replay only",
});

test("Projection keeps only matched aggregate measurements", () => {
  const output = summary(
    {
      ...sample(),
      extra: "private",
      local_http: {
        requests: 288,
        p50_ms: 12.3,
        p95_ms: 34.5,
        traces: "private",
      },
    },
    reference,
  );
  assert.equal(output.cases, 96);
  assert.equal(output.median, 12.3);
  assert.equal(output.p95, 34.5);
  assert.equal(output.comparisons.lowest_start.strictly_lower, 20);
  assert.ok(!JSON.stringify(output).includes("private"));
  assert.equal(output.cases instanceof Array, false);
});
test("No report for a missing or wrong run, changed decision, or inconsistent timing", () => {
  assert.equal(summary(null, reference), null);
  assert.equal(summary(reference, reference), null);
  for (const modify of [
    (x) => (x.cases[0].answer = null),
    (x) => (x.cases_checked = 95),
    (x) => (x.comparisons.preferred.strictly_lower = 1),
    (x) => (x.correct_abstentions = 0),
    (x) => (x.measured_at = "invalid"),
    (x) => (x.local_http.p50_ms = -1),
    (x) => (x.local_http.p95_ms = 0),
    (x) => (x.local_http.requests = 100),
  ]) {
    const changed = sample();
    modify(changed);
    assert.equal(summary(changed, reference), null);
  }
});
