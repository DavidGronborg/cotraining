<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: plan:wp3-mobile-plan -->
# Implementation Plan: wp3-mobile-plan (screen 6, Plan week, `/plan`)

**Research:** `.rpi-tracking/research/2026-12-27/wp3-mobile-plan-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind`; no `features/plan` or `/plan` route exists (research §Start Gates)
Recurrence verdict: DOWN - client offers of what the server refuses (an over-target plan, a reschedule after the slot started) go down because one pure `week.ts` rule module gates every offer and each rule carries a failing negative-control test

Repo rules: this worktree is a worktree of `C:/dev/cotraining`; its `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md` govern. The verification command `node scripts/check.mjs` comes from that `CLAUDE.md`. Planned unattended: the six research Open Decisions are taken on the recommendations below (two changed after reading code, see Open Decisions) and are recorded in the W7 decisions section the slice writes. No Agent tool was used; all reading was done in this context.

## Overview

Add screen 6 Plan week at `/plan` in `apps/mobile`: plan the coming week against the weekly target in the pact's zone, see both plans after the lock, request and answer a reschedule within the per-week limit, all through typed `lib/api/planning.ts` calls and TanStack Query, with a link from Today and an empty check-in entry point on each planned session.

## Objectives

### User Requirements

- "screen 6 Plan week at /plan: plan the coming week's sessions against the pact's weekly target (days and times in the pact timezone)" — Source: STAGE-INPUT `task`; SPEC 3.5 WP3 AC-3.1, AC-3.2
- "see both members' plans after lock" — Source: STAGE-INPUT `task`; AC-3.1, W6 decision 5
- "reschedule a session before its slot starts within the per-week limit, with the partner-approval state shown (without approval the original stands, AC-3.4)" — Source: STAGE-INPUT `task`; W6 decision 12
- "all through the planning API by typed calls in lib/api and TanStack Query" — Source: STAGE-INPUT `task`
- "Today links to /plan" — Source: STAGE-INPUT `task`
- "Use the landed shared components and tokens; the camera-live pill stays mounted as today" — Source: STAGE-INPUT `task`; apps/mobile/AGENTS.md Conventions
- "All strings in da and en. States per UX-SPEC section 5 (loading, empty, error, offline, locked) with tests" — Source: STAGE-INPUT `task`
- "Leave a clear entry point on a planned session for the manual check-in that the next slice (wp5-manual-checkin-mobile) adds, but build no check-in UI here" — Source: STAGE-INPUT `task`
- "File ownership: apps/mobile ... and a new `W7 decisions (slice wp3-mobile-plan, 2026-12-27)` section in docs/DECISIONS.md. Do not edit services/, infra/ or apps/web" — Source: STAGE-INPUT `task`
- "Bounds (D6): synthetic only; no secrets, ids or keys in any file; no cloud; no git remote; no camera, push or realtime code; no eas command" — Source: STAGE-INPUT `task`
- "Verification: `node scripts/check.mjs` exits 0 with this slice's files staged; negative controls: a reschedule offered after the slot has started fails a test; planning more sessions than the weekly target is refused in the UI and a test proves it; the modal guard and the camera-live route test still cover /plan" — Source: STAGE-INPUT `task`

### Derived Objectives

- `lib/api/http.ts` gains `PUT` and keeps a 409's `detail` code on `ApiError`, additively — Derived from: research §Implementation impact (`http.ts:35`, `:44-56`)
- `/plan` exists only with a pact (`hasPact` guard), so a cold link without one lands on Today (AC-8.5) — Derived from: research §App structure (`app/_layout.tsx:47-50`)
- Every zone computation lives in a pure `features/plan/week.ts`, tested across the 2027-03-28 Europe/Copenhagen DST change — Derived from: research Open Decision 3
- The reschedule quota is mirrored in `features/pact/rules.ts` with a drift test against `settings.py` — Derived from: research Open Decision 4; `rules.ts:1-5` convention
- The partner can approve or decline a pending request on the partner's session, so the approval state is reachable — Derived from: research Open Decision 5
- No test reaches a network: every route-level test that can render `/plan` mocks `lib/api/planning` — Derived from: A10 "never call a client endpoint from a test" and the route test's per-route seeding (`CameraLivePill.routes.test.tsx:62-80`)

## Root Cause and Fix

N/A - new feature; there is no defect to remove.

## Context

### Files this plan touches

