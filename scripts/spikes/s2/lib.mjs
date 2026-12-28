// Spike S-2 (E4-0): the pure half of the measurement harness. No I/O, no clock, no process access:
// thresholds with their source, parsers for the az answers and the harness's own trace, percentiles,
// verdicts, redaction and the results-file shape. measure.mjs wires the effects; s2.test.mjs runs every
// function here offline over the recorded synthetic samples in samples/.
//
// The record is the AgentFabrikken platform's delivery/cotraining/ (read only from this repository). A
// threshold whose status is 'stated' quotes it; 'proposed' means the record states none and the number is
// an open question for David (docs/DECISIONS.md, W8 decisions (slice wp4-spike-s2-hosted)), never decided
// here. The runbook is docs/spikes/S-2.md.

// Hard caps on what one run may start (cost and cleanup, docs/spikes/S-2.md "Cost note").
export const MAX_TRIALS = 50;
// The hold stays 600 s below the spike route's own cap (spike_s2_connection_max_seconds = 10800,
// services/api/cotraining/settings.py:164): the server's timer starts at accept, before hold-start, and the
// last beat, its echo timeout and the final probe must still fall inside it, so the route's cap never ends a
// hold the harness counts (docs/spikes/S-2.md, step 7).
export const MAX_HOLD_SECONDS = 10200;
export const MAX_IDLE_SECONDS = 900;
// An execution may be stamped a little before the storage clock says the message became visible (two
// services' clocks): an execution this many seconds early still matches the trial.
export const MATCH_SLACK_SECONDS = 2;
// The moment lead (moment_wake_lead_seconds, TECH-SPEC:120) and the synthetic heartbeat the product
// socket will send (ws_heartbeat_seconds, TECH-SPEC:128). The harness's own copies: a script is not the
// API package and cannot import cotraining.settings.
export const MOMENT_LEAD_SECONDS = 90;
export const WS_HEARTBEAT_SECONDS = 25;
export const MOMENT_TRIALS_REQUIRED = 50;
export const SYNTHETIC_PREFIX = 'synthetic-s2:';

const ARCH = 'design/ARCH-EVALUATION.md:151';

/**
 * What S-2 must show. `compare` is how `verdictFor` reads an observed value against `threshold`:
 * 'le' (at most), 'ge' (at least), 'true' (must hold), or null (no verdict: report-only or not measured
 * here). `status` is 'stated' (the record gives the number) or 'proposed' (it does not).
 */
export const THRESHOLDS = Object.freeze([
  {
    id: 'job-moment-lead',
    question: 'The moment job starts inside the 90 s lead from a delayed queue message (every trial)',
    threshold: 90,
    unit: 's',
    compare: 'le',
    status: 'stated',
    source: ARCH,
    quote: 'Does a Container Apps job start inside the 90 s lead from a delayed queue message',
  },
  {
    id: 'job-moment-fires',
    question: '50 of 50 trials fire within 15 s of the drawn second (lateness after visible + 90 s)',
    threshold: 15,
    unit: 's',
    compare: 'le',
    status: 'stated',
    source: ARCH,
    quote: '50 fires within 15 s of the drawn second',
    note:
      'How the 90 s lead and the 15 s tolerance combine is not stated: the combination is proposed (open question 2). ' +
      'Under this proposal lateness is max(0, latency - 90 s) and job-moment-lead already fails any latency above 90 s, ' +
      'so this row cannot fail while job-moment-lead passes: it is implied by the lead row and adds the 50-of-50 count only.',
  },
  {
    id: 'job-media-start',
    question: 'The media job starts within 90 s of its queue message becoming visible (every trial)',
    threshold: 90,
    unit: 's',
    compare: 'le',
    status: 'proposed',
    source: 'none: the record states no threshold for the media job',
    quote: '',
  },
  {
    id: 'ws-survives-2h',
    question: 'An open socket with a 25 s synthetic heartbeat survives 7200 s and the api keeps at least 1 replica throughout, with no HTTP traffic',
    threshold: 7200,
    unit: 's',
    compare: 'ge',
    status: 'stated',
    source: `${ARCH}; design/ARCHITECTURE.md:94`,
    quote: 'WebSocket survives 2 h',
    quote2: 'an open WebSocket keeps the replica up (S-2)',
  },
  {
    id: 'ws-idle',
    question: 'With no application frame, the socket survives each idle period (60, 180, 300, 900 s) and then echoes',
    threshold: true,
    unit: 'bool',
    compare: 'true',
    status: 'proposed',
    source: 'none: the record states no idle-period figure',
    quote: '',
  },
  {
    id: 'ws-cold-first-echo',
    question: 'From 0 api replicas, the first echo arrives within 30 s of the connect call',
    threshold: 30,
    unit: 's',
    compare: 'le',
    status: 'proposed',
    source: 'none: the record states no scale-from-zero connect time',
    quote: '',
  },
  {
    id: 'pull-time',
    question: 'GHCR image pull duration on a cold start',
    threshold: null,
    unit: 's',
    compare: null,
    status: 'proposed',
    source: 'none: the record states no pull-time threshold (report only)',
    quote: '',
  },
  {
    id: 'pull-allowance',
    question: 'Projected monthly image transfer (pulls per execution x executions per month x image MB) stays inside the GHCR allowance',
    threshold: null,
    unit: 'GB',
    compare: 'le',
    status: 'stated',
    source: `${ARCH}; COST.md:41`,
    quote: "image pulls per job execution counted against GHCR's private-package transfer allowance",
    note: 'COST.md:41 marks the allowance figure VERIFY: the verdict needs David\'s figure (--allowance-gb).',
  },
  {
    id: 'snap-p90',
    question: 'The live snap is visible to the partner within 10 s at p90 on Wi-Fi',
    threshold: 10,
    unit: 's',
    compare: null,
    status: 'stated',
    source: ARCH,
    quote: 'p90 under 10 s',
    note: 'Needs devices, the dual-capture module and push (D6): not measured by this harness.',
  },
]);

