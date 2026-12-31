<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-moment-job-r2 | agent: plan:wp4-moment-job-r2 -->
# Implementation Plan: wp4-moment-job-r2 (integration round 2 of the moment job, E4-5; W15j)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-r2-research.md`
**Date:** 2026-12-31
**Task kind:** change - integration re-review round of an unlanded slice; STAGE-INPUT `taskKind` is `change`
Recurrence verdict: DOWN - integration rounds that silently drop a rule main added go down, because both camera-Start test helpers now pass consent like main's own tests, and the plan reruns the whole `check.mjs` chain on the merged tree before review

Skill texts loaded: rpi-plan 1.1.0 | 9902e1db174e and rpi-conventions 1.1.13 | 67c025802547, both read in the platform checkout; both equal `SKILLS.lock.json`. No Agent tool is held here; the planning was done in this context. Repository rules: `C:/dev/af-wt/wp4-moment-job-r2/CLAUDE.md` (verification `node scripts/check.mjs`).

## Overview

Keep round 1's staged, hand-resolved tree; fix the one break the integration caused (two test camera Starts without consent), fix three of round 1's cheap Minors (RT36, RT28, RT31/RT32), note RT29, and record round 2 in one DECISIONS line.

## Objectives

### User Requirements

- "Check these resolutions first, and that the Start route's consent_version change on main does not break the moment draw at Start." — Source: STAGE-INPUT task. Done by research (Codebase 1-7); the break is test-only.
- "Round 1's review is carried at .rpi-tracking/reviews/2026-12-31/wp4-moment-job-r1-review-carried.md; fix its Minors if cheap." — Source: STAGE-INPUT task.
- "Record round 2 in one line in the slice's DECISIONS section." — Source: STAGE-INPUT task.
- "node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT Verification.
- Bounds: "no real users; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote. Do not edit apps/. No new dependency. No migration." — Source: STAGE-INPUT task.

### Derived Objectives

- Camera Starts in the moment tests pass `consent_version` and `consent_locale` together — Derived from: research §Premise, Codebase 6-7, Conventions Observed.
- The tick's any-due read ignores moments of an ended session; the pass's due read keeps them — Derived from: research §Implementation impact (RT36), carried review F-m4.
- The two untested failure-guard branches each get a test — Derived from: carried review F-m3 (RT31, RT32).

## Root Cause and Fix

N/A - change: an integration round. The one break (camera Start without consent in two tests) has a known cause, main's W15a consent rule at `services/api/cotraining/app/checkin/commands.py:421-423`, and is fixed in Phase 1.

## Context

### Files this plan touches

- `services/api/tests/app/test_moment_service.py` — modify: consent on the Start at :181; two new guard tests (RT31, RT32)
- `services/api/tests/db/test_moment_job_store.py` — modify: consent on the Start at :54; one new any-due case (RT36)
- `services/api/cotraining/adapters/db/moment_jobs.py` — modify: `_ANY` gets `AND s.ended_at IS NULL` (:47-49); `_FROM_DUE` and `_DUE` unchanged
- `services/api/cotraining/jobs/moment.py` — modify: the stale `except` comment at :51 only
- `docs/DECISIONS.md` — modify: one round-2 line under "### Rework round 1 (W15f, wp4-moment-job-r1)" in "## W15b decisions (slice wp4-moment-job, 2026-12-31)" (:1196-1219)
- `services/api/cotraining/app/checkin/commands.py` — read-only reference (:365, :421-441)
- `services/api/tests/app/test_checkin_commands.py` — read-only reference (:108, the consent pattern)
- `services/api/cotraining/app/moment/service.py` — read-only reference (:212-237, :216, :467)
- `services/api/cotraining/app/moment/wake.py` — read-only reference (:49, the `any_due` caller)
- `services/api/AGENTS.md`, `services/api/tests/test_composition.py`, `services/api/tests/test_settings.py`, `scripts/secret-scan.mjs` — read-only: resolutions verified by research (Codebase 2-5); not edited

### Standards to follow

- `C:/dev/af-wt/wp4-moment-job-r2/CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` — commands, layering, the `ct_jobs` read rule
- Synthetic data only in tests (`"s1-1"`, `"da"` as consent tokens, as `test_checkin_commands.py:108`)
- DECISIONS rework-round form: `docs/DECISIONS.md:1215-1219`

### External dependencies

- None new. Postgres for `tests/db` comes from `check.mjs`'s own setup.

## Adjacent Code

- `services/api/cotraining/adapters/db/moment_jobs.py:43` `_DUE` selects `s.ended_at` and feeds the pass, which skips an ended session on purpose (`test_an_ended_session_gets_no_push_and_no_event`, `test_an_ended_session_is_skipped_by_the_command`): it does not change.
- `services/api/cotraining/app/moment/service.py:467` the relay's `due_moments` read: unchanged; only tested (RT31).
- `services/api/cotraining/app/moment/service.py:216` `closes = min(window_ends_at, deadline)`: unchanged (RT29 noted, see Open Decisions).
- `services/api/tests/app/test_moment_service.py:942` (RT13 test) uses a fake store, so the SQL change in `_ANY` does not alter it.

