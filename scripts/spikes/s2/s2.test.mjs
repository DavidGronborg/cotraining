// Offline tests of the spike S-2 harness (docs/spikes/S-2.md): the thresholds and their sources, the parsers
// over the recorded synthetic samples in samples/, the verdicts (an over-threshold sample must read fail), the
// redaction, and measure.mjs's commands driven by a fake az runner, a fake WebSocket and a fake clock. No test
// spawns az, opens a socket or calls the network. scripts/check.mjs runs this file (scripts/spikes/*/*.test.mjs).
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import {
  MAX_HOLD_SECONDS,
  MAX_TRIALS,
  MOMENT_LEAD_SECONDS,
  MOMENT_TRIALS_REQUIRED,
  THRESHOLDS,
  WS_HEARTBEAT_SECONDS,
  assertClean,
  earlyStarts,
  executionsFromJobsResults,
  foreignExecutions,
  goDurationSeconds,
  jobNamesFromJobsResults,
  jobsVerdicts,
  matchTrial,
  matchTrials,
  parseExecutions,
  parsePullRows,
  parseQueuePut,
  parseWsTrace,
  percentile,
  pullsVerdicts,
  recomputeVerdicts,
  redact,
  scrubForbidden,
  thresholdFor,
  verdictFor,
  wsVerdicts,
} from './lib.mjs';
import {
  ECHO_TIMEOUT_SECONDS,
  INTERRUPT_GRACE_MS,
  MAX_KEPT_EXECUTIONS,
  MAX_KEPT_LISTS,
  PULL_FILTER,
  RAW_BOUND_KB,
  RAW_TRIAL_KB,
  checkAzArgs,
  onSigint,
  pullQuery,
  run,
} from './measure.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const SAMPLES = join(HERE, 'samples');
const sample = (name) => JSON.parse(readFileSync(join(SAMPLES, name), 'utf8'));
const byId = (rows, id) => rows.find((r) => r.id === id);
const PLACEHOLDER_GUID = '00000000-0000-4000-8000-000000000000';
const RUNBOOK = join(HERE, '..', '..', '..', 'docs', 'spikes', 'S-2.md');

// ---------------------------------------------------------------------------------------------------------
// Thresholds

test('every threshold names its source, and a stated one quotes the record', () => {
  for (const t of THRESHOLDS) {
    assert.ok(t.source.length > 0, t.id);
    assert.ok(['stated', 'proposed'].includes(t.status), t.id);
    if (t.status === 'stated') assert.ok(t.quote.length > 0, `${t.id} is stated but quotes nothing`);
    else assert.match(t.source, /^none:/, `${t.id} is proposed: its source says the record states none`);
  }
  assert.equal(byId(THRESHOLDS, 'job-moment-lead').quote, 'Does a Container Apps job start inside the 90 s lead from a delayed queue message');
  assert.equal(byId(THRESHOLDS, 'job-moment-fires').quote, '50 fires within 15 s of the drawn second');
  assert.equal(byId(THRESHOLDS, 'ws-survives-2h').quote, 'WebSocket survives 2 h');
  assert.equal(byId(THRESHOLDS, 'ws-survives-2h').quote2, 'an open WebSocket keeps the replica up (S-2)');
  assert.equal(byId(THRESHOLDS, 'pull-allowance').quote, "image pulls per job execution counted against GHCR's private-package transfer allowance");
  assert.equal(byId(THRESHOLDS, 'snap-p90').quote, 'p90 under 10 s');
  assert.deepEqual(
    THRESHOLDS.filter((t) => t.status === 'proposed').map((t) => t.id).sort(),
    ['job-media-start', 'pull-time', 'ws-cold-first-echo', 'ws-idle'],
  );
});

test('only a proposed threshold can be overridden', () => {
  assert.equal(thresholdFor('ws-cold-first-echo', { 'ws-cold-first-echo': 45 }).threshold, 45);
  assert.throws(() => thresholdFor('job-moment-lead', { 'job-moment-lead': 120 }), /stated by the record/);
  assert.throws(() => thresholdFor('no-such-row'), /unknown threshold/);
});

test('verdictFor reads at most, at least and must-hold, and an over-threshold value fails', () => {
  const lead = thresholdFor('job-moment-lead');
  assert.equal(verdictFor(lead, 90), 'pass');
  assert.equal(verdictFor(lead, 91), 'fail');
  assert.equal(verdictFor(lead, null), 'not-measured');
  assert.equal(verdictFor(thresholdFor('ws-survives-2h'), 7200), 'pass');
  assert.equal(verdictFor(thresholdFor('ws-survives-2h'), 7199), 'fail');
  assert.equal(verdictFor(thresholdFor('ws-idle'), false), 'fail');
  assert.equal(verdictFor(thresholdFor('pull-time'), 7), 'report-only');
  assert.equal(verdictFor(thresholdFor('snap-p90'), 3), 'not-measured');
});

test('percentile is nearest-rank and empty is null', () => {
  assert.equal(percentile([], 90), null);
  assert.equal(percentile([5], 90), 5);
  assert.equal(percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 90), 9);
  assert.equal(percentile([10, 1, 5], 50), 5);
});

// ---------------------------------------------------------------------------------------------------------
// Parsers

test('parseQueuePut reads the az answer', () => {
  const put = parseQueuePut(sample('queue-put.json'));
  assert.equal(put.id, PLACEHOLDER_GUID);
  assert.equal(put.timeNextVisible, '2026-12-28T09:01:30+00:00');
  assert.throws(() => parseQueuePut({}), /no id/);
});

test('parseExecutions sorts by start and reads properties', () => {
  const list = parseExecutions(sample('executions-moment.json'));
  assert.equal(list.length, 50);
  assert.equal(list[0].name, 'caj-cotraining-moment-s2t01');
  assert.ok(list.every((e, i) => i === 0 || Date.parse(e.startTime) >= Date.parse(list[i - 1].startTime)));
  assert.equal(list[0].status, 'Stopped');
});

test('matchTrial never matches one execution twice and stops at the next trial', () => {
  const trials = sample('trials-moment.json');
  const execs = parseExecutions(sample('executions-moment.json'));
  const used = new Set();
  const first = matchTrial(trials[0], execs, used);
  assert.equal(first.name, 'caj-cotraining-moment-s2t01');
  used.add(first.name);
  // Exact values, so a matchTrial that returns null fails here: unbounded, the next unused execution is
  // trial 2's; bounded by trial 2's message (as matchTrials bounds it), there is none.
  assert.equal(matchTrial(trials[0], execs, used)?.name, 'caj-cotraining-moment-s2t02');
  assert.equal(matchTrial(trials[0], execs, used, trials[1].insertionTime), null);
  const matched = matchTrials(trials, execs);
  const names = matched.map((t) => t.execution.name);
  assert.equal(new Set(names).size, 50);
  // The late sample has no execution for trial 13: it stays unmatched instead of taking trial 14's.
  const late = matchTrials(trials, parseExecutions(sample('executions-moment-late.json')));
  assert.equal(late[12].execution, null);
  assert.equal(late[13].execution.name, 'caj-cotraining-moment-s2t14');
});

test('earlyStarts finds an execution that started between the put and visible, never a matched one', () => {
  const trial = { n: 1, insertionTime: '2026-12-28T09:00:00Z', timeNextVisible: '2026-12-28T09:01:30Z' };
  const execs = parseExecutions([
    { name: 'caj-cotraining-moment-before', properties: { startTime: '2026-12-28T08:59:00Z', status: 'Stopped' } },
    { name: 'caj-cotraining-moment-early', properties: { startTime: '2026-12-28T09:00:04Z', status: 'Running' } },
    { name: 'caj-cotraining-moment-ontime', properties: { startTime: '2026-12-28T09:01:50Z', status: 'Running' } },
  ]);
  assert.deepEqual(earlyStarts(trial, execs).map((e) => e.name), ['caj-cotraining-moment-early']);
  assert.equal(matchTrial(trial, execs).name, 'caj-cotraining-moment-ontime');
  assert.deepEqual(earlyStarts({ ...trial, insertionTime: null }, execs), []);
  // The row reports the early start on its own; the trial still reads on its matched execution.
  const v = jobsVerdicts([{ ...trial, execution: execs[2], earlyStarts: [execs[1]] }], { job: 'media' });
  assert.equal(v[0].earlyStartTrials, 1);
  assert.match(v[0].earlyStartNote, /before the message was visible/);
});

test('parsePullRows reads pulling and pulled lines, seconds and milliseconds, and drops other rows', () => {
  const rows = parsePullRows(sample('pull-rows.json'));
  assert.equal(rows.length, 6);
  assert.deepEqual(rows.map((r) => r.kind), ['pulling', 'pulled', 'pulling', 'pulled', 'pulling', 'pulled']);
  assert.deepEqual(rows.filter((r) => r.kind === 'pulled').map((r) => r.seconds), [7.25, 6.8, null]);
  assert.equal(rows[0].execution, 'caj-cotraining-moment-s2t01');
  assert.equal(rows[0].job, 'caj-cotraining-moment');
});

const PULLING_LINE = 'Pulling image "ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4"';

test('a failed pull is its own kind, counted in pull-time, never a pull', () => {
  // Review F-m1, F-M2: the query's `contains 'pull'` returns failed-pull lines too; none is dropped, none is a
  // pull. The real shape (the kubelet): each attempt logs its Pulling image line first, then its failure.
  const job = { JobName_s: 'caj-cotraining-moment', ExecutionName_s: 'caj-cotraining-moment-s2t01' };
  const rows = [
    { ...job, TimeGenerated: '2026-12-28T09:09:59Z', Log_s: PULLING_LINE },
    { ...job, TimeGenerated: '2026-12-28T09:10:00Z', Log_s: "Failed to pull image 'ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4': rpc error: synthetic" },
    { ...job, TimeGenerated: '2026-12-28T09:10:01Z', Log_s: 'Error: ErrImagePull' },
    { ...job, TimeGenerated: '2026-12-28T09:10:02Z', Log_s: 'Back-off pulling image "ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4"' },
    { ...job, TimeGenerated: '2026-12-28T09:10:02Z', Log_s: PULLING_LINE },
    { ...job, TimeGenerated: '2026-12-28T09:10:03Z', Log_s: 'ImagePullBackOff' },
    { ...job, TimeGenerated: '2026-12-28T09:10:04Z', Log_s: 'Image pull policy synthetic' },
    { ...job, TimeGenerated: '2026-12-28T09:10:05Z', Log_s: 'Started container cotraining' },
  ];
  const events = parsePullRows(rows);
  assert.deepEqual(events.map((e) => e.kind), ['pulling', 'failed', 'failed', 'failed', 'pulling', 'failed', 'unparsed']);
  const inputs = { executions: 50, imageMb: 200, allowanceGb: 500, executionsPerMonth: 1000 };
  const v = pullsVerdicts(events, inputs);
  const time = byId(v, 'pull-time');
  assert.deepEqual([time.failed, time.unparsed, time.samples], [4, 1, 0]);
  // Failed attempts and their Pulling lines are no completed pull: the allowance never passes on them.
  const allow = byId(v, 'pull-allowance');
  assert.deepEqual([allow.result, allow.pulls, allow.pullsPerExecution], ['not-measured', 0, null]);
  assert.deepEqual([allow.failedPulls, allow.startedPulls], [4, 2]);
  assert.match(allow.note, /no completed pull of a measured job .*\(4 failed, 2 started\)/);
  // Beside real pulls they change no count.
  const plain = byId(pullsVerdicts(parsePullRows(sample('pull-rows.json')), inputs), 'pull-allowance');
  const mixed = byId(pullsVerdicts([...parsePullRows(sample('pull-rows.json')), ...events], inputs), 'pull-allowance');
  assert.deepEqual([mixed.result, mixed.pulls, mixed.pullsPerExecution], [plain.result, plain.pulls, plain.pullsPerExecution]);
});

test('goDurationSeconds reads Go durations', () => {
  // Review RT21: time.Duration.String() as the kubelet writes it in "Successfully pulled image ... in <d>".
  const cases = [
    ['in 7.25s', 7.25],
    ['in 6800ms', 6.8],
    ['in 1m3.5s', 63.5],
    ['in 1m2.5s', 62.5],
    ['in 2h', 7200],
    ['in 1h0m5s', 3605],
    ['in 850ms', 0.85],
    ['in 1.5µs', 0.0000015],
    ["pulled image 'x' in 1m2.5s (1m2.5s including waiting)", 62.5],
    ['in 1m3.5x', null],
    ['in 3 seconds', null],
    ['pulled image x', null],
  ];
  for (const [text, want] of cases) assert.equal(goDurationSeconds(text), want, text);
});

