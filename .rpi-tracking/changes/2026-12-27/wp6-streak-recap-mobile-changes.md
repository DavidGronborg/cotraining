<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile | agent: implement:wp6-streak-recap-mobile -->
# Changes: wp6-streak-recap-mobile (screen 18 Streak, screen 20 Week recap, Today's chip)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-streak-recap-mobile-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended workflow stage; nobody to pause for)

Repository: the worktree `C:/dev/af-wt/wp6-streak-recap-mobile` of `C:/dev/cotraining` (branch `run/wp6-streak-recap-mobile`, base 4b99ebc). Commands come from its `CLAUDE.md` and `apps/mobile/AGENTS.md`. The Agent tool is not available to this implementer, so every phase ran in one context. Nothing was committed, pushed or merged.

## Summary

Screen 18 (`/streak`) and screen 20 (`/recap/[week]`) now exist on the manual path, both under the `hasPact` guard. They read the landed stats and recap endpoints through typed calls in `lib/api/stats.ts` and TanStack Query hooks. A client-side shape guard refuses any `streak_state` outside the five the app draws. Screen 18 draws each server state through the landed `PactBand`, and has empty, skeleton, error and offline states, each error with Retry. At risk's hours left is a device-derived upper bound clamped to `1..24`, because the API serves no deadline. Screen 20 reads the week first and asks for the recap only once the week is `succeeded` or `failed`. An open week says it is not over, and a parameter that is not a Monday date makes no call. A closed recap shows sessions per member, the derived streak change, XP and forfeits in the pact's own words with no amount. There is no best-snap block and no image (D6). Today's placeholder band is replaced by `TodayStreak`, the server's state on `StreakChip` as a 44 pt link to `/streak`. A closed week before the current one links to its recap on Today and at the top of Plan week. Check-in and plan mutations also invalidate the stats and recap keys. All new strings sit in their own `streak` and `recap` blocks in da and en, between `pact` and `cast`.

## Changes

### Added

- `apps/mobile/lib/api/stats.ts` — `getPactStats`, `getWeekRecap`, `asPactStats` (refuses a `streak_state` outside `STREAK_STATES`), `asWeekRecap`, `rescuedOf`, `isStreakState`, `statsErrorKind`
- `apps/mobile/lib/api/stats.test.ts` — URL and bearer per call, path encoding, each state accepted, `'frozen'` refused as `shape`, missing fields, `rescued` absent reads 0, 404/503/500/network kinds
- `apps/mobile/features/streak/rules.ts` — `STREAK_RISK_HOURS`, `RESCUE_WINDOW_HOURS` mirrored from `settings.py`
- `apps/mobile/features/streak/rules.test.ts` — the drift test against `services/api/cotraining/settings.py` (read only, `\r\n` folded)
- `apps/mobile/features/streak/view.ts` — pure `streakView` (empty rule, `never`-checked switch over `StreakState`) and `riskHoursLeft`
- `apps/mobile/features/streak/view.test.ts` — one case per member of `STREAK_STATES`, empty rule, clamps at 1 and 24, rescue-window case, earliest deadline, no locked week, DST change in Europe/Copenhagen
- `apps/mobile/features/streak/queries.ts` — `statsKey`, `usePactStats` (no retry on `not-found` or `shape`)
- `apps/mobile/features/streak/useStreakView.ts` — the one read screen 18 and the chip share; reads the weeks only while at risk
- `apps/mobile/features/streak/StreakScreen.tsx` — screen 18
- `apps/mobile/features/streak/StreakScreen.test.tsx` — negative control 1 (every state its own screen state; `'frozen'` shows the error with Retry and no band), hours left, no week read unless at risk, empty, skeleton, offline, Retry
- `apps/mobile/features/streak/TodayStreak.tsx` — Today's chip as a 44 pt `Pressable` link to `/streak`
- `apps/mobile/features/streak/TodayStreak.test.tsx` — the state per member of `STREAK_STATES`, link label, target and push, zero weeks, loading block, error with Retry
- `apps/mobile/features/recap/view.ts` — `isClosedWeek`, `parseWeekParam`, `streakChange`, `recapView`
- `apps/mobile/features/recap/view.test.ts` — closed and open statuses, the week parameter guard, streak change both ways, me first, forfeit with no amount
- `apps/mobile/features/recap/queries.ts` — `pactRecapKey`, `recapKey`, `useWeekRecap(pactId, weekStart, enabled)`
- `apps/mobile/features/recap/RecapScreen.tsx` — screen 20, its header comment naming the best-snap gap
- `apps/mobile/features/recap/RecapScreen.test.tsx` — negative control 2 (`planning` and `locked` show not-closed, render no content, never call `getWeekRecap`), `synthetic-1` makes neither call, succeeded and failed content, English, no snap testID and no `Image`, skeletons, not found with Today key, error with Retry, offline
- `apps/mobile/features/recap/RecapLink.tsx` — "Last week's recap", only for a closed week
- `apps/mobile/features/recap/RecapLink.test.tsx` — present for succeeded and failed with a 44 pt target, absent for planning, locked and no week
- `apps/mobile/app/streak.tsx` — re-export of `StreakScreen`
- `apps/mobile/app/recap/[week].tsx` — re-export of `RecapScreen`
- `.rpi-tracking/changes/2026-12-27/wp6-streak-recap-mobile-changes.md` — this log

