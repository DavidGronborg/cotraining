<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp5-rescue-mobile | agent: implement:wp5-rescue-mobile -->
# Changes: wp5-rescue-mobile (screen 19, rescue on the manual path, and F-m1)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-rescue-mobile-plan.md`
**Related research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-mobile-research.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, STAGE-INPUT autonomy `pause` governs the gates, not phase pauses)
**Worktree:** `C:/dev/af-wt/wp5-rescue-mobile` (repository `C:/dev/cotraining`, branch `run/wp5-rescue-mobile`, base `dabbfb1`). Commands from the worktree's `CLAUDE.md` and `apps/mobile/AGENTS.md`.

## Summary

Screen 19, the missed session and its rescue on the manual path, is at `/rescue/[session]` under the `hasPact` guard. A missed session still shows as missed on Today and Plan week. My partner's open miss is offered to me on Today (a secondary key) and on its Plan week row. On the screen I take the rescue (the claim through a new typed call, `lib/api/rescue.ts`, and a TanStack mutation). The rescue row then runs as a session of its own through the landed `CheckInPanel`, and the missed member verifies it through the landed verify view: `pendingForMe` now reads `week.rescues`, and the verify view and the pending item word a rescue row, which has no label. The screen covers every state in the UX-SPEC row: offer sending, the error "Couldn't send the offer." with Retry, offered (to the partner only, and read-only for the owner, because the API refuses `owner_cannot_rescue`), accepted, and the conflict "No rescues left this week." from the week or from the server's `no_rescue_available`. The other refusals get their own words, and the screen has loading, offline, error, not found, stale, profile-unread and not-open states. W7d union F-m1 is fixed: `weekProgress` counts verified plus rescued sessions, with a test that fails without the fix. All new copy is in a `rescue` block in da and en. Decisions are in `docs/DECISIONS.md` under `W8 decisions (slice wp5-rescue-mobile, 2026-12-27)`, and `apps/mobile/AGENTS.md` is updated. `node scripts/check.mjs` exits 0 with the slice staged (18 of 18 steps; mobile 1117 tests).

Rework round 2 (review `.rpi-tracking/reviews/2026-12-27/wp5-rescue-mobile-review.md`) fixed the one major and the five minors: a week that is no longer locked offers no rescue (F-M1, on the screen, Today and Plan week, with a negative control); the screen's lead line shows only while the rescue row is under way (F-m1); Plan week's "Being rescued." shows only while the rescue row is open (F-m2); `claimFailure` has a table test over every `RescueErrorKind` (F-m3); progress counts a submitted rescue of the member's miss as waiting (F-m4); and a test pins Start on a rescue row claimed the Monday after a Sunday miss (F-m5). No new copy key. `node scripts/check.mjs` exits 0 again with the slice staged (18 of 18; mobile 1162 tests).

## Changes

### Added

