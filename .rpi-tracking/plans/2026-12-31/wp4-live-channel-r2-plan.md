<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-live-channel-r2 | agent: plan:wp4-live-channel-r2 -->
# Implementation Plan: wp4-live-channel-r2 (rework round 2 of the live channel)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-r2-research.md`
**Date:** 2026-12-31
**Task kind:** change - STAGE-INPUT `taskKind`; a rework round of a staged feature, which fixes one docs Major and two test Minors
Recurrence verdict: DOWN - the class "a test or doc that passes while proving nothing" goes down because the secret-scan arm asserts both with and without the entry, and the lock test waits on a public-API event that times out when the wait never happens

Ran unattended in `/wf-wave`. The Agent tool is not available, so no validation subagent ran; the FACTS walk and the section check ran in this agent's own context. The worktree is `C:/dev/af-wt/wp4-live-channel-r2` (repo cotraining); every path below is relative to it. Its `CLAUDE.md` gives the commands: `uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`.

## Overview

Fix the carried review's Major F-M2 (RT16) in the services/api AGENTS.md D6 line, its Minors F-m4 (RT20) and F-m5 (RT17) in two tests, correct DECISIONS item 17 to the kept allowlist entry, and record round 2 in one line, with no production-code change.

## Objectives

### User Requirements

- "Major F-M1 (RT1/RT2): ... with main's entry now kept, make scripts/secret-scan.test.mjs prove a real-looking synthetic token assigned to COTRAINING_EXPO_ACCESS_TOKEN is still found and the quoted ACCESS_TOKEN_ENV line is not (the union's RT20: the positive arm must use ACCESS_TOKEN_ENV, not EXPO_ACCESS_ENV, or it is vacuous)." — Source: task (STAGE-INPUT `task`); carried review F-m4.
- "Union Major RT16: services/api/AGENTS.md's D6 line must state that D12 lifted the build lock for all of WP4 I/O (camera, upload, media, the moment job, push and the live channel) and keep main's push-switch sentence and the S-2 echo note." — Source: task; carried review F-M2.
- "F-m1 (RT4) a test interleaving a subscribe paused in its access read with a queued access signal for that pact" — Source: task; present (research Premise), kept.
- "F-m2 (RT5) a test that restarts the listener after the last connection left and checks a fresh start delivers signals" — Source: task; present (research Premise), kept.
- "F-m3 (RT13) DECISIONS item 11 notes the cost of the gap re-check under the serial lock" — Source: task; present at `docs/DECISIONS.md:1210` (research Premise), kept.
- "union RT17 the interleaving test must not poll asyncio.Lock's private _waiters; use an explicit event or hook." — Source: task; carried review F-m5.
- "Confirm round 1's fail-closed gap re-check still holds." — Source: task; research Premise confirms it; Phase 3 re-runs its tests.
- "Record round 2 in one line in the slice's DECISIONS section." — Source: task.
- "node scripts/check.mjs exits 0 with the slice staged." — Source: task, Verification.
- Bounds: no edit to `apps/`, `infra/`, `scripts/spikes/`; no new dependency; no migration; no deploy, az, gh, eas or git remote call; synthetic data only; no secrets. — Source: task, Bounds.

### Derived Objectives

- DECISIONS item 17 stops claiming `scripts/secret-scan.mjs` gains a broad `"COTRAINING_EXPO_ACCESS_TOKEN"` entry: the conflict resolution kept main's narrow `ACCESS_TOKEN_ENV = "..."` entry and dropped round 1's. — Derived from: task (conflict resolution) and research §Evidence (`scripts/secret-scan.mjs` has no staged change).
- `scripts/secret-scan.mjs` stays unchanged. — Derived from: research §Scope ("main's entry stays").

## Root Cause and Fix

N/A - change: a rework round on a staged feature; the findings are a misstated docs line and two weak tests, not a defect in shipped behaviour.

## Context

### Files this plan touches

