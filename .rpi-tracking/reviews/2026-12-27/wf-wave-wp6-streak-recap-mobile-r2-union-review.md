<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile-r2 | agent: union-review:wp6-streak-recap-mobile-r2 -->
# Review: union review of wave wf-wave-wp6-streak-recap-mobile-r2 (one slice, wp6-streak-recap-mobile-r2, integrated onto cotraining main)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-streak-recap-mobile-r2-plan.md` (in worktree C:/dev/af-wt/wp6-streak-recap-mobile-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp6-streak-recap-mobile-r2-changes.md` (same worktree)
**Research:** `.rpi-tracking/research/2026-12-27/wp6-streak-recap-mobile-r2-research.md` (same worktree)
**Slice review:** `.rpi-tracking/reviews/2026-12-27/wp6-streak-recap-mobile-r2-review.md` (same worktree), Complete, 0 critical, 0 major, 3 minor
**Reviewed at commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 (cotraining main, equal to the research commit), with the slice staged and uncommitted on top
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The wave has one slice, so there is no slice-versus-slice overlap inside the wave. The integration surface is the slice against what main landed beside it: wp5-rescue-mobile (bc9880e) on the mobile side and wp6-projections-stats-api-r3 (562e340) on the API side. I diffed the slice from d5c9e20 (`git -C C:/dev/af-wt/wp6-streak-recap-mobile-r2 diff --cached d5c9e20`, 37 files outside the tracking directory, all under `apps/mobile` plus one section of `docs/DECISIONS.md`). I read every shared file the rescue slice also edits: `app/_layout.tsx`, `features/checkin/queries.ts`, `features/plan/queries.ts`, `features/plan/PlanScreen.tsx`, `features/today/TodayScreen.tsx`, both catalogues, `lib/testing/fixtures.ts`, `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`. I checked the recap and streak reads against the landed stats service in `services/api/cotraining/app/stats/service.py`. One integration defect is minor, and nothing blocks landing.

Rules read: the cotraining worktree's `CLAUDE.md` and `AGENTS.md`, and `apps/mobile/AGENTS.md`. I read the skill texts in the platform: rpi-review `v1.0.8 | 1e94c1dec59a` and rpi-conventions `v1.1.13 | 67c025802547`. Both equal SKILLS.lock.json, and the preloaded rpi-conventions copy carries the same header.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** main's rescue claim does not refresh the stats this slice added. Today's streak chip can therefore show the state from before a claim — `apps/mobile/features/rescue/queries.ts:26` — Confidence: 85/100
  - Why: an integration check across the two slices. This slice made every command that moves the stats also invalidate `['stats', pactId]` and `['recap', pactId]` (`features/checkin/queries.ts`, `features/plan/queries.ts`; W8 wp6-streak-recap-mobile decision 11; `features/streak/queries.ts:3`). Main's `useRescueSession`, which landed beside it, still invalidates only the plan and session keys (`features/rescue/queries.ts:26-29`), and `features/rescue/queries.test.tsx` asserts nothing about stats. A claim does move the server's `streak_state`. In `services/api/cotraining/app/stats/service.py` (the `_owed` read, around lines 180-193), an unclaimed miss contributes its open rescue deadline. A claimed rescue row contributes the later of the week end and its window instead. `at_risk` can flip as a result (`domain/streak.py` `_at_risk`). The app configures no `staleTime`, refetch interval or focus refetch. Today stays mounted under the pushed `/rescue/[session]` screen, so after a header back its `TodayStreak` keeps the cached state until the next verdict or a remount. A closed week's recap is not affected, because week close waits out every rescue window. A verified rescue goes through the check-in approve command, which already invalidates both keys.
  - Recommended action: in a later slice (the same file ownership, `apps/mobile`), have `useRescueSession`'s `onSettled` also invalidate `statsKey(pactId)`, add the assertion to `features/rescue/queries.test.tsx`, and name the rescue claim in decision 11. It is a one-file fix plus a test. It is left minor, like the slice review's three minor findings, because the stale state is transient and the server stays the source of the state.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: union review, run by the lead alone)
