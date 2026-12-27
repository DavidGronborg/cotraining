<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile | agent: review:wp6-streak-recap-mobile -->
# Review: wp6-streak-recap-mobile (screen 18 Streak, screen 20 Week recap, Today's chip)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-streak-recap-mobile-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp6-streak-recap-mobile-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp6-streak-recap-mobile-research.md`
**Reviewed at commit:** 4b99ebcefb5c8234e1a73275997fd9629af84d34 (branch run/wp6-streak-recap-mobile, slice staged and uncommitted)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

No confirmed BLOCK or REQUEST_CHANGES from any member or from the lead. The five Minor items are small follow-ups; one waits on a contract change and three are, or touch, the open decisions David already holds in DECISIONS W8.

Repository: the worktree `C:/dev/af-wt/wp6-streak-recap-mobile` of `C:/dev/cotraining`. Its CLAUDE.md and apps/mobile/AGENTS.md give the commands; the platform's commands do not apply. Skill texts read from the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547 (the preloaded copy carries the same header); both equal SKILLS.lock.json. The Agent tool is not available to this lead, so the five checks ran in one context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** At-risk hours left is a device-derived upper bound; an earlier rescue deadline is overstated, while the copy states it as fact — `apps/mobile/features/streak/view.ts:30` (riskHoursLeft, file lines 30-41) — Confidence: 90/100
  - Why: the zero-context member raised it; second opinion A and the fidelity check note the same. The code counts only locked weeks to their end, clamped to 24. Documented as DECISIONS W8 decision 1. Deferred, contract-change: an API deadline field makes it exact.
- **F-m2 (RT2):** While at risk, the weeks load only after the stats, so the chip and screen 18 can first show 24 hours and then the real figure — `apps/mobile/features/streak/useStreakView.ts:17` — Confidence: 80/100
  - Why: confirmed from the code (useCurrentWeek is enabled only once atRisk is true). On Today the current week is usually cached by ThisWeek under the same key, so the jump shows mostly on a cold open of /streak.
- **F-m3 (RT3):** The pact profile keeps its placeholder building band with 0 weeks while Today and screen 18 show the server state — `docs/DECISIONS.md:633` — Confidence: 85/100
  - Why: confirmed; recorded as W8 open decision 3 for David. The pact profile is not in this slice's named screens.
- **F-m4 (RT8):** No test ties the client STREAK_STATES to the server StreakState enum in domain/streak.py — `apps/mobile/lib/api/stats.test.ts:59` — Confidence: 85/100
  - Why: test lens. The contract types streak_state as a string. A new server state passes every mobile test and then shows the error with Retry for ever. The enum is at services/api/cotraining/domain/streak.py:29-34. A drift test as rules.test.ts already does for settings.py would close it.
- **F-m5 (RT9):** A Today test title promises the outside-the-pact case, but its body covers only a locked week — `apps/mobile/features/today/TodayScreen.test.tsx:432` — Confidence: 90/100
  - Why: test lens; confirmed at lines 432-439. The 404 test at line 441 does not assert the absence of recap-link.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 469.5, pinned always) ran; security dropped (score 0, no critical path). Total 1454.9, budget 5, not small, no fallback.
Findings log: written

The lead re-verified each member claim against its cited line. No member raised a BLOCK. One second-opinion claim failed its fact-check and is dismissed (RT15). The lead found nothing further at confidence 80 or more.

- RT1 | SUGGEST | deferred | contract-change | af-reviewer | zero-context | apps/mobile/features/streak/view.ts:30 | At-risk hours left are clamped to 24 and counted to the week end, so an earlier rescue deadline is overstated while the copy states it as fact
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/streak/useStreakView.ts:17 | While at risk the weeks load after the stats, so the chip and screen 18 first show 24 hours left and then jump to the real figure
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:633 | The pact profile keeps its placeholder building band while Today and screen 18 show the server state, so one user can see two states at once
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/api/stats.ts:72 | The forfeit guard does not check the id the recap screen uses as its list key, although the contract requires it
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/view.ts:39 | A succeeded week whose recap streak is null reads as reached 0 weeks, and no test covers that case
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/streak/TodayStreak.tsx:51 | The chip link label names the state and the weeks but not the hours left while at risk
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/PlanScreen.tsx:247 | Plan week now reads the previous week on every mount for the recap link, one extra request shared with the key Today uses
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/api/stats.test.ts:59 | No test ties the client streak states to the server StreakState enum, so a new server state passes every test and shows the error for ever
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/today/TodayScreen.test.tsx:432 | The test title names the outside-the-pact case but the body covers only a locked week before
- RT10 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/recap/RecapScreen.test.tsx:69 | The recap screen mocks return the raw fixture and skip the recap shape guard, unlike the streak tests
- RT11 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/pact/routes.test.tsx:408 | Negative control c also turned two unrelated route tests red that passed on a rerun: possible order dependence, not investigated
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/components/CameraLivePill.routes.test.tsx:243 | The camera-live route test does not fail when the streak route is unguarded; the guard is covered by the pact routes test instead
- RT13 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/streak/view.ts:13 | At-risk hours left is a device-derived upper bound because the API serves no deadline, documented as W8 decision 1
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/recap/RecapLink.tsx:20 | Only the week before the current one is linked from Today and Plan week, not every closed week, documented as decision 4
- RT15 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/features/recap/RecapScreen.tsx:107 | necessity: drop the week read and gate on the recap status; dismissed, the task forbids asking for an open week recap and the negative control asserts it
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/streak/view.ts:25 | Hours left counts only locked weeks, so an open rescue window shorter than the week end is overstated; an API field would make it exact
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/recap/RecapScreen.tsx:98 | A week inside the pact with no row reads as not closed rather than not found; safe, and the open-week rule holds
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/recap/view.ts:46 | A succeeded week whose recap streak is null shows a misleading count of 0 instead of a shape error
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/recap/RecapLink.tsx:20 | A week the server settles while Today stays mounted shows no recap link until the week is read again