- `apps/mobile/lib/api/http.ts` — modify: `Method` gains `'PUT'`; `ApiError` gains an optional `code`; `errorFor` sets it from a 409's string `detail`
- `apps/mobile/lib/api/http.test.ts` — modify: cases for `PUT` and the 409 code
- `apps/mobile/lib/api/planning.ts` — add: typed planning calls, shape guards, `planningErrorKind`
- `apps/mobile/lib/api/planning.test.ts` — add
- `apps/mobile/features/plan/week.ts` — add: pure zone and rule functions
- `apps/mobile/features/plan/week.test.ts` — add
- `apps/mobile/features/plan/clock.ts` — add: `nowMs()`, the screen's one wall-clock read, mocked in tests
- `apps/mobile/features/plan/queries.ts` — add: query keys and hooks
- `apps/mobile/features/plan/queries.test.tsx` — add
- `apps/mobile/features/plan/SlotPicker.tsx` — add: day and time chips
- `apps/mobile/features/plan/SessionRow.tsx` — add: one session, its reschedule state and actions
- `apps/mobile/features/plan/CheckInEntry.tsx` — add: the check-in entry point, renders nothing in this slice
- `apps/mobile/features/plan/PlanScreen.tsx` — add: screen 6
- `apps/mobile/features/plan/PlanScreen.test.tsx` — add: states, rules, negative controls
- `apps/mobile/app/plan.tsx` — add: re-export of `PlanScreen`
- `apps/mobile/app/_layout.tsx` — modify: `<Stack.Screen name="plan" />` in the `signedIn && hasPact` group (`:47-50`)
- `apps/mobile/features/today/TodayScreen.tsx` — modify: "Plan your week" key for an active pact (`:100-101` area)
- `apps/mobile/features/today/TodayScreen.test.tsx` — modify: link cases and the AC-8.5 negative control extended
- `apps/mobile/features/pact/rules.ts` — modify: `RESCHEDULES_PER_USER_PER_WEEK`
- `apps/mobile/features/pact/rules.test.ts` — modify: its drift case; the plan-copy digit check
- `apps/mobile/features/pact/routes.test.tsx` — modify: `/plan` does not exist without a pact; mock `lib/api/planning`
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify: mock `lib/api/planning` only (route discovery unchanged)
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — modify: a `plan` namespace and `today.plan`
- `apps/mobile/lib/testing/fixtures.ts` — modify: `week`, `memberPlan`, `session`, `reschedule` builders (synthetic)
- `apps/mobile/AGENTS.md` — modify: layout rows for `app/plan.tsx` and `features/plan/`, the overview sentence
- `docs/DECISIONS.md` — modify: new section `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)` directly before `## David's decisions` (line 482)
- Read-only: `packages/contracts/src/schema.d.ts`, `packages/contracts/openapi.json`, `services/api/cotraining/settings.py`, `services/api/cotraining/http/fields.py`, `services/api/cotraining/app/planning/commands.py`, `services/api/cotraining/domain/planning.py`, `components/modal-guard.test.ts`, `lib/i18n/catalogues.test.ts`

### Standards to follow

- `CLAUDE.md` (repo) Rules — synthetic data, no secrets, D6 bounds, AC-X12 stop list: every step
- `AGENTS.md` (repo root) — the AI-RISK prohibitions: every step
- `apps/mobile/AGENTS.md` Conventions — contract types only; both catalogues; route files only re-export; no raw colour or size; no URL in a component; no `Modal`, no modal `presentation`; `underChrome`; bearer calls through `useSession` `authed`; numbers in copy from `rules.ts` by interpolation; marks from Views, no icon library or emoji; route-level tests outside `app/`
- `docs/DECISIONS.md` W6 `wp3-planning-api` decisions 5 to 8, 12, 13 — the server rules the UI mirrors
- W6 wp8 decisions 5, 7, 10 — inline polite live-region confirmations, no forbidden-word controls, digits only by interpolation
- Git stores LF; a test that reads source text folds `\r\n` first (`rules.test.ts:9` pattern)

### External dependencies

- None added. `Intl.DateTimeFormat` with `timeZone` and `formatToParts` (platform; Node in jest, Hermes on device). `@cotraining/contracts` at 6b410b8 (read only). TanStack Query, expo-router, react-i18next as installed.

## Adjacent Code

- `apps/mobile/lib/api/pact.ts:114-124` `pactErrorKind` maps by status only and says "a 409's code never reaches the copy" — unchanged: the new optional `ApiError.code` is ignored there; `planningErrorKind` is a separate function.
- `apps/mobile/lib/api/http.ts:44-56` `errorFor` — changes only by setting `code` on the 409 it already builds as `'http'`; the `kind` stays `'http'`, so every existing caller and test keeps its behaviour.
- `apps/mobile/features/pact/queries.ts:99-112` `usePacts`/`useCurrentPact` — read, not changed: the plan screen takes the pact id, status and `timezone` from it.
- `apps/mobile/app/_layout.tsx` sign-out cache clear — unchanged: it clears the whole query client, so plan keys go with it.
- `apps/mobile/features/today/TodayScreen.tsx:27-38` `NoPact` — unchanged: the plan key renders only in the pact view and only for `active`, so AC-8.5 holds.
- `apps/mobile/components/modal-guard.test.ts` — unchanged: it scans every source file, so the new files are covered automatically.
- `apps/mobile/components/CameraLivePill.routes.test.tsx` route discovery — unchanged: it reads `app/` from disk; only a module mock is added so `/plan` never fetches.
- `apps/mobile/features/auth/routes.test.tsx` — unchanged: Today makes no new call (Open Decision 6), and `/plan` is not visited there.

## Simplest Version Considered

The smallest version: one screen that lists the current week from `getCurrentWeek`, lets the member pick exactly the target of day-and-time chips and `PUT`s them, and shows both plans when locked. That meets AC-3.1 and AC-3.2 only. This plan adds: (1) the next week, because "the coming week" is the next Monday's week once the current week has locked (the lock is the Sunday before the week, `domain/planning.py` `planning_open`), (2) the reschedule request and its approval state (AC-3.4, required), (3) the partner's approve and decline, without which the approval state can never move (research Open Decision 5), (4) the `http.ts` 409 code, without which refusals cannot be told apart, and (5) the check-in entry point the task requires. Nothing else is added: no label field, no tags, no week result, no reminders.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install dependencies in the worktree: `uv sync --project services/api` and `npm ci` from `C:/dev/af-wt/wp3-mobile-plan`
  - Why: research §Summary ("the worktree has no `node_modules` yet"); repo `CLAUDE.md` Commands
  - Success: both commands exit 0
  - Validation: `npm ls react -w @cotraining/mobile` shows one `react`
- [ ] Step 0.2: Record the baseline: `npm test -w @cotraining/mobile` and `npm run typecheck -w @cotraining/mobile` before any edit
  - Why: characterisation before behaviour changes (platform rule 2); a later red can be told from a pre-existing one
  - Success: the pass and fail counts are written in the changes log
  - Validation: the two commands' exit codes in the log

### [ ] Phase 1: API layer

<!-- parallelizable: false -->

