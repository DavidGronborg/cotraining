<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp5-rescue-mobile | agent: research:wp5-rescue-mobile -->
# Research: wp5-rescue-mobile (screen 19, /rescue, manual path)

**Commit:** dabbfb1f0f5f58219079966e968cd4cbb10c8949
**Branch:** run/wp5-rescue-mobile
**Repo:** cotraining (worktree C:/dev/af-wt/wp5-rescue-mobile; CLAUDE.md and AGENTS.md read there, the build commands are the repo's own: `node scripts/check.mjs`)
**Date:** 2026-12-27

CoTraining BUILD wave W8a (decisions cotraining-D6, cotraining-D8). The rescue API (ec209be) and the manual check-in mobile loop (36e7027) have landed. This slice builds the mobile half of the rescue: a missed session shows as missed, the partner sees the offer and takes it inside the window, the rescue then runs as the partner's own manual session through the landed check-in flow, and the missed member verifies it. It also closes W7d union finding F-m1: week progress must count verified plus rescued. Nothing here is implemented; every citation is at the commit above. No `npm ci` or check run was needed for research; the plan phase installs first.

## Scope and Success Criteria

- Scope in: `apps/mobile` (`features/rescue/`, `lib/api` rescue call, a route under `app/`, wiring in Today, Plan week and check-in, i18n catalogues, `AGENTS.md`), tests, and a new `W8 decisions (slice wp5-rescue-mobile, 2026-12-27)` section in `docs/DECISIONS.md`.
- Scope out: `services/`, `packages/`, `infra/`, `apps/web`; camera, push, media, realtime, any eas command (D6); a new API field (see Open Decisions 1).
- Assumptions (nobody to ask, taken on the evidence):
  - "Offer sending / offered / accepted" of the UX-SPEC row map onto the manual path as: sending = the claim in flight, offered = a missed session with no rescue row yet, accepted = a rescue row exists (the partner's claim is the acceptance; the API has no separate offer record).
  - The route is `/rescue/[session]` (the missed session's id), not a bare `/rescue`, because the screen needs to know which miss it is for (Open Decisions 2).
  - Danish copy is written by the implementer and awaits David's read, as W7 check-in-mobile decision 10 did.
- Success criteria for this research:
  - the planner can begin without re-investigating the API contract, the data the app already holds, or the places to wire;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp5-rescue-mobile --repo C:/dev/af-wt/wp5-rescue-mobile` with terms `rescue-mobile`, `features/rescue`, `rescue/[session]`, `rescueSession` (run from the platform) exited 1 with 20 hits. Dispositions: every hit is `rescueSession` in the rescue API slice (ec209be `wp5-rescue-api-r2` and the `wp5-rescue-api` research, plan and changes files, seen again in the worktrees `w7g-union`, `w8a-union`, `wp6-projections-stats-api-r3`) or in the W7d union review of wp5-manual-checkin-mobile that mentions it: related (the landed API this slice calls), not the same change. No hit for `features/rescue` or a rescue route; `git worktree list` shows no other worktree on this slice; `apps/mobile/app` has no rescue route (listing above).
- Task kind: new - STAGE-INPUT `taskKind`; no mobile rescue surface exists (grep of `apps/mobile` for "rescue" finds only the streak visuals, the `rescued` state line and the verdict test).
- Premise: N/A - new work. The one premise the task states about today's behaviour, that week progress ignores rescued sessions, is confirmed anyway: `apps/mobile/features/checkin/verdict.ts:136-142` counts `status === 'verified'` only, and the W7d union review records it as F-m1 (`.rpi-tracking/reviews/2026-12-27/wf-wave-wp5-manual-checkin-mobile-union-review.md:56-58`).

## Research Questions

1. What does the landed rescue API give the app (route, answer, refusals, week data), and what does it not give?
2. Who may take a rescue, and where does the data to offer it already come from?
3. Where does each state of the UX-SPEC row come from?
4. How does the rescue run as a session through the landed check-in flow (start, end, submit, verify) on the screens that exist?
5. How is a new route guarded and covered (modal guard, camera-live route test)?
6. What must change for week progress (F-m1)?
7. What are the catalogue and copy-test constraints?

## Selected Approach

**A thin rescue slice on the landed patterns: one typed call, one query hook, a pure rules module, one route `/rescue/[session]` under the `hasPact` guard, small wiring into Today, Plan week, the verify path and week progress, with the screen states derived from week data the app already reads.**

**Rationale:** The API already returns everything except the miss time: the missed member's session (status `missed`), the week's `rescues` list with `rescue_of` (`packages/contracts/src/schema.d.ts:1076-1078, 1175-1176`), and the answer to the claim is the new rescue session (`schema.d.ts:2900-2950`; `services/api/cotraining/http/checkin.py:132-145`). The rescue row then runs through the unchanged start, end, approve and dispute routes (`services/api/cotraining/app/checkin/rescue.py:1-14`; DECISIONS.md:561), which the app's panel, verify screen and queries already call by session id (`features/checkin/CheckInPanel.tsx`, `lib/api/checkin.ts:20-38`). So the new code is the claim, the offer logic and the places the rescue row must be shown, not a new session flow.

**Pattern reference:** the whole W7 check-in mobile slice: `lib/api/checkin.ts` (typed call, `checkinErrorKind` over its own code list), `features/checkin/queries.ts:34-48` (`useCommand`: write the answer into the session key, invalidate `['plan', pactId]`), `features/checkin/refusal.ts`, `features/checkin/rules.ts` with `rules.test.ts` (drift test against `settings.py`), `app/verify/[session].tsx` (a route that only re-exports a screen under `hasPact`, `app/_layout.tsx:43-48`).

**Implementation impact (preview, not a plan):**

- `lib/api/checkin.ts` (or a new `lib/api/rescue.ts`): `rescueSession(baseUrl, bearer, sessionId)` posting to `/v1/sessions/{id}/rescue`, read by `asSession`; add the four rescue codes to the code list: `owner_cannot_rescue`, `not_rescuable`, `already_rescued`, `no_rescue_available`, plus the machine's `window_closed` that the list already has (`services/api/cotraining/app/checkin/model.py:22-24`, `domain/state_machine.py:41`). Tests beside it (`checkin.test.ts` pattern).
- `features/rescue/`: `rules.ts` (`RESCUES_PER_WEEK` 1 and `RESCUE_WINDOW_HOURS` 24, mirrored from `settings.py:59-60`, with a drift test in the `checkin/rules.test.ts` pattern), `rescue.ts` (pure: `rescueOf(week, missedId)`, `canRescue(session, myId)`, `rescuesUsed(week)`, `rescuableForMe(weeks, myId)`, `rescueState(...)`), `queries.ts` (`useRescueSession(pactId)`), `refusal.ts`, `RescueScreen.tsx` and its test, and an offer item for Today (`PendingRescue`, the `PendingVerify` pattern).
- `app/rescue/[session].tsx` re-exporting the screen; `app/_layout.tsx` adds `<Stack.Screen name="rescue/[session]" />` to the `signedIn && hasPact` group.
- `features/checkin/verdict.ts`: `weekProgress` counts verified plus rescued; `pendingForMe` also reads `week.rescues`; a helper for my own live or startable rescue row. `features/checkin/WeekProgress.tsx` keeps its line.
- `features/today/TodayScreen.tsx`, `features/plan/PlanScreen.tsx` (and `SessionRow.tsx` for a Rescue key on the partner's missed row): wiring only.
- `lib/i18n/da.ts`, `en.ts`: a new `rescue` block, plus the rescue-row wording the verify screen needs.
- `components/CameraLivePill.routes.test.tsx`: the route list and the `findByTestId` step for `/rescue/synthetic-1`; `features/pact/routes.test.tsx`: the guard case; `apps/mobile/AGENTS.md`; `docs/DECISIONS.md` W8 section.

## Evidence

### Codebase

- `packages/contracts/src/schema.d.ts:641-657, 2900-2950` - `POST /v1/sessions/{session_id}/rescue`, operation `rescueSession`, no body, 200 answers `SessionResponse`, 409 "the session state refuses it; detail is the code", 404 "no such session for this caller". Description: never the owner (`owner_cannot_rescue`), `no_rescue_available` once the week's rescues are used, `window_closed` after `rescue_window_hours`.
- `schema.d.ts:1043-1117` - `SessionResponse` fields. It has `rescue_of?: string | null` (1077-1078) but no `missed_at`. `schema.d.ts:1175-1176` - `WeekResponse.rescues?: SessionResponse[]` (optional in the type, always sent by the server; DECISIONS.md:574).
- `services/api/cotraining/app/checkin/rescue.py:60-96` - `claim_refusal`, in order: owner (`owner_cannot_rescue`), status not `missed` or itself a rescue (`not_rescuable`), `already_rescued`, then the machine's `Rescue` (`no_rescue_available`, then `window_closed`). `rescue.py:99-117` - the rescue row is the caller's, `due`, `slot_start_at` = the claim instant, in the missed session's week, empty label.
- `docs/DECISIONS.md:561-574` (W7 decisions, slice wp5-rescue-api) - decision 2: the rescuer is the missed member's partner, the owner is refused; 3: the claim consumes the week's allowance whatever then happens to the rescue row; 4: the offer goes to the partner only; 5: the route; 7: the window binds the claim, the original flips `missed -> rescued` when the rescue row is verified; 8: week close counts own verified plus own rescued and waits; 1: week read lists rescue rows apart in `rescues`, visible to both members, so the missed member finds the rescue to approve or dispute it.
- `apps/mobile/features/checkin/verdict.ts:136-142` - `weekProgress` counts `s.status === 'verified'` and `submitted` as waiting. `verdict.ts:161-175` - `pendingForMe` reads `plan.sessions` of other members only, never `week.rescues`, so a rescue row never reaches Today's verify list as it stands. `verdict.ts:72-87` - `canStart` requires my session, `weekStatus === 'locked'`, and `now` between `slot_start_at` and the day end of that slot; a rescue row (`due`, slot = claim instant) passes it the same day.
- `apps/mobile/features/checkin/verdict.ts:44-66` - `verdictOf` already maps `rescued` to its own verdict, and `features/checkin/VerdictLine.tsx:18-19, 21-30` shows `checkin.state.rescued`; `lib/i18n/en.ts:32, 339` and `da.ts:31, 341` hold "Rescued" and "Reddet". A `missed` session already shows its state and reason on Today (`TodayScreen.tsx:~88` filters out only `planned`) and on Plan week (`SessionRow.tsx` renders `VerdictLine` once the week is past planning). The task's "a missed session shows as missed on Today and Plan week" therefore already holds for the current week; the new work is the offer and the previous week (below).
- `apps/mobile/features/today/TodayScreen.tsx` (ThisWeek) - reads the current week and the previous Monday's (`previousWeekStart`, `useWeek`), shows my sessions' verdicts for the current week only, mounts `CheckInPanel` secondary for my live session of the previous week, and lists `pendingForMe([current, previous])`. This is the place a Sunday miss (offer open on Monday, window 24 h) and a Monday claim of a Sunday miss (the rescue row lives in the missed week, DECISIONS.md:561) are visible from.
- `apps/mobile/features/plan/PlanScreen.tsx:~129-190` (`LockedWeek`) - renders `SessionRow` for my sessions and the partner's, and `WeekProgress` per member; it never reads `week.rescues`. `SessionRow.tsx` (props `session, own, weekStart, weekStatus, pactId, tz, myId, partnerName, now, used`) mounts `CheckInEntry` on mine and a Verify key on the partner's submitted row via `canVerify`.
- `apps/mobile/features/checkin/CheckInPanel.tsx:46-130` - Start, running and End by session id, refusals through `checkinRefusalKey(checkinErrorKind(...))`, no route or Modal. It can be mounted on a rescue row unchanged because `canStart` and `canEnd` only look at the session and `myId`.
- `apps/mobile/features/verify/VerifyScreen.tsx:~219-224` - shows `session.label` as the body line; a rescue row's label is empty (`rescue.py:111`), so the verify screen needs a rescue wording for a row with `rescue_of` (otherwise a blank line, which UX-SPEC 5 forbids). `canVerify` (`verdict.ts:98-103`) already lets the missed member approve or dispute the partner's rescue row, and the API refuses the owner (`owner_cannot_verify`).
- `apps/mobile/app/_layout.tsx:43-48` - `Stack.Protected guard={signedIn && hasPact}` holds `pact/index`, `pact/terms`, `plan`, `verify/[session]`; a new route joins it. `apps/mobile/features/pact/routes.test.tsx` holds the guard cases.
- `apps/mobile/components/CameraLivePill.routes.test.tsx:121-155, 175-240` - enumerates every route file under `app/`, maps a `[param]` to `synthetic-1`, seeds a signed-in session with a pact, and for `/verify/synthetic-1` awaits `findByTestId('verify')`; the mocked `getSession` returns a submitted session of the partner (lines 66-75). A `/rescue/synthetic-1` route is enumerated automatically; its screen must render something stable for that mock (a submitted, not-missed session), and the test gains a `findByTestId` step for it.
- `apps/mobile/components/modal-guard.test.ts` (per `AGENTS.md` Conventions) - scans every source file of `apps/mobile` for a `Modal` import or modal `presentation`; a new screen is covered without an edit as long as it uses none.
- `apps/mobile/lib/i18n/catalogues.test.ts:1-120` - key sets equal in da and en, same placeholders, every key used (key candidates are string literals and template heads parsed with the TypeScript API, so a key in a comment does not count), no rendered literal in JSX text or copy attributes in `app/`, `components/`, `features/`. A key held in a variable, a template head or a typed `as const` map counts as used.
- `apps/mobile/features/checkin/rules.test.ts:25-61` - the drift test against `settings.py` (CRLF folded) and the digit rule (no digit outside a placeholder in the `checkin` and `verify` blocks) and the UX-SPEC 11 banned words ("submit", "try again", "something went wrong", and the Danish equivalents). `services/api/cotraining/settings.py:59-60` - `rescue_window_hours: int = 24`, `rescues_per_week: int = 1`.
- `apps/mobile/lib/testing/fixtures.ts:46-47, 121-175` - `USER_A`, `USER_B`, `session()`, `memberPlan()`, `week()`; `week()` has no `rescues`, which the type allows (DECISIONS.md:574).
- `apps/mobile/AGENTS.md` (Layout and Conventions) - the camera-live pill is mounted only in the root layout and `LiveAwareModal`; no `Modal`; route files only re-export screens; a bearer call goes through `useSession` `authed`; the UI offers only what the server accepts and shows a 409 code's own words; a number in copy comes from a rules module by interpolation.
- UX-SPEC (platform record, read only): `delivery/cotraining/design/UX-SPEC.md:73-82` (rescue flow: missed session, rescue offer to the partner), `:108` (screen 19, route `/rescue`, AC-5.5 and AC-5.6), `:154` (states row for 19: empty n/a; loading "offer sending"; error "Couldn't send the offer. Retry."; success "offered, then accepted by the partner"; conflict "No rescues left this week."). SPEC `delivery/cotraining/SPEC.md:180-181` - AC-5.5 (miss, notify the partner with a rescue offer) and AC-5.6 (at most `rescues_per_week` per pact week, each within `rescue_window_hours`, a rescue is a session with its own Start, a rescue after Sunday 23:59 still counts, week close waits).

### External

- None. The slice depends on no external service or documentation.

### Conventions Observed

- Typed call, shape guard, own error-kind function over a closed code list: `lib/api/planning.ts:100-135`, `lib/api/checkin.ts:55-82`.
- A command writes its answer into the session's query key and invalidates `['plan', pactId]` and the session key, not awaited: `features/checkin/queries.ts:34-48`.
- Route file only re-exports a screen; the screen and its test live in `features/`: `app/verify/[session].tsx`, `app/plan.tsx`.
- Mirrored rule numbers in a feature-local `rules.ts` with a drift test: `features/checkin/rules.ts` and `rules.test.ts` (W7 check-in-mobile decision 6; `features/pact/rules.ts` is left alone because parallel slices edit it).
- Pure rules take `now` and `myId` as arguments, tested with fixed instants: `features/checkin/verdict.ts`.
- A secondary key on Today so Plan your week stays the one primary key (AC-8.3): `features/verify/PendingVerify.tsx`.
- States per UX-SPEC 5: skeleton while loading, error with Retry, offline distinguished by `kind === 'network'`, not-found with a key to Today, stale over a cached value: `features/verify/VerifyScreen.tsx` header comment.
- Each slice's decisions go in `docs/DECISIONS.md` as a dated section numbered from 1, with the Danish-copy note.

## Design of the states (selected approach, detail for the planner)

Data source: the screen reads the missed session (`getSession`, by the route id), then its week (`useWeek(pactId, session.week_start)`) for `rescues`, the member plans and `status`. Everything below is derived, nothing is served as a state.

| State | Who sees it | Derived from |
|---|---|---|
| loading | both | session or week query pending (skeleton, `loading` copy) |
| offline | both | `planningErrorKind`/`checkinErrorKind` = `network` on the read: offline copy with Retry |
| not found | both | 404 (one answer for missing and not mine, AC-X7): a key to Today |
| not a miss | both | session status is not `missed`, or has `rescue_of`: a plain line saying it is not open to rescue, and the verdict line (also what the camera-live route test's mocked session renders) |
| offered | partner (not the owner) | status `missed`, no row in `week.rescues` with `rescue_of === id`, fewer rescue rows than `RESCUES_PER_WEEK`: the Take rescue key |
| offered, read-only | owner of the miss | same data, `session.user_id === myId`: "<partner> can rescue this", no key (the API would refuse `owner_cannot_rescue`) |
| sending | partner | the claim mutation pending: key busy |
| error with Retry | partner | claim failed with `network`, `unavailable`, `other`, `conflict` or unknown: "Couldn't send the offer. Retry." plus Retry |
| conflict, limit | both | server `no_rescue_available`, or `rescues.length >= RESCUES_PER_WEEK` with no row for this miss: "No rescues left this week." The negative control fails without this copy |
| conflict, other refusals | partner | `window_closed`, `already_rescued`, `not_rescuable`, `owner_cannot_rescue`: each its own plain words, never a raw code |
| accepted | both | a row with `rescue_of === id` exists (after the claim, from the answer written into the cache and the week refetch): "<partner> is rescuing it"; for the rescuer, the rescue row's own Start, running and End through `CheckInPanel`; for the miss's owner, the verdict state and a key to `/verify/<rescue id>` when `canVerify` holds |

Notes on the claim's consequences (all from the API, DECISIONS.md:561-568): the claim itself consumes the week's allowance whatever the row later becomes; the rescue row is `due` at the claim instant on the claim's local day and can be missed at the day end if not started and finished (`below_minimum` or `day_ended`); the original flips to `rescued` only when the rescue row is verified.

### Where the rescue row must appear (it is not in `plan.sessions`)

- Rescuer (partner), my own rescue row: from `week.rescues` where `user_id === myId`. Start, running and End by `CheckInPanel` on the rescue screen and on Today (secondary keys, since Today keeps one primary key). A rescue claimed on Monday for a Sunday miss lives in the previous week, which Today already reads.
- Missed member, to verify: `pendingForMe` must also iterate `week.rescues` of other members, so Today's "waiting for your verdict" lists it and `/verify/<rescue id>` works (`getSession` is by id). The verify screen and `PendingVerify` need rescue wording for a row with `rescue_of`, since its label is empty.
- Plan week: the partner's `missed` row gets a Rescue key (secondary) to `/rescue/<id>` while the offer is open; my own `missed` row shows "Mette can rescue this". The rescue rows appear in a small rescue block of the locked week (`LockedWeek`) from `week.rescues`.
- Progress (F-m1): `weekProgress` becomes verified plus rescued; the original is the member's own session with status `rescued` in `plan.sessions`, and a rescue row is never in `plan.sessions`, so it cannot double count (`services/api/cotraining/adapters/db/planning.py` `sessions()` excludes it per DECISIONS.md:561). The test builds a plan with a `rescued` session and asserts it counts, and a plan where a rescue row sits in `week.rescues` only and asserts nothing changes. Decision 8 of the check-in-mobile slice is amended in the W8 section.

### Known limit: no miss time in the contract

`SessionResponse` has no `missed_at` (`schema.d.ts:1043-1117`), though the window is `missed_at + rescue_window_hours` (DECISIONS.md:567). The app cannot show an exact deadline or hide an expired offer. Selected handling: Today reads only the current and previous week (so an offer is never older than about 7 days of data), offers the key on any `missed` session with no rescue row and allowance left, and lets the server refuse `window_closed`, which has its own plain words. The window length is mirrored in `rules.ts` and used only in copy ("within <N> hours of the miss") by interpolation. Exposing `missed_at` is an API follow-up (Open Decisions 1).

## Alternatives Evaluated

### Alternative A: a modal sheet for the offer

- Summary: UX-SPEC says offer and accept on a sheet-like surface, as screen 17 did for Dispute.
- Pros: closer to the prototype.
- Cons: a sheet is a Modal or modal presentation.
- Rejected because: `components/modal-guard.test.ts` and AGENTS.md forbid a native modal over the root layout's pill; the verify slice resolved the same case inline (DECISIONS.md:583, decision 2).

### Alternative B: a bare `/rescue` route with the session in a query parameter or global state

- Summary: match the UX-SPEC route literally.
- Pros: the route string matches UX-SPEC 3.
- Cons: the camera-live route test maps only `[param]` segments to `synthetic-1` and a query-parameter screen needs a state source of its own; a held id is state that survives sign-out unless cleared.
- Rejected because: `/verify/[session]` is the landed precedent for a session-addressed screen, and the route test covers it without editing the enumeration logic (`CameraLivePill.routes.test.tsx:148-160`).

### Alternative C: a dedicated list or "offers" query

- Summary: add an app-side store of rescue offers fed by a new hook.
- Pros: one place to read offers.
- Cons: the API has no list endpoint (check-in-mobile decision 11 says the same for verdicts); a client store duplicates the week data the cache already holds and goes stale against `['plan', pactId]` invalidation.
- Rejected because: the week answers already carry misses and `rescues`, and the existing command-then-invalidate pattern refreshes them.

### Alternative D: show the rescue only inside `CheckInPanel` and Plan week, with no screen

- Summary: skip `/rescue` and render the offer inline on Plan week and Today.
- Pros: fewer files.
- Cons: the task and UX-SPEC name screen 19 with its states; an inline-only offer leaves no place for the conflict and accepted states to be tested as a screen, and Today (one primary key) could not hold them.
- Rejected because: the task asks for screen 19, `/rescue`.

## Open Decisions for the User

- Miss time missing from the contract (recommendation: accept now, add later) - The app cannot show the deadline or hide an expired offer because `SessionResponse` has no `missed_at`. Options: (a) offer on every open miss and let the server refuse `window_closed` with plain words (recommended; this slice touches no services code, D6 file ownership); (b) a follow-up API slice adding `missed_at` (and a derived `rescue_open_until`) to the contract, then a countdown here.
- Route shape (recommendation: `/rescue/[session]`) - UX-SPEC 3 names `/rescue`; the screen needs the missed session. Dynamic segment follows `/verify/[session]` and is covered by the camera-live route test automatically. David may prefer the bare route with another mechanism (Alternative B).
- Who sees the offer button (recommendation: partner only, as the API) - SPEC AC-5.5 and `push_copy.py` say "both"; W7 decision 4 narrowed the offer to the partner and the API refuses the owner (`owner_cannot_rescue`). The UI follows the API: the miss's owner sees a read-only line. This restates an API decision of the landed slice that David is still to confirm (DECISIONS.md:559).
- Danish copy (recommendation: ship, awaiting David's read) - written by the implementer for the new `rescue` block, as with the `checkin` and `verify` blocks (check-in-mobile decision 10).
- Pre-check versus server refusal for the limit (recommendation: both) - show "No rescues left this week." from `week.rescues` when the allowance is visibly used, and from the server's `no_rescue_available` when the data was stale; the negative control exercises the server path.

## Potential Next Research

- API: expose `missed_at` or a rescue deadline on `SessionResponse` - Reason: exact countdown and expired-offer hiding (Open Decisions 1). Reference: `schema.d.ts:1043-1117`, DECISIONS.md:567.
- A list endpoint for sessions awaiting my verdict or open to my rescue - Reason: Today reads two weeks to find them. Reference: check-in-mobile decision 11 (DECISIONS.md:592).
- Push for the rescue offer (the outbox row exists, nothing is sent, D6) - Reason: the partner learns of the offer only by opening the app until WP7. Reference: DECISIONS.md:564.
- Streak and `rescued` state in the pact band (`streak_state` from WP6) - Reason: out of this slice; `PactBand` shows `building` on Today still. Reference: `TodayScreen.tsx` (PactBand state="building").
- The rescue's day-end edge (a claim in the day's last `session_min_minutes` cannot be completed) - Reason: the app could warn; the API documents it as accepted. Reference: DECISIONS.md:566.
