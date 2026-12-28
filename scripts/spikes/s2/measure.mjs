#!/usr/bin/env node
// Spike S-2 (E4-0) measurement harness. Runs only in a session that holds az and network access, against the
// CoTraining hosted environment (subscription AgentFabrikken-Central, resource group rg-cotraining), in the
// order docs/spikes/S-2.md gives. Nothing in this repository's check runs it against Azure: s2.test.mjs drives
// `run` with a fake az runner, a fake WebSocket and a fake clock.
//
//   node scripts/spikes/s2/measure.mjs preflight
//       checks the az subscription and group, finds the storage account, the api host, the Log Analytics
//       workspace, the api's minReplicas (must be 0) and whether COTRAINING_SPIKE_S2 is set; writes nothing
//   node scripts/spikes/s2/measure.mjs jobs --job moment|media [--trials 50] [--lead 90] [--cooldown 120]
//       per trial: a synthetic message with a visibility delay, the execution it starts, then always the
//       message deleted and the execution stopped (also on an error and on Ctrl-C)
//   node scripts/spikes/s2/measure.mjs ws [--hold 7200] [--idle 60,180,300,900] [--sample-every 300]
//       cold start from 0 replicas, idle periods, a 2 h hold with a 25 s synthetic heartbeat; needs the flag on
//   node scripts/spikes/s2/measure.mjs pulls --since <ISO time> --jobs-in <jobs results.json> [--jobs-in ...]
//       [--image-mb N --allowance-gb N --executions-per-month N]
//       image pulls from the Container Apps system log since the given time; the jobs results files give the
//       executions in the window (the denominator of pulls per execution)
//   node scripts/spikes/s2/measure.mjs verdict --in <results.json>
//       recomputes a results file's verdicts offline; exit 0 when none is fail
//
// Common flags: --out-dir <dir> (default docs/spikes/results), --commit <sha> (recorded in the results file),
// --threshold <id>=<n> (a proposed threshold only; a stated one cannot be overridden).
//
// Zero dependencies (Node 22.13+: the global WebSocket). Every az argument is checked before it is spawned
// (no whitespace, no shell metacharacter), because on Windows az is az.cmd and runs through cmd.exe; the one
// KQL query goes through a file (`@file`). Every file it writes is redacted and checked for anything shaped
// like a token, key or connection string first.
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import {
  MAX_HOLD_SECONDS,
  MAX_IDLE_SECONDS,
  MAX_TRIALS,
  MATCH_SLACK_SECONDS,
  MOMENT_LEAD_SECONDS,
  SYNTHETIC_PREFIX,
  WS_HEARTBEAT_SECONDS,
  assertClean,
  buildResults,
  earlyStarts,
  executionsFromJobsResults,
  foreignExecutions,
  formatVerdict,
  jobsVerdicts,
  matchTrial,
  parseExecutions,
  parsePullRows,
  parseQueuePut,
  parseWsTrace,
  pullsVerdicts,
  recomputeVerdicts,
  jobNamesFromJobsResults,
  redact,
  scrubForbidden,
  thresholdFor,
  wsVerdicts,
} from './lib.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
export const DEFAULT_OUT_DIR = join(ROOT, 'docs', 'spikes', 'results');

// The only target this harness measures.
export const SUBSCRIPTION = 'AgentFabrikken-Central';
export const GROUP = 'rg-cotraining';
export const API_APP = 'ca-cotraining-api';
export const WORKSPACE = 'log-cotraining';
export const JOBS = Object.freeze({
  moment: { app: 'caj-cotraining-moment', queue: 'moment-fires' },
  media: { app: 'caj-cotraining-media', queue: 'media-jobs' },
});
export const SPIKE_ENV = 'COTRAINING_SPIKE_S2';
const STORAGE_NAME = /^stcotraining[a-z0-9]+$/;
const API_FQDN = /^ca-cotraining-api\.[a-z0-9-]+\.[a-z0-9-]+\.azurecontainerapps\.io$/;
const ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/;
const POLL_MS = 2000;
// Review RT20: a jobs run's raw file keeps one summary per trial of the execution lists it polled, never each
// answer: at most MAX_KEPT_LISTS views a trial (a view is kept only when the trial's executions or their
// statuses changed), each of at most MAX_KEPT_EXECUTIONS executions in the trial's window; the rest is counted.
// So its size depends on neither the poll count nor the job's history (the bound: docs/spikes/S-2.md).
export const MAX_KEPT_LISTS = 6;
export const MAX_KEPT_EXECUTIONS = 5;
// Review F-m4 (RT25): the raw file's stated bound. docs/spikes/S-2.md quotes both figures, and a test ties the
// runbook's text and the 50-trial size test to these constants, so neither copy can drift alone.
export const RAW_TRIAL_KB = 13;
export const RAW_BOUND_KB = 660;
const RUNNING = new Set(['Running', 'Processing']);
const MATCH_TIMEOUT_SECONDS = 300;
const ZERO_WAIT_SECONDS = 900;
const ZERO_POLL_SECONDS = 30;
export const ECHO_TIMEOUT_SECONDS = 10;
const COLD_ECHO_TIMEOUT_SECONDS = 120;

