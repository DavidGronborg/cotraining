<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-live-channel-r1 | agent: plan:wp4-live-channel-r1 -->
# Implementation Plan: wp4-live-channel-r1 (rework round 1: the listener gap fails closed)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-r1-research.md`
**Date:** 2026-12-31
**Task kind:** change - STAGE-INPUT `taskKind`; a rework round of an unlanded slice (review F-M4 / RT29)
Recurrence verdict: DOWN - access signals missed by the hub go down because every way a signal can be missed (a raising read, a listener gap) now runs the same fail-closed re-check loop, pinned by gap tests and a negative control

Ran unattended inside `/wf-wave`: no question was asked; assumptions are logged under Open Decisions. The Agent tool was not available to this role; the plan was written in this agent's own context.

## Overview

On a listener gap, `LiveHub` re-checks every registered connection's access with the existing fail-closed loop before pushing `resync`, with tests (a re-check that raises included), a negative control, and the AGENTS.md and DECISIONS text that goes with it.

## Objectives

### User Requirements

- "Fix it fail-closed (on a gap, re-check every connection's access from the database and drop or close what no longer holds; a failing re-check closes the socket) and test it, including a re-check that raises." — Source: STAGE-INPUT `task`; carried review F-M4 / RT29.
- "Also confirm the in-wave round's fixes hold (RT1/RT23 fail-closed recheck, RT8 ws_max_size proven, RT9 the reconnect test's kill no longer racing the probe) and take the SUGGEST items that are cheap (RT2, RT24, RT10, RT12, RT13, RT20)." — Source: STAGE-INPUT `task`.
- "services/api/AGENTS.md took round 0's D6 line, which still says push code is locked: rewrite that line so it states D12 lifts the build lock for push (W14c, W14b) and the live channel alike, keeping the S-2 echo note." — Source: STAGE-INPUT `task`.
- "Record round 1 in one line in the slice's DECISIONS section. Fix any Major the review finds." — Source: STAGE-INPUT `task`.
- Bounds: no new dependency, no migration, no edit under `apps/`, `infra/`, `scripts/spikes/`; synthetic data only; no deploy, az, gh, eas or git remote call. — Source: STAGE-INPUT `task`.
- "node scripts/check.mjs exits 0 with the slice staged"; a tests/db XX000 on `ct_owner`, deadlock or jest timeout under load is retried up to 12 times, each retry noted. — Source: STAGE-INPUT `task`.

### Derived Objectives

- Reuse the per-connection try/except of `_recheck` as the single fail-closed unit; the gap passes every connection to it. — Derived from: research §Selected Approach.
- `resync` goes after the re-check, so a client reading over HTTP on `resync` already lacks the dropped follows; a socket closed by the re-check gets no `resync` (`LiveConnection.push` is a no-op once closed, `protocol.py:139-146`). — Derived from: research §Selected Approach.
- DECISIONS W14e item 11 and the AGENTS.md "Closing follows" and "Limits" bullets state the gap re-check (CLAUDE.md non-negotiable 7: docs ship with the code). — Derived from: research §Implementation impact; carried review line 115.
- The hub module docstring bullet on the gap changes with the code. — Derived from: research §Implementation impact (`hub.py:17`).

## Root Cause and Fix

N/A - task kind is change (a rework of an unlanded slice). For the record: `_handle`'s gap branch (`hub.py:226-230`) pushes `RESYNC` and returns without any access read, so a block or erasure signal committed while the LISTEN session was down never drops follows or closes sockets; the fix runs the fail-closed re-check over every connection on the gap.

## Context

### Files this plan touches