- [ ] Step 1.1: In `apps/mobile/lib/api/http.ts`, extend `Method` (`:35`) to `'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'`; add `readonly code?: string` to `ApiError` with a fourth optional constructor argument; in `errorFor` (`:44-56`), for `status === 409` return `new ApiError('http', msg, status, typeof detailOf(body) === 'string' ? detailOf(body) : undefined)`
  - Why: research §Implementation impact (no PUT; 409 detail dropped); W6 decision 7 (stable 409 codes)
  - Success: existing `http.test.ts` cases pass unchanged; a 409 `{"detail":"slot_started"}` yields `kind 'http'`, `status 409`, `code 'slot_started'`; a 409 with a non-string detail yields `code undefined`
  - Validation: `npm test -w @cotraining/mobile -- lib/api/http.test.ts`
- [ ] Step 1.2: Add those two cases and a `PUT` case (method and JSON body sent) to `apps/mobile/lib/api/http.test.ts`
  - Why: Step 1.1 is tested
  - Success: three new cases pass
  - Validation: `npm test -w @cotraining/mobile -- lib/api/http.test.ts`
- [ ] Step 1.3: Add `apps/mobile/lib/api/planning.ts`, mirroring `lib/api/pact.ts:1-125`: types aliased from `components['schemas']` (`Week = WeekResponse`, `MemberPlan = MemberPlanResponse`, `PlannedSession = SessionResponse`, `Reschedule = RescheduleResponse`, `Slot = SlotRequest`); shape guards `asWeek`, `asSession` throwing `ApiError('shape')` (checking `week_start`, `status`, `plans` array; `id`, `slot_start_at`, `user_id`); calls `getCurrentWeek(baseUrl, bearer, pactId, fetchImpl?)` (`GET /v1/pacts/{pact_id}/weeks/current`), `getWeek(baseUrl, bearer, pactId, weekStart, fetchImpl?)` (`GET .../weeks/{week_start}`), `putWeekPlan(baseUrl, bearer, pactId, weekStart, slots, fetchImpl?)` (`PUT .../weeks/{week_start}/plan`, body `{ slots }`), `requestReschedule(baseUrl, bearer, sessionId, newStartAt, fetchImpl?)` (`POST /v1/sessions/{session_id}/reschedule`, body `{ new_start_at }`), `respondReschedule(baseUrl, bearer, sessionId, approve, fetchImpl?)` (`POST .../reschedule/respond`, body `{ approve }`); path segments through `encodeURIComponent`; and `planningErrorKind(err)` returning `'network' | 'unavailable' | 'not-found' | 'shape' | PlanningCode | 'conflict' | 'other'`, where `PlanningCode` is the union of the 19 W6 decision 7 codes and an unknown 409 code maps to `'conflict'`
  - Why: research §Evidence API contract (`openapi.json:2459-2798`, `schema.d.ts`), §Conventions Observed (typed calls, shape guards)
  - Success: `tsc` accepts every type as a contract alias, no hand-written request or response type
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.4: Add `apps/mobile/lib/api/planning.test.ts` with an injected `fetchImpl` and `BASE`/`response`/`opaque` from `lib/testing/fixtures.ts`: each call's method, path, body and bearer header; a shape error on a body without `plans`; `planningErrorKind` for network, 503, 404, a known 409 code (`quota_exhausted`), an unknown 409 code, and a non-ApiError
  - Why: Step 1.3 is tested; research §Conventions (synthetic ids by `opaque()`)
  - Success: all cases pass; no case reaches a real host
  - Validation: `npm test -w @cotraining/mobile -- lib/api/planning.test.ts`

### [ ] Phase 2: Rules and zone arithmetic

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `RESCHEDULES_PER_USER_PER_WEEK = 1` with its `settings.py` doc comment (`reschedules_per_user_per_week`, BRIEF:297) to `apps/mobile/features/pact/rules.ts`, and add it to the `it.each` table of `apps/mobile/features/pact/rules.test.ts`
  - Why: research Open Decision 4; `rules.ts:1-5` convention (mirrored, drift-tested)
  - Success: the new drift case passes; changing the constant to 2 fails it
  - Validation: `npm test -w @cotraining/mobile -- features/pact/rules.test.ts`
- [ ] Step 2.2: Add `apps/mobile/features/plan/clock.ts` exporting `nowMs(): number` (returns `Date.now()`), the only wall-clock read of `features/plan`
  - Why: the negative controls need a fixed now without fake timers interfering with TanStack Query (research §Selected Approach: reschedule rendered only while `now < slot_start_at`)
  - Success: `grep -rn "Date.now\|new Date()" apps/mobile/features/plan` finds only `clock.ts` (tests excepted)
  - Validation: `(manual verification)` by the grep above
