<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp5-manual-checkin-mobile | agent: research:wp5-manual-checkin-mobile -->
# Research: wp5-manual-checkin-mobile (the mobile half of cotraining-D8's manual loop)

**Commit:** b9eac95f51af99fd04e0e2f012ac1a6ff090b5b0
**Branch:** run/wp5-manual-checkin-mobile
**Repo:** cotraining (worktree C:/dev/af-wt/wp5-manual-checkin-mobile of C:/dev/cotraining)
**Date:** 2026-12-27

W7d slice. The manual check-in API landed (f75adbd): an owner starts, ends and submits a planned session with no photo; only the partner approves or disputes (with a reason); the tick auto-ends, auto-approves, marks missed and closes weeks. The mobile app has the entry point (`CheckInEntry`, a stub) on a planned session of a locked week, left by the Plan week slice (000001b). This research maps what the app must add: the owner's start, running and end states; the partner's pending item on Today and a verify view; the verdict states on Today, Plan week and the pact profile; the week's progress against the target. Verification commands were not run: `node_modules` is absent in the worktree (the plan stage runs `npm ci` per CLAUDE.md before any check). The repo CLAUDE.md exists, so its commands are the verification commands (`node scripts/check.mjs`).

## Scope and Success Criteria

- Scope in: `apps/mobile` only: `features/checkin/` (owner side), `features/verify/` (partner side), `lib/api/checkin.ts`, app route(s), Today, Plan week (`SessionRow`, `CheckInEntry`), pact profile wiring, the da and en catalogues (own block), tests; a new `W7 decisions (slice wp5-manual-checkin-mobile, 2026-12-27)` section in `docs/DECISIONS.md`.
- Scope out: `services/`, `packages/`, `infra/`, `apps/web`; camera, snaps, push, media, realtime, rescue (AC-5.6), the streak visual (`streak_state` is not served, W5 decision 3), notifications, any `eas` command (D6).
- Assumptions:
  - The API at b9eac95 is as `services/api/AGENTS.md` and `docs/DECISIONS.md` (W7 check-in section) say; I read `http/checkin.py`, the contract and the domain refusal enums, not the database twin.
  - The camera-live pill is driven by `lib/live/live-store.ts` for the camera loop; the manual loop never sets it, so "stays mounted as today" means: add no pill code, add no Modal, add no per-screen pill, and let the route test cover the new route.
  - Synthetic ids only in fixtures (`lib/testing/fixtures.ts` pattern).