- `services/api/cotraining/app/live/hub.py` — modify: factor the per-connection loop out of `_recheck` (lines 261-268) into `_recheck_all(conns)`; the gap branch of `_handle` (lines 227-230) calls it over `self.connections()` then pushes `RESYNC`; docstring bullet at line 17.
- `services/api/tests/app/test_live_hub.py` — modify: add three gap tests beside `test_a_listener_gap_sends_resync` (line 349), which stays unchanged.
- `services/api/AGENTS.md` — modify: the D6 line (line 32), the "Closing follows" bullet (line 128), the "Limits" bullet's last sentence (line 130), the "Tests" bullet's list for `test_live_hub.py` (line 132: add "a listener gap's re-check").
- `docs/DECISIONS.md` — modify: W14e item 11 (line 1169) and one new item 17 recording round 1 at the end of the W14e section (after line 1174).
- `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r1-changes.md` — add (Implement's log: plan step status, the negative control, the confirmations, each check.mjs retry).
- `services/api/tests/app/live_support.py` — read-only reference (`LiveWorld`, `connect`, `subscribe`, `FakeSocket.quiet`, `closed`).
- `services/api/tests/fakes.py` — read-only reference (`FakeLiveBus.attach`/`detach` at 1573-1578, `FakeNotificationSource.drop()` at 1620-1623); no fake change.
- `services/api/cotraining/app/live/protocol.py` — read-only reference (`push` no-op after close, 139-146).
- `services/api/cotraining/adapters/db/listen.py` — read-only reference (`_supervise`, `on_gap`, 97-110).
- `services/api/tests/http/test_live_uvicorn.py`, `services/api/tests/db/test_live_notify.py`, `services/api/tests/app/test_events.py`, `services/api/tests/http/test_live_idor.py`, `docs/spikes/S-2.md` — read-only (confirmations of RT8, RT9, RT10, RT11, RT12, RT13, RT20).
- `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/decisions/2026-12-31-2.md` — read-only reference (D12's wording; read by the planner, quoted below).

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (worktree root) — install with `uv sync --project services/api` and `npm ci`; verify with `node scripts/check.mjs`.
- `services/api/AGENTS.md` — the app layer imports no adapter; tests on fakes; synthetic data only.
- Negative-control convention (RT14; memory "verify the verification step") — confirm the patch applied, then restore and byte-check against a saved copy (the file is staged, so `git checkout -- <file>` restores the index copy; compare `git hash-object` before and after).

### External dependencies

- None new. Python 3.12, pytest, asyncio as already locked in `services/api/uv.lock`.

## Adjacent Code

- `services/api/cotraining/app/live/hub.py:253-260` — `_recheck`'s connection collection for an `AccessSignal`; unchanged, it now hands its dict to `_recheck_all`.
- `services/api/cotraining/app/live/hub.py:270-280` — `_recheck_one` (user_open, then each topic through `_pact_of`); unchanged, it is the check the gap reuses.
- `services/api/cotraining/app/live/hub.py:216-224` — `_work` holds `self._serial` around `_handle`; unchanged, so the gap re-check cannot interleave with a subscribe.
- `services/api/cotraining/app/live/hub.py:188-209` — `subscribe` checks `user_open` first (RT24); unchanged.
- `services/api/cotraining/app/live/hub.py:231-233` — malformed payloads counted, no re-check; unchanged (Open Decisions).
- `services/api/cotraining/adapters/db/listen.py:97-110` — raises the gap; unchanged.

## Simplest Version Considered

Closing every socket with 1013 on a gap (research Alternative A) is smaller, but it forces a reconnect storm on every listener drop and makes `resync` unreachable, and the task words the fix as a re-check. This plan's version is still small: one extracted helper (about eight lines moved), a two-line gap branch, three tests, and doc text.

## Implementation Checklist

### [ ] Phase 1: The gap re-checks every connection

<!-- parallelizable: false -->

- [ ] Step 1.1: In `services/api/cotraining/app/live/hub.py`, extract lines 261-268 into `async def _recheck_all(self, conns: Iterable[Subscriber]) -> None` (iterate `list(conns)`, the same try/except: count `recheck:<class>`, log the class only, `_forget_topics`, `close(CLOSE_UNAVAILABLE)`), and make `_recheck` end with `await self._recheck_all(conns)`. Import `Iterable` from `collections.abc`.
  - Why: research §Selected Approach and §Pattern reference; user requirement "a failing re-check closes the socket".
  - Success: `_recheck` has no try/except of its own; the existing RT1/RT23 tests still pass.
  - Validation: `uv run --directory services/api pytest -q tests/app/test_live_hub.py`
- [ ] Step 1.2: Replace the gap branch of `_handle` (`hub.py:227-230`) with: `await self._recheck_all(self.connections())`, then `for conn in self.connections(): conn.push(RESYNC)`, then `return`.
  - Why: F-M4 / RT29; research §Selected Approach (re-check first, then `resync`; a closed socket's push is a no-op).
  - Success: the gap branch performs an access read per connection before any `resync`.
  - Validation: `uv run --directory services/api pytest -q tests/app/test_live_hub.py -k gap`
- [ ] Step 1.3: Rewrite the docstring bullet at `hub.py:17` to: a listener gap re-checks every connection as an `AccessSignal` re-check does (signals in the gap are lost), fail-closed the same way, then sends `resync` to every connection still open.
  - Why: research §Implementation impact.
  - Success: the docstring names the gap re-check.
  - Validation: `uv run --directory services/api ruff check` and `uv run --directory services/api mypy`

### [ ] Phase 2: Gap tests and the negative control

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `test_a_block_lost_in_a_listener_gap_drops_the_follows` to `services/api/tests/app/test_live_hub.py` after line 355: connect `pair.a` and `pair.b`, subscribe each to the pact; `world.bus.detach(world.source)`; `await world.pacts.block(pair.a, pair.pact_id)`; `world.bus.attach(world.source)`; `world.source.drop()`; for each client assert the next frame is `unsubscribed` for `pact_topic(pair.pact_id)`, the one after is `resync`, `connection.topics == {}`, then `quiet()` (socket open); assert `followers(pact_topic(pair.pact_id)) == set()`. Before the gap, assert with `quiet()` that the detached block delivered nothing (proves the signal was lost, not handled).
  - Why: user requirement "drop ... what no longer holds"; research §Implementation impact test (a).
  - Success: passes with Phase 1; fails on the resync-only body (Step 2.4).
  - Validation: `uv run --directory services/api pytest -q tests/app/test_live_hub.py -k lost_in_a_listener_gap`
- [ ] Step 2.2: Add `test_an_erasure_lost_in_a_listener_gap_closes_the_socket`: connect and subscribe `pair.a` and `pair.b` to the pact; detach; `await world.erasure.request_erasure(pair.a)`; attach; `drop()`; assert `a.socket.closed() == CLOSE_AUTH`, `await a.finished()`, no `resync` precedes the close (the first thing `a` sees is the close); `b` receives `resync` and keeps `pact_topic(pair.pact_id)` (as `test_an_erasure_request_closes_the_users_sockets`, line 260).
  - Why: user requirement "close what no longer holds"; research test (b).
  - Success: passes with Phase 1; fails on the resync-only body.
  - Validation: same file, `-k erasure_lost`
- [ ] Step 2.3: Add `test_a_gap_whose_recheck_fails_closes_every_connection`, parametrised over `failing` in `["user_open", "can_follow_pact"]`: connect `pair.a`, a second `pair.a`, `pair.b` and `other.a` (an unrelated pact), subscribe each to its own pact; monkeypatch `world.access_rules.<failing>` to raise `ConnectionError("synthetic access read failure")` (as line 285); `world.source.drop()`; assert every client closes `CLOSE_UNAVAILABLE` with no `resync` first, `finished()`, `connection.topics == {}`, both pacts' followers empty, and `dropped["recheck:ConnectionError"] == 4`.
  - Why: user requirement "including a re-check that raises"; research test (c) (a gap names no one, so the unrelated pact's connection is re-checked too).
  - Success: passes with Phase 1; with the resync-only body the sockets get `resync` and stay open, so it fails.
  - Validation: same file, `-k gap_whose_recheck_fails`
- [ ] Step 2.4: Negative control: save `git hash-object services/api/cotraining/app/live/hub.py`; patch the gap branch back to the resync-only body (lines as in round 0); confirm the patch applied (`git diff -- services/api/cotraining/app/live/hub.py` shows the gap branch changed); run the three new tests and record that each fails (the parametrised one in both cases) while `test_a_listener_gap_sends_resync` passes; restore with `git checkout -- services/api/cotraining/app/live/hub.py` only if Phase 1 is staged first (`git add` the file before the control), else from a saved copy in the scratchpad; confirm the hash equals the saved one. Record all of it in the changes log.
  - Why: research test (d); RT14 convention; memory "verify the verification step".
  - Success: the changes log shows the failing run, the matching hash after restore, and a green rerun.
  - Validation: `uv run --directory services/api pytest -q tests/app/test_live_hub.py`

### [ ] Phase 3: Docs

<!-- parallelizable: true -->

- [ ] Step 3.1: Rewrite the D6 line, `services/api/AGENTS.md:32`, to: "D6: no camera, upload, queue consumption or push code before C1 to C4 close, amended by cotraining-D12 (2026-12-31), which lifts the build lock for building and testing: push delivery (W14c `wp7-expo-push-sender`, `cotraining.adapters.push.expo.ExpoPushSender`; W14b `wp7-push-client`, the mobile side) and the live channel (`/v1/live`, W14e, `wp4-live-channel`) alike are built for real and run on the hosted dev environment and David's own devices with David and the synthetic testers only; real users still wait for C1 to C4 (THREAT-MODEL 5A)." followed unchanged by the S-2 echo sentence ("The S-2 spike's synthetic echo `/spike/s2/ws` stays as it was ... shares no code with `/v1/live`."). Drop the closing sentence that calls an `ExpoPushSender` push I/O that is locked.
  - Why: user requirement (AGENTS.md D6 line); D12's text ("D6's build lock on WP4 I/O is lifted for building and testing: ... push delivery and the live channel ... with David and the synthetic testers only ... Real users are still not onboarded until C1 to C4 are closed in writing (THREAT-MODEL 5A)"), read by the planner from `delivery/cotraining/decisions/2026-12-31-2.md`.
  - Success: line 32 names D12, push (W14c, W14b) and the live channel, real users waiting for C1 to C4, and the S-2 echo note; no sentence says push code is locked.
  - Validation: `grep -n "D6:" services/api/AGENTS.md` (manual read)
- [ ] Step 3.2: In `services/api/AGENTS.md`, append to the "Closing follows" bullet (line 128): "A listener gap runs the same re-check over every connection (signals in the gap are lost), fail-closed the same way, before `resync`." Change the Limits bullet's last sentence (line 130) to "after a reconnect every connection is re-checked, then every socket still open gets `resync`." Add "a listener gap's re-check" to the `test_live_hub.py` list in the Tests bullet (line 132).
  - Why: research §Implementation impact; CLAUDE.md non-negotiable 7.
  - Success: the three bullets state the gap re-check.
  - Validation: `grep -n "gap" services/api/AGENTS.md`
- [ ] Step 3.3: In `docs/DECISIONS.md` W14e item 11 (line 1169), replace "so the hub sends every socket `resync`" with "so the hub re-checks every connection's access as for an access signal (fail-closed: a read that raises closes 1013; round 1, review F-M4), then sends every socket still open `resync`". Add item 17 after line 1174: "17. **Round 1** (review F-M4 / RT29): a listener gap re-checks every connection fail-closed before `resync`; tests for a block and an erasure lost in a gap and a gap whose re-check raises, with a negative control; the in-wave fixes RT1, RT2, RT8, RT9, RT10, RT12, RT13, RT20, RT23, RT24 confirmed; the AGENTS.md D6 line states D12 for push and the live channel."
  - Why: user requirement "Record round 1 in one line"; research §Implementation impact.
  - Success: item 11 matches the code; exactly one new line (item 17) in the W14e section.
  - Validation: `grep -n "Round 1\*\*" docs/DECISIONS.md` (manual read)

### [ ] Phase 4: Confirm the in-wave fixes and the cheap SUGGEST items

<!-- parallelizable: true -->

- [ ] Step 4.1: Read and record in the changes log, each with file:line: RT1/RT23 and RT2 (`hub.py` `_recheck_all` loop; tests at `test_live_hub.py:274`, `:299`); RT24 (`hub.py:197`, test `:322`); RT8 (`tests/http/test_live_uvicorn.py:114-126`, reason `frame exceeds limit of 2048 bytes` and the 16 MiB control); RT9 (`tests/db/test_live_notify.py:201-216`, kill by `get_server_pid()`); RT10 (`tests/app/test_events.py` rollback-clears test); RT11 (`test_live_notify.py` marker after rollback); RT12/RT13 (`tests/http/test_live_idor.py:120-150`); RT20 (`docs/spikes/S-2.md:81`). Add code only for an item found not done; research found none missing.
  - Why: user requirement "confirm the in-wave round's fixes hold ... take the SUGGEST items that are cheap"; research §In-wave fixes.
  - Success: each item has a "holds" line with its citation, or a fix step recorded.
  - Validation: (manual verification), then the Phase 5 run, which executes the tests named (RT9's runs in tests/db under check.mjs).

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Install per CLAUDE.md: `uv sync --project services/api` and `npm ci`.
- [ ] Step 5.2: Stage the slice (`git add -A` within the worktree, excluding nothing the slice owns) and run `node scripts/check.mjs`; it exits 0. A failure only in tests/db with XX000 on `ct_owner` or a deadlock, or a jest timeout under load, is waited out and rerun, up to 12 times, each retry noted in the changes log.
- [ ] Step 5.3: Fix minor issues inline (ruff, format, mypy).
- [ ] Step 5.4: For anything beyond minor: stop, document it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The three new gap tests and the existing hub tests pass — Command: `uv run --directory services/api pytest -q tests/app/test_live_hub.py` — Traces to: F-M4 / RT29.
- The full verification passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT verification.
- No migration and no dependency added — Command: `git -C C:/dev/af-wt/wp4-live-channel-r1 diff --cached --name-only e316212 -- services/api/migrations services/api/pyproject.toml services/api/uv.lock package.json package-lock.json apps infra scripts/spikes` prints only paths round 0 already staged (none of those) — Traces to: Bounds.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The AGENTS.md D6 line matches D12's scope — How to verify: read line 32 beside `delivery/cotraining/decisions/2026-12-31-2.md` — Traces to: user requirement (D6 line).
- The negative control is genuine — How to verify: the changes log shows the patched diff, the failing run and the matching hash after restore — Traces to: research test (d).

## Testing

Characterisation first: `test_a_listener_gap_sends_resync` (line 349) and the RT1/RT23/RT24 tests run unchanged before and after Phase 1; they pin the resync frame and the fail-closed loop the gap reuses. New tests on `LiveWorld` and the fakes: a block lost in a gap, an erasure lost in a gap, and a gap whose re-check raises (parametrised over `user_open` and `can_follow_pact`). Loss is real in the test: the source is detached from `FakeLiveBus` while the command commits, and `quiet()` proves nothing arrived before the gap. Negative control: the resync-only body makes all three new tests fail. Suites: the whole `scripts/check.mjs` chain, including `tests/db/test_live_notify.py` (RT9, the real reconnect).

Why it was not caught: N/A - change; round 0's gap test asserted only the resync frame, and the review caught the gap path.

## Falsifiable Verification

- A block committed during a listener gap drops both members' pact follows on the gap. Fails when: `test_a_block_lost_in_a_listener_gap_drops_the_follows` receives `resync` first, or `connection.topics` still holds `pact:<id>`.
- An erasure committed during a gap closes the erased user's socket 4401 and leaves the partner open with `resync`. Fails when: `a.socket.closed()` returns anything but 4401, or `b` receives no `resync`.
- A gap whose access read raises closes every connection 1013 and keeps no follow. Fails when: any client receives `resync`, stays open, or `dropped["recheck:ConnectionError"] != 4`.
- The tests detect the old fail-open behaviour. Fails when: with the resync-only gap branch restored, any of the three new tests passes.
- Nothing outside the slice's scope changed. Fails when: `git diff --cached --name-only` lists a path under `apps/`, `infra/`, `scripts/spikes/`, a migration, or a lockfile change.

## Bug Class and Guard

N/A - task kind is change; the gap tests and the negative control are the guard for this instance.

## Risks

- A gap on a replica with many sockets costs one or more reads per connection under the serial lock, delaying fan-out — Mitigation: bounded by sockets per replica times `ws_max_subscriptions`; noted in DECISIONS item 11; hosted VERIFY (item 16) already carries scale-out resets.
- A transient database error during the gap closes every socket 1013, causing a reconnect wave — Mitigation: fail-closed is the task's rule; clients reconnect after their backoff and re-subscribe through the checked path.
- Parallel slices (wp4-media-pipeline-r1 with migration 0016, wp1-signin-live, wp4-mobile-start-live, wp4-moment-job) load the shared DB and jest — Mitigation: the 12-retry rule for the named flake class, each retry logged.
- The negative-control restore overwrites the staged fix with something else — Mitigation: stage before the control, restore from the index, compare `git hash-object`.

## Open Decisions (resolve before implementing)

- Wording of the AGENTS.md D6 line — Recommended: the Step 3.1 text, built from D12's decision record, which the planner read (it lifts the build lock for push delivery and the live channel for building and testing with David and the synthetic testers; real users wait for C1 to C4). Assumed, since nobody could be asked. Impact if deferred: none; David can reword.
- Malformed access payloads stay a counted drop with no re-check — Recommended: keep (the publisher is app code with size-bounded payloads; a re-check on any malformed payload lets any role able to `NOTIFY ct_live` force reads for every socket). Impact if deferred: none this round; a hardening slice if David wants it.
- RT16, RT26, RT40 (session end and block drop subscriptions but keep the socket) and RT17 ("approve" means verification) await David's confirmation (carried review "Outstanding") — Recommended: unchanged this round. Impact if deferred: none to this fix.
- Root `CLAUDE.md` and `AGENTS.md` still carry the D6 wording (RT19) — Recommended: leave to integration or David; the task names only `services/api/AGENTS.md`. Impact if deferred: the root text lags D12.

## Out of Scope

- Bounding the hub queue, moving the subscribe read out from under the serial lock (RT4, RT5, RT30), mapping an `access_open` exception at auth to 1013 (RT33), `pg_notify` failure semantics (RT31) — Reason: NOTE-level follow-ups in the carried review's Follow-Up Work, not in the task.
- Root `CLAUDE.md` / `AGENTS.md` D6 text (RT19) — Reason: the task names only `services/api/AGENTS.md`.
- Re-checking on malformed payloads — Reason: Open Decisions; not asked.
- Any change to the listener (`adapters/db/listen.py`), the fakes, `apps/`, `infra/`, `scripts/spikes/`, migrations or dependencies — Reason: Bounds and research §Scope.
- Hosted VERIFY of the listener across scale-out — Reason: no deploy call allowed; DECISIONS W14e item 16 carries it.