- `apps/mobile/lib/api/rescue.ts`: `rescueSession` (POST `/v1/sessions/{id}/rescue`, no body, answer read by `asSession`), `RESCUE_CODES` (six codes) and `rescueErrorKind`
- `apps/mobile/lib/api/rescue.test.ts`: method, path, bearer, escaping, shape guard, every error kind and code
- `apps/mobile/features/rescue/rules.ts`: `RESCUES_PER_WEEK` 1 and `RESCUE_WINDOW_HOURS` 24, mirrored from `settings.py:59-60`
- `apps/mobile/features/rescue/rules.test.ts`: drift test against `settings.py` (CRLF folded), plus the digit rule and the UX-SPEC 11 banned words over the `rescue` block in da and en
- `apps/mobile/features/rescue/rescue.ts`: the pure rules `rescueOf`, `rescuesUsed`, `isRescueCandidate`, `rescueOfferFor`, `myRescueRows`, `isOpenRescue` and `openOffersForMe`
- `apps/mobile/features/rescue/rescue.test.ts`: one case per outcome of `rescueOfferFor` (including a week with no `rescues` field), plus the allowance, my rows and the offers open to me
- `apps/mobile/features/rescue/refusal.ts`: `claimFailure`, which maps a failed claim to none-left, refused (with its key) or retry (with offline)
- `apps/mobile/features/rescue/queries.ts`: `useRescueSession(pactId)`. It caches the answer under the rescue row's own id and invalidates `['plan', pactId]` and the missed session's key, without awaiting.
- `apps/mobile/features/rescue/queries.test.tsx`: the claim through `authed`, the cache write and the invalidation on success and on refusal; no bearer in any key
- `apps/mobile/features/rescue/RescueScreen.tsx`: screen 19 with every state
- `apps/mobile/features/rescue/RescueScreen.test.tsx`: 31 cases, including the limit negative control in da and en
- `apps/mobile/features/rescue/RescueOffers.tsx`: Today's "Open to rescue" list (secondary keys to `/rescue/<id>`)
- `apps/mobile/features/rescue/RescueRowItem.tsx`: one rescue row. My own row gets `CheckInPanel`; my partner's gets Verify through `canVerify`. Used by the screen, Today and Plan week.
- `apps/mobile/app/rescue/[session].tsx`: re-exports `RescueScreen`
- `.rpi-tracking/changes/2026-12-27/wp5-rescue-mobile-changes.md`: this log
- `apps/mobile/features/rescue/refusal.test.ts` (rework 2, F-m3): `claimFailure` over every `RescueErrorKind`, a guard that the table covers every kind, and an unknown 409, a 404 and a shape error through `rescueErrorKind`

### Modified

- `apps/mobile/app/_layout.tsx`: `<Stack.Screen name="rescue/[session]" />` in the `signedIn && hasPact` group; header comment
- `apps/mobile/features/checkin/verdict.ts`: `weekProgress` counts `verified` or `rescued` (F-m1); `pendingForMe` also reads `week.rescues` of other members through `canVerify`
- `apps/mobile/features/checkin/verdict.test.ts`: a rescued session counts (F-m1 negative control); a rescue row in `week.rescues` is never counted; `pendingForMe` lists the partner's submitted rescue row, never my own
- `apps/mobile/features/checkin/WeekProgress.tsx`: header comment only (the counting rule)
- `apps/mobile/features/plan/SessionRow.tsx`: new optional prop `rescue` (a `RescueOffer`) giving a secondary Rescue key on the partner's open miss, the read-only line on mine, "Being rescued." once claimed, and "No rescues left this week." when the allowance is used
- `apps/mobile/features/plan/PlanScreen.tsx`: `LockedWeek` passes `rescueOfferFor` to each row and lists `week.rescues` under Rescues (`RescueRowItem`)
- `apps/mobile/features/plan/PlanScreen.test.tsx`: new describe block `Plan week: rescue (wp5-rescue-mobile)` (7 cases)
- `apps/mobile/features/today/TodayScreen.tsx`: `ThisWeek` mounts my open rescue rows (`RescueRowItem`, secondary) and `RescueOffers` from this week and the week before; `pendingForMe` reads the same two weeks
- `apps/mobile/features/today/TodayScreen.test.tsx`: new describe block `Today: rescue (wp5-rescue-mobile)` (7 cases)
- `apps/mobile/features/verify/VerifyScreen.tsx`: a row with `rescue_of` reads `rescue.verifyBody` instead of its empty label
- `apps/mobile/features/verify/PendingVerify.tsx`: a rescue row reads `rescue.pending`
- `apps/mobile/features/verify/VerifyScreen.test.tsx`: rescue-row case in da and en (the rescue wording, with Approve)
- `apps/mobile/components/CameraLivePill.routes.test.tsx`: `'/rescue/synthetic-1'` in the expected route list (test name now W8), a `findByTestId('rescue')` step, and a `lib/api/rescue` mock
- `apps/mobile/features/pact/routes.test.tsx`: route map entry, a no-pact guard case and a with-pact case for `/rescue/synthetic-1`, and a `lib/api/rescue` mock
- `apps/mobile/lib/i18n/en.ts`, `apps/mobile/lib/i18n/da.ts`: a new `rescue` block (28 keys plus `refusal` with 5) at the end of each catalogue
- `apps/mobile/AGENTS.md`: overview, Layout (`app/rescue/[session].tsx`, `features/rescue/`, `lib/api/rescue.ts`, the checkin, today and layout rows) and a Conventions bullet (rescue rows live in `week.rescues`; the Take key only through `rescueOfferFor`; rescue numbers from `features/rescue/rules.ts`; progress counts verified plus rescued)
- `docs/DECISIONS.md`: new section `## W8 decisions (slice wp5-rescue-mobile, 2026-12-27)` with 9 decisions, placed after the W7 sections and before `## David's decisions`

