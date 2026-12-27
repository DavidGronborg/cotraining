<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: implement:wp3-mobile-plan -->
# Changes: wp3-mobile-plan (screen 6, Plan week, `/plan`)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp3-mobile-plan-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT `autonomy` pause applies to the workflow's gates, not to plan phases)

Repo rules: worktree `C:/dev/af-wt/wp3-mobile-plan` of `C:/dev/cotraining` (branch `run/wp3-mobile-plan`, base 6b410b8). Commands came from the repo's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`. No Agent tool was available; all work ran in this context. Nothing was committed, pushed or run against a cloud; no `eas` command; no file outside `apps/mobile/` and `docs/DECISIONS.md` changed (plus this log).

## Summary

Screen 6, Plan week, at `/plan` under the `hasPact` guard. A typed `lib/api/planning.ts` (current week, a week, put plan, request and answer a reschedule, shape guards, `planningErrorKind` for the nineteen W6 decision 7 codes) on an additively extended `lib/api/http.ts` (`PUT`, `ApiError.code` from a 409's `detail`); TanStack Query hooks in `features/plan/queries.ts`; one pure `features/plan/week.ts` for pact-zone arithmetic and every rule the UI enforces (target, one per day, future only, reschedule before the slot and within the mirrored quota, answer before both starts); `PlanScreen`, `SlotPicker`, `SessionRow` and an empty `CheckInEntry` mounted on my planned sessions of a locked week for `wp5-manual-checkin-mobile`. Today shows Plan your week for an active pact. All copy in da and en; states loading, inactive, empty, error, offline and locked tested; both task negative controls proven to fail when their rule is loosened. `node scripts/check.mjs` exits 0 with the slice staged (18 steps; mobile 58 suites, 798 tests). Rework round 2 fixed the review's one Major and seven Minor findings (F-M1, F-m1 to F-m7): `/plan` shows a profile-unread state with Retry instead of mislabelling plans, only a `planning` week is editable, an accepted answer drops its keys at once, a re-save keeps the stored label and tags, the clock ticks, and the camera-live route test names `/plan` and renders its planner; each fix has a test shown to fail without it, and `node scripts/check.mjs` exits 0 again (mobile 58 suites, 807 tests).

## Changes

### Added

- `apps/mobile/lib/api/planning.ts` — typed planning calls, `asWeek`/`asSession`, `PLANNING_CODES`, `planningErrorKind`
- `apps/mobile/lib/api/planning.test.ts` — method, path, body, bearer of each call; shape errors; error-kind table
- `apps/mobile/features/plan/week.ts` — pure zone arithmetic (`zoneParts`, `localToInstant`, `localDayOf`, `localMinuteOf`, `weekDays`, `nextWeekStart`, `timeChoices`, `clockText`, `weekdayText`, `slotText`) and rules (`slotIsFuture`, `canAddSlot`, `canSavePlan`, `rescheduleUsed`, `canOfferReschedule`, `canAnswerReschedule`, `rescheduleTargets`)
- `apps/mobile/features/plan/week.test.ts` — DST cases, the grid, the unit-level negative controls
- `apps/mobile/features/plan/clock.ts` — `nowMs()`, the screen's one wall-clock read
- `apps/mobile/features/plan/useNow.ts` — (rework 2, F-m7) `useNow()` re-reads `nowMs()` every `TICK_MS` (15 s)
- `apps/mobile/features/plan/queries.ts` — keys and hooks (`useCurrentWeek`, `useWeek`, `usePutPlan`, `useRequestReschedule`, `useRespondReschedule`)
- `apps/mobile/features/plan/queries.test.tsx` — calls through `authed`, no call when disabled, no retry on 404, invalidation, keys free of the bearer
- `apps/mobile/features/plan/refusal.ts` — a planning error kind to its `plan.refusal.*` key
- `apps/mobile/features/plan/SlotPicker.tsx` — day and time chips (`Chip` shared with SessionRow)
- `apps/mobile/features/plan/SessionRow.tsx` — a locked week's session, its reschedule state, Move (inline), Approve and Decline, the check-in entry
- `apps/mobile/features/plan/CheckInEntry.tsx` — renders nothing; the next slice's entry point
- `apps/mobile/features/plan/PlanScreen.tsx` — screen 6
- `apps/mobile/features/plan/PlanScreen.test.tsx` — 37 cases: states (da and en), planning, both negative controls, reschedule states, partner answers, check-in entry placement
- `apps/mobile/app/plan.tsx` — re-export of `PlanScreen`

### Modified

- `apps/mobile/lib/api/http.ts` — `Method` gains `PUT`; `ApiError` gains optional `code`; `errorFor` sets it from a 409's string `detail` (kind stays `http`)
- `apps/mobile/lib/api/http.test.ts` — the 409 code, a non-string detail, a `PUT` with body
- `apps/mobile/app/_layout.tsx` — `<Stack.Screen name="plan" />` in the `signedIn && hasPact` group; header comment
- `apps/mobile/features/today/TodayScreen.tsx` — Plan your week key for an active pact; header comment
- `apps/mobile/features/today/TodayScreen.test.tsx` — the active case now expects exactly the plan key and its push to `/plan`; an English case; no plan key with no pact (AC-8.5) or a pending pact
- `apps/mobile/features/pact/rules.ts` — `RESCHEDULES_PER_USER_PER_WEEK = 1`
- `apps/mobile/features/pact/rules.test.ts` — its drift case; the plan-copy digit check
- `apps/mobile/features/pact/routes.test.tsx` — planning api mocked; `/plan` without a pact lands on Today and asks nothing; `/plan` renders for an active pact; Today's key opens it
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — only a `lib/api/planning` mock (route discovery and seed unchanged); the suite went from 34 to 37 cases, the three new being `/plan`; rework 2: the enumeration names `/plan`, and `/plan` is seeded with an active pact and its planner asserted under the pill
- `apps/mobile/features/auth/ui.tsx` — `ActionButton` takes an optional `testID` (see Additional or Deviating Changes)
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — the `plan` namespace (including `plan.refusal.*` for the nineteen codes plus `conflict`, `network`, `unavailable`, `other`) and `today.plan`
- `apps/mobile/lib/testing/fixtures.ts` — `PACT_ID`, `reschedule`, `session`, `memberPlan`, `week` builders (synthetic UUID-pattern ids, `Workout` label)
- `apps/mobile/AGENTS.md` — Overview sentence, `app/` and `lib/api/` rows, a `features/plan/` row, the Today row, one convention on plan zone arithmetic
- `docs/DECISIONS.md` — new `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)` directly before `## David's decisions` (11 decisions)

### Removed

- none

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api` — pass
- `npm ci` — pass; `npm ls react -w @cotraining/mobile` — one `react@19.3.0`, deduped
- `npm test -w @cotraining/mobile` (baseline, before any edit) — first run exited non-zero (output not captured beyond npm's lifecycle error; cold cache right after `npm ci`); immediate second run: 54 suites, 715 tests, all pass. Recorded as a cold-start flake, not a pre-existing failure
- `npm run typecheck -w @cotraining/mobile` (baseline) — pass

### Phase 1: API layer

- `npm test -w @cotraining/mobile -- lib/api/http.test.ts` — pass (19)
- `npm test -w @cotraining/mobile -- lib/api/planning.test.ts` — pass (15)
- `npm run typecheck -w @cotraining/mobile` — pass

### Phase 2: Rules and zone arithmetic

- `npm test -w @cotraining/mobile -- features/pact/rules.test.ts` — pass
- `npm test -w @cotraining/mobile -- features/plan/week.test.ts` — pass (14)
- `grep -rn "Date.now\|new Date()" apps/mobile/features/plan` (non-test) — only `clock.ts:6`

### Phase 3: Queries

- `npm test -w @cotraining/mobile -- features/plan/queries.test.tsx` — pass (5)

### Phase 4: Copy and fixtures

- `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts features/pact/rules.test.ts` — pass (14)
- `npm run typecheck -w @cotraining/mobile` — pass

### Phase 5: Screen

- `npm run typecheck -w @cotraining/mobile` — pass
- `npm run lint -w @cotraining/mobile` — pass (zero warnings)

### Phase 6: Today and route tests

- `npm test -w @cotraining/mobile -- features/today` — pass (16)
- `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx components/CameraLivePill.routes.test.tsx` — pass (55); the camera-live suite counts 37 cases (11 routes x 3 + 4), was 34 (10 routes)

### Phase 7: Screen tests and negative controls

- `npx jest features/plan` (from `apps/mobile`) — pass (56); one first-run failure was the test's own expectation (12:00 local is not after a now of 12:00; the first future chip is 12:30), fixed in the test
- Negative control, Step 7.2: `canAddSlot` changed to `<=` → `the plan rules › adds a slot only below the target` and `Plan week: planning the week › refuses a day over the target` fail (2 failed); restored, pass
- Negative control, Step 7.3: the `now < Date.parse(session.slot_start_at)` term removed from `canOfferReschedule` → `the reschedule rules › is offered only before the slot starts`, `after the slot started no reschedule is offered: at the slot start` and `... one minute after the slot start` fail (3 failed); restored, pass
- Negative control, Step 2.1: `RESCHEDULES_PER_USER_PER_WEEK = 2` → `RESCHEDULES_PER_USER_PER_WEEK (2) = settings.reschedules_per_user_per_week` fails; restored, pass
- Negative control, Step 4.2: `'Plan saved 1.'` in `en.plan.saved` → `holds no digit in the plan week copy outside its placeholders (W7)` fails; restored, pass
- After restoring all four: `npx jest features/plan features/pact/rules.test.ts` — 67 pass. Each restore was a copy of the file saved in the session scratchpad just before the edit, verified by grep for the original line

### Phase 8: Docs

- `grep -c "^## W7 decisions (slice wp3-mobile-plan, 2026-12-27)$" docs/DECISIONS.md` — 1
- Every new file is named in the `apps/mobile/AGENTS.md` layout table (read against `git status`)

### Phase 9: Project-wide validation

- `git add apps/mobile docs/DECISIONS.md` (staging only, no commit)
- `node scripts/check.mjs` — exit 0: all 18 steps ok (`--fast`): secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1458 passed, 175 skipped), scan, contracts, mobile lint, mobile typecheck, mobile test (58 suites, 798 tests), web lint, web typecheck, web test, web build
- `git status --short` — only `apps/mobile/**`, `docs/DECISIONS.md` and `.rpi-tracking/**`; nothing under `services/`, `infra/`, `apps/web`, `packages/`
- `grep -rniE "expo-camera|expo-notifications|WebSocket|EventSource|eas " apps/mobile/features/plan apps/mobile/lib/api/planning.ts` — no match
- `components/modal-guard.test.ts` — passes inside the mobile test step (it scans every source file, so the new ones are covered)

### Manual verification (pending human)

- Pact-zone formatting works in the Hermes runtime of the development build — How to verify: David opens `/plan` on a device build against the local API with a pact in `Europe/Copenhagen` and a device in another zone, and checks that the day chips and a saved slot show the pact's local time — Status: **pending human verification**
- The screen reads correctly in both languages and the camera-live pill is not covered — How to verify: on a device, switch da/en in Settings, open `/plan`, start a synthetic live session, and check the pill stays visible over the expanded reschedule row — Status: **pending human verification**
- The touched files were the only ones changed — How to verify: Review reads `git status` against the plan's "Files this plan touches" (two additions are listed under Additional or Deviating Changes) — Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-27/wp3-mobile-plan-review.md` (Needs Rework: 0 Critical, 1 Major, 7 Minor). Every finding was addressed; the NOTEs (RT4, RT5, RT6, RT10, RT11, RT12, RT15, RT16) were not findings and were left as they are. No path dirty at the start was restored or deleted.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `features/plan/PlanScreen.tsx`, `features/plan/PlanScreen.test.tsx` | With `me` null, `/plan` renders `plan-me-unknown`: `pactTerms.meUnknown` and Retry calling `loadMe`, as Today does; `Who.myId` is now a `string`, so no plan is matched against an undefined id. Three cases (da, en, and a locked week with no session under the partner heading); negative control: guard disabled → those 3 fail |
| F-m1 (RT2) | `features/plan/PlanScreen.tsx`, `features/plan/PlanScreen.test.tsx` | `WeekSection` branches on `status === 'planning'`; every other status renders `LockedWeek`, and the next week shows once the current week is not `planning`. Cases for `succeeded` and `failed` (no planner, no Save, no Move); negative control: branch back on `!== 'locked'` → both fail |
| F-m2 (RT3) | `features/plan/SessionRow.tsx`, `features/plan/queries.ts`, `features/plan/PlanScreen.test.tsx` | `answerable` is false once `sent === 'answered'`. `useRespondReschedule`'s `onSettled` no longer returns the invalidation promise: TanStack waited for the refetch before the per-call `onSuccess`, so the keys stayed busy, and live again if that refetch failed. The approve-and-decline case is split: approve stays per locale; a new `it.each` (approve, decline) holds the refetch pending and expects the keys gone and `plan.answered` shown; negative control: `sent` check removed → both fail |
| F-m3 (RT7) | `components/CameraLivePill.routes.test.tsx` | The enumeration case names `/plan` (renamed "… plan, profile and settings routes (W5, W6, W7)") |
| F-m4 (RT8) | `components/CameraLivePill.routes.test.tsx` | `seed('/plan')` seeds an active pact (every other route keeps the pending one, so `/pact/terms` still exists), and the live case on `/plan` finds `plan-planning-*` under the pill; negative control: pending pact on `/plan` → that case fails |
| F-m5 (RT9) | `features/plan/PlanScreen.test.tsx` | Renamed to "shows a skeleton while the pact loads" (the week-load skeleton has its own case) |
| F-m6 (RT13) | `features/plan/PlanScreen.tsx`, `features/plan/PlanScreen.test.tsx` | `slotsOf` keeps a saved session's `label` and `tags` for a slot at the same instant (compared by `Date.parse`); a new or moved slot takes `plan.defaultLabel` and `[]`. Case: three labelled sessions, one moved; negative control: keep disabled → it fails |
| F-m7 (RT14) | `features/plan/useNow.ts` (new), `features/plan/PlanScreen.tsx`, `features/plan/PlanScreen.test.tsx` | `PlanScreen` reads `now` from `useNow()` (state, re-read every 15 s by `setInterval`, cleared on unmount). Case under fake timers (that test only): Move offered a minute before, clock set to the start, one tick → Move gone; negative control: tick that does not re-read → it fails |
| docs | `docs/DECISIONS.md`, `apps/mobile/AGENTS.md` | W7 decision 3 extended (label round-trip); decisions 12 (profile unread), 13 (only `planning` is editable), 14 (ticking clock, non-awaited answer invalidation) added; AGENTS row names `useNow.ts` and the profile-unread state |

### Rework 2 validation

- `npx jest features/plan` (from `apps/mobile`) — pass (65); `PlanScreen.test.tsx` 46 cases (was 37)
- Negative controls, each a scratchpad copy edited, the suite run, the copy restored and `cmp`-verified: F-M1 guard off → 3 failed; F-m1 `!== 'locked'` → 2 failed; F-m2 `sent` check removed → 2 failed; F-m6 keep off → 1 failed; F-m7 non-reading tick → 1 failed; F-m4 pending pact on `/plan` → 1 failed (`CameraLivePill.routes.test.tsx -t plan`)
- `npx jest components/CameraLivePill.routes.test.tsx` — pass (37)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `git add apps/mobile docs/DECISIONS.md`, then `node scripts/check.mjs` — exit 0: all 18 steps ok (`--fast`); pytest 1458 passed, 175 skipped; mobile 58 suites, 807 tests; web build ok

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci`; one `react` |
| Step 0.2 | `[x]` | baseline 54 suites / 715 tests after one cold-start red run; typecheck pass |
| Step 1.1 | `[x]` | `lib/api/http.ts` |
| Step 1.2 | `[x]` | `lib/api/http.test.ts` (three cases) |
| Step 1.3 | `[x]` | `lib/api/planning.ts` |
| Step 1.4 | `[x]` | `lib/api/planning.test.ts` |
| Step 2.1 | `[x]` | `features/pact/rules.ts`, `rules.test.ts` |
| Step 2.2 | `[x]` | `features/plan/clock.ts` |
| Step 2.3 | `[x]` | `features/plan/week.ts` (plus display helpers, see Additional) |
| Step 2.4 | `[x]` | `features/plan/week.test.ts` |
| Step 3.1 | `[x]` | `features/plan/queries.ts` (reschedule hooks take the pact id, see Additional) |
| Step 3.2 | `[x]` | `features/plan/queries.test.tsx` |
| Step 4.1 | `[x]` | `lib/i18n/da.ts`, `en.ts` |
| Step 4.2 | `[x]` | `features/pact/rules.test.ts` |
| Step 4.3 | `[x]` | `lib/testing/fixtures.ts` (done before Step 1.4, which uses it) |
| Step 5.1 | `[x]` | `features/plan/CheckInEntry.tsx` |
| Step 5.2 | `[x]` | `features/plan/SlotPicker.tsx` |
| Step 5.3 | `[x]` | `features/plan/SessionRow.tsx` |
| Step 5.4 | `[x]` | `features/plan/PlanScreen.tsx` |
| Step 5.5 | `[x]` | `app/plan.tsx`, `app/_layout.tsx` |
| Step 6.1 | `[x]` | `features/today/TodayScreen.tsx` |
| Step 6.2 | `[x]` | `features/today/TodayScreen.test.tsx` |
| Step 6.3 | `[x]` | `features/pact/routes.test.tsx` |
| Step 6.4 | `[x]` | `components/CameraLivePill.routes.test.tsx` |
| Step 7.1 | `[x]` | `features/plan/PlanScreen.test.tsx` |
| Step 7.2 | `[x]` | over-target case; negative control recorded above |
| Step 7.3 | `[x]` | after-start cases; negative control recorded above |
| Step 7.4 | `[x]` | partner answers and check-in entry cases |
| Step 8.1 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 8.2 | `[x]` | `docs/DECISIONS.md` |
| Step 9.1 | `[x]` | `node scripts/check.mjs` exit 0 with the slice staged |
| Step 9.2 | `[x]` | scope confirmed |
| Step 9.3 | `[x]` | bounds grep empty |
| Step 9.4 | `[x]` | one test expectation fixed (Phase 7 note); nothing else needed |
| Step 9.5 | `[x]` | nothing beyond minor |
| Rework 2: F-M1, F-m1 to F-m7 (added) | `[x]` | see `## Rework 2` |
| Step 5.6 (added) | `[x]` | `features/plan/refusal.ts`; `ActionButton` `testID` in `features/auth/ui.tsx` (see Additional) |

## Additional or Deviating Changes

- `apps/mobile/features/auth/ui.tsx`: `ActionButton` takes an optional `testID`, passed to its `Pressable`.
  - Reason: a locked week shows several Move, Approve and Decline keys with the same label; the plan's test ids `plan-reschedule-<id>`, `plan-approve-<id>`, `plan-decline-<id>` need to sit on the pressable itself. Additive: no existing caller passes it, every existing test passes unchanged.
  - Trace: Steps 5.3, 7.3, 7.4. Recorded as W7 decision 11.
- `apps/mobile/features/plan/refusal.ts` (new file, not in the plan's file list): `refusalKey(kind)` maps a `PlanningErrorKind` to `plan.refusal.*`; `not-found` and `shape` read as `other`. The catalogues gained `plan.refusal.network` and `plan.refusal.unavailable` beside the planned `conflict` and `other`, so a failed mutation offline says so.
  - Reason: both `SessionRow` and `PlanScreen` show refusals; one mapping avoids two.
  - Trace: Steps 4.1, 5.3, 5.4.
- Extra catalogue keys beyond Step 4.1's list: `plan.noSessions`, `plan.rescheduleCancel`, `plan.rescheduleSent`, `plan.answered`, `plan.nextError`; `plan.target` is `target_one`/`target_other` (the plural form the plan asked for).
  - Reason: a locked plan with no sessions (W6 decision 8), a way to close the inline move, polite confirmations for a sent request and an answer, and a next-week load failure each need words (UX-SPEC 5: a missing value shows its words).
  - Trace: Steps 4.1, 5.3, 5.4.
- `features/plan/week.ts` holds display helpers too (`localMinuteOf`, `clockText`, `weekdayText`, `slotText`), so the components hold no zone arithmetic; `SlotPicker` takes its weekday names from `weekdayText` rather than its own `Intl` call.
  - Reason: Step 2.3's rule "every zone computation lives in week.ts".
  - Trace: Steps 2.3, 5.2.
- `useRequestReschedule(pactId)` and `useRespondReschedule(pactId)` take the pact id, so a success invalidates `['plan', pactId]`; the plan wrote them without arguments but asked for that invalidation. `useRespondReschedule` invalidates on settle, also after a refusal (window_closed, already_answered), so the row shows the state the server holds.
  - Trace: Step 3.1.
- Day chip interaction: a tap on an unchosen day chooses it at its first future time; a tap on a chosen day shows its time chips; a second tap on the day shown unchooses it. The plan did not say how a day is unchosen.
  - Trace: Step 5.2.
- Partner shortfall uses `placed` and falls back to the visible session count when `placed` is null (a member's own plan carries no `placed`).
  - Trace: Step 5.4.
- `PlanScreen` also shows `plan.inactive` if the guard ever lets `/plan` render with no pact (cannot happen under `hasPact`; never a blank).
  - Trace: Step 5.4.
- `delivery/<slug>/STATUS.json`: not written. This stage runs in an external repository worktree that holds no `delivery/` directory, and the task forbids edits to the platform repository. The wf-wave stage event is the record.
  - Trace: out-of-band (agent procedure step 6).

- (rework 2) `features/plan/queries.ts`: `useRespondReschedule`'s `onSettled` fires the invalidation without returning it.
  - Reason: F-m2 asked to hide the keys once the answer is accepted; while the hook returned the invalidation promise, TanStack Query held the mutation pending until the refetch finished, so the accepted state could not show before it. Its queries test (invalidation) passes unchanged.
  - Trace: F-m2 (RT3); W7 decision 14.
- (rework 2) The me-unknown state reuses `pactTerms.meUnknown` rather than a new `plan.*` key: the same words Today shows for the same state.
  - Trace: F-M1 (RT1).

## Blockers

None.

## Release Summary

30 files staged in `apps/mobile/` and `docs/DECISIONS.md` (16 added, 14 modified, after rework 2's new `features/plan/useNow.ts`), plus this log. No API, contract, schema, infra or web change; no migration; no new dependency; no native module, so no new development build is needed for the JS to run, but the Hermes `Intl` time-zone check (Manual 1) is owed on a device before release. Nothing is committed: the main session commits and lands the slice (local repository, no remote; merging is David's). The parallel slice `wp5-manual-checkin-api` also adds a W7 section to `docs/DECISIONS.md` before `## David's decisions`; this section is one self-contained block, so a rebase conflict resolves by keeping both blocks unchanged. The next slice, `wp5-manual-checkin-mobile`, replaces the body of `features/plan/CheckInEntry.tsx` only.
