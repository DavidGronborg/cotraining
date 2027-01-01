<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-live-channel-r2 | agent: research:wp4-live-channel-r2 -->
# Research: wp4-live-channel-r2 (rework round 2 of the live channel)

**Commit:** 9d8cb16d86e63f5e49c59c197b3bf423848cb837 (round 1's work is staged on top, not committed)
**Branch:** run/wp4-live-channel-r2
**Repo:** cotraining
**Date:** 2026-12-31

Round 1's whole work (the live channel `/v1/live`, W14e) is staged on a base that gained wp4-mobile-start-live (0c4407e) and wp1-signin-live (511252c). The carried review (`.rpi-tracking/reviews/2026-12-31/wp4-live-channel-r1-review-carried.md`) reads Needs Rework with one Major (F-M2 / RT16) and two Minors (F-m4 / RT20, F-m5 / RT17). The task also names F-M1, F-m1, F-m2 and F-m3 from the earlier review; the staged tree already holds their fixes, and this research checks each against the tree. Ran unattended in `/wf-wave`; the Agent tool is not available, so every lens ran in this agent's own context. Verification command from the worktree CLAUDE.md: `node scripts/check.mjs`. Skill headers loaded: rpi-research v1.1.0 `e8878b30dd5a` (equals the lock), rpi-conventions v1.1.13 `67c025802547`.

## Scope and Success Criteria

- Scope in: `services/api/AGENTS.md` D6 line; `scripts/secret-scan.test.mjs` positive arm; `services/api/tests/app/test_live_hub.py` interleaving test; `docs/DECISIONS.md` (item 17 wording and one round-2 line); the changes log. Out: `apps/`, `infra/`, `scripts/spikes/`, `scripts/secret-scan.mjs` (main's entry stays), any hub behaviour change, any migration or dependency.
- Assumptions: (1) the staged conflict resolutions stand as the task states them; (2) the 116 settings count is already in `tests/test_settings.py`; (3) the review's line numbers are from the r1 tree and are re-cited below against the staged r2 tree.
- Success criteria for this research:
  - the planner can fix F-M2, F-m4, F-m5 and record round 2 without re-investigating;
  - each claim about the tree below carries a citation or a command result.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-live-channel-r2 --repo C:/dev/af-wt/wp4-live-channel-r2 --term wp4-live-channel --term live_hub` exited 1; the hits are round 1's own staged files, an earlier run of this same slice (same change, this rework, not a shipped copy), and the carried reviews. A manual `git log --all --grep=wp4-live-channel` returned nothing and `git branch -a --list "*wp4-live-channel*"` shows only this branch. The `/v1/live` code is staged here only; main (9d8cb16) has none. The r1 worktree named in an earlier tool output no longer exists (the script's git grep on it exited 128 in a first run without `--repo` pointing here).
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - each claim the task rests on, checked at 9d8cb16 plus the staged tree:
  - main's allowlist entry is `match: 'ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"'`, rule `generic-assignment` only (`scripts/secret-scan.mjs`, entries block just before `BINARY_PROBE`); `secret-scan.mjs` has no staged change (`git status`: not in the list).
  - the staged `scripts/secret-scan.test.mjs` positive arm uses `EXPO_ACCESS_ENV = "${name}"` (the test `the Expo variable entry covers its quoted name...`), which main's entry never matches, so the arm is vacuous (RT20): `ACCESS_TOKEN_ENV` is the key the plan line carries (`.rpi-tracking/changes/2026-12-31/wp1-signin-live-r1-changes.md:13`).
  - `services/api/AGENTS.md` (staged, "D6:" bullet) opens "no camera, upload, queue consumption or push code before C1 to C4 close" and says D12 lifts the lock for "push delivery ... and the live channel ... alike"; main's line (`git show HEAD:services/api/AGENTS.md`) names camera, upload, media, the moment job and live, and ends with the push-sender sentence ("The push sender (W14c) is `cotraining.adapters.push`, behind `COTRAINING_PUSH_SENDER` (off by default); no Expo SDK dependency."). The staged line drops that sentence. Decision record D12 (`delivery/cotraining/decisions/2026-12-31-2.md`, decision line) lifts "camera, upload, media processing, the moment job, push delivery and the live channel".
  - `test_live_hub.py:390,393` read `getattr(serial, "_waiters", None)` (the private attribute); `grep -n _waiters -r services/api/tests` shows only those two lines.
  - round 1's gap re-check holds: `hub.py` `_handle` runs `await self._recheck_all(self.connections())` before the `RESYNC` push on a `_Gap`; `_recheck_all` catches `Exception`, forgets the connection's topics, closes it `CLOSE_UNAVAILABLE` and goes on to the next; `_recheck_one` closes `CLOSE_AUTH` on `user_open` false and drops each topic whose `_pact_of` is None. Tests: `test_a_block_lost_in_a_listener_gap_drops_the_follows` (`test_live_hub.py`, near line 415) and the raising re-check tests.
  - F-m2 (restart) is present: `test_the_listener_restarts_for_a_connection_after_the_last_one_left` (the review cites `test_live_hub.py:106`).
  - F-m3 (cost note) is present: `docs/DECISIONS.md:1210`, item 11, "one `user_open` read per open socket plus one read per followed topic, under the hub's serial lock ... a batched read is the follow-up if replicas grow".
  - F-m1 (interleaving test) is present: `test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow` in `test_live_hub.py`.

## Research Questions

- Q1. What must the secret-scan test assert so main's narrow entry is pinned (F-M1, RT20)?
- Q2. What must the D6 line say (RT16), and what else quotes it?
- Q3. How can the interleaving test know the worker is waiting for the subscribe's lock without `_waiters` (RT17)?
- Q4. Do F-m1, F-m2, F-m3 and the fail-closed gap re-check still hold on the staged tree?
- Q5. Does anything else in the staged diff need a round-2 change?

## Selected Approach

Three small edits plus records, no production-code change: (a) rewrite the D6 bullet; (b) make the scan test's positive arm use `ACCESS_TOKEN_ENV` and keep the four assignment arms; (c) replace the `_waiters` poll with a lock subclass that sets an event when a second task contends for it.

**Rationale:** The Major is one docs line (the review itself says the fix is one line). The two Minors are test-only. The lock-subclass hook works because `LiveHub._serial` is an `asyncio.Lock` used only through `async with` (`hub.py` `subscribe` and `_work`), and in CPython 3.12 (`requires-python = ">=3.12,<3.13"`, `services/api/pyproject.toml:5`) `async with` calls the public `acquire()`, so an override of `acquire` that sets an event when `self.locked()` is true needs no private state. The test already reads `world.live_hub._serial` (it is a private hub attribute the test owns by convention), so replacing it before the first `connect` adds no new coupling beyond the same name.

**Pattern reference:** the test's existing `entered` / `release` events (`test_live_hub.py`, the `paused` stub) are the pattern: an explicit `asyncio.Event` plus `asyncio.wait_for(..., WAIT_SECONDS)`.

**Implementation impact (preview, not a plan):**

- `services/api/AGENTS.md` D6 bullet: keep "D6: no camera, upload, queue consumption, push or WebSocket code before C1 to C4 close" as the base rule; state cotraining-D12 (2026-12-31) lifts the build lock for building and testing camera, upload, media processing, the moment job, push delivery (W14c sender `cotraining.adapters.push.expo.ExpoPushSender`, W14b client) and the live channel (`/v1/live`, W14e); real users wait for C1 to C4 (THREAT-MODEL 5A). Restore main's sentence on the push sender (`cotraining.adapters.push`, behind `COTRAINING_PUSH_SENDER`, off by default, no Expo SDK dependency). Keep the staged S-2 echo note (echoes prefixed synthetic text only, stores and logs nothing, shares no code with `/v1/live`).
- `scripts/secret-scan.test.mjs`: constant line `ACCESS_TOKEN_ENV = "${name}"` scanned under a services path gives `[]`; the same line scanned with the entry removed (call `scanText` with an allowlist that excludes it, if `scanText` takes one; else `rawFindings` + `allowedBy` with `[]`) gives one `generic-assignment` finding, so the arm fails if the entry is removed. Keep the four assignment shapes; they hold against main's entry because the entry's match is the whole quoted `ACCESS_TOKEN_ENV = "..."` string.
- `services/api/tests/app/test_live_hub.py`: add a small `_ContendedLock(asyncio.Lock)` with an `asyncio.Event`; assign `world.live_hub._serial` before connecting; await the event with `wait_for` in place of the 200-iteration `_waiters` loop; keep the negative control (lock replaced by a no-op) and record it again in the changes log.
- `docs/DECISIONS.md` item 17: reword "the services/api AGENTS.md D6 line states D12 for push and the live channel" to the full D12 scope, and add one line "Round 2: ..." (task: one line in the slice's DECISIONS section). Item 11 needs no change (F-m3 holds).
- changes log: a `wp4-live-channel-r2-changes.md` with a row per finding and the check run.

## Evidence

### Codebase

- `scripts/secret-scan.mjs` (allowlist, last entry before `BINARY_PROBE`) - main's entry: value `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"`, `rules: ['generic-assignment']`, reason cites W14c and W15e. A real value assigned to `COTRAINING_EXPO_ACCESS_TOKEN` does not contain that whole string, so it is still found.
- `scripts/secret-scan.test.mjs` `describe('allowlist')` - the staged test: `constant = EXPO_ACCESS_ENV = "${name}"` expects `[]`; four assignment shapes expect one `generic-assignment` finding each. The `[]` arm never reached the entry.
- `services/api/AGENTS.md`, "D6:" bullet (staged) versus `git show HEAD:services/api/AGENTS.md` - see Premise.
- `docs/DECISIONS.md:1206-1210` item 11 - states the listener, serial lock, fail-closed re-check and the gap cost; `docs/DECISIONS.md:1216` item 17 - round 1's record, whose D6 wording is the stale part. Latest section is `## W14e decisions (slice wp4-live-channel, 2026-12-31)` at line 1196; `## David's decisions` follows at 1218.
- `services/api/cotraining/app/live/hub.py` `subscribe` (`async with self._serial:` then `user_open`, `_pact_of`) and `_work` (`async with self._serial: await self._handle(item)`) - the only two users of the lock; `_handle` / `_recheck_all` / `_recheck_one` as in the Premise.
- `services/api/tests/app/live_support.py:40-60` - `LiveWorld.__post_init__` builds `LiveHub(...)` as `world.live_hub`; no fixture builds the hub's lock separately, so a test can swap `world.live_hub._serial` before `connect`.
- `delivery/cotraining/decisions/2026-12-31-2.md` (platform repo) - D12's scope list.

### External

- None. The `asyncio.Lock.acquire` / `async with` behaviour is CPython 3.12 standard library; I did not fetch docs, so I rely on the lock's public `acquire` and `locked` methods only and the plan's test run verifies the hook (a hook that never fires times out in `wait_for`, it cannot pass silently).

### Conventions Observed

- Events plus `asyncio.wait_for(..., WAIT_SECONDS)` for ordering in hub tests - `test_live_hub.py` (`entered`, `release`).
- Allowlist entries carry a `rules` list and a reason; the stale-entry test requires every entry to apply to something - `scripts/secret-scan.test.mjs` `staleEntries` test and `docs/DECISIONS.md` W0 item 3.
- Tracking text describes a secret-shaped literal, never reproduces it - `docs/DECISIONS.md:176`; build names with string concatenation as the staged test does (`'COTRAINING_EXPO_' + 'ACCESS_TOKEN'`). The artefact and changes log must not paste an assignment of a value to the token name.

## Alternatives Evaluated

### Alternative A: keep `_waiters` with a comment

- Summary: leave the poll, note it is a CPython internal.
- Pros: zero diff. Cons: RT17 stays open; breaks on another Python.
- Rejected because: the review marks it a Suggest and the task says the test must not poll it.

### Alternative B: set an event in a stub on the worker path

- Summary: patch `_handle` or `_recheck` to set an event.
- Pros: no lock subclass. Cons: both run after the lock is taken, so they say the signal was handled, not that it waits; the test's point is that the signal is queued behind the subscribe's lock.
- Rejected because: it cannot observe the wait.

### Alternative C: lock subclass with a contention event (selected)

- Rejected: none; it is selected above.

### Alternative D: widen the D6 line only to push and live, plus a pointer to D12

- Summary: say "see D12" without a list.
- Rejected because: RT16 asks the line itself to state the six items, and main's line did.

## Open Decisions for the User

- Assumption, no block: the D6 wording is mine and David may reword it; the parallel slices wp4-media-pipeline-r2 and wp4-moment-job-r1 may edit the same bullet, so the union review compares the landed text to D12 (carried follow-up in the review). Recommendation: write the full six-item scope now.
- Carried and unchanged, waiting for David: session end and block keep the socket open (carried RT16, RT26, RT40), "approve" means verification (RT17 of the carried review), and the root CLAUDE.md and AGENTS.md D6 text (RT19 of the carried review). The root `CLAUDE.md` and `AGENTS.md` D6 text is out of this slice's named files; this slice does not touch them.

## Potential Next Research

- Batched access read for the gap re-check - Reason: cost under the serial lock grows with sockets. Reference: `docs/DECISIONS.md:1210`, RT15, RT26.
- Bounded hub queue and subscribe read outside the serial lock - Reason: carried RT6. Reference: review follow-up list.
- Hosted VERIFY of the listener across scale-out - Reason: item 16, needs the dev environment. Reference: `docs/DECISIONS.md` W14e item 16.
- A mixed-outcome gap test (one re-check raises, others keep follows) and a raising `session_pact` test - Reason: RT9, RT10, confidence 60. Reference: `test_live_hub.py` gap tests.
