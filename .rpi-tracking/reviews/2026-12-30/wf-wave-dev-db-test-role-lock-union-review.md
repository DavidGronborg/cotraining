<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dev-db-test-role-lock | agent: union-review:dev-db-test-role-lock -->
# Review: wf-wave-dev-db-test-role-lock union review (one slice, dev-db-test-role-lock)

**Related plan:** `.rpi-tracking/plans/2026-12-30/dev-db-test-role-lock-plan.md` (in the slice worktree C:/dev/af-wt/dev-db-test-role-lock)
**Changes log:** `.rpi-tracking/changes/2026-12-30/dev-db-test-role-lock-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-30/dev-db-test-role-lock-research.md` (slice worktree)
**Reviewed at commit:** afb946814074870bee5b59776e41fc3a8d08a4f5 with the slice staged, uncommitted; cotraining main is now daa305f827cf5904af782f6724886baa88ca553a
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Repository: cotraining (external, registered for wf-wave). Rules from the slice worktree's CLAUDE.md and services/api/AGENTS.md. Skill texts read from the platform: rpi-review 1.0.8 1e94c1dec59a and rpi-conventions 1.1.13 67c025802547, both equal to SKILLS.lock.json. Ran unattended; the Agent tool is not available to this role, so the union checks ran in this context.

The wave holds one slice, so there is no second slice to integrate with. The union review therefore checked the slice against what landed on cotraining main since its base (afb9468 to daa305f: wp7-triggers-nudges 67bdffe and its union log), which is what the slice is rebased onto before it merges. The slice's own review (complete, 0 critical, 0 major, 2 minor) stands and is not repeated here.

Union checks:

1. Shared files. Main and the slice both change docs/DECISIONS.md, services/api/AGENTS.md and services/api/tests/db/support.py. A trial merge of the staged slice tree onto main (git merge-tree, nothing written to either worktree) auto-merges AGENTS.md and support.py; main's support.py change is the one line HEAD_REVISION 0012 to 0013 (support.py:41 on main), which the slice leaves as context. docs/DECISIONS.md conflicts: both sides add a new section at the same anchor before the David's decisions heading (main its W12a/W12e section, the slice its W12j section). Keeping both sections as written is the resolution; any other one reads integration-edit and needs a re-review. Listed under Outstanding.
2. New role-touching code on main. The lock only orders callers that take it, so every main-side DB test that migrates or touches a cluster-wide role must go through the slice's helpers. Checked on main: the new tests/db/test_nudge_migration.py:20 imports upgrade and downgrade from tests.db.support and calls them through asyncio.to_thread (:69, :120, :125, :126, :132), so after the rebase they run under role_lock(). A search of services/api/tests on main for direct command.upgrade or command.downgrade and for CREATE ROLE, DROP ROLE, ALTER ROLE, DROP OWNED or role GRANT finds only the call sites this slice already routes (support.py, test_migration.py, test_migration_admin.py). test_trigger.py:208 grants a column privilege on a table inside a ct_test database, which touches no cluster-wide role catalogue. No new unlocked path reaches main.
3. Arming and nesting. No main-side test wraps upgrade or downgrade inside its own lock, so the rebase cannot introduce the self-wait that the AGENTS.md rule forbids.
4. Scope and A10. The slice changes tests and docs only; nothing touches the client's environments, CI or deploys. The trial merge commit exists only as a dangling object in the slice repository, on no branch.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Lenses: none picked for the union review; the slice's own review ran the team (test lens pinned and run)
Findings log: written (no rows, so the writer wrote no file)

No union finding. The slice review's two minor findings (its RT5 and RT7) remain open there, as its log records.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- None.

## Documented Deviations (not findings)

- None at union level; the slice's deviations are in its own review log.

## Outstanding (not findings)

- Rebase onto main: docs/DECISIONS.md conflicts at the shared anchor; keep both new sections byte for byte (main's W12a/W12e section, then the W12j section), so the seal reads rebased and not integration-edit.
- The rebased tree, with main's revision 0013 and its new DB tests, has not had node scripts/check.mjs run on it; the slice's green reruns 3 and 5 were on base afb9468. Run the chain after the rebase, alone on the shared Postgres.
- The two manual criteria from the changes log (two checkouts green at once; no noticeable slowdown) stay pending human verification.

## Validation Re-run (if performed)

- `git merge-tree --write-tree --name-only main <staged slice tree>` — conflict in docs/DECISIONS.md only; AGENTS.md and support.py auto-merge
- `git grep` on main for direct Alembic command calls and role DDL under services/api/tests — only the call sites the slice routes
- `node scripts/check.mjs` — not run here (shared Postgres, other checkouts without the lock)

## Follow-Up Work

### Deferred from scope (planned)

- check.mjs holding one lock for a whole pytest run — Source: the slice plan, Out of Scope

### Discovered during review (new)

- Rebase the other CoTraining worktrees onto main once this slice lands, so their DB runs take the lock — Reason: the lock only orders holders that take it, Severity: minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
