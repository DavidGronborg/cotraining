<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile | agent: research:wp6-streak-recap-mobile -->
# Research: wp6-streak-recap-mobile (screen 18 Streak, screen 20 Week recap, Today's chip, on the manual path)

**Commit:** 4b99ebcefb5c8234e1a73275997fd9629af84d34
**Branch:** run/wp6-streak-recap-mobile
**Repo:** cotraining (worktree C:/dev/af-wt/wp6-streak-recap-mobile; no `.rpi-tracking` of its own before this file)
**Date:** 2026-12-27

W8b slice of the CoTraining BUILD wave (pipeline `cotraining`, decisions D6 and D8). The stats and weekly recap API (`562e340`) and the streak visuals (`PactBand`, `StreakChip`, `useStreakMotion`) have landed, but no screen reads either: Today still draws a placeholder `PactBand state="building" weeks={0}` (`features/today/TodayScreen.tsx:182`) and `StreakChip` has no screen caller (DECISIONS wp8-streak-visuals item 7). This research fixes what the two screens, Today's chip and the recap links read, and how, so the plan can be cut without re-investigating. Checks run in this research were read-only; `node_modules` is not installed in the worktree (`ls node_modules apps/mobile/node_modules` printed nothing), so the implementer runs `npm ci` and `uv sync --project services/api` first (CLAUDE.md Commands).

## Scope and Success Criteria