- Success criteria for this research:
  - The planner can begin without re-investigating the contract, the refusal codes, the screens to touch, or the test inventory.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp5-manual-checkin-mobile --term manual-checkin-mobile --term CheckInEntry --term useStartSession --repo C:/dev/af-wt/wp5-manual-checkin-mobile` exited 1 with 79 hits: 0 commits, 7 pickaxe, 0 branch, 18 head-file, 54 worktree-file. Dispositioned: every one is related, none is the same change. The pickaxe hits are b9eac95, 000001b and 58b2d7a (the Plan week slice and its review logs, which name this slice as the next one), and f75adbd (the API slice). The file hits are the `.rpi-tracking` plans, research and reviews of wp3-mobile-plan and wp5-manual-checkin-api, in HEAD, in the main checkout, and in sibling worktrees (w7c-union, w7d-union, wp0-hosted-jobs-db, wp5-rescue-api, wp6-projections-stats-api). The only branch of this slice is the worktree's own `run/wp5-manual-checkin-mobile`, at the base commit b9eac95 with nothing on it. By hand: no `features/checkin` or `features/verify` directory exists in any worktree of C:/dev/cotraining (loop over `git worktree list`). `apps/mobile/features/plan/CheckInEntry.tsx:1-10` is the stub this slice replaces.
- Task kind: new - STAGE-INPUT `taskKind` is `new`: nothing in `apps/mobile` calls `/v1/sessions/{id}/start|end|approve|dispute` yet (`lib/api/planning.ts` has only reschedule calls, lines 78-107).
- Premise: N/A - new work, no existing behaviour to confirm. The facts the task leans on were confirmed anyway where they are inputs: the API routes exist (`services/api/cotraining/http/checkin.py:73-135`), the contracts are generated (`packages/contracts/src/schema.d.ts:537-660`, `SessionResponse` at 1020-1090), and the stub exists with the stated mount (`features/plan/SessionRow.tsx:206`).

## Research Questions

1. What does the API give the app (calls, fields, refusal codes), and what is missing (a pending-verification list, a streak state)?
2. How is each verdict state derived from `SessionResponse`?
3. Where does the partner find a pending session (Today has no week call), and which week?
4. Which screens, routes and shared pieces change, and what do the existing guards and route tests require of a new route?
5. Which numbers does the UI need, and how are they kept in step with `settings.py`?
6. What are the states and refusals the UI shows (UX-SPEC section 5), and which tests prove the two negative controls?
7. What does the parallel W7c work put at risk (shared files)?

Answers are under Evidence; the selection is under Selected Approach.

## Selected Approach

One typed API module plus two feature folders, with the owner's flow inline on the Plan week row (replacing the `CheckInEntry` stub) and the partner's flow on a new `/verify/[session]` route reached from a Today item.

**Rationale:** The API addresses a session by id with five typed calls and returns the same `SessionResponse` from each (`http/checkin.py:14-16`, `schema.d.ts:2566-2700`), so one query key per session plus one invalidation of the pact's plan queries keeps every surface (Today, Plan week, pact profile, verify) consistent without a second source of truth. The owner's start, running and end states need no screen of their own: the planned row already knows the session, the time and the mount point (`SessionRow.tsx:206`, DECISIONS W7 plan-week decision 9 says that slice "changes one file"), an inline expansion avoids any route or sheet and keeps the pill rules trivially true (plan-week decision 1). The partner's verify view is a screen by UX-SPEC (screen 17, `/verify/[proof]`, UX-SPEC.md:104) and needs a route because Today's item opens it; a route also gets the camera-live route test and the `hasPact` guard for free.

**Pattern reference:** the planning slice end to end: `lib/api/planning.ts:1-167` (typed calls over `requestJson`, a closed code list and `planningErrorKind`), `features/plan/queries.ts:1-90` (TanStack hooks through `useSession` `authed`, keys of ids only, invalidate `['plan', pactId]`), `features/plan/SessionRow.tsx` (inline actions, `ErrorText` with a catalogue key from the refusal kind), `features/pact/rules.ts` plus `rules.test.ts:10-35` (mirrored numbers, drift-tested against `settings.py`).

**Implementation impact (preview, not a plan):**

- `lib/api/checkin.ts` (+ test): `getSession`, `startSession`, `endSession`, `approveSession`, `disputeSession`, the response guard (reuse `asSession`, exported at `planning.ts:43`), and `checkinErrorKind` with its own closed code list.
- `features/checkin/`: `verdict.ts` (pure verdict derivation and week progress), `rules.ts` (mirrored numbers, own drift test, so no edit to `features/pact/rules.ts`), `queries.ts`, `CheckInEntry` body (moved or kept at `features/plan/CheckInEntry.tsx`, see Open Decisions), `VerdictLine` shared by Today, Plan week and the profile.
- `features/verify/VerifyScreen.tsx` (+ test) and `app/verify/[session].tsx` (a re-export, as every route file is) joined to the `signedIn && hasPact` group in `app/_layout.tsx:42-46`.
- `features/today/TodayScreen.tsx`: a week query and a pending-verification item; `features/pact/PactProfileScreen.tsx`: this week's progress and verdicts; `features/plan/SessionRow.tsx` (+ `PlanScreen.tsx` `LockedWeek`): the verdict on every session row and the entry mounted past `planned`.
- `lib/i18n/da.ts`, `en.ts`: one new top-level block each (`checkin`, `verify`), nothing interleaved with existing groups.
- Tests: new files per module, edits to `TodayScreen.test.tsx`, `PlanScreen.test.tsx`, `PactProfileScreen.test.tsx`, `routes.test.tsx` mocks (see Evidence), `lib/testing/fixtures.ts` (additive helpers only).
- `docs/DECISIONS.md`: the new W7 section, numbered from 1; the doc's reference rule says to qualify as "W7 check-in-mobile decision N" (DECISIONS.md:505).

## Evidence

### Codebase

API and contract (read only, anchored at b9eac95):

- `services/api/cotraining/http/checkin.py:73-135` - four POST routes, no body except dispute: `/v1/sessions/{id}/start`, `/end`, `/approve`, `/dispute` (`DisputeBody {reason: string}`, `schema.d.ts:725-731`). Each answers the session as `SessionResponse` (200), 404 (one body for missing or not-yours), 409 with the code as `detail`, 422, 401, 503. `require_session_member` answers 404 before the body is read.
- `packages/contracts/src/schema.d.ts:517-530` - `GET /v1/sessions/{session_id}` exists (`getSession`); `lib/api/planning.ts` has no call for it, so the verify view needs a new `getSession`.
- `schema.d.ts:1020-1090` - `SessionResponse`: `status`, `check_in_mode` (`manual` once started, else null), `started_at`, `ended_at`, `snap_count`, `verdict_source` (`partner` | `auto` | null), `verified_at`, `missed_reason`, `dispute_reason`, `reproof_count`, `slot_start_at`, `scheduled_day`, `label`, `user_id`, `pact_id`, `reschedule`. No `verified_by`, no minutes, no streak: minutes are `ended_at - started_at` computed in the app.
- `schema.d.ts:832-850, 1133-1161` - `MemberPlanResponse {planned, placed, sessions, sessions_visible, source, user_id, weekly_target}` and `WeekResponse {status, closed_at, streak, locks_at, plans, week_start}`. The week's progress against the target is `weekly_target` and the count of the member's `verified` sessions; the partner's sessions are visible only once the week has locked (`commands.py` `_member_session`, `app/checkin/commands.py` the `PLANNING` check at the partner branch; plan-week decision 13).
- `app/checkin/commands.py:183-197` - a check-in runs only on a `locked` week of an `active` pact, else 409 `pact_not_active` or `week_not_locked`; a `succeeded` or `failed` (closed) week therefore refuses every check-in command with `week_not_locked`.
- `domain/state_machine.py:24-44` - the full refusal vocabulary a check-in 409 can carry: `illegal_transition`, `terminal_state`, `not_a_member`, `too_early`, `window_closed`, `owner_cannot_verify`, `reason_required`, `reproof_limit_reached`, `consent_required`, `live_session`, and others the check-in never raises. `app/planning/model.py:12-30` adds the planning codes, and `app/checkin/model.py:15-20` adds `sessions_open`, `earlier_week_open`, `not_due` (tick only). The planning module's `PLANNING_CODES` (`lib/api/planning.ts:109-129`) holds nineteen of them and is pinned by W7 plan-week decision 8; the check-in's own list belongs in its own module, not an edit to that one.
- `domain/planned_session.py:1-30` - the machine: `planned -> due -> live -> submitted -> verified`; `submitted -> disputed -> live` (one re-proof by a new Start); a second dispute or an unanswered one at the day end is `missed`; Start before the slot is `too_early`; at or after the day end `window_closed`; Approve and Dispute are `window_closed` from `ended_at + verify_timeout_hours`; an Approve of a session not `submitted` is `_ILLEGAL` (table lines 443-471) or `terminal_state`.
- `docs/DECISIONS.md:482-499` (W7 check-in decisions) - 3: `planned -> due -> live` is one command (the app never sees `due` from the API, but a `due` string is possible in `status`; treat it as `planned`); 5: End below `session_min_minutes` is `missed` (`below_minimum`), and the owner's End is capped at `started_at + session_max_hours`; 6: one re-proof through the same `/start`; 7: the day end is the next local midnight in the pact zone; 9: `dispute_reason_max_chars` 200, no HTTP minimum, a blank reason reaches the machine's `reason_required` 409; 11: both members see `dispute_reason` on the session; 12: T20, auto-approval lets an undisputed session pass (David's accepted for the manual loop).
- `services/api/cotraining/settings.py:58,77,78,158,159` - `verify_timeout_hours: int = 24`, `session_min_minutes: int = 15`, `session_max_hours: int = 4`, `reproof_limit: int = 1`, `dispute_reason_max_chars: int = 200`; all match the drift test's `^\s+name: int = (\d+)` pattern (`features/pact/rules.test.ts:13-17`).

Mobile app, what changes:

- `features/plan/CheckInEntry.tsx:1-10` - the stub, `({ sessionId }) => null`, "so that slice changes this file only". `features/plan/SessionRow.tsx:206` mounts it only for `mine && weekStatus === 'locked' && session.status === 'planned'`; to show the running, submitted and verdict states on the owner's row the mount condition must widen (a second line to edit in `SessionRow.tsx`, so "one file" no longer holds; DECISIONS plan-week decision 9).
- `features/plan/SessionRow.tsx:134-150` - the row shows time, label and the reschedule state only; no verdict. `features/plan/PlanScreen.tsx:150-190` `LockedWeek` renders both members' rows through `SessionRow` with `own` and `used`; a partner row has no check-in control, which is right (owner only).
- `features/today/TodayScreen.tsx:1-100` - no week call (plan-week decision 7 deferred it "for a label difference only"); it shows `PactBand state="building" weeks={0}` and the `today.plan` key for any active pact. A pending-verification item needs the current week here. Tests that render Today and so will fetch a week: `features/today/TodayScreen.test.tsx`, `components/nav.test.tsx`, `features/pact/routes.test.tsx`, `features/auth/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx` (the last already mocks `getCurrentWeek` and `getWeek` to `week()`, lines 47-58); the others must mock `lib/api/planning` or the Today item reads as a failed load.
- `features/pact/PactProfileScreen.tsx:150-215` - read-only, `PactBand building 0`, member rows with the weekly target only. Progress and verdicts go in a new section under the members; it is a data-bound surface, so UX-SPEC 5's states apply to the section (its own error line with Retry, never a blank).
- `app/_layout.tsx:42-46` - the `signedIn && hasPact` group (`pact/index`, `pact/terms`, `plan`); the new `verify/[session]` route joins it, so a link without a pact lands on Today (AC-8.5). `features/pact/routes.test.tsx` pins this group and needs the new route in its expectations.
- `components/CameraLivePill.routes.test.tsx:100-133, 135-155` - routes are read from the file system and a `[param]` becomes `synthetic-1`, so `/verify/synthetic-1` is enumerated and tested with no edit; the `seed` function makes the pact `pending` except on `/plan`. A verify route needs no `active` pact for the pill assertion, but `getSession` is not in the test's `lib/api/planning` mock (`:47-58`) and a real call would hit `http://api.synthetic.test`: add `jest.mock('../lib/api/checkin', ...)` to this file so the case does not depend on a network failure (one small edit to a file other W7c slices may also touch; keep it to the mock block). The enumeration test at `:116-133` lists routes with `arrayContaining`, so a new route breaks nothing; adding `/verify/synthetic-1` to that list is optional.
- `components/modal-guard.test.ts` scans every source file for `Modal` imports and modal presentations; a dispute reason typed inline (a `TextInput` revealed under the Dispute key) and an inline start/end confirmation introduce no Modal and no sheet, so the guard stays green with no edit. UX-SPEC.md:200 says "sheet with a text field"; a sheet is a Modal or a modal presentation here, which `AGENTS.md` forbids (`apps/mobile/AGENTS.md`, conventions: "no route or screen uses a modal `presentation`"), so the reason field must be inline.
- `features/auth/ui.tsx:12-45` `ActionButton` (`label`, `busy`, `disabled`, `secondary`, `testID`), `Field` (`:55`, a labelled `TextInput`), `ErrorText`, `styles as ui`; `features/pact/Skeleton.tsx` (loading), `components/Cast.tsx`, `components/MemberAvatar.tsx` (initials only), `components/PactBand.tsx`. No new component library is needed; "design-system components before custom ones" is met by these.
- `lib/api/http.ts:20-33, 50-70` - `ApiError.code` carries a 409's string `detail`; `Method` already has `POST`. `lib/auth/session.ts` `authed` is the only token path; hooks call `useSession((s) => s.authed)` (`features/plan/queries.ts:21-23`).
- `features/plan/week.ts:25-130, 165-200`, `features/plan/useNow.ts:10-20` - `zoneParts`, `localDayOf`, `slotText`, `clockText`, `slotIsFuture`, the 15 s `useNow` tick; the client-side "Start enabled from the slot start until the day end" reuses them (the day end is the next local midnight in the pact zone: `localToInstant(nextDay, 0, tz)` of `nextWeekStart`-style date arithmetic). The server stays authoritative (`too_early`, `window_closed`).
- `lib/testing/fixtures.ts:121-146, 161-174` - `session()` already carries every check-in field (W7a union F-C1 fixed this), `week()` has `closed_at` and `streak`; new tests need only overrides (`status: 'live'`, `check_in_mode: 'manual'`, `started_at`, ...) and one `me()`/`USER_A`/`USER_B` choice for the owner and partner.
- `lib/i18n/catalogues.test.ts:20-40` (same keys in da and en, no empty leaf, `en` typed as `typeof da`) and `features/pact/rules.test.ts:52-85` (digit-free copy for named groups, "outside its placeholders" for plan): a new `checkin` and `verify` group should be added to the digit rule, with numbers by interpolation from `features/checkin/rules.ts`.

