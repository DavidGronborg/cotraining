<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-live-channel-r1 | agent: implement:wp4-live-channel-r1 -->
# Changes: wp4-live-channel-r1 (rework round 1: the listener gap fails closed)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-r1-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended inside `/wf-wave`; STAGE-INPUT `autonomy` pause applies to the workflow's gates, not to plan phases)

Ran unattended in the worktree `C:/dev/af-wt/wp4-live-channel-r1` (repository `C:/dev/cotraining`). The Agent tool was not available to this role; every phase ran in this agent's own context. Build, test and lint commands come from the worktree's `CLAUDE.md`.

## Summary

Round 1 closes the carried review's open Major F-M4 / RT29: on a listener gap `LiveHub` now re-checks every registered connection's access with the same fail-closed loop an access signal uses (a follow that no longer holds is dropped with `unsubscribed`, an erased user is closed 4401, a re-check that raises loses every topic and is closed 1013) and only then pushes `resync` to the sockets still open. Three new tests (a block lost in a gap, an erasure lost in a gap, a gap whose re-check raises, parametrised over `user_open` and `can_follow_pact`) pin it, and a negative control shows all four cases fail on round 0's resync-only body. The services/api AGENTS.md D6 line now states that cotraining-D12 lifts the build lock for push (W14c, W14b) and the live channel alike, keeping the S-2 echo note; the AGENTS.md live bullets and DECISIONS W14e item 11 state the gap re-check, and item 17 records round 1. One deviation: main's secret scan was red on the landed wp7-expo-push-sender plan (an environment-variable name under a secret-named constant), so `scripts/secret-scan.mjs` gains one narrowed `value` allowlist entry with its reason. Rework round 2 (review `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-r1-review.md`) narrows that entry to the quoted name `"COTRAINING_EXPO_ACCESS_TOKEN"` (F-M1: the bare name hid any value assigned to the variable) and proves an assignment is still found, adds tests for the subscribe and access-signal interleaving (F-m1) and the listener restart after the last leave (F-m2), and states the gap re-check's cost in DECISIONS item 11 (F-m3).

## Changes

### Added

- `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r1-changes.md` — this log.

### Modified

- `services/api/cotraining/app/live/hub.py` — the per-connection fail-closed loop of `_recheck` moves into `_recheck_all(conns)`; the gap branch of `_handle` calls it over every connection before pushing `resync`; the module docstring's gap bullet says so; `Iterable` imported.
- `services/api/tests/app/test_live_hub.py` — three gap tests after `test_a_listener_gap_sends_resync` (unchanged): `test_a_block_lost_in_a_listener_gap_drops_the_follows`, `test_an_erasure_lost_in_a_listener_gap_closes_the_socket`, `test_a_gap_whose_recheck_fails_closes_every_connection[user_open|can_follow_pact]`.
- `services/api/AGENTS.md` — the D6 line (D12 lifts the build lock for push, W14c and W14b, and the live channel; real users wait for C1 to C4; the S-2 echo note kept; the sentence calling push I/O locked dropped); "Closing follows", "Limits" and "Tests" bullets name the gap re-check.
- `docs/DECISIONS.md` — W14e item 11 says the gap re-checks every connection fail-closed before `resync`; new item 17 records round 1 in one line.
- `scripts/secret-scan.mjs` — one `value` allowlist entry, `rules: ['generic-assignment']`, for the quoted environment-variable name `"COTRAINING_EXPO_ACCESS_TOKEN"` the landed wp7-expo-push-sender plan quotes (see Additional or Deviating Changes; narrowed in Rework 2).
- `scripts/secret-scan.test.mjs` — (Rework 2) a test that the entry covers the quoted-name constant and none of four synthetic assignments to the variable; the stale-entry test writes an entry that carries its own quotes as is.
- `services/api/tests/app/test_live_hub.py` — (Rework 2) `test_the_listener_restarts_for_a_connection_after_the_last_one_left` (F-m2) and `test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow` (F-m1); `asyncio` and `WAIT_SECONDS` imported.

### Removed

- none

## Validation

### Phase 1: The gap re-checks every connection

- `uv run pytest -q tests/app/test_live_hub.py` (in `services/api`) — pass (56 tests, all dots), before the new tests were added; the RT1/RT23/RT24 tests and `test_a_listener_gap_sends_resync` unchanged and green.

### Phase 2: Gap tests and the negative control