- Scope in: `GET /v1/pacts/{pact_id}/stats` and `GET /v1/pacts/{pact_id}/weeks/{week_start}/recap` as typed calls in `lib/api`; `features/streak` (screen 18 at `/streak`, and the chip on Today), `features/recap` (screen 20 at `/recap/[week]`, and the recap link); two routes under the `hasPact` guard; `da` and `en` catalogue blocks; `apps/mobile/AGENTS.md`; a `W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)` section in `docs/DECISIONS.md`.
- Scope out: `services/`, `packages/`, `infra/`, `apps/web` (not editable); the forfeit ledger and settle (`GET .../forfeits`, `POST .../settle`; not in the task); the best-snap block (no snaps before the gate, D6); share image (AC-6.5's shareable image has no snap source); rescue UI (slice `wp5-rescue-mobile`, screen 19); the pact profile's placeholder band (see Open Decisions 3); any camera, push, media or realtime code.
- Assumptions:
  - `streak_state` is one of the five values `building`, `at_risk`, `rescued`, `lost`, `milestone` (`services/api/cotraining/domain/streak.py:29-34`), although the contract types it `string` (`packages/contracts/openapi.json`, `PactStatsResponse.streak_state`), so the mobile call guards the value.
  - A "closed week" is a week whose `status` is `succeeded` or `failed` (`services/api/cotraining/domain/pact_week.py:31-38`, `TERMINAL`). `planning` and `locked` are open.
  - The Danish copy follows UX-SPEC 11 (native, sentence case, banned words, numbers by interpolation); its native read stays open (UX-SPEC 11, Assumption 7 of DESIGN-DIRECTION).
- Success criteria for this research:
  - The planner can begin without re-investigating the contract, the guards, the route test, the catalogue test or the parallel-slice overlap.
  - The selected approach is supported by cited evidence, and the one thing the API does not serve (hours left) is named, bounded and put to David.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp6-streak-recap-mobile --term streak-recap --term "recap/[week]" --term useRecap --repo C:/dev/af-wt/wp6-streak-recap-mobile` exited 0, `hits: 0` across commit, pickaxe, branch, head-file, worktree-file and worktree-tracking (4 worktrees searched, among them `wp5-rescue-mobile`). A manual look at the app tree confirms it: no `features/streak`, no `features/recap`, no `app/streak.tsx`, no `app/recap/`.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; no screen 18 or 20 exists (file list of `apps/mobile/app` and `features` at 4b99ebc).
- Premise: N/A - new work, no behaviour to confirm. The inputs the task rests on were checked anyway: the endpoints exist (`services/api/cotraining/http/stats.py:175-225`, operation ids `getPactStats`, `getWeekRecap`) and their generated types exist (`packages/contracts/openapi.json`, `PactStatsResponse`, `WeekRecapResponse`, `MemberRecapResponse`, `ForfeitResponse`).

## Research Questions

1. What do the stats and recap endpoints return, and how do they fail? (Answered: Evidence, Codebase, items 1 to 4.)
2. Does the API give the hours left that screen 18's at-risk state shows? (No; item 5, Open Decision 1.)
3. How does the mobile app call the API, guard shapes and map errors, so the new calls match? (Items 6 to 8.)
4. How do guards, the modal guard and the camera-live route test treat a new route, and what must the new routes bring? (Items 9 to 12.)
5. What does Today read, and which tests break when it also reads stats? (Items 13 to 15.)
6. What exactly is "a closed week", and where can a link to its recap sit? (Items 16 to 18.)
7. How do the catalogue and its completeness test constrain the new strings, and where do they collide with `wp5-rescue-mobile`? (Items 19 to 21.)
8. What does UX-SPEC say each state shows? (Items 22 to 24.)

## Selected Approach

Typed `lib/api/stats.ts` + TanStack Query hooks, one pure view-model per screen, the landed `PactBand` and `StreakChip` for every `streak_state`, two routes under the `hasPact` guard, and a recap screen that asks the recap endpoint only after the week read says the week is closed.

**Rationale:** The landed visuals already take `{state, weeks, hoursLeft}` and draw all five states with their words (`components/PactBand.tsx:28-30`, `:56-113`), so screen 18 is a data and state-mapping job, not a drawing job. `features/plan/queries.ts` and `features/checkin/queries.ts` already give the call, key and `authed` pattern, and `useWeek` already answers "is this week closed" with a cached read that Today uses for the week before (`TodayScreen.tsx:66-67`), so the recap guard costs no new endpoint. Guarding by data is the one way open: expo-router's `Stack.Protected` takes a boolean per route, not a function of the URL parameter (`app/_layout.tsx:40-55`), so "reachable only for a closed week" has to be a screen-level state with the recap call disabled until the week is closed, and the negative control asserts the call is never made.

**Pattern reference:** `lib/api/planning.ts:20-48` (shape guards, `planningErrorKind`), `features/plan/queries.ts:19-45` (keys, `useWeek` with the 404 retry rule), `features/pact/routes.test.tsx:191-206` and `:242-262` (the absent and present route cases), `features/verify/VerifyScreen.tsx` with `app/verify/[session].tsx` (a route file that only re-exports its screen).

**Implementation impact (preview, not a plan):**

- `apps/mobile/lib/api/stats.ts` and its test: `getPactStats`, `getWeekRecap`, `asPactStats` (rejects an unknown `streak_state`), `asWeekRecap`, `statsErrorKind`.
- `apps/mobile/features/streak/`: `queries.ts` (`usePactStats`), `rules.ts` (`STREAK_RISK_HOURS`, `RESCUE_WINDOW_HOURS`, mirrored from `settings.py` with a drift test), `view.ts` (pure: stats and weeks to `{state, weeks, hoursLeft}` and the empty rule), `StreakScreen.tsx`, `TodayStreak.tsx` (the chip as a link), tests.
- `apps/mobile/features/recap/`: `queries.ts` (`useWeekRecap`, enabled only for a closed week), `view.ts` (closed rule, week param guard, streak line), `RecapScreen.tsx`, `RecapLink.tsx`, tests.
- `apps/mobile/app/streak.tsx`, `apps/mobile/app/recap/[week].tsx` (re-exports); `app/_layout.tsx` (two `Stack.Screen` entries inside the `hasPact` group, header comment updated).
- `features/today/TodayScreen.tsx` (chip in place of the placeholder band, recap link for a closed previous week); `features/plan/PlanScreen.tsx` (the same link, small); the tests that render Today (mock the stats module).
- `lib/i18n/da.ts` and `en.ts` (blocks `streak` and `recap`); `apps/mobile/AGENTS.md`; `docs/DECISIONS.md`.

## Evidence

### Codebase

Contract and server (read-only, at 4b99ebc):

1. `services/api/cotraining/http/stats.py:62-73` (`PactStatsResponse`): `pact_id, xp, level, streak:int, streak_state:str, milestone:int|null, badges[], members[{user_id, reliability, badges}]`. No hours, deadline or "since" field. The generated schema agrees (`required` is all eight fields).
2. `stats.py:89-108` (`MemberRecapResponse`, `WeekRecapResponse`): recap has `week_start, status, closed_at|null, streak:int|null, xp, members[{user_id, target|null, verified, missed, reliability, rescued?}], forfeits[]`. `rescued` is optional in the generated client (`rescued?: number`, `stats.py:96-98`; DECISIONS wp6 item 16), so the app reads it as `?? 0`. `streak` is the streak after the week (`service.py` `streak=week.streak_after`), with no "before" value, so "streak change" is derived: succeeded shows the count reached, failed shows the streak ended.
3. `stats.py:75-87` (`ForfeitResponse`): the recap's `forfeits[]` carry `user_id`, `creditor_id`, `forfeit_text`, `settled_at`, never an amount or currency (E6-4, DECISIONS wp6 item 9). The recap shows who owes the pact's forfeit text; it neither settles nor shows money.
4. `stats.py:175-225` and `app/stats/service.py:248-256`: both reads answer 404 with one body for a missing pact, a non-member or (recap) a week with no row; the response lists are `200, 401, 404, 422, 503` only, so there is no 409. The recap endpoint does not itself refuse an open week: it returns the week with its current `status`, so "reachable only for a closed week" is the client's rule (UX-SPEC 5 row 20: "week still open: not reachable").
5. Hours left is not served. `streak_state` is computed at the server's `now` from `owed_deadlines` (`domain/streak.py:55-74`, `app/stats/service.py:150-200`); the at-risk window is `streak_risk_hours = 24` (`settings.py:82`) before the earliest deadline, where a deadline is the week end, a rescue row's window, or an open rescue deadline (a missed session's `missed_at` plus `rescue_window_hours = 24`, `settings.py:59`). `SessionResponse` carries no `missed_at` and no rescue deadline (property list: `check_in_mode … week_start`), and `WeekResponse` carries `rescues` and `locks_at` but no close time before the close. So the client can derive an upper bound but not the exact figure. Detail in Open Decision 1.

Mobile structure:

6. `apps/mobile/lib/api/planning.ts:1-48` and `:74-80`: a call is `requestJson(baseUrl, 'GET', path, undefined, { fetchImpl, bearer })` behind a hand-written shape guard that throws `ApiError('shape', …)`; types come from `components['schemas']`. `planningErrorKind` returns `network | unavailable | not-found | shape | <409 code> | conflict | other`. `lib/api/http.ts:9-18` defines the kinds; a 404 is `not-found`, a 503 `unavailable`.
7. `apps/mobile/features/plan/queries.ts:19-45`: keys `['plan', pactId, …]`; `useWeek` is `enabled`-gated and does not retry a `not-found`. `features/checkin/queries.ts:19-27` is the same shape for one session. Every call goes through `useSession` `authed` (AGENTS.md Conventions: no token of its own).
8. `lib/testing/fixtures.ts:161-174` has `week()`, `pact()`, `twoMembers()` (synthetic ids `user-synthetic-*`); the stats fixtures `pactStats()` and `weekRecap()` do not exist and are the slice's to add (synthetic only, AGENTS.md "no app module imports it").
9. `app/_layout.tsx:40-55`: `Stack.Protected guard={signedIn && hasPact}` holds `pact/index`, `pact/terms`, `plan`, `verify/[session]`; `hasPact` is false while the pacts list loads and with no pact (`:23-30`). `/streak` and `/recap/[week]` join that group. A missing route lands on the invite path: `features/pact/routes.test.tsx:191-206` is the template for the absent case, `:242-262` for the present one (route table at `:93-94`).
10. `components/CameraLivePill.routes.test.tsx:105-143, 178-190`: it enumerates every file under `app/` (a `[param]` becomes `synthetic-1`), seeds a signed-in session with a pending pact (active only for `/plan`), and renders each through the real layout while a session is live. New routes are covered with no test edit, but they render with that seed and with `getPactStats`/`getWeekRecap` unmocked there, so the file needs a stats mock and the screens must render a pill-compatible state for a pending pact and for `synthetic-1` as a week (not a date). The file's enumeration test (`:196-211`, `arrayContaining`) is where `/streak` and `/recap/synthetic-1` are added to the named list. The slice's negative control "the camera-live route test covers the new routes" is satisfied by this enumeration plus that list.
11. `components/modal-guard.test.ts` (AGENTS.md Conventions): scans every source file for `Modal` and a modal `presentation`; the new screens use neither (inline states only, no sheet). The guard needs no edit; the slice's check is that it stays green.
12. `components/PactBand.tsx:23-31`: `StreakProps` is `{state:'at_risk', weeks, hoursLeft} | {state: other, weeks}`; `STREAK_STATES` is the one list, compile-checked against the union (`:26-27`); the words come from `pact.state.*`, `pact.weeks`, `pact.hoursLeft` (`:34-41`; `lib/i18n/en.ts:28-40`: `lost: "Nobody's fault"`, plurals `weeks_one/other`, `hoursLeft_one/other`). `StreakChip` is `accessible`, role `text`, with one label (`:111-124`); a link needs a `Pressable` around it with a 44pt target (`components/metrics.ts` `MIN_TARGET`, UX-SPEC 12).
13. `features/today/TodayScreen.tsx:182`: `{pact.status === 'active' && <PactBand state="building" weeks={0} />}` is the placeholder to replace. `:62-67` already reads the current week and the week before (`useCurrentWeek`, `useWeek(prevStart)`), which is where a closed previous week is known.
14. `features/today/TodayScreen.test.tsx:24-36, 58, 125, 147, 180`: the test mocks `lib/api/planning`, `pact`, `checkin` and `config` and asserts `pact-band-block` on an active pact and none otherwise; with a stats read in Today it needs a `lib/api/stats` mock. `features/pact/routes.test.tsx:61-71` and `components/CameraLivePill.routes.test.tsx:45-71` mock the same modules and need the same. `features/pact/PactProfileScreen.test.tsx:125-126, 149-150` assert `pact-band` present and `streak-chip` absent on the profile; leaving that screen untouched keeps those cases green (Open Decision 3).
15. `features/plan/PlanScreen.tsx:300-306`: Plan week shows `useCurrentWeek` and the next week (`NextWeek`, `:210-228`) only; the current week is "the week holding now" (`GET .../weeks/current`, `lib/api/planning.ts:50-52`), so it is closed only past a pact's end. A closed week therefore appears on Plan week only as the week before, which the screen does not read today; the link needs a `useWeek(prev)` read there (the same cached key Today uses, `weekKey`).
16. `features/checkin/verdict.ts:174-176` `previousWeekStart(weekStart)` (Monday minus seven days) and `features/plan/week.ts:85-96` (`weekDays`, `nextWeekStart`), `:67-73` (`localToInstant(date, minute, tz)`): the pure zone arithmetic the hours-left derivation reuses; week end = `localToInstant(nextWeekStart(week_start), 0, pact.timezone)`, the same bound the server uses (`week_bounds`, `service.py:173`). `features/plan/clock.ts` and `useNow.ts` are the one wall-clock read; the new view takes `now` as an argument.
17. `docs/DECISIONS.md:545-556` (wp8-streak-visuals): item 3 says milestone is celebrated once per mount and durable memory "waits for the API to serve `streak_state`"; the API now does, but nothing in it records a celebration, so the per-mount rule stands (a first mount in `milestone` celebrates, a Reduce Motion entry counts as celebrated). Item 7: `StreakChip` had no screen caller; this slice is the caller.
18. `docs/DECISIONS.md:608` (wp6 item 10): "A week with no row is 404", and no snap or best-snap field "until the camera loop (W15 `wp6-mobile-recap`)": the best-snap block is a documented gap in the screen's header comment and the decisions section, with no placeholder image (AGENTS.md: no image, avatars are initials).

Catalogue and tests:

19. `lib/i18n/catalogues.test.ts` (DECISIONS wp8-copy-catalogue items 1 to 3): every key in da and en, same placeholders, every key used by non-test code, no JSX text or literal `accessibilityLabel`/`title`/`label` outside the catalogue. A key built as `` t(`streak.state.${x}`) `` counts as used by its template head. The slice reuses `pact.state.*`, `pact.weeks`, `pact.hoursLeft`, `loading`, `retry`, `pact.forfeit`, and adds only the new `streak.*` and `recap.*` keys (empty line, error lines, not-closed line, section titles, link label, the streak change lines).
20. `lib/i18n/en.ts` top-level blocks in order: `home, camera, pact, cast, nav, auth, devSignIn, profile, account, invite, pactTerms, today, pactProfile, settings, plan, checkin, verify`. `wp5-rescue-mobile` (worktree on `dabbfb1`, `git worktree list`) edits `today`, `plan` and adds its own block, most likely at the end (it follows the same convention); two slices appending at the end of both files conflict on rebase. Put `streak` and `recap` between `pact` and `cast`, away from `today`/`plan`/the end (the instruction: "your catalogue keys in their own block; expect a rebase").
21. `apps/mobile/AGENTS.md` Layout table and Conventions list are one-line-per-directory prose; both the `app/` row, a `features/streak` row, a `features/recap` row and a `lib/api` row change, which the other mobile slice also edits: expect a textual conflict there and resolve by keeping both rows.

Design (read-only platform record):

22. `delivery/cotraining/design/UX-SPEC.md:153`: screen 18 states: empty "Your streak starts with your first week together." (no streak yet), skeleton chip, error "Couldn't load the streak. Retry.", the band chip with the state, and one screen per `streak_state`: building, at risk (a ring and the hours left), rescued, lost ("Nobody's fault"), milestone (week 8).
23. `UX-SPEC.md:155`: screen 20 states: "week still open: not reachable", skeleton, "Couldn't load the recap. Retry.", sessions, streak change, XP, forfeit and best snap (user's pick); "lost week: neutral, no blame, forfeit shown plainly".
24. `UX-SPEC.md:208-211` (section 10): the chip also sits on Today and the recap; no flame, no daily count (rule 1); both partners see the same state. `SPEC.md:191` AC-6.5 (recap card shows sessions, streak, XP and best snap; shareable image has no snap unless picked), `:193` AC-6.7, `:216` AC-8.9 (visuals per state, milestone once, reduced-motion version). `UX-SPEC.md:107-109` registers `/streak` and `/recap/[week]`.

### External

None. All claims are about this repository; no SDK or web behaviour is relied on.

### Conventions Observed

- A route file only re-exports its screen, the screen and its tests live in `features/` (`app/plan.tsx`, `app/verify/[session].tsx`; AGENTS.md Conventions).
- A route that needs a pact sits under the `hasPact` guard; Today decides by data (`app/_layout.tsx:40-55`, AGENTS.md).
- Calls: typed, shape-guarded, `authed`, 404 not retried (`lib/api/planning.ts`, `features/plan/queries.ts:34-41`).
- States per UX-SPEC 5: skeleton, error with `Retry` (`retry` key, `ActionButton … secondary`), offline distinguished by `network` kind (`TodayScreen.tsx:75-83`; `features/pact/Skeleton.tsx`).
- Numbers in copy come from a `rules.ts` mirror with a drift test that reads `settings.py` (`features/pact/rules.ts:1-5`, `features/checkin/rules.ts`).
- Colours and sizes from `lib/tokens` and `components/metrics.ts`, light theme until `useTheme()`; no icon library, no emoji, no image (AGENTS.md).
- Time is the pact's zone, from `features/plan/week.ts`, with `now` passed in.
- Closed key inventories with a compile-time exhaustiveness check (`STREAK_STATES`, `PactBand.tsx:26-27`) and a test per member; the recap's streak line and the chip's state map use the same shape.

## Alternatives Evaluated

### Alternative A: Hours left from the live weeks, as an upper bound (selected)

- Summary: the pure view computes hours as `ceil((earliest future locked-week end - now) / 1h)`; once the week end has passed (the rescue window) it counts to the week end plus `RESCUE_WINDOW_HOURS`; always clamped to `1 .. STREAK_RISK_HOURS`; with no week readable it shows the cap. The state itself is always the server's.
- Pros: no API change (`services/` is out of bounds); at-risk always says a number as `PactBand` requires (`:28-30`); never above what the server's window allows (at risk means within 24 h of a deadline, `streak.py:72-74`).
- Cons: where an open rescue deadline is earlier than the week end, the figure overstates the time left; this is a bound, not the exact deadline.
- Rejected because: not rejected, selected; the overstatement is recorded as a gap and as Open Decision 1 (an API field would remove it).

### Alternative B: Show at risk with no hours

- Summary: draw the at-risk chip without `hoursLeft`.
- Pros: never wrong.
- Cons: `StreakProps` makes `hoursLeft` mandatory for `at_risk` (`PactBand.tsx:28-30`), UX-SPEC 10 and AC-8.9 say the ring carries the hours left, and a changed prop type edits a landed component and its tests.
- Rejected because: contradicts the landed component contract and the spec's wording.

### Alternative C: Ask the API for the deadline

- Summary: add `risk_deadline` (or `hours_left`) to `PactStatsResponse`.
- Pros: exact, one source of truth, partners see the same figure.
- Cons: edits `services/` and `packages/`, both outside this slice's file ownership; a schema change.
- Rejected because: out of ownership; recorded under Potential Next Research.

### Alternative D: Recap route guard in the layout

- Summary: a `Stack.Protected` entry that exists only for closed weeks.
- Pros: the route would not exist for an open week.
- Cons: `Stack.Protected` takes one boolean for the route name, not per URL parameter, and a guard that needed the week would put a data query in the root layout (`app/_layout.tsx:23-30` reads only the pacts list).
- Rejected because: cannot express a per-parameter rule; the screen-level state with the recap call disabled gives the same user-visible result and a testable negative control.

### Alternative E: One `useStreakScreen` hook that also fetches the recap on Today

- Summary: Today prefetches recaps.
- Cons: more calls on the busiest screen, and no spec line asks for it.
- Rejected because: the link needs only the week read Today already makes.

## Open Decisions for the User

1. Hours left for the at-risk state (recommend A, an upper bound derived on the device). The API serves the state but no deadline (Evidence 5). Options: A as above, ship now and note the overstatement; or an API field in a later `services/` slice. A is also an assumption the plan states in its Decisions section and the changes log.
2. What "empty" means on screen 18 (recommend: `streak === 0` and `streak_state === 'building'`). The server cannot say "no closed week yet" directly; after a failed week and a first verified session in the next one the server also answers `building` with `streak` 0, so the empty line ("Your streak starts with your first week together.") would show there too. The line is not wrong in that case, and a better test needs a field the API does not serve. Confirm or ask for a field.
3. The pact profile's placeholder band (recommend: leave it). `features/pact/PactProfileScreen.tsx:215` still draws `PactBand state="building" weeks={0}`; the task owns Today's chip and the two screens, and the profile's tests assert that placeholder (`PactProfileScreen.test.tsx:125-126`). The profile therefore shows `building` while Today shows the real state until a follow-up. Alternative: switch it in this slice (small, but outside the named wiring and a second source of rebase conflicts).
4. A closed week's link on Plan week (recommend: one "Last week's recap" row at the top of Plan week and on Today, shown only for a closed previous week). Plan week's "current week" is never closed while the pact runs (Evidence 15), so the only closed week reachable from it is the week before. Alternative: link only from Today.
5. Milestone celebration memory. Per-mount only (wp8-streak-visuals item 3) unless David wants a stored "seen" mark; nothing in the API records one, and a local store would be a new persistence decision. Recommend per-mount.

All five are taken unattended on the recommendation, and logged in the plan and in the DECISIONS section for David to override.

## Potential Next Research

- A server-side `hours_left` or `risk_deadline` on the pact stats - Reason: exact value, removes the upper-bound caveat. Reference: Evidence 5, Alternative C; a `services/api` + `packages/contracts` slice.
- The best-snap block and the shareable image (AC-6.5, E6-5) - Reason: no snap before the gate. Reference: DECISIONS `:608`, W15 `wp6-mobile-recap`.
- The forfeit ledger screen and settle (AC-6.4) - Reason: the recap shows the owed entry only; `GET .../forfeits` and `POST .../settle` are served and unused by the app. Reference: `stats.py:210-225`.
- The pact profile's real streak (Open Decision 3) and the chat header's chip (UX-SPEC 10, with the chat screens).
- A durable "milestone seen" memory (Open Decision 5).

## Plan notes for the implementer (verification and traps)

- **Verification:** `node scripts/check.mjs` (fast), after `npm ci` and `uv sync --project services/api`. The db tests share the compose Postgres with other slices: `setting the password of role ct_owner failed (SQLSTATE XX000)` is a concurrent run; wait and rerun, record it in the changes log. This slice touches no services code.
- **Negative controls (task):**
  1. A `streak_state` with no screen state fails its test: a test over `STREAK_STATES` asserts each value yields its own `testID` and words on screen 18 and on the chip; the guard `asPactStats` throws a `shape` error for a value outside the list, and a test that feeds one (a synthetic `'frozen'`) shows the error state with Retry and not a band.
  2. An open week's recap route reachable fails its test: with `getWeek` answering `planning` or `locked`, `/recap/<week>` shows the not-closed line, renders no recap content and `getWeekRecap` is never called; with `succeeded` or `failed` it calls once and renders. A non-date parameter (`synthetic-1`, as the camera-live test passes) also shows the not-found state with no call.
  3. The modal guard and the camera-live route test cover the new routes: both stay green unedited except for the stats mock and the named-route list in `CameraLivePill.routes.test.tsx`; add the two absent-without-a-pact cases and two present cases to `features/pact/routes.test.tsx`.
- **Tests that render Today need a stats mock:** `TodayScreen.test.tsx`, `features/pact/routes.test.tsx`, `CameraLivePill.routes.test.tsx` (and any other that renders `/`; grep `jest.mock('../../lib/api/planning'`).
- **Query keys:** `['stats', pactId]` and `['recap', pactId, weekStart]`, ids only. Sign-out clears the whole cache already (`app/_layout.tsx:77-92`). A command that changes a verdict (`features/checkin/queries.ts:36-44`) should also invalidate `['stats', pactId]` and `['recap', pactId]`, since XP, reliability and the state move; that is a one-line edit in `features/checkin/queries.ts` and `features/plan/queries.ts` (`pactPlanKey` invalidations) and is in the slice's remit as wiring; note it in the plan.
- **Stale stats while at risk:** the hours are computed with `useNow()` on each render tick, so the figure moves without a refetch; `refetchInterval` is not needed (no polling code, D6).
- **Reduced motion and milestone:** no new animation; the screens use `PactBand` and `StreakChip`, which already branch on `useReduceMotionSetting()`.
- **Parallel slice:** keep the Today edit to the chip swap, one hook call and one link; put the new `streak` and `recap` blocks between `pact` and `cast`; expect to merge `AGENTS.md` and `DECISIONS.md` (keep both sections).
- **No secrets, ids or keys:** fixtures use `user-synthetic-*` and the fixtures' fixed ids; a forfeit text in a test is synthetic.
