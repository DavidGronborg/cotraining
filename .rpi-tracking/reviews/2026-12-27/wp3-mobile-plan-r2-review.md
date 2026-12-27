<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp3-mobile-plan-r2 | agent: review:wp3-mobile-plan-r2 -->
# Review: wp3-mobile-plan-r2 (rework round 2 of wp3-mobile-plan, the W7a union review's F-C1 and F-m)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp3-mobile-plan-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp3-mobile-plan-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp3-mobile-plan-r2-research.md`
**Reviewed at commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6 (branch run/wp3-mobile-plan-r2, the slice staged in the index)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Procedure: rpi-review 1.0.8 (1e94c1dec59a) and rpi-conventions 1.1.13 (67c025802547), read from the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); both equal `SKILLS.lock.json`. The repository has its own `CLAUDE.md`, so its verification command (`node scripts/check.mjs`) was used. No subagent was used; the review ran in this agent's own context, with the team's results as input.

Both asks of the task are met. F-C1: `session()` and `week()` in `apps/mobile/lib/testing/fixtures.ts` now carry the fields wp5's regenerated contract requires, and the mobile type check compiles. F-m: the wp3-mobile-plan W7 section of `docs/DECISIONS.md` has a References paragraph in the W4 pact-api form. The diff touches nothing under `services/`, `packages/`, `infra/` or `apps/web`, and leaves round 1's tracking logs as they were.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

The checks in order:

1. Plan coverage: every step 0.1 to 3.4 is `[x]` in the changes log's `## Plan step status`, and each one has a matching change or validation record.
2. Research fidelity: the review commit equals the research commit (58b2d7a). The approach matches the research's Selected Approach: defaults placed before `...overrides`, no cast, no contract change. Citations spot-checked: `fixtures.ts:121-145` (`session()`) and `:160-173` (`week()`); `packages/contracts/src/schema.d.ts:1025` (`check_in_mode: string | null`), `:1050` (`reproof_count: number`), `:1065` (`snap_count: number`); `docs/DECISIONS.md:482` (wp5 W7 heading), `:501` (wp3 W7 heading) and `:352` (the W4 pact-api References model). All resolve.
3. Convention compliance: the fixtures name every nullable field explicitly and spread the overrides last, as `pact()` does. The References paragraph copies the W4 pact-api paragraph's structure (`docs/DECISIONS.md:352`) and its placement after the intro.
4. Validation evidence: I re-ran `node scripts/check.mjs` and it passed, with all 18 steps ok (below).
5. Scope discipline: only `fixtures.ts`, `docs/DECISIONS.md` and the r2 tracking logs differ from round 1's staged change. No check-in UI was added.

### Major

None.

### Minor

- **F-m1 (RT1):** `PACT_ID` repeats the literal id of `pact()` instead of being used by it — `apps/mobile/lib/testing/fixtures.ts:106` and `:66` — Confidence: 85/100
  - Why: zero-context reviewer, confirmed by reading both lines. The duplication comes from round 1's staged change, not from this round: round 1 was reviewed Complete with it, and this round's task says to fix the union review's findings and nothing else. Recorded so that the next slice to touch the fixtures picks it up (wp5-manual-checkin-mobile is the likely one).
  - Recommended action: have `pact()` use `PACT_ID` the next time a slice edits `fixtures.ts`. It does not block this slice.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, so the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran with no findings; security dropped (no critical path)
Findings log: written

The test lens member got an empty `team.lensFiles` list. It reviewed `fixtures.ts` anyway and found nothing. I covered that lens myself as well. The fixture is the type guard that caught F-C1, and it stays cast-free. Round 1's negative controls are still in place: `week.test.ts:67` (over-target) and `:91` (after-start), plus the screen-level cases in `PlanScreen.test.tsx`. `features/plan` passes 65/65. The changes log records both mutations turning their cases red: Mutation A failed 2 cases and Mutation B failed 4, and `week.ts` was restored to the index afterwards. I did not repeat those mutations, because this stage does not write source files. The new values are null and 0, so no secret-shaped literal was added.

Fact-check of the second opinions: every claim was verified against the code, and none was dismissed. RT5 and RT8: the type check passed, which rules out a missing or extra field in the returned literals. RT6 and RT7: the wp5 heading is at line 482 and the wp3 heading at 501. Unqualified W7 references in `apps/mobile` match plan-week decisions, for example `features/plan/week.ts:12` (decision 2, the time chips). Those in `services/api` match check-in decisions, for example `cotraining/app/checkin/tick.py:20` (decision 8, pushes). RT3, which the zero-context reviewer left unchecked, holds for the same reason.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/testing/fixtures.ts:106 | PACT_ID repeats the literal id of pact() instead of pact() using it, so a change to one silently breaks the link; from round 1, outside this round's ask
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/testing/fixtures.ts:126 | session() defaults pact_week_id to a b1 id while week() defaults week_id to null, so nesting them builds a pairing the server may not return; observation only
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:505 | The References claim about unqualified W7 references in apps/mobile and services/api was unchecked by the member; the lead checked it and it holds
- RT4 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:504 | The References paragraph sits after the section intro and before decision 1, uses the slice-qualified names and names apps/mobile and services/api as asked
- RT5 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/testing/fixtures.ts:121 | session() fields match SessionResponse with the nine new fields and no extras; the other fixtures needed no change
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:505 | The References line matches the task, and the qualified names match the two W7 section titles at lines 482 and 501
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:505 | Unqualified W7 in apps/mobile means plan-week and in services/api means check-in; existing code comments follow that rule
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/testing/fixtures.ts:136 | session() carries the nine added SessionResponse fields, seven null and two counts at 0, as the contract requires

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- None.

## Documented Deviations (not findings)

- The References paragraph sits after the section's intro rather than at the section's end, as the research assumed. Rationale: it mirrors W4 pact-api's position (plan Step 2.1 and §Open Decisions; changes log §Additional or Deviating Changes).
- Step 3.2 (the mutations) ran before Step 3.1's final `check.mjs` run. Rationale: the plan's Risks section allows this order, and the final check ran on the restored `week.ts` (changes log §Additional or Deviating Changes).

## Outstanding (not findings)

- Manual criterion: David reads the References paragraph in `docs/DECISIONS.md` under `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)`. I read it and found it correct and confined to the wp3 section, but the criterion is a human check and stays pending for David.
- Carried from round 1: the Hermes `Intl.formatToParts` support is to be confirmed on a device (W7 plan-week decision 4).
- The two open decisions are David's to override: where the paragraph sits, and the qualified names "W7 check-in decision N" and "W7 plan-week decision N".

## Validation Re-run (if performed)

- `node scripts/check.mjs` (in `C:/dev/af-wt/wp3-mobile-plan-r2`, slice staged): pass, "check: all 18 steps ok (--fast)", including mobile typecheck and mobile test.
- `npm test -w @cotraining/mobile -- features/plan`: pass, 3 suites, 65 tests.
- `git diff 58b2d7a --stat -- services packages infra apps/web`: empty.

## Follow-Up Work

### Deferred from scope (planned)

- Session states beyond `planned` and the week streak on `/plan`, and the check-in UI. Source: plan §Out of Scope (slice wp5-manual-checkin-mobile).
- A mechanical guard that names the mobile fixtures an additive API slice breaks. Source: plan §Out of Scope (W7a union review Follow-Up Work).

### Discovered during review (new)

- `pact()` should use `PACT_ID` (F-m1, RT1). Reason: a duplicated literal in the test fixtures. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
