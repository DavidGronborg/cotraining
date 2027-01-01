<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-live-channel-r3 | agent: plan:wp4-live-channel-r3 -->
# Implementation Plan: wp4-live-channel-r3 (integration round 3 of the live channel, no-code re-review)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-r3-research.md`
**Date:** 2026-12-31
**Task kind:** change - STAGE-INPUT `taskKind`; a no-code integration round that adds a DECISIONS record and fixes two carried Minors
Recurrence verdict: DOWN - the class "slice records that misstate which round did what" goes down because item 17 is corrected against the review evidence and round 3 gets its own numbered record, so each round's work is written once, in its own item

Ran unattended in `/wf-wave` (run wf-wave-wp4-live-channel-r3). No Agent tool: the planning ran in this agent's context. The worktree is a worktree of C:/dev/cotraining and has a CLAUDE.md; its build, test and lint command is `node scripts/check.mjs` (CLAUDE.md "Commands" and the task). Skill headers loaded: rpi-plan v1.1.0 `9902e1db174e`, rpi-conventions v1.1.13 `67c025802547`, both equal to `SKILLS.lock.json`.

## Overview

Keep round 2's staged live-channel tree byte for byte, correct DECISIONS item 17 (F-m1), restore main's one-line allowlist map in the scan test (F-m2), record round 3 as one new line in the W14e DECISIONS section, and prove the staged slice green with `node scripts/check.mjs --full` (falling back to the default `--fast` only if the script refuses).

## Objectives

### User Requirements

- Check the four resolutions: docs/DECISIONS.md keeps both sections; services/api/AGENTS.md takes main's intro and appends round 2's `/v1/live` sentence; app/ports.py imports the union (Callable, Mapping, Sequence, dataclass, field); tests/test_settings.py counts 126 with its comment over two lines — Source: task.
- Run the full check including tests/db if the script allows — Source: task ("run the full check including tests/db if the script allows").
- Fix round 2's Minors only if cheap — Source: task; research §Open Decisions (F-m1 "Do it", F-m2 optional).
- Check that the live channel and the moment job do not collide (pg_notify channels, the outbox, the tick) — Source: task.
- Record round 3 in one line in the slice's DECISIONS section — Source: task.
- Bounds: no edit to apps/, infra/ or scripts/spikes/; no new dependency; no migration; synthetic data; no deploy, az, gh, eas or git remote call — Source: task.
- `node scripts/check.mjs` exits 0 with the slice staged; on a tests/db XX000 on ct_owner, a deadlock or a jest timeout under load, wait and rerun up to 12 times, noting each retry — Source: task.

### Derived Objectives

- Round 2's reviewed code lines stay byte for byte: no edit to any `services/api/` or `packages/` file — Derived from: research §Selected Approach rationale.
- Re-confirm the collision answer in the changes log with the commands research ran, so the review stage cites fresh output — Derived from: research §Evidence (signals.py:35, :59-66; moment/service.py; listen.py; entrypoints.py).

## Root Cause and Fix

N/A - change: an integration round, not a defect fix. The seal refused a hand-resolved rebase by design; the remedy is a fresh review, not a code fix.

## Context

### Files this plan touches

- `docs/DECISIONS.md` — modify: item 17 reworded (F-m1), item 18 extended with the moved allowlist clause, new item 19 (round 3)
- `scripts/secret-scan.test.mjs` — modify: restore main's one-line `used` map at the staged lines 192-194 (F-m2)
- `services/api/AGENTS.md` — read-only reference: resolution (2), line 5
- `services/api/cotraining/app/ports.py` — read-only reference: resolution (3), lines 11-15
- `services/api/tests/test_settings.py` — read-only reference: resolution (4), the 126 count
- `services/api/cotraining/app/live/signals.py` — read-only reference: `LIVE_CHANNEL` (:35), `MAPPED_TYPES` (:59-66)
- `services/api/cotraining/app/moment/service.py`, `app/moment/wake.py` — read-only reference: outbox and tick use
- `services/api/cotraining/adapters/db/listen.py`, `app/events.py`, `entrypoints.py` — read-only reference: the listener, the notify refusal (events.py:141-143), the roles
- `scripts/check.mjs` — read-only reference: `--full` behaviour (lines 11-15)
- `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-r2-review-carried.md` — read-only reference: F-m1, F-m2

### Standards to follow