### Modified

- `apps/mobile/app/_layout.tsx` — `streak` and `recap/[week]` inside `Stack.Protected guard={signedIn && hasPact}`; header comment names screens 18 and 20
- `apps/mobile/features/today/TodayScreen.tsx` — the placeholder `PactBand` replaced by `<TodayStreak pact={pact} />` (import dropped); `<RecapLink week={previous.data} />` after the week header in `ThisWeek`; header comment
- `apps/mobile/features/today/TodayScreen.test.tsx` — `lib/api/stats` mock; the active case asserts the chip instead of `pact-band-block`; non-active cases also assert no `streak-chip`; added chip-to-`/streak`, closed-week recap link (succeeded, failed) and no-link cases
- `apps/mobile/features/plan/PlanScreen.tsx` — `useWeek(prev)` read and `<RecapLink>` at the top of the scroll content; header comment
- `apps/mobile/features/plan/PlanScreen.test.tsx` — the recap link present for a succeeded or failed week before, absent for a locked one and for a week before the pact
- `apps/mobile/features/plan/queries.ts` — `invalidatePact`: plan and reschedule mutations also invalidate `statsKey` and `pactRecapKey`
- `apps/mobile/features/plan/queries.test.tsx` — added a case for the stats and recap invalidation; the reschedule case's count now counts week reads only (see Deviations)
- `apps/mobile/features/checkin/queries.ts` — `useCommand` `onSettled` also invalidates `statsKey` and `pactRecapKey`
- `apps/mobile/features/checkin/queries.test.tsx` — the approve case also asserts the stats and recap invalidation
- `apps/mobile/features/pact/routes.test.tsx` — stats mock; `/streak` and `/recap/2027-03-15` land on the invite path without a pact and render with one; Today's chip opens `/streak`
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — stats mock; `/streak` and `/recap/synthetic-1` in the named list; each renders its own state under the pill
- `apps/mobile/lib/testing/fixtures.ts` — `pactStats()`, `forfeit()`, `weekRecap()` (synthetic ids and a synthetic forfeit text)
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — new `streak` and `recap` blocks between `pact` and `cast`
- `apps/mobile/AGENTS.md` — overview sentence, `app/` row routes and guard list, `features/today` row, new `features/streak` and `features/recap` rows, `lib/api` row (`stats.ts`), one Conventions bullet
- `docs/DECISIONS.md` — new section `## W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)` before `## David's decisions`, 12 numbered decisions

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `npm ci` — pass (exit 0; deprecation warnings only)
- `uv sync --project services/api` — pass (exit 0)
- `npm test -w @cotraining/mobile` (baseline, before any screen edit; only the fixtures and `lib/api/stats.ts` were added) — 1012 passed, 2 failed of 1014, 65 of 67 suites. The two failures were each file's first case timing out at jest's 5 s under load (`components/streak-motion.test.tsx` "runs no animation from building", `components/PactBand.test.tsx` "draws building"); rerun alone: `npm test -w @cotraining/mobile -- components/streak-motion components/PactBand` — 50 passed, 0 failed. A cold-start flake, not this slice
- `npm run typecheck -w @cotraining/mobile`, `npm run lint -w @cotraining/mobile` — pass