test('a Go-duration pull of a minute or more is timed, not unparsed', () => {
  const rows = [
    { TimeGenerated: '2026-12-28T09:10:00Z', JobName_s: 'caj-cotraining-moment', ExecutionName_s: 'caj-cotraining-moment-s2t01', Log_s: "Successfully pulled image 'ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4' in 1m2.5s" },
    { TimeGenerated: '2026-12-28T09:20:00Z', JobName_s: 'caj-cotraining-moment', ExecutionName_s: 'caj-cotraining-moment-s2t02', Log_s: "Successfully pulled image 'ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4' in 7.25s" },
  ];
  const events = parsePullRows(rows);
  assert.deepEqual(events.map((e) => e.seconds), [62.5, 7.25]);
  const time = byId(pullsVerdicts(events, {}), 'pull-time');
  assert.equal(time.observed, 62.5);
  assert.equal(time.samples, 2);
  assert.equal(time.unparsed, 0);
});

test('parseWsTrace summarises the cold, idle and hold phases', () => {
  const s = parseWsTrace(sample('ws-trace-pass.json'));
  assert.deepEqual(s.cold, { fromZero: true, firstEchoSeconds: 8 });
  assert.deepEqual(s.idle.map((p) => p.idleSeconds), [60, 180, 300, 900]);
  assert.equal(s.hold.heldSeconds, 7200);
  assert.deepEqual(s.hold.closes, []);
  assert.equal(s.hold.minReplicas, 1);
  const d = parseWsTrace(sample('ws-trace-dropped.json'));
  assert.equal(d.hold.heldSeconds, 4700);
  assert.equal(d.hold.closes[0].code, 1006);
  // Echoes that stop with no close event: the hold ends at the missed echo.
  const silent = parseWsTrace(sample('ws-trace-silent.json'));
  assert.deepEqual(silent.hold.closes, []);
  assert.deepEqual(silent.hold.missedEchoes, [{ t: 5017, beat: 141 }]);
  assert.equal(silent.hold.heldSeconds, 3525);
});

// ---------------------------------------------------------------------------------------------------------
// Verdicts

const trialsWith = (execName) => matchTrials(sample(`trials-${/^executions-(moment|media)/.exec(execName)[1]}.json`), parseExecutions(sample(execName)));

test('the moment sample inside 90 s passes both moment rows', () => {
  const v = jobsVerdicts(trialsWith('executions-moment.json'), { job: 'moment' });
  assert.equal(byId(v, 'job-moment-lead').result, 'pass');
  assert.equal(byId(v, 'job-moment-lead').failedTrials, 0);
  assert.equal(byId(v, 'job-moment-fires').result, 'pass');
});

test('negative control: the late sample (one at 91 s, one unmatched) reads fail, the unmatched counted', () => {
  const v = jobsVerdicts(trialsWith('executions-moment-late.json'), { job: 'moment' });
  const lead = byId(v, 'job-moment-lead');
  assert.equal(lead.result, 'fail');
  assert.equal(lead.failedTrials, 2);
  assert.equal(lead.unmatched, 1);
  assert.equal(lead.observed, 91);
  // 91 s is 1 s late against the drawn second (inside 15 s); the unmatched trial still fails the fires row.
  const fires = byId(v, 'job-moment-fires');
  assert.equal(fires.result, 'fail');
  assert.equal(fires.failedTrials, 1);
});

test('the fires row says it is implied by the lead row under the proposed combination', () => {
  assert.match(thresholdFor('job-moment-fires').note, /cannot fail while job-moment-lead passes/);
});

test('fewer than 50 moment trials cannot pass the fires row', () => {
  const v = jobsVerdicts(trialsWith('executions-moment.json').slice(0, 10), { job: 'moment' });
  assert.equal(byId(v, 'job-moment-lead').result, 'pass');
  assert.equal(byId(v, 'job-moment-fires').result, 'not-measured');
  assert.equal(byId(jobsVerdicts([], { job: 'moment' }), 'job-moment-lead').result, 'not-measured');
});

test('foreignExecutions returns only the executions in the window that the trial did not start', () => {
  // Round 4 F-m1: own = the match, the early starts and `used`; anything else since the put is another trigger's.
  const at = (s) => `2026-12-28T09:${s}Z`;
  const ex = (name, start, status = 'Running') => ({ name, startTime: at(start), status });
  const trial = {
    n: 2,
    insertionTime: at('10:00'),
    timeNextVisible: at('11:30'),
    execution: ex('caj-cotraining-moment-s2t2', '12:00'),
    earlyStarts: [{ name: 'caj-cotraining-moment-early2', startTime: at('10:05') }],
  };
  const list = [
    ex('caj-cotraining-moment-old1', '00:00', 'Succeeded'),
    ex('caj-cotraining-moment-s2t1', '09:59'),
    ex('caj-cotraining-moment-early2', '10:05'),
    ex('caj-cotraining-moment-s2t2', '12:00'),
    ex('caj-cotraining-moment-manual1', '12:10', 'Succeeded'),
  ];
  const used = new Set(['caj-cotraining-moment-s2t1']);
  assert.deepEqual(foreignExecutions(trial, list, used).map((e) => e.name), ['caj-cotraining-moment-manual1']);
  assert.deepEqual(foreignExecutions({ ...trial, insertionTime: null, timeNextVisible: null }, list, used), []);
  // An unmatched trial (an error, no execution in time) keeps its possible own: the first one matchTrial picks.
  const unmatched = { ...trial, execution: null };
  assert.deepEqual(foreignExecutions(unmatched, list, used).map((e) => e.name), ['caj-cotraining-moment-manual1']);
});

test('foreign trials are left out of every jobs row and counted; only foreign reads not-measured', () => {
  // Round 4 F-m1: a trial whose window held another trigger's execution was not measured, as an interrupted one.
  const ok = { timeNextVisible: '2026-12-28T09:01:30Z', execution: { name: 'caj-cotraining-moment-s2t1', startTime: '2026-12-28T09:02:00Z' } };
  const foreign = { timeNextVisible: '2026-12-28T09:05:30Z', execution: { name: 'caj-cotraining-moment-manual2', startTime: '2026-12-28T09:09:00Z' }, foreignExecution: true };
  const [lead, fires] = jobsVerdicts([{ n: 1, ...ok }, { n: 2, ...foreign }], { job: 'moment' });
  assert.deepEqual([lead.result, lead.trials, lead.failedTrials, lead.unmatched, lead.interruptedTrials, lead.foreignTrials], ['pass', 1, 0, 0, 0, 1]);
  assert.match(lead.foreignNote, /^1 trial\(s\) saw an execution in the trial window that the trial did not start .*rerun them\.$/);
  assert.equal(lead.observed, 30, "the foreign trial's 210 s never reaches the row");
  assert.deepEqual([fires.result, fires.trials, fires.foreignTrials], ['not-measured', 1, 1]);
  for (const row of jobsVerdicts([{ n: 1, ...foreign }, { n: 2, ...foreign }], { job: 'moment' })) {
    assert.equal(row.result, 'not-measured', row.id);
    assert.equal(row.foreignTrials, 2, row.id);
  }
  const [media] = jobsVerdicts([{ n: 1, ...foreign }], { job: 'media' });
  assert.deepEqual([media.result, media.foreignTrials], ['not-measured', 1]);
  // A trial both interrupted and foreign counts once, as interrupted.
  const [both] = jobsVerdicts([{ n: 1, ...ok }, { n: 2, ...foreign, interrupted: true }], { job: 'moment' });
  assert.deepEqual([both.trials, both.interruptedTrials, both.foreignTrials], [1, 1, 0]);
  // Rework round 2 (F-m1): a foreign trial that errored stays in the rows, a failed trial, never hidden.
  const erroredForeign = { timeNextVisible: '2026-12-28T09:05:30Z', execution: null, error: 'synthetic failure', foreignExecution: true };
  for (const row of jobsVerdicts([{ n: 1, ...ok }, { n: 2, ...erroredForeign }], { job: 'moment' })) {
    assert.deepEqual([row.result, row.trials, row.foreignTrials], ['fail', 2, 0], row.id);
  }
  const [clean] = jobsVerdicts([{ n: 1, ...ok }], { job: 'moment' });
  assert.deepEqual([clean.foreignTrials, clean.foreignNote], [0, undefined]);
});

test('the verdict command honours a stored foreignExecution flag', () => {
  const trials = [
    { n: 1, timeNextVisible: '2026-12-28T09:01:30Z', execution: { name: 'caj-cotraining-moment-s2t1', startTime: '2026-12-28T09:02:00Z' } },
    { n: 2, timeNextVisible: '2026-12-28T09:05:30Z', execution: { name: 'caj-cotraining-moment-manual2', startTime: '2026-12-28T09:09:00Z' }, foreignExecution: true },
  ];
  const stored = { kind: 'jobs', params: { job: 'moment', overrides: {} }, measurements: { trials }, verdicts: jobsVerdicts(trials, { job: 'moment' }) };
  const again = recomputeVerdicts(JSON.parse(JSON.stringify(stored)));
  assert.deepEqual(again, stored.verdicts);
  assert.deepEqual([byId(again, 'job-moment-lead').trials, byId(again, 'job-moment-lead').foreignTrials], [1, 1]);
});

test('interrupted trials are left out of every jobs row and counted; only interrupted reads not-measured', () => {
  // Review RT22: a trial cut by Ctrl-C was never measured, so it is neither a failed nor an unmatched trial.
  const ok = { timeNextVisible: '2026-12-28T09:01:30Z', execution: { name: 'caj-cotraining-moment-s2t1', startTime: '2026-12-28T09:02:00Z' } };
  const cut = { timeNextVisible: '2026-12-28T09:05:30Z', execution: null, interrupted: true };
  const [lead, fires] = jobsVerdicts([{ n: 1, ...ok }, { n: 2, ...cut }], { job: 'moment' });
  assert.deepEqual([lead.result, lead.trials, lead.failedTrials, lead.unmatched, lead.interruptedTrials], ['pass', 1, 0, 0, 1]);
  assert.deepEqual([fires.trials, fires.failedTrials, fires.interruptedTrials], [1, 0, 1]);
  const [media] = jobsVerdicts([{ n: 1, ...cut }], { job: 'media' });
  assert.deepEqual([media.result, media.interruptedTrials], ['not-measured', 1]);
  for (const row of jobsVerdicts([{ n: 1, ...cut }, { n: 2, ...cut }], { job: 'moment' })) {
    assert.equal(row.result, 'not-measured', row.id);
    assert.equal(row.interruptedTrials, 2, row.id);
  }
});

test('the media sample reads against the proposed 90 s row', () => {
  const v = jobsVerdicts(trialsWith('executions-media.json'), { job: 'media' });
  assert.equal(v.length, 1);
  assert.equal(v[0].id, 'job-media-start');
  assert.equal(v[0].result, 'pass');
  assert.equal(v[0].status, 'proposed');
  const tight = jobsVerdicts(trialsWith('executions-media.json'), { job: 'media', overrides: { 'job-media-start': 35 } });
  assert.equal(tight[0].result, 'fail');
});

test('ws verdicts: pass trace passes, dropped trace fails, slow cold start fails', () => {
  const pass = wsVerdicts(parseWsTrace(sample('ws-trace-pass.json')));
  assert.deepEqual(pass.map((r) => r.result), ['pass', 'pass', 'pass']);
  const dropped = wsVerdicts(parseWsTrace(sample('ws-trace-dropped.json')));
  assert.equal(byId(dropped, 'ws-survives-2h').result, 'fail');
  const slow = wsVerdicts(parseWsTrace(sample('ws-trace-cold-slow.json')));
  assert.equal(byId(slow, 'ws-cold-first-echo').result, 'fail');
  assert.equal(byId(slow, 'ws-cold-first-echo').observed, 41);
});

test('negative control: an idle probe that does not echo reads ws-idle fail, the other rows unaffected', () => {
  const v = wsVerdicts(parseWsTrace(sample('ws-trace-idle-dropped.json')));
  const idle = byId(v, 'ws-idle');
  assert.equal(idle.result, 'fail');
  assert.equal(idle.observed, false);
  assert.deepEqual(idle.periods.find((p) => p.idleSeconds === 300), { idleSeconds: 300, echoed: false, code: 1006 });
  assert.equal(byId(v, 'ws-survives-2h').result, 'pass');
  assert.equal(byId(v, 'ws-cold-first-echo').result, 'pass');
});

test('negative control: heartbeats that stop echoing with no close never pass ws-survives-2h', () => {
  const v = wsVerdicts(parseWsTrace(sample('ws-trace-silent.json')));
  const hold = byId(v, 'ws-survives-2h');
  assert.equal(hold.result, 'fail');
  assert.equal(hold.observed, 3525);
  assert.equal(hold.missedEchoes.length, 1);
  assert.deepEqual(hold.closes, []);
});