- [ ] Step 2.3: Add `apps/mobile/features/plan/week.ts`, pure, with named constants `TIME_FIRST_MINUTE = 300` (05:00), `TIME_LAST_MINUTE = 1320` (22:00), `TIME_STEP_MINUTES = 30`; functions `zoneParts(instantMs, tz)` (via `Intl.DateTimeFormat('en-CA', { timeZone, hourCycle: 'h23', year, month, day, hour, minute, weekday })` `.formatToParts`), `localToInstant(dateIso, minuteOfDay, tz)` (UTC guess, subtract the zone offset at the guess, re-check once for a DST edge), `weekDays(weekStartIso)` (seven ISO dates Monday to Sunday), `nextWeekStart(weekStartIso)`, `localDayOf(instantIso, tz)`, `timeChoices()`, `slotIsFuture(startIso, nowMs)`, `canAddSlot(selectedCount, target)` (`selectedCount < target`), `canSavePlan(selectedCount, target)` (`selectedCount === target`), `rescheduleUsed(ownSessions)` (count of own sessions whose `reschedule?.status` is `pending` or `approved`), and `canOfferReschedule(session, week, myId, nowMs, used)` = week `status === 'locked'` and `session.user_id === myId` and `session.status === 'planned'` and `nowMs < Date.parse(session.slot_start_at)` and `session.reschedule?.status !== 'pending'` and `used < RESCHEDULES_PER_USER_PER_WEEK`; `canAnswerReschedule(session, myId, nowMs)` = `session.user_id !== myId` and `reschedule?.status === 'pending'` and `nowMs < min(slot_start_at, new_start_at)`; `rescheduleTargets(session, ownSessions, week, tz, nowMs)` = the week's days without another own session, times strictly after now
  - Why: research §Selected Approach (one pure module), Open Decisions 1, 3, 4; W6 decisions 6 and 12 (one per local day, future only, before both starts, quota of pending and approved)
  - Success: no import of React, `lib/api/http` or `clock.ts` in `week.ts` (now arrives as an argument)
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.4: Add `apps/mobile/features/plan/week.test.ts`: `localToInstant('2027-03-29', 600, 'Europe/Copenhagen')` is `2027-03-29T08:00:00Z` (CEST) and `('2027-03-22', 600, ...)` is `2027-03-22T09:00:00Z` (CET), and a slot on 2027-03-28 at 05:00 lands after the change; `localDayOf` of `2027-03-28T22:30:00Z` in Copenhagen is `2027-03-29`; `timeChoices()` length 35, first 300, last 1320; `canAddSlot(3, 3)` false (the over-target negative control at unit level); `canSavePlan` only at equality; `canOfferReschedule` true at `slot - 1 ms`, false at `slot` and `slot + 1 ms` (the after-start negative control at unit level), false on a `planning` week, false on the partner's session, false with `used = 1`, false with a pending request; `rescheduleUsed` ignores `declined`; `canAnswerReschedule` false once `now >= new_start_at`
  - Why: research Open Decision 3 (DST case); task negative controls
  - Success: all cases pass
  - Validation: `npm test -w @cotraining/mobile -- features/plan/week.test.ts`

### [ ] Phase 3: Queries

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/features/plan/queries.ts`: `PLAN_KEY = ['plan'] as const`, `currentWeekKey(pactId) = ['plan', pactId, 'current']`, `weekKey(pactId, weekStart) = ['plan', pactId, weekStart]` (a pact id and a date only, research §App structure `queries.ts:101-115`); `useCurrentWeek(pactId, enabled)`, `useWeek(pactId, weekStart, enabled)` (`retry: false` on a 404, which means the week is outside the pact); `usePutPlan(pactId, weekStart)`, `useRequestReschedule()`, `useRespondReschedule()`, each `authed((bearer) => call(apiBaseUrl(), bearer, ...))` and on success `invalidateQueries({ queryKey: ['plan', pactId] })`
  - Why: research §Selected Approach, §Conventions Observed (`features/pact/queries.ts:70-76,98-166`)
  - Success: no hook reads the token store; keys hold no bearer
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.2: Add `apps/mobile/features/plan/queries.test.tsx` (QueryClient `retry: false`, mocked `lib/api/planning`, `lib/api/config`, `useSession` `authed` as in `features/pact/queries.test.tsx`): the current-week hook calls `getCurrentWeek` with the pact id; a successful `usePutPlan` invalidates `['plan', pactId]`; every query key in the cache is free of the synthetic bearer
  - Why: Step 3.1 is tested; apps/mobile/AGENTS.md (keys never hold credentials)
  - Success: all cases pass
  - Validation: `npm test -w @cotraining/mobile -- features/plan/queries.test.tsx`

### [ ] Phase 4: Copy and fixtures

<!-- parallelizable: false -->

- [ ] Step 4.1: Add a `plan` namespace to `apps/mobile/lib/i18n/da.ts` and the same keys to `en.ts` (typed `typeof da`): `title`, `thisWeek`, `nextWeek`, `target` (`{{count}}` sessions, plural forms as the catalogues already do), `chosen` (`{{count}}` of `{{target}}`), `pickDay`, `pickTime`, `targetReached`, `save`, `saved` (polite live region), `locksAt` (`{{time}}`), `lockedNote`, `empty`, `partnerPlanned` (`{{name}}`), `partnerNotYet` (`{{name}}`), `partnerShortfall` (`{{name}}`, `{{placed}}`, `{{target}}`; W6 decision 8, plain words), `yours`, `partners` (`{{name}}`), `reschedule`, `rescheduleTo`, `rescheduleSend`, `reschedulePending` (`{{name}}`; the original time stands until the partner answers), `rescheduleApproved` (`{{time}}` was), `rescheduleDeclined` (the original stands), `rescheduleUsed` (`{{count}}`), `approve`, `decline`, `answerPending` (`{{name}}` asks to move to `{{time}}`), `defaultLabel` ("Træning" / "Workout"), `loadError`, `offline`, `inactive`, `noNextWeek`, and one key per refusal under `plan.refusal.*` for the 19 W6 decision 7 codes plus `conflict` and `other` (for example `window_closed`: "Too late to approve: the original time stands"; `slot_started`: "That session has started; it can no longer move"); `today.plan` ("Planlæg ugen" / "Plan your week")
  - Why: user requirement (all strings in da and en); W6 decision 7; UX-SPEC 5 "a missing value shows its words"
  - Success: `lib/i18n/catalogues.test.ts` passes (same key sets); no number literal in the `plan` copy
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts`
- [ ] Step 4.2: Add to `apps/mobile/features/pact/rules.test.ts` a case that every string under `da.plan` and `en.plan`, after removing `{{...}}` placeholders, holds no digit
  - Why: W6 wp8 decision 10 pattern; `rules.ts` header ("Copy never holds one of these numbers")
  - Success: passes; adding "1" to any plan string fails it
  - Validation: `npm test -w @cotraining/mobile -- features/pact/rules.test.ts`