export const RESULTS = Object.freeze(['pass', 'fail', 'not-measured', 'needs-allowance', 'report-only']);

/** The threshold with `id`, merged with an override of its number (proposed thresholds only). */
export function thresholdFor(id, overrides = {}) {
  const base = THRESHOLDS.find((t) => t.id === id);
  if (!base) throw new Error(`unknown threshold ${id}`);
  if (Object.hasOwn(overrides, id)) {
    if (base.status !== 'proposed') throw new Error(`threshold ${id} is stated by the record and cannot be overridden`);
    return { ...base, threshold: overrides[id] };
  }
  return base;
}

/** Seconds between two ISO instants (b - a), or null when either is missing or unparseable. */
export function secondsBetween(a, b) {
  const ta = Date.parse(a ?? '');
  const tb = Date.parse(b ?? '');
  if (Number.isNaN(ta) || Number.isNaN(tb)) return null;
  return (tb - ta) / 1000;
}

/** Nearest-rank percentile of `values` (p in 0..100); null for an empty list. */
export function percentile(values, p) {
  const xs = values.filter((v) => typeof v === 'number' && Number.isFinite(v)).sort((a, b) => a - b);
  if (xs.length === 0) return null;
  const rank = Math.max(1, Math.ceil((p / 100) * xs.length));
  return xs[Math.min(rank, xs.length) - 1];
}

/** One observed value against one threshold: pass | fail | not-measured | report-only. */
export function verdictFor(threshold, observed) {
  if (threshold.compare === null) return threshold.id === 'snap-p90' ? 'not-measured' : 'report-only';
  if (observed === null || observed === undefined) return 'not-measured';
  if (threshold.compare === 'le') return observed <= threshold.threshold ? 'pass' : 'fail';
  if (threshold.compare === 'ge') return observed >= threshold.threshold ? 'pass' : 'fail';
  if (threshold.compare === 'true') return observed === true ? 'pass' : 'fail';
  throw new Error(`unknown comparison ${threshold.compare}`);
}

function row(threshold, result, observed, extra = {}) {
  return {
    id: threshold.id,
    result,
    observed,
    threshold: threshold.threshold,
    unit: threshold.unit,
    status: threshold.status,
    source: threshold.source,
    ...extra,
  };
}

// ---------------------------------------------------------------------------------------------------------
// Parsers for the az answers (JSON, -o json). Tolerant of a field at the top level or under `properties`.

/** `az storage message put` answer -> { id, popReceipt, timeNextVisible, insertionTime }. */
export function parseQueuePut(json) {
  const o = typeof json === 'string' ? JSON.parse(json) : json;
  const one = Array.isArray(o) ? o[0] : o;
  if (!one || !one.id || !one.timeNextVisible) throw new Error('queue put answer has no id or timeNextVisible');
  return { id: one.id, popReceipt: one.popReceipt ?? null, timeNextVisible: one.timeNextVisible, insertionTime: one.insertionTime ?? null };
}