test('ws verdicts: a short hold and a never-cold start are not measured, a 0-replica sample fails', () => {
  const events = sample('ws-trace-pass.json');
  const short = events.map((e) => (e.type === 'hold-start' ? { ...e, targetSeconds: 600 } : e)).filter((e) => !(e.phase === 'hold' && e.t > 3000));
  short.push({ t: 2000, phase: 'hold', type: 'hold-end' });
  assert.equal(byId(wsVerdicts(parseWsTrace(short)), 'ws-survives-2h').result, 'not-measured');
  const warm = events.filter((e) => !(e.phase === 'cold' && e.type === 'replicas' && e.count === 0));
  assert.equal(byId(wsVerdicts(parseWsTrace(warm)), 'ws-cold-first-echo').result, 'not-measured');
  const zero = events.map((e) => (e.phase === 'hold' && e.type === 'replicas' && e.t > 5000 ? { ...e, count: 0 } : e));
  assert.equal(byId(wsVerdicts(parseWsTrace(zero)), 'ws-survives-2h').result, 'fail');
});

test('pull verdicts: report-only time, the allowance needs David\'s figure, snap is never measured', () => {
  const rows = parsePullRows(sample('pull-rows.json'));
  const bare = pullsVerdicts(rows);
  assert.equal(byId(bare, 'pull-time').result, 'report-only');
  assert.equal(byId(bare, 'pull-time').observed, 7.25);
  // No executions from the jobs results: pulls per execution is unknown, never 1 by construction.
  assert.equal(byId(bare, 'pull-allowance').result, 'not-measured');
  assert.equal(byId(bare, 'pull-allowance').pullsPerExecution, null);
  assert.match(byId(bare, 'pull-allowance').note, /--jobs-in/);
  assert.equal(byId(bare, 'snap-p90').result, 'not-measured');
  // 3 job pulls over the 50 executions of the passing jobs results file: cached starts count too.
  const executions = executionsFromJobsResults([sample('results-pass.json')]);
  assert.equal(executions, 50);
  const cached = pullsVerdicts(rows, { executions });
  assert.equal(byId(cached, 'pull-allowance').result, 'needs-allowance');
  assert.equal(byId(cached, 'pull-allowance').pullsPerExecution, 0.06);
  // An api replica's pull counts in the pull time, never against the job executions.
  const withApi = [...rows, { time: '2026-12-28T09:30:00Z', execution: 'ca-cotraining-api--r1', job: null, kind: 'pulled', seconds: 9 }];
  assert.equal(byId(pullsVerdicts(withApi, { executions: 3 }), 'pull-allowance').pullsPerExecution, 1);
  assert.equal(byId(pullsVerdicts(withApi), 'pull-time').observed, 9);
  assert.throws(() => executionsFromJobsResults([{ kind: 'ws' }]), /jobs results file/);
  // 1 pull per execution x 1000 executions x 200 MB = 195.313 GB.
  const under = pullsVerdicts(rows, { executions: 3, imageMb: 200, allowanceGb: 500, executionsPerMonth: 1000 });
  assert.equal(byId(under, 'pull-allowance').result, 'pass');
  const over = pullsVerdicts(rows, { executions: 3, imageMb: 200, allowanceGb: 1, executionsPerMonth: 1000 });
  assert.equal(byId(over, 'pull-allowance').result, 'fail');
  assert.equal(byId(over, 'snap-p90').result, 'not-measured');
  assert.equal(byId(pullsVerdicts([]), 'pull-time').result, 'not-measured');
});

test('recomputeVerdicts over the recorded results files', () => {
  assert.ok(recomputeVerdicts(sample('results-pass.json')).every((v) => v.result === 'pass'));
  assert.ok(recomputeVerdicts(sample('results-over.json')).some((v) => v.result === 'fail'));
  assert.deepEqual(recomputeVerdicts(sample('results-over.json')), sample('results-over.json').verdicts);
  const lead = byId(recomputeVerdicts(sample('results-over.json')), 'job-moment-lead');
  assert.equal(lead.result, 'fail');
  assert.equal(lead.observed, 91);
  assert.equal(lead.unmatched, 1);
});

// ---------------------------------------------------------------------------------------------------------
// Safety

test('redact replaces GUIDs, the storage name, the api host and pop receipts', () => {
  const text = redact(
    `${PLACEHOLDER_GUID} stcotrainingsyn01 ca-cotraining-api.synthetic-env.swedencentral.azurecontainerapps.io {"popReceipt": "AgAAAAMAAAAA"}`,
  );
  assert.equal(text, '<guid> <storage> <api-host> {"popReceipt": "<pop-receipt>"}');
});

test('assertClean refuses token, key, signature and connection-string shapes', () => {
  // Built from fragments so this file holds none of the shapes the repository's secret scan flags.
  const shapes = [
    `ey${'J'}${'a'.repeat(12)}`,
    `Account${'Key'}=abc`,
    `Shared${'Access'}Signature=x`,
    `https://h/q?sv=1&${'sig'}=abc`,
    `Default${'Endpoints'}Protocol=https`,
    `pass${'word'}`,
  ];
  for (const s of shapes) assert.throws(() => assertClean(`x ${s} y`), /refusing to write/, s);
  for (const f of readdirSync(SAMPLES)) assert.doesNotThrow(() => assertClean(readFileSync(join(SAMPLES, f), 'utf8')), f);
});

test('negative control: redact removes, and assertClean refuses, an email-shaped value anywhere', () => {
  const text = redact(`x ${SYNTHETIC_EMAIL} y {"user":{"name":"${SYNTHETIC_EMAIL}"}}`);
  assert.doesNotMatch(text, /@|user-synthetic/);
  assert.equal(text, 'x <email> y {"user":{"name":"<email>"}}');
  // An email that bypassed redact is refused, and the error names the shape, never the address.
  assert.throws(() => assertClean(`x ${SYNTHETIC_EMAIL} y`), (e) => e.pattern === 'email' && !e.message.includes('user-synthetic'));
  // The other placeholders survive the email pass.
  assert.equal(redact(`ca-cotraining-api.synthetic-env.swedencentral.azurecontainerapps.io ${PLACEHOLDER_GUID}`), '<api-host> <guid>');
});

test('scrubForbidden replaces every string of a refused shape, deep, and keeps the rest', () => {
  const v = scrubForbidden({ a: 'ok', b: [`x pass${'word'} y`, 1], c: { d: SYNTHETIC_EMAIL, e: null } });
  assert.deepEqual(v, { a: 'ok', b: ['<refused>', 1], c: { d: '<refused>', e: null } });
  assert.doesNotThrow(() => assertClean(JSON.stringify(v)));
});

test('negative control: tick pulls do not change pulls per execution', () => {
  const plain = parsePullRows(sample('pull-rows.json'));
  const withTick = parsePullRows(sample('pull-rows-tick.json'));
  assert.ok(withTick.some((e) => e.job === 'caj-cotraining-tick' && e.kind === 'pulled'), 'the sample holds tick pulls');
  const jobs = ['caj-cotraining-media', 'caj-cotraining-moment'];
  const a = byId(pullsVerdicts(plain, { executions: 50, jobs }), 'pull-allowance');
  const b = byId(pullsVerdicts(withTick, { executions: 50, jobs }), 'pull-allowance');
  assert.equal(b.pulls, 3);
  assert.equal(b.pullsPerExecution, a.pullsPerExecution);
  // Without a jobs list (a file written before it was recorded) the default is the measured jobs, never every job.
  assert.equal(byId(pullsVerdicts(withTick, { executions: 50 }), 'pull-allowance').pulls, 3);
  const recomputed = recomputeVerdicts({ kind: 'pulls', params: { executions: 50 }, measurements: { pulls: withTick } });
  assert.equal(byId(recomputed, 'pull-allowance').pullsPerExecution, 0.06);
  // Only the jobs the jobs results files measured count: a moment file alone leaves the media pulls out.
  assert.deepEqual(jobNamesFromJobsResults([sample('results-pass.json')]), ['caj-cotraining-moment']);
  assert.equal(byId(pullsVerdicts(withTick, { executions: 50, jobs: ['caj-cotraining-moment'] }), 'pull-allowance').pulls, 2);
  // The tick's pulls still count in the pull time, which covers every pull.
  assert.equal(byId(pullsVerdicts(withTick), 'pull-time').samples, 5);
});

test('the hold cap clears the spike route\'s own cap', () => {
  // services/api/cotraining/settings.py:164, spike_s2_connection_max_seconds.
  const ROUTE_CAP_SECONDS = 10800;
  assert.ok(MAX_HOLD_SECONDS + WS_HEARTBEAT_SECONDS + ECHO_TIMEOUT_SECONDS < ROUTE_CAP_SECONDS);
  const settings = readFileSync(join(HERE, '..', '..', '..', 'services', 'api', 'cotraining', 'settings.py'), 'utf8');
  assert.match(settings, new RegExp(`spike_s2_connection_max_seconds: int = ${ROUTE_CAP_SECONDS}\\b`));
});

test('the samples are synthetic: only the placeholder GUID and synthetic names', () => {
  for (const f of readdirSync(SAMPLES)) {
    const text = readFileSync(join(SAMPLES, f), 'utf8');
    for (const g of text.match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi) ?? []) assert.equal(g, PLACEHOLDER_GUID, f);
    assert.doesNotMatch(text, /azurecontainerapps\.io|stcotraining[a-z0-9]/, f);
  }
});

test('checkAzArgs refuses whitespace and shell metacharacters', () => {
  assert.doesNotThrow(() => checkAzArgs(['containerapp', 'show', '-n', 'ca-cotraining-api', "properties.x[?name=='A'].value", '@C:/x/q.kql']));
  for (const bad of ['a b', 'a&b', 'a|b', 'a>b', 'a<b', 'a^b', 'a%b', 'a"b', 'a!b', 'a;b', 'a$b', 'a`b', 'a(b', 'a\nb', '']) {
    assert.throws(() => checkAzArgs(['ok', bad]), /refusing az argument/, JSON.stringify(bad));
  }
});

test('pullQuery accepts only a UTC ISO time', () => {
  assert.match(pullQuery('2026-12-28T09:00:00Z'), /datetime\(2026-12-28T09:00:00Z\)/);
  assert.match(pullQuery('2026-12-28T09:00:00Z'), /JobName_s = column_ifexists\('JobName_s', ''\)/);
  assert.throws(() => pullQuery("2026-12-28') | union x"), /UTC ISO time/);
});

// KQL `has` as documented: a whole indexed term, case-insensitive (terms are runs of letters and digits).
const kqlHas = (text, term) => `${text}`.toLowerCase().split(/[^a-z0-9]+/).includes(term.toLowerCase());
// KQL `contains`: a case-insensitive substring.
const kqlContains = (text, sub) => `${text}`.toLowerCase().includes(sub.toLowerCase());

test('negative control: the pulls filter matches the real pull lines, which hold no term `pull`', () => {
  // Review RT1: the lines hold the terms Pulling and pulled; `has 'pull'` would return no row at all.
  const rows = [...sample('pull-rows.json'), ...sample('pull-rows-tick.json')];
  // The lines parsePullRows reads as pulls; the others (a container start) the filter may drop.
  const lines = rows.filter((r) => parsePullRows([r]).length > 0).map((r) => r.Log_s);
  const others = rows.filter((r) => parsePullRows([r]).length === 0).map((r) => r.Log_s);
  assert.ok(others.length > 0, 'the samples hold a non-pull line');
  assert.ok(lines.length > 0 && lines.every((l) => !kqlHas(l, 'pull')), 'no sample line holds the whole term pull');
  const query = pullQuery('2026-12-28T09:00:00Z');
  assert.ok(query.split('\n').includes(PULL_FILTER), 'the query carries the filter');
  const m = /^\| where Log_s (contains|has|contains_cs) '([^']+)'$/.exec(PULL_FILTER);
  assert.ok(m, `the filter is one Log_s match: ${PULL_FILTER}`);
  const [, op, arg] = m;
  const matches = (l) => (op === 'contains' ? kqlContains(l, arg) : op === 'contains_cs' ? l.includes(arg) : kqlHas(l, arg));
  assert.ok(lines.every(matches), `every pull line passes ${PULL_FILTER}`);
  assert.ok(!others.some(matches), 'a non-pull line does not pass');
  assert.doesNotMatch(query, /\bhas\s+'pull'/);
});

test("the runbook's VERIFY list holds the exact pulls query", () => {
  // Task (a): the query the first hosted run must confirm, verbatim; editing either copy fails this test.
  const doc = readFileSync(join(HERE, '..', '..', '..', 'docs', 'spikes', 'S-2.md'), 'utf8').replace(/\r\n/g, '\n');
  const start = doc.indexOf('## What is VERIFY');
  assert.ok(start >= 0, 'the runbook has a VERIFY section');
  const end = doc.indexOf('\n## ', start + 1);
  const verify = doc.slice(start, end === -1 ? undefined : end);
  assert.ok(verify.includes(`\n${pullQuery('2026-12-28T09:00:00Z')}\n`), 'the VERIFY section holds pullQuery verbatim');
  assert.ok(verify.includes(PULL_FILTER), 'the VERIFY section names the filter');
});

