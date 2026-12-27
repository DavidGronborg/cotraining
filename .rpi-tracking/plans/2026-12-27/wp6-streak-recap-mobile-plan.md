<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile | agent: plan:wp6-streak-recap-mobile -->
# Implementation Plan: wp6-streak-recap-mobile (screen 18 Streak, screen 20 Week recap, Today's chip)

**Research:** `.rpi-tracking/research/2026-12-27/wp6-streak-recap-mobile-research.md`
**Date:** 2026-12-27
**Task kind:** new - no screen 18 or 20 exists at 4b99ebc (research §Start Gates)
Recurrence verdict: DOWN - the class "a server streak_state or week status the app draws wrongly or not at all" goes down by a shape guard that rejects unknown states plus a compile-checked closed inventory with one test per member

Repository: the worktree `C:/dev/af-wt/wp6-streak-recap-mobile` of `C:/dev/cotraining` (branch `run/wp6-streak-recap-mobile`, base 4b99ebc). Every path below is relative to it. Commands come from its `CLAUDE.md`. Unattended run: the research's five open decisions are taken on its recommendations (below), and the Agent tool is not available to this planner, so the plan was cut in one context.

## Overview

Add screen 18 `/streak` and screen 20 `/recap/[week]` to the mobile app on the manual path, reading the landed stats and recap endpoints, and wire Today's StreakChip and a closed week's recap link on Today and Plan week.

## Objectives

### User Requirements

- "screen 18 /streak and screen 20 /recap/[week] on the manual path, from the stats and recap endpoints." — Source: task
- "Streak: every streak_state the server returns (building, at risk with the hours left, rescued, lost 'Nobody's fault', milestone) through the landed streak components; empty 'Your streak starts with your first week together.'; skeleton; error with Retry." — Source: task; UX-SPEC row 18 (research item 22)
- "Recap: reachable only for a closed week; sessions, streak change, XP and forfeit as the API returns them; no snaps pre-gate (D6), so no best-snap block (leave a documented gap, not a placeholder image); skeleton; error with Retry." — Source: task; UX-SPEC row 20 (research item 23)
- "Today's StreakChip reads the server's streak_state and links to /streak; a closed week on Today or Plan week links to its recap." — Source: task
- "Typed calls in lib/api and TanStack Query; shared components and tokens; the camera-live pill stays mounted; every new route under the modal guard and the camera-live route test." — Source: task
- "All strings in da and en in their own catalogue block; the copy catalogue test stays green." — Source: task
- File ownership: apps/mobile and a new `W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)` section in docs/DECISIONS.md; never services/, packages/, infra/, apps/web. — Source: task
- Bounds (D6): synthetic only; no secrets, ids or keys; no cloud, git remote, camera, push, media, realtime or eas. — Source: task
- Verification: `node scripts/check.mjs` exits 0 with the slice staged; the three negative controls. — Source: task

### Derived Objectives

- Guard `streak_state` to the five values on the client, since the contract types it `string`. — Derived from: research Assumptions, item 12
- "Closed week" = week `status` in `succeeded | failed`; recap call disabled until the week read says so. — Derived from: research Assumptions, items 4, Alternative D
- Hours left for `at_risk` is a device-derived upper bound clamped to `1..STREAK_RISK_HOURS` (Open Decision 1). — Derived from: research item 5, Alternative A
- Verdict and plan mutations also invalidate `['stats', pactId]` and `['recap', pactId]`. — Derived from: research Plan notes "Query keys"
- Keep Today edits small and catalogue blocks between `pact` and `cast` to soften the rebase with `wp5-rescue-mobile`. — Derived from: research items 20, 21; task

## Root Cause and Fix

N/A - new feature; no defect to remove.

## Context

### Files this plan touches

