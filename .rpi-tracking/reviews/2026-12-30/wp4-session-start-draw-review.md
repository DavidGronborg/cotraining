<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: review:wp4-session-start-draw -->
# Review: wp4-session-start-draw (pure moment draw at Start, stored server-side)

**Related plan:** .rpi-tracking/plans/2026-12-30/wp4-session-start-draw-plan.md
**Changes log:** .rpi-tracking/changes/2026-12-30/wp4-session-start-draw-changes.md
**Research:** .rpi-tracking/research/2026-12-30/wp4-session-start-draw-research.md
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 plus the staged slice (worktree C:/dev/af-wt/wp4-session-start-draw, branch run/wp4-session-start-draw, repository cotraining)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

This is an external repository, so the rules come from the worktree's CLAUDE.md, AGENTS.md and services/api/AGENTS.md, and verification is `node scripts/check.mjs` as CLAUDE.md gives it. The rpi skills and SKILLS.lock.json were read in the platform repository. rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547 both match the lock.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT3):** StartBody.planned_minutes is a lax pydantic int, so the string "30" or the float 30.0 is coerced, not refused — services/api/cotraining/http/checkin.py:67 — Confidence: 80/100
  - Why: zero-context reviewer, fact-checked. Every request body in cotraining/http uses `extra="forbid"` with lax types (auth.py:53-54, planning.py:63), so this follows the repository's convention. The domain range check still refuses any value out of range, so no 500 is reachable (changes log Phase 4, 10**12 answers 409).
  - Recommended action: optional. StrictInt plus a test, or leave it to match the other bodies.
- **F-m2 (RT6):** Nothing tests that session_min_minutes itself is accepted. Only the upper bound is tested as accepted — services/api/tests/app/test_snap_moment_draw.py:133 — Confidence: 90/100
  - Why: test lens, verified. `_planned` returns the longest session (:49-51), and the parametrised refusal probes min-1 and max+1 only. A change to an exclusive lower bound would pass.
  - Recommended action: add one case that starts with `session_min_minutes` and asserts the draw.
- **F-m3 (RT7):** The rollback test would also pass if the insert moved after update_session_progress — services/api/tests/app/test_snap_moment_draw.py:243 — Confidence: 85/100
  - Why: test lens, verified. The injected failure is in `update_session_progress`, so if the insert came after it, no row would ever be written and `rows == {}` would still hold.
  - Recommended action: assert that the insert ran (a spy on `insert_moments`) before the failure.
- **F-m4 (RT8):** The no-instant-in-logs test has no negative control — services/api/tests/http/test_start_draw_routes.py:161 — Confidence: 80/100
  - Why: test lens, verified. The Start path logs nothing, so the test could pass with nothing to check. The schema enumeration test has a recorded negative control (changes log Phase 5). This one does not.
  - Recommended action: run a negative control once that logs a drawn instant, and record it in the changes log.
Every Minor finding is a test or input-hardening improvement, and none blocks the slice. The NOTE rows are under Review team.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, so this check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test, score 0, pinned always (ran; team.lensFiles was empty because the test lens globs matched no path in this external repository, so the member reviewed the test files from team.files); security dropped, no critical path. I covered the security points myself: there is no secret, token or personal data in the diff, the fixtures use synthetic UUIDs and names, and there is no shell string or injection path. The SQL is parameterised with bindparam, and the migration's f-string interpolates only the literal TABLES tuple.
Findings log: written

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/checkin/commands.py:388 | The session_started event mode is camera for a drawn Start, which tells a reader which sessions drew moments but not when or how many
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0015_snap_moments.py:76 | down_revision 0010 and a possible duplicate planned_minutes column need re-pointing or dropping at landing, recorded as W12a decision 10
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/checkin.py:67 | StartBody.planned_minutes is a lax int that coerces a numeric string or float; it matches every other body in the http layer
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:378 | A re-proof of a camera session relabels it manual and keeps its scheduled moments, so the later moment job must skip them; decision 6 names W13
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:75 | The data export carries neither planned_minutes nor moments yet; named as a wp9 follow-up in the plan and the decisions
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_snap_moment_draw.py:133 | No test accepts session_min_minutes itself, so an exclusive lower bound would pass every test
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_snap_moment_draw.py:243 | The rollback test also passes if the insert moved after update_session_progress; assert that the insert ran before the failure
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/http/test_start_draw_routes.py:161 | The no-instant-in-logs test has no negative control, and the Start path logs nothing, so it may check nothing
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_snap_moments_store.py:96 | Atomicity of the moments with the session write is shown on the fakes only, not as a SqlUnitOfWork rollback after the insert
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/http/checkin.py:99 | An empty JSON object on Start is now 422; the mobile client sends no body at all, so no caller is affected
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/commands.py:378 | check_in_mode camera in the session view lets the client infer that moments exist, never their count or times, as intended
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0015_snap_moments.py:136 | The downgrade relabels camera sessions manual and drops the moments, which is destructive once real sessions exist; written recovery path present
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/model.py:133 | snap_moments is mapped with codes only and planned_minutes is not mapped, consistent with integer columns; the erasure coverage test passes
- RT14 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0015_snap_moments.py:146 | necessity: planned_minutes is stored but not read back in this slice; dismissed because the SPEC data model and AC-4.5 require the column
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:386 | A camera session has snap_count 0 and no capture path yet, so it ends as a manual submit; no consumer branches on mode
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/planning.py:162 | Plan replacement deletes sessions only in a planning week, and a Start needs a locked week, so the snap_moments foreign key is never hit