- [ ] Step 4.3: Add synthetic builders to `apps/mobile/lib/testing/fixtures.ts`: `session(overrides)` (fixed synthetic UUIDs in the pattern of `USER_A` and the pact id, for example `00000000-0000-7000-8000-0000000000c1`, `user_id USER_A`, `status 'planned'`, `label 'Workout'`, `tags []`, `reschedule null`, `rescheduled_from null`), `reschedule(overrides)` (`status 'pending'`, `requested_by USER_A`), `memberPlan(overrides)` (`weekly_target 3`, `planned false`, `sessions_visible true`, `sessions []`, `source null`, `placed 0`), `week(overrides)` (`week_start '2027-03-22'`, `status 'planning'`, `locks_at '2027-03-21T19:00:00Z'`, `locked_at null`, `week_id null`, `plans [memberPlan(), memberPlan({ user_id: USER_B, sessions_visible: false })]`); each typed from `components['schemas']`
  - Why: research §App structure (`lib/testing/fixtures.ts` is the only home of synthetic builders); CLAUDE.md synthetic data
  - Success: typecheck passes; values are synthetic and hold no real id or credential
  - Validation: `npm run typecheck -w @cotraining/mobile`

### [ ] Phase 5: Screen

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `apps/mobile/features/plan/CheckInEntry.tsx`: `export function CheckInEntry({ sessionId }: { sessionId: string }): ReactElement | null`, returning `null`, with a header comment that `wp5-manual-checkin-mobile` replaces its body with the check-in key for `/v1/sessions/{session_id}` (W6 decision 5, cotraining-D8)
  - Why: user requirement (clear entry point, no check-in UI)
  - Success: the file renders nothing and imports no API module
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.2: Add `apps/mobile/features/plan/SlotPicker.tsx`: for a planning week, seven day chips (`weekDays`, weekday names via `Intl.DateTimeFormat(i18n.language, { weekday: 'short', timeZone: tz })` of each day's noon instant) and, for the focused day, a horizontal `ScrollView` of `timeChoices()` chips; a chip whose instant is not in the future is disabled; selecting a new day when `!canAddSlot(count, target)` does nothing and the unselected day chips carry `accessibilityState={{ disabled: true }}` with `plan.targetReached` shown; chips are `Pressable` with `accessibilityRole="button"`, colours and sizes from `lib/theme.ts`/`components/metrics.ts`, test ids `plan-day-<iso>` and `plan-time-<minute>`
  - Why: research Alternative A, Open Decision 1; task negative control (over-target refused in the UI); W6 decision 6 (future only, one per day)
  - Success: one slot per day by construction; never more selected than the target
  - Validation: `npm run lint -w @cotraining/mobile`
- [ ] Step 5.3: Add `apps/mobile/features/plan/SessionRow.tsx`: a session's local weekday and time in the pact zone; when `canOfferReschedule` a `plan.reschedule` secondary `ActionButton` that expands inline (no Modal, no sheet) to day and time chips from `rescheduleTargets` and `plan.rescheduleSend`; the state line for `reschedule.status` `pending`/`approved`/`declined`, and `plan.rescheduleUsed` when the quota is used; on the partner's row when `canAnswerReschedule`, `plan.answerPending` with `approve` and `decline` keys; `<CheckInEntry sessionId={session.id} />` on the member's own planned session of a locked week; a mutation refusal shows `plan.refusal.<code>` through `ErrorText`; test ids `plan-session-<id>`, `plan-reschedule-<id>`, `plan-approve-<id>`, `plan-decline-<id>`
  - Why: AC-3.4, W6 decision 12; research Alternative D (inline, single route), Open Decision 5; user requirement (entry point)
  - Success: no reschedule key on a started slot, a planning week, the partner's session, or with the quota used
  - Validation: `npm run lint -w @cotraining/mobile`
- [ ] Step 5.4: Add `apps/mobile/features/plan/PlanScreen.tsx` (default export): `ScreenHeader title={t('plan.title')} underChrome`; reads `useCurrentPact()`, `useSession(s => s.me)`, `nowMs()`; states in this order, each with a test id: pact loading or week loading → `Skeleton` (`plan-loading`); pact not `active` → `plan.inactive` (`plan-inactive`, no planning call: `enabled` false); week error with no data and `planningErrorKind === 'network'` → `plan.offline` + Retry (`plan-offline`); other error with no data → `plan.loadError` + Retry (`plan-error`); otherwise a section for the current week and, when the current week is `locked`, a section for `nextWeekStart` from `useWeek` (a 404 there shows `plan.noNextWeek`). A `planning` section: own plan with no sessions → `plan.empty` and the target (`plan-empty`); the `SlotPicker` preloaded with the member's existing sessions; `plan.chosen`; `plan.save` enabled only when `canSavePlan`, sending `slots` of `{ start_at: localToInstant(...), label: t('plan.defaultLabel'), tags: [] }`; `plan.saved` in a polite live region on success; `plan.locksAt` from `locks_at`; the partner line `partnerPlanned`/`partnerNotYet` from `planned` without days (AC-3.1, `sessions_visible` false). A `locked` section (`plan-locked`): both members' `SessionRow`s under `plan.yours` and `plan.partners`, `plan.lockedNote`, `partnerShortfall` when `placed < weekly_target`. The partner's name falls back to `t('today.partner')`; the target comes from the member's `MemberPlanResponse.weekly_target`
  - Why: research §Selected Approach and §States and design; AC-3.1 to AC-3.4; W6 decisions 5, 8, 13; user requirement (states loading, empty, error, offline, locked)
  - Success: nothing renders `null`, `undefined` or `NaN` text; no `Modal` import; no `presentation` option
  - Validation: `npm run lint -w @cotraining/mobile` and `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.5: Add `apps/mobile/app/plan.tsx` (`export { default } from '../features/plan/PlanScreen';`) and `<Stack.Screen name="plan" />` inside `Stack.Protected guard={signedIn && hasPact}` in `apps/mobile/app/_layout.tsx:47-50`
  - Why: research §App structure; apps/mobile/AGENTS.md (route files only re-export; a pact route sits under `hasPact`)
  - Success: `/plan` is a route only with a pact
  - Validation: Step 6.3

### [ ] Phase 6: Today and route tests

<!-- parallelizable: false -->

- [ ] Step 6.1: In `apps/mobile/features/today/TodayScreen.tsx`, after the `owesInvite` key (`:101`), render `{pact.status === 'active' && <ActionButton label={t('today.plan')} onPress={() => router.push('/plan')} />}`, and add "and the Plan your week key once the pact is active" to the header comment
  - Why: user requirement (Today links to /plan); UX-SPEC 5 row 5; Open Decision 6
  - Success: the key exists for an active pact only; Today makes no new request
  - Validation: Step 6.2
- [ ] Step 6.2: In `apps/mobile/features/today/TodayScreen.test.tsx`, for `da` and `en`: an active pact shows `today.plan` and pressing it calls `push('/plan')`; a pending pact shows no plan key; the existing no-pact negative control also asserts no `today.plan` text
  - Why: AC-8.5 stays proven; user requirement
  - Success: the cases pass; removing the `active` condition fails the pending case
  - Validation: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx`
- [ ] Step 6.3: In `apps/mobile/features/pact/routes.test.tsx`, add `jest.mock('../../lib/api/planning', ...)` (all calls `jest.fn()`, `getCurrentWeek` resolving `week()`), and two cases mirroring `:151-197`: with no pact `initialUrl: '/plan'` does not end at `/plan`; with an active pact it does
  - Why: research §App structure (AC-8.5 via `hasPact`); A10 (no network from a test)
  - Success: both cases pass
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx`
- [ ] Step 6.4: In `apps/mobile/components/CameraLivePill.routes.test.tsx`, add only `jest.mock('../lib/api/planning', ...)` with `getCurrentWeek`/`getWeek` resolving `week()` beside the existing api mocks (`:40-50`); leave the route discovery and `seed` unchanged
  - Why: research Open Decision 4 of the route test (the seed covers every non-welcome route with a pact, `:69-80`); user requirement (the camera-live route test still covers /plan); A10
  - Success: the suite lists `/plan` among its routes and passes live and idle for it
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx`

### [ ] Phase 7: Screen tests and negative controls

<!-- parallelizable: false -->

- [ ] Step 7.1: Add `apps/mobile/features/plan/PlanScreen.test.tsx`, in the harness of `features/today/TodayScreen.test.tsx:1-50` (mocked `expo-router` `useRouter`, `lib/api/pact`, `lib/api/planning`, `lib/api/config`, `features/plan/clock` with `nowMs` returning a fixed `Date.parse('2027-03-20T10:00:00Z')` unless a case overrides it; QueryClient `retry: false`; seeded `useSession` with `me()` and an `authed` that calls through), every case for `da` and `en`: loading (`plan-loading`), inactive pact (no planning call made), empty (`plan-empty` with the target), error (`plan-error`, Retry refetches), offline (a `network` ApiError → `plan-offline`), locked (`plan-locked`, both members' sessions, partner shortfall words when `placed 0` of `3`), partner hidden before lock (`partnerPlanned` text and no partner session rendered), saving exactly the target calls `putWeekPlan` with three slots whose `start_at` equal `localToInstant` and whose `label` is `plan.defaultLabel`, and a 409 `two_on_one_day` on save shows its refusal copy
  - Why: user requirement (states with tests); AC-3.1, AC-3.2; W6 decisions 5, 8
  - Success: all cases pass
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx`
- [ ] Step 7.2: Add to `PlanScreen.test.tsx` the over-target negative control: with target 3 and three days chosen, pressing a fourth day chip leaves the count at three, the chip reports `disabled`, `plan.targetReached` shows, and `putWeekPlan`, when saved, receives exactly three slots; and with two chosen `plan.save` is disabled and `putWeekPlan` is never called
  - Why: task negative control ("planning more sessions than the weekly target is refused in the UI and a test proves it")
  - Success: passes; temporarily changing `canAddSlot` to `<=` in `week.ts` makes this case fail (recorded in the changes log, then the edit is undone and the case passes again)
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "target"`
- [ ] Step 7.3: Add to `PlanScreen.test.tsx` the after-start negative control: a locked week with an own session at `2027-03-23T07:00:00Z`; with `nowMs` one minute before it `plan-reschedule-<id>` exists; with `nowMs` equal to it and one minute after it the key is absent; and choosing a target and sending calls `requestReschedule(..., sessionId, newStartAt)`; a pending request shows `reschedulePending` with the original time still shown; an approved one shows the moved time and the `rescheduled_from` time; a declined one shows `rescheduleDeclined`; with the quota used no key is offered on a second session; a 409 `slot_started` shows its copy
  - Why: task negative control ("a reschedule offered after the slot has started fails a test"); AC-3.4; W6 decision 12
  - Success: passes; temporarily removing the `nowMs < slot` term from `canOfferReschedule` makes the "equal" and "after" cases fail (recorded in the changes log, then undone)
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "reschedule"`
- [ ] Step 7.4: Add to `PlanScreen.test.tsx` the partner-answer cases: the partner's session with a pending request shows `answerPending`, `approve` calls `respondReschedule(..., id, true)` and `decline` calls it with `false`; a 409 `window_closed` shows "the original time stands"; on the member's own session the approve key never renders; and the check-in entry point: with `CheckInEntry` mocked, it is rendered with the session id for each own planned session of a locked week and never on a planning week or the partner's row
  - Why: research Open Decision 5; AC-3.4 ("without approval the original stands"); user requirement (entry point)
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "partner|check-in"`

### [ ] Phase 8: Docs

<!-- parallelizable: false -->

- [ ] Step 8.1: In `apps/mobile/AGENTS.md`, add `plan.tsx` (screen 6, under `hasPact`) to the `app/` layout row, a `features/plan/` row (`PlanScreen`, `SlotPicker`, `SessionRow`, `CheckInEntry` the next slice's entry point, `week.ts` pure zone and rule functions, `clock.ts` the one wall-clock read, `queries.ts`), `planning.ts` in the `lib/api/` row, and "Since W7 (`wp3-mobile-plan`) it holds screen 6, Plan week at `/plan`" in the Overview
  - Why: platform rule 7 (docs ship with code); apps/mobile/AGENTS.md layout table convention
  - Success: every new file is named in the layout table
  - Validation: `(manual verification)` by reading the table against `git status`
- [ ] Step 8.2: In `docs/DECISIONS.md`, insert `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)` directly before `## David's decisions`, opening "Taken unattended on the plan's recommendation; David may override any of them" and listing: (1) `/plan` under `hasPact`, one screen, reschedule inline; (2) day and time chips, 30-minute steps 05:00 to 22:00 pact time (proposal), no picker dependency; (3) the slot label is the catalogue word `plan.defaultLabel` because `SlotLabel` has `min_length=1` (`services/api/cotraining/http/fields.py:63`), no label or tag field yet; (4) zone arithmetic by `Intl.DateTimeFormat` `formatToParts` in `week.ts`, Hermes support to be confirmed on a device build (David's); (5) the reschedule quota mirrored as `RESCHEDULES_PER_USER_PER_WEEK`, counted from the visible `reschedule` of each own session, with `quota_exhausted` still mapped; (6) the partner answers a pending request on the partner's row; (7) Today shows "Plan your week" for any active pact without a week call; (8) `ApiError.code` carries a 409's `detail`; (9) `CheckInEntry` renders nothing until `wp5-manual-checkin-mobile`; (10) the next week is shown once the current week has locked
  - Why: user requirement (W7 decisions section); research §Open Decisions ("logged in the W7 decisions section")
  - Success: the section exists once with that exact heading
  - Validation: `grep -c "^## W7 decisions (slice wp3-mobile-plan, 2026-12-27)$" docs/DECISIONS.md` prints 1

### [ ] Phase 9: Validation

<!-- parallelizable: false -->

- [ ] Step 9.1: Run project-wide validation with this slice's files staged (`git -C C:/dev/af-wt/wp3-mobile-plan add apps/mobile docs/DECISIONS.md`; staging only, never a commit)
  - Commands: `node scripts/check.mjs` from `C:/dev/af-wt/wp3-mobile-plan`; also `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile` for the counts
- [ ] Step 9.2: Confirm the scope: `git -C C:/dev/af-wt/wp3-mobile-plan status --short` lists only `apps/mobile/**`, `docs/DECISIONS.md` and `.rpi-tracking/**`; nothing under `services/`, `infra/`, `apps/web`, `packages/`
- [ ] Step 9.3: Confirm the D6 bounds: `grep -rniE "expo-camera|expo-notifications|WebSocket|EventSource|eas " apps/mobile/features/plan apps/mobile/lib/api/planning.ts` finds nothing
- [ ] Step 9.4: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 9.5: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The repo check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (verification)
- The mobile suite passes, including the new suites — Command: `npm test -w @cotraining/mobile` — Traces to: user requirement (states with tests)
- The over-target negative control passes and fails when `canAddSlot` is loosened — Command: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "target"` — Traces to: user requirement (negative control 2)
- The after-start negative control passes and fails when the time term is removed — Command: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "reschedule"` — Traces to: user requirement (negative control 1); AC-3.4
- The modal guard covers the new files — Command: `npm test -w @cotraining/mobile -- components/modal-guard.test.ts` — Traces to: user requirement (modal guard covers /plan)
- The camera-live route test covers `/plan` — Command: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx` — Traces to: user requirement; AC-4.11
- `/plan` does not exist without a pact — Command: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx` — Traces to: AC-8.5
- The catalogues match and plan copy holds no digit — Command: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts features/pact/rules.test.ts` — Traces to: user requirement (da and en); W6 wp8 decision 10
- The W7 section exists once — Command: `grep -c "^## W7 decisions (slice wp3-mobile-plan, 2026-12-27)$" docs/DECISIONS.md` — Traces to: user requirement (file ownership)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Pact-zone formatting works in the Hermes runtime of the development build — How to verify: David opens `/plan` on a device build against the local API with a pact in `Europe/Copenhagen` and a device in another zone, and checks that the day chips and a saved slot show the pact's local time — Traces to: research Open Decision 3
- The screen reads correctly in both languages and the camera-live pill is not covered — How to verify: on a device, switch da/en in Settings, open `/plan`, start a synthetic live session, and check the pill stays visible over the expanded reschedule row — Traces to: user requirement (pill stays mounted)
- The touched files were the only ones changed — How to verify: Review reads `git status` against "Files this plan touches" — Traces to: user requirement (file ownership)

## Testing

Characterisation first: Phase 0 records the mobile suite's and the typecheck's counts before any edit, and Steps 1.1 and 6.1 change existing modules only additively, so every existing case of `http.test.ts`, `pact.test.ts`, `TodayScreen.test.tsx`, `features/pact/routes.test.tsx` and `CameraLivePill.routes.test.tsx` must keep passing unchanged. Suites: `lib/api/http.test.ts`, `lib/api/planning.test.ts`, `features/plan/week.test.ts`, `features/plan/queries.test.tsx`, `features/plan/PlanScreen.test.tsx`, `features/pact/rules.test.ts`, `features/today/TodayScreen.test.tsx`, `features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx`, `components/modal-guard.test.ts`, `lib/i18n/catalogues.test.ts`, all under `node scripts/check.mjs`. Negative controls: Step 7.2 (loosen `canAddSlot` → the over-target case fails), Step 7.3 (drop the time term → the after-start cases fail), Step 2.1 (change the mirrored quota → the drift case fails), Step 4.2 (a digit in plan copy fails), each run once, recorded in the changes log with its failing output, then undone by re-editing the new file (for a tracked file, `git -C <worktree> checkout -- <file>` is the restore) and the suite rerun green. No test reaches a network: every API module is mocked or given an injected fetch.

Why it was not caught: N/A - new feature, nothing existed to catch

## Falsifiable Verification

- A member cannot select more slots than the weekly target. Fails when: the Step 7.2 case reports a fourth selected day, a non-disabled fourth chip, or `putWeekPlan` called with more than three slots
- No reschedule is offered once the slot has started. Fails when: `plan-reschedule-<id>` is found with `nowMs` equal to or after `slot_start_at` in Step 7.3, or `canOfferReschedule` returns true at `slot` in `week.test.ts`
- A request without approval leaves the original time shown. Fails when: the Step 7.3 pending case does not show the original time, or the Step 7.4 `window_closed` case shows the new time
- Before the lock the partner's days are hidden. Fails when: the "partner hidden before lock" case in Step 7.1 finds a partner `plan-session-*`
- `/plan` exists only with a pact. Fails when: `features/pact/routes.test.tsx` ends at `/plan` with no pact
- The camera-live pill shows on `/plan`. Fails when: `CameraLivePill.routes.test.tsx` reports `/plan` without an indicator while live, or does not list `/plan`
- Slot instants are in the pact zone across DST. Fails when: `week.test.ts` gives `localToInstant('2027-03-29', 600, 'Europe/Copenhagen')` other than `2027-03-29T08:00:00Z`
- The slice stays in its files. Fails when: `git status --short` shows a path under `services/`, `infra/`, `apps/web` or `packages/`
- The repository check is green. Fails when: `node scripts/check.mjs` exits non-zero

## Bug Class and Guard

N/A - new feature; no defect class is being fixed.

## Risks

- Hermes may lack `timeZone` or `formatToParts` support — Mitigation: jest proves the logic on Node; the W7 decision and the Manual success criterion put a device check before release; the API offers no offset fallback, so a gap would be a new API field and David's call.
- `infra/verify.mjs` inside `check.mjs` needs a Bicep CLI — Mitigation: if it is missing the check fails for a reason outside the slice; record it in the changes log, run the remaining steps with `--keep-going`, and do not install tools beyond the repo's commands.
- The parallel slice `wp5-manual-checkin-api` also adds a W7 section to `docs/DECISIONS.md` before `## David's decisions` — Mitigation: insert as a self-contained block so a rebase conflict resolves by keeping both sections unchanged (a `rebased` seal result, rpi-conventions "Merging a reviewed slice").
- The quota count from the session's visible `reschedule` can undercount when a session had a declined then a newer request — Mitigation: the server stays authoritative and `quota_exhausted` maps to copy (Step 1.3, 7.3).
- `CameraLivePill.routes.test.tsx` is slow (about 28 s cold) — Mitigation: only a mock is added; its 60 s per-test limit stays.
- Two weeks of chips plus session rows make a long screen — Mitigation: sections in one `ScrollView`; the time chips for one focused day only.

## Open Decisions (resolve before implementing)

All are taken unattended on the recommendation and recorded in the W7 decisions section (Step 8.2); none blocks.

- Time grid — Recommended: 30-minute chips 05:00 to 22:00 pact time, named constants in `week.ts` (research Open Decision 1). Impact if deferred: none; one constant change.
- Session label — Recommended: send the catalogue word `plan.defaultLabel`. This changes the research's first recommendation (empty label): the code shows `SlotLabel` has `min_length=1` (`services/api/cotraining/http/fields.py:63`), which the research named as the fallback. Impact if deferred: an empty label would be refused 422.
- Zone arithmetic — Recommended: `Intl.DateTimeFormat` `formatToParts`, confirmed on a device by David (research Open Decision 3). Impact if deferred: a device-only zone error would show wrong times.
- Reschedule quota — Recommended: mirror `RESCHEDULES_PER_USER_PER_WEEK = 1`; statuses `pending`, `approved`, `declined` are confirmed in `services/api/cotraining/app/planning/commands.py:65-67`, and the server counts pending and approved (`:402`) (research Open Decision 4). Impact if deferred: none.
- Partner answers — Recommended: include approve and decline on the partner's row (research Open Decision 5). Impact if deferred: the approval state never changes in the app.
- Today's key — Recommended: show "Plan your week" for any active pact, without a week query. This narrows the research's recommendation (label chosen by a week query): a week call on Today would make every route test that renders Today (`features/auth/routes.test.tsx`, `features/pact/routes.test.tsx`, `CameraLivePill.routes.test.tsx`) fetch, for a label difference only. Impact if deferred: Today does not distinguish a planned from an unplanned week; a later slice can add it.
- Which week is "the coming week" — Recommended: show the current week (from `getCurrentWeek`) and, once it has locked, the next Monday's week (`getWeek`), because the lock falls on the Sunday before a week (`services/api/cotraining/domain/planning.py` `planning_open`, `due_week_starts`). Impact if deferred: a member could not plan next week while this week runs.

## Out of Scope

- Any check-in UI, route or call — Reason: the next slice `wp5-manual-checkin-mobile` (task); only the empty `CheckInEntry` is added
- A session label field and preset tags — Reason: no UX copy for them (research Open Decision 2); the default label meets the API
- Week results, streak and week close — Reason: not served yet (research §Potential Next Research, W6 decision 1)
- Plan reminders and any push — Reason: W16 and D6 bounds
- Camera, realtime, `eas` commands — Reason: D6 bounds (task)
- Any change to `services/`, `infra/`, `apps/web`, `packages/contracts` — Reason: file ownership (task)
- A native date-time picker — Reason: research Alternative B (native dependency, device zone, sheet over the pill)
- Making the hosted tick lock weeks — Reason: `infra/` slice and David's (W6 decision 14)