test('negative control: no measured-job pull row never lets the allowance pass', () => {
  // Review RT2: an empty answer, or only the tick's and the api's pulls, is not 0 pulls per execution.
  const inputs = { executions: 50, imageMb: 200, allowanceGb: 500, executionsPerMonth: 1000 };
  const tickOnly = parsePullRows(sample('pull-rows-tick.json')).filter((e) => e.job === 'caj-cotraining-tick');
  assert.ok(tickOnly.length > 0, 'the sample holds tick pulls');
  const apiOnly = [{ time: '2026-12-28T09:30:00Z', execution: 'ca-cotraining-api--r1', job: null, kind: 'pulled', seconds: 9 }];
  for (const [name, events] of [['empty', []], ['tick only', tickOnly], ['api only', apiOnly]]) {
    const row = byId(pullsVerdicts(events, inputs), 'pull-allowance');
    assert.equal(row.result, 'not-measured', name);
    assert.equal(row.pullsPerExecution, null, name);
    assert.equal(row.observed, null, name);
    assert.match(row.note, /no completed pull of a measured job/, name);
  }
  // The same inputs with a measured job's pulls still read a verdict.
  assert.equal(byId(pullsVerdicts(parsePullRows(sample('pull-rows.json')), inputs), 'pull-allowance').result, 'pass');
});

const momentRow = (execution, second, Log_s) => ({
  JobName_s: 'caj-cotraining-moment',
  ExecutionName_s: execution,
  TimeGenerated: `2026-12-28T09:10:${String(second).padStart(2, '0')}Z`,
  Log_s,
});

test('negative control: a window of failed pulls alone never reads pull-allowance pass', () => {
  // Review F-M2 (RT19), the review's probe as a test: one attempt, its Pulling line, then its failure.
  const events = parsePullRows([
    momentRow('caj-cotraining-moment-s2t1', 0, PULLING_LINE),
    momentRow('caj-cotraining-moment-s2t1', 1, "Failed to pull image 'ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4': rpc error: synthetic"),
  ]);
  assert.deepEqual(events.map((e) => e.kind), ['pulling', 'failed']);
  const row = byId(pullsVerdicts(events, { executions: 50, imageMb: 200, allowanceGb: 100, executionsPerMonth: 3000 }), 'pull-allowance');
  assert.deepEqual([row.result, row.pulls, row.pullsPerExecution, row.observed], ['not-measured', 0, null, null]);
  assert.deepEqual([row.failedPulls, row.startedPulls], [1, 1]);
  assert.match(row.note, /\(1 failed, 1 started\)/);
});

test('a retried pull counts once; Pulling-only executions never count', () => {
  // Review F-M2 and RT29, RT31: only a completed pull counts, so s2t1 (failed, then retried and pulled) is one
  // pull, s2t2 one, and s2t3 (a Pulling line with no outcome in the window) none.
  const events = parsePullRows([
    momentRow('caj-cotraining-moment-s2t1', 0, PULLING_LINE),
    momentRow('caj-cotraining-moment-s2t1', 1, 'Failed to pull image "ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4": rpc error: synthetic'),
    momentRow('caj-cotraining-moment-s2t1', 5, PULLING_LINE),
    momentRow('caj-cotraining-moment-s2t1', 12, 'Successfully pulled image "ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4" in 7.25s'),
    momentRow('caj-cotraining-moment-s2t2', 20, PULLING_LINE),
    momentRow('caj-cotraining-moment-s2t2', 27, 'Successfully pulled image "ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4" in 6800ms'),
    momentRow('caj-cotraining-moment-s2t3', 40, PULLING_LINE),
  ]);
  const row = byId(pullsVerdicts(events, { executions: 10, imageMb: 200, allowanceGb: 500, executionsPerMonth: 1000 }), 'pull-allowance');
  assert.deepEqual([row.pulls, row.startedPulls, row.failedPulls, row.pullsPerExecution], [2, 4, 1, 0.2]);
  assert.equal(row.result, 'pass');
  assert.equal(row.note, undefined);
});

// ---------------------------------------------------------------------------------------------------------
// measure.mjs commands on fakes

const FQDN = 'ca-cotraining-api.synthetic-env.swedencentral.azurecontainerapps.io';

/** A fake clock. `{ timeout: false }` omits `timeout`, as a clock with sleep only: the socket waits then use sleep. */
function fakeClock({ timeout = true } = {}) {
  const base = Date.parse('2026-12-28T09:00:00Z');
  const c = {
    ms: 0,
    now: () => c.ms,
    wallIso: () => new Date(base + c.ms).toISOString(),
    sleep: (ms) => {
      c.ms += ms;
      return new Promise((r) => setImmediate(r));
    },
  };
  if (timeout) c.timeout = () => new Promise((r) => setImmediate(r));
  return c;
}

// The synthetic address the personal-data tests plant; never a real person's.
const SYNTHETIC_EMAIL = 'user-synthetic@example.test';

/**
 * A fake az: answers by the command words; records every argument list it is given. `accountUser` adds a
 * user (and a tenant) to the account show answer, as the real one carries; `rawSecretWord` puts a synthetic
 * value of a refused shape into the group show answer, which only the raw file records. `history` adds that
 * many earlier executions of the job, each about 450 B as JSON (samples/executions-moment.json: about 437 B); with
 * `liveOnly` an execution is listed only once its start time has passed on the fake clock, so a trial polls.
 * `foreignFirst` adds, per put, another trigger's execution 10 s after visible (or that many seconds, when a
 * number), before the trial's own at 30 s.
 */
function fakeAz(
  clock,
  {
    subscription = 'AgentFabrikken-Central',
    flag = 'on',
    throwListOnce = false,
    execName = null,
    failPutAt = 0,
    earlyStart = false,
    extensions = ['log-analytics'],
    accountUser = null,
    rawSecretWord = false,
    pullRows = 'pull-rows.json',
    minReplicas = 0,
    history = 0,
    liveOnly = false,
    burst = 0,
    churn = false,
    runningBefore = false,
    foreign = false,
    foreignFirst = false,
  } = {},
) {
  const calls = [];
  const before = Date.parse(clock.wallIso());
  const old = Array.from({ length: history }, (_, i) => {
    const start = before - (history - i) * 600000;
    return {
      name: `caj-cotraining-moment-old${i + 1}`,
      id: `/subscriptions/synthetic-subscription/resourceGroups/rg-cotraining/providers/Microsoft.App/jobs/caj-cotraining-moment/executions/caj-cotraining-moment-old${i + 1}`,
      properties: {
        startTime: new Date(start).toISOString(),
        endTime: new Date(start + 45000).toISOString(),
        status: 'Succeeded',
        provisioningState: 'Succeeded',
        template: { containers: [{ name: 'moment', image: 'ghcr.io/synthetic-owner/cotraining-moment:sha-0000000' }] },
      },
    };
  });
  // runningBefore: an execution of another trigger already running when the run starts (review F-m2).
  if (runningBefore) {
    old.push({ name: 'caj-cotraining-moment-manual0', properties: { startTime: new Date(before - 60000).toISOString(), status: 'Running' } });
  }
  const puts = [];
  const inserted = [];
  let listThrown = false;
  let lists = 0;
  const ok = (value) => ({ status: 0, stdout: JSON.stringify(value), stderr: '' });
  const runner = (args) => {
    calls.push(args);
    const words = args.filter((a) => !a.startsWith('-')).slice(0, 4).join(' ');
    const q = args[args.indexOf('--query') + 1] ?? '';
    if (words.startsWith('account show')) {
      const account = { name: subscription, id: PLACEHOLDER_GUID };
      if (accountUser) Object.assign(account, { tenantId: PLACEHOLDER_GUID, user: { name: accountUser, type: 'user' } });
      return ok(account);
    }
    if (words.startsWith('group show')) return ok(rawSecretWord ? { name: 'rg-cotraining', tags: { note: `synthetic-pass${'word'}-hint` } } : { name: 'rg-cotraining' });
    if (words.startsWith('extension list')) return ok(extensions);
    if (words.startsWith('storage account list')) return ok(['stcotrainingsyn01']);
    if (words.startsWith('containerapp show')) {
      if (q.includes('fqdn')) return ok(FQDN);
      if (q.includes('minReplicas')) return ok(minReplicas);
      return ok(flag ? [flag] : []);
    }
    if (words.startsWith('monitor log-analytics workspace')) return ok(PLACEHOLDER_GUID);
    if (words.startsWith('storage message put')) {
      if (failPutAt && puts.length + 1 === failPutAt) return { status: 1, stdout: '', stderr: 'synthetic throttling' };
      const at = Date.parse(clock.wallIso());
      inserted.push(at);
      const visible = new Date(at + Number(args[args.indexOf('--visibility-timeout') + 1]) * 1000).toISOString();
      puts.push(visible);
      return ok({ id: PLACEHOLDER_GUID, popReceipt: 'AgAAAAMAAAAAAAAA', insertionTime: new Date(at).toISOString(), timeNextVisible: visible });
    }
    if (words.startsWith('containerapp job execution list')) {
      lists += 1;
      // The run's own pre-trial list (before any put) never throws: the failure lands in a trial.
      if (throwListOnce && !listThrown && puts.length > 0) {
        listThrown = true;
        return { status: 1, stdout: '', stderr: 'synthetic failure' };
      }
      const onTime = puts.map((v, i) => ({
        name: execName ?? `caj-cotraining-moment-s2t${i + 1}`,
        properties: { startTime: new Date(Date.parse(v) + 30000).toISOString(), status: 'Running' },
      }));
      // An early start: the scaler counted the message at put time, 5 s after insertion.
      const early = earlyStart
        ? inserted.map((at, i) => ({ name: `caj-cotraining-moment-early${i + 1}`, properties: { startTime: new Date(at + 5000).toISOString(), status: 'Running' } }))
        : [];
      // burst: that many extra executions per put, 3 s after insertion (in the trial's window, before visible).
      const bursts = inserted.flatMap((at, i) =>
        Array.from({ length: burst }, (_, k) => ({
          name: `caj-cotraining-moment-burst${i + 1}x${k + 1}`,
          properties: { startTime: new Date(at + 3000).toISOString(), status: 'Running' },
        })),
      );
      // churn: one execution per put, 4 s after insertion, whose status flips on every list call.
      const churned = churn
        ? inserted.map((at, i) => ({
            name: `caj-cotraining-moment-churn${i + 1}`,
            properties: { startTime: new Date(at + 4000).toISOString(), status: lists % 2 ? 'Running' : 'Processing' },
          }))
        : [];
      // foreign: another trigger's execution per put, 40 s after visible (after the trial's own, at 30 s).
      const foreigners = foreign
        ? puts.map((v, i) => ({
            name: `caj-cotraining-moment-manual${i + 1}`,
            properties: { startTime: new Date(Date.parse(v) + 40000).toISOString(), status: 'Running' },
          }))
        : [];
      // foreignFirst: another trigger's execution per put, 10 s (or foreignFirst s) after visible, before the
      // trial's own at 30 s.
      const firstAfter = typeof foreignFirst === 'number' ? foreignFirst : 10;
      const firsts = foreignFirst
        ? puts.map((v, i) => ({
            name: `caj-cotraining-moment-first${i + 1}`,
            properties: { startTime: new Date(Date.parse(v) + firstAfter * 1000).toISOString(), status: 'Running' },
          }))
        : [];
      const live = (e) => !liveOnly || Date.parse(e.properties.startTime) <= Date.parse(clock.wallIso());
      return ok([...old, ...early, ...bursts, ...churned, ...firsts, ...onTime, ...foreigners].filter(live));
    }
    if (words.startsWith('storage message delete') || words.startsWith('containerapp job stop')) return ok({});
    if (words.startsWith('containerapp replica list')) return ok(clock.ms < 60000 ? [] : [{ name: 'r1' }]);
    if (words.startsWith('monitor log-analytics query')) return ok(sample(pullRows));
    return { status: 1, stdout: '', stderr: `fake az: no answer for ${words}` };
  };
  return { runner, calls };
}

function fakeDeps(clock, az, extra = {}) {
  const writes = new Map();
  const lines = [];
  return {
    deps: {
      runner: az.runner,
      clock,
      write: (p, t) => writes.set(p, t),
      read: (p) => readFileSync(p, 'utf8'),
      log: (l) => lines.push(l),
      onInterrupt: () => {},
      commit: () => '0000000',
      ws: null,
      ...extra,
    },
    writes,
    lines,
  };
}

// The fakes write to a Map, never to disk: no test creates a directory, so none is left behind.
const OUT = join(tmpdir(), 's2-test-never-written');

test('--help prints usage with no az call', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  const f = fakeDeps(clock, az);
  assert.equal(await run(['--help'], f.deps), 0);
  assert.equal(az.calls.length, 0);
  assert.match(f.lines.join('\n'), /usage:/);
  assert.equal(await run(['jobs', '--nope', '1'], f.deps), 2);
});