## Simplest Version Considered

The smallest change is the two consent arguments, which make `check.mjs` green again. This plan adds RT36 (one SQL term plus one db case), the RT28 comment and the RT31/RT32 tests, because the task asks for cheap Minors and each is a few lines with a cited location. RT29 and the RT28 exit-code change are left out: they alter runtime behaviour beyond a Minor's cost.

## Implementation Checklist

### [ ] Phase 1: Integration fix (consent on camera Starts)

<!-- parallelizable: true -->

- [ ] Step 1.1: In `services/api/tests/app/test_moment_service.py:181` change `await world.checkin.start(pair.a, session.id, planned)` to pass `consent_version="s1-1", consent_locale="da"` (keyword arguments, as `tests/app/test_checkin_commands.py:108`).
  - Why: research §Premise, Codebase 7; main's `consent_required` rule (`commands.py:365`, :421-423)
  - Success: no `PlanningConflict: consent_required` setup ERROR in the moment-service tests
  - Validation: `cd services/api && uv run pytest tests/app/test_moment_service.py -q`
- [ ] Step 1.2: In `services/api/tests/db/test_moment_job_store.py:54` change `await rig.checkin.start(a, session.id, PLANNED)` the same way.
  - Why: research Codebase 7
  - Success: the db moment-store tests start sessions without `consent_required`
  - Validation: `node scripts/check.mjs` (tests/db need its database)

### [ ] Phase 2: Cheap Minors

<!-- parallelizable: false -->

- [ ] Step 2.1 (RT36 / F-m4): In `services/api/cotraining/adapters/db/moment_jobs.py`, change `_ANY` to `text(f"SELECT EXISTS (SELECT 1 {_FROM_DUE} AND s.ended_at IS NULL)")`, keeping its bindparams and `noqa`. Leave `_FROM_DUE` and `_DUE` as they are. Update the module docstring line at :15 if it describes what `any_due` counts.
  - Why: research §Implementation impact RT36; carried review F-m4
  - Success: `any_due` is False for a window that holds only an ended session's moment; `due_moments` still returns it
  - Validation: Step 2.2's test
- [ ] Step 2.2: Add `test_an_ended_session_moment_does_not_ring_the_tick` to `services/api/tests/db/test_moment_job_store.py` after `test_an_ended_session_is_skipped_by_the_command`: `_started(rig)`, End the session as that test does, then assert `SqlMomentJobStore(rig.jobs).any_due(start, end)` is False and `due_moments(start, end)` is non-empty over the same window.
  - Why: carried review F-m4 ("add a case to tests/db")
  - Success: the test passes with Step 2.1 and fails (any_due True) without it
  - Validation: `node scripts/check.mjs`
- [ ] Step 2.3 (RT28 / F-m1): In `services/api/cotraining/jobs/moment.py:51` replace the comment `# the read failed: named by class; the next doorbell retries` with one saying `run_once` catches read failures itself, so this branch is a last-resort guard for an unexpected raise, named by class. Exit code stays 1 there and 0 otherwise.
  - Why: research §Open Decisions RT28 (comment only)
  - Success: comment is accurate; no behaviour change; ruff passes
  - Validation: `cd services/api && uv run ruff check . && uv run ruff format --check`
- [ ] Step 2.4 (RT31 / F-m3): Add a test to `services/api/tests/app/test_moment_service.py` beside `test_a_failed_relay_is_named_by_class_only` (:717), using the same rig and fakes, with a store whose final (relay) `due_moments` read raises `ConnectionError`: assert the pass completes, relays 0, and the log names `ConnectionError` by class only (no `synthetic` text in logs).
  - Why: carried review RT31 (`service.py:467`)
  - Success: test passes; guards the relay-read `except`
  - Validation: `cd services/api && uv run pytest tests/app/test_moment_service.py -q`
- [ ] Step 2.5 (RT32 / F-m3): Add one test parametrised over the two `give_up` sites (foreground ack, window close) beside `test_a_failed_drain_after_the_trigger_still_writes_the_missed_record` (:920), with an outbox fake whose `give_up` raises `ConnectionError`: assert the outcome matches the non-failing case, the log line `moment: outbox call failed ConnectionError` appears, and no synthetic text is logged.
  - Why: carried review RT32 (`service.py:212`, :230-237)
  - Success: both parameters pass
  - Validation: `cd services/api && uv run pytest tests/app/test_moment_service.py -q`

### [ ] Phase 3: Record the round

<!-- parallelizable: false -->

