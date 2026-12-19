// Pairwise sensitivity of the *difference* between two fixed sessions.
// An hourly change is shared by both sessions, even when they partly overlap.
const hour = 3600000;
const windowTimes = (w) => [Date.parse(w.start), Date.parse(w.end)];
const overlap = ([start, end], tick) =>
  Math.max(0, Math.min(end, tick + hour) - Math.max(start, tick)) / hour;

export function compareShift(chosen, other, series, bound) {
  if (
    !chosen ||
    !other ||
    !Array.isArray(series) ||
    !Number.isFinite(bound) ||
    bound < 0
  )
    return null;
  const a = windowTimes(chosen),
    b = windowTimes(other);
  const span = a[1] - a[0];
  if (!(span > 0) || span !== b[1] - b[0]) return null;
  let coveredA = 0,
    coveredB = 0,
    previous = -Infinity,
    scoreA = 0,
    scoreB = 0;
  let minimum = 0,
    maximum = 0;
  for (const row of series) {
    const t = Date.parse(row?.start);
    if (!Number.isFinite(t) || t < previous + hour) return null;
    previous = t;
    const u = overlap(a, t),
      v = overlap(b, t);
    if (!u && !v) continue;
    const pm = row.pm25;
    if (!Number.isFinite(pm) || pm < 0) return null;
    coveredA += u;
    coveredB += v;
    scoreA += u * pm;
    scoreB += v * pm;
    const coefficient = v - u;
    const lower = Math.max(0, pm - bound),
      upper = pm + bound;
    minimum += coefficient * (coefficient < 0 ? upper : lower);
    maximum += coefficient * (coefficient < 0 ? lower : upper);
  }
  // Fail closed if the returned series is incomplete or disagrees with the planner.
  if (
    coveredA * hour !== span ||
    coveredB * hour !== span ||
    !Number.isFinite(chosen.proxy) ||
    !Number.isFinite(other.proxy) ||
    Math.abs(scoreA - chosen.proxy) > 1e-6 ||
    Math.abs(scoreB - other.proxy) > 1e-6
  )
    return null;
  const round = (value) => Number(value.toFixed(6));
  return {
    minimum: round(minimum),
    maximum: round(maximum),
    original: round(scoreB - scoreA),
  };
}

// Keep the exact starts returned by the planner. A missing quarter hour
// can be infeasible, so never fill a gap or infer slots from the endpoints.
export function nearbyAnalysis(result, bound) {
  const { best, nearby, baselines, request, series, status } = result;
  const pref = baselines?.preferred?.window;
  if (
    status !== "recommended" ||
    request?.max_pm25 !== null ||
    !pref ||
    !best ||
    !(pref.proxy > best.proxy) ||
    !Array.isArray(nearby) ||
    !nearby.length ||
    nearby.length > 5
  )
    return null;

  const qualifying = [],
    challengers = [];
  let minimum = null,
    foundBest = false,
    previous = -Infinity;
  for (const slot of nearby) {
    const start = Date.parse(slot?.start);
    const offset = start - Date.parse(best.start);
    if (
      !Number.isFinite(offset) ||
      start <= previous ||
      Math.abs(offset) > hour / 2 ||
      offset % (hour / 4) !== 0 ||
      slot.proxy < best.proxy
    )
      return null;
    previous = start;
    const lead = compareShift(slot, pref, series, bound);
    const challenge = compareShift(best, slot, series, bound);
    if (!lead || !challenge) return null;
    if (offset === 0) foundBest = true;
    if (lead.minimum > 0) {
      qualifying.push(slot.start);
      minimum =
        minimum === null ? lead.minimum : Math.min(minimum, lead.minimum);
    }
    if (challenge.minimum < 0) challengers.push(slot.start);
  }
  return foundBest
    ? { qualifying, challengers, minimum, checked: nearby.length }
    : null;
}

export function startLabels(starts) {
  return starts.map((start) => start.slice(11, 16)).join(" · ");
}