test('preflight refuses another subscription and writes nothing', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { subscription: 'Someone-Else' });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['preflight'], f.deps), 1);
  assert.equal(az.calls.length, 1);
  assert.equal(f.writes.size, 0);
  const good = fakeAz(clock);
  const g = fakeDeps(clock, good);
  assert.equal(await run(['preflight'], g.deps), 0);
  assert.equal(g.writes.size, 0);
  assert.match(g.lines.join('\n'), /COTRAINING_SPIKE_S2 is on/);
  assert.match(g.lines.join('\n'), /az extension log-analytics ok/);
  const noExt = fakeDeps(clock, fakeAz(clock, { extensions: [] }));
  assert.equal(await run(['preflight'], noExt.deps), 1);
  assert.match(noExt.lines.join('\n'), /log-analytics extension is not installed/);
});

test('jobs sends only CoTraining names, deletes every message and stops every execution', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  const dir = OUT;
  {
    const f = fakeDeps(clock, az);
    const code = await run(['jobs', '--job', 'moment', '--trials', '3', '--out-dir', dir], f.deps);
    assert.equal(code, 0);
    const flat = az.calls.flat();
    for (const a of flat) assert.doesNotMatch(a, /^rg-(?!cotraining$)|^caj-(?!cotraining-moment)/, a);
    assert.ok(flat.includes('moment-fires'));
    assert.ok(!flat.includes('media-jobs'));
    const deletes = az.calls.filter((c) => c.slice(0, 3).join(' ') === 'storage message delete');
    const stops = az.calls.filter((c) => c.slice(0, 3).join(' ') === 'containerapp job stop');
    assert.equal(deletes.length, 3);
    assert.ok(stops.length >= 3);
    const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
    const results = JSON.parse(f.writes.get(resultsPath));
    assert.equal(results.kind, 'jobs');
    assert.equal(results.measurements.trials.length, 3);
    assert.equal(byId(results.verdicts, 'job-moment-lead').result, 'pass');
    assert.equal(byId(results.verdicts, 'job-moment-lead').observed, 30);
    for (const t of f.writes.values()) {
      assert.doesNotMatch(t, /AgAAAAMAAAAAAAAA|stcotrainingsyn01|00000000-0000-4000/);
      assertClean(t);
    }
  }
  assert.equal(existsSync(OUT), false);
});

test('cleanup runs when the runner fails mid-trial', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { throwListOnce: true });
  const f = fakeDeps(clock, az);
  const code = await run(['jobs', '--job', 'moment', '--trials', '2', '--out-dir', OUT], f.deps);
  assert.equal(code, 1);
  const verbs = az.calls.map((c) => c.slice(0, 3).join(' '));
  const failedAt = verbs.indexOf('containerapp job execution');
  assert.ok(failedAt > 0);
  const after = verbs.slice(failedAt + 1);
  assert.ok(after.includes('storage message delete'), 'the message is deleted after the failure');
  assert.ok(after.includes('containerapp job stop'), 'the execution is stopped after the failure');
  // The errored trial is written as a failed trial, with its error.
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  const results = JSON.parse(f.writes.get(resultsPath));
  assert.equal(results.measurements.trials.length, 1);
  assert.match(results.measurements.trials[0].error, /synthetic failure/);
  assert.equal(byId(results.verdicts, 'job-moment-lead').errored, 1);
  assert.equal(byId(results.verdicts, 'job-moment-lead').result, 'fail');
});

test('negative control: an az error in trial 2 still writes a results file that holds trial 1', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { failPutAt: 2 });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '5', '--out-dir', OUT], f.deps), 1);
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  assert.ok(resultsPath, 'a results file is written');
  const { measurements, verdicts } = JSON.parse(f.writes.get(resultsPath));
  assert.equal(measurements.trials.length, 2);
  assert.equal(measurements.trials[0].execution.name, 'caj-cotraining-moment-s2t1');
  assert.match(measurements.trials[1].error, /synthetic throttling/);
  const lead = byId(verdicts, 'job-moment-lead');
  assert.equal(lead.result, 'fail');
  assert.equal(lead.failedTrials, 1);
  assert.equal(lead.errored, 1);
  // The run stopped at the error: no third put.
  assert.equal(az.calls.filter((c) => c.slice(0, 3).join(' ') === 'storage message put').length, 2);
  assert.match(f.lines.join('\n'), /trial 2 failed: .*stopping the run/);
});

test('an execution that starts before the message is visible is reported and stopped, never matched', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { earlyStart: true });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '2', '--cooldown', '0', '--out-dir', OUT], f.deps), 0);
  const stopped = az.calls.filter((c) => c.slice(0, 3).join(' ') === 'containerapp job stop').map((c) => c[c.indexOf('--job-execution-name') + 1]);
  assert.ok(stopped.includes('caj-cotraining-moment-early1'), 'the early execution of trial 1 is stopped');
  assert.ok(stopped.includes('caj-cotraining-moment-early2'), 'the early execution of trial 2 is stopped');
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  const { measurements, verdicts } = JSON.parse(f.writes.get(resultsPath));
  assert.deepEqual(measurements.trials[0].earlyStarts.map((e) => e.name), ['caj-cotraining-moment-early1']);
  assert.equal(measurements.trials[0].execution.name, 'caj-cotraining-moment-s2t1');
  assert.equal(byId(verdicts, 'job-moment-lead').earlyStartTrials, 2);
});

test('--trials above the cap runs at most 50 trials', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '500', '--cooldown', '0', '--out-dir', OUT], f.deps), 0);
  assert.equal(az.calls.filter((c) => c.slice(0, 3).join(' ') === 'storage message put').length, MAX_TRIALS);
});

// Review RT20: the stated bound of a jobs raw file (docs/spikes/S-2.md, "Where the results go"). Per trial the
// summary keeps at most MAX_KEPT_LISTS (6) views of at most MAX_KEPT_EXECUTIONS (5) executions plus the
// cleanup's view: 35 executions of about 210 B each as written (names up to 64 characters), 8.4 KB with the
// view fields; the put answer about 0.6 KB, the delete 0.3 KB and up to 5 stops about 0.6 KB each. So under
// 13 KB a trial, and 50 trials with the preflight answers under 660 KB, whatever the poll count or history.
// Review F-m4 (RT25): the figures are measure.mjs's RAW_TRIAL_KB and RAW_BOUND_KB, which the runbook quotes.
const RAW_BOUND_BYTES = RAW_BOUND_KB * 1024;

test('a 50-trial jobs run writes a raw file under the stated bound', async (t) => {
  const clock = fakeClock();
  // 100 earlier executions of about 450 B, an early start per trial, and executions listed only once started:
  // each trial polls about 20 times (put, visible after the 10 s lead, the start 30 s later).
  const az = fakeAz(clock, { history: 100, earlyStart: true, liveOnly: true });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '50', '--lead', '10', '--cooldown', '0', '--out-dir', OUT], f.deps), 0);
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  assert.equal(JSON.parse(f.writes.get(resultsPath)).measurements.trials.length, 50);
  const [rawPath] = [...f.writes.keys()].filter((p) => p.endsWith('-raw.json'));
  const text = f.writes.get(rawPath);
  const lists = az.calls.filter((c) => c.slice(0, 4).join(' ') === 'containerapp job execution list').length;
  assert.ok(lists > 50 * 10, `the run polled ${lists} execution lists`);
  assert.ok(text.length < RAW_BOUND_BYTES, `raw file ${text.length} B, bound ${RAW_BOUND_BYTES} B`);
  assert.ok(text.length / 50 < RAW_TRIAL_KB * 1024, `raw file ${Math.round(text.length / 50)} B a trial, bound ${RAW_TRIAL_KB * 1024} B`);
  // Earlier trials' matches in this window (cooldown 0) are the run's own: no extra execution is logged.
  assert.doesNotMatch(f.lines.join('\n'), /extra execution in the trial window/);
  // Slice wp4-spike-s2-minors: and no trial is flagged foreign, so no clean trial leaves the rows.
  const clean = JSON.parse(f.writes.get(resultsPath));
  assert.ok(clean.measurements.trials.every((tr) => tr.foreignExecution === undefined));
  for (const v of clean.verdicts) assert.equal(v.foreignTrials, 0, v.id);
  t.diagnostic(`raw file ${text.length} B for 50 trials and ${lists} polls (bound ${RAW_BOUND_BYTES} B)`);
  assert.doesNotMatch(text, /"properties"/);
  const summaries = JSON.parse(text).filter((e) => e.args[1] === 'job' && e.args[2] === 'execution');
  assert.equal(summaries.length, 50);
  for (const s of summaries) {
    assert.ok(s.polls > 1, `trial ${s.trial} polled ${s.polls} times`);
    assert.ok(s.kept.length >= 1 && s.kept.length <= MAX_KEPT_LISTS);
    assert.ok(s.kept.every((v) => v.executions.length <= MAX_KEPT_EXECUTIONS && v.older >= 100));
    assert.ok(s.cleanup && s.cleanup.executions.length <= MAX_KEPT_EXECUTIONS);
  }
  // The matched execution and the early start are in the trial's last kept view (with --cooldown 0 the previous
  // trial's execution, started inside the 2 s slack before this put, is in the window too).
  const third = summaries.find((s) => s.trial === 3).kept.at(-1).executions.map((e) => e.name);
  assert.ok(third.includes('caj-cotraining-moment-early3') && third.includes('caj-cotraining-moment-s2t3'), third.join(', '));
  assert.ok(!third.some((name) => name.includes('-old')), 'no earlier execution is listed');
});

test('the runbook quotes the raw bound, the interrupt grace and the peek wait the harness uses', () => {
  // Review F-m4 (RT25), F-m5 (RT32): editing the runbook's figure or the constant fails this test.
  const doc = readFileSync(RUNBOOK, 'utf8').replace(/\r\n/g, '\n');
  assert.ok(doc.includes(`under ${RAW_TRIAL_KB} KB a trial, under ${RAW_BOUND_KB} KB for 50 trials`), 'the runbook quotes RAW_TRIAL_KB and RAW_BOUND_KB');
  assert.ok(doc.includes(`waits ${INTERRUPT_GRACE_MS} ms`), 'the runbook quotes INTERRUPT_GRACE_MS');
  // Round 4 F-m2: step 12's peeks wait out the visibility timeout a trial's message is put with (the lead).
  assert.ok(doc.includes(`no earlier than ${MOMENT_LEAD_SECONDS} s after the last \`jobs\` command ended`), 'the runbook quotes MOMENT_LEAD_SECONDS');
  // Round 4 F-m1: the runbook says what the foreign-execution line means and counts.
  assert.ok(doc.includes('extra execution in the trial window') && doc.includes('foreignTrials'), 'the runbook explains a foreign execution');
  // Rework round 2 (F-M1): a foreign moment trial means a whole new run; a top-up never combines with the first.
  assert.ok(doc.includes(`only a whole new ${MOMENT_TRIALS_REQUIRED}-trial run`), 'the runbook quotes MOMENT_TRIALS_REQUIRED for the rerun');
  assert.ok(doc.includes('A shorter top-up run reads only as its own run'), 'the runbook says a top-up does not combine');
});

const rawSummary = (f) => {
  const [rawPath] = [...f.writes.keys()].filter((p) => p.endsWith('-raw.json'));
  const [s] = JSON.parse(f.writes.get(rawPath)).filter((e) => e.args[1] === 'job' && e.args[2] === 'execution');
  return s;
};

test('negative control: a burst of executions in one trial window is capped at MAX_KEPT_EXECUTIONS, the rest counted', async () => {
  // Review F-m3 (RT24): 8 executions start 3 s after the put and the trial's own 30 s after visible: 9 in the window.
  const clock = fakeClock();
  const az = fakeAz(clock, { burst: 8 });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--cooldown', '0', '--out-dir', OUT], f.deps), 0);
  const s = rawSummary(f);
  const inWindow = 9;
  assert.ok(inWindow > MAX_KEPT_EXECUTIONS);
  const view = s.kept.at(-1);
  assert.equal(view.executions.length, MAX_KEPT_EXECUTIONS);
  assert.equal(view.omitted, inWindow - MAX_KEPT_EXECUTIONS);
  assert.equal(s.cleanup.executions.length, MAX_KEPT_EXECUTIONS);
  assert.equal(s.cleanup.omitted, inWindow - MAX_KEPT_EXECUTIONS);
  assert.equal(jobsResults(f).measurements.trials[0].foreignExecution, undefined, 'a burst of early starts is not foreign');
});

test('negative control: a status churn past MAX_KEPT_LISTS views is counted in droppedLists', async () => {
  // Review F-m3 (RT24): an execution whose status flips on every list makes every later poll a changed view.
  const clock = fakeClock();
  const az = fakeAz(clock, { churn: true, liveOnly: true });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--lead', '30', '--cooldown', '0', '--out-dir', OUT], f.deps), 0);
  const s = rawSummary(f);
  assert.ok(s.polls > MAX_KEPT_LISTS + 2, `the trial polled ${s.polls} times`);
  assert.equal(s.kept.length, MAX_KEPT_LISTS);
  assert.ok(s.droppedLists > 0, 'the changed views past the cap are counted');
  // Every poll from the churned execution's start is a changed view (the first two polls precede it).
  assert.ok(s.kept.length + s.droppedLists >= s.polls - 2 && s.kept.length + s.droppedLists <= s.polls, `${s.kept.length} + ${s.droppedLists} of ${s.polls}`);
  assert.equal(jobsResults(f).measurements.trials[0].foreignExecution, undefined, 'a churned early start is not foreign');
});

