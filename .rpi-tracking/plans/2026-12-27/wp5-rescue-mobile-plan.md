<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp5-rescue-mobile | agent: plan:wp5-rescue-mobile -->
# Implementation Plan: wp5-rescue-mobile (screen 19, rescue on the manual path, and F-m1)

**Research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-mobile-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind`; no mobile rescue surface exists yet (research §Start Gates)
Recurrence verdict: DOWN - the class "mobile shows an action the server refuses, or a count the server does not make" goes down because the offer key reads the same rules module as the API (drift test against `settings.py`), the limit refusal has its own copy under a negative-control test, and week progress is pinned to the week-close rule (verified plus rescued) by a test

Start gates (research §Start Gates): already shipped NO, task kind new, premise N/A (the F-m1 premise is confirmed at `apps/mobile/features/checkin/verdict.ts:136-142`). Nothing blocks.

Verification commands come from the worktree's `CLAUDE.md` and `AGENTS.md` (`npm ci`, then `node scripts/check.mjs`), not the platform's. The repo's `Repeat threshold: 3` (`CLAUDE.md:85`).

Assumptions (unattended, nobody to ask; each also logged under Open Decisions):

- A1. Route is `/rescue/[session]` (the missed session's id), after `/verify/[session]` (research Open Decision 2).
- A2. The offer key is shown to the partner only; the owner of the miss sees a read-only line, because the API refuses `owner_cannot_rescue` (research Open Decision 3; DECISIONS.md W7 wp5-rescue-api decision 4).
- A3. With no `missed_at` in the contract, an offer is shown on any `missed` session (no `rescue_of`) with no rescue row and allowance left, in the current or previous week; the server's `window_closed` refusal has its own plain words (research Open Decision 1, option a).
- A4. The limit is checked both ways: pre-check from `week.rescues` and the server's `no_rescue_available`; both show "No rescues left this week." (research Open Decision 5).
- A5. Danish copy is the implementer's and awaits David's read (research Open Decision 4).
- A6. The progress copy keeps its words ("approved this week"): a session reaches `rescued` only when its rescue row was approved, so the word still holds.

## Overview

Add screen 19 as `/rescue/[session]` on the manual path (offer, claim, then the rescue row through the landed check-in and verify flow, with every UX-SPEC state), wire it into Today, Plan week and the verify path, and make week progress count verified plus rescued sessions (W7d union F-m1).

## Objectives

### User Requirements

- "screen 19, /rescue, on the manual path: a missed session shows as missed on Today and Plan week; the partner sees the rescue offer and can take it within the rescue window" — Source: STAGE-INPUT `task`
- "the rescue is then its own manual session through the landed check-in flow (start, end, submit, partner verify)" — Source: STAGE-INPUT `task`
- "states per the UX-SPEC row: offer sending, error with Retry, offered, accepted, and the conflict 'No rescues left this week.' (the API's limit refusal), plus loading and offline" — Source: STAGE-INPUT `task`; UX-SPEC.md:154
- "fix W7d union F-m1: week progress (apps/mobile/features/checkin/verdict.ts around line 138) counts verified plus rescued sessions, as main's week close now does, with a test" — Source: STAGE-INPUT `task`
- "Owner and partner roles as the API defines; the owner cannot take their own rescue if the API forbids it" — Source: STAGE-INPUT `task`
- "Typed calls in lib/api and TanStack Query; shared components and tokens; the camera-live pill stays mounted; every new route under the modal guard and the camera-live route test" — Source: STAGE-INPUT `task`
- "All strings in da and en, in their own catalogue block; the copy catalogue test must stay green (no unused key, no rendered literal)" — Source: STAGE-INPUT `task`
- "a new `W8 decisions (slice wp5-rescue-mobile, 2026-12-27)` section in docs/DECISIONS.md"; AGENTS.md updated — Source: STAGE-INPUT `task` (file ownership)
- Negative controls: "taking a rescue after the limit shows the conflict copy (fails without it); week progress ignoring a rescued session fails its test; the modal guard and the camera-live route test cover the new route" — Source: STAGE-INPUT `task` (Verification)

### Derived Objectives

- A rescue row (in `week.rescues`, never in `plan.sessions`) reaches the missed member's "waiting for your verdict" list and the verify screen shows rescue wording instead of a blank label — Derived from: research §Where the rescue row must appear; `verdict.ts:161-175`; `VerifyScreen.tsx:219`
- The rescuer can Start, End and submit the rescue row from the rescue screen and Today with the unchanged `CheckInPanel` — Derived from: research §Evidence (`CheckInPanel.tsx:46-130`, `canStart` at `verdict.ts:72-87`)
- The mirrored rule numbers (`RESCUES_PER_WEEK` 1, `RESCUE_WINDOW_HOURS` 24) cannot drift from `services/api/cotraining/settings.py:59-60` — Derived from: research §Conventions Observed (`checkin/rules.test.ts` pattern)

## Root Cause and Fix

N/A - new work. The one defect it closes, F-m1, is confirmed at `apps/mobile/features/checkin/verdict.ts:136-142` (`weekProgress` counts `status === 'verified'` only, while week close counts own verified plus own rescued, DECISIONS.md W7 wp5-rescue-api decision 8); Step 2.1 counts `rescued` too.

## Context

### Files this plan touches

All paths are relative to the worktree `C:/dev/af-wt/wp5-rescue-mobile`.

- `apps/mobile/lib/api/rescue.ts` — add: `rescueSession`, `RESCUE_CODES`, `rescueErrorKind`
- `apps/mobile/lib/api/rescue.test.ts` — add
- `apps/mobile/features/rescue/rules.ts` — add: `RESCUES_PER_WEEK`, `RESCUE_WINDOW_HOURS`
- `apps/mobile/features/rescue/rules.test.ts` — add: drift test, digit rule and banned words over the `rescue` block
- `apps/mobile/features/rescue/rescue.ts` — add: pure rules (`rescueOf`, `rescuesUsed`, `rescueOfferFor`, `myRescueRows`, `openOffersForMe`)
- `apps/mobile/features/rescue/rescue.test.ts` — add
- `apps/mobile/features/rescue/refusal.ts` — add: `rescueRefusalKey`
- `apps/mobile/features/rescue/queries.ts` — add: `useRescueSession(pactId)`
- `apps/mobile/features/rescue/queries.test.tsx` — add
- `apps/mobile/features/rescue/RescueScreen.tsx` — add: screen 19
- `apps/mobile/features/rescue/RescueScreen.test.tsx` — add
- `apps/mobile/features/rescue/RescueOffers.tsx` — add: Today's secondary offer list (the `PendingVerify` pattern)
- `apps/mobile/app/rescue/[session].tsx` — add: re-export of `RescueScreen`
- `apps/mobile/app/_layout.tsx` — modify: `<Stack.Screen name="rescue/[session]" />` in the `signedIn && hasPact` group (lines 43-48)
- `apps/mobile/features/checkin/verdict.ts` — modify: `weekProgress` (136-142), `pendingForMe` (161-175)
- `apps/mobile/features/checkin/verdict.test.ts` — modify: `weekProgress` (162-175) and `pendingForMe` cases
- `apps/mobile/features/checkin/WeekProgress.tsx` — modify: header comment only (counting rule)
- `apps/mobile/features/today/TodayScreen.tsx` — modify: `ThisWeek` (61-134) wiring
- `apps/mobile/features/today/TodayScreen.test.tsx` — modify: offer and rescue-row cases
- `apps/mobile/features/plan/SessionRow.tsx` — modify: Rescue key on the partner's open miss, read-only line on mine (near 178)
- `apps/mobile/features/plan/PlanScreen.tsx` — modify: `LockedWeek` (148-190) passes the week's rescue data and lists rescue rows
- `apps/mobile/features/plan/PlanScreen.test.tsx` — modify: Rescue key and rescue rows cases
- `apps/mobile/features/verify/VerifyScreen.tsx` — modify: rescue wording for a row with `rescue_of` (line 219)
- `apps/mobile/features/verify/PendingVerify.tsx` — modify: rescue wording for a row with `rescue_of` (line 32)
- `apps/mobile/features/verify/VerifyScreen.test.tsx` — modify: rescue-row case
- `apps/mobile/lib/i18n/en.ts`, `apps/mobile/lib/i18n/da.ts` — modify: new `rescue` block
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify: route list (expected array, ~175-190), `findByTestId('rescue')` step for `/rescue/synthetic-1`, `lib/api/rescue` mock
- `apps/mobile/features/pact/routes.test.tsx` — modify: route map entry, no-pact and with-pact guard cases for `/rescue/<id>`, `lib/api/rescue` mock
- `apps/mobile/AGENTS.md` — modify: Layout (features/rescue, the route) and Conventions (rescue rules module)
- `docs/DECISIONS.md` — modify: new section `W8 decisions (slice wp5-rescue-mobile, 2026-12-27)` at the end
- `.rpi-tracking/changes/2026-12-27/wp5-rescue-mobile-changes.md` — add (the implement phase's log)
- Read-only references: `packages/contracts/src/schema.d.ts` (641-657, 1043-1117, 1175-1176, 2900-2950), `services/api/cotraining/app/checkin/rescue.py`, `services/api/cotraining/settings.py:59-60`, `apps/mobile/lib/api/checkin.ts`, `apps/mobile/features/checkin/queries.ts`, `features/checkin/CheckInPanel.tsx`, `features/checkin/refusal.ts`, `features/checkin/rules.test.ts`, `lib/testing/fixtures.ts`, `lib/i18n/catalogues.test.ts`, `components/modal-guard.test.ts`, the platform record `delivery/cotraining/design/UX-SPEC.md` (73-82, 108, 154) and `delivery/cotraining/SPEC.md:180-181`

### Standards to follow

- `CLAUDE.md`, `AGENTS.md` (repo) — verification is `node scripts/check.mjs` after `npm ci`; D6 bounds (synthetic only, no secrets, ids or keys, no cloud, no git remote, no camera, push, media or realtime code, no eas command)
- `apps/mobile/AGENTS.md` — route files only re-export screens; no `Modal` import or modal `presentation`; the camera-live pill is mounted only in the root layout and `LiveAwareModal`; bearer calls through `useSession` `authed`; the UI offers only what the server accepts and shows each 409 code in its own words; numbers in copy come from a rules module by interpolation
- `services/api/AGENTS.md` and `docs/DECISIONS.md` W7 sections (wp5-rescue-api, wp5-manual-checkin-mobile, wp8-copy-catalogue) — the API's rescue contract and the copy rules (read only)
- UX-SPEC 5 states (skeleton, error with Retry, offline by `kind === 'network'`, not found with a key to Today, stale over cache) and UX-SPEC 11 banned words — as in `VerifyScreen.tsx` header comment
- Today keeps one primary key (AC-8.3): every new key there is `secondary`

### External dependencies

- `@tanstack/react-query`, `expo-router`, `react-i18next`, `@cotraining/contracts` — the versions already in `apps/mobile/package.json`; nothing added

## Adjacent Code

- `apps/mobile/lib/api/checkin.ts:72-90` (`CHECKIN_CODES`, `checkinErrorKind`) — the check-in code list; it does not change: the rescue codes live in their own list in `lib/api/rescue.ts`, so `checkin.refusal.*` keys (and the catalogue test's used-key check) stay as they are.
- `apps/mobile/features/checkin/queries.ts:34-48` (`useCommand`) — not exported; `useRescueSession` repeats its shape (write answer, invalidate `['plan', pactId]` and the session key) in `features/rescue/queries.ts` rather than editing the check-in file. It also writes the answer into `sessionKey(answer.id)`, the new rescue row.
- `apps/mobile/features/checkin/verdict.ts:44-66` (`verdictOf`) and `VerdictLine.tsx` — already map `rescued`; unchanged.
- `apps/mobile/features/checkin/CheckInPanel.tsx` — mounted on a rescue row unchanged (`canStart`/`canEnd` only read the session and `myId`).
- `apps/mobile/features/checkin/verdict.ts:98-103` (`canVerify`) — already lets the missed member approve the partner's submitted rescue row; unchanged.
- `apps/mobile/features/pact/rules.ts` — not touched (parallel slices edit it; W7 check-in-mobile decision 6).
- `apps/mobile/components/modal-guard.test.ts` — scans every source file; covers the new files without an edit.

## Simplest Version Considered

The smallest change: one `rescueSession` call, a Rescue key on the partner's missed row in Plan week that fires it, and `weekProgress` counting `rescued`. It would not meet the task: there would be no screen 19 with its states, the rescuer would have no place to start the rescue row (it is not in `plan.sessions`), and the missed member could never verify it (it would not reach `pendingForMe`), so the original would never flip to `rescued`. This plan adds the screen with its states, the rescue-row wiring in Today, Plan week and the verify path, and the rules module with its drift test; nothing beyond what the task's flow needs (no deadline countdown, no list endpoint, no push).

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install and record the baseline at the worktree root `C:/dev/af-wt/wp5-rescue-mobile`
  - Why: repo `CLAUDE.md:37-38`
  - Success: `npm ci` exits 0; `node scripts/check.mjs` exit code and any failure recorded in the changes log before any edit (a `tests/db` failure with `setting the password of role ct_owner failed (SQLSTATE XX000)` is the concurrent slice: wait, rerun, record it)
  - Validation: `npm ci && node scripts/check.mjs`

### [ ] Phase 1: API call and pure rules

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `apps/mobile/lib/api/rescue.ts`: `rescueSession(baseUrl, bearer, sessionId, fetchImpl?)` posting with no body to `/v1/sessions/{encodeURIComponent(id)}/rescue` via `requestJson`, read by `asSession`; `RESCUE_CODES = ['owner_cannot_rescue','not_rescuable','already_rescued','no_rescue_available','window_closed','pact_not_active'] as const`; `rescueErrorKind(err)` in the `checkinErrorKind` shape (network, unavailable, shape, not-found, a known 409 code, else `conflict`, else `other`). Header comment cites `schema.d.ts:2900-2950` and `rescue.py:60-96`.
  - Why: research §Selected Approach (implementation impact, first bullet); user requirement "Typed calls in lib/api"
  - Success: the type of the answer is `PlannedSession`; no hand-written contract type
  - Validation: Step 1.2
- [ ] Step 1.2: Add `apps/mobile/lib/api/rescue.test.ts` in the `checkin.test.ts` pattern: method, path and bearer of the POST; the answer read by the shape guard; each of the six codes mapped by name; an unknown 409 code is `conflict`; 404 is `not-found`; a network failure is `network`
  - Why: research §Conventions Observed (typed call, own error-kind function)
  - Success: test passes
  - Validation: `npm --workspace apps/mobile test -- lib/api/rescue` (or the mobile test command `apps/mobile/AGENTS.md:55` names)
- [ ] Step 1.3: Add `apps/mobile/features/rescue/rules.ts` (`RESCUES_PER_WEEK = 1`, `RESCUE_WINDOW_HOURS = 24`, comment citing `settings.py:59-60`) and `rules.test.ts`: the drift test reading `services/api/cotraining/settings.py` with CRLF folded (the `features/checkin/rules.test.ts:25-61` pattern), the digit rule over the `rescue` block in da and en, and the UX-SPEC 11 banned words over the `rescue` block
  - Why: research §Evidence (`rules.test.ts:25-61`, `settings.py:59-60`); derived objective "rule numbers cannot drift"
  - Success: test passes; changing either constant fails it
  - Validation: mobile test command, `features/rescue/rules`
- [ ] Step 1.4: Add `apps/mobile/features/rescue/rescue.ts`, pure, taking `myId` and the week as arguments:
  - `rescueOf(week, missedId)`: the row in `week.rescues ?? []` with `rescue_of === missedId`
  - `rescuesUsed(week, rescuerId)`: count of rows in `week.rescues ?? []` (the pact week's allowance, DECISIONS.md W7 rescue-api decision 3; the claim consumes it whatever the row becomes)
  - `rescueOfferFor(session, week, myId)` returning one of `'not-rescuable' | 'own' | 'offered' | 'no-rescues-left' | 'accepted'`: `not-rescuable` when status is not `missed` or `rescue_of` is set; `accepted` when `rescueOf` finds a row; `no-rescues-left` when `rescuesUsed >= RESCUES_PER_WEEK`; `own` when `session.user_id === myId`; else `offered`. A `rescued` original reads `accepted` when its row is in the week, else `not-rescuable`.
  - `myRescueRows(weeks, myId)`: my rows in `week.rescues` across the given weeks (for Start, running, End)
  - `openOffersForMe(weeks, myId)`: partner sessions across the given weeks whose `rescueOfferFor` is `offered`, oldest slot first, each once
  - Why: research §Design of the states; assumptions A2, A3, A4
  - Success: Step 1.5 passes
  - Validation: Step 1.5
- [ ] Step 1.5: Add `apps/mobile/features/rescue/rescue.test.ts` with `lib/testing/fixtures.ts` (`USER_A`, `USER_B`, `session()`, `memberPlan()`, `week()`), one case per outcome of `rescueOfferFor` (including a week with no `rescues` field), `myRescueRows`, `openOffersForMe` (current plus previous week, dedup, own misses excluded, used allowance excluded)
  - Why: research §Conventions Observed (pure rules tested with fixed data)
  - Success: test passes
  - Validation: mobile test command, `features/rescue/rescue`
- [ ] Step 1.6: Add `apps/mobile/features/rescue/refusal.ts`: `rescueRefusalKey(kind)` returning `rescue.refusal.<code>` for each of `RESCUE_CODES`, `rescue.refusal.offline` for `network`, `rescue.refusal.other` for everything else (the `features/checkin/refusal.ts` pattern, typed as a template literal so each key counts as used)
  - Why: research §Design of the states (error with Retry, conflict); AGENTS.md "each 409 code in its own words"
  - Success: typecheck passes; covered by Step 3.3
  - Validation: mobile typecheck (via `node scripts/check.mjs`)

### [ ] Phase 2: F-m1 and the rescue row in the check-in rules

<!-- parallelizable: false -->

- [ ] Step 2.1: In `apps/mobile/features/checkin/verdict.ts:135-142`, make `weekProgress` count `s.status === 'verified' || s.status === 'rescued'` in `verified`; update its doc comment and the header comment of `features/checkin/WeekProgress.tsx` (verified plus rescued, as week close, DECISIONS.md W7 rescue-api decision 8). Field names stay.
  - Why: user requirement F-m1; research §Where the rescue row must appear (Progress)
  - Success: Step 2.2 passes
  - Validation: Step 2.2
- [ ] Step 2.2: In `apps/mobile/features/checkin/verdict.test.ts` `describe('weekProgress')` (162-175) add: a plan with one `verified`, one `rescued`, one `submitted` gives `{ verified: 2, waiting: 1 }`; a case where a rescue row sits only in `week.rescues` leaves the member's count unchanged (no double count, since `plan.sessions` never holds it)
  - Why: user requirement "with a test"; negative control "week progress ignoring a rescued session fails its test"
  - Success: passes with Step 2.1; reverting Step 2.1 makes the `rescued` case fail (negative control, run once and record in the changes log, restore with `git -C C:/dev/af-wt/wp5-rescue-mobile checkout -- apps/mobile/features/checkin/verdict.ts` only if the file had no other edit, otherwise revert the one line by hand)
  - Validation: mobile test command, `features/checkin/verdict`
- [ ] Step 2.3: In `verdict.ts:161-175` make `pendingForMe` also iterate `w?.rescues ?? []` for rows whose `user_id !== myId`, through the same `canVerify` and the same id map; add a `verdict.test.ts` case: a partner's submitted rescue row in `week.rescues` is listed, my own is not
  - Why: research §Evidence (`verdict.ts:161-175` never reads `week.rescues`); user requirement "partner verify"
  - Success: test passes
  - Validation: mobile test command, `features/checkin/verdict`

### [ ] Phase 3: Query hook and screen 19

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/features/rescue/queries.ts`: `useRescueSession(pactId)`, a `useMutation` through `useSession` `authed` calling `rescueSession(apiBaseUrl(), bearer, sessionId)`; on success write the answer into `sessionKey(answer.id)` (imported from `features/checkin/queries.ts`); on settled invalidate `pactPlanKey(pactId)` and `sessionKey(v.sessionId)`, not awaited. Add `queries.test.tsx` in the `features/checkin/queries.test.tsx` pattern (answer cached under the rescue id; both keys invalidated on success and on a refusal)
  - Why: research §Conventions Observed (command then invalidate); user requirement "TanStack Query"
  - Success: test passes
  - Validation: mobile test command, `features/rescue/queries`