### Phase 1: API calls, fixtures and rules

- `npm run typecheck -w @cotraining/mobile` — pass after one fix (the forfeit fixture first carried a `weekly_target` field `ForfeitResponse` does not have; replaced by `week_start`)
- `npm test -w @cotraining/mobile -- features/streak lib/api/stats features/recap/view` — pass

### Phase 2: Pure view models

- `npm test -w @cotraining/mobile -- features/streak/view features/recap/view` — pass

### Phase 3: Queries and catalogue

- `npm test -w @cotraining/mobile -- features/plan features/checkin` — 157 passed, 8 suites
- `npm test -w @cotraining/mobile -- lib/i18n` — pass (with Phase 4 in place; every new key used)

### Phase 4: Screens, link components and routes

- `npm test -w @cotraining/mobile -- features/streak features/recap` — pass after two test fixes (Retry case used a retried 503, now a `shape` error, which the query does not retry; the RecapLink test now imports `lib/i18n`, and the image check walks host types as `PactBand.test.tsx` does)
- `npm test -w @cotraining/mobile -- features/recap` — 34 passed

### Phase 5: Wiring and route tests

- `npm test -w @cotraining/mobile -- features/today` — 35 passed
- `npm test -w @cotraining/mobile -- features/plan/PlanScreen` — 57 passed
- `npm test -w @cotraining/mobile -- features/pact/routes` — 25 passed
- `npm test -w @cotraining/mobile -- components/CameraLivePill.routes components/modal-guard lib/i18n` — 69 passed, 4 suites
- `git diff --stat apps/mobile/features/today/TodayScreen.tsx` — 10 lines (chip swap, import swap, one link, the header comment)

### Phase 7: Project-wide validation