test('negative control: jobs refuses to start while the job already has a running execution', async () => {
  // Review F-m2 (RT20): another trigger of the job is active; no message is put and nothing is written.
  const clock = fakeClock();
  const az = fakeAz(clock, { runningBefore: true });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '2', '--out-dir', OUT], f.deps), 1);
  assert.equal(az.calls.filter((c) => c.slice(0, 3).join(' ') === 'storage message put').length, 0);
  assert.equal(f.writes.size, 0);
  assert.match(f.lines.join('\n'), /running execution\(s\) caj-cotraining-moment-manual0 before trial 1: .*precondition 4.*refusing/);
});

const jobsResults = (f) => {
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  return JSON.parse(f.writes.get(resultsPath));
};
const stoppedNames = (az) =>
  az.calls.filter((c) => c.slice(0, 3).join(' ') === 'containerapp job stop').map((c) => c[c.indexOf('--job-execution-name') + 1]);

test('an execution of another trigger in a trial window is logged, stopped, and leaves the trial out of the rows', async () => {
  // Review F-m2 (RT20): the trials still match their own executions; the other one is named in the log and stopped.
  // Slice wp4-spike-s2-minors (round 4 F-m1): each trial is marked and left out of the rows. The stranger is in
  // the match's own list here, so the match-time check names it (each name once per trial).
  const clock = fakeClock();
  const az = fakeAz(clock, { foreign: true });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '2', '--out-dir', OUT], f.deps), 0);
  const { measurements, verdicts } = jobsResults(f);
  assert.deepEqual(measurements.trials.map((t) => t.execution.name), ['caj-cotraining-moment-s2t1', 'caj-cotraining-moment-s2t2']);
  assert.match(f.lines.join('\n'), /(CLEANUP|trial 1:) extra execution in the trial window: caj-cotraining-moment-manual1 /);
  assert.ok(stoppedNames(az).includes('caj-cotraining-moment-manual1'), stoppedNames(az).join(', '));
  assert.deepEqual(measurements.trials.map((t) => t.foreignExecution), [true, true]);
  for (const id of ['job-moment-lead', 'job-moment-fires']) {
    const r = byId(verdicts, id);
    assert.deepEqual([r.result, r.trials, r.foreignTrials], ['not-measured', 0, 2], id);
  }
});

/**
 * Wraps a fake az runner: after each message delete, the next execution list (the trial's cleanup list) is
 * passed to `edit(list, visibleIso, trialNumber)`, which may append to or replace it; `edit` returning a number
 * makes that list call fail with that status.
 */
function cleanupListEditor(az, edit) {
  let visible = null;
  let trial = 0;
  let afterDelete = false;
  return (args) => {
    const verb = args.slice(0, 4).join(' ');
    const answer = az.runner(args);
    if (verb.startsWith('storage message put')) {
      trial += 1;
      visible = JSON.parse(answer.stdout).timeNextVisible;
    }
    if (verb.startsWith('storage message delete')) afterDelete = true;
    if (verb === 'containerapp job execution list' && afterDelete) {
      afterDelete = false;
      const list = JSON.parse(answer.stdout);
      const out = edit(list, visible, trial);
      if (typeof out === 'number') return { status: out, stdout: '', stderr: 'synthetic list failure' };
      return { ...answer, stdout: JSON.stringify(out ?? list) };
    }
    return answer;
  };
}

const stranger = (name, visibleIso, afterSeconds, status) => ({
  name,
  properties: { startTime: new Date(Date.parse(visibleIso) + afterSeconds * 1000).toISOString(), status },
});

test('a foreign execution that appears after the match flags the trial at cleanup, whatever its status', async () => {
  // Round 4 F-m1: the polls never list the stranger (it starts 31 s after visible, after the match at 30 s, and
  // is added to the cleanup's list only), so only the cleanup's check can flag the trial.
  const clock = fakeClock();
  const az = fakeAz(clock, { liveOnly: true });
  const runner = cleanupListEditor(az, (list, visible, n) => [...list, stranger(`caj-cotraining-moment-manual${n}`, visible, 31, 'Succeeded')]);
  const f = fakeDeps(clock, az, { runner });
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '2', '--cooldown', '0', '--out-dir', OUT], f.deps), 0);
  const { measurements, verdicts } = jobsResults(f);
  assert.deepEqual(measurements.trials.map((t) => t.execution.name), ['caj-cotraining-moment-s2t1', 'caj-cotraining-moment-s2t2']);
  assert.deepEqual(measurements.trials.map((t) => t.foreignExecution), [true, true]);
  const log = f.lines.join('\n');
  assert.match(log, /CLEANUP extra execution in the trial window: caj-cotraining-moment-manual1 /);
  assert.match(log, /trial 1\/2 started .*\(foreign execution in the window: left out of the rows; rerun\)/);
  assert.doesNotMatch(log, /trial \d: extra execution/, 'no poll listed the stranger');
  for (const id of ['job-moment-lead', 'job-moment-fires']) {
    const r = byId(verdicts, id);
    assert.deepEqual([r.result, r.trials, r.foreignTrials], ['not-measured', 0, 2], id);
  }
  assert.ok(!stoppedNames(az).some((name) => name.includes('manual')), 'a stranger that has ended is not stopped');
});

test('a foreign execution that starts first is matched as the trial\'s own, and the match-time check flags the trial', async () => {
  // Round 4 F-m1, rework round 2 (F-M2): a live-only list, as a real one is. The stranger starts 29 s after
  // visible and the trial's own 30 s after, within one 2 s poll, so the poll that matches the stranger lists the
  // own beside it. The cleanup's list fails, so only the match-time check can flag the trial.
  const clock = fakeClock();
  const az = fakeAz(clock, { foreignFirst: 29, liveOnly: true });
  const runner = cleanupListEditor(az, () => 1);
  const f = fakeDeps(clock, az, { runner });
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--out-dir', OUT], f.deps), 0);
  const { measurements, verdicts } = jobsResults(f);
  const [trial] = measurements.trials;
  assert.equal(trial.execution.name, 'caj-cotraining-moment-first1', 'the wrong match the review describes');
  assert.equal(trial.foreignExecution, true);
  const log = f.lines.join('\n');
  assert.match(log, /trial 1: extra execution in the trial window: caj-cotraining-moment-s2t1 /);
  assert.match(log, /CLEANUP execution list failed/);
  const lead = byId(verdicts, 'job-moment-lead');
  assert.deepEqual([lead.result, lead.trials, lead.foreignTrials], ['not-measured', 0, 1]);
});

test('a foreign execution that starts first, alone at the match, is caught at cleanup once the trial\'s own has started', async () => {
  // Rework round 2 (F-m2): a live-only list, so the poll that matches the stranger (10 s after visible) cannot
  // list the trial's own (30 s). The cleanup's list is given the own, as when it has started by then: only the
  // cleanup's check can flag the trial, and it names the own once.
  const clock = fakeClock();
  const az = fakeAz(clock, { foreignFirst: true, liveOnly: true });
  const runner = cleanupListEditor(az, (list, visible) =>
    list.some((e) => e.name === 'caj-cotraining-moment-s2t1') ? list : [...list, stranger('caj-cotraining-moment-s2t1', visible, 30, 'Running')],
  );
  const f = fakeDeps(clock, az, { runner });
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--out-dir', OUT], f.deps), 0);
  const { measurements, verdicts } = jobsResults(f);
  const [trial] = measurements.trials;
  assert.equal(trial.execution.name, 'caj-cotraining-moment-first1');
  assert.equal(trial.foreignExecution, true);
  const log = f.lines.join('\n');
  assert.equal(log.match(/extra execution in the trial window: caj-cotraining-moment-s2t1 /g)?.length, 1, log);
  assert.match(log, /CLEANUP extra execution in the trial window: caj-cotraining-moment-s2t1 /);
  assert.doesNotMatch(log, /trial 1: extra execution/, 'the match-time list held no second execution');
  assert.deepEqual([byId(verdicts, 'job-moment-lead').trials, byId(verdicts, 'job-moment-lead').foreignTrials], [0, 1]);
  assert.ok(stoppedNames(az).includes('caj-cotraining-moment-first1'), 'the running stranger is stopped by the cleanup');
});

test('limit: a foreign execution that starts first goes unseen when the trial\'s own has not started by the cleanup', async () => {
  // Rework round 2 (F-M2): pins the residual docs/spikes/S-2.md precondition 4 and DECISIONS name. A live-only
  // list, the stranger 10 s after visible, the trial's own 30 s after, and the cleanup lists at once after the
  // match: neither check sees a second execution, so the trial reads measured with the stranger's latency.
  // Closing it (a post-match observation window, an execution-name marker) is deferred; a change that does
  // close it fails this test on purpose and updates the runbook with it.
  const clock = fakeClock();
  const az = fakeAz(clock, { foreignFirst: true, liveOnly: true });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--out-dir', OUT], f.deps), 0);
  const { measurements, verdicts } = jobsResults(f);
  const [trial] = measurements.trials;
  assert.equal(trial.execution.name, 'caj-cotraining-moment-first1');
  assert.equal(trial.foreignExecution, undefined);
  assert.doesNotMatch(f.lines.join('\n'), /extra execution in the trial window/);
  const lead = byId(verdicts, 'job-moment-lead');
  assert.deepEqual([lead.trials, lead.foreignTrials, lead.observed], [1, 0, 10], "the stranger's 10 s is measured");
});

test('a foreign trial that errored stays a failed trial, and the run exits 1', async () => {
  // Rework round 2 (F-m1): the trial's list call fails (an az error) and its cleanup's list holds a stranger. The
  // trial is marked foreign, but an az error is a failure whatever else the window held.
  const clock = fakeClock();
  const az = fakeAz(clock, { throwListOnce: true });
  const runner = cleanupListEditor(az, (list, visible, n) => [...list, stranger(`caj-cotraining-moment-manual${n}`, visible, 31, 'Running')]);
  const f = fakeDeps(clock, az, { runner });
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '2', '--out-dir', OUT], f.deps), 1);
  const { measurements, verdicts } = jobsResults(f);
  const [trial] = measurements.trials;
  assert.match(trial.error, /synthetic failure/);
  assert.equal(trial.foreignExecution, true);
  assert.match(f.lines.join('\n'), /CLEANUP extra execution in the trial window: caj-cotraining-moment-manual1 /);
  const lead = byId(verdicts, 'job-moment-lead');
  assert.deepEqual([lead.result, lead.trials, lead.errored, lead.failedTrials, lead.foreignTrials], ['fail', 1, 1, 1, 0]);
});

test('a mixed run: one flagged trial among clean ones keeps the clean trials on the lead row', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { liveOnly: true });
  const runner = cleanupListEditor(az, (list, visible, n) => (n === 2 ? [...list, stranger('caj-cotraining-moment-manual2', visible, 31, 'Running')] : list));
  const f = fakeDeps(clock, az, { runner });
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '3', '--out-dir', OUT], f.deps), 0);
  const { measurements, verdicts } = jobsResults(f);
  assert.deepEqual(measurements.trials.map((t) => t.foreignExecution === true), [false, true, false]);
  const lead = byId(verdicts, 'job-moment-lead');
  assert.deepEqual([lead.result, lead.trials, lead.foreignTrials], ['pass', 2, 1]);
  assert.match(lead.foreignNote, /1 trial\(s\) saw an execution in the trial window .*rerun them/);
  const fires = byId(verdicts, 'job-moment-fires');
  assert.deepEqual([fires.result, fires.trials, fires.foreignTrials], ['not-measured', 2, 1]);
  assert.ok(stoppedNames(az).includes('caj-cotraining-moment-manual2'), 'the running stranger is stopped');
});

