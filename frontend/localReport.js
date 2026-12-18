// Vite development server only. Never forward a user path or the full report.
import { readFile } from "node:fs/promises";
import { isDeepStrictEqual } from "node:util";

export function summary(data, reference) {
  const stats = data?.local_http;
  if (
    data?.runtime !== "SAM CLI local HTTP API, replay only" ||
    !Number.isFinite(Date.parse(data.measured_at)) ||
    !Array.isArray(data.cases) ||
    !data.cases.length ||
    !isDeepStrictEqual(data.cases, reference.cases) ||
    !isDeepStrictEqual(data.comparisons, reference.comparisons) ||
    data.cases_checked !== data.cases.length ||
    data.correct_recommendations !== reference.correct_recommendations ||
    data.correct_abstentions !== reference.correct_abstentions ||
    stats?.requests !== data.cases_checked * 3 ||
    !Number.isFinite(stats.p50_ms) ||
    !Number.isFinite(stats.p95_ms) ||
    stats.p50_ms < 0 ||
    stats.p95_ms < stats.p50_ms
  )
    return null;
  return {
    measuredAt: new Date(data.measured_at).toISOString(),
    cases: data.cases_checked,
    recommendations: data.correct_recommendations,
    abstentions: data.correct_abstentions,
    requests: stats.requests,
    median: stats.p50_ms,
    p95: stats.p95_ms,
    comparisons: reference.comparisons,
  };
}

export function localReport() {
  return {
    name: "wintersense-local-report",
    apply: "serve",
    configureServer(server) {
      server.middlewares.use(async (req, res, next) => {
        if (req.method !== "GET" || req.url !== "/__sam-benchmark")
          return next();
        res.setHeader("Content-Type", "application/json");
        res.setHeader("Cache-Control", "no-store");
        try {
          const [report, reference] = await Promise.all([
            readFile(
              new URL("../.aws-sam/sam-results.json", import.meta.url),
              "utf8",
            ),
            readFile(
              new URL("../evaluation/results.json", import.meta.url),
              "utf8",
            ),
          ]);
          const data = summary(JSON.parse(report), JSON.parse(reference));
          if (data) return res.end(JSON.stringify(data));
        } catch {
          // Missing or unreadable reports should never block the planner.
        }
        res.end("null");
      });
    },
  };
}