- `CLAUDE.md` (worktree) "Commands" and "Rules" — the check command, synthetic data, no secrets.
- `AGENTS.md` and `services/api/AGENTS.md` — read before the step that cites them; no edit planned.
- docs/DECISIONS.md W14e section — numbered items, one bolded round label per item (items 17, 18).

### External dependencies

- Docker with Compose (for `--full`: the compose postgres on 127.0.0.1:4711, project `cotraining`) — local only.
- uv, Node 22.13+, the Bicep CLI — already installed; `node scripts/check.mjs` exited 0 on this tree (research §Evidence).

## Adjacent Code

- `docs/DECISIONS.md` W15b section (from line 1196, "Rework round 1" and "Integration round 2" sub-sections at :1215, :1221) — main's moment-job record beside this slice's section; unchanged, it is the other side of resolution (1).
- `scripts/secret-scan.mjs:59-93` (the allowlist) — read by the negative control the F-m2 step simplifies; unchanged. Every value entry starts unquoted (review F-m2), which is why the `quoted` branch is dead.
- `scripts/secret-scan.test.mjs:124-138` (the staged `ACCESS_TOKEN_ENV` test) — round 2's reviewed test in the same file; unchanged.

## Simplest Version Considered

The smallest change is the one round 3 line in DECISIONS and the check. This plan adds the two Minor fixes because both are a few lines in files the slice already changes, the review recommended each, and the task asks for them when cheap. It does not add any code change to the live channel.

## Implementation Checklist

### [ ] Phase 1: DECISIONS record (F-m1 and round 3)

<!-- parallelizable: true -->

- [ ] Step 1.1: Reword item 17 in `docs/DECISIONS.md` (the W14e section, the line starting `17. **Round 1**`) so it keeps only round 1's own work: the fail-closed gap re-check before `resync`, its tests (a block and an erasure lost in a gap, a gap whose re-check raises, with a negative control), the confirmed in-wave fixes RT1, RT2, RT8, RT9, RT10, RT12, RT13, RT20, RT23, RT24, and "tests in `services/api/tests/app/test_live_hub.py` for the subscribe and access-signal interleaving and the listener restart (F-m1, F-m2)". Remove the clauses "the services/api AGENTS.md D6 line states D12's full scope" and the allowlist-drop clause from item 17.
  - Why: review F-m1 (RT5), research §Open Decisions ("Do it").
  - Success: item 17 names no D6-line or allowlist work and names `test_live_hub.py`, not `secret-scan.test.mjs`, as the home of the interleaving and restart tests.
  - Validation: `grep "^17\. \*\*Round 1" docs/DECISIONS.md | grep -c "secret-scan.test.mjs"` gives 0, and the same line piped to `grep -c "test_live_hub.py"` gives 1.