### Modified in rework round 2

- `apps/mobile/features/rescue/rescue.ts`: `rescueOfferFor` reads `not-rescuable` for an unrescued miss in a week that is not `locked` (F-M1); new `isRescueUnderWay` (planned, due or live) (F-m1)
- `apps/mobile/features/rescue/rescue.test.ts`: planning, succeeded and failed weeks offer nothing to either member; a closed week still reads accepted for a rescued miss (F-M1)
- `apps/mobile/features/rescue/RescueScreen.tsx`: the accepted lead line only while `isRescueUnderWay(row)`, with testID `rescue-under-way` (F-m1)
- `apps/mobile/features/rescue/RescueScreen.test.tsx`: a closed week (succeeded in da, failed in en) shows not-open and no Take key, and a rescued miss in a closed week still shows its row (F-M1); the lead line for each rescue-row state (F-m1); the existing submitted-row case now asserts the row's "Rescue by" line and no lead line; a Monday claim of a Sunday miss starts through the check-in call (F-m5)
- `apps/mobile/features/plan/SessionRow.tsx`: new optional prop `rescueRow`; "Being rescued." only while `isOpenRescue(rescueRow)`, with testID `plan-rescue-under-way-<id>` (F-m2)
- `apps/mobile/features/plan/PlanScreen.tsx`: passes `rescueRow={rescueOf(week, s.id)}` to each row and `rescues` to both `WeekProgress` (F-m2, F-m4)
- `apps/mobile/features/plan/PlanScreen.test.tsx`: a closed week offers no Rescue key (F-M1); a missed rescue row no longer reads being rescued (F-m2); a submitted rescue of my miss waits in my progress (F-m4)
- `apps/mobile/features/today/TodayScreen.tsx`: `WeekProgress` gets `current.data.rescues` (F-m4)
- `apps/mobile/features/today/TodayScreen.test.tsx`: a miss of the week before is not offered once that week reads succeeded or failed, and is offered while it is locked (F-M1)
- `apps/mobile/features/pact/PactProfileScreen.tsx`: `WeekProgress` gets `current.data.rescues` (F-m4; the third caller of `WeekProgress`)
- `apps/mobile/features/checkin/verdict.ts`: `weekProgress(plan, rescues = [])` adds a submitted rescue row of one of the plan's missed sessions to `waiting` (F-m4)
- `apps/mobile/features/checkin/WeekProgress.tsx`: optional prop `rescues`, passed to `weekProgress` (F-m4)
- `apps/mobile/features/checkin/verdict.test.ts`: a submitted rescue waits only for the member whose miss it rescues, and other row states do not wait (F-m4); the never-counts test now passes `w.rescues`, so it is no longer tautological (RT6)
- `apps/mobile/AGENTS.md`: `isRescueUnderWay` in the rescue row; the Conventions bullet says no offer once the week is no longer locked, and that progress counts a submitted rescue as waiting
- `docs/DECISIONS.md`: W8 decisions 10 (a week no longer locked offers no rescue) and 11 (what a claimed rescue says follows its row)

### Removed

- none

## Validation

### Phase 0: Install and baseline (dabbfb1, before any edit)

