<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp5-manual-checkin-mobile | agent: plan:wp5-manual-checkin-mobile -->
# Implementation Plan: wp5-manual-checkin-mobile (the mobile half of cotraining-D8's manual loop)

**Research:** `.rpi-tracking/research/2026-12-27/wp5-manual-checkin-mobile-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind` is `new`; nothing in `apps/mobile` calls the check-in routes yet (research §Start Gates)
Recurrence verdict: DOWN - the class "a member acting on a session that is not theirs to act on" (owner approving own session, blank dispute) goes down because one pure guard (`canVerify`, `canSendDispute`) gates every control and two negative-control tests fail when it is bypassed

Repository: `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp5-manual-checkin-mobile`, branch `run/wp5-manual-checkin-mobile`, base `b9eac95`. Commands come from the repo's `CLAUDE.md` (it exists), never from the platform. Every path below is relative to the worktree. Run unattended: the research's Open Decisions were taken on their recommendations; the plan's own choices are logged under Open Decisions.

## Overview

Add the manual check-in to the Expo app: the owner starts, sees running, and ends a planned session inline on Plan week; the partner reviews a submitted manual session on a new `/verify/[session]` route reached from Today and Plan week and approves it or disputes it with a required reason; verdict states and the week's progress against the target show on Today, Plan week and the pact profile.

## Objectives

### User Requirements

- "From a planned session (the Plan week entry point and Today): start it, see it running, end it and submit it with no photo, as the API's manual mode defines." — Source: STAGE-INPUT `task`
- "For the partner: a pending-verification item on Today and a verify view for a manual session (planned and actual times, minutes; no snaps) with approve, and dispute with a required reason." — Source: STAGE-INPUT `task`
- "Show the verdict states (submitted, approved, auto-approved, disputed, missed) on Today, Plan week and the pact profile, and the week's progress against the target." — Source: STAGE-INPUT `task`
- "Owner cannot verify their own session in the UI." — Source: STAGE-INPUT `task`; SPEC AC-5.1
- "Typed calls in lib/api and TanStack Query; shared components and tokens; the camera-live pill stays mounted as today. All strings in da and en. States per UX-SPEC section 5 (loading, error, offline, already-verified conflict) with tests." — Source: STAGE-INPUT `task`
- File ownership: `apps/mobile` and a new `W7 decisions (slice wp5-manual-checkin-mobile, 2026-12-27)` section in `docs/DECISIONS.md`; no edit to `services/`, `packages/`, `infra/`, `apps/web`; catalogue additions in their own block. — Source: STAGE-INPUT `task`
- Bounds (D6): synthetic only; no secrets, ids or keys; no cloud; no git remote; no camera, push, media or realtime code; no `eas` command. — Source: STAGE-INPUT `task`
- Verification: `node scripts/check.mjs` exits 0; negative controls: owner shown Approve on own session fails a test; a dispute without a reason fails a test; the modal guard and the camera-live route test cover the new routes. — Source: STAGE-INPUT `task`

### Derived Objectives

- One typed module `lib/api/checkin.ts` with `getSession`, `startSession`, `endSession`, `approveSession`, `disputeSession` and `checkinErrorKind` over its own closed code list. — Derived from: research §Selected Approach, §Evidence (http/checkin.py:73-135, state_machine.py:24-44)
- A pure verdict derivation from `SessionResponse` (no `verdict` field exists), with an "unknown" fallback in words. — Derived from: research §Evidence, verdict table
- Mirrored server numbers (`VERIFY_TIMEOUT_HOURS` 24, `SESSION_MIN_MINUTES` 15, `SESSION_MAX_HOURS` 4, `DISPUTE_REASON_MAX_CHARS` 200) in `features/checkin/rules.ts` with their own drift test, not in `features/pact/rules.ts`. — Derived from: research Alternative D, settings.py:58,77,78,158,159
- Today finds the partner's pending sessions in the current and the previous week. — Derived from: research §Open Decisions (b)
- `apps/mobile/AGENTS.md` describes the new folders and route (docs ship with the code, CLAUDE.md rule 7). — Derived from: platform non-negotiable 7; `apps/mobile/AGENTS.md:11-20`

## Root Cause and Fix

N/A - new work (task kind `new`); no defect is being fixed.

## Context

### Files this plan touches