test('negative control: Ctrl-C in a jobs trial marks it interrupted, leaves it out of the rows, and a second press still writes the results', async () => {
  // Review RT22: two presses during trial 3's polls, after its put and before its match.
  const clock = fakeClock();
  const az = fakeAz(clock, { liveOnly: true });
  let interrupt = null;
  let puts = 0;
  let listsInTrial3 = 0;
  const runner = (args) => {
    const verb = args.slice(0, 4).join(' ');
    if (verb.startsWith('storage message put')) puts += 1;
    if (verb === 'containerapp job execution list' && puts === 3) {
      listsInTrial3 += 1;
      if (listsInTrial3 === 2) {
        interrupt();
        interrupt();
      }
    }
    return az.runner(args);
  };
  const f = fakeDeps(clock, az, {
    runner,
    onInterrupt: (fn) => {
      interrupt = fn;
    },
  });
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '5', '--out-dir', OUT], f.deps), 0);
  const [resultsPath] = [...f.writes.keys()].filter((p) => /S-2-jobs-moment-\d{8}T\d{6}Z\.json$/.test(p));
  assert.ok(resultsPath, 'the results file is written');
  const { measurements, verdicts } = JSON.parse(f.writes.get(resultsPath));
  assert.equal(measurements.trials.length, 3);
  assert.equal(measurements.trials[2].interrupted, true);
  assert.equal(measurements.trials[2].execution, null);
  assert.ok(!measurements.trials[0].interrupted && !measurements.trials[1].interrupted);
  const lead = byId(verdicts, 'job-moment-lead');
  assert.deepEqual([lead.result, lead.trials, lead.failedTrials, lead.unmatched, lead.interruptedTrials], ['pass', 2, 0, 0, 1]);
  const fires = byId(verdicts, 'job-moment-fires');
  assert.deepEqual([fires.result, fires.failedTrials, fires.interruptedTrials], ['not-measured', 0, 1]);
  const log = f.lines.join('\n');
  assert.match(log, /Ctrl-C: stopping; the current trial is cleaned up and the results file is written/);
  assert.match(log, /Ctrl-C again: already stopping/);
  assert.match(log, /trial 3\/5 interrupted/);
  // Trial 3's message is deleted (three deletes for three puts) and no fourth put follows.
  assert.equal(az.calls.filter((c) => c.slice(0, 3).join(' ') === 'storage message delete').length, 3);
  assert.equal(puts, 3);
});

test('negative control: a Ctrl-C that ends the in-flight az call marks the trial interrupted, never failed', async () => {
  // Review F-M1: the press reaches the az child too, so the call fails before the press's listener runs (here
  // on the next event-loop turn, as a real signal is delivered after spawnSync returns). Once on trial 3's
  // second execution list, once on trial 3's put (no message to clean up).
  for (const at of ['list', 'put']) {
    const clock = fakeClock();
    const az = fakeAz(clock, { liveOnly: true });
    let interrupt = null;
    let puts = 0;
    let listsInTrial3 = 0;
    const runner = (args) => {
      const verb = args.slice(0, 4).join(' ');
      const killed = () => {
        setImmediate(() => interrupt());
        return { status: 130, stdout: '', stderr: 'KeyboardInterrupt' };
      };
      if (verb.startsWith('storage message put')) {
        puts += 1;
        if (at === 'put' && puts === 3) return killed();
      }
      if (verb === 'containerapp job execution list' && puts === 3 && at === 'list') {
        listsInTrial3 += 1;
        if (listsInTrial3 === 2) return killed();
      }
      return az.runner(args);
    };
    const f = fakeDeps(clock, az, {
      runner,
      onInterrupt: (fn) => {
        interrupt = fn;
      },
    });
    assert.equal(await run(['jobs', '--job', 'moment', '--trials', '5', '--out-dir', OUT], f.deps), 0, at);
    const [resultsPath] = [...f.writes.keys()].filter((p) => /S-2-jobs-moment-\d{8}T\d{6}Z\.json$/.test(p));
    assert.ok(resultsPath, `the results file is written (${at})`);
    const { measurements, verdicts } = JSON.parse(f.writes.get(resultsPath));
    assert.equal(measurements.trials.length, 3, at);
    assert.equal(measurements.trials[2].interrupted, true, at);
    assert.equal(measurements.trials[2].error, undefined, at);
    const lead = byId(verdicts, 'job-moment-lead');
    assert.deepEqual([lead.result, lead.trials, lead.failedTrials, lead.errored, lead.interruptedTrials], ['pass', 2, 0, 0, 1], at);
    const log = f.lines.join('\n');
    assert.match(log, /Ctrl-C: stopping; the current trial is cleaned up and the results file is written/, at);
    assert.match(log, /trial 3: an az call ended with the Ctrl-C .*interrupted, not failed/, at);
    assert.match(log, /trial 3\/5 interrupted/, at);
    assert.doesNotMatch(log, /trial 3 failed/, at);
    // A cut list still cleans up trial 3's message; a cut put has no message id to delete.
    assert.equal(az.calls.filter((c) => c.slice(0, 3).join(' ') === 'storage message delete').length, at === 'list' ? 3 : 2, at);
    assert.equal(puts, 3, at);
  }
});

test('negative control: a Ctrl-C that lands several turns after the failed az call still reads interrupted', async () => {
  // Task (a), review RT32: the press reaches the listener 100 ms after the az call returned nonzero (a loaded
  // loop), inside the real INTERRUPT_GRACE_MS (the harness has no grace seam). The trial reads interrupted and
  // is left out of job-moment-lead, never errored or failed. Once on a list, once on a put.
  assert.ok(INTERRUPT_GRACE_MS > 100);
  for (const at of ['list', 'put']) {
    const clock = fakeClock();
    const az = fakeAz(clock, { liveOnly: true });
    let interrupt = null;
    let puts = 0;
    let listsInTrial3 = 0;
    const runner = (args) => {
      const verb = args.slice(0, 4).join(' ');
      const killed = () => {
        setTimeout(() => interrupt(), 100);
        return { status: 130, stdout: '', stderr: 'KeyboardInterrupt' };
      };
      if (verb.startsWith('storage message put')) {
        puts += 1;
        if (at === 'put' && puts === 3) return killed();
      }
      if (verb === 'containerapp job execution list' && puts === 3 && at === 'list') {
        listsInTrial3 += 1;
        if (listsInTrial3 === 2) return killed();
      }
      return az.runner(args);
    };
    const f = fakeDeps(clock, az, {
      runner,
      onInterrupt: (fn) => {
        interrupt = fn;
      },
    });
    assert.equal(await run(['jobs', '--job', 'moment', '--trials', '5', '--out-dir', OUT], f.deps), 0, at);
    const [resultsPath] = [...f.writes.keys()].filter((p) => /S-2-jobs-moment-\d{8}T\d{6}Z\.json$/.test(p));
    const { measurements, verdicts } = JSON.parse(f.writes.get(resultsPath));
    assert.equal(measurements.trials.length, 3, at);
    assert.equal(measurements.trials[2].interrupted, true, at);
    assert.equal(measurements.trials[2].error, undefined, at);
    const lead = byId(verdicts, 'job-moment-lead');
    assert.deepEqual([lead.result, lead.trials, lead.failedTrials, lead.errored, lead.interruptedTrials], ['pass', 2, 0, 0, 1], at);
    const log = f.lines.join('\n');
    assert.match(log, /trial 3: an az call ended with the Ctrl-C .*interrupted, not failed/, at);
    assert.doesNotMatch(log, /trial 3 failed/, at);
  }
});

test('an execution name with a shell metacharacter never reaches the runner', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { execName: 'caj-cotraining-moment-x&calc' });
  const f = fakeDeps(clock, az);
  await run(['jobs', '--job', 'moment', '--trials', '1', '--out-dir', OUT], f.deps);
  assert.ok(az.calls.flat().every((a) => !a.includes('&')));
  assert.match(f.lines.join('\n'), /CLEANUP stop .* failed: refusing az argument/);
});

/**
 * A fake WebSocket: opens, echoes every frame and closes on the next turn; records what was sent. With
 * `silentAfter`, each socket echoes only its first N frames and then goes silent with no close (a silent
 * drop). With `neverOpen`, a socket stays CONNECTING and `send` throws, as the WebSocket API does.
 */
function fakeSocketFactory(sent, { silentAfter = Infinity, neverOpen = false, silentOn = null } = {}) {
  return () => {
    const listeners = new Map();
    const emit = (type, ev) => queueMicrotask(() => (listeners.get(type) ?? []).forEach((fn) => fn(ev)));
    let echoed = 0;
    const sock = {
      addEventListener: (type, fn) => listeners.set(type, [...(listeners.get(type) ?? []), fn]),
      send: (frame) => {
        if (neverOpen) throw new Error('InvalidStateError: still CONNECTING');
        sent.push(frame);
        if (echoed < silentAfter && !silentOn?.(frame)) {
          echoed += 1;
          emit('message', { data: frame });
        }
      },
      close: (code, reason) => emit('close', { code, reason }),
    };
    if (!neverOpen) emit('open', {});
    return sock;
  };
}

test('ws holds, probes idle periods and times the cold start on fakes; frames are synthetic only', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  const sent = [];
  const dir = OUT;
  const f = fakeDeps(clock, az, { ws: fakeSocketFactory(sent) });
  const code = await run(['ws', '--hold', '600', '--idle', '60,180', '--sample-every', '300', '--out-dir', dir], f.deps);
  assert.equal(code, 0);
  assert.ok(sent.length > 0 && sent.every((s) => s.startsWith('synthetic-s2:')));
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  const results = JSON.parse(f.writes.get(resultsPath));
  assert.equal(byId(results.verdicts, 'ws-cold-first-echo').result, 'pass');
  assert.equal(byId(results.verdicts, 'ws-idle').result, 'pass');
  // A 600 s hold is shorter than the stated 7200 s: not measured, never pass.
  assert.equal(byId(results.verdicts, 'ws-survives-2h').result, 'not-measured');
  assert.doesNotMatch(f.writes.get(resultsPath), /azurecontainerapps\.io/);
});

test('negative control: a hold whose echoes stop with no close reads fail, never pass', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  const sent = [];
  const f = fakeDeps(clock, az, { ws: fakeSocketFactory(sent, { silentAfter: 3 }) });
  assert.equal(await run(['ws', '--hold', '7200', '--idle', '60', '--out-dir', OUT], f.deps), 1);
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  const results = JSON.parse(f.writes.get(resultsPath));
  const hold = byId(results.verdicts, 'ws-survives-2h');
  assert.equal(hold.result, 'fail');
  assert.equal(hold.missedEchoes.length, 1);
  assert.ok(hold.observed < 7200);
  assert.ok(!results.measurements.events.some((e) => e.type === 'hold-end'));
});

test('a socket that never opens is recorded and the ws run still writes its results, on a clock with or without timeout', async () => {
  // { timeout: false }: the socket waits fall back to clock.sleep (measure.mjs openSocket).
  for (const clockOptions of [{}, { timeout: false }]) {
    const clock = fakeClock(clockOptions);
    assert.equal(typeof clock.timeout, clockOptions.timeout === false ? 'undefined' : 'function');
    const az = fakeAz(clock);
    const f = fakeDeps(clock, az, { ws: fakeSocketFactory([], { neverOpen: true }) });
    assert.equal(await run(['ws', '--hold', '600', '--idle', '60,180', '--out-dir', OUT], f.deps), 1);
    const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
    const results = JSON.parse(f.writes.get(resultsPath));
    const events = results.measurements.events;
    assert.equal(events.filter((e) => e.type === 'open-failed').length, 4, 'cold, two idle periods and the hold');
    assert.ok(events.filter((e) => e.type === 'open-failed').every((e) => e.reason === 'timeout'));
    assert.equal(byId(results.verdicts, 'ws-cold-first-echo').result, 'fail');
    assert.equal(byId(results.verdicts, 'ws-cold-first-echo').openFailed.reason, 'timeout');
    const idle = byId(results.verdicts, 'ws-idle');
    assert.equal(idle.result, 'fail');
    assert.ok(idle.periods.every((p) => p.openFailed && !p.echoed));
    assert.equal(byId(results.verdicts, 'ws-survives-2h').result, 'not-measured');
  }
});

test('negative control: the hold sends a beat while a replica sample is outstanding', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  const order = [];
  // A slow az: the sample resolves several turns later and past the echo timeout on the fake clock.
  const runnerAsync = (args) => {
    order.push('sample-start');
    const r = az.runner(args);
    return new Promise((resolvePromise) => {
      let turns = 0;
      const turn = () => {
        turns += 1;
        if (turns < 5) return setImmediate(turn);
        clock.ms += (ECHO_TIMEOUT_SECONDS + 5) * 1000;
        order.push('sample-end');
        return resolvePromise(r);
      };
      setImmediate(turn);
    });
  };
  const f = fakeDeps(clock, az, { ws: fakeSocketFactory(order), runnerAsync });
  assert.equal(await run(['ws', '--hold', '600', '--idle', '60', '--sample-every', '300', '--out-dir', OUT], f.deps), 0);
  const start = order.indexOf('sample-start');
  const beat = order.indexOf('synthetic-s2:hb:1');
  const end = order.indexOf('sample-end');
  assert.ok(start >= 0 && start < beat && beat < end, `order: ${order.slice(0, 8).join(', ')}`);
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  const { measurements } = JSON.parse(f.writes.get(resultsPath));
  const hold = parseWsTrace(measurements.events).hold;
  assert.deepEqual(hold.missedEchoes, []);
  assert.deepEqual(hold.closes, []);
  assert.ok(hold.replicaSamples >= 2, 'the samples are recorded');
  assert.ok(measurements.events.some((e) => e.type === 'hold-end'));
});

