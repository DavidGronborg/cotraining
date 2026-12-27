<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp3-mobile-plan-r2 | agent: union-review:wp3-mobile-plan-r2 -->
# Review: union review of wave wf-wave-wp3-mobile-plan-r2 (one slice, wp3-mobile-plan-r2, over main with wp5-manual-checkin-api landed)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp3-mobile-plan-r2-plan.md` in the slice worktree C:/dev/af-wt/wp3-mobile-plan-r2
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp3-mobile-plan-r2-changes.md` in the slice worktree
**Research:** `.rpi-tracking/research/2026-12-27/wp3-mobile-plan-r2-research.md` in the slice worktree, recording commit 58b2d7a0a2070f2e4c952cab7da8329986d75cc6
**Reviewed at commit:** main 58b2d7a0a2070f2e4c952cab7da8329986d75cc6, with the slice staged and uncommitted on its worktree at that commit, repo cotraining (C:/dev/cotraining)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, wp3-mobile-plan-r2: round 1's Plan week screen plus this round's fixture and References fixes, staged on main 58b2d7a. That commit already holds wp5-manual-checkin-api (f75adbd), so the union to review is the slice against landed main. The research records the same commit, so there is no citation drift. The W7a union review's two findings are resolved. F-C1: the mobile type check now compiles against wp5's contract. F-m1: the wp3 W7 section has its References paragraph. I found no new integration defect.

Unattended run: nobody could be asked. The repository's rules come from the cotraining CLAUDE.md, AGENTS.md and `apps/mobile/AGENTS.md`. The procedure comes from the platform's `.claude/skills/rpi-review/SKILL.md` (1.0.8, 1e94c1dec59a) and `rpi-conventions` (1.1.13, 67c025802547). Both equal `SKILLS.lock.json`, and the project copy of rpi-conventions has the same header as the preloaded copy. No Agent tool was available, so every check ran in this context. I diffed the slice with `git -C C:/dev/af-wt/wp3-mobile-plan-r2 diff --cached HEAD`, because it is staged, not committed. The integration worktree C:/dev/af-wt/w7b-union sits clean at 58b2d7a and holds none of the slice's changes. I used it only for this log and the findings file.

Integration points checked, slice against main with wp5:

- **The contract (W7a F-C1).** `session()` in `apps/mobile/lib/testing/fixtures.ts:121` now carries the nine fields wp5 added to `SessionResponse` (`services/api/cotraining/http/planning.py`, f75adbd): seven are null, and `snap_count` and `reproof_count` are 0. `week()` at `:161` carries `closed_at` and `streak` as null. Both sit before `...overrides` and use no cast. I re-ran the mobile type check on the slice tree, and it exits with no error.
- **Planning refusal codes.** wp5 changes `app/planning/commands.py` and `http/planning.py` only by adding the check-in fields to the session and week views. It adds no planning refusal code, so wp3's `planningErrorKind` map (W7 plan-week decision 8) is still complete.
- **Week statuses.** wp5's week close moves a week from `locked` to `succeeded` or `failed` (`services/api/cotraining/domain/pact_week.py:3`). That matches wp3's W7 plan-week decision 13: only `planning` is editable, and a move is offered only in a `locked` week.
- **Session states.** This is unchanged from W7a. wp3 offers a move and mounts `CheckInEntry` only on a `planned` session. wp5 applies `BecomeDue` inline at Start, so a session that has not started stays `planned` in storage.
- **The shared doc (W7a F-m1 and RT3).** `docs/DECISIONS.md` is the only file both waves' slices change. wp5's W7 section is at line 482, unchanged, and wp3's follows at 501. The diff against main adds only lines, after line 499. The References paragraph at `:505` matches the tree. Unqualified W7 references in `apps/mobile` (`features/plan/week.ts:12`, `SlotPicker.tsx:1`, `features/today/TodayScreen.tsx:5`) name plan-week decisions. Those in `services/api` (`http/fields.py:65`, `app/checkin/tick.py:20`, `settings.py:158`, `services/api/AGENTS.md:22`) name check-in decisions. `apps/mobile/AGENTS.md:5` already qualifies its reference by slice. The rebase conflict that W7a predicted is gone, because the slice was built on main.
- **No overlap outside the doc.** The slice changes nothing under `services/`, `packages/`, `infra/` or `apps/web`.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/lib/testing/fixtures.ts:121 | The W7a union review F-C1 is resolved: over main with the wp5 contract, the mobile type check exits clean and mobile jest passes 58 suites and 807 tests
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:505 | The W7a union review F-m1 is resolved: the References paragraph qualifies W7 references by slice, and the existing unqualified ones in each tree follow its rule
- RT3 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:501 | The wave declares docs/decisions.md in lower case while the file is docs/DECISIONS.md; harmless on Windows, but a case-sensitive path check would miss it

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- None.

## Documented Deviations (not findings)

- None at the union level. The slice records its own deviations in its changes log (where the References paragraph sits, and the order of Steps 3.1 and 3.2), and its review accepted them.

## Outstanding (not findings)

- The slice review's open items stay in its log and are not filed again here. They are F-m1 (RT1, `pact()` should use `PACT_ID`), David's read of the References paragraph, and the Hermes `Intl.formatToParts` check on a device.
- Landing is an A10 action on a client repository: the fast-forward of the slice into cotraining main is David's.

## Validation Re-run (if performed)

- `npm run typecheck -w @cotraining/mobile` in C:/dev/af-wt/wp3-mobile-plan-r2 (the slice staged on main 58b2d7a): pass, with no error.
- `npm test -w @cotraining/mobile` there: pass, 58 suites and 807 tests.
- The slice review re-ran `node scripts/check.mjs` on the same tree: all 18 steps ok. I did not repeat it. The union adds nothing to that tree, because main is the slice's base.

## Follow-Up Work

### Deferred from scope (planned)

- Show session states beyond `planned` and the week streak on `/plan`, and build the check-in key. Source: slice wp5-manual-checkin-mobile.
- Add a mechanical guard that names the mobile fixtures an additive API slice breaks. Source: the W7a union review's Follow-Up Work.

### Discovered during review (new)

- Declare slice paths in the case the file uses (RT3). Reason: a case-insensitive file system hides the mismatch. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