How each verdict is read from a `SessionResponse` (the contract has no `verdict` field):

| Shown state | Derivation | Source |
| --- | --- | --- |
| Planned | `status` is `planned` or `due` | machine, `planned_session.py:46-53` |
| Running | `status === 'live'` (`reproof_count` 1 marks the re-proof) | `planned_session.py` `_reproof` |
| Submitted | `status === 'submitted'` | `/end` answer |
| Approved | `status === 'verified'` and `verdict_source === 'partner'` | `SessionResponse.verdict_source` |
| Auto-approved | `status === 'verified'` and `verdict_source === 'auto'` | W7 check-in decision 1 |
| Disputed | `status === 'disputed'` (the reason is `dispute_reason`) | decision 6, 11 |
| Missed | `status === 'missed'` (`missed_reason`: `below_minimum`, `day_ended`, `disputed_again`, `dispute_expired`) | `planned_session.py:61-65` |
| Rescued | `status === 'rescued'` | not reachable before the rescue slice; map it to a neutral line, never a raw key |

An unknown `status` or a `verified` with an unknown `verdict_source` must fall back to words ("Status not known"), never a blank (UX-SPEC 5, as `statusKey` does at `PactProfileScreen.tsx:33-37`).

Confirmed-by-reading contract facts that shape the UI:

- Owner vs partner is `session.user_id === me.id` (`SessionRow.tsx:130`'s `mine` is the same test). The API enforces `owner_cannot_verify`; the UI must not offer Approve or Dispute to the owner (AC-5.1 and the task's negative control). When `me` is unread (`useSession.me === null`) the screen must not guess: show `pactTerms.meUnknown` with Retry, as `PlanScreen.tsx:222-231` does (RT1 pattern).
- The verify window closes at `ended_at + verify_timeout_hours` (`window_closed`) and auto-approval runs then: the screen can show "Approves automatically at <time>" from a mirrored `VERIFY_TIMEOUT_HOURS` (UX-SPEC 9 says the line shows for all while Q9 is open, which is the state, SPEC AC-5.3).
- The manual session carries no snaps: `snap_count` 0 and `check_in_mode` `manual`. The verify view shows planned time (`slot_start_at`), actual `started_at` and `ended_at`, the minutes, the label, "no photo" copy and the dispute reason when one was given; UX-SPEC 5 row 17's "no snaps at all: 'No snaps. <Name> ended with 0 of 3. You decide.'" does not apply as worded (there is no 3), so the copy is its own: "<Name> checked in by hand: no snaps. You decide."

### External

- None: no library or SDK is added, no URL was fetched. `Intl.DateTimeFormat` `formatToParts` in the Hermes runtime remains David's open device check from W7 plan-week decision 4; the Start window arithmetic reuses `week.ts` and adds no new runtime dependency.

