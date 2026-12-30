<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r4 | agent: union-review:wp4b-pair-chat-api-r4 -->
# Review: union review of wave wf-wave-wp4b-pair-chat-api-r4 (one slice, wp4b-pair-chat-api-r4)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4b-pair-chat-api-r4-plan.md` (in the slice worktree C:/dev/af-wt/wp4b-pair-chat-api-r4)
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-r4-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-30/wp4b-pair-chat-api-r4-research.md` (slice worktree)
**Reviewed at commit:** daa305f827cf5904af782f6724886baa88ca553a with the slice staged on top, uncommitted; main is now 55b282d (455eea6 W12j landed after the slice base)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Repository cotraining (STAGE-INPUT repo C:/dev/cotraining). Rules applied: the slice worktree's `CLAUDE.md` and `services/api/AGENTS.md`, plus main's `services/api/AGENTS.md` for the W12j rule the slice lands into. Skills read in the platform: rpi-review v1.0.8 (1e94c1dec59a) and rpi-conventions v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`. The Agent tool is not available to this role, so the review ran in this context.

The wave has one slice, so there is no second slice to share a file with. The integration surface is instead main itself: since the slice's base daa305f, main gained 455eea6 (dev-db-test-role-lock, W12j), which touches three of the slice's files (`services/api/tests/db/support.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md`) and adds a rule for every DB test. This review checked that surface.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

- none

### Major

- none

### Minor

- none

## Review team

Posture: union
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/db/support.py:41 | The rebase onto main 455eea6 conflicts on the head revision line, which main now follows with the role-lock constants; keep both, the slice line byte for byte, and the seal reads rebased
- RT2 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/db/test_chat_migration.py:14 | The slice DB tests call the support upgrade and downgrade helpers, never alembic command directly, so after the rebase they run under the W12j role lock as main AGENTS.md requires
- RT3 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1026 | The slice decision text and the W12j decision text both land near the end of the record; the rebase conflicts there, resolve keep-both, docs are outside the seal fingerprint
- RT4 | NOTE | confirmed | - | af-reviewer | lead | services/api/alembic/versions/0014_pair_chat.py:44 | Main still ends the chain at 0013 after W12j, which was test-only, so 0014 on 0013 stays the single head after the rebase

## Lower-confidence notes (below report threshold)

- none

## Integration checks

1. **Files the slice shares with main since its base.** `git diff --name-only daa305f 455eea6` outside the tracking dir lists six files; three overlap the slice. A trial apply of the slice's staged diff onto main's copies, in a scratch repository outside both worktrees: `services/api/AGENTS.md` applies cleanly; `services/api/tests/db/support.py` rejects its one hunk (the `HEAD_REVISION = "0014"` line keeps its value; only its trailing context moved, because main added `ROLE_LOCK_KEY`, `ROLE_LOCK_TIMEOUT` and `ROLES_USED_ELSEWHERE_SQL` right after it); `docs/DECISIONS.md` rejects at line 1026 (both append to the record). RT1, RT3.
2. **The W12j rule.** Main's `services/api/AGENTS.md:53`: every Alembic call and every role statement in a test runs under `role_lock()`, through `upgrade`, `downgrade`, `upgrade_with`, `downgrade_with` or `downgrade_reporting_kept`. In the slice's added and changed tests, `grep` finds no `command.upgrade`, `command.downgrade`, role DDL or `_admin` role statement; `test_chat_migration.py` uses `upgrade` and `downgrade` from support (lines 70, 170, 173, 182) and `alembic_config` only to read the script directory (line 27). Main's `upgrade` and `downgrade` wrap `upgrade_with` and `downgrade_with`, so the slice's migration tests inherit the lock with no edit. The direct calls left in `test_migration_admin.py` are main's, already converted there by 455eea6. RT2.
3. **Migration chain.** `git ls-tree main services/api/alembic/versions/` ends at `0013_partner_nudges.py`; 455eea6 added no revision. The slice's 0014 revises 0013, so one head after the rebase. RT4.
4. **The slice's own review.** `.rpi-tracking/reviews/2026-12-30/wp4b-pair-chat-api-r4-review.md` in the slice worktree reads Complete (0 critical, 0 major, 1 minor test-hygiene SUGGEST from round 0), with a seal. Its three failed `check.mjs` runs carry the concurrent-run signature (XX000 on ct_owner, duplicate pg_authid rolname) that W12j fixes, which corroborates the changes log's attribution.
5. **Scope across the wave.** One slice; no file outside its declared list changes apart from the round-0 files already reviewed. `ruff check` on `tests/db/test_chat_migration.py` and `adapters/db/grants.py` in the slice worktree: pass.

## Documented Deviations (not findings)

- none at union level; the slice's own deviations (npm ci, the cited platform record) are in its review log.

## Outstanding (not findings)

- The rebase onto main (55b282d) is the integrator's: resolve the support.py and DECISIONS.md conflicts keep-both, then run `node central/tools/merge-slice.mjs --worktree C:/dev/af-wt/wp4b-pair-chat-api-r4 --require review,union-review`. After the rebase, re-run the DB tests once with the W12j lock in place.
- Manual verification pending from the changes log: each keep-both resolution preserves both sides' intent.
- A merge into the client repository is an A10 action David accepts first.

## Validation Re-run (if performed)

- `uv run ruff check tests/db/test_chat_migration.py cotraining/adapters/db/grants.py` (slice worktree, services/api) — pass
- `git apply --check` of the slice's diff for the three overlapping files against main's copies (scratch repository) — AGENTS.md applies; support.py and DECISIONS.md conflict, as described

## Follow-Up Work

### Deferred from scope (planned)

- The user's own chat messages in the data export, must land before any real user (slice DECISIONS item 13, AC-9.3).
- 0015 (wp4-session-start-draw) re-points onto 0014 when it lands.

### Discovered during review (new)

- none

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
