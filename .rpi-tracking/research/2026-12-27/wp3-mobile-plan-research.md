<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: research:wp3-mobile-plan -->
# Research: wp3-mobile-plan (screen 6, Plan week, `/plan`)

**Commit:** 6b410b8502a6fefa86f06187cf7c0ecbfd2c7e67
**Branch:** run/wp3-mobile-plan
**Repo:** cotraining (worktree C:/dev/af-wt/wp3-mobile-plan)
**Date:** 2026-12-27

Build screen 6 in `apps/mobile`: plan the coming week's sessions against the pact's weekly target, see both plans after the lock, and reschedule a session before its slot starts within the per-week limit, showing the partner-approval state (AC-3.1 to AC-3.4), through typed calls in `lib/api` and TanStack Query. Today links to it. A planned session gets an entry point for the next slice's manual check-in, with no check-in UI here. Research only; no code written. The worktree has no `node_modules` yet (`npm ci` is owed before any check); no check was run in this stage.

## Scope and Success Criteria

- Scope in: `apps/mobile` (`features/plan/`, `lib/api/planning.ts`, `app/plan.tsx`, `app/_layout.tsx` guard entry, i18n catalogues, Today's link, `lib/testing/fixtures.ts` additions, `apps/mobile/AGENTS.md` layout rows) and a new `W7 decisions (slice wp3-mobile-plan, 2026-12-27)` section in `docs/DECISIONS.md`. Out: `services/`, `infra/`, `apps/web`, `packages/contracts` (read only), any check-in UI, camera, push, realtime, eas.
- Assumptions: (1) the planning API in `packages/contracts` at this commit is the contract; no change to it. (2) `docs/DECISIONS.md` W6 `wp3-planning-api` decisions 5 to 7, 12 and 13 are the server rules. (3) Both catalogues, light theme tokens and the landed components are used as W5/W6 did. (4) The session's `label` is required by the API (`SlotRequest.label: string`) but is free text and may be empty; see Open Decisions.
- Success criteria for this research:
  - The planner can write the `lib/api/planning.ts` surface, the query hooks, the screen's states and the test list without re-reading the API.
  - Every rule the UI must enforce client-side (target count, one per day, future only, reschedule before slot start, quota) is traced to a server rule or mirrored setting.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp3-mobile-plan --term PlanScreen --term features/plan --repo C:/dev/af-wt/wp3-mobile-plan` exited 0 with 0 hits across commit, pickaxe, branch, head-file and 3 worktrees; `git branch -a --list "*plan*"` shows only this branch and `run/wp3-planning-api` (the landed backend, related, not the same change); the other open worktrees are `w7a-union` and `wp5-manual-checkin-api` (the API half of the check-in, unrelated).
- Task kind: new - STAGE-INPUT `taskKind` (screen 6 is "spec only" in UX-SPEC section 3 row 6, and no `features/plan` or `/plan` route exists: `apps/mobile/app/` holds `index`, `invite`, `pact`, `profile`, `settings`, `welcome`).
- Premise: N/A - new feature; no behaviour of today is the premise. (Facts the plan relies on are cited in Evidence.)

## Research Questions

1. What exactly does the planning API serve and refuse, and what must the client mirror? (answered: Evidence, API)
2. How does the app structure a screen, its queries, its route guards and its tests today, so the new one mirrors them? (answered: Conventions)
3. How can days and times be chosen in the pact timezone with no date-picker dependency? (answered: Selected Approach, decision 3)
4. How does the screen enforce "no more than the weekly target" and "no reschedule once the slot started", and how are both proven? (answered: Selected Approach, negative controls)
5. How is the partner-approval state shown, and what does the client know about the quota? (answered: Evidence, reschedule)
6. Which states of UX-SPEC section 5 apply to a screen the table does not list? (answered: Evidence, states)

## Selected Approach

**One feature folder `features/plan/` with a single `PlanScreen` (route `/plan`, under the `hasPact` guard), a typed `lib/api/planning.ts`, TanStack Query hooks in `features/plan/queries.ts`, and a pure `features/plan/week.ts` for every zone-aware date computation. Slots are chosen with day and time chips (no new dependency). Reschedule is a per-session action that is rendered only while `now < slot_start_at` and the member's request quota is not used.**

**Rationale:** the pact screens (W5, W6) already settle the shape: route files only re-export (`apps/mobile/AGENTS.md` Conventions), bearer calls go through `useSession.authed` (`features/pact/queries.ts:70-76`), refusals map by status to copy (`lib/api/pact.ts:110-124`), and a pact route lives under `hasPact` (`app/_layout.tsx:47-50`). The server already validates every rule (W6 decisions 6, 7, 12), so the UI's job is to not offer what the server would refuse, and to show server refusals as plain copy. No date picker exists in `package.json` dependencies (`apps/mobile/package.json:14-37`); `npx expo install` of one is possible but adds a native module to a development build for a seven-day grid that chips cover, so chips are selected (Alternative B).

**Pattern reference:** `features/pact/PactProfileScreen.tsx:133-137` (offline versus error with Retry, test ids), `features/pact/queries.ts:63-166` (hooks, `authed`, `settle`/invalidate), `lib/api/pact.ts:1-125` (typed calls, shape guards, `pactErrorKind`), `features/today/TodayScreen.test.tsx:1-50` (screen test harness: mocked `expo-router`, mocked `lib/api/*`, QueryClient wrapper, `da`/`en` loops).

**Implementation impact (preview, not a plan):**

- New `apps/mobile/lib/api/planning.ts`: `getCurrentWeek(pactId)`, `getWeek(pactId, weekStart)`, `putWeekPlan(pactId, weekStart, slots)`, `requestReschedule(sessionId, newStartAt)`, `respondReschedule(sessionId, approve)`, shape guards `asWeek` / `asSession`, and `planningErrorKind(err)`. Types are aliases of `components['schemas']` (`WeekResponse`, `MemberPlanResponse`, `SessionResponse`, `RescheduleResponse`, `SlotRequest`). Needs one addition to `lib/api/http.ts`: `Method` has no `PUT` (`http.ts:35`), and a 409's `detail` code is dropped by `errorFor` (`http.ts:44-56`; it is read only for 422). Both are within `apps/mobile`.
- New `features/plan/`: `PlanScreen.tsx` (+ test), `queries.ts` (+ test), `week.ts` (+ test), `SlotEditor` and `SessionRow` parts, `routes` coverage in the existing route tests.
- New `app/plan.tsx` (re-export), and `<Stack.Screen name="plan" />` inside the `signedIn && hasPact` group of `app/_layout.tsx:47-50`.
- `features/today/TodayScreen.tsx`: a "Plan your week" key to `/plan` when the pact is active (UX-SPEC section 5 row 5 names it as the primary key when the week is unplanned). It must not disturb AC-8.5: with no pact Today stays invite-only (`TodayScreen.tsx:27-38`, its negative control).
- `lib/i18n/da.ts`, `en.ts`: a `plan` namespace; `lib/testing/fixtures.ts`: week, plan and session builders (synthetic, `opaque()` for id-like values).
- `features/pact/rules.ts`: mirror `reschedules_per_user_per_week` (1) and the plan lock time, with `rules.test.ts` reading `settings.py` as it does for the others (`rules.ts:1-5`); add a digit check on plan copy (W6 decision 10 pattern).
- `apps/mobile/AGENTS.md` layout table and `docs/DECISIONS.md` W7 section.

## Evidence

### Codebase (anchored at 6b410b8)

API contract (what the screen calls):

- `packages/contracts/openapi.json:2459` `GET /v1/pacts/{pact_id}/weeks/current` (operation `getCurrentWeek`; "The pact's current week: its first week until it starts, then the week holding now"); `:2520` `GET .../weeks/{week_start}` (`getWeek`); `:2588` `PUT .../weeks/{week_start}/plan` (`putWeekPlan`, body `PlanRequest`, answers `WeekResponse`); `:2669` `GET /v1/sessions/{session_id}`; `:2727` `POST .../reschedule` (body `RescheduleBody`, answers `SessionResponse`); `:2798` `POST .../reschedule/respond` (body `RescheduleAnswer`, answers `SessionResponse`). 404 = "no such pact, week or session for this caller", 409 = "the planning state refuses it; detail is the code".
- `packages/contracts/src/schema.d.ts:1024-1047` `WeekResponse`: `week_start` (date), `status` (`planning` or `locked`, string), `locks_at`, `locked_at`, `week_id` (null for a week nobody planned), `plans: MemberPlanResponse[]`.
- `schema.d.ts:741-759` `MemberPlanResponse`: `user_id`, `weekly_target`, `planned`, `sessions_visible`, `sessions`, `source`, `placed`.
- `schema.d.ts:~915-975` `SessionResponse`: `id`, `user_id`, `pact_id`, `pact_week_id`, `week_start`, `scheduled_day`, `slot_start_at`, `label`, `tags`, `status`, `rescheduled_from`, `reschedule: RescheduleResponse | null`. `RescheduleResponse` (`:902-925`): `id`, `new_start_at`, `requested_by`, `requested_at`, `responded_by`, `responded_at`, `status` (string).
- `schema.d.ts:845-851,979-995` `PlanRequest{slots}` of `SlotRequest{start_at, label, tags=[]}`; `RescheduleBody{new_start_at}`; `RescheduleAnswer{approve}`.
- `PactResponse.timezone` and `MemberResponse.weekly_target` exist (`schema.d.ts:~795, 779`), so the pact's zone and each member's target come from the already-cached pacts list (`useCurrentPact`), with no extra call.

Server rules the UI must mirror or not offer (`docs/DECISIONS.md`, section "W6 decisions (slice wp3-planning-api, 2026-12-26)", lines 447-464):

- Decision 6: a plan is the whole week: exactly the target of slots, each starting after now, inside the local week (Monday 00:00 to the next Monday 00:00 in the pact zone), at most one per local day; settable or replaceable until the lock; a replace deletes the member's sessions of that week.
- Decision 7: stable 409 codes: plan `count_mismatch`, `start_in_past`, `outside_week`, `two_on_one_day`; reschedule `slot_started`, `quota_exhausted`, `new_in_past`, `new_outside_week`; and `pact_not_active`, `week_outside_pact`, `too_late`, `week_not_locked`, `session_not_planned`, `not_session_owner`, `not_partner`, `reschedule_pending`, `no_pending_request`, `already_answered`, `window_closed`.
- Decision 5 (AC-3.1): before the lock a member sees their own sessions and only whether the partner planned (`planned`, `source`, `placed`, `sessions` hidden: `sessions_visible` false); from the lock both plans are visible to both.
- Decision 12 (AC-3.4): reschedule only on a locked week (before it, plan again); the quota counts the member's pending and approved requests of the week (`reschedules_per_user_per_week`, default 1 at `services/api/cotraining/settings.py:61`); a decline frees it; one open request per session; approval moves the start only strictly before both the original and the new start, otherwise `window_closed` and the original stands; the new start may not land on a day the member already trains; unanswered requests never expire and keep counting.
- Decision 13: only active pacts are planned (`pact_not_active`); the plan lock is Sunday 20:00 pact time (`settings.py:51-53`, `plan_lock`).
- Decision 8: a member who never plans in the first week is auto-planned with zero sessions; the screen must therefore render a locked plan of fewer than the target (the `placed < weekly_target` case) with plain words, not as an error.
- `docs/DECISIONS.md` W6 decision 5 also says the session by id is "cotraining-D8's address for the manual check-in": the entry point on a planned session targets `/v1/sessions/{session_id}`, so the session `id` is what the next slice needs.

App structure (what to mirror):

- `apps/mobile/app/_layout.tsx:47-50` pact routes sit in `Stack.Protected guard={signedIn && hasPact}`; `:36-45` the signed-in group. `/plan` joins the first (it needs a pact; AC-8.5 means a cold link without a pact lands on Today).
- `apps/mobile/AGENTS.md` Conventions: route files only re-export screens; route-level tests live in `components/` or `features/`; `CameraLivePillRoutes` renders every file under `app/` through the real layout, so `/plan` is covered by `components/CameraLivePill.routes.test.tsx` without editing it (it seeds a pact for pact routes, `:1-60` shows the per-route seeding, which the planner must read to confirm `/plan` is seeded: see Open Decisions 4); `components/modal-guard.test.ts` scans every source file, so no `Modal` and no modal presentation in the new code.
- `features/pact/queries.ts:70-76` `usePacts` / `useCurrentPact`; `:98-166` mutation hooks with `authed(bearer => ...)`, `apiBaseUrl()` from `lib/api/config`, `invalidateQueries`. `queries.ts:101-115` shows query keys that must not hold credentials; plan keys hold a pact id and a date only.
- `lib/api/pact.ts:19-48` shape guards throw `ApiError('shape')`; `:110-124` `pactErrorKind` maps by status (404 expired, 429, 409 conflict, network, 503).
- `lib/api/http.ts:35` `Method = 'GET' | 'POST' | 'PATCH' | 'DELETE'` (no PUT); `:44-56` `errorFor` reads `detail` only for 422.
- `features/today/TodayScreen.tsx:74-107` the pact view; the actions at `:100-101` (`owesSignature`, `owesInvite`) are where a "Plan your week" key joins. The screen tests (`TodayScreen.test.tsx:1-50`) mock `expo-router` as `{ useRouter }` and `lib/api/pact`.
- `features/pact/PactProfileScreen.tsx:133-137` offline is `pactErrorKind(error) === 'network'` with test id `pact-profile-offline`; the app has no NetInfo dependency (`package.json`), so "offline" means a `network` ApiError. `lib/i18n/da.ts:224,240` the existing offline copy ("Du er offline. ... når du er tilbage").
- `components/`: `Cast`, `PactBand`, `ScreenHeader` (`underChrome`), `TabBar`, `MemberAvatar`, `metrics.ts`; `features/auth/ui.tsx`: `ActionButton`, `ErrorText`, `Field`, `Checkbox`, `Screen`, `styles`; `features/pact/Skeleton.tsx` (variants `card`, `people`).
- `features/pact/rules.ts:1-5,14-17` mirrored settings with a drift test; `WEEKLY_TARGET_MIN/MAX` 1 and 6.
- `lib/testing/fixtures.ts` is the only home of synthetic builders (`me`, `pact`, `twoMembers`, `opaque`); `TodayScreen.test.tsx:20` imports them.

States and design:

- UX-SPEC section 3 row 6: screen 6 Plan week, `/plan`, AC-3.1 to 3.4, "spec only" (no prototype). UX-SPEC section 5 has no row for screen 6, so its states are derived from the stated families (`empty`, `partial`, `conflict`, `stale`, `slow`, `unavailable`) and the nearest rows: row 5 Today (week unplanned: "Plan your week" primary; skeleton while loading; stale cache with "Couldn't refresh. Retry." and last-updated time; partner data missing shows "Mette's day is loading" and still lets you act on yours), and the rule "nothing renders null, undefined or NaN: a missing value shows its words". Mapping for this screen: loading = skeleton; empty = nothing planned yet (target shown, add slots); error = "Couldn't load the week. Retry."; offline = network kind with its own words; locked = week `status` locked: plan read-only, both plans shown, reschedule offered; partial = partner planned but hidden before lock ("Mette has planned" without days); conflict = a 409 code mapped to plain copy.
- UX-SPEC section 4 reading order and PATTERNS: the pill stays mounted by the layout, so `/plan` passes `underChrome` to `ScreenHeader` (`apps/mobile/AGENTS.md`, W5 decision 2). No toast, sheet or Modal (modal guard); saved/answered confirmations are inline polite live-region text (W6 wp8 decision 5).
- `docs/DECISIONS.md` W6 wp8 decisions 7 and 10 set the guard patterns: no forbidden-word controls, and digits in copy only by interpolation.

### External

- None used. No library is added. (Intl.DateTimeFormat with a `timeZone` option is a platform feature; `Intl.DateTimeFormat.supportedLocalesOf(['da'])` returned `['da']` under Node today, 2026-12-27; Hermes support of `timeZone` formatting and `formatToParts` in the app runtime is not verified here: see Open Decisions 3.)

### Conventions Observed

- Route file re-exports a screen; screens, tests, hooks live in `features/<name>/` - `app/` files, `apps/mobile/AGENTS.md`.
- Typed API calls take `(baseUrl, bearer, ..., fetchImpl?)`, wrap `requestJson`, validate shape - `lib/api/pact.ts:56-100`.
- Hooks call `authed((bearer) => call(apiBaseUrl(), bearer, ...))` - `features/pact/queries.ts:70-76,98-166`.
- Every screen string in both catalogues, `en` typed as `typeof da`, key-set test - `apps/mobile/AGENTS.md` Conventions; `lib/i18n/da.ts`, `en.ts`.
- Numbers in copy come from `rules.ts` by interpolation, drift-tested against `settings.py` - `features/pact/rules.ts`, `rules.test.ts`.
- Colours and sizes from `lib/tokens` / `components/metrics.ts` / `lib/theme.ts`; no raw hex, no icon library, no emoji - `apps/mobile/AGENTS.md`.
- A feature's bearer call never touches the token store - `lib/auth/session.ts` only.
- Tests: jest-expo + React Native Testing Library, `QueryClient` with `retry: false`, mocked `expo-router` and `lib/api/*`, `da` and `en` both asserted, synthetic ids by `opaque()` - `features/today/TodayScreen.test.tsx:1-50`.
- D6 bounds: no camera, push, realtime; `lib/live/` holds state only - `apps/mobile/AGENTS.md` Boundaries.

## Alternatives Evaluated

### Alternative A: one screen, chips for day and time, per-session reschedule rows (selected)

- Summary: see Selected Approach.
- Pros: no dependency or native module; zone arithmetic isolated in a pure, testable `week.ts`; both rules (target, not-after-start) are visible in the render and in tests.
- Cons: coarser than a native picker (time in fixed steps, for example every 30 minutes from 05:00 to 22:00); custom accessibility work for the chips.
- Rejected because: n/a.

### Alternative B: a native date-time picker (`@react-native-community/datetimepicker` or similar)

- Summary: native pickers per slot.
- Pros: familiar input, validation by the OS.
- Cons: new native dependency in a development build (a rebuild is David's, `eas` is barred, `AGENTS.md` Boundaries); the OS picker works in the device zone, not the pact's zone, so the pact-zone requirement (task: "days and times in the pact timezone") needs conversion anyway; iOS pickers present as modal-like sheets that can cover the camera-live pill (the pill rule, `components/modal-guard.test.ts` guards only `Modal` imports and cannot see third-party sheets, per AGENTS.md).
- Rejected because: the pill rule and the zone requirement (AGENTS.md Conventions; modal-guard header comment) make it the riskier choice for no AC gain.

### Alternative C: free-text time fields (`HH:MM`)

- Summary: a text field per slot.
- Pros: smallest code.
- Cons: parse and error states for each slot; no way to show the day names the server splits on.
- Rejected because: more failure states than chips, no gain.

### Alternative D: build the reschedule as a separate route `/plan/reschedule/[id]`

- Summary: own screen for the move.
- Pros: room for the approval state.
- Cons: a second route needs its own guard, route-test seeding and the modal-guard attention; the task names one screen at `/plan`.
- Rejected because: the task fixes a single route; reschedule is an inline expansion of a session row.

## Open Decisions for the User

None blocks the build; each is taken on the recommendation below and logged in the W7 decisions section, David may override.

1. **Time grid.** Recommended: day chips Monday to Sunday of the displayed week and time chips in 30-minute steps from 05:00 to 22:00 pact time (numbers in `week.ts` named constants, shown as proposals in the W7 decisions). Alternative: any minute. The server accepts any instant (`SlotRequest.start_at`).
2. **Session label.** The API requires `label: string` (`schema.d.ts` `SlotRequest`) and the UX has no word for it. Recommended: send an empty-string label for a slot unless the server refuses it (`plan_label_max_chars` 80 at W6 decision 9 is a maximum, no minimum is recorded), and offer an optional one-line label field plus up to the preset tags later; the planner must confirm the empty label is accepted by reading `services/api/cotraining/http/fields.py` (`SlotLabel`) and the route tests before relying on it. If the server needs a non-empty label, use a Danish/English default word per session ("Træning" / "Workout") from the catalogues.
3. **Zone arithmetic on Hermes.** Recommended: compute pact-zone wall time with `Intl.DateTimeFormat(..., { timeZone }).formatToParts` in `week.ts` and test it with fixed instants across a DST change (the pact zone defaults to the user's `timezone`, DST on 2027-03-28 for Europe/Copenhagen is a good case). Verify `timeZone` support in the Hermes build used by Expo SDK 58 before the plan relies on it; if absent, a fallback is a server-supplied offset, which the API does not offer.
4. **Reschedule quota known client-side.** The API does not serve the limit (it is a setting, `settings.py:61`). Recommended: mirror `RESCHEDULES_PER_USER_PER_WEEK = 1` in `rules.ts` with a drift test, count the member's sessions of the week whose `reschedule` is not null and whose status is not declined, and still map a `quota_exhausted` 409 to plain copy. The planner should confirm what `RescheduleResponse.status` values are (`pending`, `approved`, `declined` is inferred from decision 12, not cited from code): read `services/api/cotraining/app/planning/model.py`.
5. **Partner approval from the partner's side.** The task text asks only for showing the approval state to the requester, but the partner's plan is visible after lock and `respondReschedule` exists. Recommended: include approve and decline on the partner's session row when a reschedule is pending, because otherwise a requester's request can never resolve and the approval state is unreachable in practice; this adds no new endpoint. If David wants it left out, it is one component and its tests.
6. **Today's key.** UX-SPEC section 5 row 5 makes "Plan your week" the primary key when the pact is active and the week unplanned. Recommended: show it for an active pact while the current week's own plan is not set; otherwise a secondary link "View the week". Needs `getCurrentWeek`, which Today does not call yet (`TodayScreen.tsx` reads only the pacts list): either add the week query to Today (one more request) or show the link always. Recommended: always show one key, label chosen by the week query when it has loaded.

## Potential Next Research

- The manual check-in entry point - Reason: the next slice (`wp5-manual-checkin-mobile`) needs the session `id` and a stable route; this slice only leaves a `testID`-bearing, disabled-by-nothing placeholder link target, not a route. Reference: W6 decision 5, cotraining-D8.
- Streak and week-close (W7 server) - Reason: `pact_weeks.succeeded/failed` exist but are not served; the plan screen shows no result of a week. Reference: W6 decision 1.
- Plan reminders (`plan_not_set` push) - Reason: W16, D6 bars push I/O. Reference: W6 decision 4.
- Hosted tick has no database login, so no week locks hosted - Reason: the screen can only show a locked week against a local or later-hosted API. Reference: W6 decision 14.