### Conventions Observed

- Typed calls, one `ApiError`, 409 `detail` as `code`, a closed code list with a kind mapper and an `other` fallback - `lib/api/planning.ts:109-167`, `lib/api/http.ts:20-33`.
- TanStack hooks via `useSession` `authed`; keys hold ids only; a successful mutation invalidates the `['plan', pactId]` prefix, and a refused answer re-reads it too (`onSettled`) - `features/plan/queries.ts:55-90`.
- Route files only re-export screens; screens and tests live in `features/` - `apps/mobile/AGENTS.md` conventions; `app/plan.tsx`.
- A mirrored server number is a constant plus a drift test reading `settings.py` as text with `\r\n` folded - `features/pact/rules.ts:1-26`, `rules.test.ts:10-17` (CLAUDE.md landmine: "a test that parses source text folds `\r\n` first").
- No raw colour or size; tokens from `lib/theme`; no icon library, no emoji, initials not photos - `AGENTS.md` conventions.
- Every screen string in da and en, `en` typed as `typeof da`, key sets compared by test; no digit in copy, numbers by interpolation - `catalogues.test.ts`, `rules.test.ts:52-85`.
- States per UX-SPEC 5: skeleton while loading; offline and error with Retry; stale cache kept with "Couldn't refresh. Retry." and the time; confirmations inline in a polite live region, never a toast or sheet - `PlanScreen.tsx:1-20`, `TodayScreen.tsx`.
- Banned words and canonical labels (UX-SPEC 11): Approve, Dispute, Start session, End session are the fixed domain actions; "Submit", "Try again", "Something went wrong" are banned (the existing `plan.refusal.other` copy is a plan-slice matter; do not reuse a banned phrase in new copy).
- Test shape: `jest-expo` + RNTL, `mockedX = fn as jest.MockedFunction`, `opaque('access')` for credentials, `renderRouter` for route tests - `CameraLivePill.routes.test.tsx`, `features/plan/PlanScreen.test.tsx`.