// An az argument: no whitespace and no character cmd.exe or a POSIX shell would read (& | < > ^ % " ! ` $ ;
// parentheses, newlines). JMESPath filters ([?name=='X']) and @file pass.
const SAFE_ARG = /^[A-Za-z0-9._:\/=+\-\[\]?'@,*]+$/;

/** Throws on the first argument that is not SAFE_ARG; returns the list unchanged otherwise. */
export function checkAzArgs(args) {
  for (const a of args) {
    if (typeof a !== 'string' || !SAFE_ARG.test(a)) throw new Error(`refusing az argument ${JSON.stringify(redact(String(a)))}`);
  }
  return args;
}

const USAGE = `usage: node scripts/spikes/s2/measure.mjs <preflight|jobs|ws|pulls|verdict> [flags]
  preflight
  jobs --job moment|media [--trials 50] [--lead 90] [--cooldown 120]
  ws [--hold 7200] [--idle 60,180,300,900] [--sample-every 300]
  pulls --since <ISO time> --jobs-in <jobs results.json> [--jobs-in ...] [--image-mb N --allowance-gb N --executions-per-month N]
  verdict --in <results.json>
common: --out-dir <dir> --commit <sha> --threshold <id>=<n>
runbook: docs/spikes/S-2.md`;

const FLAGS = new Set([
  '--job', '--trials', '--lead', '--cooldown', '--hold', '--idle', '--sample-every', '--since', '--image-mb',
  '--allowance-gb', '--executions-per-month', '--jobs-in', '--in', '--out-dir', '--commit', '--threshold',
]);

/** argv -> { command, flags: Map(name -> [values]) }; throws on an unknown flag or a flag without a value. */
export function parseArgs(argv) {
  const [command, ...rest] = argv;
  const flags = new Map();
  if (command === '--help' || command === '-h') return { command: 'help', flags };
  for (let i = 0; i < rest.length; i += 1) {
    const f = rest[i];
    if (f === '--help' || f === '-h') return { command: 'help', flags };
    if (!FLAGS.has(f)) throw new Error(`unknown flag ${f}`);
    const v = rest[i + 1];
    if (v === undefined || v.startsWith('--')) throw new Error(`flag ${f} needs a value`);
    flags.set(f, [...(flags.get(f) ?? []), v]);
    i += 1;
  }
  return { command: command ?? 'help', flags };
}

const one = (flags, name, fallback) => (flags.has(name) ? flags.get(name).at(-1) : fallback);

function num(flags, name, fallback) {
  const raw = one(flags, name, undefined);
  if (raw === undefined) return fallback;
  const n = Number(raw);
  if (!Number.isFinite(n) || n < 0) throw new Error(`${name} must be a non-negative number`);
  return n;
}

function overridesOf(flags) {
  const out = {};
  for (const pair of flags.get('--threshold') ?? []) {
    const m = /^([a-z0-9-]+)=([\d.]+)$/.exec(pair);
    if (!m) throw new Error(`--threshold takes <id>=<number>, got ${pair}`);
    thresholdFor(m[1], { [m[1]]: Number(m[2]) }); // throws on an unknown or a stated threshold
    out[m[1]] = Number(m[2]);
  }
  return out;
}

/** UTC stamp for file names: 2026-12-27T20:30:00.123Z -> 20261227T203000Z. */
export function stampOf(iso) {
  return iso.replace(/\.\d+Z$/, 'Z').replace(/[-:]/g, '');
}

/**
 * Runs one command. `deps`: runner(args) -> { status, stdout, stderr, error } (az), runnerAsync(args) -> a
 * promise of the same (optional; the ws hold's replica samples), clock { now() ms monotonic, wallIso(),
 * sleep(ms), timeout(ms) (optional) }, ws(url) -> a WebSocket-like object, write(path, text), read(path),
 * log(line), onInterrupt(fn), commit() -> sha or null. Returns the exit code.
 */
export async function run(argv, deps) {
  const log = deps.log ?? ((l) => console.log(l));
  let parsed;
  try {
    parsed = parseArgs(argv);
  } catch (e) {
    log(`s2: ${e.message}`);
    log(USAGE);
    return 2;
  }
  const { command, flags } = parsed;
  if (command === 'help') {
    log(USAGE);
    return 0;
  }
  const raw = [];
  // One az answer -> its parsed value; `keep` maps the value to what the raw file records (default: all of it),
  // so an answer that carries personal data (az account show's user) is narrowed before it is kept. With
  // `record: false` the answer is parsed and returned but not kept: the caller records a summary instead (RT20).
  const settle = (args, r, keep, record = true) => {
    if (r.error) throw new Error(`az could not run: ${r.error.message}`);
    if (r.status !== 0) throw new Error(`az ${args.slice(0, 3).join(' ')} failed (${r.status}): ${redact(`${r.stderr ?? ''}`.trim().split('\n').at(-1) ?? '')}`);
    const out = `${r.stdout ?? ''}`.trim();
    const value = out ? JSON.parse(out) : null;
    // The query file's @path is recorded as <query-file>: a local path, and no '@' in a results file (runbook step 13).
    const shown = (a, i) => (args[i - 1] === '--pop-receipt' ? '<pop-receipt>' : args[i - 1] === '--analytics-query' ? '<query-file>' : redact(a));
    if (record) raw.push({ args: args.map(shown), value: keep ? keep(value) : value });
    return value;
  };
  const az = (args, { keep, record = true } = {}) => settle(checkAzArgs(args), deps.runner(args), keep, record);
  // The same without blocking the event loop (deps.runnerAsync: a spawned az), for a call made while a socket
  // must answer: the ws hold. Without runnerAsync it falls back to the synchronous runner.
  const azAsync = async (args, { keep, record = true } = {}) => {
    checkAzArgs(args);
    const r = deps.runnerAsync ? await deps.runnerAsync(args) : deps.runner(args);
    return settle(args, r, keep, record);
  };
  try {
    const overrides = overridesOf(flags);
    const commit = one(flags, '--commit', undefined);
    if (commit !== undefined && !/^[0-9a-f]{7,40}$/.test(commit)) throw new Error('--commit takes a git sha');
    const ctx = { deps, log, az, azAsync, raw, flags, overrides, outDir: one(flags, '--out-dir', DEFAULT_OUT_DIR) };
    if (command === 'preflight') return await preflight(ctx);
    if (command === 'jobs') return await jobs(ctx);
    if (command === 'ws') return await ws(ctx);
    if (command === 'pulls') return await pulls(ctx);
    if (command === 'verdict') return verdict(ctx);
    log(`s2: unknown command ${command}`);
    log(USAGE);
    return 2;
  } catch (e) {
    log(`s2: ${redact(e.message)}`);
    return 1;
  }
}

/** The CoTraining hosted environment as az sees it; throws on any mismatch, so no other target is measured. */
export function resolveTarget(az) {
  // Only the subscription name is kept: the answer's user (the signed-in email), id and tenant never reach a file.
  const account = az(['account', 'show', '-o', 'json'], { keep: (a) => ({ name: a?.name ?? null }) });
  if (account?.name !== SUBSCRIPTION) throw new Error(`az is on subscription ${redact(account?.name ?? 'none')}, not ${SUBSCRIPTION}: refusing`);
  const group = az(['group', 'show', '-n', GROUP, '-o', 'json']);
  if (group?.name !== GROUP) throw new Error(`resource group ${GROUP} not found: refusing`);
  // `az monitor log-analytics query` lives in the log-analytics extension; without it az may prompt to
  // install it, which hangs an unattended run (docs/spikes/S-2.md, precondition 6).
  const extensions = az(['extension', 'list', '--query', '[].name', '-o', 'json']) ?? [];
  const logAnalytics = Array.isArray(extensions) && extensions.includes('log-analytics');
  const names = az(['storage', 'account', 'list', '-g', GROUP, '--query', '[].name', '-o', 'json']) ?? [];
  const storage = names.find((n) => STORAGE_NAME.test(n));
  if (!storage) throw new Error(`no stcotraining storage account in ${GROUP}: refusing`);
  const app = ['containerapp', 'show', '-n', API_APP, '-g', GROUP];
  const fqdn = az([...app, '--query', 'properties.configuration.ingress.fqdn', '-o', 'json']);
  if (typeof fqdn !== 'string' || !API_FQDN.test(fqdn)) throw new Error(`${API_APP} has no azurecontainerapps.io ingress host: refusing`);
  const minReplicas = az([...app, '--query', 'properties.template.scale.minReplicas', '-o', 'json']) ?? 0;
  const flag = az([...app, '--query', `properties.template.containers[0].env[?name=='${SPIKE_ENV}'].value`, '-o', 'json']);
  const workspace = az(['monitor', 'log-analytics', 'workspace', 'show', '-g', GROUP, '-n', WORKSPACE, '--query', 'customerId', '-o', 'json']);
  if (typeof workspace !== 'string' || !/^[0-9a-f-]{36}$/i.test(workspace)) throw new Error(`workspace ${WORKSPACE} not found: refusing`);
  return { storage, fqdn, minReplicas, spikeFlag: Array.isArray(flag) ? flag[0] ?? null : flag ?? null, workspace, logAnalytics };
}

async function preflight({ az, log }) {
  const t = resolveTarget(az);
  log(`s2: subscription ${SUBSCRIPTION} ok, resource group ${GROUP} ok`);
  log(`s2: storage account ${redact(t.storage)} ok, workspace ${WORKSPACE} ${redact(t.workspace)} ok`);
  log(`s2: api host ${redact(t.fqdn)} ok`);
  log(`s2: ${SPIKE_ENV} is ${t.spikeFlag === 'on' ? 'on' : 'unset'}`);
  if (!t.logAnalytics) {
    log('s2: the az log-analytics extension is not installed: run az extension add --name log-analytics (docs/spikes/S-2.md, precondition 6): refusing');
    return 1;
  }
  log('s2: az extension log-analytics ok');
  if (Number(t.minReplicas) !== 0) {
    log(`s2: ${API_APP} minReplicas is ${t.minReplicas}, not 0: S-2 measures a min-0 api (docs/spikes/S-2.md, Cost note): refusing`);
    return 1;
  }
  log(`s2: ${API_APP} minReplicas 0 ok`);
  return 0;
}

/**
 * Refuses an api whose minReplicas is not 0: S-2 asks whether a min-0 api wakes and stays up (docs/spikes/S-2.md,
 * Cost note), so a min-1 api would read the ws rows on a question that no longer applies. preflight, jobs and
 * ws all refuse it (review RT3), so skipping preflight cannot measure the wrong environment.
 */
function requireMinZero(target) {
  if (Number(target.minReplicas) !== 0) {
    throw new Error(`${API_APP} minReplicas is ${target.minReplicas}, not 0: S-2 measures a min-0 api (docs/spikes/S-2.md, Cost note): refusing`);
  }
}

/**
 * Ctrl-C for a long command (review RT5, RT12): every press is logged at once and the listener stays, so a
 * second press finds it and never kills the run before its results are written; `sleep` ends at the press, so
 * a wait of up to 900 s never delays the stop. `what` says what the command still does before it exits.
 */
function interruption(deps, log, what) {
  let wake;
  const woken = new Promise((r) => {
    wake = r;
  });
  const stop = {
    interrupted: false,
    sleep: (ms) => (stop.interrupted ? Promise.resolve() : Promise.race([deps.clock.sleep(ms), woken])),
  };
  deps.onInterrupt?.(() => {
    log(stop.interrupted ? `s2: Ctrl-C again: already stopping; ${what}` : `s2: Ctrl-C: stopping; ${what}`);
    stop.interrupted = true;
    wake();
  });
  return stop;
}

/**
 * Resolves once a Ctrl-C that arrived during a synchronous az call has reached its listener (review F-M1).
 * spawnSync blocks the event loop, so the signal waits in libuv until the loop next polls for I/O; a
 * setImmediate can run before that poll, a timer of INTERRUPT_GRACE_MS cannot, because the loop polls while
 * it waits for the timer.
 */
export const INTERRUPT_GRACE_MS = 250;
function pendingInterrupt() {
  return new Promise((r) => setTimeout(r, INTERRUPT_GRACE_MS));
}

function writeResults(ctx, kind, label, startedAt, params, measurements, verdicts) {
  const { deps, log, raw, outDir } = ctx;
  const finishedAt = deps.clock.wallIso();
  const commit = one(ctx.flags, '--commit', undefined) ?? deps.commit?.() ?? null;
  const results = buildResults({ kind, commit, startedAt, finishedAt, params, measurements, verdicts });
  const base = join(outDir, `S-2-${label}-${stampOf(startedAt)}`);
  const json = (v) => redact(`${JSON.stringify(v, null, 2)}\n`);
  const wrote = [];
  let refused = false;
  // The measurements first, so a refused raw file never costs a long run its results. A refused results
  // text leaves -refused.json instead: the same results with every string of a refused shape replaced by
  // <refused>, and the shape's name, never its text; it is checked again before it is written.
  const text = json(results);
  try {
    deps.write(`${base}.json`, assertClean(text));
    wrote.push(`${base}.json`);
  } catch (e) {
    refused = true;
    log(`s2: the results text matches ${e.pattern ?? 'a refused shape'}: writing ${base}-refused.json instead`);
    try {
      const partial = json({ refused: e.pattern ?? 'unknown', ...scrubForbidden(JSON.parse(text)) });
      deps.write(`${base}-refused.json`, assertClean(partial));
      wrote.push(`${base}-refused.json`);
    } catch (e2) {
      log(`s2: the partial results text still matches ${e2.pattern ?? 'a refused shape'}: nothing written for the results`);
    }
  }
  const rawText = json(raw);
  try {
    deps.write(`${base}-raw.json`, assertClean(rawText));
    wrote.push(`${base}-raw.json`);
  } catch (e) {
    refused = true;
    log(`s2: the raw az answers match ${e.pattern ?? 'a refused shape'}: ${base}-raw.json is not written`);
  }
  for (const v of verdicts) log(`s2: ${formatVerdict(v)}`);
  log(`s2: wrote ${wrote.length ? wrote.join(' and ') : 'nothing'}`);
  if (refused) return 1;
  return verdicts.some((v) => v.result === 'fail') ? 1 : 0;
}

async function jobs(ctx) {
  const { az, deps, log, flags, overrides, raw } = ctx;
  const job = one(flags, '--job', undefined);
  if (!Object.hasOwn(JOBS, job ?? '')) throw new Error('--job must be moment or media');
  const trials = Math.min(Math.floor(num(flags, '--trials', MAX_TRIALS)), MAX_TRIALS);
  const lead = Math.floor(num(flags, '--lead', MOMENT_LEAD_SECONDS));
  const cooldown = num(flags, '--cooldown', 120);
  const { app, queue } = JOBS[job];
  const target = resolveTarget(az);
  requireMinZero(target);
  const listArgs = ['containerapp', 'job', 'execution', 'list', '-n', app, '-g', GROUP, '-o', 'json'];
  // Review F-m2 (RT20): a trial matches, and its cleanup stops, executions of the job in its window, so another
  // trigger of the job (a manual run, a tick enqueue) would be taken for the trial's. The runbook forbids one
  // during the jobs commands (precondition 4); a run that starts while one is running refuses, before any put.
  const before = parseExecutions(az(listArgs, { record: false })).filter((e) => RUNNING.has(e.status));
  if (before.length) {
    throw new Error(`${app} has running execution(s) ${before.map((e) => e.name).join(', ')} before trial 1: another trigger of the job is active (docs/spikes/S-2.md, precondition 4): refusing`);
  }
  const storage = target.storage;
  const startedAt = deps.clock.wallIso();
  const stop = interruption(deps, log, 'the current trial is cleaned up and the results file is written');
  const used = new Set();
  const done = [];
  // Every list is parsed in full for the matching, early starts and cleanup; only the trial's summary (RT20)
  // enters the raw file. `observe` is the current trial's summary, given the parsed list.
  const listExecutions = (observe) => {
    const list = parseExecutions(az(listArgs, { record: false }));
    observe?.(list);
    return list;
  };
  // An az error in a trial ends the run: the trial is recorded with its error (no execution, so it is a
  // failed trial, never a skipped one), cleaned up, and the results so far are still written.
  let failure = null;
  for (let n = 1; n <= trials && !stop.interrupted && !failure; n += 1) {
    const trial = { n, insertionTime: null, timeNextVisible: null, execution: null, earlyStarts: [] };
    // The foreign executions this trial has logged: each name once, whether the match or the cleanup sees it first.
    const reported = new Set();
    const summary = executionSummary(listArgs, trial);
    raw.push(summary.entry);
    let put = null;
    try {
      put = parseQueuePut(
        az(['storage', 'message', 'put', '--queue-name', queue, '--account-name', storage, '--auth-mode', 'login',
          '--content', `synthetic-s2-trial-${n}`, '--visibility-timeout', String(lead), '-o', 'json']),
      );
      trial.insertionTime = put.insertionTime;
      trial.timeNextVisible = put.timeNextVisible;
      const deadline = deps.clock.now() + (lead + MATCH_TIMEOUT_SECONDS) * 1000;
      while (!stop.interrupted && deps.clock.now() < deadline) {
        const list = listExecutions(summary.poll);
        noteEarlyStarts(trial, list);
        const e = matchTrial(trial, list, used);
        if (e) {
          trial.execution = e;
          used.add(e.name);
          // Review F-m1: a stranger that started first would be matched as the trial's own; the trial's real
          // execution shows beside it only when it has already started (both within one poll).
          markForeign(trial, list, used, reported, log, `trial ${n}:`);
          break;
        }
        await stop.sleep(POLL_MS);
      }
      // Review RT22: a trial cut by Ctrl-C before its match was never measured: it is marked, cleaned up and
      // left out of the rows (lib.mjs jobsVerdicts), never counted as a failed trial.
      if (stop.interrupted && !trial.execution) trial.interrupted = true;
    } catch (e) {
      // Review F-M1: a terminal Ctrl-C also reaches the az child of a synchronous call (same process group and
      // console), so the call fails while the press's listener has not run yet. Let a pending press reach it
      // before the failure is classified: a failure the press caused is an interrupted trial, never a failed one.
      await pendingInterrupt();
      if (stop.interrupted && !trial.execution) {
        trial.interrupted = true;
        log(`s2: trial ${n}: an az call ended with the Ctrl-C (${redact(e.message)}): the trial is interrupted, not failed`);
      } else {
        failure = redact(e.message);
        trial.error = failure;
        log(`s2: trial ${n} failed: ${failure}: stopping the run; the trials so far are written`);
      }
      if (!put) log('s2: CLEANUP the message of this trial may exist without an id (runbook step 12 finds it)');
    } finally {
      if (put) cleanupTrial({ az, log, queue, storage, app, put, trial, used, reported, listExecutions: () => listExecutions(summary.cleanup) });
      // The trial's early starts are the run's own: a later trial's window (--cooldown 0) never reads them as foreign.
      for (const x of trial.earlyStarts) used.add(x.name);
    }
    done.push(trial);
    const early = trial.earlyStarts.length ? ` (${trial.earlyStarts.length} early start(s) before visible)` : '';
    const foreign = trial.foreignExecution ? ' (foreign execution in the window: left out of the rows; rerun)' : '';
    log(`s2: trial ${n}/${trials} ${trial.execution ? `started ${trial.execution.startTime}` : trial.error ? 'errored' : trial.interrupted ? 'interrupted' : 'no execution'}${early}${foreign}`);
    if (n < trials && !stop.interrupted && !failure) await stop.sleep(cooldown * 1000);
  }
  if (stop.interrupted) log('s2: interrupted: the trials so far are written, every message deleted and every execution stopped');
  const verdicts = jobsVerdicts(done, { job, overrides });
  return writeResults(ctx, 'jobs', `jobs-${job}`, startedAt, { job, trials, lead, cooldown, overrides }, { trials: done }, verdicts);
}

/**
 * One trial's record of the execution lists it polled (review RT20), pushed to the raw file in place of each
 * answer: { args, trial, polls, kept: [{ poll, older, executions, omitted }], droppedLists, cleanup }. A view
 * holds the executions in the trial's window (started at or after its put, less MATCH_SLACK_SECONDS: the
 * cleanup's own window), as { name, startTime, status }, at most MAX_KEPT_EXECUTIONS in start order; `older`
 * counts the executions before the window and `omitted` those past the cap. A poll's view is kept only when the
 * window's names or statuses changed since the last kept one, at most MAX_KEPT_LISTS a trial (`droppedLists`
 * counts the later changes). `cleanup` is the cleanup's list, under the same window and cap.
 */
function executionSummary(listArgs, trial) {
  const entry = { args: listArgs.map((a) => redact(a)), trial: trial.n, polls: 0, kept: [], droppedLists: 0, cleanup: null };
  let last = null;
  const view = (list) => {
    const from = Date.parse(trial.insertionTime ?? trial.timeNextVisible ?? '') - MATCH_SLACK_SECONDS * 1000;
    const inWindow = Number.isNaN(from) ? list : list.filter((e) => Date.parse(e.startTime) >= from);
    const key = inWindow.map((e) => `${e.name}:${e.status}`).join('|');
    return {
      key,
      record: {
        older: list.length - inWindow.length,
        executions: inWindow.slice(0, MAX_KEPT_EXECUTIONS).map(({ name, startTime, status }) => ({ name, startTime, status })),
        omitted: Math.max(0, inWindow.length - MAX_KEPT_EXECUTIONS),
      },
    };
  };
  return {
    entry,
    poll: (list) => {
      entry.polls += 1;
      const { key, record } = view(list);
      if (key === last) return;
      last = key;
      if (entry.kept.length < MAX_KEPT_LISTS) entry.kept.push({ poll: entry.polls, ...record });
      else entry.droppedLists += 1;
    },
    cleanup: (list) => {
      entry.cleanup = view(list).record;
    },
  };
}

/** Adds each execution that started between the trial's put and its visible time to trial.earlyStarts, once. */
function noteEarlyStarts(trial, list) {
  for (const e of earlyStarts(trial, list)) {
    if (!trial.earlyStarts.some((x) => x.name === e.name)) trial.earlyStarts.push({ name: e.name, startTime: e.startTime });
  }
}

/**
 * Review F-m1: logs each execution in the trial's window that the trial did not start (lib.mjs foreignExecutions:
 * another trigger of the job, against docs/spikes/S-2.md precondition 4) once per trial (`reported`, the trial's
 * own set of logged names), and marks the trial `foreignExecution: true`, so it is left out of every jobs row and
 * counted in `foreignTrials`.
 */
function markForeign(trial, list, used, reported, log, where) {
  for (const e of foreignExecutions(trial, list, used)) {
    trial.foreignExecution = true;
    if (reported.has(e.name)) continue;
    reported.add(e.name);
    log(`s2: ${where} extra execution in the trial window: ${e.name} (another trigger of the job? docs/spikes/S-2.md precondition 4): trial ${trial.n} is not measured`);
  }
}

/**
 * Deletes the trial's message and stops every running execution it may have started: any started at or
 * after the message was put (less the slack), so an early start (before visible) is stopped too; never throws.
 * An execution in that window, of any status, that is neither the trial's match, one of its early starts nor an
 * earlier trial's (`used`) is logged as an extra execution and marks the trial `foreignExecution: true` (review
 * F-m1: another trigger of the job, against docs/spikes/S-2.md precondition 4; the trial is left out of the rows);
 * a running one is still stopped.
 */
function cleanupTrial({ az, log, queue, storage, app, put, trial, used = new Set(), reported = new Set(), listExecutions }) {
  try {
    az(['storage', 'message', 'delete', '--queue-name', queue, '--account-name', storage, '--auth-mode', 'login',
      '--id', put.id, '--pop-receipt', put.popReceipt, '-o', 'json']);
  } catch (e) {
    log(`s2: CLEANUP message delete failed: ${redact(e.message)} (runbook step 12 finds it)`);
  }
  let running = [];
  try {
    const from = Date.parse(trial.insertionTime ?? trial.timeNextVisible ?? '') - MATCH_SLACK_SECONDS * 1000;
    const list = listExecutions();
    noteEarlyStarts(trial, list);
    markForeign(trial, list, used, reported, log, 'CLEANUP');
    running = list.filter((e) => RUNNING.has(e.status) && (Number.isNaN(from) || Date.parse(e.startTime) >= from));
  } catch (e) {
    log(`s2: CLEANUP execution list failed: ${redact(e.message)} (runbook step 12 finds it)`);
    running = [...(trial.execution ? [trial.execution] : []), ...trial.earlyStarts];
  }
  for (const e of running) {
    try {
      az(['containerapp', 'job', 'stop', '-n', app, '-g', GROUP, '--job-execution-name', e.name, '-o', 'json']);
    } catch (err) {
      log(`s2: CLEANUP stop ${e.name} failed: ${redact(err.message)} (runbook step 12 finds it)`);
    }
  }
}

/**
 * A WebSocket-like object as a small promise API that writes its close to `trace`. A wait ends on the event
 * it waits for, on a close, or when `clock.timeout(ms)` resolves (the real clock: a timer).
 */
function openSocket(factory, url, clock, trace, phase) {
  const sock = factory(url);
  const state = { open: false, closed: false, code: null, error: null, waiters: [] };
  const note = (type, extra) => trace.push({ t: trace.base(), phase, type, ...extra });
  const settle = (kind) => {
    const pending = state.waiters.splice(0);
    for (const w of pending) w(kind);
  };
  sock.addEventListener('open', () => {
    state.open = true;
    settle('open');
  });
  // Each echo settles only the wait for its own frame, so a late echo never answers a later probe.
  sock.addEventListener('message', (ev) => {
    if (typeof ev.data === 'string' && ev.data.startsWith(SYNTHETIC_PREFIX)) settle(`echo:${ev.data}`);
  });
  sock.addEventListener('close', (ev) => {
    if (state.closed) return;
    state.closed = true;
    state.code = ev.code ?? null;
    note('close', { code: ev.code ?? null, reason: `${ev.reason ?? ''}`.slice(0, 80) });
    settle('close');
  });
  // A failed handshake (an HTTP 403 when the flag is off, an ingress error) reaches a WebSocket client as an
  // error event and a 1006 close; the error's text, when it has one, goes in the trace.
  sock.addEventListener('error', (ev) => {
    state.error = `${ev?.message ?? ev?.error?.message ?? 'error'}`.slice(0, 120);
    note('error', { error: state.error });
  });
  const wait = (want, seconds) =>
    new Promise((resolvePromise) => {
      if (want === 'open' && state.open) return resolvePromise(true);
      if (state.closed) return resolvePromise(false);
      let finished = false;
      const finish = (ok) => {
        if (!finished) {
          finished = true;
          resolvePromise(ok);
        }
      };
      const waiter = (kind) => {
        if (kind === want) finish(true);
        else if (kind === 'close') finish(false);
        else if (!finished) state.waiters.push(waiter);
      };
      state.waiters.push(waiter);
      (clock.timeout ?? clock.sleep)(seconds * 1000).then(() => finish(false));
    });
  return {
    state,
    /** Resolves true once open; false on a timeout or a close first, recorded as open-failed. */
    open: async (seconds) => {
      const ok = await wait('open', seconds);
      if (!ok) note('open-failed', { reason: state.closed ? 'closed' : 'timeout', code: state.code, error: state.error });
      return ok;
    },
    /** Sends `frame` and resolves true when that frame comes back; false when not open, closed or late. */
    echo: (frame, seconds) => {
      if (state.closed || !state.open) return Promise.resolve(false);
      const p = wait(`echo:${frame}`, seconds);
      try {
        sock.send(frame);
      } catch (e) {
        note('error', { error: `${e?.message ?? 'send failed'}`.slice(0, 120) });
        return Promise.resolve(false);
      }
      return p;
    },
    close: () => {
      if (state.closed) return;
      try {
        sock.close(1000, 'spike-s2 harness done');
      } catch (e) {
        note('error', { error: `${e?.message ?? 'close failed'}`.slice(0, 120) });
      }
    },
  };
}

async function ws(ctx) {
  const { az, azAsync, deps, log, flags, overrides } = ctx;
  if (typeof deps.ws !== 'function') throw new Error('no WebSocket client: Node 22.13+ has a global WebSocket');
  const hold = Math.min(num(flags, '--hold', 7200), MAX_HOLD_SECONDS);
  const idle = `${one(flags, '--idle', '60,180,300,900')}`.split(',').map((s) => Math.min(Number(s), MAX_IDLE_SECONDS));
  if (idle.some((s) => !Number.isFinite(s) || s < 0)) throw new Error('--idle takes comma-separated seconds');
  const sampleEvery = Math.max(num(flags, '--sample-every', 300), WS_HEARTBEAT_SECONDS);
  const target = resolveTarget(az);
  requireMinZero(target);
  if (target.spikeFlag !== 'on') throw new Error(`${SPIKE_ENV} is not on for ${API_APP}: run step 4 of docs/spikes/S-2.md first`);
  const url = `wss://${target.fqdn}/spike/s2/ws`;
  const startedAt = deps.clock.wallIso();
  const t0 = deps.clock.now();
  const events = [];
  events.base = () => Math.round(deps.clock.now() - t0) / 1000;
  const replicaArgs = ['containerapp', 'replica', 'list', '-n', API_APP, '-g', GROUP, '-o', 'json'];
  const noteReplicas = (phase, list) => {
    const count = Array.isArray(list) ? list.length : null;
    events.push({ t: events.base(), phase, type: 'replicas', count });
    return count;
  };
  const replicas = (phase) => {
    try {
      return noteReplicas(phase, az(replicaArgs) ?? []);
    } catch (e) {
      log(`s2: replica list failed: ${redact(e.message)}`);
      return null;
    }
  };
  // The hold's sampler: az runs as a child process while the event loop keeps answering the socket.
  const replicasAsync = async (phase) => {
    try {
      return noteReplicas(phase, (await azAsync(replicaArgs)) ?? []);
    } catch (e) {
      log(`s2: replica list failed: ${redact(e.message)}`);
      return null;
    }
  };
  const stop = interruption(deps, log, 'the open socket is closed and the results file is written');

  // (a) cold: wait for 0 replicas, then time connect-to-first-echo. Ctrl-C in the wait opens no socket: the
  // cold, idle and hold phases are skipped and the results file is still written.
  let count = replicas('cold');
  const zeroDeadline = deps.clock.now() + ZERO_WAIT_SECONDS * 1000;
  while (count !== 0 && !stop.interrupted && deps.clock.now() < zeroDeadline) {
    await stop.sleep(ZERO_POLL_SECONDS * 1000);
    count = replicas('cold');
  }
  if (stop.interrupted) log('s2: interrupted before the cold connect: no socket is opened; the trace so far is written');
  else if (count !== 0) log('s2: the api never reached 0 replicas: the cold row reads not-measured');
  if (!stop.interrupted) {
    events.push({ t: events.base(), phase: 'cold', type: 'connect' });
    const cold = openSocket(deps.ws, url, deps.clock, events, 'cold');
    if (await cold.open(COLD_ECHO_TIMEOUT_SECONDS)) {
      if (await cold.echo(`${SYNTHETIC_PREFIX}cold:1`, COLD_ECHO_TIMEOUT_SECONDS)) events.push({ t: events.base(), phase: 'cold', type: 'echo' });
    }
    cold.close();
  }

  // (b) idle periods: no frame for N seconds, then one probe. A socket that closed, or whose probe got no echo
  // (a silent drop, no close frame), is closed and a fresh one opened for the next period (review RT4), so each
  // period measures its own idle time.
  let sock = null;
  for (const s of idle) {
    if (stop.interrupted) break;
    if (!sock || sock.state.closed || !sock.state.open) {
      sock?.close();
      events.push({ t: events.base(), phase: 'idle', type: 'connect' });
      sock = openSocket(deps.ws, url, deps.clock, events, 'idle');
      if (!(await sock.open(COLD_ECHO_TIMEOUT_SECONDS))) {
        // The period cannot be measured on a socket that never opened: it reads as not echoed.
        events.push({ t: events.base(), phase: 'idle', type: 'idle-result', idleSeconds: s, echoed: false, code: sock.state.code, openFailed: true });
        continue;
      }
    }
    await stop.sleep(s * 1000);
    // Ctrl-C in the idle wait: no probe for the cut period, which is not recorded.
    if (stop.interrupted) break;
    const echoed = await sock.echo(`${SYNTHETIC_PREFIX}idle:${s}`, ECHO_TIMEOUT_SECONDS);
    events.push({ t: events.base(), phase: 'idle', type: 'idle-result', idleSeconds: s, echoed, code: sock.state.code });
    if (!echoed) {
      sock.close();
      sock = null;
    }
  }
  sock?.close();

  // (c) hold: a 25 s synthetic heartbeat for --hold seconds, the replica count sampled every --sample-every.
  // Every beat waits for its own echo: a missed echo is a drop (echo-missed), because the ingress may drop a
  // socket with no close frame. hold-end is written only after a final probe echoed. A replica sample runs
  // asynchronously beside the beat (started, then the beat sent and its echo awaited, then the sample
  // awaited), so a slow az never holds up a beat or the socket's answers to the server's pings.
  if (!stop.interrupted) {
    events.push({ t: events.base(), phase: 'hold', type: 'connect' });
    const h = openSocket(deps.ws, url, deps.clock, events, 'hold');
    if (await h.open(COLD_ECHO_TIMEOUT_SECONDS)) {
      const holdStart = deps.clock.now();
      events.push({ t: events.base(), phase: 'hold', type: 'hold-start', targetSeconds: hold });
      let beat = 0;
      let nextSample = 0;
      let missed = false;
      while (!stop.interrupted && !h.state.closed && deps.clock.now() - holdStart < hold * 1000) {
        const elapsed = (deps.clock.now() - holdStart) / 1000;
        let sample = null;
        if (elapsed >= nextSample) {
          sample = replicasAsync('hold');
          nextSample += sampleEvery;
        }
        beat += 1;
        const beatAt = deps.clock.now();
        const echoed = await h.echo(`${SYNTHETIC_PREFIX}hb:${beat}`, ECHO_TIMEOUT_SECONDS);
        // The miss is stamped when it happens, before the sample is awaited.
        if (!echoed && !h.state.closed) events.push({ t: events.base(), phase: 'hold', type: 'echo-missed', beat });
        await sample;
        if (!echoed) {
          missed = true;
          break;
        }
        await stop.sleep(Math.max(0, WS_HEARTBEAT_SECONDS * 1000 - (deps.clock.now() - beatAt)));
      }
      if (!missed && !h.state.closed) {
        if (await h.echo(`${SYNTHETIC_PREFIX}final`, ECHO_TIMEOUT_SECONDS)) {
          await replicasAsync('hold');
          events.push({ t: events.base(), phase: 'hold', type: 'hold-end' });
        } else if (!h.state.closed) {
          events.push({ t: events.base(), phase: 'hold', type: 'echo-missed', beat: 'final' });
        }
      }
    }
    h.close();
  }

  const verdicts = wsVerdicts(parseWsTrace(events), { overrides });
  return writeResults(ctx, 'ws', 'ws', startedAt, { hold, idle, sampleEvery, overrides }, { events: [...events] }, verdicts);
}

export const PULL_FILTER = "| where Log_s contains 'pull'";
const COLUMNS = ['ContainerAppName_s', 'JobName_s', 'ExecutionName_s', 'ReplicaName_s', 'Reason_s', 'Log_s'];

/** The KQL over the Container Apps system log, for the four CoTraining apps and jobs, since `since`. */
export function pullQuery(since) {
  if (!ISO.test(since)) throw new Error('--since takes a UTC ISO time such as 2026-12-28T09:00:00Z');
  const names = ['ca-cotraining-api', 'caj-cotraining-tick', 'caj-cotraining-moment', 'caj-cotraining-media'];
  return [
    'ContainerAppSystemLogs_CL',
    `| where TimeGenerated >= datetime(${since})`,
    // column_ifexists: a column a job's rows lack reads empty instead of failing the whole query (VERIFY).
    `| extend ${COLUMNS.map((c) => `${c} = column_ifexists('${c}', '')`).join(', ')}`,
    `| where ContainerAppName_s in (${names.map((n) => `'${n}'`).join(', ')}) or JobName_s in (${names.map((n) => `'${n}'`).join(', ')})`,
    // contains, never has: KQL `has` matches whole terms only, and the pull lines hold `Pulling` and `pulled`,
    // never the term `pull` (review RT1). contains is a case-insensitive substring match.
    PULL_FILTER,
    `| project TimeGenerated, ${COLUMNS.join(', ')}`,
    '| order by TimeGenerated asc',
  ].join('\n');
}

async function pulls(ctx) {
  const { az, deps, flags, outDir } = ctx;
  const since = one(flags, '--since', undefined);
  if (!since) throw new Error('--since is required (the time runbook step 5 started)');
  const query = pullQuery(since);
  const jobsIn = flags.get('--jobs-in') ?? [];
  const jobsResults = jobsIn.map((f) => JSON.parse(deps.read(f)));
  const executions = jobsIn.length ? executionsFromJobsResults(jobsResults) : null;
  // The jobs those files measured: only their pulls count against their executions (the tick's never do).
  const measuredJobs = jobNamesFromJobsResults(jobsResults);
  const target = resolveTarget(az);
  if (!target.logAnalytics) throw new Error('the az log-analytics extension is not installed (docs/spikes/S-2.md, precondition 6): refusing');
  const startedAt = deps.clock.wallIso();
  const queryFile = join(outDir, `.s2-pulls-${stampOf(startedAt)}.kql`);
  deps.write(queryFile, `${query}\n`);
  const rows = az(['monitor', 'log-analytics', 'query', '--workspace', target.workspace, '--analytics-query', `@${queryFile.replace(/\\/g, '/')}`, '-o', 'json']);
  const params = {
    since,
    jobsIn: jobsIn.map((f) => f.replace(/\\/g, '/').split('/').at(-1)),
    executions,
    jobs: measuredJobs.length ? measuredJobs : null,
    imageMb: flags.has('--image-mb') ? num(flags, '--image-mb') : null,
    allowanceGb: flags.has('--allowance-gb') ? num(flags, '--allowance-gb') : null,
    executionsPerMonth: flags.has('--executions-per-month') ? num(flags, '--executions-per-month') : null,
  };
  const events = parsePullRows(rows ?? []);
  const verdicts = pullsVerdicts(events, params);
  return writeResults(ctx, 'pulls', 'pulls', startedAt, params, { pulls: events, query }, verdicts);
}

function verdict({ deps, log, flags }) {
  const file = one(flags, '--in', undefined);
  if (!file) throw new Error('--in <results.json> is required');
  const results = JSON.parse(deps.read(file));
  const verdicts = recomputeVerdicts(results);
  for (const v of verdicts) log(`s2: ${formatVerdict(v)}`);
  return verdicts.some((v) => v.result === 'fail') ? 1 : 0;
}

// ---------------------------------------------------------------------------------------------------------
// The real effects, used only when this file is run directly.

function azRunner(args) {
  checkAzArgs(args);
  const options = { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 };
  const r =
    process.platform === 'win32'
      ? spawnSync(process.env.ComSpec ?? 'cmd.exe', ['/d', '/s', '/c', `az ${args.join(' ')}`], { ...options, windowsVerbatimArguments: true })
      : spawnSync('az', args, options);
  return { status: r.status, stdout: r.stdout, stderr: r.stderr, error: r.error };
}

/** azRunner's twin on spawn: the same command form and argument check, resolving instead of blocking. */
function azRunnerAsync(args) {
  checkAzArgs(args);
  return new Promise((resolvePromise) => {
    const child =
      process.platform === 'win32'
        ? spawn(process.env.ComSpec ?? 'cmd.exe', ['/d', '/s', '/c', `az ${args.join(' ')}`], { windowsVerbatimArguments: true })
        : spawn('az', args);
    const out = [];
    const err = [];
    let error;
    child.stdout.on('data', (c) => out.push(c));
    child.stderr.on('data', (c) => err.push(c));
    child.on('error', (e) => {
      error = e;
    });
    child.on('close', (status) => {
      resolvePromise({ status, stdout: Buffer.concat(out).toString('utf8'), stderr: Buffer.concat(err).toString('utf8'), error });
    });
  });
}

/** Every SIGINT calls fn: process.on, never once, so a second Ctrl-C never falls to Node's default kill. Returns the remover. */
export function onSigint(fn) {
  process.on('SIGINT', fn);
  return () => process.off('SIGINT', fn);
}

function realDeps() {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  return {
    runner: azRunner,
    runnerAsync: azRunnerAsync,
    // timeout is the socket waits' timer; the same as sleep here (openSocket falls back to sleep without it).
    clock: {
      now: () => performance.now(),
      wallIso: () => new Date().toISOString(),
      sleep,
      timeout: sleep,
    },
    ws: typeof WebSocket === 'function' ? (url) => new WebSocket(url) : null,
    write: (path, text) => {
      mkdirSync(dirname(path), { recursive: true });
      writeFileSync(path, text);
    },
    read: (path) => readFileSync(path, 'utf8'),
    log: (line) => console.log(line),
    onInterrupt: onSigint,
    commit: () => {
      const r = spawnSync('git', ['-C', ROOT, 'rev-parse', 'HEAD'], { encoding: 'utf8' });
      return r.status === 0 ? r.stdout.trim() : null;
    },
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  run(process.argv.slice(2), realDeps()).then((code) => process.exit(code));
}
