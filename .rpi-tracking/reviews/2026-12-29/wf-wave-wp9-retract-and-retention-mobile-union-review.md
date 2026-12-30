<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: union-review:wp9-retract-and-retention-mobile -->
# Review: wf-wave-wp9-retract-and-retention-mobile union review (wp9-report-blocker-profile on cotraining main)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-report-blocker-profile-plan.md` (in the slice worktree C:/dev/af-wt/wp9-report-blocker-profile)
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-report-blocker-profile-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-blocker-profile-research.md` (slice worktree)
**Reviewed at commit:** b9c0a5e60484d0ceade6eefb4e7b8382ed2c795d (cotraining main; the slice staged on top in its worktree)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The union has one slice, wp9-report-blocker-profile, so the union is that slice against main. Main is b9c0a5e, which already holds wp9-erasure-export-retention (d13173a) and wp9-report-block-admin, the two landed slices this one builds on. The slice's research commit, its HEAD and cotraining main are all b9c0a5e, so no rebase sits between the slice review and this one. I found no integration defect. One note concerns the wave's other worktree, which is not in this union (RT1 below).

Run notes (unattended): mode union-review. The integration worktree C:/dev/af-wt/w11b-union sits at b9c0a5e and holds none of the slice's changes. I read the slice's artefacts in its own worktree and diffed it there with `git -C C:/dev/af-wt/wp9-report-blocker-profile diff --cached b9c0a5e`. That diff has six files, all staged, and nothing is unstaged outside `.rpi-tracking/`. STAGE-INPUT declares two of them in lower case (`docs/decisions.md`, `services/api/agents.md`). The files on disk are `docs/DECISIONS.md` and `services/api/AGENTS.md`. Windows reads them as the same path. I read the skill texts in the platform checkout: rpi-review v1.0.8 1e94c1dec59a, and rpi-conventions v1.1.13 67c025802547. The project copy and the preloaded copy of rpi-conventions have the same header and the same Running unattended section. Both skills match `SKILLS.lock.json`. Commands came from the slice worktree's CLAUDE.md and services/api/AGENTS.md. There was no Agent tool, so every check ran in this context. I touched no client environment, remote or deployment, and I ran no DB command.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Integration surfaces checked, with evidence:

- **Report path against the landed erasure slice.** The new third path in `_profile_pact` (`services/api/cotraining/app/trust/commands.py:91-93`) calls `find_block(target_id, reporter_id)` and reads no `users` row and no erasure column. The landed erasure model keeps the `blocks` row as a pseudonym, so the new path cannot collide with what `ErasureTick` writes. The slice records this as W11b decision 3, a VERIFY item for David.
- **Report path against the landed block and admin slice.** The new path reuses the existing `TrustStore.find_block` port with its arguments swapped. Port, adapter, fake, schema and contract are unchanged, so nothing that wp9-report-block-admin landed changes shape. The admin queue lists the new report under the ended pact (`services/api/tests/db/test_trust_events.py:172-197`).
- **Docs.** Decisions 14, 19 and 20 and the Trust paragraph of `services/api/AGENTS.md` now state the rule in both directions. The new section "W11b decisions (slice wp9-report-blocker-profile, 2026-12-29)" sits before "## David's decisions" (`docs/DECISIONS.md:891`).
- **Migrations.** No migration and no change under `services/api/alembic/versions`, so the 0009 and 0010 chain on main stays as it is.

## Review team

Posture: union
Lenses: none picked; the union lead covered the integration surfaces in this context
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:891 | The wave's other worktree, wp9-retract-and-retention-mobile, not in this union, adds its W11 section at the same anchor before David's decisions; whichever lands second resolves by keeping both sections.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: recorded here, not filed as findings. (Confidence below 50 is left out.)

- None besides RT1, which is recorded as a NOTE. It is a merge-order fact, not a defect in this slice.

## Documented Deviations (not findings)

- The deviations the slice's own review lists (a pointer in decision 14, an extra stranger case in step 2.2, the DB baseline taken after the stranger signs up, the step 2.3 negative-control expectation, `npm ci` in the worktree) still hold as documented. Rationale: changes log, Additional or Deviating Changes.

## Outstanding (not findings)

- David accepts or overrides W11b decision 1, a VERIFY item: a former partner can tell from 202 versus 404 that they were blocked. Pending human verification.
- David accepts or overrides W11b decision 3, a VERIFY item: an erased or erasure-requested blocker stays reportable. Pending human verification.
- The slice review's minor test gaps (its F-m1 to F-m4) stay open as follow-ups. Source: slice review `wp9-report-blocker-profile-review.md`.
- Landing the slice on cotraining main is an A10 action David accepts first.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/http/test_report_routes.py -q` in the slice worktree: pass (exit 0, 32 tests).
- DB tests and `node scripts/check.mjs`: not re-run here. The slice review ran the DB twin against the local compose Postgres and passed (5 passed). The changes log records check.mjs run 3 passing with exit 0. Main has not moved since then.

## Follow-Up Work

### Deferred from scope (planned)

- Mobile UI for the blocked person's report, and widening membership to members who left (Alternative B). Source: slice plan, Out of Scope.

### Discovered during review (new)

- When wp9-retract-and-retention-mobile lands after this slice, rebase it and keep both DECISIONS.md sections in order. Reason: both slices insert at the same anchor (RT1). Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