- `apps/mobile/lib/api/stats.ts` — add: `getPactStats`, `getWeekRecap`, `asPactStats`, `asWeekRecap`, `statsErrorKind`, `STREAK_STATE_VALUES` guard
- `apps/mobile/lib/api/stats.test.ts` — add
- `apps/mobile/lib/testing/fixtures.ts` — modify: add `pactStats()` and `weekRecap()` synthetic fixtures
- `apps/mobile/features/streak/rules.ts` — add: `STREAK_RISK_HOURS` 24, `RESCUE_WINDOW_HOURS` 24
- `apps/mobile/features/streak/rules.test.ts` — add: drift test against `services/api/cotraining/settings.py` (read only)
- `apps/mobile/features/streak/view.ts` — add: pure `streakView(stats, weeks, tz, now)` to `{kind:'empty'} | {kind:'band', props: StreakProps}` and `hoursLeft`
- `apps/mobile/features/streak/view.test.ts` — add
- `apps/mobile/features/streak/queries.ts` — add: `statsKey`, `usePactStats`
- `apps/mobile/features/streak/StreakScreen.tsx` — add: screen 18
- `apps/mobile/features/streak/StreakScreen.test.tsx` — add
- `apps/mobile/features/streak/TodayStreak.tsx` — add: the chip as a 44pt `Pressable` link to `/streak`
- `apps/mobile/features/streak/TodayStreak.test.tsx` — add
- `apps/mobile/features/recap/view.ts` — add: `isClosedWeek`, `parseWeekParam`, `streakChange`, `recapView`
- `apps/mobile/features/recap/view.test.ts` — add
- `apps/mobile/features/recap/queries.ts` — add: `recapKey`, `pactRecapKey`, `useWeekRecap(pactId, weekStart, enabled)`
- `apps/mobile/features/recap/RecapScreen.tsx` — add: screen 20
- `apps/mobile/features/recap/RecapScreen.test.tsx` — add
- `apps/mobile/features/recap/RecapLink.tsx` — add: "Last week's recap" row, rendered only for a closed week
- `apps/mobile/features/recap/RecapLink.test.tsx` — add
- `apps/mobile/app/streak.tsx` — add: re-export
- `apps/mobile/app/recap/[week].tsx` — add: re-export
- `apps/mobile/app/_layout.tsx` — modify: two `Stack.Screen` entries in the `hasPact` group, header comment
- `apps/mobile/features/today/TodayScreen.tsx` — modify: `:182` placeholder band to `TodayStreak`; `RecapLink` in `ThisWeek` from `previous`
- `apps/mobile/features/today/TodayScreen.test.tsx` — modify: `lib/api/stats` mock, chip and link cases
- `apps/mobile/features/plan/PlanScreen.tsx` — modify: `useWeek(prev)` read and `RecapLink` at the top of the list
- `apps/mobile/features/plan/PlanScreen.test.tsx` — modify: link present for a closed previous week, absent otherwise
- `apps/mobile/features/plan/queries.ts` — modify: plan mutations also invalidate stats and recap keys
- `apps/mobile/features/checkin/queries.ts` — modify: `useCommand` `onSettled` also invalidates stats and recap keys
- `apps/mobile/features/pact/routes.test.tsx` — modify: stats mock; `/streak` and `/recap/<week>` absent without a pact, present with one
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify: stats mock; `/streak` and `/recap/synthetic-1` in the named-route list
- `apps/mobile/lib/i18n/en.ts`, `apps/mobile/lib/i18n/da.ts` — modify: new `streak` and `recap` blocks between `pact` and `cast`
- `apps/mobile/AGENTS.md` — modify: Layout rows for `features/streak`, `features/recap`, `lib/api` stats, `app/` routes
- `docs/DECISIONS.md` — modify: new section `## W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)` before `## David's decisions`
- `.rpi-tracking/changes/2026-12-27/wp6-streak-recap-mobile-changes.md` — add (implementer's log)
- Read only: `components/PactBand.tsx`, `components/streak-motion.tsx`, `components/modal-guard.test.ts`, `components/metrics.ts`, `lib/api/planning.ts`, `lib/api/http.ts`, `features/plan/week.ts`, `features/plan/useNow.ts`, `features/checkin/verdict.ts`, `features/pact/Skeleton.tsx`, `lib/i18n/catalogues.test.ts`, `packages/contracts/` (generated types), `services/api/cotraining/http/stats.py`, `services/api/cotraining/settings.py`, `services/api/cotraining/domain/streak.py`, `services/api/cotraining/domain/pact_week.py`

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md` — route files only re-export screens; a pact route sits under the `hasPact` guard; calls typed, shape-guarded, through `authed`; tokens from `lib/tokens` and `components/metrics.ts`; no icon library, no emoji, no image; no `Modal` or modal `presentation`.
- `lib/i18n/catalogues.test.ts` (DECISIONS wp8-copy-catalogue) — every key in both catalogues, same placeholders, used by non-test code, no JSX text or literal labels.
- UX-SPEC 11 (copy: sentence case, banned words, numbers by interpolation) and 12 (44pt targets).
- `features/pact/rules.ts` pattern — numbers mirrored from `settings.py` with a drift test that folds `\r\n`.

### External dependencies

- None new. TanStack Query, expo-router, jest-expo, React Native Testing Library are already installed by `npm ci`; no package.json or lockfile change.

## Adjacent Code

- `components/PactBand.tsx:23-41` (`StreakProps`, `STREAK_STATES`, `PactBand`, `StreakChip`) — read, not changed: the screens feed it; changing the prop type is Alternative B, rejected.
- `features/pact/PactProfileScreen.tsx:215` — keeps its placeholder `PactBand state="building" weeks={0}` (Open Decision 3); its tests assert it.
- `features/today/TodayScreen.tsx:62-67` (`useCurrentWeek`, `useWeek(prevStart)`) — reused for the recap link; no new endpoint.
- `features/plan/queries.ts:22` `weekKey` — Plan week's new `useWeek(prev)` shares Today's cache key.
- `features/checkin/queries.ts:36-48` and `features/plan/queries.ts` mutations — change: add stats and recap invalidation, since a verdict or plan moves XP and the state.
- `app/_layout.tsx:77-92` `useForgetOnSignOut` — unchanged: clearing the whole cache covers the new keys.
- `wp5-rescue-mobile` (parallel slice) edits Today, Plan week, catalogues, AGENTS.md — not this slice's code; conflict expected on rebase, resolve by keeping both sides.

## Simplest Version Considered

The smallest change: one stats call, screen 18 mapping `streak_state` straight to `PactBand`, screen 20 rendering the recap, two routes. This plan adds: (1) a shape guard that rejects an unknown `streak_state`, because the contract types it `string` and the task's negative control requires an unmapped state to fail; (2) a client-side closed-week rule with the recap call disabled, because the API returns an open week too and the task forbids reaching it; (3) a device-derived hours-left bound, because `PactBand` requires `hoursLeft` for `at_risk` and the API serves none; (4) cache invalidation, so the chip does not go stale after a verdict. Everything else (forfeit ledger, profile band, best snap) stays out.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install dependencies in the worktree root: `npm ci` and `uv sync --project services/api`
  - Why: research intro (no node_modules); CLAUDE.md Commands
  - Success: both exit 0
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 0.2: Baseline the mobile checks before any edit: `npm test -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm run lint -w @cotraining/mobile`; record the counts in the changes log
  - Why: characterisation before behaviour changes (platform rule 2); research Plan notes
  - Success: all green, counts recorded
  - Validation: the three commands

### [ ] Phase 1: API calls, fixtures and rules

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `apps/mobile/lib/api/stats.ts` mirroring `lib/api/planning.ts:20-48`: types `PactStats`, `WeekRecap` from `components['schemas']` (`PactStatsResponse`, `WeekRecapResponse`); `StreakState` re-exported from `components/PactBand.tsx` type; `asPactStats` throws `ApiError('shape', …)` unless every required field is present and `streak_state` is in `STREAK_STATES`; `asWeekRecap` checks `week_start`, `status`, `xp`, `members[]`, `forfeits[]` and reads `rescued ?? 0`; `getPactStats(baseUrl, bearer, pactId)` = GET `/v1/pacts/{id}/stats`; `getWeekRecap(baseUrl, bearer, pactId, weekStart)` = GET `/v1/pacts/{id}/weeks/{weekStart}/recap`, ids `encodeURIComponent`-ed; `statsErrorKind(err)` returning `network | unavailable | not-found | shape | other`
  - Why: research items 1, 2, 4, 6, 12; task "typed calls in lib/api"
  - Success: file compiles; no 409 branch (the endpoints have none)
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.2: Add `apps/mobile/lib/api/stats.test.ts`: URL and bearer per call (fetch fake); each of the five states accepted; `'frozen'` rejected as `shape`; missing field rejected; `rescued` absent reads 0; 404 maps to `not-found`, 503 to `unavailable`
  - Why: task negative control 1 (guard half); research Plan notes
  - Success: test passes; deleting a state from the guard fails a case
  - Validation: `npm test -w @cotraining/mobile -- lib/api/stats`
- [ ] Step 1.3: Add `pactStats(overrides)` and `weekRecap(overrides)` to `apps/mobile/lib/testing/fixtures.ts` with the file's fixed synthetic ids (`user-synthetic-*`) and a synthetic forfeit text
  - Why: research item 8
  - Success: fixtures typed as the contract types
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.4: Add `apps/mobile/features/streak/rules.ts` (`STREAK_RISK_HOURS = 24`, `RESCUE_WINDOW_HOURS = 24`, header comment as `features/pact/rules.ts:1-5`) and `rules.test.ts` reading `settings.py` with `\r\n` folded (pattern `features/checkin/rules.test.ts:1-20`)
  - Why: research Conventions "numbers from a rules.ts mirror"; item 5
  - Success: drift test passes; changing a value here fails it
  - Validation: `npm test -w @cotraining/mobile -- features/streak/rules`

### [ ] Phase 2: Pure view models

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `apps/mobile/features/streak/view.ts`: `streakView(stats, weeks: Week[], tz, now)` returns `{kind:'empty'}` when `stats.streak === 0 && stats.streak_state === 'building'` (Open Decision 2), else `{kind:'band', props}` where `props` is `{state, weeks: stats.streak}` plus, for `at_risk`, `hoursLeft = riskHoursLeft(weeks, tz, now)`; `riskHoursLeft` takes the earliest future end of a `locked` week (`localToInstant(nextWeekStart(week_start), 0, tz)`, `features/plan/week.ts:67-96`), or, past that end, the end plus `RESCUE_WINDOW_HOURS`; `ceil` to hours and clamp to `1..STREAK_RISK_HOURS`; no week readable gives `STREAK_RISK_HOURS`. A `switch` over `StreakState` with a `never` default so a new state fails compile
  - Why: research Alternative A, items 5, 12, 16; Open Decisions 1, 2
  - Success: pure, `now` passed in, no clock read
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.2: Add `apps/mobile/features/streak/view.test.ts`: one case per member of `STREAK_STATES` (iterated, so a new state with no branch fails); empty rule; hours clamp at 1 and 24; rescue-window case; no-week case; a DST-crossing week in a synthetic zone
  - Why: task negative control 1 (view half)
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/streak/view`
- [ ] Step 2.3: Add `apps/mobile/features/recap/view.ts`: `isClosedWeek(status)` true only for `succeeded | failed` (`domain/pact_week.py:31-38`); `parseWeekParam(raw)` returns a `YYYY-MM-DD` Monday or `null` (so `synthetic-1` is `null`); `streakChange(recap)` returns `{kind:'reached', weeks}` for succeeded, `{kind:'ended'}` for failed (no "before" value, item 2); `recapView(recap, myId)` orders members me first and maps `target | verified | missed | rescued ?? 0 | reliability`, forfeits as `{debtorIsMe, text}` with no amount
  - Why: research items 2, 3, 4, 18; task "reachable only for a closed week"
  - Success: pure
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.4: Add `apps/mobile/features/recap/view.test.ts`: `planning` and `locked` are open, `succeeded` and `failed` closed, an unknown status is open; `parseWeekParam` accepts a Monday, rejects `synthetic-1`, a Tuesday and a malformed date; streak change both ways
  - Why: task negative control 2 (rule half)
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/recap/view`

### [ ] Phase 3: Queries and catalogue

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/features/streak/queries.ts` (`statsKey = (pactId) => ['stats', pactId]`, `usePactStats(pactId, enabled)` through `authed`, no retry on `not-found`) and `apps/mobile/features/recap/queries.ts` (`pactRecapKey = (pactId) => ['recap', pactId]`, `recapKey = (pactId, week) => ['recap', pactId, week]`, `useWeekRecap(pactId, weekStart, enabled)`, same retry rule), pattern `features/plan/queries.ts:19-45`
  - Why: research items 7, Plan notes "Query keys"
  - Success: keys hold ids and a date only
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.2: In `apps/mobile/features/checkin/queries.ts` `useCommand` `onSettled` and in each mutation `onSuccess` of `apps/mobile/features/plan/queries.ts`, also invalidate `statsKey(pactId)` and `pactRecapKey(pactId)`
  - Why: research Plan notes "Query keys"
  - Success: existing query tests still pass; one added case in `features/plan/queries.test.tsx` asserts the stats key is invalidated after `usePutPlan`
  - Validation: `npm test -w @cotraining/mobile -- features/plan/queries features/checkin`
- [ ] Step 3.3: Add `streak` and `recap` blocks between `pact` and `cast` in `apps/mobile/lib/i18n/en.ts` and `da.ts`, with the same keys and placeholders: `streak.title`, `streak.empty` ("Your streak starts with your first week together."), `streak.error` ("Couldn't load the streak."), `streak.offline`, `streak.linkLabel` (chip link a11y label, `{{state}}` interpolated), `streak.milestoneNote` if the screen needs one; `recap.title` (`{{week}}`), `recap.notClosed`, `recap.notFound`, `recap.error` ("Couldn't load the recap."), `recap.offline`, `recap.sessions`, `recap.member` (`{{name}}`), `recap.verified`/`missed`/`rescued`/`target` with `_one/_other` plurals where counted, `recap.streakReached_one/_other` (`{{count}}`), `recap.streakEnded` (neutral, no blame), `recap.xp` (`{{xp}}`), `recap.forfeits`, `recap.forfeitOwed` (`{{name}}`, `{{text}}`), `recap.noForfeit`, `recap.link` ("Last week's recap"). Reuse `pact.state.*`, `pact.weeks`, `pact.hoursLeft`, `loading`, `retry`. Danish native, sentence case, no banned words, numbers by interpolation (UX-SPEC 11)
  - Why: task "all strings in da and en in their own catalogue block"; research items 19, 20
  - Success: `catalogues.test.ts` green once the screens use every key (Phase 4); no key left unused
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n` (after Phase 4)

### [ ] Phase 4: Screens, link components and routes

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `apps/mobile/features/streak/StreakScreen.tsx`: `ScreenHeader` with `streak.title`; reads `useCurrentPact`, `usePactStats(pact.id)`, `useCurrentWeek(pact.id)` and `useWeek(prev)` for the hours bound, `useNow()`; states: skeleton (`Skeleton variant="chip"` or `card` from `features/pact/Skeleton.tsx`, `testID="streak-loading"`), error with Retry (`testID="streak-error"`, offline line on `network`), empty (`testID="streak-empty"`, `streak.empty`), band (`PactBand` with `streakView` props, `testID="streak-<state>"` wrapper); no `Modal`; header comment records the hours-bound gap
  - Why: task Streak line; research items 12, 22, 24
  - Success: renders each state
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 4.2: Add `apps/mobile/features/streak/StreakScreen.test.tsx`: iterate `STREAK_STATES`, each yields `streak-<state>` and its `pact.state.*` words (at risk with hours from a fixed `now`); a stats answer with `streak_state: 'frozen'` (the guard rejects it) shows `streak-error` with Retry and no band; empty; skeleton while pending; Retry refetches
  - Why: task negative control 1
  - Success: passes; removing a state's branch or guard entry fails a case
  - Validation: `npm test -w @cotraining/mobile -- features/streak`
- [ ] Step 4.3: Add `apps/mobile/features/streak/TodayStreak.tsx` and test: a `Pressable` (min `MIN_TARGET` 44pt, `accessibilityRole="link"`, label `streak.linkLabel`) around `StreakChip` with the `streakView` props, `router.push('/streak')`; pending renders the chip skeleton; error renders nothing extra but a small Retry (UX-SPEC row 18 error) ; empty renders the chip as `building` 0 weeks (the empty line belongs to screen 18)
  - Why: task "Today's StreakChip reads the server's streak_state and links to /streak"; research items 12, 13
  - Success: test asserts the state from the server, press pushes `/streak`, target >= 44
  - Validation: `npm test -w @cotraining/mobile -- features/streak/TodayStreak`
- [ ] Step 4.4: Add `apps/mobile/features/recap/RecapScreen.tsx`: reads `useLocalSearchParams().week`, `parseWeekParam`; a `null` param shows `recap-not-found` with no call; else `useWeek(pact.id, week)`; pending shows `recap-loading`; week 404 shows `recap-not-found`; week open shows `recap-not-closed` (`recap.notClosed`) and `useWeekRecap` stays disabled; closed enables `useWeekRecap`; recap pending `recap-loading`, error `recap-error` with Retry; content: sessions per member (`recapView`), streak change (`StreakChip` with `building`/`lost` by `streakChange` plus the line), XP, forfeits plainly (no amount), no best-snap block; header comment names the best-snap gap (D6, W15 `wp6-mobile-recap`); no `Modal`, no image
  - Why: task Recap line; research items 2, 3, 4, 18, 23; Alternative D
  - Success: renders each state
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 4.5: Add `apps/mobile/features/recap/RecapScreen.test.tsx`: `getWeek` answering `planning` and `locked` shows `recap-not-closed`, no recap content and `getWeekRecap` not called; `succeeded` and `failed` call once and render sessions, streak change, XP and forfeit; `synthetic-1` shows not-found with neither call; error with Retry; skeleton; no `best-snap` testID and no `Image`
  - Why: task negative control 2
  - Success: passes; making `isClosedWeek` return true for `locked` fails a case
  - Validation: `npm test -w @cotraining/mobile -- features/recap`
- [ ] Step 4.6: Add `apps/mobile/features/recap/RecapLink.tsx` and test: props `{week?: Week}`; renders a 44pt `Pressable` link labelled `recap.link` to `/recap/<week_start>` only when `week` is defined and `isClosedWeek(week.status)`; else `null`
  - Why: task "a closed week on Today or Plan week links to its recap"; Open Decision 4
  - Success: present for succeeded/failed, absent for planning/locked/undefined
  - Validation: `npm test -w @cotraining/mobile -- features/recap/RecapLink`
- [ ] Step 4.7: Add `apps/mobile/app/streak.tsx` and `apps/mobile/app/recap/[week].tsx`, each a one-line comment plus `export { default } from …` (pattern `app/verify/[session].tsx`)
  - Why: research Conventions; item 9
  - Success: files exist
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 4.8: In `apps/mobile/app/_layout.tsx` add `<Stack.Screen name="streak" />` and `<Stack.Screen name="recap/[week]" />` inside `Stack.Protected guard={signedIn && hasPact}` and name both routes (screens 18 and 20) in the header comment of `Routes`
  - Why: task "every new route under the … guard"; research item 9
  - Success: the routes exist only with a pact
  - Validation: Step 5.3

### [ ] Phase 5: Wiring and route tests

<!-- parallelizable: false -->

- [ ] Step 5.1: In `apps/mobile/features/today/TodayScreen.tsx` replace `:182` `{pact.status === 'active' && <PactBand state="building" weeks={0} />}` with `{pact.status === 'active' && <TodayStreak pact={pact} />}`, drop the then-unused `PactBand` import, and in `ThisWeek` render `<RecapLink week={previous.data} />` once after the week header. No other Today change
  - Why: task Today wiring; research items 13, Plan notes "Parallel slice"
  - Success: diff in TodayScreen.tsx limited to these lines
  - Validation: `git -C C:/dev/af-wt/wp6-streak-recap-mobile diff --stat apps/mobile/features/today/TodayScreen.tsx`
- [ ] Step 5.2: Update `apps/mobile/features/today/TodayScreen.test.tsx`: `jest.mock('../../lib/api/stats', …)` with `getPactStats` resolving `pactStats()`; the existing `pact-band-block` assertions move to the chip (`streak-chip` present on an active pact, absent otherwise); add a case for a closed previous week showing the recap link and an open one hiding it
  - Why: research item 14
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/today`
- [ ] Step 5.3: In `apps/mobile/features/plan/PlanScreen.tsx` read `useWeek(pact.id, previousWeekStart(week.data.week_start))` (import from `features/checkin/verdict.ts`) and render `<RecapLink week={prev.data} />` at the top of the scroll content; update `PlanScreen.test.tsx` so the existing `getWeek` mock answers the previous week where needed, plus one present and one absent case
  - Why: task "Plan week links to its recap"; research item 15; Open Decision 4
  - Success: existing PlanScreen cases still pass, new cases pass
  - Validation: `npm test -w @cotraining/mobile -- features/plan`
- [ ] Step 5.4: In `apps/mobile/features/pact/routes.test.tsx` add the stats mock and four cases: `/streak` and `/recap/2027-03-22` land on the invite path without a pact (template `:191-206`), and render their screens with one (template `:242-262`)
  - Why: research item 9; task negative control 3
  - Success: passes; removing a `Stack.Screen` line from the guarded group fails a case
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes`
- [ ] Step 5.5: In `apps/mobile/components/CameraLivePill.routes.test.tsx` add the `lib/api/stats` mock and add `/streak` and `/recap/synthetic-1` to the `arrayContaining` named list (`:196-211`); the per-route pill render covers both with no other edit; `components/modal-guard.test.ts` is not edited
  - Why: research items 10, 11; task "camera-live pill stays mounted"
  - Success: the pill renders on both new routes; the modal guard stays green
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes components/modal-guard`

### [ ] Phase 6: Docs

<!-- parallelizable: false -->

- [ ] Step 6.1: Update `apps/mobile/AGENTS.md`: Layout rows for `features/streak` (screen 18, chip on Today, hours bound), `features/recap` (screen 20, closed-week rule, link), `lib/api` (stats calls), and the `app/` row's route list; one line each
  - Why: task file ownership; research item 21; platform rule 7
  - Success: rows present
  - Validation: `(manual verification)` read the diff
- [ ] Step 6.2: Add `## W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)` to `docs/DECISIONS.md` before `## David's decisions`, in the W7 sections' form ("Taken unattended on the plan's recommendation; David may override"): the five Open Decisions below, the closed-week rule and why it is client-side, the `streak_state` guard, the best-snap gap, the forfeit shown without amount and not settled, cache invalidation, catalogue block placement
  - Why: task; research Open Decisions
  - Success: section present with numbered decisions
  - Validation: `(manual verification)` read the diff

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp6-streak-recap-mobile add -A` of the slice paths only, never commit)
  - Commands: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, then `node scripts/check.mjs`
  - On `setting the password of role ct_owner failed (SQLSTATE XX000)` in pytest tests/db: a concurrent slice; wait a few minutes, rerun, record it in the changes log
- [ ] Step 7.2: Run the three negative controls by temporary patch, each restored with `git -C <worktree> checkout -- <file>` and the restore confirmed with `git diff`: (a) drop `milestone` from the `asPactStats` guard and from the `streakView` switch: `features/streak` and `lib/api/stats` tests fail; (b) make `isClosedWeek` return true for `locked`: `RecapScreen.test.tsx` fails; (c) remove `<Stack.Screen name="streak" />` from the guarded group: `routes.test.tsx` and the camera-live route test fail. Record each failing output in the changes log
- [ ] Step 7.3: Run `node scripts/secret-scan.mjs` and confirm no services/, packages/, infra/, apps/web path is in `git -C <worktree> status --short`
- [ ] Step 7.4: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 7.5: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- Every `streak_state` has a screen state and an unknown one fails the guard — Command: `npm test -w @cotraining/mobile -- features/streak lib/api/stats` — Traces to: task negative control 1
- An open week's recap is not reachable and its recap call is never made — Command: `npm test -w @cotraining/mobile -- features/recap` — Traces to: task negative control 2
- The new routes are guarded by `hasPact`, keep the camera-live pill mounted, and pass the modal guard — Command: `npm test -w @cotraining/mobile -- features/pact/routes components/CameraLivePill.routes components/modal-guard` — Traces to: task negative control 3
- Catalogue completeness holds — Command: `npm test -w @cotraining/mobile -- lib/i18n` — Traces to: task copy line
- Mirrored numbers equal settings.py — Command: `npm test -w @cotraining/mobile -- features/streak/rules` — Traces to: research Conventions
- No file outside apps/mobile, docs/DECISIONS.md and the tracking dir changed — Command: `git -C C:/dev/af-wt/wp6-streak-recap-mobile status --short` — Traces to: task File ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Danish copy reads natively and follows UX-SPEC 11 — How to verify: David reads the `streak` and `recap` blocks of `da.ts` — Traces to: research Assumptions (native read open)
- Screens look right in the simulator (chip on Today, band per state, recap layout, reduced motion) — How to verify: run the app against the local API with synthetic data and step through the states — Traces to: UX-SPEC rows 18, 20, section 10

## Testing

Characterisation first: Step 0.2 records the green baseline of mobile lint, typecheck and tests before any edit; Today, Plan week, routes and camera-live tests keep their existing cases, with only the stats mock added and the placeholder-band assertion moved to the chip. New unit tests cover the pure views (`streak/view`, `recap/view`), the API guard (`stats.test.ts`), the drift rule, and the screens with mocked `lib/api` modules and fixed `now`. Route-level tests run through the real layout. Negative controls are Step 7.2's three temporary patches, each expected to turn a named test red, restored with `git checkout --`.

Why it was not caught: N/A - new feature, no earlier behaviour missed a defect

## Falsifiable Verification

- Each of the five `streak_state` values renders its own band on screen 18 and on Today's chip. Fails when: `StreakScreen.test.tsx` or `TodayStreak.test.tsx` reports a state with no `streak-<state>` testID or the wrong `pact.state.*` words
- A `streak_state` outside the five is refused, not drawn. Fails when: the `'frozen'` case renders a `PactBand` instead of `streak-error`, or `stats.test.ts` does not see a `shape` error
- An open week's recap is unreachable. Fails when: with `getWeek` answering `planning` or `locked`, `getWeekRecap` has been called or recap content is rendered
- A non-date week param makes no call. Fails when: `/recap/synthetic-1` calls `getWeek` or `getWeekRecap`
- The new routes do not exist without a pact. Fails when: `routes.test.tsx` renders the streak or recap screen with no pact instead of the invite path
- The camera-live pill stays mounted on both new routes. Fails when: `CameraLivePill.routes.test.tsx` misses the pill on `/streak` or `/recap/synthetic-1`
- Hours left never exceeds the server's risk window. Fails when: `view.test.ts` sees `hoursLeft` outside `1..24`
- No best-snap block or placeholder image ships. Fails when: `RecapScreen.test.tsx` finds a `best-snap` testID or an `Image`
- The copy catalogue stays complete. Fails when: `catalogues.test.ts` reports a missing, extra, unused or placeholder-mismatched key
- The slice stays in its ownership. Fails when: `git status --short` lists a path under services/, packages/, infra/ or apps/web

## Bug Class and Guard

N/A - task kind is new; no defect class is being fixed. The closed-inventory test over `STREAK_STATES` is the feature's own test, not a recurrence guard for a bug.

## Risks

- Rebase conflict with `wp5-rescue-mobile` in TodayScreen.tsx, PlanScreen.tsx, catalogues, AGENTS.md, DECISIONS.md — Mitigation: minimal Today/Plan edits, catalogue blocks between `pact` and `cast`, separate DECISIONS section; resolve by keeping both sides.
- Hours left overstates the time when an open rescue deadline is earlier than the week end — Mitigation: clamp to the server's window, document the bound in the screen comment and DECISIONS; Open Decision 1 names the API field that removes it.
- Tests that render Today break on an unmocked stats call — Mitigation: Steps 5.2, 5.4, 5.5 add the mock; grep `jest.mock('../../lib/api/planning'` for any other renderer of `/` and add it there too.
- The camera-live route test passes `synthetic-1` as the week — Mitigation: `parseWeekParam` returns null and the screen renders not-found with the pill mounted.
- pytest db tests collide with a concurrent slice — Mitigation: wait and rerun; record in the changes log.
- Empty rule shows the first-week line after a failed week with streak 0 — Mitigation: accepted (Open Decision 2); the line is not wrong there.

## Open Decisions (resolve before implementing)

Taken unattended on the research's recommendations; each is logged in the DECISIONS section for David to override.

- Hours left for `at_risk` — Recommended: A, a device-derived upper bound clamped to `1..STREAK_RISK_HOURS`, the state always the server's. Impact if deferred: none for this slice; an exact figure needs a later `services/` + `packages/contracts` slice adding `risk_deadline`.
- What "empty" means on screen 18 — Recommended: `streak === 0 && streak_state === 'building'`. Impact if deferred: none; a sharper rule needs an API field.
- The pact profile's placeholder band — Recommended: leave it in this slice. Impact if deferred: the profile shows `building` while Today shows the real state until a follow-up.
- Where a closed week's recap link sits — Recommended: one "Last week's recap" row on Today (in the week block) and at the top of Plan week, shown only when the previous week is closed. Impact if deferred: the link would sit on Today only.
- Milestone celebration memory — Recommended: per mount (wp8-streak-visuals item 3). Impact if deferred: none; a durable "seen" mark is a new persistence decision.

## Out of Scope

- `services/`, `packages/`, `infra/`, `apps/web` edits, including a `risk_deadline` field — Reason: outside the slice's file ownership
- Forfeit ledger screen and settle (`GET .../forfeits`, `POST .../settle`) — Reason: not in the task; the recap only shows the owed text
- Best-snap block and shareable image (AC-6.5) — Reason: no snaps before the gate (D6); W15 `wp6-mobile-recap`
- Rescue UI (screen 19) — Reason: slice `wp5-rescue-mobile`
- Pact profile's real streak and the chat header chip — Reason: Open Decision 3; chat screens not built
- Camera, push, media, realtime code, eas, cloud, git remote — Reason: D6 bounds
- Committing, pushing or merging — Reason: the main session owns commits; on this client-style repository a merge is David's