/** `az containerapp job execution list` answer -> [{ name, startTime, status }], sorted by start. */
export function parseExecutions(json) {
  const o = typeof json === 'string' ? JSON.parse(json) : json;
  const list = Array.isArray(o) ? o : Array.isArray(o?.value) ? o.value : [];
  return list
    .map((e) => ({
      name: e.name ?? null,
      startTime: e.properties?.startTime ?? e.startTime ?? null,
      status: e.properties?.status ?? e.status ?? null,
    }))
    .filter((e) => e.name && e.startTime && !Number.isNaN(Date.parse(e.startTime)))
    .sort((a, b) => Date.parse(a.startTime) - Date.parse(b.startTime));
}

/**
 * The first execution, in start order, that started no earlier than the trial's message became visible
 * (less MATCH_SLACK_SECONDS), before `notAfter` (an ISO time: the next trial's message, when known) and is
 * not in `used` (names already matched). Null when none.
 */
export function matchTrial(trial, executions, used = new Set(), notAfter = null) {
  const visible = Date.parse(trial.timeNextVisible);
  const limit = notAfter ? Date.parse(notAfter) : Infinity;
  for (const e of executions) {
    if (used.has(e.name)) continue;
    const start = Date.parse(e.startTime);
    if (start >= limit) break;
    if (start >= visible - MATCH_SLACK_SECONDS * 1000) return e;
  }
  return null;
}

/**
 * Executions that started after the trial's message was put but before it became visible (each less
 * MATCH_SLACK_SECONDS): an early start, as when the queue scaler counts a message that is not yet visible.
 * Such an execution is never matched to the trial; it is reported on its own (`earlyStarts`) and stopped by
 * the trial's cleanup. Empty when the trial has no insertion time.
 */
export function earlyStarts(trial, executions) {
  const inserted = Date.parse(trial.insertionTime ?? '');
  const visible = Date.parse(trial.timeNextVisible ?? '');
  if (Number.isNaN(inserted) || Number.isNaN(visible)) return [];
  const from = inserted - MATCH_SLACK_SECONDS * 1000;
  const until = visible - MATCH_SLACK_SECONDS * 1000;
  return executions.filter((e) => {
    const start = Date.parse(e.startTime);
    return start >= from && start < until;
  });
}

/**
 * Executions in the trial's window (started at or after its put, less MATCH_SLACK_SECONDS; any status) that the
 * trial did not start: neither its match, nor one of its early starts, nor in `used` (an earlier trial's match or
 * early start). Those three classes cover every execution of the job since the put that the measurement started,
 * so the rest are another trigger's (review F-m1: precondition 4 broken), and the trial is not measured. A trial
 * with no match yet (an error, Ctrl-C, or no execution in time) keeps the execution `matchTrial` would pick as its
 * possible own, so its late start never turns a failed trial into an unmeasured one. Empty when the trial has no
 * put time.
 */
export function foreignExecutions(trial, executions, used = new Set()) {
  const from = Date.parse(trial.insertionTime ?? trial.timeNextVisible ?? '') - MATCH_SLACK_SECONDS * 1000;
  if (Number.isNaN(from)) return [];
  const own = new Set(used);
  for (const x of trial.earlyStarts ?? []) own.add(x.name);
  const match = trial.execution ?? (trial.timeNextVisible ? matchTrial(trial, executions, own) : null);
  if (match) own.add(match.name);
  return executions.filter((e) => !own.has(e.name) && Date.parse(e.startTime) >= from);
}

/** Matches every trial (in order) against one execution list; each execution matches one trial at most. */
export function matchTrials(trials, executions) {
  const used = new Set();
  return trials.map((t, i) => {
    const next = trials[i + 1];
    const e = t.execution ?? matchTrial(t, executions, used, next ? next.insertionTime ?? null : null);
    if (e) used.add(e.name);
    return { ...t, execution: e ?? null };
  });
}