Fact-checks. RT1 to RT16 were each read against their cited line. No member raised a BLOCK. RT10: `apps/mobile/lib/api/http.ts:77,85` sends no body when the body is undefined, and `startSession` passes undefined (`apps/mobile/lib/api/checkin.ts:29`). RT14 is dismissed because SPEC.md:299 lists `planned_minutes` among the planned_sessions changes, and AC-4.5 says the Start request carries it. RT15: no reader of `check_in_mode` or of the event mode branches on `manual` in services/api/cotraining or apps. RT16: `delete_sessions` runs only after the `WeekStatus.PLANNING` check (`app/planning/commands.py:332-342`), and a Start reads sessions only of a locked week (`planning.py` `_OPEN_SESSIONS`).

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. These are recorded, not filed as findings. Anything below 50 is left out.

- The mode `camera` on a re-proof — services/api/cotraining/app/checkin/commands.py:378 — Confidence: 60/100 — W13's wp5-verify-reproof may want a re-proof of a drawn session to stay camera. The slice takes the recommended option and marks it VERIFY.

## Documented Deviations (not findings)

- `app/events.py` `_HandlerView.snap_moments` was added. Without it, the handler's view of the unit raises AttributeError. The plan's file list missed the file. (Changes log, Additional or Deviating Changes; Step 2.6 added.)
- `tests/db/test_checkin_migration.py` now probes `'video'` instead of `'camera'` as the refused mode, because 0015 accepts camera by design. (Step 5.5 added.)
- The store uses executemany instead of one multi-row VALUES statement. The rows and privileges are the same.
- The in-memory `update_session_progress` copies `planned_minutes`, mirroring the SQL update.
- `CheckInWorld.uow()` passes the shared moment store.
- The constraints are named (`ck_snap_moments_*`, `uq_snap_moments_session_seq`).

## Outstanding (not findings)

- D8 reading, pending human verification. A body-less Start is the manual path with no moments, and `camera` is the drawn mode. David reads docs/DECISIONS.md W12a items 2, 3 and 6 against cotraining-D8.
- The W12a DECISIONS follow-up list (item 11) is complete, pending human verification.
- Landing: re-point `down_revision` to the slice that lands before it among 0011 to 0014, keep HEAD_REVISION at the highest, regenerate the contracts if a sibling changed the schema, and drop a duplicate `planned_minutes` ADD COLUMN if one appears (W12a decision 10).

## Validation Re-run (if performed)

- `node scripts/check.mjs` (worktree, slice staged) — pass: "check: all 18 steps ok (--fast)", exit 0. The default is --fast (scripts/check.mjs:4).
- `uv run --frozen pytest tests/app/test_snap_moment_draw.py tests/http/test_start_draw_routes.py tests/test_system_random.py tests/db/test_snap_moments_migration.py tests/db/test_snap_moments_store.py tests/db/test_grants.py tests/db/test_erasure_coverage.py tests/app/test_checkin_commands.py tests/http/test_checkin_routes.py tests/db/test_checkin_events.py tests/db/test_checkin_migration.py tests/test_composition.py` — pass: 120 passed, none skipped.
- `uv run --frozen pytest tests/db/test_snap_moments_migration.py tests/db/test_snap_moments_store.py tests/db/test_migration_admin.py -rs` — pass: 24 passed, none skipped (compose Postgres was up). No XX000 or lock error.
- `git status --short -- apps scripts/spikes infra package-lock.json` — empty. The bounds held.

The five checks:

1. Plan coverage: every plan step is `[x]` in the changes log's Plan step status, plus two added steps, and each maps to a file in the changes log. Step 4.2 is marked not needed and `fields.py` is untouched, as the plan allowed.
2. Research fidelity: the research commit equals the review base (ea24027), so citations have not drifted. I spot-checked commands.py (the draw sits between `_refuse_if` and `update_session_progress`, as research Open Decision 8 says), 0015 against the 0006 pattern (literal grants and a guarded schema grant on its own line), the SecretInstant reveal at the bind site only (snap_moments.py), and the grants matrix against ARCHITECTURE:226 (ct_api INSERT only, ct_jobs SELECT, ct_readonly every column but fire_at). All follow the selected approach.
3. Conventions: frozen-history literals, HEAD_REVISION used, no settings literal (the scan is clean), contracts regenerated, docs shipped (DECISIONS W12a, services/api/AGENTS.md). ruff and mypy pass inside check.mjs.
4. Validation: check.mjs exit 0, re-run here. The changes log records negative controls for the schema enumeration, the CSPRNG wiring and the fire_at grant.
5. Scope: no scheduler, push, capture or channel. apps/, scripts/spikes/ and infra/ are untouched, and no dependency was added. The two out-of-list files are documented deviations.

## Follow-Up Work

### Deferred from scope (planned)

- Scheduler port and adapters, the moment job, push at a moment, capture, realtime, the consent acknowledgement, refusing a second live session, and moments and planned_minutes in the export — Source: plan Out of Scope; W12a decision 11.

### Discovered during review (new)

- Test hardening, F-m2 to F-m4 (lower-bound acceptance, a rollback spy, a log negative control) — Reason: test lens, Severity: Minor.
- When the moment job lands, it must skip moments of a session relabelled manual by a re-proof (RT4) — Reason: zero-context reviewer, Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