- `npm ci`: pass (exit 0)
- `node scripts/check.mjs`: **fail at pytest**. 3 failed and 2 errors, all in `tests/db` (`test_checkin_migration`, `test_outbox_migration` x2, `test_grants`, `test_outbox_store`), with `InternalError ... SQLSTATE XX000` (20 hits) and `role "ct_owner" cannot be dropped because some objects depend on it`. This is the concurrent slice's db run against the same compose Postgres (roles are cluster-wide), as STAGE-INPUT predicted. This slice touches no services code. check.mjs stops after pytest, so the mobile steps did not run in this pass. Steps 1-8 passed (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy).
- Mobile baseline, run on its own: `npm run lint -w @cotraining/mobile && npm run typecheck -w @cotraining/mobile && npm test -w @cotraining/mobile`. Lint and typecheck pass. Tests: 1010 passed, 2 failed, both 5 s timeouts on the first case of a suite under load (`components/streak-motion.test.tsx` "runs no animation from building", `components/PactBand.test.tsx` "StreakChip draws building"), while the concurrent pytest run was loading the machine. In the final run both passed with the same code (these files are untouched by this slice): a load flake, recorded and not fixed here.

### Phase 1: API call and pure rules

- `npx jest --ci features/checkin/verdict features/rescue lib/api/rescue` (from `apps/mobile`): pass, 100/100. The first run had one failing assertion, in my own new test: `openOffersForMe(..., USER_B)` correctly offers A's miss to B. I fixed the expectation, not the code.

### Phase 2: F-m1 and the rescue row in the check-in rules

- `npx jest --ci features/checkin/verdict`: pass, 50/50
- **Negative control 2 (F-m1):** I reverted `weekProgress` to `s.status === 'verified'` only. Result: 1 failed, 49 passed, the failure being `weekProgress › counts a rescued session as week close does: verified plus rescued`. I then restored the line by sed (the file had other edits, so not by `git checkout`), confirmed `s.status === 'rescued'` is present once, and the suite is back to 50/50.

### Phase 3: Query hook and screen 19

- `npx jest --ci features/rescue/RescueScreen`: pass, 31/31
- **Negative control 1 (limit refusal):** I removed `|| failure?.state === 'none-left'` from the screen's none-left branch. Result: 2 failed, 29 passed, the failures being the da and en cases of "a claim refused with no_rescue_available says no rescues are left". The refetched week in those cases still has the allowance left, so only the server branch can show the copy. I restored the file from a scratchpad copy and confirmed the branch is present once.

### Phase 4: Wiring into Today, Plan week and Verify

- `npx jest --ci features/today`: pass, 38/38 (7 new)
- `npx jest --ci features/plan`: pass, 79/79 (7 new). The existing verdict cases still pass with the new Rescue key on `their-missed`.
- `npx jest --ci features/verify`: pass, 28/28 (2 new)

### Phase 5: Copy, route coverage and docs

- `npx jest --ci lib/i18n features/rescue`: pass, 72/72. The catalogue test is green: same keys, same placeholders, no unused key, no rendered literal.
- `npx jest --ci features/pact/routes components/CameraLivePill.routes components/modal-guard`: pass, 79/79. With `-t rescue`, 6 cases ran: the three pill cases for `/rescue/synthetic-1`, the enumeration case, and both pact-guard cases.
- **Negative control 3a (guard):** I moved `rescue/[session]` into the `signedIn` group. Result: `signed in with no pact (AC-8.5) › /rescue/<id> does not exist ...` fails (1 failed). I restored the file with `git checkout -- apps/mobile/app/_layout.tsx` and re-applied the one-line edit; the diff shows only that line.
- **Negative control 3b (route enumeration):** I moved `app/rescue/[session].tsx` out of the tree. Result: `the route enumeration › finds the invite, pact, plan, verify, rescue, profile and settings routes (W5, W6, W7, W8)` fails (1 failed). I moved the file back and checked its content.
- `components/modal-guard.test.ts` passes unchanged over the new files: no `Modal` import and no modal presentation.
- `grep -n "W8 decisions (slice wp5-rescue-mobile, 2026-12-27)" docs/DECISIONS.md`: line 595

### Phase 6: Project-wide validation