- `uv run pytest -q tests/app/test_live_hub.py` — pass with the three new tests (the `-k gap -rA` run lists `test_a_listener_gap_sends_resync` and the four new cases PASSED).
- Negative control (Step 2.4): `hub.py` and the test file staged first; saved `git hash-object services/api/cotraining/app/live/hub.py` = `84ffea2ac711724434a4ecf8ff910f803635e81d`. Patched out the one line `await self._recheck_all(self.connections())` from the gap branch (round 0's resync-only body); `git diff` showed exactly that removed line. `pytest -k gap`: FAILED `test_a_block_lost_in_a_listener_gap_drops_the_follows`, `test_an_erasure_lost_in_a_listener_gap_closes_the_socket`, `test_a_gap_whose_recheck_fails_closes_every_connection[user_open]` and `[can_follow_pact]`; `test_a_listener_gap_sends_resync` passed. Restored with `git checkout -- services/api/cotraining/app/live/hub.py` (from the staged index copy); hash after restore `84ffea2ac711724434a4ecf8ff910f803635e81d`, equal to the saved one. Rerun of the whole file: pass.

### Phase 3: Docs

- `grep -n "D6:" services/api/AGENTS.md` — line 32 names D12, push (W14c `wp7-expo-push-sender`, W14b `wp7-push-client`) and the live channel, real users waiting for C1 to C4 (THREAT-MODEL 5A), and the S-2 echo note; no sentence says push code is locked.
- `grep -c "Round 1\*\*" docs/DECISIONS.md` — 1 (item 17, one line).

### Phase 4: Confirm the in-wave fixes and the cheap SUGGEST items

Each read in this worktree; no code was needed for any of them.

- RT1/RT23 (fail-closed re-check) — holds: the loop is now `hub.py` `_recheck_all`, used by both `_recheck` and the gap; tests `test_live_hub.py` `test_a_recheck_whose_read_fails_closes_every_named_connection` (parametrised, three connections, `dropped["recheck:ConnectionError"] == 3`) and `test_a_recheck_failure_leaves_the_signals_other_users_alone` pass.
- RT2 (every named connection re-checked, not only the first) — holds: same loop and parametrised test.
- RT24 (erasure between auth and register) — holds: `hub.py` `subscribe` asks `user_open` before `_pact_of`; `test_an_erasure_the_hub_missed_closes_the_socket_at_subscribe` passes.
- RT8 (`ws_max_size` proven) — holds: `tests/http/test_live_uvicorn.py:115-121` asserts the library's close reason `frame exceeds limit of 2048 bytes`, `:124-128` the control at the 16 MiB default closing `(1009, "")`; passes under check.mjs.
- RT9 (reconnect test no longer races the probe) — holds: `tests/db/test_live_notify.py:201-218` kills the listener's backend by `listener._driver.get_server_pid()` and `pg_terminate_backend`, not by query text; runs in the tests/db leg of check.mjs.
- RT10 — holds: `tests/app/test_events.py:285` `test_a_rollback_clears_the_pending_notifications`.
- RT11 — holds: `tests/db/test_live_notify.py` keeps its commit-only and rollback cases (module docstring line 4).
- RT12/RT13 — holds: `tests/http/test_live_idor.py:119-152`, `test_an_outsider_is_refused_and_receives_nothing` with `_quiet(attacker)` and `_receives_nothing_but_the_victim_does`.
- RT20 — holds: `docs/spikes/S-2.md:81` names `ws_max_size` = `ws_max_frame_bytes` (2048 bytes) and its effect on the S-2 echo.

### Phase 5: Project-wide validation

- `uv sync --project services/api` — pass (45 packages checked, nothing changed).
- `npm ci` — pass (audit notice only).
- `node scripts/check.mjs` (slice staged with `git add -A`), run 1 — fail at the secret scan only: one `generic-assignment` finding in `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, a file this slice did not touch. Scanning `e316212:` and `2e4b732:` copies of that file with `scanText` gives the same finding, so main itself is red at this step since wp7-expo-push-sender landed. Fixed by the allowlist entry (Additional or Deviating Changes); `node scripts/secret-scan.mjs` then reports 0 findings and `node --test scripts/secret-scan.test.mjs` passes 12/12 (the stale-entry test quotes every value entry under a secret-named key, and the new entry is suppressed there too).
- `node scripts/check.mjs`, run 2 — see the result line below.

- `node scripts/check.mjs` (slice staged with `git add -A`, this log included), run 2 — pass, exit 0: `check: all 18 steps ok (--fast)`; pytest 2803 passed in 1122.96 s (tests/db included, so RT9's reconnect test ran), jest 116 suites / 1819 tests passed. No tests/db XX000, deadlock or jest timeout occurred, so no retry was taken.
- Bounds: `git diff --cached --name-only e316212 -- services/api/migrations services/api/pyproject.toml services/api/uv.lock package.json package-lock.json apps infra scripts/spikes` — empty (no migration, no dependency, nothing under `apps/`, `infra/`, `scripts/spikes/`).

### Rework 2: the review's findings

- `node --test scripts/secret-scan.test.mjs` — pass, 13/13.
- `node scripts/secret-scan.mjs` — pass, 1468 files, 0 findings; `scanText` on the wp7-expo-push-sender plan gives 0 findings with the entry and 1 (line 149) without it.
- F-M1 negative control (scratchpad `scanText` probe, nothing written to the worktree): with the old bare-name entry, `NAME=value`, `NAME = "value"` and `"NAME": "value"` (synthetic value) give 0 findings; with the narrowed entry each gives 1.
- `uv run pytest -q tests/app/test_live_hub.py` (in `services/api`) — pass, 58 tests; `ruff check`, `ruff format --check` (after one `ruff format` of the test file) and `uv run --frozen mypy` (334 files) — pass.
- F-m1 negative control: `hub.py` saved hash `84ffea2ac711724434a4ecf8ff910f803635e81d`; replaced `async with self._serial:` in `subscribe` by `if True:` (`git diff --stat`: 1 line); the new interleaving test FAILED (the block's signal was handled while the subscribe was paused: no lock waiter); restored with `git checkout -- services/api/cotraining/app/live/hub.py`, hash after restore equal to the saved one.
- `node scripts/check.mjs` (slice staged with `git add -A`, this log included) — pass, exit 0: `check: all 18 steps ok (--fast)`; pytest 2805 passed in 567.48 s (tests/db included), jest 116 suites / 1819 tests passed. No tests/db XX000, deadlock or jest timeout occurred, so no retry was taken.
- Bounds: nothing under `apps/`, `infra/`, `scripts/spikes/`, no migration, no dependency in this round's edits (`git diff` before staging named only `docs/DECISIONS.md`, `scripts/secret-scan.mjs`, `scripts/secret-scan.test.mjs`, `services/api/tests/app/test_live_hub.py` and this log).

### Manual verification (pending human)

- The AGENTS.md D6 line matches D12's scope — How to verify: read `services/api/AGENTS.md:32` beside `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/decisions/2026-12-31-2.md` — Status: **pending human verification**
- The negative control is genuine — How to verify: Phase 2 above shows the patched line, the four failing cases and the matching hash after restore — Status: **pending human verification**

## Rework 1

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M4 / RT29 (access fails open after a listener gap) | `services/api/cotraining/app/live/hub.py`, `services/api/tests/app/test_live_hub.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` | The gap re-checks every connection fail-closed before `resync`; tests for a lost block, a lost erasure and a raising re-check; negative control recorded. |
| RT1, RT23, RT2, RT24, RT8, RT9, RT10, RT11, RT12, RT13, RT20 | none | Confirmed holding (Phase 4). |
| AGENTS.md D6 line (task) | `services/api/AGENTS.md` | States D12 for push (W14c, W14b) and the live channel alike; S-2 echo note kept. |
| Main's red secret scan (found in Phase 5) | `scripts/secret-scan.mjs`, `docs/DECISIONS.md` | One narrowed value entry for an environment-variable name in a landed plan. |

## Rework 2

Work list: the review log `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-r1-review.md` (read-only).

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT2) | `scripts/secret-scan.mjs`, `scripts/secret-scan.test.mjs`, `docs/DECISIONS.md` | Entry narrowed to the quoted name `"COTRAINING_EXPO_ACCESS_TOKEN"`; a test proves four assignment shapes to the variable are still found; the stale-entry test quotes such an entry as is; DECISIONS item 17 and this log's claim corrected. |
| F-m1 (RT4) | `services/api/tests/app/test_live_hub.py` | Subscribe paused in `can_follow_pact` with the pre-block answer while the block's signal waits on the serial lock; the follow is dropped with `unsubscribed`. Negative control recorded. |
| F-m2 (RT5) | `services/api/tests/app/test_live_hub.py` | After the last leave a new connection gives `starts == 2`, `listening`, and a leave's signal reaches it. |
| F-m3 (RT13) | `docs/DECISIONS.md` | Item 11 states the re-check's cost under the serial lock. |
| RT9, RT10 (notes) | none | Not taken: below the report threshold, the shared `_recheck_all` loop is covered. |

Round 1 (stage round 1): STAGE-INPUT `reviewPath` was null; the work list is the task's (the carried review `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-review-carried.md`, read-only, via the plan). Round 0's staged files that this round did not change were left as staged.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `hub.py`: `_recheck_all` extracted; `_recheck` ends with it |
| Step 1.2 | `[x]` | `hub.py`: gap branch re-checks, then `resync` |
| Step 1.3 | `[x]` | `hub.py` docstring gap bullet |
| Step 2.1 | `[x]` | `test_a_block_lost_in_a_listener_gap_drops_the_follows` |
| Step 2.2 | `[x]` | `test_an_erasure_lost_in_a_listener_gap_closes_the_socket` |
| Step 2.3 | `[x]` | `test_a_gap_whose_recheck_fails_closes_every_connection` (2 cases, `== 4`) |
| Step 2.4 | `[x]` | negative control: 4 fail, hash restored `84ffea2a…` |
| Step 3.1 | `[x]` | `services/api/AGENTS.md:32` |
| Step 3.2 | `[x]` | AGENTS.md Closing follows, Limits, Tests bullets |
| Step 3.3 | `[x]` | DECISIONS W14e item 11 and item 17 |
| Step 4.1 | `[x]` | all items hold; no code added |
| Step 5.1 | `[x]` | `uv sync`, `npm ci` |
| Step 5.2 | `[x]` | check.mjs, see Phase 5 |
| Step 5.3 | `[x]` | no ruff, format or mypy fix needed beyond check.mjs's run |
| Step 5.4 | `[x]` | nothing beyond minor; the secret-scan red is logged as a deviation |
| Step 5.5 (added) | `[x]` | `scripts/secret-scan.mjs` allowlist entry; see Additional or Deviating Changes |
| Rework 2: F-M1, F-m1, F-m2, F-m3 (added) | `[x]` | see `## Rework 2` |

## Additional or Deviating Changes

- `scripts/secret-scan.mjs`: one `value` allowlist entry, `match: '"COTRAINING_EXPO_ACCESS_TOKEN"'` (the quoted name, narrowed in Rework 2 from the bare name), `rules: ['generic-assignment']`, with its reason; DECISIONS W14e item 17 names it.
  - Reason: the verification (`node scripts/check.mjs` exits 0 with the slice staged) failed only at the secret scan, on `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, landed on main with wp7-expo-push-sender (2e4b732) and unchanged since: a module constant set to the environment variable's name, which is not a credential (the token comes from Key Vault by `secretRef`). The plan is read-only after its gate and under this stage's `forbid` (`.rpi-tracking/plans/**`), so the file cannot be reworded. Precedent: DECISIONS W1b items 15-16 cleared tracking-log hits by a value entry with a reason. The entry is narrowed to the one rule and to the quoted name as a value. Round 1's claim that the bare-name entry "cannot hide a real token" was false (review F-M1): a finding's match starts at the secret-named key, so the bare name covered any value assigned to the variable. The quoted form covers only a constant whose value is the name; `COTRAINING_EXPO_ACCESS_TOKEN=...` and `"COTRAINING_EXPO_ACCESS_TOKEN": "..."` are still found, and `secret-scan.test.mjs` proves it.
  - Trace: out-of-band (Step 5.2's verification). Parallel slices of the wave hit the same red; whichever lands first carries the entry, and the others' rebase keeps one copy.
- Rework 2: the stale-entry test in `scripts/secret-scan.test.mjs` wrapped every value entry in double quotes; an entry that carries its own quotes is now written as is, so it still produces its one finding.
  - Reason: otherwise `""NAME""` matches no rule and the narrowed entry reads stale. Trace: F-M1.
- Step 2.2 asserts `a.socket.sent.empty()` after the close rather than reading frames, the plan's "the first thing `a` sees is the close", since a closed `FakeSocket` refuses sends.
  - Reason: equivalent and deterministic. Trace: Step 2.2.

## Blockers

None.

## Release Summary

Seven files changed by this round beside round 0's staged work: `hub.py` (one helper extracted, the gap branch re-checks), `test_live_hub.py` (five tests, six cases), `scripts/secret-scan.test.mjs`, `services/api/AGENTS.md`, `docs/DECISIONS.md`, `scripts/secret-scan.mjs` and this log. No migration, no dependency, nothing under `apps/`, `infra/` or `scripts/spikes/`. Operator note: a listener gap now costs one or more access reads per open socket under the hub's serial lock, and a transient database error during the gap closes every socket on that replica with 1013 (clients reconnect after their backoff). Hosted VERIFY of the listener across scale-out stays carried (DECISIONS W14e item 16).