- [ ] Step 1.2: In item 18 (`18. **Round 2**`), after "rebased onto main 9d8cb16;", add the moved clause: "the round-1 allowlist entry for the quoted variable name was dropped, keeping wp1-signin-live's narrower entry for the whole `ACCESS_TOKEN_ENV = "..."` line;". Leave the rest of item 18 as is (it already states the D6 line and the scan test's allowed arm).
  - Why: review F-m1 recommended action ("Move the D6 and allowlist clauses to item 18 or drop them there"); the D6 clause is already in item 18.
  - Success: item 18 records the allowlist drop once; no other item does.
  - Validation: `grep -c "narrower entry" docs/DECISIONS.md` gives 1.
- [ ] Step 1.3: Add item 19 directly after item 18 in the W14e section, one line: `19. **Round 3** (W15k, wp4-live-channel-r3): no-code integration round; round 2's commit rebased onto main ac2c9df (wp4-moment-job landed) and staged whole; resolutions kept: both DECISIONS sections, main's AGENTS.md intro plus the /v1/live sentence, the ports.py import union, the settings count 126; the live channel and the moment job share no pg_notify channel (only ct_live, no moment type mapped), no outbox use and no tick role; F-m1 and F-m2 fixed.` Adjust the last clause if a Minor was not fixed.
  - Why: user requirement (record round 3 in one line); research §Selected Approach; research §Evidence (signals.py:35, :59-66; moment/service.py:57, :231-237; wake.py; entrypoints.py:17-21).
  - Success: one line `19. **Round 3**` exists, inside the W14e section, before `## David's decisions`.
  - Validation: `grep -n "^19\. \*\*Round 3" docs/DECISIONS.md` gives one line whose number is between the `## W14e decisions` line and the `## David's decisions` line.

### [ ] Phase 2: Scan test helper (F-m2)

<!-- parallelizable: true -->

- [ ] Step 2.1: In `scripts/secret-scan.test.mjs`, in the test "on its own repository a stale allowlist entry fails the scan end to end" (staged lines 191-194), delete the comment line "An entry that carries its own quotes is written as is." and the `const quoted = ...` line, and replace the `used` line with main's: ``const used = ALLOWLIST.filter((e) => e.kind === 'value').map((e) => `password = "${e.match}"`);``
  - Why: review F-m2 (RT10) recommended action "Restore main's one-line map"; research §Open Decisions (optional, cheap).
  - Success: `git diff HEAD -- scripts/secret-scan.test.mjs` shows only the added `ACCESS_TOKEN_ENV` test (one hunk); the negative-control test equals main's.
  - Validation: `node --test scripts/secret-scan.test.mjs` passes every test (13 of 13 at round 2).

### [ ] Phase 3: Resolution and collision re-confirmation (read-only)

<!-- parallelizable: true -->

- [ ] Step 3.1: Re-confirm the four resolutions and record each command's output in the changes log: `grep -n "^## W15b decisions\|^## W14e decisions" docs/DECISIONS.md` (both present); `sed -n 5p services/api/AGENTS.md` (moment-job intro followed by the "Since W14e" `/v1/live` sentence); `sed -n 9,16p services/api/cotraining/app/ports.py` (Callable, Mapping, Sequence from collections.abc or typing, and `from dataclasses import dataclass, field`); `grep -n "126" services/api/tests/test_settings.py` (the count and its two-line comment 103 + 5 + 1 + 10 + 7).
  - Why: user requirement (check the four resolutions); research §Start Gates premise.
  - Success: each of the four shows the content the task names; any difference stops the round (plan wrong, hand back to Review).
  - Validation: the commands above.
- [ ] Step 3.2: Re-confirm the collision answer: `grep -rn "LIVE_CHANNEL *=\|pg_notify\|\.notify(" services/api/cotraining` (only `ct_live`, nothing under app/moment); `grep -rn "outbox" services/api/cotraining/app/live services/api/cotraining/adapters/db/listen.py` (no hit); `sed -n 17,21p services/api/cotraining/entrypoints.py` (live served by `api` only). Record the output in the changes log.
  - Why: user requirement (no collision on pg_notify channels, the outbox, the tick); research §Evidence.
  - Success: the output matches research §Evidence; a moment-side notify or a live-side outbox use stops the round.
  - Validation: the commands above.

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Stage the two edited files (`git -C C:/dev/af-wt/wp4-live-channel-r3 add docs/DECISIONS.md scripts/secret-scan.test.mjs`) so the check's staged-diff secret scan sees the slice as it will be committed; run `git -C C:/dev/af-wt/wp4-live-channel-r3 diff --cached --check` (prints nothing).
  - Why: user requirement ("with the slice staged").
  - Success: both files show `M ` in `git status --short`; `--check` is empty.
- [ ] Step 4.2: Run `node scripts/check.mjs --full` from the worktree root. If it refuses to start (compose project `cotraining` already running, Docker unavailable), record the refusal verbatim and run `node scripts/check.mjs` (`--fast`) instead. On a failure only in tests/db with XX000 on ct_owner or a deadlock, or a jest timeout under load, wait and rerun, up to 12 times, logging each retry with its failing test.
  - Why: user requirements (the full check if the script allows; the retry rule; the verification command).
  - Success: exit 0, with "check: all ... steps ok" in the output; the changes log names the mode run, the step count, the pytest pass count and every retry.
- [ ] Step 4.3: Fix minor issues inline (a DECISIONS wording slip, formatting); no edit outside the two files of Phases 1 and 2.
- [ ] Step 4.4: For anything beyond minor (any failure in services/api code, a resolution that does not hold): stop, document it in the changes log, and hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The staged slice is green — Command: `node scripts/check.mjs --full` (or `node scripts/check.mjs` when `--full` refuses) — Traces to: user requirement (verification).
- The scan tests pass after F-m2 — Command: `node --test scripts/secret-scan.test.mjs` — Traces to: review F-m2.
- Round 3 is recorded once — Command: `grep -c "^19\. \*\*Round 3" docs/DECISIONS.md` gives 1 — Traces to: user requirement (round 3 line).
- No live-channel code changed in round 3 — Command: `git -C C:/dev/af-wt/wp4-live-channel-r3 diff --name-only` before Step 4.1 lists only `docs/DECISIONS.md` and `scripts/secret-scan.test.mjs` — Traces to: research §Selected Approach.
- No forbidden path touched — Command: `git -C C:/dev/af-wt/wp4-live-channel-r3 diff --cached --name-only HEAD -- apps infra scripts/spikes` is empty — Traces to: task bounds.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Item 17 and item 18 now credit each round with its own work — How to verify: read W14e items 17-19 against review F-m1 and changes logs r1 and r2 — Traces to: review F-m1.
- The collision answer holds for the hosted single-database setup — How to verify: the review lead reads signals.py `MAPPED_TYPES` and moment/service.py and confirms no shared resource — Traces to: user requirement (collision).

## Testing

No behaviour changes, so no characterisation test is added: round 2's suite is the characterisation (2955 pytest passes, 130 jest suites at research time). The F-m2 edit is a test change; `node --test scripts/secret-scan.test.mjs` proves it, and the negative control in that test (dropping one entry fails the scan with `stale`) still runs on every value entry, now without the dead branch. `--full` adds tests/db (`tests/db/test_live_notify.py`) against the compose postgres with `COTRAINING_REQUIRE_DB=1`, so the database tests fail rather than skip.

Why it was not caught: N/A - change, not a defect fix.

## Falsifiable Verification

- The staged tree passes the repository's one verification entry point. Fails when: `node scripts/check.mjs` (either mode) exits non-zero after the allowed retries, or prints a failed step.
- The database tests ran, not skipped, when `--full` ran. Fails when: the `--full` output shows tests/db skipped, or `test_live_notify.py` absent from the pytest run.
- The scan's negative control still covers every value entry after F-m2. Fails when: `node --test scripts/secret-scan.test.mjs` reports a failing or skipped test.
- The moment job publishes nothing on the live channel. Fails when: the Step 3.2 grep shows `pg_notify` or `.notify(` under `app/moment`, or a moment event type in `MAPPED_TYPES`.
- Round 3 changes no reviewed code line. Fails when: `git diff --name-only` (worktree vs index, before Step 4.1) lists any path other than `docs/DECISIONS.md` and `scripts/secret-scan.test.mjs`.

## Bug Class and Guard

N/A - change: no defect class is fixed; the DECISIONS wording fix is a documentation Minor, not a recurring code defect.

## Risks

- `--full` cannot run (Docker down, compose project `cotraining` already up from another session) — Mitigation: record the refusal and run `--fast`, as the task allows ("if the script allows"); the review lead sees which mode ran.
- `--full` ends with `down -v` and removes the local compose volume — Mitigation: the volume is the run's own synthetic localhost database (CLAUDE.md "Commands"); no client or hosted resource is touched.
- tests/db flake (XX000 on ct_owner, deadlock) or jest timeout under load — Mitigation: the task's retry rule, up to 12 reruns, each logged.
- A DECISIONS edit touches round 2's reviewed lines — Mitigation: docs are left out of the seal's fingerprint (rpi-conventions "Merging a reviewed slice"); round 3 is reviewed again anyway.

## Open Decisions (resolve before implementing)

- Run `--full` or `--fast` — Recommended: `--full` first, as the task asks; `--fast` only on a refusal, recorded. Research chose not to run `--full`; this plan follows the task instead (a user requirement, not a contradiction of a cited finding). Impact if deferred: tests/db unproven on this tree.
- F-m2: restore main's line or reword the comment — Recommended: restore main's line (review's first option); it makes the file's diff against main the one reviewed test. Impact if deferred: a dead branch stays, harmless.
- Staging the two edits in Step 4.1 — Recommended: stage them (index only, no commit), because the verification is "with the slice staged" and the secret scan reads the staged diff. Assumption logged: staging is not a commit and the main session still owns the commit.

## Out of Scope

- Any change to live-channel or moment-job code — Reason: round 2's reviewed lines must arrive byte for byte; the check is green.
- A live frame announcing a moment fire (`snap_now`) — Reason: widens the closed `MAPPED_TYPES`; research §Potential Next Research.
- The hosted VERIFY items (ingress idle timeout, B1ms `max_connections`, scale-out, min-0 replica) — Reason: need the hosted environment and a deploy, which the task forbids.
- apps/, infra/, scripts/spikes/, new dependencies, migrations — Reason: task bounds.
