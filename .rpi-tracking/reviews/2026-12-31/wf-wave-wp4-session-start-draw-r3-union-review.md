<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-session-start-draw-r3 | agent: union-review:wp4-session-start-draw-r3 -->
# Review: union review of wave wf-wave-wp4-session-start-draw-r3 (slice wp4-session-start-draw-r3)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-session-start-draw-r3-plan.md` (in the slice worktree C:/dev/af-wt/wp4-session-start-draw-r3)
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-session-start-draw-r3-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-31/wp4-session-start-draw-r3-research.md` (slice worktree)
**Slice review:** `.rpi-tracking/reviews/2026-12-31/wp4-session-start-draw-r3-review.md` (slice worktree), Complete, 0 critical, 0 major, 2 minor
**Reviewed at commit:** 71619bb5fb671da35c34cd08c58e3f460a0e5015 with the slice staged (main of C:/dev/cotraining is still 71619bb, so the base has not moved)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so there is no pair of wave slices to integrate. The review covers the slice against main 71619bb, which is the base its research records, and against the one other cotraining slice in flight, wp9-export-chat-messages. That slice is not in this wave. The slice integrates cleanly with main. Wp7's `session_started` producer and the Start agree. The migration chain 0012, 0013, 0014, 0015 has one head. The grants, the unit of work, the ports, the fakes and the erasure map keep main's nudges and chat members next to `snap_moments`. One landing-order hazard with wp9-export-chat-messages is recorded below as a NOTE. It does not break this slice on main, but whichever of the two lands second must handle it.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None. The slice review's two documentation nits (its RT2 and RT3) stand in that log. They are not integration defects and are not repeated here.

## Review team

Posture: union
Lenses: none, the union review is one lead pass over the whole slice diff from 71619bb
Findings log: written

Scope. `slices` names one slice, wp4-session-start-draw-r3, diffed in its own worktree from 71619bb, the commit its research records: 31 paths outside the tracking directory. To look for shared edits, I also read the staged diff of wp9-export-chat-messages, the only other cotraining worktree branched from 71619bb (C:/dev/af-wt/wp9-export-chat-messages, W12n). I only read it. It is not reviewed here.

What I checked against main's side:

- Start and wp7. `services/api/cotraining/app/checkin/commands.py:426-445` writes the session row with the drawn mode once. It then calls `push(... Trigger.session_started ...)` once with `session=updated`, then builds one `checkin_event(SESSION_STARTED ...)`. That is the only `session_started` producer in `cotraining/`. The analytics call (:447-452) carries the mode the handler returned. `fire_at` appears only where the moments are built (:378), in the port types and in the store's INSERT, never in an event, outbox payload or log call.
- Migration chain. `uv run alembic heads` prints `0015 (head)` only. `tests/db/support.py:46` is `HEAD_REVISION = "0015"`, and main's role lock (W12j) is kept beside it. `test_nudge_migration.py:120-127` downgrades from head to 0012 and now passes through 0015's downgrade. The changes log records that it passed in check.mjs.
- Grants. `adapters/db/grants.py:589-605` adds `snap_moments` after main's `partner_nudges` and `timeline_items` entries, and both of those are intact. `planned_minutes` joins `_CHECKIN_UPDATE` (:116) and the readonly list (:431).
- Unit of work. `uow.py`, `app/events.py`, `app/ports.py` and `tests/fakes.py` expose `nudges`, `chat` and `snap_moments` together.
- Erasure map. `app/erasure/model.py:146` adds `snap_moments` after main's `timeline_items` entry (:143).

Validation I re-ran myself: the marker grep (no output), `alembic heads`, `ruff check .` (pass) and the slice's app suites (pass). That is listed under Validation Re-run below.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/app/erasure/model.py:146 | Landing-order hazard: wp9-export-chat-messages adds an export coverage test that requires every personal-data map table to be exported or excused, and its export lists do not name snap_moments
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1071 | wp9-export-chat-messages inserts its decisions at the same point of DECISIONS.md, so the second slice to land gets a keep-both conflict there

## Lower-confidence notes (below report threshold)

None.

## Documented Deviations (not findings)

- The slice review accepted the deviations of the changes log: `npm ci` at the worktree root with the lockfile unchanged, the Step 2.2 negative control not run, and `QuietPolicy` dropped as unused. The union review finds nothing that changes those judgements.

## Outstanding (not findings)

- RT1, landing order. Whichever of wp4-session-start-draw-r3 and wp9-export-chat-messages lands second needs a `snap_moments` entry in `cotraining.adapters.db.export.NOT_EXPORTED`, or in `EXPORTED` once the export reads it. Otherwise `tests/test_export_coverage.py::test_every_personal_data_table_is_exported_or_excused` fails on main. W12a decision 11 names the moments and `planned_minutes` as the wp9 export follow-up, so an excuse that points to that decision fits. The file rebase is clean: export.py changes only in wp9 and erasure/model.py only here. That is why only the test would catch it, and only when check.mjs runs after the second rebase.
- RT2, the DECISIONS.md conflict at line 1071 for the second lander. Keep both sections.
- The slice review's two manual checks (AGENTS.md line 5, no `fire_at` in a log statement) remain pending human verification.
- Landing on the client repository (rebase, merge-slice check, fast-forward) is David's A10 action.

## Validation Re-run (if performed)

- `git grep -n '^<<<<<<<\|^>>>>>>>' -- . ':!*.png' ':!.rpi-tracking'` in the slice worktree — pass, no output
- `uv run alembic heads` (services/api) — pass, `0015 (head)` only
- `uv run ruff check .` (services/api) — pass, all checks passed
- `uv run pytest tests/app/test_snap_moment_draw.py tests/app/test_checkin_analytics.py tests/app/test_checkin_commands.py tests/test_system_random.py -q` — pass
- `node scripts/check.mjs` was not re-run. The changes log records exit 0 at 2026-12-30T23:55:01Z with the slice staged. Since then only DECISIONS item 13 and the tracking files have changed, and the slice review confirmed this.

## Follow-Up Work

### Deferred from scope (planned)

- The moment job, the Scheduler port, capture, the realtime channel and the camera consent acknowledgement — Source: W12a decision 11.
- `planned_minutes` and moments in the data export — Source: W12a decision 11, which now meets wp9-export-chat-messages (RT1).

### Discovered during review (new)

- Settle the landing order of wp4-session-start-draw-r3 and wp9-export-chat-messages. The second lander's rebase round adds the `snap_moments` export excuse and runs check.mjs before it is sealed — Reason: RT1, Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. You may proceed with commit/merge once the Outstanding items are cleared: the two manual checks, and for the second of this slice and wp9-export-chat-messages to land, the `snap_moments` export excuse. Landing on the client repository is David's A10 action.