- `services/api/AGENTS.md` — modify: the `- D6:` bullet (line 32 in the staged tree).
- `scripts/secret-scan.test.mjs` — modify: the test `the Expo variable entry covers its quoted name, never a value assigned to the variable` (lines 123-132).
- `services/api/tests/app/test_live_hub.py` — modify: `test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow` (lines 362-401), plus one small helper class above it.
- `docs/DECISIONS.md` — modify: section `## W14e decisions (slice wp4-live-channel, 2026-12-31)`, item 17 (line 1216) and a new item 18.
- `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r2-changes.md` — add: the round-2 changes log (the implementer's own output).
- `scripts/secret-scan.mjs` — read-only reference: `ALLOWLIST` (main's entry at line 93), `rawFindings`, `allowedBy`, `scanText(relPath, text, allowlist = ALLOWLIST)` (line 130).
- `services/api/cotraining/app/live/hub.py` — read-only reference: `subscribe`, `_work`, `_handle`, `_recheck_all`, `_recheck_one`, `self._serial`.
- `services/api/tests/app/live_support.py` — read-only reference: `LiveWorld`, `connect`, `WAIT_SECONDS`.
- `delivery/cotraining/decisions/2026-12-31-2.md` (platform repo `C:/dev/AgentFabrikken/AgentFabrikken`) — read-only reference: D12's decision line.
- `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-r1-review-carried.md` — read-only reference: the findings.

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (worktree root) — commands, bounds, "tracking text describes a secret-shaped literal, never reproduces it".
- `services/api/AGENTS.md` — hub test conventions: explicit `asyncio.Event` plus `asyncio.wait_for(..., WAIT_SECONDS)` for ordering (research §Conventions Observed).
- Secret-shaped strings in tests are built by concatenation (`'COTRAINING_EXPO_' + 'ACCESS_TOKEN'`, `'Synthetic-' + '0123456789ab'`), never pasted whole; the changes log names them, never writes an assignment of a value to the token name.

### External dependencies

- Python 3.12 standard library `asyncio.Lock` (`services/api/pyproject.toml:5` pins `>=3.12,<3.13`): only its public `acquire()` and `locked()` are used. No new dependency.
- Node `node:test` and `node:assert/strict`, already imported.

## Adjacent Code

- `scripts/secret-scan.mjs:91-97` — main's allowlist entry; the test pins it and the file does not change (task: keep main's entry).
- `scripts/secret-scan.test.mjs` `an entry that applies to nothing is stale` and the full-tree scan in `check.mjs` — they keep main's entry live (the wp7-expo-push-sender plan line quotes it); unchanged.
- `services/api/tests/app/test_live_hub.py:106` `test_the_listener_restarts_for_a_connection_after_the_last_one_left` (F-m2) and the gap tests near line 415 (`test_a_block_lost_in_a_listener_gap_drops_the_follows`, the raising re-check tests) — unchanged; they are re-run as the confirmation of F-m2 and of the fail-closed gap re-check.
- `services/api/cotraining/app/live/hub.py` `subscribe` and `_work` — the only two `async with self._serial` users; the test's lock subclass relies on that and the hub does not change.
- `docs/DECISIONS.md:1206-1210` item 11 (F-m3 cost note) — unchanged.
- `docs/spikes/S-2.md` (staged) — names the S-2 echo; unchanged by this round.

## Simplest Version Considered

The smallest change: restore main's D6 bullet verbatim and change `EXPO_ACCESS_ENV` to `ACCESS_TOKEN_ENV` in the test. That fixes F-M2 and makes the arm non-vacuous only by implication. This plan adds three things: (1) to main's D6 line it appends the live channel's W14e name and the staged note that the echo shares no code with `/v1/live`, because the task asks the line to keep the S-2 echo note and round 1 added the `/v1/live` reference; (2) the scan test also asserts the same line is found when main's entry is filtered out of the allowlist, so the arm fails by itself if the entry is removed (RT20's point); (3) the `_waiters` poll is replaced by a lock subclass with a contention event (RT17, task requirement), and DECISIONS item 17 is corrected, because its text now describes an entry that is not in the tree.

## Implementation Checklist

### [ ] Phase 1: Docs (D6 line and DECISIONS)

<!-- parallelizable: true -->

- [ ] Step 1.1: Rewrite the `- D6:` bullet at `services/api/AGENTS.md:32`. Start from main's line (`git -C C:/dev/af-wt/wp4-live-channel-r2 show HEAD:services/api/AGENTS.md`, line 32) and keep all of it: the base rule "no camera, upload, queue consumption, push or WebSocket code before C1 to C4 close", the S-2 echo exception with its W8 spike-s2 decision 1 and ARCH-EVALUATION section 8 citations, "echoes prefixed synthetic text only, stores and logs nothing", the D12 amendment, and the push-sender sentence ("The push sender (W14c) is `cotraining.adapters.push`, behind `COTRAINING_PUSH_SENDER` (off by default); no Expo SDK dependency."). Change only: (a) the echo's "is no base for `/v1/live`" becomes "shares no code with `/v1/live`" (the staged note); (b) the D12 sentence reads that cotraining-D12 (2026-12-31) lifts D6's build lock on all WP4 I/O for building and testing: camera, upload, media processing, the moment job, push delivery and the live channel (`/v1/live`, W14e `wp4-live-channel`) are built for real and run on the hosted dev environment and David's own devices with David and the synthetic testers only; real users still wait for C1 to C4 (THREAT-MODEL 5A).
  - Why: carried review F-M2 / RT16; task "D12 lifted the build lock for all of WP4 I/O ... keep main's push-switch sentence and the S-2 echo note"; D12 decision line (`delivery/cotraining/decisions/2026-12-31-2.md:8`); research §Selected Approach (a).
  - Success: the bullet names all six items, contains `COTRAINING_PUSH_SENDER` and `/spike/s2/ws`, and the rest of the file is unchanged.
  - Validation: `grep -n "^- D6" services/api/AGENTS.md` shows one line containing `camera`, `upload`, `media`, `moment job`, `push`, `live channel`, `COTRAINING_PUSH_SENDER`, `shares no code with`; `git diff HEAD -- services/api/AGENTS.md` shows the D6 line changed beside round 1's other staged hunks only.
- [ ] Step 1.2: Correct item 17 at `docs/DECISIONS.md:1216`. Replace "the services/api AGENTS.md D6 line states D12 for push and the live channel" with "the services/api AGENTS.md D6 line states D12's full scope"; replace the clause that `scripts/secret-scan.mjs` gains a `value` entry for the quoted name and its narrowing with: the round-1 entry was dropped when this slice was rebased onto main (W15i), which keeps wp1-signin-live's narrower entry for the whole `ACCESS_TOKEN_ENV = "..."` line, and `secret-scan.test.mjs` proves that line is allowed while an assignment of a value to the variable is still found. Keep the rest of item 17 (gap re-check, the tests, the in-wave fixes, F-m1, F-m2).
  - Why: derived objective (item 17 describes an entry not in the tree); task (conflict resolution).
  - Success: item 17 no longer says the scan "gains" an entry, and names main's kept entry.
  - Validation: `grep -n "^17\. " docs/DECISIONS.md` (manual read of the one line).
- [ ] Step 1.3: Add item 18 directly after item 17 in the same W14e section (before `## David's decisions`): one line, "18. **Round 2** (W15i, review F-M2 / RT16, F-m4 / RT20, F-m5 / RT17): rebased onto main 9d8cb16; the D6 line states all of D12's scope and keeps the push-switch sentence and the S-2 note; the scan test's allowed arm is the `ACCESS_TOKEN_ENV` line and is proven found without main's entry; the interleaving test waits on a lock subclass's contention event, not `_waiters`; F-m1, F-m2, F-m3 and the fail-closed gap re-check confirmed."
  - Why: task "Record round 2 in one line in the slice's DECISIONS section".
  - Success: one new line `18.` in the W14e section; no other section changes.
  - Validation: `grep -n "^18\. \*\*Round 2" docs/DECISIONS.md` returns one line, above the `## David's decisions` heading.

### [ ] Phase 2: Tests

<!-- parallelizable: true -->

- [ ] Step 2.1: In `scripts/secret-scan.test.mjs:123-132`, rename the test to `the Expo access-token entry allows the quoted constant line, never a value assigned to the variable` and change the allowed arm: `const constant = \`ACCESS_TOKEN_ENV = "${name}"\n\`;` scanned as `scanText('services/api/x.py', constant)` gives `[]`; then add `const without = ALLOWLIST.filter((e) => e.match !== \`ACCESS_TOKEN_ENV = "${name}"\`);` and assert `without.length === ALLOWLIST.length - 1` (the entry exists) and `scanText('services/api/x.py', constant, without)` deep-equals `[{ path: 'services/api/x.py', line: 1, rule: 'generic-assignment' }]`. Keep the four assignment shapes and their one-finding assertions unchanged; `ALLOWLIST` is already imported (line 12). Build every secret-shaped string by concatenation, as now.
  - Why: task F-M1 and union RT20; carried review F-m4 (the lead's probe: `ACCESS_TOKEN_ENV` line gives 0 with the entry and 1 without); research §Selected Approach (b).
  - Success: the test passes; removing main's entry from `scripts/secret-scan.mjs` locally makes it fail (negative control, restored with `git -C C:/dev/af-wt/wp4-live-channel-r2 checkout -- scripts/secret-scan.mjs`, then confirmed by `git diff --quiet HEAD -- scripts/secret-scan.mjs`).
  - Validation: `node --test scripts/secret-scan.test.mjs`; negative control recorded in the changes log.
- [ ] Step 2.2: In `services/api/tests/app/test_live_hub.py`, add above `test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow` a class `_ContendedLock(asyncio.Lock)` with `__init__` creating `self.contended = asyncio.Event()` and `async def acquire(self) -> bool` that calls `self.contended.set()` when `self.locked()` is true, then `return await super().acquire()`. In the test: before `a = await connect(...)`, assign `serial = _ContendedLock()` and `world.live_hub._serial = serial` (via `monkeypatch.setattr(world.live_hub, "_serial", serial)`); after `await asyncio.wait_for(entered.wait(), WAIT_SECONDS)` call `serial.contended.clear()`; after `await world.pacts.block(...)` replace the 200-iteration loop and the `_waiters` assert with `await asyncio.wait_for(serial.contended.wait(), WAIT_SECONDS)`. Keep every other assertion. The docstring gains "the worker's wait is seen by the lock's contention event".
  - Why: task "must not poll asyncio.Lock's private _waiters; use an explicit event or hook"; carried review F-m5 / RT17; research §Selected Approach (c), Alternative C.
  - Success: `grep -rn _waiters services/api/tests` returns nothing; the test passes; with `LiveHub.subscribe`'s `async with self._serial:` replaced by `if True:` in the working tree only (negative control) the test fails. hub.py is staged, not committed: restore it from the index with `git -C C:/dev/af-wt/wp4-live-channel-r2 restore --worktree services/api/cotraining/app/live/hub.py`, never `git checkout HEAD --`, then confirm `git -C C:/dev/af-wt/wp4-live-channel-r2 diff --quiet -- services/api/cotraining/app/live/hub.py` exits 0.
  - Validation: `uv run --project services/api pytest services/api/tests/app/test_live_hub.py -k "block_queued or listener_restarts or gap"`; negative control recorded in the changes log.

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Run project-wide validation with the slice staged.
  - Commands: `uv sync --project services/api`, `npm ci`, then `git -C C:/dev/af-wt/wp4-live-channel-r2 add -A -- services/api/AGENTS.md scripts/secret-scan.test.mjs services/api/tests/app/test_live_hub.py docs/DECISIONS.md` and `node scripts/check.mjs`. If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load (parallel wp4-media-pipeline-r2 and wp4-moment-job-r1), wait and rerun, up to 12 times, noting each retry in the changes log.
- [ ] Step 3.2: Confirm the fail-closed gap re-check: the gap tests (`test_a_block_lost_in_a_listener_gap_drops_the_follows`, the erasure-in-gap and raising re-check tests) pass in the check's pytest run; `hub.py` has no staged change from this round (`git diff -- services/api/cotraining/app/live/hub.py` empty).
- [ ] Step 3.3: Write `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r2-changes.md`: one row per finding (F-M2/RT16, F-m4/RT20, F-m5/RT17 fixed; F-M1, F-m1, F-m2, F-m3, gap re-check confirmed), both negative controls with their outputs, the check run and any retries; names, never an assignment of a value to the token variable.
- [ ] Step 3.4: Fix minor issues inline (ruff format, lint, a typo); anything beyond minor: stop, document it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs` exits 0 — Traces to: task Verification.
- The scan test pins main's entry both ways — Command: `node --test scripts/secret-scan.test.mjs` passes, and fails with the entry removed (negative control) — Traces to: task F-M1 / RT20.
- No test reads `_waiters` — Command: `grep -rn _waiters services/api/tests` prints nothing — Traces to: task RT17.
- The interleaving, restart and gap tests pass — Command: `uv run --project services/api pytest services/api/tests/app/test_live_hub.py` — Traces to: task F-m1, F-m2, gap re-check.
- No edit outside the plan's files and no change to `scripts/secret-scan.mjs`, `hub.py`, `apps/`, `infra/`, `scripts/spikes/`, `uv.lock`, `package-lock.json` or `migrations` — Command: `git -C C:/dev/af-wt/wp4-live-channel-r2 diff --stat` (unstaged against the round-1 index) lists only the four files plus the changes log — Traces to: task Bounds.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The D6 line matches D12's scope — How to verify: read `services/api/AGENTS.md` `- D6:` against `delivery/cotraining/decisions/2026-12-31-2.md:8` in the platform repo — Traces to: RT16, carried review "Outstanding".
- The landed D6 line agrees with the parallel slices' wording — How to verify: union review compares the line after wp4-media-pipeline-r2 and wp4-moment-job-r1 — Traces to: carried review follow-up (RT16).

## Testing

Characterisation first: before any edit, run `node --test scripts/secret-scan.test.mjs` and `uv run --project services/api pytest services/api/tests/app/test_live_hub.py` on the staged tree and record that both pass (the existing behaviour to preserve). Then the two test edits, each with a negative control: (1) remove main's `ACCESS_TOKEN_ENV` entry from `scripts/secret-scan.mjs` in the working tree only, run the scan test, see the allowed arm fail, restore with `git restore --worktree scripts/secret-scan.mjs` (it is committed at HEAD, so `git checkout -- scripts/secret-scan.mjs` works too) and confirm with `git diff --quiet -- scripts/secret-scan.mjs`; (2) replace `async with self._serial:` in `LiveHub.subscribe` with `if True:` in the working tree only, run the interleaving test, see it fail, restore with `git restore --worktree services/api/cotraining/app/live/hub.py` (restores the staged round-1 copy; never `git checkout HEAD --`, which would drop the new file) and confirm with `git diff --quiet -- services/api/cotraining/app/live/hub.py`. Last, the full `node scripts/check.mjs`.

Why it was not caught: N/A - change; the review found these by reading, the earlier arms passed because they asserted only one direction.

## Falsifiable Verification

- The scan test fails if main's entry is removed. Fails when: with the entry deleted from `scripts/secret-scan.mjs`, `node --test scripts/secret-scan.test.mjs` still reports `# fail 0`.
- A real value assigned to the variable is still found. Fails when: any of the four assignment shapes yields `[]` from `scanText('deploy.env', ...)`, so the test reports a failure.
- The interleaving test observes the worker waiting for the subscribe's lock. Fails when: with `subscribe`'s lock removed the test still passes, or with the lock in place `wait_for(serial.contended.wait(), WAIT_SECONDS)` raises `TimeoutError`.
- No test depends on a CPython-private lock attribute. Fails when: `grep -rn _waiters services/api/tests` prints a line.
- The D6 line states D12's six items and keeps the push switch and S-2 note. Fails when: the `- D6:` line lacks any of `camera`, `upload`, `media`, `moment job`, `push`, `live channel`, `COTRAINING_PUSH_SENDER`, `/spike/s2/ws`.
- The gap re-check is still fail-closed. Fails when: `test_a_block_lost_in_a_listener_gap_drops_the_follows` or a raising re-check test fails in `node scripts/check.mjs`.

## Bug Class and Guard

N/A - change: a rework round on an unshipped feature, not a bug fix; the tests added are the round's own guards.

## Risks

- The lock subclass is constructed before the hub's loop is used — Mitigation: since Python 3.10 `asyncio.Lock` binds its loop on first use, and the test runs inside the pytest-asyncio loop; the test's `wait_for` turns a hook that never fires into a timeout, never a silent pass.
- A contention set by something other than the block's signal (an earlier signal from `connect`) — Mitigation: `serial.contended.clear()` right after `entered`, while the subscribe holds the lock, so only a later acquire sets it.
- The negative control's restore loses round 1's staged hub.py — Mitigation: restore with `git restore --worktree` (from the index), check `git diff --quiet`, never `git checkout HEAD --` (memory: verify the verification step).
- Parallel slices load the shared Postgres and jest — Mitigation: the task's retry rule (up to 12, each noted).
- The D6 wording collides with wp4-media-pipeline-r2 or wp4-moment-job-r1 at land — Mitigation: start from main's exact line so a rebase diff stays small; the union review compares it with D12.

## Open Decisions (resolve before implementing)

- D6 wording — Recommended: main's line with the six-item D12 sentence and the "shares no code with `/v1/live`" note, as Step 1.1 gives; assumption made unattended, David may reword. Impact if deferred: none for the build; the union review checks it.
- Whether to also strip `EXPO_ACCESS_ENV` from any other file — Recommended: no; `grep -rn EXPO_ACCESS_ENV` in research found it only in the test line this plan changes. Impact if deferred: none.

## Out of Scope

- `scripts/secret-scan.mjs` — Reason: the task keeps main's entry; changing it is not asked.
- Any `hub.py` behaviour change (bounded queue, subscribe read outside the lock, batched gap re-check) — Reason: research §Potential Next Research; carried follow-ups RT6, RT15, RT26.
- Root `CLAUDE.md` and `AGENTS.md` D6 text, and the carried "session end and block keep the socket open" / "approve means verification" items — Reason: carried for David (research §Open Decisions; review RT19, RT16, RT26, RT40).
- A mixed-outcome gap test and a raising `session_pact` test — Reason: research §Potential Next Research (RT9, RT10, confidence 60).
- Hosted VERIFY of the listener — Reason: needs the dev environment; no deploy call allowed (task Bounds, DECISIONS item 16).
- `apps/`, `infra/`, `scripts/spikes/`, migrations, dependencies — Reason: task Bounds.