- [ ] Step 3.1: Add under "### Rework round 1 (W15f, wp4-moment-job-r1)" in `docs/DECISIONS.md` (W15b section, :1196-1219) a heading "### Integration round 2 (W15j, wp4-moment-job-r2)" and one line: rebased onto main 9d8cb16 after wp1-signin-live (511252c) and wp4-mobile-start-live (0c4407e); conflicts in DECISIONS, services/api AGENTS.md, test_composition, test_settings (119) and secret-scan resolved by keeping both sides; the moment tests' camera Starts now pass consent (W15a); RT36 fixed (tick any-due ignores ended sessions), RT28 comment corrected, RT31/RT32 tested; RT29 left: `expires_at` already stops a send after the window.
  - Why: user requirement "Record round 2 in one line"
  - Success: one new line under the slice's section; no other section touched
  - Validation: `grep -n "wp4-moment-job-r2" docs/DECISIONS.md`

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Run project-wide validation with the slice staged
  - Commands: `node scripts/check.mjs` (from the worktree root). If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun, up to 12 times, and note each retry in the changes log.
- [ ] Step 4.2: Fix minor issues inline (ruff, formatting, mypy)
- [ ] Step 4.3: For anything beyond minor (a resolution found wrong, a non-flaky db failure, a settings count other than 119 because a sibling landed): stop, document, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole chain is green — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification
- No consent setup error in the moment tests — Command: `cd services/api && uv run pytest tests/app/test_moment_service.py -q` — Traces to: research §Premise
- Settings count still 119 — Command: `cd services/api && uv run pytest tests/test_settings.py -q` — Traces to: task (test_settings resolution)
- No conflict marker in the tree — Command: `git -C C:/dev/af-wt/wp4-moment-job-r2 grep -nE "^(<<<<<<<|=======|>>>>>>>)" -- . ":!**/node_modules/**"` prints nothing — Traces to: task (check the resolutions)
- One `ACCESS_TOKEN_ENV` allowlist entry — Command: `grep -c "ACCESS_TOKEN_ENV" scripts/secret-scan.mjs` matches research Codebase 5 — Traces to: task
- No edit under `apps/`, no migration — Command: `git -C C:/dev/af-wt/wp4-moment-job-r2 diff --cached --stat -- apps services/api/migrations` shows nothing new against round 1's staged set — Traces to: bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The DECISIONS line reads as one round-2 record under the slice's own section — How to verify: read `docs/DECISIONS.md` around the W15b section — Traces to: user requirement

## Testing

Characterisation first: round 1's moment tests are the characterisation of the reviewed behaviour; Phase 1 only adds consent so they run again unchanged. New tests: Step 2.2 (db, any-due and due on an ended session), Steps 2.4 and 2.5 (guard branches). Negative control for RT36: temporarily remove the `AND s.ended_at IS NULL` term by hand, run Step 2.2's test and see it fail, then re-add the term by hand and see it pass (no stash or checkout: the file is staged, not committed). Suites: the full `node scripts/check.mjs`.

Why it was not caught: N/A - change; the consent break was caught by the integration run itself.

## Falsifiable Verification

- The moment tests run with main's consent rule. Fails when: `pytest tests/app/test_moment_service.py` shows `PlanningConflict: consent_required`.
- The tick no longer rings for an ended session's moment. Fails when: the new db test sees `any_due` True after the End.
- The pass still skips (not loses) an ended session's moment. Fails when: `test_an_ended_session_gets_no_push_and_no_event` or `test_an_ended_session_is_skipped_by_the_command` fails, or the new test's `due_moments` is empty.
- The relay-read and give_up guards hold. Fails when: Steps 2.4/2.5 tests raise instead of logging `ConnectionError` by class.
- The merged tree is green. Fails when: `node scripts/check.mjs` exits non-zero after the allowed retries.

## Bug Class and Guard

N/A - change: an integration round; no defect class is fixed.

## Risks

- A sibling (media-pipeline-r2, live-channel-r2) lands first and moves the settings count — Mitigation: this slice keeps 119 against 9d8cb16; whichever lands later re-counts (task Parallel note).
- tests/db flake under parallel load (XX000 on `ct_owner`, deadlock) — Mitigation: up to 12 reruns, each noted.
- The `_ANY` change hides a moment that the tick should ring for — Mitigation: only ended sessions are excluded, and the pass never fires them (`_DUE` skip path); Step 2.2 asserts `due_moments` still returns it.
- Step 2.4/2.5 fakes do not exist in the needed shape — Mitigation: build them from the fakes at :717 and :920; if that needs more than a small subclass, skip the step and note it as left in DECISIONS.

## Open Decisions (resolve before implementing)

- RT28 exit code when every read fails — Recommended: comment only (decided unattended, research §Open Decisions). Impact if deferred: none; changing it alters the job's retry behaviour, which is David's call.
- RT29 give-up at window end instead of pass deadline — Recommended: leave and note in DECISIONS (decided unattended). Impact if deferred: a retryable first send in a late-admitted moment may be given up a little early; the payload's `expires_at` bounds the effect.

## Out of Scope

- `apps/` — Reason: bound in the task.
- Migrations, new dependencies, infra changes — Reason: bound in the task; not needed.
- RT15 (JSONB round trip of `expires_at`) and RT18 (log once when the relay is off) — Reason: round 1 follow-up notes, not Minors.
- Hosted relay and linger handoff (S-2 step 5b) — Reason: UNVERIFIED, David's.
- Re-counting settings for sibling slices — Reason: whichever lands later does it.
- Commit, rebase, merge, seal — Reason: the main session owns them.