- `git add -A apps/mobile docs/DECISIONS.md` (staged, not committed)
- `node scripts/check.mjs`: **pass, exit 0: "all 18 steps ok (--fast)"**. Secret scan ok, scripts test ok, infra verify self-test ok, infra verify ok, uv sync ok, ruff check ok, ruff format ok, mypy ok, pytest ok (the concurrent run had finished by then, so there was no XX000 this time), scan ok, contracts ok, mobile lint ok, mobile typecheck ok, mobile test ok (1117 passed, 1117 total), web lint, typecheck, test and build ok.
- `git diff --stat main -- services packages infra apps/web` and `git diff --cached --stat main -- services packages infra apps/web` both print nothing.

### Rework round 2

- `npx jest --ci features/rescue features/checkin features/today features/plan features/verify features/pact lib/api/rescue lib/i18n components/CameraLivePill.routes` (from `apps/mobile`): pass, 27 suites, 538/0
- Negative control F-M1: with the `week.status !== 'locked'` line removed from `rescueOfferFor`, `features/rescue features/today features/plan` fail 9 of 219; restored from a copy, and `grep` confirms the line is back
- Negative control F-m4: with `+ rescueWaiting.length` removed, `features/checkin/verdict features/plan` fail 2 of 139; restored
- Negative control F-m1: with the lead line ungated, `RescueScreen.test.tsx` fails 5 of 42; restored
- Negative control F-m2: with "Being rescued." ungated, `PlanScreen.test.tsx` fails 1 of 64; restored
- The modal guard and the camera-live route test were not changed this round; both pass in the run above (`features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx`)
- `git add apps/mobile docs/DECISIONS.md`, then `node scripts/check.mjs`: **pass, exit 0, "all 18 steps ok (--fast)"**. pytest 1564 passed, 193 skipped (no XX000 this run); mobile lint, typecheck and test ok (72 suites, 1162/0); web lint, typecheck, test and build ok
- `git diff --cached --stat dabbfb1 -- services packages infra apps/web`: empty

### Manual verification (pending human)