- [ ] Step 3.2: Add `apps/mobile/features/rescue/RescueScreen.tsx` (default export, root `ScrollView` `testID="rescue"` once the session is read) reading the route param `session`, `useSessionById`, the current pact (as `VerifyScreen` does) and `useWeek(pactId, session.week_start)`. States, each with its own `testID` and copy from the `rescue` block, shared components only (`ActionButton`, `Skeleton`, `VerdictLine`, `CheckInPanel`, `ui` styles from `features/auth/ui`), no `Modal`:
  - loading (`rescue-loading`, `Skeleton`); offline (`rescue-offline`, `kind === 'network'` on the read, Retry); not found (`rescue-not-found`, key to Today); other read error with Retry
  - not open to rescue (`rescue-not-open`: plain line plus `VerdictLine`), rendered from the session alone without waiting for the week (so the camera-live route test's mocked submitted session renders under `testID="rescue"`)
  - offered, partner (`rescue-take`: primary Take rescue key, line "within `{{hours}}` hours of the miss" from `RESCUE_WINDOW_HOURS`); sending (key `busy`, `rescue-sending` live region)
  - offered, owner (`rescue-own`: "`{{name}}` can rescue this", no key)
  - error with Retry (`rescue-error`: "Couldn't send the offer." plus a Retry key that sends the claim again) for `network`, `unavailable`, `other`, `conflict`, `shape`
  - conflict limit (`rescue-no-left`: "No rescues left this week.") from the pre-check or from the server's `no_rescue_available`
  - other refusals (`rescue-refused`: `window_closed`, `already_rescued`, `not_rescuable`, `owner_cannot_rescue`, `pact_not_active` each in its words via `rescueRefusalKey`)
  - accepted (`rescue-accepted`: "`{{name}}` is rescuing it" / "You are rescuing it"); for the rescuer, `CheckInPanel` on the rescue row (by `rescueOf`, or the mutation's answer before the refetch); for the owner, `VerdictLine` of the rescue row and a secondary key to `/verify/<rescue id>` while `canVerify` holds
  - stale over cached data (`rescue-stale`, last updated time and Retry)
  - Why: user requirement (screen 19 and its states); research §Design of the states; UX-SPEC.md:154
  - Success: Step 3.3 passes
  - Validation: Step 3.3
- [ ] Step 3.3: Add `apps/mobile/features/rescue/RescueScreen.test.tsx` (mocked `lib/api/checkin`, `lib/api/planning`, `lib/api/rescue`; synthetic fixtures): loading; offline with Retry; not found; not open; owner sees the read-only line and no Take key; partner taps Take and sees sending then accepted with the Start key of the rescue row; claim failing with `network` shows the error copy and Retry sends again; **server `no_rescue_available` shows `en.rescue.noneLeft` / `da.rescue.noneLeft`** (negative control: remove the `no_rescue_available` branch once and see it fail, record in the changes log); pre-check with a used allowance shows the same copy and no Take key; `window_closed` shows its words; owner of the miss sees a Verify key to the submitted rescue row
  - Why: negative control "taking a rescue after the limit shows the conflict copy (fails without it)"; user requirement (states)
  - Success: test passes in da and en
  - Validation: mobile test command, `features/rescue/RescueScreen`
- [ ] Step 3.4: Add `apps/mobile/app/rescue/[session].tsx` re-exporting `../../features/rescue/RescueScreen` with the one-line comment in the `app/verify/[session].tsx` pattern; add `<Stack.Screen name="rescue/[session]" />` after `verify/[session]` in the `signedIn && hasPact` group of `apps/mobile/app/_layout.tsx:43-48`
  - Why: assumption A1; user requirement "every new route under the modal guard"; research §Evidence (`_layout.tsx:43-48`)
  - Success: typecheck passes; Phase 5 route tests pass
  - Validation: Phase 5

### [ ] Phase 4: Wiring into Today, Plan week and Verify

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `apps/mobile/features/rescue/RescueOffers.tsx` (the `PendingVerify` pattern, secondary keys only): a list of `openOffersForMe([current, previous], myId)` with "`{{name}}` missed `{{time}}`" and a secondary "Rescue" key to `/rescue/<id>`; renders nothing when empty
  - Why: user requirement "the partner sees the rescue offer"; research §Where the rescue row must appear; AC-8.3 one primary key
  - Success: covered by Step 4.2's test
  - Validation: Step 4.2
- [ ] Step 4.2: In `apps/mobile/features/today/TodayScreen.tsx` `ThisWeek` (61-134): mount `RescueOffers` beside `PendingVerify` (line 125); for each of `myRescueRows([current.data, previous.data], myId)` not yet terminal, mount `CheckInPanel` secondary under a "Your rescue" line (`today-rescue-<id>`), as the previous week's live session is mounted at 112-122; the missed member's verify of a rescue row comes from Step 2.3 with no Today edit. Extend `features/today/TodayScreen.test.tsx` with: an offer listed for the partner, none for the owner, my rescue row's Start key shown, a missed session still reads missed
  - Why: user requirements (offer on Today, rescue through the check-in flow, missed shows as missed); research §Evidence (`TodayScreen.tsx` ThisWeek)
  - Success: Today tests pass; Today still has one primary key (an existing assertion, or add one)
  - Validation: mobile test command, `features/today`
- [ ] Step 4.3: In `apps/mobile/features/plan/SessionRow.tsx` take a new optional prop `rescue?: RescueOffer` (the `rescueOfferFor` result, computed by the caller): on the partner's row with `offered` a secondary "Rescue" key (`row-rescue-<id>`) to `/rescue/<id>`; on my own row with `own` the read-only line; `accepted` shows "Being rescued". In `apps/mobile/features/plan/PlanScreen.tsx` `LockedWeek` (148-190) pass `rescueOfferFor(session, week, myId)` to each row and list `week.rescues` rows under a small "Rescues" block (rescuer's row mounts `CheckInEntry` as own rows do; the partner's submitted rescue row gets the Verify key through `canVerify`). Extend `features/plan/PlanScreen.test.tsx` accordingly
  - Why: user requirement (Plan week); research §Where the rescue row must appear (Plan week)
  - Success: Plan week tests pass
  - Validation: mobile test command, `features/plan`
- [ ] Step 4.4: In `apps/mobile/features/verify/VerifyScreen.tsx:219` show `t('rescue.verifyBody')` ("A rescue of a missed session") when `session.rescue_of` is set, else the label; in `features/verify/PendingVerify.tsx:32` use `rescue.pending` for a rescue row. Add a `VerifyScreen.test.tsx` case for a rescue row (wording shown, Approve present)
  - Why: research §Evidence (`VerifyScreen.tsx:~219-224`, blank label forbidden by UX-SPEC 5)
  - Success: test passes
  - Validation: mobile test command, `features/verify`

### [ ] Phase 5: Copy, route coverage and docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Add a `rescue` block to `apps/mobile/lib/i18n/en.ts` and `da.ts` (same keys, same placeholders, no digit outside a placeholder, no banned word): title, loading, offline, notFound, backToday, notOpen, take, sending, window (`{{hours}}`), own (`{{name}}`), accepted (`{{name}}`), acceptedMine, yourRescue, beingRescued, rescuesHeading, offer (`{{name}}`, `{{time}}`), pending (`{{name}}`, `{{time}}`), verifyBody, openVerify, error ("Couldn't send the offer." / Danish), noneLeft ("No rescues left this week." / "Ingen redninger tilbage denne uge."), and `refusal.{owner_cannot_rescue, not_rescuable, already_rescued, no_rescue_available, window_closed, pact_not_active, offline, other}`. Every key is used by a string literal, template head or typed map in code; drop any that is not
  - Why: user requirement "All strings in da and en, in their own catalogue block"; research §Evidence (`catalogues.test.ts:1-120`)
  - Success: `lib/i18n/catalogues.test.ts` and `features/rescue/rules.test.ts` pass
  - Validation: mobile test command, `lib/i18n` and `features/rescue/rules`
- [ ] Step 5.2: In `apps/mobile/components/CameraLivePill.routes.test.tsx`: add `'/rescue/synthetic-1'` to the expected route list (~175-190, and the test name "W8"); add `if (route === '/rescue/synthetic-1') expect(await screen.findByTestId('rescue')).toBeTruthy();` beside the verify line; add a `jest.mock('../lib/api/rescue', …)` with `rescueSession: jest.fn()`. The existing `getSession` mock (a submitted partner session) renders the not-open state
  - Why: user requirement "the camera-live route test cover the new route"; research §Evidence (`CameraLivePill.routes.test.tsx:121-155, 175-240`)
  - Success: the new route passes every pill case in da and en; removing the route file drops it from the enumeration and the expected-list assertion fails
  - Validation: mobile test command, `components/CameraLivePill.routes`
- [ ] Step 5.3: In `apps/mobile/features/pact/routes.test.tsx`: import `app/rescue/[session]`, add `'rescue/[session]'` to the route map (~94), a no-pact case (`/rescue/synthetic-1` lands on the invite path, never `rescue.title`) and a with-pact case (renders `testID="rescue"`), and mock `lib/api/rescue`
  - Why: user requirement "every new route under the modal guard"; research §Evidence (`_layout.tsx:43-48`, `routes.test.tsx:200-258`)
  - Success: both cases pass; moving the route out of the `hasPact` group fails the no-pact case
  - Validation: mobile test command, `features/pact/routes`
- [ ] Step 5.4: Confirm `apps/mobile/components/modal-guard.test.ts` covers the new files unchanged (it scans every source file): no `Modal` import, no modal `presentation`
  - Why: user requirement "under the modal guard"; research §Evidence (modal-guard)
  - Success: modal-guard test passes with no edit to it
  - Validation: mobile test command, `components/modal-guard`
- [ ] Step 5.5: Update `apps/mobile/AGENTS.md`: Layout gains `features/rescue/` and `app/rescue/[session].tsx`; Conventions gains "rescue numbers from `features/rescue/rules.ts`, drift-tested against `settings.py`" and "a rescue row lives in `week.rescues`, never in `plan.sessions`"
  - Why: user requirement (AGENTS.md); CLAUDE.md non-negotiable 7 (docs ship with the code)
  - Success: the file names the new paths
  - Validation: (manual verification)
- [ ] Step 5.6: Append `## W8 decisions (slice wp5-rescue-mobile, 2026-12-27)` to `docs/DECISIONS.md`, numbered from 1: route `/rescue/[session]` (A1); offer to the partner only, owner read-only (A2); no `missed_at`, server refuses `window_closed` (A3, follow-up API slice); limit pre-check plus server refusal (A4); rescue rows shown from `week.rescues` on Today, Plan week and the verify path; F-m1: week progress counts verified plus rescued, amending W7 check-in-mobile decision 8; the rescue rules module and its drift test; Danish copy awaits David's read (A5)
  - Why: user requirement (DECISIONS section); research §Conventions Observed
  - Success: the section exists with the exact heading text
  - Validation: `grep -n "W8 decisions (slice wp5-rescue-mobile, 2026-12-27)" docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation at `C:/dev/af-wt/wp5-rescue-mobile` with the slice staged (`git -C C:/dev/af-wt/wp5-rescue-mobile add -A apps/mobile docs/DECISIONS.md`; staging only, never commit)
  - Commands: `node scripts/check.mjs` (secret scan, ruff, mypy, pytest, contracts, mobile lint, typecheck and test); exit 0 required. On the `ct_owner ... SQLSTATE XX000` pytest failure, wait a few minutes, rerun, record it in the changes log
- [ ] Step 6.2: Confirm the three negative controls were run and recorded (Steps 2.2, 3.3, 5.2/5.3) and that `git -C C:/dev/af-wt/wp5-rescue-mobile diff --stat main` lists no path under `services/`, `packages/`, `infra/` or `apps/web`
- [ ] Step 6.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 6.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check passes with the slice staged — Command: `node scripts/check.mjs` (worktree root) — Traces to: STAGE-INPUT Verification
- Limit refusal shows "No rescues left this week." (da and en), and fails without the branch — Command: mobile test `features/rescue/RescueScreen` — Traces to: user requirement (conflict state); negative control 1
- Week progress counts rescued sessions, and fails when it ignores them — Command: mobile test `features/checkin/verdict` — Traces to: F-m1; negative control 2
- `/rescue/synthetic-1` is enumerated, keeps the pill mounted and renders `testID="rescue"`; the route is guarded by `hasPact`; no modal — Command: mobile tests `components/CameraLivePill.routes`, `features/pact/routes`, `components/modal-guard` — Traces to: user requirement (route coverage); negative control 3
- Rules cannot drift from the API settings — Command: mobile test `features/rescue/rules` — Traces to: derived objective
- Catalogue complete, no unused key, no rendered literal — Command: mobile test `lib/i18n/catalogues` — Traces to: user requirement (copy)
- No file outside the owned paths changed — Command: `git -C C:/dev/af-wt/wp5-rescue-mobile diff --stat main -- services packages infra apps/web` prints nothing — Traces to: STAGE-INPUT file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The Danish copy of the `rescue` block reads naturally — How to verify: David reads `apps/mobile/lib/i18n/da.ts` `rescue` block — Traces to: A5
- The flow end to end on a device or simulator (miss, offer, take, start, end, partner approve, original reads Rescued, progress counts it) — How to verify: run the app against the local compose API with synthetic users (no cloud, no eas) — Traces to: user requirements (manual path)

## Testing

Characterisation first: Step 0.1 records the baseline `node scripts/check.mjs` on `dabbfb1`; the existing `verdict.test.ts` `weekProgress` case (verified 2, waiting 1) and the Today, Plan week, Verify and route tests stay green as the preserved behaviour, and `pendingForMe`'s existing cases pin that `plan.sessions` behaviour is unchanged by Step 2.3. New unit tests cover the API call (`rescue.test.ts`), the pure rules (`rescue.test.ts`, `rules.test.ts`), the mutation (`queries.test.tsx`), the screen states (`RescueScreen.test.tsx`), and the wiring (Today, Plan week, Verify test files). Route coverage is the camera-live route test and the pact routes test; the modal guard runs over every file unchanged. All fixtures are synthetic (`lib/testing/fixtures.ts`).

Negative controls, each run once and recorded in the changes log with the failing output: (1) remove the `no_rescue_available` branch of the screen, `RescueScreen.test.tsx` fails on the missing `noneLeft` copy; (2) revert `weekProgress` to `verified` only, the `rescued` case fails; (3) move `rescue/[session]` out of the `hasPact` group, the no-pact case fails, and the camera-live route test's expected list fails without the route file.

Why it was not caught: N/A - new work; F-m1 was caught by the W7d union review because no test held a `rescued` session in `weekProgress`

## Falsifiable Verification

- The partner can take an open rescue and then start it as their own manual session. Fails when: `RescueScreen.test.tsx` "partner takes the rescue" does not find the rescue row's Start key after the claim resolves
- The owner of the miss never gets a Take key. Fails when: the owner case finds `rescue-take`
- The limit refusal reads "No rescues left this week.". Fails when: the `no_rescue_available` case does not find `en.rescue.noneLeft` (or `da.rescue.noneLeft`) on screen
- A failed claim offers Retry that sends again. Fails when: the `network` case shows no `rescue-error` or the mocked `rescueSession` is not called a second time after Retry
- Week progress counts verified plus rescued. Fails when: `weekProgress` of a plan with one verified, one rescued and one submitted session is not `{ verified: 2, waiting: 1 }`
- A partner's submitted rescue row reaches my verify list. Fails when: `pendingForMe` of a week whose `rescues` holds it returns an empty list
- The new route keeps the camera-live pill and sits behind the pact guard. Fails when: a `/rescue/synthetic-1` pill case fails, or the no-pact case reaches `rescue.title`
- The slice stays in its file ownership. Fails when: `git diff --stat main -- services packages infra apps/web` prints any line

## Bug Class and Guard

N/A - new work (task kind new); the F-m1 fix ships with its own test (Step 2.2) as the slice's requirement, not as a recurring-class guard.

## Risks

- A stale week cache shows an offer after the allowance was used by another claim — Mitigation: pre-check from the week, plus the server's `no_rescue_available` path with the same copy (A4)
- No `missed_at`: an expired offer still shows a Take key — Mitigation: the server refuses `window_closed` with plain words; window length in copy; API follow-up recorded (A3)
- A rescue claimed near the day end cannot reach the minimum and goes missed — Mitigation: accepted by the API (DECISIONS.md:566); out of scope here
- The camera-live route test mock (`getSession` submitted) and a screen that waits for the week would hang on a skeleton — Mitigation: the not-open state renders from the session alone (Step 3.2)
- Catalogue test rejects a key reached only through a computed string — Mitigation: `rescueRefusalKey` typed as a template literal over `RESCUE_CODES`, the `checkinRefusalKey` pattern that already passes
- Concurrent slice's pytest db run collides on `ct_owner` — Mitigation: wait and rerun, record (STAGE-INPUT note)
- Today grows a second primary key — Mitigation: every new Today key is `secondary`; Today test asserts one primary

## Open Decisions (resolve before implementing)

Each is taken as its recommendation for this unattended run (Assumptions A1-A6) and recorded in the W8 decisions section; David may overturn any at the plan gate.

- Route shape — Recommended: `/rescue/[session]` (A1), after `/verify/[session]`; covered by the route test without editing its enumeration. Impact if deferred: none; a bare `/rescue` would need a state source and a route-test change.
- Who sees the offer key — Recommended: partner only, owner read-only (A2), as the API (`owner_cannot_rescue`, W7 rescue-api decision 4, which David is still to confirm against SPEC AC-5.5 "both"). Impact if deferred: if David wants both, the API changes first; the UI follows.
- Miss time not in the contract — Recommended: offer on any open miss and let the server refuse `window_closed` (A3); a follow-up API slice adds `missed_at`. Impact if deferred: no countdown and an expired offer is shown until tapped.
- Limit check — Recommended: pre-check plus server refusal (A4). Impact if deferred: none.
- Danish copy — Recommended: ship, awaiting David's read (A5). Impact if deferred: copy may be revised in a later slice.
- Progress wording — Recommended: keep "approved this week" (A6), since a session is rescued only after its rescue row is approved. Impact if deferred: none.

## Out of Scope

- `missed_at` or a rescue deadline on `SessionResponse` — Reason: an API change; this slice may not edit `services/` or `packages/`
- Push for the rescue offer, realtime, camera, media — Reason: D6 bounds; WP7
- A list endpoint for offers or verdicts — Reason: API work; the week reads already carry the data
- Streak state in the pact band — Reason: WP6, another slice
- `apps/web`, `infra/` — Reason: file ownership
- Any eas command, cloud call, git remote, commit or push — Reason: D6 and A10; the main session owns commits