test('negative control: Ctrl-C during the zero-replica wait opens no socket and still writes the results', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  let interrupt = null;
  let replicaCalls = 0;
  let sockets = 0;
  // The api stays at 1 replica, and Ctrl-C arrives at the second count, inside the wait.
  const runner = (args) => {
    if (args[0] === 'containerapp' && args[1] === 'replica') {
      replicaCalls += 1;
      if (replicaCalls === 2) interrupt();
      return { status: 0, stdout: JSON.stringify([{ name: 'r1' }]), stderr: '' };
    }
    return az.runner(args);
  };
  const factory = fakeSocketFactory([]);
  const f = fakeDeps(clock, az, {
    runner,
    onInterrupt: (fn) => {
      interrupt = fn;
    },
    ws: (url) => {
      sockets += 1;
      return factory(url);
    },
  });
  assert.equal(await run(['ws', '--hold', '600', '--idle', '60', '--out-dir', OUT], f.deps), 0);
  assert.equal(replicaCalls, 2);
  assert.equal(sockets, 0, 'no socket opens after the interrupt');
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  assert.ok(resultsPath, 'a results file is written');
  const { measurements } = JSON.parse(f.writes.get(resultsPath));
  assert.ok(!measurements.events.some((e) => e.type === 'connect'));
  assert.match(f.lines.join('\n'), /interrupted before the cold connect/);
});

test('negative control: the az account answer\'s email never reaches a results file', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { accountUser: SYNTHETIC_EMAIL });
  const f = fakeDeps(clock, az);
  assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--out-dir', OUT], f.deps), 0);
  assert.equal(f.writes.size, 2);
  for (const t of f.writes.values()) {
    assert.doesNotMatch(t, /user-synthetic|@/);
    assertClean(t);
  }
  // The raw file keeps only the subscription name from the account answer: no id, tenant or user.
  const [rawPath] = [...f.writes.keys()].filter((p) => p.endsWith('-raw.json'));
  const account = JSON.parse(f.writes.get(rawPath)).find((e) => e.args[0] === 'account');
  assert.deepEqual(account.value, { name: 'AgentFabrikken-Central' });
});

test('negative control: a refused raw write keeps the measurements, and a refused results text leaves a refused file', async () => {
  {
    const clock = fakeClock();
    const f = fakeDeps(clock, fakeAz(clock, { rawSecretWord: true }));
    assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--out-dir', OUT], f.deps), 1);
    const paths = [...f.writes.keys()];
    assert.equal(paths.filter((p) => p.endsWith('-raw.json')).length, 0, 'the raw file is not written');
    const [resultsPath] = paths.filter((p) => p.endsWith('.json'));
    const results = JSON.parse(f.writes.get(resultsPath));
    assert.equal(results.measurements.trials.length, 1);
    assert.equal(results.measurements.trials[0].execution.name, 'caj-cotraining-moment-s2t1');
    assert.match(f.lines.join('\n'), /raw az answers match passwd: .*-raw\.json is not written/);
  }
  {
    const clock = fakeClock();
    const f = fakeDeps(clock, fakeAz(clock, { execName: `caj-cotraining-moment-pass${'word'}1` }));
    assert.equal(await run(['jobs', '--job', 'moment', '--trials', '1', '--out-dir', OUT], f.deps), 1);
    const paths = [...f.writes.keys()];
    assert.deepEqual(paths.map((p) => p.replace(/^.*S-2-jobs-moment-\d{8}T\d{6}Z/, '')), ['-refused.json']);
    const text = f.writes.get(paths[0]);
    assert.doesNotThrow(() => assertClean(text));
    const partial = JSON.parse(text);
    assert.equal(partial.refused, 'passwd');
    assert.equal(partial.kind, 'jobs');
    assert.equal(partial.measurements.trials.length, 1);
    assert.equal(partial.measurements.trials[0].execution.name, '<refused>');
    assert.ok(partial.verdicts.length > 0);
  }
});

test('negative control: a hold whose final probe gets no echo has no hold-end, reads fail and exits 1', async () => {
  // Review RT10, RT25: every beat echoes, only the final probe does not.
  const clock = fakeClock();
  const az = fakeAz(clock);
  const sent = [];
  const silentOn = (frame) => frame === 'synthetic-s2:final';
  const f = fakeDeps(clock, az, { ws: fakeSocketFactory(sent, { silentOn }) });
  const code = await run(['ws', '--hold', '7200', '--idle', '60', '--sample-every', '300', '--out-dir', OUT], f.deps);
  assert.ok(sent.includes('synthetic-s2:final'), 'the final probe is sent');
  assert.ok(sent.filter((x) => x.startsWith('synthetic-s2:hb:')).length >= 7200 / WS_HEARTBEAT_SECONDS - 1, 'the beats ran the whole hold');
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  const results = JSON.parse(f.writes.get(resultsPath));
  const hold = results.measurements.events.filter((e) => e.phase === 'hold');
  assert.ok(!hold.some((e) => e.type === 'hold-end'), 'no hold-end');
  const last = hold.filter((e) => e.type !== 'close').at(-1);
  assert.deepEqual([last.type, last.beat], ['echo-missed', 'final']);
  assert.equal(byId(results.verdicts, 'ws-survives-2h').result, 'fail');
  assert.equal(code, 1);
});

test('negative control: ws and jobs refuse an api whose minReplicas is not 0', async () => {
  // Review RT3: not only preflight; a min-1 api would read the ws rows on a question that no longer applies.
  for (const argv of [['ws', '--hold', '600', '--idle', '60'], ['jobs', '--job', 'moment', '--trials', '1']]) {
    const clock = fakeClock();
    const az = fakeAz(clock, { minReplicas: 1 });
    let sockets = 0;
    const f = fakeDeps(clock, az, {
      ws: (url) => {
        sockets += 1;
        return fakeSocketFactory([])(url);
      },
    });
    assert.equal(await run([...argv, '--out-dir', OUT], f.deps), 1, argv[0]);
    assert.match(f.lines.join('\n'), /minReplicas is 1, not 0: .*refusing/, argv[0]);
    assert.equal(sockets, 0, argv[0]);
    assert.ok(!az.calls.some((c) => c.includes('put') || c.includes('replica')), `${argv[0]}: nothing measured`);
    assert.equal(f.writes.size, 0, argv[0]);
  }
});

test('negative control: an idle probe with no echo and no close gets a fresh socket for the next period', async () => {
  // Review RT4: each socket echoes nothing and never closes (a silent drop); every period reconnects.
  const clock = fakeClock();
  const az = fakeAz(clock);
  const f = fakeDeps(clock, az, { ws: fakeSocketFactory([], { silentAfter: 0 }) });
  await run(['ws', '--hold', '600', '--idle', '60,180,300', '--out-dir', OUT], f.deps);
  const [resultsPath] = [...f.writes.keys()].filter((p) => p.endsWith('.json') && !p.endsWith('-raw.json'));
  const { measurements } = JSON.parse(f.writes.get(resultsPath));
  const idle = measurements.events.filter((e) => e.phase === 'idle');
  assert.equal(idle.filter((e) => e.type === 'connect').length, 3, 'one socket per period');
  assert.deepEqual(
    idle.filter((e) => e.type === 'idle-result').map((e) => [e.idleSeconds, e.echoed]),
    [[60, false], [180, false], [300, false]],
  );
});

test('negative control: Ctrl-C in an idle wait ends it at once, probes nothing more, and a second press is logged', async () => {
  // Review RT5, RT12: the 900 s wait never resolves on this clock; only the interrupt can end it.
  const clock = fakeClock();
  const sleep = clock.sleep;
  let interrupt = null;
  clock.sleep = (ms) => {
    if (ms === 900 * 1000) {
      interrupt();
      interrupt();
      return new Promise(() => {});
    }
    return sleep(ms);
  };
  const sent = [];
  const f = fakeDeps(clock, fakeAz(clock), {
    ws: fakeSocketFactory(sent),
    onInterrupt: (fn) => {
      interrupt = fn;
    },
  });
  assert.equal(await run(['ws', '--hold', '600', '--idle', '60,900,300', '--out-dir', OUT], f.deps), 0);
  assert.ok(sent.includes('synthetic-s2:idle:60'));
  assert.ok(!sent.some((x) => x === 'synthetic-s2:idle:900' || x === 'synthetic-s2:idle:300' || x.startsWith('synthetic-s2:hb:')));
  const log = f.lines.join('\n');
  assert.match(log, /Ctrl-C: stopping; the open socket is closed and the results file is written/);
  assert.match(log, /Ctrl-C again: already stopping/);
  assert.ok([...f.writes.keys()].some((p) => /S-2-ws-\d{8}T\d{6}Z\.json$/.test(p)), 'the results file is written');
});

test('onSigint keeps its listener, so a second Ctrl-C reaches it too', () => {
  // process.emit calls the listeners only: no signal is raised and nothing is killed.
  let presses = 0;
  const before = process.listenerCount('SIGINT');
  const remove = onSigint(() => {
    presses += 1;
  });
  try {
    process.emit('SIGINT');
    process.emit('SIGINT');
    assert.equal(presses, 2);
    assert.equal(process.listenerCount('SIGINT'), before + 1);
  } finally {
    remove();
  }
  assert.equal(process.listenerCount('SIGINT'), before);
});

test('ws refuses to start when the spike flag is not on', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock, { flag: null });
  const f = fakeDeps(clock, az, { ws: fakeSocketFactory([]) });
  assert.equal(await run(['ws', '--hold', '60', '--out-dir', OUT], f.deps), 1);
  assert.match(f.lines.join('\n'), /COTRAINING_SPIKE_S2 is not on/);
});

test('pulls writes the query to a file and needs the allowance inputs for a verdict', async () => {
  const clock = fakeClock();
  const az = fakeAz(clock);
  const f = fakeDeps(clock, az);
  const dir = OUT;
  const jobsIn = join(SAMPLES, 'results-pass.json');
  assert.equal(await run(['pulls', '--since', '2026-12-28T09:00:00Z', '--jobs-in', jobsIn, '--out-dir', dir], f.deps), 0);
  const query = az.calls.find((c) => c.includes('query') && c.includes('log-analytics'));
  assert.ok(query[query.indexOf('--analytics-query') + 1].startsWith('@'));
  const [resultsPath] = [...f.writes.keys()].filter((p) => /S-2-pulls-\d{8}T\d{6}Z\.json$/.test(p));
  const results = JSON.parse(f.writes.get(resultsPath));
  assert.equal(results.params.executions, 50);
  assert.deepEqual(results.params.jobsIn, ['results-pass.json']);
  assert.equal(byId(results.verdicts, 'pull-allowance').result, 'needs-allowance');
  assert.deepEqual(recomputeVerdicts(results), results.verdicts);
  const g = fakeDeps(clock, fakeAz(clock, { extensions: [] }));
  assert.equal(await run(['pulls', '--since', '2026-12-28T09:00:00Z', '--jobs-in', jobsIn, '--out-dir', dir], g.deps), 1);
  assert.match(g.lines.join('\n'), /log-analytics extension is not installed/);
  assert.equal(await run(['pulls', '--out-dir', dir], f.deps), 1);
});

test('pulls records the measured jobs, so tick pulls never count and verdict recomputes the same rows', async () => {
  const clock = fakeClock();
  const f = fakeDeps(clock, fakeAz(clock, { pullRows: 'pull-rows-tick.json' }));
  const jobsIn = join(SAMPLES, 'results-pass.json');
  assert.equal(await run(['pulls', '--since', '2026-12-28T09:00:00Z', '--jobs-in', jobsIn, '--out-dir', OUT], f.deps), 0);
  const [resultsPath] = [...f.writes.keys()].filter((p) => /S-2-pulls-\d{8}T\d{6}Z\.json$/.test(p));
  const results = JSON.parse(f.writes.get(resultsPath));
  assert.deepEqual(results.params.jobs, ['caj-cotraining-moment']);
  // The moment file measured the moment job only: its 2 pulls count, the media's and the tick's do not.
  assert.equal(byId(results.verdicts, 'pull-allowance').pulls, 2);
  assert.equal(byId(results.verdicts, 'pull-allowance').pullsPerExecution, 0.04);
  assert.deepEqual(recomputeVerdicts(results), results.verdicts);
  // Runbook step 13's check: no results file holds an '@' (the query file's @path is recorded as <query-file>).
  for (const [p, t] of f.writes) if (/S-2-.*\.json$/.test(p)) assert.doesNotMatch(t, /@/, p);
});

test('verdict exits 1 on the over-threshold results file and 0 on the passing one', async () => {
  const clock = fakeClock();
  const f = fakeDeps(clock, fakeAz(clock));
  assert.equal(await run(['verdict', '--in', join(SAMPLES, 'results-over.json')], f.deps), 1);
  assert.match(f.lines.join('\n'), /job-moment-lead fail observed=91 threshold=90 s \(stated, design\/ARCH-EVALUATION\.md:151\)/);
  assert.equal(await run(['verdict', '--in', join(SAMPLES, 'results-pass.json')], f.deps), 0);
});
