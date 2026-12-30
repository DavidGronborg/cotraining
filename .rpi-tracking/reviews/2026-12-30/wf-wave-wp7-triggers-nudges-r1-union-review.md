<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-triggers-nudges-r1 | agent: union-review:wp7-triggers-nudges-r1 -->
# Review: union review of wave wf-wave-wp7-triggers-nudges-r1 (one slice, wp7-triggers-nudges-r1)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp7-triggers-nudges-r1-plan.md` (in the slice worktree C:/dev/af-wt/wp7-triggers-nudges-r1)
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-30/wp7-triggers-nudges-r1-research.md` (slice worktree)
**Reviewed at commit:** 5ce5a26dc94384ed052992ccd30e3bb71207c0ad, the slice staged on top and nothing committed; cotraining main is at afb9468
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, `wp7-triggers-nudges-r1`. Its own review (`wp7-triggers-nudges-r1-review.md`, round 2) reads Complete with four Minor findings, F-m7 to F-m10, and this union review does not repeat them. No other slice is in this wave, so no two slices of the union change a file in common. The union review therefore checked the slice against what landed on main after its base, and against the parallel slices of other waves that change the same files.

Repo rules came from the cotraining worktree's `CLAUDE.md` and `services/api/AGENTS.md`. The skill texts, the rpi-conventions section and `SKILLS.lock.json` were read in the platform checkout. rpi-conventions header `v1.1.13 | 67c025802547`, the same in the project copy, the preloaded copy and the lock. rpi-review header `v1.0.8 | 1e94c1dec59a`, the same as the lock.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- None.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: a union review runs no team)
Fidelity: NOT_RUN (reason: a union review runs no team)
Second opinion A: NOT_RUN (reason: a union review runs no team)
Second opinion B: NOT_RUN (reason: a union review runs no team)
Lenses: none picked; the lead read the slice's integration edges itself
Findings log: written (no rows, so the writer writes no file)

No findings this round.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: for the record, not filed as findings. Confidence below 50 is left out.

- None.

## Documented Deviations (not findings)

- The slice's DB tests ran on a private loopback Postgres, not on the shared compose one. Rationale: concurrent runs kept breaking the shared one (slice review F-m10, RT30). This union review ran no DB test, so it adds no load to the shared database.

## Outstanding (not findings)

- **Rebase onto main afb9468: one doc conflict, expected.** Main gained one commit after the slice's base, c4e6a82 (wp9-retract-and-retention-mobile), and the union review log afb9468. The only file both main and the slice change is `docs/DECISIONS.md`. Both add a new section after the W12a wp5 `Known interactions` block (main at line 982, the W11 section; the slice its W12a wp7 section), and the slice also edits line 979 next to main's hunk. The rebase will conflict there, and the fix is to keep both sections whole. Docs are not fingerprinted by the seal, so this does not affect it. No code file overlaps.
- **Migration chain across waves.** 0013 (this slice), 0014 (`wp4b-pair-chat-api-r3`, `0014_pair_chat.py:45`) and 0015 (`wp4-session-start-draw-r1`, `0015_snap_moments.py:48`) all have `down_revision` 0012. Whichever of the other two lands after this slice has to re-point to 0013 (or to the head then current) and move `HEAD_REVISION`. DECISIONS item 17 records this; landing order belongs to the integrator.
- **Shared files with the other waves' slices.** `wp4b-pair-chat-api-r3` and `wp4-session-start-draw-r1` also change `composition.py`, `app/ports.py`, `app/events.py`, `adapters/db/grants.py`, `tests/fakes.py`, `tests/db/support.py`, `services/api/AGENTS.md` and the generated contracts. Each later land is a keep-both merge, with the contracts regenerated (`npm run generate -w @cotraining/contracts`) and never hand-merged. A seal that later reads `integration-edit` gets a re-review.
- The slice review's open items carry forward unchanged: F-m7 to F-m10, and RT30's one shared-compose `node scripts/check.mjs` rerun in a quiet window before landing. The **VERIFY (David)** items are DECISIONS items 4, 11, 13 and 16.

## Validation Re-run (if performed)

Run in C:/dev/af-wt/wp7-triggers-nudges-r1/services/api, with no database (tests/db left out, so the shared Postgres got no load):

- `.venv/Scripts/python.exe -m pytest -q --ignore=tests/db`: pass (exit 0)
- `.venv/Scripts/python.exe -m ruff check .`: pass (All checks passed)
- `.venv/Scripts/python.exe -m ruff format --check .`: pass (303 files already formatted)
- `.venv/Scripts/python.exe -m mypy --strict cotraining`: pass (no issues in 130 source files)
- Conflict markers: none in the slice's sources (the research recorded markers in the round-0 staging; they are gone). There are no unstaged changes on top of the staged slice.
- Keep-both resolution of `jobs/tick.py` and `composition.py`, read in the diff: `build_pact_tick` and `build_notify_tick` sit side by side. The beat order is check-in, completion, reminders, retention, erasure, drain. `run_tick`'s all-None idle path counts `notify`.

## Follow-Up Work

### Deferred from scope (planned)

- The named follow-ups in DECISIONS items 14 to 17 (opt-out store, retention and export of `partner_nudges`, `pact_completed` push, `wp7-device-delivery`, `wp7-push-client`). Source: the slice's plan and DECISIONS.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