With the slice staged (`git add` of the slice's own paths under `apps/mobile`, `docs/DECISIONS.md` and its three tracking files; nothing committed):

- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `npm run typecheck -w @cotraining/mobile` — pass
- `node scripts/check.mjs` — **exit 0**, `check: all 18 steps ok (--fast)`: secret scan ok; scripts test ok; infra verify self-test and infra verify ok; uv sync, ruff check, ruff format, mypy ok; pytest `1627 passed, 208 skipped` (the skips are the suite's own, not a `ct_owner` collision: no `SQLSTATE XX000` was seen, so no rerun was needed); scan ok; contracts ok; mobile lint and typecheck ok; mobile test **74 suites, 1121 passed, 0 failed**; web lint, typecheck, test and build ok
- `node scripts/secret-scan.mjs` — `878 files, 0 findings`
- `git status --short` — no path under `services/`, `packages/`, `infra/` or `apps/web` (0); every change sits in `apps/mobile`, `docs/DECISIONS.md` or the tracking directory

Negative controls (Step 7.2), each a temporary patch, restored with `git -C <worktree> checkout -- <file>`. After each restore `git diff --stat` (working tree against the staged slice) printed nothing:

- (a) `milestone` dropped from the `asPactStats` guard (`isStreakState`) and its `case` removed from the `streakView` switch: `npm test -w @cotraining/mobile -- features/streak lib/api/stats` gave **4 failed** of 55: "the stats guard › accepts the streak state milestone", "streakView › maps the server state milestone to its own band", "the streak screen › draws the server state milestone as its own screen state", "Today's streak chip › shows the server state milestone on the chip". `tsc` also refused the switch: `view.ts(53,13): Type '"milestone"' is not assignable to type 'never'`
- (b) `isClosedWeek` made true for `locked`: `npm test -w @cotraining/mobile -- features/recap` gave **3 failed** of 34: "an open week is not reachable › a locked week says it is not over and never asks for the recap", "isClosedWeek › locked is open", "RecapLink › renders nothing for a locked week"
- (c) `<Stack.Screen name="streak" />` removed from the `hasPact` group: `npm test -w @cotraining/mobile -- features/pact/routes components/CameraLivePill.routes` gave **3 failed** of 71, among them "signed in with no pact › /streak does not exist: it lands on the invite path". The other two (routes.test "invite deep links › signed out, a held code …" and "sign-out › forgets the pacts cache …") also fell with the patch and pass once it is restored (25/25 on a rerun). The camera-live route test did **not** fail on this patch, against the plan's expectation. It tests the pill on every route, not the guard, and an unguarded `/streak` still renders under the pill. Its coverage was checked with a further control: deleting `app/streak.tsx` makes "the route enumeration › finds the invite, pact, plan, verify, streak, recap, … routes" fail (1 failed of 43), restored with `git checkout --`. The modal guard (`components/modal-guard.test.ts`, unedited) passes over the new files

### Manual verification (pending human)

- Danish copy reads natively and follows UX-SPEC 11 — How to verify: David reads the `streak` and `recap` blocks of `apps/mobile/lib/i18n/da.ts` — Status: **pending human verification**
- Screens look right in the simulator (chip on Today, band per state, recap layout, reduced motion) — How to verify: run the app against the local API with synthetic data and step through the states — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync --project services/api` exit 0 |
| Step 0.2 | `[x]` | baseline 1012/1014; the 2 cold-start timeouts pass alone (50/50) |
| Step 1.1 | `[x]` | `lib/api/stats.ts` |
| Step 1.2 | `[x]` | `lib/api/stats.test.ts` |
| Step 1.3 | `[x]` | `lib/testing/fixtures.ts` (`pactStats`, `weekRecap`, and `forfeit`) |
| Step 1.4 | `[x]` | `features/streak/rules.ts`, `rules.test.ts` |
| Step 2.1 | `[x]` | `features/streak/view.ts` |
| Step 2.2 | `[x]` | `features/streak/view.test.ts` |
| Step 2.3 | `[x]` | `features/recap/view.ts` |
| Step 2.4 | `[x]` | `features/recap/view.test.ts` |
| Step 3.1 | `[x]` | `features/streak/queries.ts`, `features/recap/queries.ts` |
| Step 3.2 | `[x]` | `features/checkin/queries.ts`, `features/plan/queries.ts` and their tests |
| Step 3.3 | `[x]` | `lib/i18n/da.ts`, `en.ts` |
| Step 4.1 | `[x]` | `features/streak/StreakScreen.tsx` (skeleton `variant="card"`: `Skeleton` has no `chip` variant) |
| Step 4.2 | `[x]` | `features/streak/StreakScreen.test.tsx` |
| Step 4.3 | `[x]` | `features/streak/TodayStreak.tsx` and test |
| Step 4.4 | `[x]` | `features/recap/RecapScreen.tsx` |
| Step 4.5 | `[x]` | `features/recap/RecapScreen.test.tsx` |
| Step 4.6 | `[x]` | `features/recap/RecapLink.tsx` and test |
| Step 4.7 | `[x]` | `app/streak.tsx`, `app/recap/[week].tsx` |
| Step 4.8 | `[x]` | `app/_layout.tsx` |
| Step 5.1 | `[x]` | `features/today/TodayScreen.tsx` |
| Step 5.2 | `[x]` | `features/today/TodayScreen.test.tsx` |
| Step 5.3 | `[x]` | `features/plan/PlanScreen.tsx` and test |
| Step 5.4 | `[x]` | `features/pact/routes.test.tsx` |
| Step 5.5 | `[x]` | `components/CameraLivePill.routes.test.tsx`; `modal-guard.test.ts` not edited |
| Step 6.1 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 6.2 | `[x]` | `docs/DECISIONS.md` |
| Step 7.1 | `[x]` | lint, typecheck, mobile tests and `node scripts/check.mjs` exit 0 with the slice staged |
| Step 7.2 | `[x]` | three controls red as expected; (c) reds the guard test, not the camera-live test (see Validation and Deviations) |
| Step 7.3 | `[x]` | secret scan 0 findings; no path outside ownership |
| Step 7.4 | `[x]` | minor fixes inline (see Phases 1 and 4) |
| Step 7.5 | `[x]` | nothing beyond minor arose |
| Step 4.9 (added) | `[x]` | `features/streak/useStreakView.ts`; see Additional or Deviating Changes |

## Additional or Deviating Changes

- `apps/mobile/features/streak/useStreakView.ts` added (not in the plan's file list).
  - Reason: screen 18 and Today's chip need the same read (stats, the weeks while at risk, `useNow`, `streakView`). Putting it in `features/streak/queries.ts` would make `plan/queries.ts` → `streak/queries.ts` → `plan/queries.ts` an import cycle, because `plan/queries.ts` now imports `statsKey`.
  - Trace: Steps 4.1 and 4.3.
- `apps/mobile/lib/testing/fixtures.ts` also gained `forfeit()`.
  - Reason: the recap's forfeit case and the stats test need a typed synthetic `ForfeitResponse`.
  - Trace: Step 1.3.
- `features/plan/queries.test.tsx`: the existing reschedule case asserted `invalidateQueries` was called exactly twice. Each mutation now also invalidates the stats and recap keys, so it counts calls with the week key instead (still 2) and asserts the stats key. The plan expected the existing tests to pass unchanged.
  - Reason: Step 3.2's invalidation changes the call count, not the behaviour under test.
  - Trace: Step 3.2.
- The stats and recap query hooks do not retry a `shape` error either (the plan named `not-found` only).
  - Reason: an unknown `streak_state` will not change on a retry, and showing the error at once is what negative control 1 asserts.
  - Trace: Step 3.1.
- Screen 18's skeleton uses `Skeleton variant="card"`; the plan offered `chip` or `card`, and `features/pact/Skeleton.tsx` has no `chip` variant. Today's chip loading state is its own still block of chip size (tokens only), so Today does not show a card-sized skeleton.
  - Trace: Steps 4.1 and 4.3.
- Catalogue keys differ slightly from the plan's list: `streak.loadError` (not `streak.error`), `streak.open` (the link label, `{{state}}` and `{{weeks}}`), `recap.loadError`, `recap.week` (`{{date}}`), `recap.verifiedOf`, `recap.reached_*` (not `streakReached_*`), `recap.ended`, `recap.forfeitYou`, `recap.forfeitPartner`. No `streak.milestoneNote`, `recap.member` or `recap.target` (the screens did not need them). Reused keys: `pact.state.*`, `pact.weeks`, `loading`, `retry`, `verify.backToday`, `cast.you`, `today.partner`, `pactProfile.forfeitNotSet`, `streak.title` (the recap's streak heading).
  - Reason: the plan let the screens decide; the catalogue test makes every key used.
  - Trace: Step 3.3.
- Negative control (c) turned the guard test red but not the camera-live route test. The plan expected both. The camera-live test checks that the pill stays mounted on each route, not the guard, so a further control (deleting the route file) shows that it covers the new routes. The task's wording ("the modal guard and camera-live route test cover the new routes") holds: both enumerate the route files and pass over them.
  - Trace: Step 7.2.
- The recap shows no member reliability. `recapView` carries it, but the task names sessions, streak change, XP and forfeit.
  - Trace: Step 4.4.

## Blockers

None.

## Release Summary

38 paths in the worktree: 22 added (2 route files, 11 feature and `lib/api` modules, 8 test files, the changes log) and 16 modified (layout, Today, Plan week, two query modules, six test files, fixtures, both catalogues, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`); the plan and research files are the predecessors', staged with the slice. No dependency, lockfile, contract, schema or service change: no migration and no `schemaChange`. Nothing deploys and nothing was committed: the main session commits on branch `run/wp6-streak-recap-mobile`, and merging into the CoTraining repository is David's (A10-style; no remote). Expect a rebase against `wp5-rescue-mobile` in `TodayScreen.tsx`, `PlanScreen.tsx`, `da.ts`/`en.ts`, `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`. Keep both sides: this slice's catalogue blocks sit between `pact` and `cast`, and its DECISIONS section stands alone. Open for David: the five Open Decisions in DECISIONS W8 1 to 5 (hours-left bound, the empty rule, the profile's placeholder band, the link placement, milestone per mount), the Danish native read, and the simulator walk-through.