Fact-checks: RT15's premise (the recap answer carries its own status) holds, but the change it proposes would ask the API for an open week's recap, which the task's closed-week rule and the RecapScreen test's negative control forbid, so it is dismissed. RT17 was checked against services/api/cotraining/app/planning/commands.py:266-275: a Monday outside the pact is a 404 and reads as not found (RecapScreen.tsx:113); a Monday inside the pact is served as a week, so a week with no settled row reads as not closed, which is safe. RT4 was checked against the contract (packages/contracts/src/schema.d.ts:852-866, id required). RT18 cites a line inside the MemberLine type; the claim holds at view.ts:39 (the same as RT5).

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Below 50 is omitted.)

- The recap renders a failed week as the lost chip with 0 weeks — `apps/mobile/features/recap/RecapScreen.tsx:164` — Confidence: 55/100 — domain/streak.py next_streak makes a failure reset to 0, so it is correct today; it would read wrong only if a rescue ever kept a failed week's streak.

## Documented Deviations (not findings)

- useStreakView.ts added outside the plan's file list — Rationale: one shared read for screen 18 and the chip, and no import cycle between plan and streak queries.
- fixtures.ts also gained forfeit() — Rationale: a typed synthetic forfeit for the recap and stats tests.
- The reschedule invalidation test now counts week-key calls — Rationale: Step 3.2 adds two invalidations per mutation; the behaviour under test is unchanged.
- The stats and recap hooks also skip retry on a shape error — Rationale: an unknown state will not change on retry, and negative control 1 asserts the error at once.
- Skeleton variant card on screen 18 — Rationale: the pact Skeleton has no chip variant.
- Catalogue key names differ from the plan list — Rationale: the plan left them to the screens, and the catalogue test makes every key used.
- Negative control c turned the guard test red but not the camera-live test — Rationale: that test checks the pill on each route, not the guard; deleting the route file reds its enumeration instead.
- No member reliability on the recap — Rationale: the task names sessions, streak change, XP and forfeit.

## Outstanding (not findings)

- Danish copy native read of the streak and recap blocks in apps/mobile/lib/i18n/da.ts — from changes log, Manual verification (pending human): David.
- Simulator walk-through of the chip, each band state, the recap layout and reduced motion — from changes log, Manual verification (pending human): David.
- DECISIONS W8 open decisions 1 to 5 (hours-left bound, empty rule, profile placeholder band, link placement, milestone per mount) — taken unattended on the plan's recommendation; David may override.
- Expect a rebase against wp5-rescue-mobile in TodayScreen.tsx, PlanScreen.tsx, both catalogues, apps/mobile/AGENTS.md and docs/DECISIONS.md; a resolved conflict that changes this slice's lines voids the seal and needs a re-review.

## Validation Re-run (if performed)

The five checks: plan coverage holds (every plan step is [x] in the changes log's Plan step status, plus the added Step 4.9). Research fidelity holds: the review commit equals the research commit (4b99ebc), so no citation drifted; spot-checked domain/pact_week.py:31-38 (WeekStatus, TERMINAL), domain/streak.py:29-34 (StreakState, five members) and the planning week read. The selected approach (Alternative A, the hours as an upper bound; the closed-week rule in the screen) is what was built. Conventions hold: lint and typecheck are clean, route files only re-export, strings in their own catalogue blocks, tokens and shared components used. Scope holds: `git diff 4b99ebc --stat -- services packages infra apps/web` is empty.

- `node scripts/check.mjs` (run by the lead in the worktree, slice staged) — pass, exit 0: `check: all 18 steps ok (--fast)`; pytest 1627 passed, 208 skipped (no ct_owner collision); mobile jest 74 suites, 1121 passed, 0 failed; mobile lint and typecheck ok; web lint, typecheck, test and build ok. The tree was unchanged after the run.
- Negative controls: not re-run by the lead; the changes log records all three with their failing test names and the restore checks, and the test lens and the zero-context member found the iterated tests that make them fail.

## Follow-Up Work

### Deferred from scope (planned)

- Best-snap block and shareable image on the recap — Source: D6 and DECISIONS W8 decision 7 (W15 wp6-mobile-recap).
- An exact at-risk deadline — Source: research Alternative C (an API field; services is outside this slice).

### Discovered during review (new)

- A drift test between the client STREAK_STATES and the server StreakState enum (RT8) — Reason: a new server state would show the error for ever, Severity: Minor.
- Fix the Today test title or add the 404 no-link assertion (RT9) — Reason: the title promises a case the body does not test, Severity: Minor.
- Check the forfeit id in the recap guard, and decide what a succeeded week with a null streak shows (RT4, RT5) — Reason: guard completeness, Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