## Alternatives Evaluated

### Alternative A: Owner flow on its own route (`/session/[id]`), a full screen for start, running and end

- Summary: Plan week's entry pushes `/session/<id>`, a screen with the clock, Start and End; Today also links there for a running session.
- Pros: room for a running clock and a proper "ended" confirmation; matches the numbering of UX-SPEC screens 7, 9 and 14 (`/session/start`, `/session/live`, `/session/end`).
- Cons: those three routes are the camera loop's (sheet, live, end-and-send); taking `/session/*` for the manual loop would collide with W13 and invite a rename; two more routes and a back-navigation question; more surface for the pill route test and the guard.
- Rejected because: DECISIONS W7 plan-week decision 9 designed the mount so this slice changes "one file", and an inline control needs no route; W13 keeps its `/session/*` names (check-in decision 1 says W13 reuses the four routes, not new app routes).

### Alternative B: Partner verifies inline in the Plan week row, no verify route

- Summary: the partner's submitted sessions show Approve and Dispute on their row in `LockedWeek`.
- Pros: no new route; fewer files.
- Cons: the task and UX-SPEC 17 want a verify view (planned and actual times, minutes, the dispute reason field, auto-approval time); Today's pending item needs somewhere to go; a partner row in Plan week appears only for the current week and next week, not an earlier week's pending session.
- Rejected because: the task text names "a verify view for a manual session" and "a pending-verification item on Today"; a route also lets the camera slice's verify (screen 17) extend the same path (check-in decision 1).

### Alternative C: Derive "pending verification" from a new API list endpoint

- Summary: ask the API for sessions awaiting my verdict.
- Pros: one call, no week arithmetic, covers any week.
- Cons: no such endpoint exists; `services/` and `packages/` are not this slice's to edit.
- Rejected because: file ownership forbids it and the week responses already carry the partner's sessions after the lock (`MemberPlanResponse.sessions_visible`). Recorded as a follow-up under Potential Next Research.

