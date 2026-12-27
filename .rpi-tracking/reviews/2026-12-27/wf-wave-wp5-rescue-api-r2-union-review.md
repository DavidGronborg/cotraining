<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-rescue-api-r2 | agent: union-review:wp5-rescue-api-r2 -->
# Review: union review of wave wf-wave-wp5-rescue-api-r2 (one slice, wp5-rescue-api-r2)

**Related plan:** C:/dev/af-wt/wp5-rescue-api-r2/.rpi-tracking/plans/2026-12-27/wp5-rescue-api-r2-plan.md
**Changes log:** C:/dev/af-wt/wp5-rescue-api-r2/.rpi-tracking/changes/2026-12-27/wp5-rescue-api-r2-changes.md
**Research:** C:/dev/af-wt/wp5-rescue-api-r2/.rpi-tracking/research/2026-12-27/wp5-rescue-api-r2-research.md
**Slice review:** C:/dev/af-wt/wp5-rescue-api-r2/.rpi-tracking/reviews/2026-12-27/wp5-rescue-api-r2-review.md (Complete, 0 critical, 0 major, 1 minor)
**Reviewed at commit:** 9a0a9e628ef7e3985e5ba0020590f09f2a75dbd3 (main of C:/dev/cotraining) with rounds 1 and 2 of wp5-rescue-api staged, uncommitted, in C:/dev/af-wt/wp5-rescue-api-r2 (branch run/wp5-rescue-api-r2)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so the integration surface is the slice against main. The research commit, the slice's merge-base with main and main's tip are the same commit (9a0a9e6), so the staged diff applies to main as it stands and no rebase drift exists. Union F-C1 from the W7c union review (C:/dev/cotraining/.rpi-tracking/reviews/2026-12-27/wf-wave-wp0-hosted-jobs-db-union-review.md) is fixed on the contract side: `WeekResponse.rescues` is `Field(default_factory=list)` (services/api/cotraining/http/planning.py:158) and the generated client reads `rescues?:`, so main's `week()` fixture (apps/mobile/lib/testing/fixtures.ts:161) type-checks unchanged. Union F-m1 (both slices rewriting services/api/AGENTS.md:5) is resolved keep-both: line 5 carries main's wp0-hosted-jobs-db clause and the slice's rescue clause. Revision 0007 sits on main's 0006 head with no second 0007 on main.

Run context: the repository is external (STAGE-INPUT repo C:/dev/cotraining); its commands come from its own CLAUDE.md. Skill texts were read in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547 (project and preloaded copies identical), both equal to SKILLS.lock.json.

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

Integration checks run by the lead: the slice's diff against main for every file main and the slice both touch (docs/DECISIONS.md, services/api/AGENTS.md), the alembic head, every consumer of `WeekResponse` under apps/ (only apps/mobile/lib/api/planning.ts:13, a type alias, and the fixture at apps/mobile/lib/testing/fixtures.ts:161), and the contract round trip.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/http/planning.py:158 | Union F-C1 fixed: rescues has no schema default, the client types it optional and main week fixture type-checks; mobile typecheck re-run passes
- RT2 | NOTE | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:5 | Union F-m1 holds keep-both: line 5 keeps the wp0-hosted-jobs-db clause from main and adds the rescue clause; nothing of main is lost
- RT3 | NOTE | confirmed | - | af-reviewer | lead | services/api/alembic/versions/0007_rescue.py:41 | Revision 0007 follows main head 0006 and main has no other 0007, so the migration chain stays linear after landing
- RT4 | NOTE | confirmed | - | af-reviewer | lead | - | The wave declared list names docs/decisions.md in lower case and only round 2 files; the slice changes docs/DECISIONS.md and all of round 1, so the seal reads the diff, not the list

## Lower-confidence notes (below report threshold)

- wp5-manual-checkin-mobile is not on main yet, so its `WeekResponse` literals could not be checked here. With `rescues` optional they should type-check; the union review of the wave that lands it confirms. Confidence: 70/100.

## Documented Deviations (not findings)

- Round 2's TS2322 in place of the expected TS2741, the extended field comment and the second `check.mjs --full` run are documented in the changes log and accepted by the slice review.

## Outstanding (not findings)

- David reads decision 14 and the amended decision 1 in docs/DECISIONS.md (W7 section of wp5-rescue-api), and confirms decisions 4 and 5, which depart from SPEC wording (from round 1).
- Landing is the main session's, by the integrator steps (verify both seals, commit, rebase, merge-slice check); any push is David's.

## Validation Re-run (if performed)

Run in C:/dev/af-wt/wp5-rescue-api-r2 with the slice staged (equal to main plus the slice, since the base is main's tip):

- `npm run typecheck -w @cotraining/mobile`: pass, no errors.
- `npm run check -w @cotraining/contracts`: pass, "committed client is current and type-checks".
- `uv run --directory services/api pytest tests/test_openapi.py -q`: pass, 4 tests.
- `git status --short`: no unstaged change to any source path before or after.
- The slice review's `node scripts/check.mjs --full` (20/20, pytest 1757, mobile 844/844) on the same tree is relied on and not repeated.

## Follow-Up Work

### Deferred from scope (planned)

- Other response fields with a literal schema default, which the generator types as required. Source: slice plan Out of Scope.

### Discovered during review (new)

- None beyond the slice review's guard for literal defaults on response properties.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