Fidelity: NOT_RUN (reason: union review; the slice review's fidelity check was aligned)
Second opinion A: NOT_RUN (reason: union review)
Second opinion B: NOT_RUN (reason: union review)
Lenses: none picked for the union review; I read the test and integration edges myself
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/features/rescue/queries.ts:26 | The rescue claim from main invalidates only plan and session keys, so the stats this slice reads stay stale after a claim that moves the server streak state

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The rescue screen's "back to Today" key calls `router.replace('/')` (`apps/mobile/features/rescue/RescueScreen.tsx:219`). That path may mount a fresh Today, which refetches the stats on mount and so hides F-m1 on it. The header-back path does not — `apps/mobile/features/rescue/RescueScreen.tsx:219` — Confidence: 60/100 — I did not exercise expo-router's replace semantics on this stack.

## Documented Deviations (not findings)

- The slice review's documented deviations (NC1 in `components/PactBand.tsx`, NC4c as an import, the single-row `it.each`, the header sentence in `features/streak/view.ts`) stand as recorded there.

## Outstanding (not findings)

- The slice review's two manual checks remain open: the English "N of M approved" line on screen 20, and the Danish native read of the recap block (UX-SPEC 11). Both come from changes log §Manual verification (pending human).
- The slice review's three minor findings (its F-m1 to F-m3) are carried to a later slice.
- Landing on the cotraining main is David's A10 action, after the review and union-review seals verify.

## Validation Re-run (if performed)

- In `apps/mobile` of the slice worktree, with the slice staged: `npx jest features/rescue features/streak features/recap features/today features/plan features/checkin features/pact/routes components/CameraLivePill.routes components/modal-guard lib/i18n lib/api/stats` — pass, 27 suites, 509/509. I did not rerun the full `node scripts/check.mjs`. The slice review ran it green in this tree (18/18 steps), and its pytest leg uses the shared local Postgres, where one DB-test run at a time applies.
- After the run, `git -C C:/dev/af-wt/wp6-streak-recap-mobile-r2 diff --stat` was empty: the run changed nothing.
- I checked these integration points by reading:
  - The `hasPact` guard holds `rescue/[session]`, `streak` and `recap/[week]` once each (`app/_layout.tsx`).
  - Today renders `RecapLink` directly above main's `WeekProgress` with rescues, and Plan week puts `RecapLink` above main's week section, so the rescue rows are intact.
  - The recap's `counted` (verified plus `rescuedOf`) equals main's `weekProgress` sum (`features/checkin/verdict.ts`, verified or rescued). It also matches the server recap, which counts `verified` and `rescued` as disjoint session statuses (`app/stats/service.py`, `week_recap`), so nothing counts twice.
  - One `RESCUE_WINDOW_HOURS` mirror remains (`features/rescue/rules.ts`), read by `features/streak/view.ts`.
  - The two slices' `DECISIONS.md` sections are separate and in wave order (W8 wp5-rescue-mobile, then W8 wp6-streak-recap-mobile, items 1-13), with no edit to the rescue section.
  - Nothing changed under `services`, `packages`, `infra` or `apps/web`.

Five checks, as they apply to a union review:
- Plan coverage: every r2 step is `[x]` in the changes log, as the slice review confirmed.
- Research fidelity: the cited `rescue/rules.ts`, `verdict.ts` `weekProgress` and `stats.ts` `rescuedOf` resolve at d5c9e20, which equals the research commit.
- Conventions: one mirror per setting, and copy by interpolation.
- Validation: green.
- Scope: `apps/mobile` and the slice's own DECISIONS section only.

## Follow-Up Work

### Deferred from scope (planned)

- Round 1's remaining minor findings, the pact profile's placeholder band, and an API deadline field for exact at-risk hours. Source: plan §Out of Scope.

### Discovered during review (new)

- Invalidate the pact stats on a rescue claim, with a test and a line in decision 11 (F-m1). Reason: an integration gap between wp5-rescue-mobile and this slice. Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