### Alternative D: Put the mirrored numbers in `features/pact/rules.ts`

- Summary: add `VERIFY_TIMEOUT_HOURS`, `SESSION_MIN_MINUTES`, `DISPUTE_REASON_MAX_CHARS` to the existing rules file and its drift test.
- Pros: one file for server mirrors.
- Cons: `features/pact/rules.ts`, `rules.test.ts` and the catalogues are touched by W7c slices in parallel (streak visuals, copy completeness); a second drift test is a trivial duplicate.
- Rejected because: `features/checkin/rules.ts` with its own drift test avoids a merge conflict and keeps the slice's changes local; the same regexes apply.

## Open Decisions for the User

All are taken on the recommendation under the unattended rule; none blocks the plan.

- Where Today looks for a pending item - Options: (a) the current week only; (b) the current week and the previous week; (c) a new API list (rejected, Alternative C). Recommendation: (b). A session ended late on Sunday is pending in a week that has already rolled over, and a week with an unverified session stays `locked` and cannot close (check-in decision 10, `sessions_open`), so a current-week-only item would hide it. The previous week is one `getWeek` call; a 404 reads as "none". Costs one extra request on Today.
- Where the owner's Start lives - Options: (a) inline on the Plan week row (this slice's mount); (b) also a Today card for the next session. Recommendation: (a) now, and Today shows only the next running or due session's state as text with a link to `/plan`; a Today Start key can follow. Keeps Today's primary key rule (AC-8.3, one primary key owed) intact: Plan your week, Sign, Share, or none.
- Whether the owner's session at `/verify/<own id>` exists - Recommendation: the route renders read-only for the owner (the status, times, the dispute reason if any, and the verdict) with no Approve and no Dispute, so a shared link never errors confusingly; the API's 404/409 stay the backstop.
- Mirrored numbers shown to the user - Recommendation: `VERIFY_TIMEOUT_HOURS` (24) for the auto-approval line, `SESSION_MIN_MINUTES` (15) for an End that would count as missed (a plain line under End "Under 15 minutes counts as missed" with the number interpolated), `DISPUTE_REASON_MAX_CHARS` (200) as the field's `maxLength`. `SESSION_MAX_HOURS` (4) only if the running line shows "ends by itself at <time>". All four are proposals; each has a drift test.
- Confirm End and Dispute? - UX-SPEC 9 requires confirmation only for destructive actions (delete, leave, block, retract). End and Dispute are not on that list; Recommendation: End asks nothing extra when the minutes are at or above the minimum, and shows an inline warning, with the same key, when below it. Dispute needs the reason first, as specified.
- Week progress wording - "<verified> of <target> this week" counting only `verified` (approved or auto); a `submitted` session is shown as "waiting for the verdict" and not counted. Recommendation as stated, matching `week_close`'s tally (check-in decision 10: "their verified sessions").
- Danish copy is written natively by the implementer and needs David's read (UX-SPEC 11, DESIGN-DIRECTION assumption 7, still open); flag it in the changes log as the other slices do.

## Potential Next Research

- A list endpoint for "sessions awaiting my verdict" - Reason: Today currently needs two week reads to find them. Reference: Alternative C; `services/api` is outside this slice.
- The `streak_state` and the pact band after a week closes - Reason: `WeekResponse.streak` is served (`schema.d.ts:1152`) but the state is not; Today and the profile keep the W5 `building` placeholder. Reference: DECISIONS W5 decision 3, check-in decision 10.
- Rescue (AC-5.6) and the missed state's offer - Reason: a `missed` session shows only its reason here. Reference: check-in decision 8, UX-SPEC screen 19.
- Hermes `Intl.DateTimeFormat` `formatToParts` on a device - Reason: the Start window and elapsed minutes lean on `features/plan/week.ts`. Reference: plan-week decision 4 (David's to confirm).
- A flake check of `CameraLivePill.routes.test.tsx` under load once a third guarded route and a second query on Today exist - Reason: the suite measured ~28 s cold with a 60 s per-test limit (`:30-34`). Reference: that file's header comment (RT27).