- `apps/mobile/lib/api/checkin.ts` — add (typed calls, `CHECKIN_CODES`, `checkinErrorKind`)
- `apps/mobile/lib/api/checkin.test.ts` — add
- `apps/mobile/lib/api/planning.ts` — read-only reference (`asSession`, `PlannedSession`, `Week`; reuse by import, no edit)
- `apps/mobile/lib/api/http.ts` — read-only reference (`requestJson`, `ApiError`, `isApiError`)
- `apps/mobile/features/checkin/rules.ts` — add (mirrored numbers)
- `apps/mobile/features/checkin/rules.test.ts` — add (drift test against `services/api/cotraining/settings.py`, read as text with `\r\n` folded; digit-free copy for the `checkin` and `verify` groups)
- `apps/mobile/features/checkin/verdict.ts` — add (pure: `verdictOf`, `minutesOf`, `canStart`, `canEnd`, `canVerify`, `canSendDispute`, `weekProgress`, `pendingForMe`, `previousWeekStart`, `dayEndOf`)
- `apps/mobile/features/checkin/verdict.test.ts` — add
- `apps/mobile/features/checkin/queries.ts` — add (TanStack hooks)
- `apps/mobile/features/checkin/queries.test.tsx` — add
- `apps/mobile/features/checkin/refusal.ts` — add (check-in error kind to catalogue key)
- `apps/mobile/features/checkin/VerdictLine.tsx` — add (one session's state in words, shared by Today, Plan week, profile, verify)
- `apps/mobile/features/checkin/WeekProgress.tsx` — add ("<verified> of <target> this week", plus the waiting count)
- `apps/mobile/features/checkin/CheckInPanel.tsx` — add (owner: Start, running, End, refusals, inline below-minimum warning)
- `apps/mobile/features/checkin/CheckInPanel.test.tsx` — add
- `apps/mobile/features/checkin/components.test.tsx` — add (VerdictLine and WeekProgress)
- `apps/mobile/features/plan/CheckInEntry.tsx` — modify (stub body replaced: renders `CheckInPanel`; new props)
- `apps/mobile/features/plan/SessionRow.tsx` — modify (mount line at :206 widened; `VerdictLine` on locked-week rows; partner's submitted row gets a link to `/verify/<id>`)
- `apps/mobile/features/plan/PlanScreen.tsx` — modify (`LockedWeek`: `WeekProgress` for me and the partner)
- `apps/mobile/features/plan/PlanScreen.test.tsx` — modify (verdict lines, progress, the check-in mount past `planned`, the verify link only on the partner's submitted row)
- `apps/mobile/features/verify/VerifyScreen.tsx` — add (screen 17 for a manual session)
- `apps/mobile/features/verify/VerifyScreen.test.tsx` — add (both negative controls, states)
- `apps/mobile/features/verify/PendingVerify.tsx` — add (Today's pending-verification item)
- `apps/mobile/app/verify/[session].tsx` — add (re-export of `VerifyScreen`)
- `apps/mobile/app/_layout.tsx` — modify (one `Stack.Screen name="verify/[session]"` in the `signedIn && hasPact` group)
- `apps/mobile/features/today/TodayScreen.tsx` — modify (week reads; pending item; my running/verdict lines; progress)
- `apps/mobile/features/today/TodayScreen.test.tsx` — modify (mock `lib/api/planning`; new cases)
- `apps/mobile/features/pact/PactProfileScreen.tsx` — modify (a "This week" section: progress and verdicts, own error line with Retry)
- `apps/mobile/features/pact/PactProfileScreen.test.tsx` — modify (mock `lib/api/planning`; section cases)
- `apps/mobile/features/pact/routes.test.tsx` — modify (`verify/[session]` in the routes map; a guard case: no pact, `/verify/x` lands on Today)
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify (mock block only: `jest.mock('../lib/api/checkin', …)`; optional `/verify/synthetic-1` in the enumeration list)
- `apps/mobile/components/modal-guard.test.ts` — read-only (it scans every source file; no edit expected)
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — modify (two new top-level blocks `checkin` and `verify`, appended after `plan`, nothing interleaved)
- `apps/mobile/lib/i18n/catalogues.test.ts` — read-only (same keys, no empty leaf)
- `apps/mobile/lib/testing/fixtures.ts` — modify only if needed, additive helpers (`liveSession`, `submittedSession`) at the end of the file
- `apps/mobile/features/plan/week.ts`, `useNow.ts`, `clock.ts` — read-only reference (`localDayOf`, `localToInstant`, `weekDays`, `slotText`, `clockText`, `useNow`, `TICK_MS`)
- `apps/mobile/AGENTS.md` — modify (structure rows for `app/`, `features/plan/`, `features/today/`, `features/pact/`, `lib/api/`; new rows `features/checkin/`, `features/verify/`; the intro's "Since W7" sentence)
- `docs/DECISIONS.md` — modify (new section `## W7 decisions (slice wp5-manual-checkin-mobile, 2026-12-27)` inserted after the `wp3-mobile-plan` section, before `## David's decisions`)
- `services/api/cotraining/settings.py`, `services/api/cotraining/http/checkin.py`, `packages/contracts/src/schema.d.ts` — read-only reference

### Standards to follow

- `CLAUDE.md` (repo) — commands; `node scripts/check.mjs` is the verification.
- `apps/mobile/AGENTS.md` conventions — route files only re-export; no Modal or modal presentation (inline expansions only); tokens from `lib/theme`, no raw colour or size; no icon library, no emoji, initials not photos; every string in da and en; a number in copy by interpolation; route tests in `components/` or `features/`, never `app/`.
- `services/api/AGENTS.md` — the check-in and verify routes' answers (read only).
- `docs/DECISIONS.md` W7 check-in decisions 1-12 and W7 plan-week decisions 1, 7, 8, 9, 13 — the reference rule: "W7 check-in-mobile decision N".
- Platform `delivery/cotraining/design/UX-SPEC.md` §3 (screens 5, 6, 17), §5 (states), §9 (confirmation only for destructive actions), §11 (canonical labels Start session, End session, Approve, Dispute; banned "Submit", "Try again", "Something went wrong") — read only.
- Platform `delivery/cotraining/design/DESIGN-SYSTEM.md` — tokens and shared components (read only).
- Test shape: jest-expo + RNTL; `mockedX = fn as jest.MockedFunction<typeof fn>`; `opaque('access')` for credentials; synthetic ids from `lib/testing/fixtures.ts` (`USER_A`, `USER_B`, `PACT_ID`).
- Source-text tests fold `\r\n` first (the Windows main checkout is CRLF).

### External dependencies

- None added. `@tanstack/react-query`, `expo-router`, `react-i18next`, `@cotraining/contracts` are already dependencies of `@cotraining/mobile`. `npm ci` at the repo root installs them (the worktree has no `node_modules`; research §header).

## Adjacent Code

- `apps/mobile/features/plan/SessionRow.tsx:206` — the only mount of `CheckInEntry` (`mine && weekStatus === 'locked' && session.status === 'planned'`). Changes: the `status === 'planned'` term is dropped so the owner's row keeps the panel while live/submitted/disputed (re-proof), and the props grow (`session`, `pactId`, `tz`, `now`). The planned-only condition was a placeholder for an empty stub (plan-week decision 9).
- `apps/mobile/features/plan/SessionRow.tsx:155-171` — the reschedule Approve/Decline keys (`plan.approve`, `plan.decline`). Unchanged; the verify keys use their own catalogue keys and testIDs (`verify-approve`, `verify-dispute`) so the two Approve keys never collide.
- `apps/mobile/features/plan/queries.ts:19-22` — `pactPlanKey` prefix. Read, not changed: every check-in mutation invalidates `['plan', pactId]` so Plan week, Today and the profile re-read the weeks.
- `apps/mobile/lib/api/planning.ts:43-46, 109-129` — `asSession` is reused by import; `PLANNING_CODES` is pinned by plan-week decision 8 and is not edited (the check-in has its own list).
- `apps/mobile/features/pact/rules.ts` and `rules.test.ts` — not changed (W7c slices edit them in parallel; research Alternative D).
- `apps/mobile/features/pact/PactProfileScreen.tsx:30-37` — `statusKey` pattern (known value to key, `unknown` fallback). Mirrored by `verdictOf`, not reused.
- `apps/mobile/lib/live/live-store.ts` and `components/CameraLivePill.tsx` — not changed: the manual loop sets no live state; the pill stays mounted in the root layout as today (research §Scope assumptions).

## Simplest Version Considered

The smallest change meeting the requirements: `lib/api/checkin.ts`, an owner panel in the existing `CheckInEntry`, one verify route, and verdict text on the three surfaces. This plan adds to it only what a requirement forces: a pure `verdict.ts` (so the owner guard and the reason guard are one tested function each, the negative controls), its own `rules.ts` with a drift test (numbers in copy by interpolation, without touching files W7c edits), the previous-week read on Today (a session ended late on Sunday is pending in a week that rolled over: research Open Decision (b)), and a link from the partner's submitted row on Plan week to the verify route (Plan week is a named surface and the row already knows the session). No sheet, no new route for the owner (Alternative A rejected), no new API endpoint (Alternative C rejected).

## Implementation Checklist

### [ ] Phase 0: Install

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain per `CLAUDE.md`: `uv sync --project services/api` and `npm ci` at the worktree root.
  - Why: research §header (no `node_modules`); CLAUDE.md §Commands.
  - Success: `npm test -w @cotraining/mobile -- --listTests` lists the existing tests.
  - Validation: `npm test -w @cotraining/mobile -- --listTests`
- [ ] Step 0.2: Baseline: run `npm test -w @cotraining/mobile` once before any edit and record the pass count in the changes log (characterisation of today's behaviour, including `PlanScreen.test.tsx`, `TodayScreen.test.tsx`, `CameraLivePill.routes.test.tsx`, `modal-guard.test.ts`).
  - Why: CLAUDE.md non-negotiable 2 (brownfield behaviour is an acceptance criterion).
  - Success: the suite is green at b9eac95; count recorded.
  - Validation: `npm test -w @cotraining/mobile`

### [ ] Phase 1: API module and pure rules

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `apps/mobile/lib/api/checkin.ts`, mirroring `lib/api/planning.ts`'s header comment and shape: `getSession(baseUrl, bearer, sessionId, fetchImpl?)` (GET `/v1/sessions/{id}`), `startSession`, `endSession`, `approveSession` (POST `/start`, `/end`, `/approve`, no body), `disputeSession(baseUrl, bearer, sessionId, reason, fetchImpl?)` (POST `/dispute`, body `{ reason }` typed `components['schemas']['DisputeBody']`). Each returns `asSession(...)` imported from `./planning`. Export `CHECKIN_CODES` (`illegal_transition`, `terminal_state`, `not_a_member`, `too_early`, `window_closed`, `owner_cannot_verify`, `reason_required`, `reproof_limit_reached`, `pact_not_active`, `week_not_locked`, `live_session`), `CheckinCode`, `CheckinErrorKind` (`network | unavailable | not-found | shape | CheckinCode | conflict | other`) and `checkinErrorKind(err)` with the same branch order as `planningErrorKind`. Path segments through `encodeURIComponent`.
  - Why: research §Selected Approach, §Evidence (checkin.py:73-135, schema.d.ts:517-530, 725-731, state_machine.py:24-44, checkin commands.py:183-197).
  - Success: typecheck passes; the module imports nothing from `features/`.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.2: Add `apps/mobile/lib/api/checkin.test.ts`: each call's method, path and bearer (a `fetchImpl` mock with `response()` from fixtures, `opaque('access')`), the dispute body `{ reason }`, a bad body throws `ApiError('shape')`, and `checkinErrorKind` for network, 503, 404, a known 409 code, an unknown 409 code (`conflict`) and a non-ApiError (`other`).
  - Why: research §Conventions (typed calls, closed list, `other` fallback).
  - Success: the file passes.
  - Validation: `npm test -w @cotraining/mobile -- lib/api/checkin.test.ts`
- [ ] Step 1.3: Add `apps/mobile/features/checkin/rules.ts`: `VERIFY_TIMEOUT_HOURS = 24`, `SESSION_MIN_MINUTES = 15`, `SESSION_MAX_HOURS = 4`, `DISPUTE_REASON_MAX_CHARS = 200`, each with a doc comment naming its `settings.py` field, header comment as `features/pact/rules.ts:1-4`.
  - Why: research §Open Decisions (mirrored numbers), settings.py:58,77,78,158,159; Alternative D.
  - Success: file exists; no other file defines these constants.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.4: Add `apps/mobile/features/checkin/rules.test.ts`: the drift test (read `services/api/cotraining/settings.py` as text, fold `\r\n`, `^\s+<name>: int = (\d+)` for `verify_timeout_hours`, `session_min_minutes`, `session_max_hours`, `dispute_reason_max_chars`), and the digit rule: no ASCII digit in any leaf of `da.checkin`, `en.checkin`, `da.verify`, `en.verify` outside `{{placeholders}}`.
  - Why: research §Conventions (mirrored numbers, digit-free copy); keeps `features/pact/rules.test.ts` untouched.
  - Success: passes; changing `SESSION_MIN_MINUTES` to 16 makes it fail (check once by hand, then restore with `git checkout --`).
  - Validation: `npm test -w @cotraining/mobile -- features/checkin/rules.test.ts`
- [ ] Step 1.5: Add `apps/mobile/features/checkin/verdict.ts` (pure, `now` and `myId` passed in, no clock read):
  - `type Verdict = 'planned' | 'running' | 'submitted' | 'approved' | 'auto-approved' | 'disputed' | 'missed' | 'rescued' | 'unknown'`; `verdictOf(session)` per the research verdict table (`due` reads `planned`; `verified` + `partner` → `approved`; `verified` + `auto` → `auto-approved`; `verified` with another source → `unknown`; any other status → `unknown`).
  - `minutesOf(session)`: whole minutes `floor((ended_at - started_at) / 60000)`, `null` when either is null.
  - `dayEndOf(session, tz)`: the next local midnight after the slot's local day in `tz` (`localToInstant(addDays(localDayOf(slot_start_at, tz), 1), 0, tz)`; `addDays` local to this file on `YYYY-MM-DD`).
  - `canStart(session, myId, weekStatus, now, tz)`: mine, `weekStatus === 'locked'`, status `planned`/`due` or (`disputed` and `reproof_count < 1`), `now >= slot_start_at` and `now < dayEndOf`.
  - `canEnd(session, myId)`: mine and status `live`.
  - `canVerify(session, myId, now)`: `myId` defined, `session.user_id !== myId`, status `submitted`, and `now < ended_at + VERIFY_TIMEOUT_HOURS` (`now` passed in).
  - `canSendDispute(reason)`: `reason.trim().length > 0 && reason.length <= DISPUTE_REASON_MAX_CHARS`.
  - `autoApproveAt(session)`: `ended_at + VERIFY_TIMEOUT_HOURS` as ISO, `null` when not ended.
  - `weekProgress(plan)`: `{ verified, waiting, target }` from a `MemberPlan` (`verified` = sessions with status `verified`; `waiting` = `submitted`; `target` = `weekly_target`).
  - `pendingForMe(weeks, myId)`: the partner's `submitted` sessions across the given weeks, oldest `ended_at` first, de-duplicated by id.
  - `previousWeekStart(weekStart)`: `YYYY-MM-DD` minus seven days.
  - Why: research §Evidence (verdict table, planned_session.py, check-in decisions 3, 5, 6, 7, 9, 10), §Open Decisions; user requirement "Owner cannot verify".
  - Success: typecheck passes.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.6: Add `apps/mobile/features/checkin/verdict.test.ts`: every row of the verdict table plus `unknown` for an unknown status and for `verified` with a null source; `minutesOf`; `dayEndOf` across Europe/Copenhagen's 2027-03-28 change; `canStart` before the slot, in the window, at the day end, on a `planning` week, for the partner, for `disputed` with `reproof_count` 0 and 1; `canEnd`; **`canVerify` is false when `session.user_id === myId` (negative control 1, pure half)**, false when `myId` is undefined, false after the window, true for the partner's submitted session; **`canSendDispute('')` and `canSendDispute('   ')` are false (negative control 2, pure half)**, true for one character, false above `DISPUTE_REASON_MAX_CHARS`; `weekProgress`; `pendingForMe` excludes my own submitted session and de-duplicates; `previousWeekStart` across a month end.
  - Why: user requirement negative controls; research §Evidence.
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/checkin/verdict.test.ts`

### [ ] Phase 2: Queries, catalogue blocks and shared pieces

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `apps/mobile/features/checkin/queries.ts`: `sessionKey = (id) => ['session', id] as const`; `useSessionById(id)` (GET via `authed`, `retry` off for `not-found`, as `useWeek`); `useStartSession(pactId)`, `useEndSession(pactId)`, `useApproveSession(pactId)`, `useDisputeSession(pactId)` (each `useMutation` through `useSession((s) => s.authed)` and `apiBaseUrl()`; `onSuccess` writes the answered session into `sessionKey(id)` with `setQueryData`; `onSettled` invalidates `pactPlanKey(pactId)` and `sessionKey(id)` without awaiting, as `useRespondReschedule` does). Keys hold ids only.
  - Why: research §Selected Approach (one key per session plus the pact's plan prefix), §Conventions (`features/plan/queries.ts:55-90`).
  - Success: typecheck passes.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.2: Add `apps/mobile/features/checkin/queries.test.tsx`: a submitted approve writes the session into its key and invalidates `['plan', PACT_ID]`; a refused approve (409 `illegal_transition`) still invalidates both; no key holds a token (inspect `queryCache.getAll()` keys as `features/pact/queries.test.tsx` does).
  - Why: AGENTS.md credential rule; research §Conventions.
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/checkin/queries.test.tsx`
- [ ] Step 2.3: Append two top-level blocks `checkin` and `verify` to `apps/mobile/lib/i18n/da.ts` and `apps/mobile/lib/i18n/en.ts`, after the `plan` block, as one contiguous addition each (no edit to existing keys). Keys at least: `checkin.start` ("Start session"/"Start træning"), `checkin.end` ("End session"/"Afslut træning"), `checkin.running` (`{{time}}`), `checkin.runningUntil` (`{{time}}`, from `SESSION_MAX_HOURS`), `checkin.underMinimum` (`{{count}}` from `SESSION_MIN_MINUTES`), `checkin.notYet` (`{{time}}`), `checkin.noPhoto`, `checkin.reproof`, `checkin.state.{planned,running,submitted,approved,autoApproved,disputed,missed,rescued,unknown}`, `checkin.missedReason.{below_minimum,day_ended,disputed_again,dispute_expired,other}`, `checkin.progress` (`{{verified}}`, `{{target}}`), `checkin.waiting` (`{{count}}`), `checkin.weekTitle`, `checkin.refusal.<every CheckinCode>`, `checkin.refusal.{conflict,network,unavailable,other}`; `verify.title`, `verify.lead` (`{{name}}`: "<Name> checked in by hand: no snaps. You decide."), `verify.planned`, `verify.started`, `verify.ended`, `verify.minutes` (`{{count}}`), `verify.autoApproves` (`{{time}}`), `verify.approve` ("Approve"/"Godkend"), `verify.dispute` ("Dispute"/"Bestrid"), `verify.reasonLabel`, `verify.reasonRequired`, `verify.sendDispute`, `verify.cancel`, `verify.ownSession`, `verify.alreadyDecided`, `verify.notFound`, `verify.loadError`, `verify.disputeReason` (`{{reason}}`), `verify.pending` (`{{name}}`), `verify.open`, `verify.done.{approved,disputed}`. No digit in copy; none of the banned words ("Submit", "Try again", "Something went wrong" and their Danish equivalents used as banned in UX-SPEC 11). Danish written natively.
  - Why: user requirement "All strings in da and en", "keep catalogue additions in their own block"; research §Conventions; UX-SPEC 11.
  - Success: `catalogues.test.ts` and `features/checkin/rules.test.ts` (digit rule) pass; `git diff` shows two added blocks and no changed line in other blocks.
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n features/checkin/rules.test.ts`
- [ ] Step 2.4: Add `apps/mobile/features/checkin/refusal.ts`: `checkinRefusalKey(kind)` mapping a `CheckinErrorKind` to `checkin.refusal.*` (`not-found` and `shape` to `checkin.refusal.other`), as `features/plan/refusal.ts`.
  - Why: research §Conventions (refusal kind to catalogue key).
  - Success: typecheck passes (the key type is a template literal over the catalogue).
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.5: Add `apps/mobile/features/checkin/VerdictLine.tsx`: props `session`, `tz`; renders `t('checkin.state.<verdict>')` and, for `missed`, the reason line; for `disputed`, the reason text; `ui.label` styling, `testID="verdict-<id>"`, never blank (unknown → `checkin.state.unknown`). Add `apps/mobile/features/checkin/WeekProgress.tsx`: props `plan: MemberPlan`, optional `name`; renders `checkin.progress` and, when `waiting > 0`, `checkin.waiting`; `testID="progress-<user_id>"`. Shared components from `features/auth/ui.tsx` and tokens from `lib/theme` only.
  - Why: user requirement (verdict states and progress on three surfaces); research §Selected Approach (`VerdictLine` shared).
  - Success: typecheck and lint pass.
  - Validation: `npm run typecheck -w @cotraining/mobile && npm run lint -w @cotraining/mobile`
- [ ] Step 2.6: Add `apps/mobile/features/checkin/components.test.tsx`: `VerdictLine` for each of submitted, approved, auto-approved, disputed (reason shown), missed (reason shown), unknown (words, not blank), in da and en; `WeekProgress` "1 of 3" equivalent with interpolated numbers and the waiting line.
  - Why: user requirement verdict states; UX-SPEC 5 (never a blank).
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/checkin/components.test.tsx`

### [ ] Phase 3: Owner flow on Plan week

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/features/checkin/CheckInPanel.tsx` (owner only; inline, no Modal, no sheet): props `session`, `pactId`, `tz`, `weekStatus`, `myId`, `now`. Renders: when `canStart` → `ActionButton` `checkin.start` (`testID="checkin-start-<id>"`, `busy` while pending) plus `checkin.noPhoto`, and `checkin.reproof` when status is `disputed`; when planned but before the slot → `checkin.notYet` with the slot time; when `live` → `checkin.running` (started time via `clockText(localMinuteOf(started_at, tz))`), `checkin.runningUntil` (started + `SESSION_MAX_HOURS`), the elapsed minutes, and when elapsed `< SESSION_MIN_MINUTES` the `checkin.underMinimum` warning, then `ActionButton` `checkin.end` (`testID="checkin-end-<id>"`); after a successful start or end a polite live-region line; a refusal → `ErrorText` with `checkinRefusalKey(checkinErrorKind(error))`. Statuses past `live` render nothing here (the row's `VerdictLine` says the state).
  - Why: user requirement (start, running, end, submit with no photo); research §Selected Approach, §Open Decisions (End asks nothing extra; inline warning below the minimum), check-in decisions 3, 5, 6.
  - Success: typecheck and lint pass; `modal-guard.test.ts` passes.
  - Validation: `npm run typecheck -w @cotraining/mobile && npm test -w @cotraining/mobile -- components/modal-guard.test.ts`
- [ ] Step 3.2: Replace the body of `apps/mobile/features/plan/CheckInEntry.tsx`: keep the export name, new props `{ session, pactId, tz, weekStatus, myId, now }`, render `<CheckInPanel …/>`; rewrite its header comment to say what it is now.
  - Why: research §Evidence (`CheckInEntry.tsx:1-10` is the stub this slice replaces).
  - Success: typecheck passes.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.3: Edit `apps/mobile/features/plan/SessionRow.tsx`: (a) at :206 change the mount to `{mine && weekStatus === 'locked' && <CheckInEntry session={session} pactId={pactId} tz={tz} weekStatus={weekStatus} myId={myId} now={now} />}`; (b) after the label line add `{weekStatus !== 'planning' && <VerdictLine session={session} tz={tz} />}`; (c) for the partner's row (`!mine`) with `canVerify(session, myId, now)`, add a secondary `ActionButton` `verify.open` (`testID="plan-verify-<id>"`) that pushes `/verify/<id>` (`useRouter` from `expo-router`).
  - Why: research §Evidence (SessionRow.tsx:134-150, :206); user requirement (verdicts on Plan week; owner cannot verify).
  - Success: typecheck passes; existing `PlanScreen.test.tsx` cases stay green.
  - Validation: `npm test -w @cotraining/mobile -- features/plan`
- [ ] Step 3.4: Edit `apps/mobile/features/plan/PlanScreen.tsx` `LockedWeek` (:145-190): render `<WeekProgress plan={mine} />` under `plan.yours` when `mine` is defined, and `<WeekProgress plan={theirs} name={partnerName} />` in the partner block.
  - Why: user requirement (week's progress against the target on Plan week).
  - Success: typecheck passes.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.5: Add `apps/mobile/features/checkin/CheckInPanel.test.tsx` (`jest.mock('../../lib/api/checkin')`, `features/plan/clock.ts` mocked as `PlanScreen.test.tsx` does): Start shown in the window and calls `startSession` with the session id; not shown before the slot (the notYet line instead) and not shown after the day end; a `live` session shows the running line and End, below the minimum the warning; End calls `endSession`; a 409 `too_early` shows its words; `network` shows the offline words; a `disputed` session with `reproof_count` 0 offers Start with the re-proof line, with 1 offers nothing; the partner's session renders no panel (the mount condition) — asserted through `SessionRow`.
  - Why: user requirement (states with tests); UX-SPEC 5.
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/checkin/CheckInPanel.test.tsx`
- [ ] Step 3.6: Extend `apps/mobile/features/plan/PlanScreen.test.tsx`: a locked week with my `submitted`, my `verified`/`partner`, the partner's `verified`/`auto`, `disputed` and `missed` sessions shows each verdict line; my progress and the partner's progress lines; the partner's `submitted` row shows `plan-verify-<id>` and pressing it pushes `/verify/<id>`; **my own `submitted` row shows no `plan-verify-<id>` and no `verify-approve`** (negative control 1 on Plan week); a planning week shows no verdict line.
  - Why: user requirement (verdicts on Plan week; owner cannot verify).
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx`

### [ ] Phase 4: Partner verify route

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `apps/mobile/features/verify/VerifyScreen.tsx` (default export; screen 17 for a manual session): reads the `session` param (`useLocalSearchParams`), `useSessionById`, `me` from `useSession`, the current pact for `tz` and the partner's name (`useCurrentPact`, `sides`). States: loading → `Skeleton`; error with nothing cached → `verify.loadError` + Retry; `not-found` → `verify.notFound` + a key back to Today; stale error over cached data → `today.refreshError` + last-updated time + Retry; `me === null` → `pactTerms.meUnknown` + Retry (`loadMe`), no keys (RT1 pattern, `PlanScreen.tsx:222-231`). Content: `verify.lead` with the partner's name, label, planned time (`slotText`), started, ended, minutes (`minutesOf`), `checkin.noPhoto`, `VerdictLine`, the dispute reason when present, `verify.autoApproves` with `autoApproveAt` while submitted. When `session.user_id === me.id` → `verify.ownSession` and no Approve, no Dispute (research Open Decision: read-only for the owner). When `canVerify(session, me.id, now)` → `ActionButton` `verify.approve` (`testID="verify-approve"`) and secondary `verify.dispute` (`testID="verify-dispute"`); Dispute expands inline a `Field` (`maxLength={DISPUTE_REASON_MAX_CHARS}`, `testID="verify-reason"`), `verify.sendDispute` (`testID="verify-send-dispute"`, always pressable so the guard is the code path, not the disabled state: `onPress` calls `disputeSession` only when `canSendDispute(reason)`, else shows `verify.reasonRequired` and sends nothing) and `verify.cancel`. After a verdict a polite live-region line `verify.done.*`. A 409 `illegal_transition`, `terminal_state` or `window_closed` on approve or dispute → `verify.alreadyDecided` and the re-read session's verdict (the already-verified conflict, UX-SPEC 5); other refusals → `checkinRefusalKey`; `network` → offline words. No Modal, no sheet, no camera or media import.
  - Why: user requirement (verify view, approve, dispute with required reason, owner cannot verify, UX-SPEC 5 states); research §Evidence (schema fields, check-in decisions 9, 11, 12), §Open Decisions.
  - Success: typecheck and lint pass.
  - Validation: `npm run typecheck -w @cotraining/mobile && npm run lint -w @cotraining/mobile`
- [ ] Step 4.2: Add `apps/mobile/app/verify/[session].tsx`: a comment line and `export { default } from '../../features/verify/VerifyScreen';` (as `app/plan.tsx`).
  - Why: AGENTS.md (route files only re-export); research §Selected Approach.
  - Success: file exists; no other code in it.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 4.3: In `apps/mobile/app/_layout.tsx:42-46`, add `<Stack.Screen name="verify/[session]" />` inside the `signedIn && hasPact` group, with no `presentation` option.
  - Why: research §Evidence (`_layout.tsx:42-46`, AC-8.5); AGENTS.md (no modal presentation).
  - Success: `modal-guard.test.ts` passes.
  - Validation: `npm test -w @cotraining/mobile -- components/modal-guard.test.ts`
- [ ] Step 4.4: Add `apps/mobile/features/verify/VerifyScreen.test.tsx` (`jest.mock('expo-router', …)` with `useLocalSearchParams`, `jest.mock('../../lib/api/checkin')`, `lib/api/pact` mocked as `TodayScreen.test.tsx` does, `me()` = `USER_A`):
  - **Negative control 1: the owner's own submitted session (`user_id: USER_A`) renders `verify.ownSession` and `queryByTestId('verify-approve')` and `queryByTestId('verify-dispute')` are null.** The test fails when the `canVerify` owner term is removed.
  - **Negative control 2: the partner presses Dispute, leaves the reason blank (and whitespace), presses Send: `disputeSession` is not called and `verify.reasonRequired` shows.** The test fails when the `canSendDispute` guard is removed.
  - Partner's submitted session: times, minutes, no-photo line, auto-approval time; Approve calls `approveSession` and the approved line shows; Dispute with a reason calls `disputeSession(…, 'synthetic reason')` and the disputed line shows.
  - States: loading skeleton; error with Retry (Retry re-reads); 404 not-found words; offline (`network`) words on approve; already-decided: approve answers 409 `terminal_state`, the screen shows `verify.alreadyDecided` and the re-read verdict; `me` null shows `pactTerms.meUnknown` and no keys; an `auto`-verified session shows auto-approved and no keys.
  - The reason field's `maxLength` equals `DISPUTE_REASON_MAX_CHARS`.
  - Why: user requirement negative controls and states.
  - Success: passes; each negative control fails when its guard term is deleted (try once, restore with `git checkout --`, log both runs in the changes log).
  - Validation: `npm test -w @cotraining/mobile -- features/verify/VerifyScreen.test.tsx`
- [ ] Step 4.5: Edit `apps/mobile/features/pact/routes.test.tsx`: import `app/verify/[session]` into the `routes` map as `'verify/[session]'`, mock `lib/api/checkin` (`getSession` resolving a synthetic submitted session), and add two cases: with no pact, `/verify/synthetic-1` does not stay on `/verify/synthetic-1` (lands on Today); with an active pact it renders `VerifyScreen`.
  - Why: research §Evidence (`features/pact/routes.test.tsx` pins the `hasPact` group); AC-8.5.
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx`
- [ ] Step 4.6: Edit `apps/mobile/components/CameraLivePill.routes.test.tsx`, mock block only: add `jest.mock('../lib/api/checkin', …)` with `getSession` resolving `session({ status: 'submitted', … })` from fixtures and the four mutations as `jest.fn()`, beside the `lib/api/planning` mock (:52-62); add `/verify/synthetic-1` to the enumeration `arrayContaining` list (:116-133).
  - Why: research §Evidence (`CameraLivePill.routes.test.tsx:47-58, 100-155`: the route is enumerated from the file system; `getSession` must not hit the network); user requirement "the camera-live route test covers the new routes".
  - Success: the route test passes and lists `/verify/synthetic-1`.
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx`

### [ ] Phase 5: Today and the pact profile

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `apps/mobile/features/verify/PendingVerify.tsx`: props `sessions` (from `pendingForMe`), `partnerName`, `tz`; one block per pending session: `verify.pending` with the name and the slot time, and a secondary `ActionButton` `verify.open` (`testID="today-verify-<id>"`) pushing `/verify/<id>`. Secondary, never the primary key (AC-8.3 keeps one primary key).
  - Why: user requirement (pending-verification item on Today); research §Open Decisions (Start stays on Plan week; Today's primary key rule).
  - Success: typecheck passes.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.2: Edit `apps/mobile/features/today/TodayScreen.tsx`, only when `pact.status === 'active'`: `useCurrentWeek(pact.id)` and `useWeek(pact.id, previousWeekStart(current.week_start), enabled once the current week is read)` (a 404 on the previous week reads as none); render a "This week" block (`checkin.weekTitle`): my `WeekProgress`, a `VerdictLine` for each of my sessions of the current week whose verdict is not `planned`, and, for my `live` session, the running line with a secondary key to `/plan`; then `PendingVerify` with `pendingForMe([current, previous], me?.id)`. Week states: loading → a `Skeleton` line in the block; error → `today.refreshError` + Retry inside the block (never a blank; the pact part of Today stays as it is). `me` null → no pending item (the RT1 rule: never guess whose session). Update the header comment (W7 plan-week decision 7 is superseded for Today by this slice; cite the new decision).
  - Why: user requirement (Today: pending item, verdict states, progress, a running session from Today); research §Evidence (`TodayScreen.tsx:1-100`), §Open Decisions (b).
  - Success: typecheck passes; existing Today cases unchanged in outcome.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.3: Edit `apps/mobile/features/today/TodayScreen.test.tsx`: add `jest.mock('../../lib/api/planning', …)` (`getCurrentWeek`, `getWeek` as `jest.fn()`, default resolving `week()`), keep every existing case green; add cases: the partner's submitted session in the current week shows `today-verify-<id>` and pressing it pushes `/verify/<id>`; one in the previous week shows too; **my own submitted session shows no `today-verify-<id>`** (negative control 1 on Today); the progress line; a disputed and a missed verdict line; the week read failing shows its error line with Retry while the pact content stays; a previous-week 404 shows no error; no week call while the pact is pending.
  - Why: user requirement (Today states with tests; owner cannot verify).
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx`
- [ ] Step 5.4: Edit `apps/mobile/features/pact/PactProfileScreen.tsx`: under the members block, when `pact.status === 'active'`, a "This week" section reading `useCurrentWeek(pact.id)`: `WeekProgress` for me and the partner, and a `VerdictLine` per session not `planned`; loading → `Skeleton`; error → its own `ErrorText` + Retry (`testID="pact-profile-week-error"`), the rest of the profile unchanged. No keys (the profile stays read-only).
  - Why: user requirement (verdicts and progress on the pact profile); research §Evidence (`PactProfileScreen.tsx:150-215`).
  - Success: typecheck passes.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.5: Edit `apps/mobile/features/pact/PactProfileScreen.test.tsx`: mock `lib/api/planning`; cases: both progress lines and an approved and an auto-approved verdict line; the week error line with Retry while the facts stay; a pending pact makes no week call; existing cases stay green.
  - Why: user requirement; UX-SPEC 5.
  - Success: passes.
  - Validation: `npm test -w @cotraining/mobile -- features/pact/PactProfileScreen.test.tsx`

### [ ] Phase 6: Docs

<!-- parallelizable: false -->

- [ ] Step 6.1: Insert `## W7 decisions (slice wp5-manual-checkin-mobile, 2026-12-27)` into `docs/DECISIONS.md` after the `wp3-mobile-plan` section and before `## David's decisions`, with the opening line "Taken unattended on the plan's recommendation; David may override any of them, and every number below is a proposal." and the reference rule ("W7 check-in-mobile decision N"). Numbered decisions: 1 owner flow inline on the Plan week row via `CheckInEntry`, no owner route (keeps `/session/*` for W13); 2 `/verify/[session]` under `hasPact`, inline dispute reason (no sheet; AGENTS.md no-modal rule overrides UX-SPEC 17's "sheet"); 3 verdict derived from `status` + `verdict_source`, `due` reads planned, unknown in words; 4 Today reads the current and the previous week for pending items (supersedes plan-week decision 7 for Today); 5 the owner sees `/verify/<own id>` read-only; 6 mirrored numbers in `features/checkin/rules.ts` with their own drift test; 7 End asks no confirmation, warns inline below `SESSION_MIN_MINUTES`; 8 progress counts only `verified`, `submitted` shown as waiting; 9 the already-decided conflict re-reads the session; 10 Danish copy awaits David's read; 11 a list endpoint for pending verdicts is a follow-up API slice.
  - Why: user requirement (the new DECISIONS section); research §Open Decisions.
  - Success: section exists once, in that position; no other section changed.
  - Validation: `git -C C:/dev/af-wt/wp5-manual-checkin-mobile diff --stat docs/DECISIONS.md` (additions only)
- [ ] Step 6.2: Update `apps/mobile/AGENTS.md`: the intro gains one "Since W7 (`wp5-manual-checkin-mobile`)" sentence; the `app/` row names `verify/[session].tsx` and the `hasPact` group; the `features/plan/` row describes `CheckInEntry` as the owner's check-in panel mount and the verdict and progress lines; the `features/today/` and `features/pact/` rows mention the week block; new rows `features/checkin/` and `features/verify/`; the `lib/api/` row names `checkin.ts`; one convention bullet: "Approve and Dispute are offered only through `canVerify` (`features/checkin/verdict.ts`), never to the session's owner."
  - Why: CLAUDE.md rule 7 (docs ship with the code); `apps/mobile/AGENTS.md:5-20`.
  - Success: every new file is named in AGENTS.md.
  - Validation: (manual verification) read the diff.

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run the mobile checks: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`.
  - Success: all exit 0; test count ≥ the Phase 0 baseline plus the new cases.
- [ ] Step 7.2: Stage the slice (`git -C C:/dev/af-wt/wp5-manual-checkin-mobile add -A apps/mobile docs/DECISIONS.md`, never commit) and run `node scripts/check.mjs` from the worktree root.
  - Success: exits 0 (secret scan included: no token, key or real id in any new file).
- [ ] Step 7.3: Scope check: `git -C C:/dev/af-wt/wp5-manual-checkin-mobile status --short` lists only `apps/mobile/**`, `docs/DECISIONS.md` and `.rpi-tracking/**`; nothing under `services/`, `packages/`, `infra/`, `apps/web/`; `grep -rn "expo-camera\|expo-media\|Notifications\|WebSocket" apps/mobile/features/checkin apps/mobile/features/verify` finds nothing.
- [ ] Step 7.4: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 7.5: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole repo verification passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement Verification
- Mobile lint, types and tests pass — Command: `npm run lint -w @cotraining/mobile && npm run typecheck -w @cotraining/mobile && npm test -w @cotraining/mobile` — Traces to: user requirement "Typed calls … with tests"
- Negative control 1 (owner shown Approve on own session) is a failing assertion when the guard is removed — Command: `npm test -w @cotraining/mobile -- features/verify/VerifyScreen.test.tsx features/checkin/verdict.test.ts features/today/TodayScreen.test.tsx features/plan/PlanScreen.test.tsx` — Traces to: user requirement Verification
- Negative control 2 (dispute without a reason) is a failing assertion when the guard is removed — Command: `npm test -w @cotraining/mobile -- features/verify/VerifyScreen.test.tsx features/checkin/verdict.test.ts` — Traces to: user requirement Verification
- The modal guard and the camera-live route test cover `/verify/[session]` — Command: `npm test -w @cotraining/mobile -- components/modal-guard.test.ts components/CameraLivePill.routes.test.tsx` — Traces to: user requirement Verification
- The `hasPact` guard holds for the new route — Command: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx` — Traces to: research §Evidence (`_layout.tsx:42-46`), AC-8.5
- Mirrored numbers equal `settings.py` and no digit sits in `checkin`/`verify` copy — Command: `npm test -w @cotraining/mobile -- features/checkin/rules.test.ts` — Traces to: research §Conventions
- Both catalogues carry the same keys — Command: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` — Traces to: user requirement "All strings in da and en"

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The Danish copy reads natively — How to verify: David reads the `checkin` and `verify` blocks of `apps/mobile/lib/i18n/da.ts` — Traces to: research §Open Decisions (UX-SPEC 11, DESIGN-DIRECTION assumption 7)
- On a device, Start/End and the verify view behave against the local API (`docker compose -f infra/compose.yaml up`) with synthetic users, and the camera-live pill is unaffected — How to verify: David runs the development build; no `eas` command is run by any agent — Traces to: D6 bounds; plan-week decision 4 (Hermes `formatToParts`)

## Testing

Characterisation first: Phase 0 runs the mobile suite at b9eac95 and records its count; every existing case in `PlanScreen.test.tsx`, `TodayScreen.test.tsx`, `PactProfileScreen.test.tsx`, `routes.test.tsx` and `CameraLivePill.routes.test.tsx` must stay green after the edits (the edits add mocks and cases, they change no existing assertion). Suites: `lib/api/checkin.test.ts` (calls, shapes, error kinds), `features/checkin/verdict.test.ts` (pure rules), `rules.test.ts` (drift and digits), `queries.test.tsx` (cache and invalidation), `components.test.tsx`, `CheckInPanel.test.tsx` (owner states), `features/verify/VerifyScreen.test.tsx` (partner states and both negative controls), plus the extended Plan week, Today, profile and route tests. Negative controls: (1) the owner's own submitted session shows no Approve and no Dispute on the verify view, Today and Plan week; (2) Send with a blank or whitespace reason calls nothing and shows the required line. Each is proven to bite once by deleting its guard term and seeing the test fail, then restoring with `git checkout --` (never a `/tmp` copy), logged in the changes log. Then `node scripts/check.mjs`.

Why it was not caught: N/A - new work; no existing behaviour is being corrected.

## Falsifiable Verification

- The owner is never offered Approve or Dispute on their own session. Fails when: `VerifyScreen.test.tsx` "owner's own session" finds `verify-approve` or `verify-dispute`, or `TodayScreen.test.tsx`/`PlanScreen.test.tsx` find `today-verify-<id>`/`plan-verify-<id>` on my own submitted session.
- A dispute cannot be sent without a reason. Fails when: `disputeSession` mock has `toHaveBeenCalled()` true after Send with `''` or `'   '`, or `verify.reasonRequired` is absent.
- Every verdict state shows words, never a blank. Fails when: `components.test.tsx` renders an empty `verdict-<id>` text or a raw `checkin.state.*` key for any of submitted, approved, auto-approved, disputed, missed, unknown.
- The week's progress counts only verified sessions against the target. Fails when: `verdict.test.ts` `weekProgress` counts a `submitted` session as verified, or `PlanScreen.test.tsx` shows a progress line whose numbers differ from the fixture's.
- The new route is guarded and pill-safe. Fails when: `routes.test.tsx` stays on `/verify/synthetic-1` with no pact, `modal-guard.test.ts` reports a Modal import or modal presentation, or `CameraLivePill.routes.test.tsx` lacks `/verify/synthetic-1` or fails its pill assertion there.
- The already-decided conflict is handled. Fails when: approving into a 409 `terminal_state` does not show `verify.alreadyDecided`, or `getSession` is not called again.
- The mirrored numbers match the server. Fails when: `features/checkin/rules.test.ts` reports a constant differing from `settings.py`.
- The slice stays inside its files. Fails when: `git status --short` lists any path under `services/`, `packages/`, `infra/` or `apps/web/`, or `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - new work (task kind `new`); no defect class is being fixed.

## Risks

- W7c slices edit `apps/mobile` components, `features/pact/*` and the i18n catalogues in parallel — Mitigation: catalogue additions are two appended top-level blocks; no edit to `features/pact/rules*.ts`; `CameraLivePill.routes.test.tsx` edit limited to the mock block and one list entry; expect a rebase merge in `da.ts`/`en.ts`/`AGENTS.md` and keep both sides.
- Today gains two week queries, making `CameraLivePill.routes.test.tsx` slower (~28 s cold, 60 s limit per test) — Mitigation: queries run only for an active pact (the route test's pact is `pending` except on `/plan`), and checkin calls are mocked; if it nears the limit, log it in the changes log, do not raise the limit.
- `TodayScreen.test.tsx` cases with an active pact would reach the network without the new planning mock — Mitigation: Step 5.3 adds the mock before new cases; Phase 0 baseline shows any regression.
- The client's Start window can disagree with the server's (clock skew, zone) — Mitigation: the server stays authoritative; `too_early` and `window_closed` show their own words (Step 3.5 tests both).
- Hermes may lack `Intl.DateTimeFormat.formatToParts` — Mitigation: reuse `features/plan/week.ts` only; David's device check (plan-week decision 4) covers it; listed under Manual.
- `node scripts/check.mjs` runs `infra/verify.mjs`, which needs the Bicep CLI — Mitigation: earlier W7 slices ran it green in this environment; if the CLI is missing, record it in the changes log as an environment gap, not a slice failure, and run the remaining steps.
- Copy accidentally uses a banned word or a digit — Mitigation: the digit rule in `features/checkin/rules.test.ts`; Review checks UX-SPEC 11's banned list.

## Open Decisions (resolve before implementing)

All taken on their recommendation (unattended); none blocks.

- Where Today looks for pending verdicts — Recommended: the current and the previous week (research option b). Impact if deferred: a session ended late on Sunday is hidden after the week rolls over.
- Owner's Start on Today — Recommended: not now; Today shows a running session's line with a key to `/plan`, Start lives on Plan week. Impact if deferred: one more tap from Today; AC-8.3's one-primary-key rule kept.
- The owner opening `/verify/<own id>` — Recommended: read-only view with `verify.ownSession`, no keys. Impact if deferred: none; the API's `owner_cannot_verify` stays the backstop.
- Dispute reason field inline, not a sheet (UX-SPEC 17 says "sheet") — Recommended: inline, per `apps/mobile/AGENTS.md`'s no-modal rule and the camera-live pill (AC-4.11). Impact if deferred: none; recorded as W7 check-in-mobile decision 2 for David to override.
- `CheckInEntry` stays at `features/plan/CheckInEntry.tsx` as a thin mount of `features/checkin/CheckInPanel` — Recommended: keep the file (the plan slice's seam) and put the logic in `features/checkin/`. Impact if deferred: none.
- Confirmation on End and Dispute — Recommended: none (UX-SPEC 9 confirms only destructive actions); an inline warning when End is below `SESSION_MIN_MINUTES`. Impact if deferred: none.
- A verify link on the partner's submitted row in Plan week — Recommended: yes (secondary key to `/verify/<id>`). Impact if deferred: the partner reaches the verify view only from Today.
- Danish copy — Recommended: written natively by the implementer, flagged for David's read. Impact if deferred: copy may need a later edit.

## Out of Scope

- Any edit to `services/`, `packages/`, `infra/`, `apps/web/` — Reason: file ownership (task); the API and contracts landed in f75adbd.
- A list endpoint for sessions awaiting my verdict — Reason: API change; research Alternative C, a follow-up slice.
- Camera, snaps, media, push, realtime, the live-store or a new pill — Reason: D6 bounds; W13 owns the camera loop and `/session/*`.
- Rescue (AC-5.6) and the missed state's offer — Reason: a later slice (check-in decision 8); `rescued` maps to a neutral line only.
- The streak visual and `streak_state` on the pact band — Reason: not served (W5 decision 3); a W7c slice handles streak visuals.
- Editing `features/pact/rules.ts`, `rules.test.ts` or `PLANNING_CODES` — Reason: parallel W7c edits and plan-week decision 8.
- Any `eas` command, cloud resource, git remote, commit or push — Reason: D6 bounds; the main session owns commits.