- The Danish copy of the `rescue` block reads naturally. How to verify: David reads the `rescue` block at the end of `apps/mobile/lib/i18n/da.ts`. Status: **pending human verification**
- The flow end to end on a device or simulator: miss, offer, take, start, end, partner approve, the original reads Rescued, and progress counts it. How to verify: run the app against the local compose API with synthetic users (no cloud, no eas). Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-27/wp5-rescue-mobile-review.md` (round 1: 1 major, 5 minor). The NOTE rows (RT3, RT4, RT8, RT10, RT12, RT13, RT14) asked for no change; RT6 was addressed in passing by the F-m4 test change.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `features/rescue/rescue.ts`, `rescue.test.ts`, `RescueScreen.test.tsx`, `features/plan/PlanScreen.test.tsx`, `features/today/TodayScreen.test.tsx`, `docs/DECISIONS.md`, `apps/mobile/AGENTS.md` | `rescueOfferFor` returns `not-rescuable` for an unrescued miss unless the week is `locked`; accepted still wins. Tests per surface (screen, Today's offers from the week before, the Plan week row) on a closed week; the negative control fails 9 |
| F-m1 (RT2) | `features/rescue/rescue.ts`, `RescueScreen.tsx`, `RescueScreen.test.tsx` | the lead line shows only while the row is planned, due or live (`isRescueUnderWay`); from submitted on, the row's VerdictLine says the state |
| F-m2 (RT7) | `features/plan/SessionRow.tsx`, `PlanScreen.tsx`, `PlanScreen.test.tsx` | "Being rescued." gated on `isOpenRescue` of the rescue row, passed as `rescueRow` |
| F-m3 (RT5) | `features/rescue/refusal.test.ts` (new) | a table test over every `RescueErrorKind`, with a completeness guard |
| F-m4 (RT9) | `features/checkin/verdict.ts`, `WeekProgress.tsx`, `verdict.test.ts`, `features/plan/PlanScreen.tsx`, `PlanScreen.test.tsx`, `features/today/TodayScreen.tsx`, `features/pact/PactProfileScreen.tsx` | a submitted rescue row of the member's missed session counts as waiting; every `WeekProgress` caller passes `week.rescues` |
| F-m5 (RT11) | `features/rescue/RescueScreen.test.tsx` | a Sunday miss rescued on Monday 2027-03-29 in a still-locked week: Start shows and calls `startSession` |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci` ok; the baseline check failed only at pytest `tests/db` from the concurrent run (XX000), recorded above; mobile baseline run on its own |
| Step 1.1 | `[x]` | `lib/api/rescue.ts` |
| Step 1.2 | `[x]` | `lib/api/rescue.test.ts` |
| Step 1.3 | `[x]` | `features/rescue/rules.ts`, `rules.test.ts` |
| Step 1.4 | `[x]` | `features/rescue/rescue.ts`; `rescuesUsed(week)` takes no rescuer id (see Deviations) |
| Step 1.5 | `[x]` | `features/rescue/rescue.test.ts` |
| Step 1.6 | `[x]` | `features/rescue/refusal.ts` as `claimFailure` (see Deviations) |
| Step 2.1 | `[x]` | `verdict.ts` `weekProgress`; `WeekProgress.tsx` comment |
| Step 2.2 | `[x]` | `verdict.test.ts`; negative control 2 run and recorded |
| Step 2.3 | `[x]` | `verdict.ts` `pendingForMe`; `verdict.test.ts` case |
| Step 3.1 | `[x]` | `features/rescue/queries.ts`, `queries.test.tsx` |
| Step 3.2 | `[x]` | `features/rescue/RescueScreen.tsx` |
| Step 3.3 | `[x]` | `features/rescue/RescueScreen.test.tsx`; negative control 1 run and recorded |
| Step 3.4 | `[x]` | `app/rescue/[session].tsx`, `app/_layout.tsx` |
| Step 4.1 | `[x]` | `features/rescue/RescueOffers.tsx` |
| Step 4.2 | `[x]` | `TodayScreen.tsx`, `TodayScreen.test.tsx` |
| Step 4.3 | `[x]` | `SessionRow.tsx`, `PlanScreen.tsx`, `PlanScreen.test.tsx` |
| Step 4.4 | `[x]` | `VerifyScreen.tsx`, `PendingVerify.tsx`, `VerifyScreen.test.tsx` |
| Step 4.5 (added) | `[x]` | `features/rescue/RescueRowItem.tsx` (see Deviations) |
| Step 5.1 | `[x]` | `en.ts`, `da.ts` `rescue` block |
| Step 5.2 | `[x]` | `CameraLivePill.routes.test.tsx`; negative control 3b run |
| Step 5.3 | `[x]` | `features/pact/routes.test.tsx`; negative control 3a run |
| Step 5.4 | `[x]` | `modal-guard.test.ts` passes with no edit |
| Step 5.5 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.6 | `[x]` | `docs/DECISIONS.md` W8 section |
| Step 6.1 | `[x]` | `node scripts/check.mjs` exit 0 with the slice staged |
| Step 6.2 | `[x]` | three negative controls recorded; no path under `services/`, `packages/`, `infra/`, `apps/web` |
| Step 6.3 | `[x]` | one typecheck fix in my own test (`loadMe` mock return type), one test expectation fix (Phase 1) |
| Step 6.4 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- `rescuesUsed(week)` takes no rescuer id (the plan wrote `rescuesUsed(week, rescuerId)` but described it as "count of rows in `week.rescues`")
  - Reason: the allowance is per pact week whoever claims (`rescue.py` `rescue_left`, W7 rescue-api decision 3), so the id had no use
  - Trace: Step 1.4