// Review F-m1 (RT4): a row is a pull row on the query's own test (`contains 'pull'`, a case-insensitive
// substring), so no row the query returns for a pull is dropped here. A failed pull ("Failed to pull image",
// ErrImagePull, ImagePullBackOff) is its own kind and is tried first, so a failure never reads as a pull.
const PULL_LINE = /pull/i;
const FAILED_PULL = /\b(?:fail(?:ed|s|ure)?|error)\b|ErrImagePull|ImagePullBackOff|\bback-?off\b/i;
const PULLED = /\b(?:successfully\s+)?pulled\b/i;
// Review RT21: the kubelet writes a pull's duration as a Go duration (time.Duration.String(): 850ms, 7.25s,
// 1m2.5s, 1h0m5s), so a pull of a minute or more is `in 1m2.5s`. One duration is one or more <number><unit>
// parts and nothing else up to a space, the end or punctuation; `ms` is tried before `m`.
const GO_DURATION = /\bin\s+((?:\d+(?:\.\d+)?(?:ns|us|µs|μs|ms|h|m|s))+)(?=$|[\s,.;:()[\]'"])/i;
const GO_PART = /(\d+(?:\.\d+)?)(ns|us|µs|μs|ms|h|m|s)/gi;
const GO_UNIT_SECONDS = { h: 3600, m: 60, s: 1, ms: 1e-3, us: 1e-6, 'µs': 1e-6, 'μs': 1e-6, ns: 1e-9 };

/**
 * The seconds of the first `in <Go duration>` in a log line (`in 1m3.5s` -> 63.5, `in 6800ms` -> 6.8), or null
 * when no `in` is followed by a whole Go duration (`in 1m3.5x` reads null, never 60).
 */
export function goDurationSeconds(text) {
  const m = GO_DURATION.exec(`${text ?? ''}`);
  if (!m) return null;
  let total = 0;
  for (const [, n, unit] of m[1].matchAll(GO_PART)) total += Number(n) * GO_UNIT_SECONDS[unit.toLowerCase()];
  return Math.round(total * 1e9) / 1e9;
}

/**
 * Container Apps system-log rows (from `az monitor log-analytics query`) -> pull events
 * [{ time, execution, job, kind: 'failed'|'pulled'|'pulling'|'unparsed', seconds }]. Every row whose line
 * contains `pull` (the query's filter) is kept: a failed pull reads 'failed' (tried first), a completed pull
 * 'pulled', an attempt's start ('Pulling image') 'pulling', a line of none of the three shapes 'unparsed', and a
 * pulled line whose duration cannot be read keeps `seconds: null`. A row with no `pull` is dropped. Only
 * 'pulled' rows of a measured job count as pulls in pullsVerdicts: a 'pulling' row is an attempt's start, never
 * a completed pull (review F-M2).
 */
export function parsePullRows(rows) {
  const list = typeof rows === 'string' ? JSON.parse(rows) : rows;
  const out = [];
  for (const r of Array.isArray(list) ? list : []) {
    const text = `${r.Log_s ?? r.Log ?? r.message ?? r.Message ?? ''}`;
    if (!PULL_LINE.test(text)) continue;
    const execution = r.ExecutionName_s || r.ContainerGroupName_s || r.ReplicaName_s || r.JobName_s || r.ContainerAppName_s || null;
    // `job` is set only for a job's pull, so an api replica's pull never counts as a job execution's.
    const job = r.JobName_s || null;
    const time = r.TimeGenerated ?? r.time ?? null;
    let kind = 'unparsed';
    let seconds = null;
    if (FAILED_PULL.test(text)) {
      kind = 'failed';
    } else if (PULLED.test(text)) {
      kind = 'pulled';
      seconds = goDurationSeconds(text);
    } else if (/\bpulling\b/i.test(text)) {
      kind = 'pulling';
    }
    out.push({ time, execution, job, kind, seconds });
  }
  return out;
}

/**
 * The ws command's own trace -> a summary. Events carry `t` (seconds on the harness's monotonic clock) and
 * `phase` ('cold' | 'idle' | 'hold'):
 *   { type: 'replicas', count }           an az replica count sample
 *   { type: 'connect' }                   the connect call
 *   { type: 'echo' }                      an echo of a synthetic frame arrived
 *   { type: 'close', code, reason }       the socket closed (any side)
 *   { type: 'idle-result', idleSeconds, echoed, code, openFailed? }
 *   { type: 'open-failed', reason, code, error }  the connect did not open (timeout or close before open)
 *   { type: 'error', error }               the socket's error event (its message, when it has one)
 *   { type: 'echo-missed', beat }          a hold heartbeat or the final probe got no echo in time
 *   { type: 'hold-start', targetSeconds } / { type: 'hold-end' }
 * The harness writes hold-end only after a final probe echoed. A missed echo in the hold is a drop, as a
 * close is: the ingress may drop a socket silently, with no close frame.
 */
export function parseWsTrace(events) {
  const ev = Array.isArray(events) ? events : [];
  const inPhase = (p) => ev.filter((e) => e.phase === p);

  const cold = inPhase('cold');
  const firstConnect = cold.find((e) => e.type === 'connect');
  const zeroBefore = firstConnect ? cold.some((e) => e.type === 'replicas' && e.count === 0 && e.t <= firstConnect.t) : false;
  const firstEcho = firstConnect ? cold.find((e) => e.type === 'echo' && e.t >= firstConnect.t) : undefined;
  const openFailed = cold.find((e) => e.type === 'open-failed');
  const coldSummary = {
    fromZero: zeroBefore,
    firstEchoSeconds: firstConnect && firstEcho ? round(firstEcho.t - firstConnect.t) : null,
  };
  if (openFailed) coldSummary.openFailed = { reason: openFailed.reason ?? null, code: openFailed.code ?? null, error: openFailed.error ?? null };

  const idle = inPhase('idle')
    .filter((e) => e.type === 'idle-result')
    .map((e) => ({ idleSeconds: e.idleSeconds, echoed: e.echoed === true, code: e.code ?? null, ...(e.openFailed ? { openFailed: true } : {}) }));

  const hold = inPhase('hold');
  const start = hold.find((e) => e.type === 'hold-start');
  const end = hold.find((e) => e.type === 'hold-end');
  // A close after hold-end is the harness's own; only a close before it ends the hold.
  const closes = hold
    .filter((e) => e.type === 'close' && (!end || e.t < end.t))
    .map((e) => ({ t: e.t, code: e.code ?? null, reason: e.reason ?? '' }));
  const missed = hold.filter((e) => e.type === 'echo-missed' && (!end || e.t < end.t)).map((e) => ({ t: e.t, beat: e.beat ?? null }));
  const counts = hold.filter((e) => e.type === 'replicas' && typeof e.count === 'number').map((e) => e.count);
  const drops = [...closes, ...missed].map((e) => e.t);
  const stopAt = drops.length ? Math.min(...drops) : end ? end.t : null;
  const holdSummary = start
    ? {
        targetSeconds: start.targetSeconds ?? null,
        heldSeconds: stopAt === null ? null : round(stopAt - start.t),
        closes,
        missedEchoes: missed,
        minReplicas: counts.length ? Math.min(...counts) : null,
        replicaSamples: counts.length,
      }
    : null;

  return { cold: coldSummary, idle, hold: holdSummary };
}

function round(x) {
  return Math.round(x * 1000) / 1000;
}

// ---------------------------------------------------------------------------------------------------------
// Verdicts per command.

/**
 * Job trials -> verdict rows. A trial is { n, timeNextVisible, execution: { name, startTime } | null,
 * interrupted?, foreignExecution? }. A trial with no matched execution is a failed trial, never a skipped one; a
 * trial cut by Ctrl-C before its match (`interrupted: true`, review RT22) was never measured: it is left out of
 * every row and counted in `interruptedTrials`, and a run of interrupted trials only reads not-measured. A trial
 * whose window held an execution it did not start (`foreignExecution: true`, review F-m1: another trigger of the
 * job, so its match may be the stranger) is treated the same and counted in `foreignTrials` (a trial that is both
 * counts once, as interrupted). A foreign trial that errored stays in the rows as a failed trial (rework round 2,
 * F-m1): an az error is a failure whatever else the window held, and is never hidden as an unmeasured trial.
 */
export function jobsVerdicts(trials, { job, overrides = {} } = {}) {
  const all = Array.isArray(trials) ? trials : [];
  const leftOutForeign = (t) => t?.foreignExecution === true && t?.interrupted !== true && !t?.error;
  const list = all.filter((t) => t?.interrupted !== true && !leftOutForeign(t));
  const interruptedTrials = all.filter((t) => t?.interrupted === true).length;
  const foreignTrials = all.filter(leftOutForeign).length;
  const latencies = list.map((t) => (t.execution ? secondsBetween(t.timeNextVisible, t.execution.startTime) : null));
  const stats = summary(latencies.filter((x) => x !== null));
  if (job === 'media') {
    const th = thresholdFor('job-media-start', overrides);
    return [trialsRow(th, list, latencies, stats, interruptedTrials, foreignTrials)];
  }
  if (job !== 'moment') throw new Error(`unknown job ${job}`);
  const lead = thresholdFor('job-moment-lead', overrides);
  const fires = thresholdFor('job-moment-fires', overrides);
  const lateness = latencies.map((l) => (l === null ? null : Math.max(0, l - MOMENT_LEAD_SECONDS)));
  const leadRow = trialsRow(lead, list, latencies, stats, interruptedTrials, foreignTrials);
  const fireFails = lateness.filter((l) => l === null || verdictFor(fires, l) === 'fail').length;
  let firesResult;
  if (list.length === 0) firesResult = 'not-measured';
  else if (fireFails > 0) firesResult = 'fail';
  else if (list.length < MOMENT_TRIALS_REQUIRED) firesResult = 'not-measured';
  else firesResult = 'pass';
  const nonNull = lateness.filter((l) => l !== null);
  const firesRow = row(fires, firesResult, nonNull.length ? Math.max(...nonNull) : null, {
    trials: list.length,
    trialsRequired: MOMENT_TRIALS_REQUIRED,
    failedTrials: fireFails,
    interruptedTrials,
    foreignTrials,
  });
  return [leadRow, firesRow];
}

function trialsRow(th, list, latencies, stats, interruptedTrials, foreignTrials) {
  const perTrial = latencies.map((l) => (l === null ? 'fail' : verdictFor(th, l)));
  const failedTrials = perTrial.filter((v) => v === 'fail').length;
  const unmatched = latencies.filter((l) => l === null).length;
  // An errored trial (an az failure stopped the run in it) has no execution, so it is unmatched and failed.
  const errored = list.filter((t) => t.error).length;
  const earlyStartTrials = list.filter((t) => Array.isArray(t.earlyStarts) && t.earlyStarts.length > 0).length;
  const result = list.length === 0 ? 'not-measured' : failedTrials > 0 ? 'fail' : 'pass';
  const extra = { trials: list.length, failedTrials, unmatched, errored, interruptedTrials, foreignTrials, earlyStartTrials, p50: stats.p50, p90: stats.p90 };
  if (foreignTrials > 0) {
    extra.foreignNote =
      `${foreignTrials} trial(s) saw an execution in the trial window that the trial did not start (another trigger of ` +
      'the job, docs/spikes/S-2.md precondition 4): left out of this row; rerun them.';
  }
  if (earlyStartTrials > 0) {
    extra.earlyStartNote =
      `${earlyStartTrials} trial(s) started an execution before the message was visible: the scaler may count a ` +
      'delayed message (docs/spikes/S-2.md, What is VERIFY). Those executions are not matched and were stopped.';
  }
  return row(th, result, stats.max, extra);
}

function summary(values) {
  return {
    p50: percentile(values, 50),
    p90: percentile(values, 90),
    max: values.length ? Math.max(...values) : null,
  };
}

/** A ws trace summary (parseWsTrace) -> verdict rows. */
export function wsVerdicts(s, { overrides = {} } = {}) {
  const survives = thresholdFor('ws-survives-2h', overrides);
  const idle = thresholdFor('ws-idle', overrides);
  const cold = thresholdFor('ws-cold-first-echo', overrides);
  const out = [];

  const h = s?.hold;
  let holdResult;
  if (!h || h.heldSeconds === null) holdResult = 'not-measured';
  else if (h.closes.length > 0 || (h.missedEchoes ?? []).length > 0) holdResult = 'fail';
  else if (h.minReplicas !== null && h.minReplicas < 1) holdResult = 'fail';
  else if (verdictFor(survives, h.heldSeconds) === 'fail') holdResult = 'not-measured';
  else if (h.minReplicas === null) holdResult = 'not-measured';
  else holdResult = 'pass';
  out.push(
    row(survives, holdResult, h ? h.heldSeconds : null, h ? { closes: h.closes, missedEchoes: h.missedEchoes ?? [], minReplicas: h.minReplicas } : {}),
  );

  const periods = s?.idle ?? [];
  const allEchoed = periods.length ? periods.every((p) => p.echoed) : null;
  out.push(row(idle, verdictFor(idle, allEchoed), allEchoed, { periods }));

  const c = s?.cold;
  let coldResult;
  if (!c || !c.fromZero) coldResult = 'not-measured';
  else if (c.firstEchoSeconds === null) coldResult = 'fail';
  else coldResult = verdictFor(cold, c.firstEchoSeconds);
  out.push(
    row(cold, coldResult, c ? c.firstEchoSeconds : null, { fromZero: c ? c.fromZero : false, ...(c?.openFailed ? { openFailed: c.openFailed } : {}) }),
  );
  return out;
}

/**
 * Job executions the jobs results files record: every matched execution and every early start, by name.
 * The denominator of pulls per execution, so that an execution that reused a cached image counts too.
 */
export function executionsFromJobsResults(resultsList) {
  const names = new Set();
  for (const r of Array.isArray(resultsList) ? resultsList : []) {
    if (r?.kind !== 'jobs') throw new Error('--jobs-in takes a jobs results file');
    for (const t of r.measurements?.trials ?? []) {
      if (t.execution?.name) names.add(t.execution.name);
      for (const e of t.earlyStarts ?? []) if (e?.name) names.add(e.name);
    }
  }
  return names.size;
}

/** The jobs the jobs results files measured (each file's params.job) as app names: the jobs whose pulls count. */
export function jobNamesFromJobsResults(resultsList) {
  const names = new Set();
  for (const r of Array.isArray(resultsList) ? resultsList : []) {
    if (r?.kind !== 'jobs') throw new Error('--jobs-in takes a jobs results file');
    if (r.params?.job) names.add(`caj-cotraining-${r.params.job}`);
  }
  return [...names].sort();
}

// When a pulls results file names no jobs, the two jobs S-2 measures: never every job, so the tick's pulls
// can never count against the moment and media executions.
export const MEASURED_JOBS = Object.freeze(['caj-cotraining-media', 'caj-cotraining-moment']);

/**
 * Pull events (parsePullRows) -> verdict rows. `inputs` may carry executions (job executions in the window,
 * from the jobs results files: executionsFromJobsResults), imageMb, allowanceGb and executionsPerMonth; pulls
 * per execution needs `executions`, and the allowance verdict needs all four. Only the measured jobs' pulls
 * (`inputs.jobs`, from jobNamesFromJobsResults; MEASURED_JOBS when absent) count against the executions,
 * because the denominator counts only their executions: the tick's and the api's pulls never do. The pull
 * time covers every pull.
 */
export function pullsVerdicts(events, inputs = {}) {
  const list = Array.isArray(events) ? events : [];
  const timeTh = thresholdFor('pull-time');
  const allowTh = thresholdFor('pull-allowance');
  const snapTh = thresholdFor('snap-p90');
  const seconds = list.filter((e) => e.kind === 'pulled' && typeof e.seconds === 'number').map((e) => e.seconds);
  const measured = new Set(Array.isArray(inputs.jobs) && inputs.jobs.length ? inputs.jobs : MEASURED_JOBS);
  // Only a completed pull counts (review F-M2, RT19): a 'pulled' row. A 'pulling' row is an attempt's start (the
  // kubelet writes it before both a success and a failure) and a 'failed' row is its failure, so neither is a
  // pull: a window of failed pulls alone, or of Pulling lines alone, has no completed pull and reads
  // not-measured. A retried pull (Pulling, Failed, Pulling, Pulled) counts once.
  const jobRows = list.filter((e) => e.job && measured.has(e.job));
  const pulls = jobRows.filter((e) => e.kind === 'pulled').length;
  const startedPulls = jobRows.filter((e) => e.kind === 'pulling').length;
  const failedPulls = jobRows.filter((e) => e.kind === 'failed').length;
  const executions = typeof inputs.executions === 'number' && Number.isFinite(inputs.executions) ? inputs.executions : null;
  const unparsed = list.filter((e) => e.kind === 'unparsed' || (e.kind === 'pulled' && e.seconds === null)).length;
  const failed = list.filter((e) => e.kind === 'failed').length;
  const stats = summary(seconds);
  const out = [];
  out.push(row(timeTh, list.length ? 'report-only' : 'not-measured', stats.max, { p50: stats.p50, p90: stats.p90, samples: seconds.length, unparsed, failed }));

  // No completed pull of a measured job (an empty query answer, a filter that matched nothing, only the tick's or
  // the api's pulls, or failed and started attempts alone): pulls per execution was never observed, so it is not
  // 0 and the allowance cannot pass on it (review RT2, F-M2). Executions that all reused a cached image read the
  // same way: the runbook says to check that the window held at least one cold pull.
  const noJobPulls = pulls === 0;
  const pullsPerExecution = executions && !noJobPulls ? pulls / executions : null;
  let allowExtra = {};
  if (executions === null) allowExtra = { note: 'pulls per execution needs the jobs results files (--jobs-in)' };
  else if (executions && noJobPulls) {
    allowExtra = {
      note: `no completed pull of a measured job (${[...measured].sort().join(', ')}) in the window (${failedPulls} failed, ${startedPulls} started): pulls per execution not measured`,
    };
  }
  const { imageMb, allowanceGb, executionsPerMonth } = inputs;
  const complete = [imageMb, allowanceGb, executionsPerMonth].every((x) => typeof x === 'number' && Number.isFinite(x));
  let allowResult;
  let projectedGb = null;
  if (pullsPerExecution === null) allowResult = 'not-measured';
  else if (!complete) allowResult = 'needs-allowance';
  else {
    projectedGb = round((pullsPerExecution * executionsPerMonth * imageMb) / 1024);
    allowResult = verdictFor({ ...allowTh, threshold: allowanceGb }, projectedGb);
  }
  out.push(
    row({ ...allowTh, threshold: complete ? allowanceGb : null }, allowResult, projectedGb, {
      pulls,
      startedPulls,
      failedPulls,
      executions,
      pullsPerExecution: pullsPerExecution === null ? null : round(pullsPerExecution),
      ...allowExtra,
    }),
  );
  out.push(row(snapTh, verdictFor(snapTh, null), null));
  return out;
}

/** Recomputes a results file's verdicts from its measurements (the `verdict` command; offline). */
export function recomputeVerdicts(results) {
  const p = results.params ?? {};
  const overrides = p.overrides ?? {};
  if (results.kind === 'jobs') return jobsVerdicts(results.measurements?.trials, { job: p.job, overrides });
  if (results.kind === 'ws') return wsVerdicts(parseWsTrace(results.measurements?.events), { overrides });
  if (results.kind === 'pulls') return pullsVerdicts(results.measurements?.pulls, p);
  throw new Error(`unknown results kind ${results.kind}`);
}

// ---------------------------------------------------------------------------------------------------------
// Safety: what is written to disk is redacted and then checked.

const GUID = /\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi;
const STORAGE = /\bstcotraining[a-z0-9]+\b/g;
const API_HOST = /\b[a-z0-9.-]+\.azurecontainerapps\.io\b/gi;
const POP_RECEIPT = /("popReceipt"\s*:\s*)"[^"]*"/g;
// An email-shaped value anywhere (az account show's user.name is the signed-in address): personal data, never
// written. Applied after the other passes, so a host or receipt placeholder is never read as a domain.
const EMAIL_SHAPE = '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\\.[A-Za-z0-9-]+)+';
const EMAIL = new RegExp(EMAIL_SHAPE, 'g');

/** Replaces GUIDs, the storage account name, the api host, pop receipts and email addresses with placeholders. */
export function redact(text) {
  return `${text}`
    .replace(POP_RECEIPT, '$1"<pop-receipt>"')
    .replace(GUID, '<guid>')
    .replace(STORAGE, '<storage>')
    .replace(API_HOST, '<api-host>')
    .replace(EMAIL, '<email>');
}

// Each shape with its name; the name, never the matched text, goes in an error or a refused file. No name
// matches any shape, so a refused file that records the name passes the check.
const FORBIDDEN = [
  ['token', /eyJ[A-Za-z0-9_-]{10,}/],
  ['account-key', /AccountKey=/i],
  ['sas', /SharedAccessSignature/i],
  ['sig', /[?&]sig=/i],
  ['connection-string', /DefaultEndpointsProtocol/i],
  ['passwd', /password/i],
  // The second line of defence behind redact: an email that bypassed it (a direct caller) is refused.
  ['email', new RegExp(EMAIL_SHAPE)],
];

/**
 * Throws when `text` holds anything shaped like a token, key, signature, connection string or email address.
 * The error's `pattern` is the shape's name; its message names the shape, never the matched text.
 */
export function assertClean(text) {
  for (const [name, re] of FORBIDDEN) {
    if (re.test(`${text}`)) {
      const err = new Error(`refusing to write: the text matches ${name} (${re})`);
      err.pattern = name;
      throw err;
    }
  }
  return text;
}

/**
 * `value` with every string that matches a FORBIDDEN shape replaced by '<refused>' (deep; keys kept): the
 * partial results file a refused write leaves holds this, so a long run's measurements are not lost.
 */
export function scrubForbidden(value) {
  if (typeof value === 'string') return FORBIDDEN.some(([, re]) => re.test(value)) ? '<refused>' : value;
  if (Array.isArray(value)) return value.map(scrubForbidden);
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, scrubForbidden(v)]));
  return value;
}

/** The results file's shape. */
export function buildResults({ kind, commit = null, startedAt, finishedAt, params = {}, measurements, verdicts }) {
  return { spike: 'S-2', schema: 1, kind, commit, startedAt, finishedAt, params, measurements, verdicts };
}

/** One printable line per verdict row. */
export function formatVerdict(v) {
  const t = v.threshold === null || v.threshold === undefined ? 'none' : `${v.threshold}${v.unit === 'bool' ? '' : ` ${v.unit}`}`;
  const o = v.observed === null || v.observed === undefined ? 'none' : `${v.observed}`;
  return `${v.id} ${v.result} observed=${o} threshold=${t} (${v.status}, ${v.source})`;
}
