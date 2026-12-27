<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r3 | agent: union-review:wp6-projections-stats-api-r3 -->
# Review: union review of wave wf-wave-wp6-projections-stats-api-r3 (one slice, wp6-projections-stats-api-r3)

**Related plan:** C:/dev/af-wt/wp6-projections-stats-api-r3/.rpi-tracking/plans/2026-12-27/wp6-projections-stats-api-r3-plan.md
**Changes log:** C:/dev/af-wt/wp6-projections-stats-api-r3/.rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r3-changes.md
**Research:** C:/dev/af-wt/wp6-projections-stats-api-r3/.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-r3-research.md
**Slice review:** C:/dev/af-wt/wp6-projections-stats-api-r3/.rpi-tracking/reviews/2026-12-27/wp6-projections-stats-api-r3-review.md (Complete, 0 critical, 0 major, 3 minor)
**Reviewed at commit:** 40c4f6c9d6f2a44547f1c0fa1fceffe6b0e02f84 (the slice's merge-base and research commit) with rounds 1 to 3 of wp6-projections-stats-api staged, uncommitted, in C:/dev/af-wt/wp6-projections-stats-api-r3 (branch run/wp6-projections-stats-api-r3); main of C:/dev/cotraining is now dabbfb1f0f5f58219079966e968cd4cbb10c8949
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so the integration surface is the slice against main. Main moved since the slice's base: 336899e, 36e7027 (wp5-manual-checkin-mobile) and dabbfb1 (its union review log). Those commits change apps/mobile, tracking files and docs/DECISIONS.md, and nothing under services/ or packages/. The only file both sides change is docs/DECISIONS.md, where both insert a new section at the same anchor (after decision 14 of the rescue slice, before the heading of David's decisions). The rebase will stop there; keeping both sections whole resolves it, and nothing of main's text is touched by the slice. The contract change is additive only (openapi.json 582 added lines and 0 removed, schema.d.ts 429 and 0: four new paths and six new schemas), so main's new mobile code, which consumes no stats, recap or forfeit type, type-checks against it unchanged. Revision 0008 follows 0007, and main still has 0007 as its head, so the migration chain stays linear.

Run context: the repository is external (STAGE-INPUT repo C:/dev/cotraining); its commands come from its own CLAUDE.md. Skill texts were read in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547 (project and preloaded copies identical), both equal to SKILLS.lock.json. No validation was re-run here: main's changes since the base touch neither services/ nor packages/, so the slice's own runs (pytest 1835 passed, check.mjs --full exit 0 on the base) still describe the Python and contract side, and the merge step's chain on the rebased tree covers the rest.

## Findings

Reported findings carry confidence of at least 80. None reached that bar at Critical, Major or Minor.

### Critical

- None.

### Major

- None.

### Minor

- None.

## Review team

Posture: union
Findings log: written

Integration checks run by the lead: the file intersection of main's diff since 40c4f6c and the slice's staged diff (docs/DECISIONS.md only), both sides' hunks in that file, the removed-line count of the contract diff, every consumer of the new schemas under apps/ on main (none), and the alembic head on main.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:576 | Main and the slice each insert a new W7 section at the same anchor after rescue decision 14; the rebase conflicts there and is resolved by keeping both sections whole
- RT2 | NOTE | confirmed | - | af-reviewer | lead | packages/contracts/src/schema.d.ts:1 | The contract change only adds paths and schemas, none removed or changed, so main mobile code from wp5-manual-checkin-mobile type-checks unchanged
- RT3 | NOTE | confirmed | - | af-reviewer | lead | services/api/alembic/versions/0008_game_projections.py:49 | Revision 0008 follows 0007 and main head is still 0007, so the migration chain stays linear after landing
- RT4 | NOTE | confirmed | - | af-reviewer | lead | - | The wave declared list names only round 3 files and spells two paths in lower case; the slice changes 49 files over three rounds, so the seal reads the diff, not the list

## Lower-confidence notes (below report threshold)

- None.

## Documented Deviations (not findings)

- The slice review accepted round 3's deviations (every rescue row's window in the ready time, the close-only guard in Step 1.3, the verify-all setup in Step 1.4, the private Postgres on 4791). Nothing in them reaches main's changes.

## Outstanding (not findings)

- The slice review's three Minor findings (RT20 wording of item 20 and the docstring, RT21 READ COMMITTED unstated in AGENTS.md, RT10 no test between window end and close) are carried forward by that review, not reopened here.
- The changes log's three manual criteria (docs against code, diff scope, David's confirmation of DECISIONS items 20 and 21) stay pending human verification.
- Landing: rebase onto main (dabbfb1), resolve docs/DECISIONS.md keep-both, then the merge-slice check with --require review,union-review. On this client repository the fast-forward is an A10 action David accepts first.

## Validation Re-run (if performed)

- Not performed: main's changes since the base touch no file the slice's tests run against.

## Follow-Up Work

### Deferred from scope (planned)

- A replay entrypoint (slice DECISIONS item 7) and the slice review's RT4 lock-table cost at scale remain follow-ups.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