- `features/rescue/refusal.ts` exports `claimFailure(kind)` (none-left, refused with a typed `rescue.refusal.<code>` key, or retry with an offline flag) instead of `rescueRefusalKey(kind)`, and the catalogue has no `rescue.refusal.offline`, `rescue.refusal.other` or `rescue.refusal.no_rescue_available`. Offline on the claim reads `rescue.sendOffline` under the error line, and the limit reads `rescue.noneLeft`.
  - Reason: UX-SPEC screen 19 gives the limit its own conflict copy and the other failures one error-with-Retry copy. A per-kind key map would have held keys no branch renders, and the catalogue test fails on an unused key. The template-literal key type still makes each refusal key count as used.
  - Trace: Step 1.6, Step 3.2
- Added `features/rescue/RescueRowItem.tsx`, one rescue row shared by the screen's accepted state, Today and Plan week's Rescues block
  - Reason: reusing `SessionRow` for a rescue row would show its empty label and could offer Move on a `due` row. One component keeps the rule (my own row gets `CheckInPanel`, my partner's gets Verify through `canVerify`) in one place.
  - Trace: Steps 3.2, 4.2, 4.3 (added as Step 4.5)
- Catalogue keys differ slightly from the plan's list. Added: `missed`, `missedMine`, `sendOffline`, `partnerRescue`, `claimedAt`, `offersTitle`, `loadError`. Named `open` and `rescuesTitle` instead of `rescuesHeading`. Dropped as unused: `loading` (the shared `loading` key is used) and the three refusal keys above.
  - Reason: every key must be used and no rendered literal is allowed (catalogue test). The shared `loading`, `retry`, `today.refreshError`, `today.lastUpdated`, `checkin.weekError`, `checkin.weekOffline` and `pactTerms.meUnknown` keys are reused rather than duplicated.
  - Trace: Step 5.1
- The screen has more states than the plan listed: a profile-unread state (`rescue-me-unknown`, as the verify view has), its own loading, offline and error states for the week read (`rescue-week-*`), and a separate stale line for the week (`rescue-week-stale`)
  - Reason: UX-SPEC 5 states for each read; the screen cannot tell my miss from my partner's without my profile
  - Trace: Step 3.2
- The W8 section in `docs/DECISIONS.md` is placed after the last W7 section and before `## David's decisions`, not at the very end of the file
  - Reason: every slice section sits before `## David's decisions` and `## Spec inconsistencies` (the file's convention)
  - Trace: Step 5.6
- Concurrent db run: the baseline pytest `tests/db` failures (`SQLSTATE XX000`, `ct_owner`) were the parallel slice's, as STAGE-INPUT noted. The final run had none, so no rerun was needed.
  - Trace: Step 0.1, Step 6.1

- Rework 2: `features/pact/PactProfileScreen.tsx` changed, a file the plan did not list
  - Reason: it is the third caller of `WeekProgress`, and F-m4's waiting count is wrong there too without `week.rescues`
  - Trace: F-m4
- Rework 2: no new copy key. A closed week reuses `rescue.notOpen`; the lead line is hidden rather than reworded, because the row's VerdictLine already says the state
  - Trace: F-M1, F-m1

## Blockers

None.

## Release Summary

32 files under `apps/mobile` and `docs/DECISIONS.md`: 16 added (one route, 10 under `features/rescue`, 2 under `lib/api`, plus tests) and 16 modified, 1689 insertions and 20 deletions. No path under `services/`, `packages/`, `infra/` or `apps/web` changed. No dependency was added, no schema changed, and no migration runs. The slice is staged in the worktree, not committed; the main session owns the commit.

Operator notes:

- The flow needs the landed rescue API (ec209be), which is on `main`.
- The app cannot hide an offer past its window because the contract has no `missed_at`. The server refuses with `window_closed`, which has its own words. A follow-up API slice could expose the miss time (W8 decision 4).
- The offer goes to the partner only, following the API; SPEC AC-5.5 says "both" (W8 decision 2, for David to confirm).
- The Danish copy awaits David's read (W8 decision 9).
- There is no camera, push, media, realtime, cloud, eas or git-remote code or command. All data is synthetic.
- Rework 2 adds one test file (`features/rescue/refusal.test.ts`), changes 14 more files under `apps/mobile` and adds W8 decisions 10 and 11 to `docs/DECISIONS.md`. Staged, not committed.
