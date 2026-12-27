<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-rescue-mobile | agent: review:wp5-rescue-mobile -->
# Review: wp5-rescue-mobile (screen 19, rescue on the manual path, and F-m1)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-rescue-mobile-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp5-rescue-mobile-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-mobile-research.md`
**Reviewed at commit:** dabbfb1f0f5f58219079966e968cd4cbb10c8949 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp5-rescue-mobile of repository cotraining), round 2 after rework round 2
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Round 2. The round-1 major (F-M1, RT1) and all five round-1 minors are fixed, each verified against the code and its test (see Re-review 2). One new minor stands (F-m6, RT19: two of the screen's own week-read states have no test); it is a coverage gap on states beyond the UX-SPEC row, not a defect, and does not hold the slice. The affected suites pass again here (28 suites, 552/0), and mobile typecheck and lint are clean.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None open. F-M1 (RT1, round 1) is fixed: `apps/mobile/features/rescue/rescue.ts:51` returns not-rescuable for an unrescued miss in a week that is not locked, with tests on the screen, Today and Plan week and a negative control that fails 9.

### Minor

- **F-m6 (RT19):** the screen's week-error and week-stale branches have no test — `apps/mobile/features/rescue/RescueScreen.tsx:160` — Confidence: 85/100. `grep` of `RescueScreen.test.tsx` finds only `rescue-week-offline` (line 374); `rescue-week-error` and `rescue-week-stale` (line 171) are never asserted. The states are the changes log's documented additions beyond the UX-SPEC row; their copy keys are shared ones already covered elsewhere.

Round-1 minors F-m1 to F-m5 (RT2, RT7, RT5, RT9, RT11) are fixed; see Re-review 2.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, assumed opus)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 563.5, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

No member raised a BLOCK in either round. Round 2 fact-checks: the zero-context SUGGEST at RescueScreen.tsx:190 is dismissed, because `app/rescue/[session].tsx` is a dynamic segment that expo-router matches only with a non-empty id, and the landed `VerifyScreen.tsx:147-152` reads its id the same way. SO-B's necessity SUGGEST at rescue.ts:42 is dismissed: the locked check is the round-1 F-M1 fix that `apps/mobile/AGENTS.md:102` (the UI offers only what the server accepts) requires, and `week_close.py` closes a week only after every open rescue window of an unrescued miss, so a claim on a closed week is always refused. SO-A's two notes hold (the locked gate at rescue.ts:51, the unknown 409 to Retry path in `lib/api/rescue.ts` with its row in `refusal.test.ts`). SO-B's other notes hold (rules.ts mirrors settings.py with a drift test; weekProgress at verdict.ts:145-153 counts rescued and a submitted rescue of the member's miss; the cache write in queries.ts). The test lens's notes hold (TodayScreen.test.tsx:490 waits for the call before the Today week renders; rescue.test.ts:115-124 leaves planned out of the isOpenRescue table).

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/rescue/rescue.ts:44 | rescueOfferFor ignores the week status, so a closed week keeps offering every unrescued miss on Today, Plan week and the screen, though close waits out every rescue window and any claim must fail
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/rescue/RescueScreen.tsx:63 | The accepted lead line keeps saying the rescue is under way once the rescue row is submitted, verified or missed; it does not follow the row state
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:600 | The offer key goes to the partner only while SPEC AC-5.5 and the push copy say both members; a spec divergence decided unattended that needs David to read it
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/rescue/rescue.ts:47 | A rescued original whose rescue row is missing from the loaded week reads not open to rescue; an edge case where only the wording is wrong
- RT5 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/rescue/refusal.ts:15 | claimFailure has no direct test; an unknown 409 code, a 404 on the claim and a shape error are never asserted, only the named refusals, network and 503
- RT6 | NOTE | fixed | - | af-reviewer | test | apps/mobile/features/checkin/verdict.test.ts:189 | The never-counts-the-rescue-row test is close to tautological since weekProgress reads only plan.sessions; the F-m1 control above it is the one that guards
- RT7 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/features/plan/SessionRow.tsx:154 | A missed row says Being rescued whenever a rescue row exists, even when that row was itself missed or ended unverified, so the copy can go stale
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/planning.ts:35 | asWeek does not validate rescues; a non-array value would throw in the rescue rules, low risk since the server always sends a list
- RT9 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/verdict.ts:139 | Progress counts rescued sessions but not a rescue row awaiting the missed member verdict, so the waiting count ignores it and the week can look short
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/rescue/rescue.ts:36 | With no miss time in the contract an expired offer stays up until the server answers window_closed; documented, the refusal copy is in place
- RT11 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/rescue/RescueRowItem.tsx:46 | Start on a rescue row needs a locked week; it holds while close waits for rescue rows, but no test pins a claim made after the week's last day
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/rescue/rules.ts:11 | necessity: the client mirror of the allowance and its pre-check are not strictly needed since the server refuses, but UX-SPEC row 19 justifies keeping them
- RT13 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/rescue/rescue.ts:11 | An expired offer still shows a Take key and the server refuses it with window_closed; a documented plan assumption
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/i18n/da.ts:1 | The Danish rescue copy awaits David's read; a manual criterion this review cannot certify
- RT15 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/features/rescue/RescueScreen.tsx:190 | A missing or empty session id would leave the screen loading forever; the dynamic route never matches an empty segment, and the landed verify screen reads its id the same way
- RT16 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/rescue/RescueScreen.tsx:236 | Timezone and partner name come from the current pact, not the session's pact; harmless with one active pact, an unchecked assumption
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/rescue/rescue.ts:51 | In a still-locked week an offer stays up after its 24-hour window until the server refuses with window_closed; W8 decisions 4 and 10 accept it pending a missed_at field
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/SessionRow.tsx:163 | The no-rescues-left line is the only new rescue line in SessionRow without a testID; the Plan test finds it by text
- RT19 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/rescue/RescueScreen.tsx:160 | The screen's week-error branch and its week-stale branch have no test; only week loading and week offline are asserted
- RT20 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/today/TodayScreen.test.tsx:490 | The closed-week Today case waits for the week call rather than its rendered offers, so it could pass early; the recorded control did fail without the fix
- RT21 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/rescue/rescue.test.ts:117 | The isOpenRescue table leaves out planned, which the function treats as open; the screen tests cover planned only through isRescueUnderWay
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/pact/PactProfileScreen.tsx:156 | PactProfileScreen was not in the plan file list; the changes log records it as a rework deviation, the third WeekProgress caller, inside mobile ownership
- RT23 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/rescue/rescue.ts:67 | Offers are hidden once the week is no longer locked; a documented rework choice the plan did not state
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/rescue/rescue.ts:44 | Offers show only in a locked week, matching AGENTS.md; taken as intended, since the lock precedes any miss
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/rescue.ts:36 | An unknown 409 code falls to a generic conflict, which offers Retry; low impact while the code list matches the API
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/rescue/rules.ts:8 | The 24-hour window and allowance of 1 mirror settings.py, guarded by the drift test; the values match today
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/verdict.ts:145 | weekProgress counts rescued as verified and a submitted rescue of the member's miss as waiting; agrees with rescue.py and week close, no double count
- RT28 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/features/rescue/rescue.ts:42 | necessity: the locked pre-check is optional; dismissed, it is the round-1 major fix the mobile convention requires, and the server always refuses a claim on a closed week
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/rescue/queries.ts:25 | After a claim the rescue row is cached under its own key and the plan queries are invalidated; it reads back the same from week.rescues

## Re-review 2

Work list: round 1's F-M1 and F-m1 to F-m5 (RT1, RT2, RT5, RT7, RT9, RT11), plus RT6. Each was checked against the tree after rework round 2:

- RT1 (F-M1) fixed: `apps/mobile/features/rescue/rescue.ts:51` gates on `week.status !== 'locked'` after the accepted check; tests at `RescueScreen.test.tsx:227` (closed week, both statuses), `TodayScreen.test.tsx:480-499` (week before closed and locked) and the Plan week closed-week case; negative control recorded (9 of 219 fail).
- RT2 (F-m1) fixed: the lead line at `RescueScreen.tsx:64-68` renders only while `isRescueUnderWay(row)` (planned, due, live, `rescue.ts:79-81`); control fails 5 of 42.
- RT5 (F-m3) fixed: `features/rescue/refusal.test.ts` tables `claimFailure` over every `RescueErrorKind` with a completeness guard, plus an unknown 409, a 404 and a shape error.
- RT6 fixed: `verdict.test.ts:205-213` now passes `w.rescues` into `weekProgress`, so it exercises the rescues argument.
- RT7 (F-m2) fixed: `SessionRow.tsx` shows "Being rescued." only when `rescueRow` is present and `isOpenRescue(rescueRow)`; control fails 1 of 64.
- RT9 (F-m4) fixed: `verdict.ts:145-153` adds submitted rescue rows of the plan's own misses to waiting; all three `WeekProgress` callers pass `week.rescues` (Plan, Today, `PactProfileScreen.tsx:156`); control fails 2 of 139.
- RT11 (F-m5) fixed: `RescueScreen.test.tsx:264-277` starts a Monday rescue row of a Sunday miss in a still-locked week through `startSession`.

New in round 2: one confirmed minor (RT19, F-m6), NOTE rows RT16 to RT18 and RT20 to RT29, and two dismissed claims (RT15, RT28). Five checks: 1 plan coverage, every step still `[x]` with files, and the rework table maps each finding to files; 2 research fidelity, unchanged patterns, the reviewed commit still equals research's; 3 conventions, the AGENTS.md:102 rule now holds, AGENTS.md and DECISIONS (decisions 10 and 11) updated with the code; 4 validation, the changes log records `node scripts/check.mjs` exit 0 (18 of 18, mobile 1162/0) with four negative controls, re-run here in part (below); 5 scope, the one new file outside the plan (`PactProfileScreen.tsx`) is a documented deviation inside apps/mobile, and nothing under services, packages, infra or apps/web changed.

### Re-review 2 status

✅ Complete

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- `rescuesUsed(week)` takes no rescuer id — Rationale: the allowance is per pact week whoever claims (changes log §Additional or Deviating Changes).
- `claimFailure` instead of `rescueRefusalKey`, and three planned refusal keys dropped — Rationale: an unrendered key fails the catalogue test.
- Added `features/rescue/RescueRowItem.tsx` (Step 4.5) — Rationale: one rescue-row rule in one place; `SessionRow` would show an empty label and Move.
- Catalogue key names differ from the plan's list, and the screen has more states than planned — Rationale: catalogue test and UX-SPEC 5.
- The W8 section sits before `## David's decisions` — Rationale: the file's convention.
- Rework 2: `features/pact/PactProfileScreen.tsx` changed though the plan did not list it — Rationale: the third `WeekProgress` caller, needed for F-m4.
- Rework 2: no new copy key; a closed week reuses `rescue.notOpen` — Rationale: catalogue test, and the row's VerdictLine already says the state.

## Outstanding (not findings)

- The Danish copy of the `rescue` block — pending David's read (changes log §Manual verification).
- The flow end to end on a device or simulator against the local compose API with synthetic users — pending human verification.
- W8 decision 2 (offer to the partner only, SPEC AC-5.5 says both) — for David to confirm.

## Validation Re-run (if performed)

- `npx jest --ci features/rescue features/checkin features/today features/plan features/verify features/pact lib/api/rescue lib/i18n components/CameraLivePill.routes components/modal-guard` (from `apps/mobile`) — pass, 28 suites, 552/0
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm run lint -w @cotraining/mobile` (`--max-warnings 0`) — pass
- `git diff --cached --stat dabbfb1 -- services packages infra apps/web` — empty (scope held)
- `node scripts/check.mjs` not re-run here (its pytest step shares the compose Postgres with a parallel slice); the changes log records exit 0, 18 of 18 steps, with the slice staged after rework round 2.

## Follow-Up Work

### Deferred from scope (planned)

- `missed_at` and a rescue deadline on `SessionResponse` — Source: plan §Out of Scope (API slice).
- A list endpoint for offers and verdicts — Source: plan §Out of Scope.

### Discovered during review (new)

- Tests for the screen's `rescue-week-error` and `rescue-week-stale` states (F-m6, RT19) — Reason: test lens, round 2, Severity: Minor.
- A testID on SessionRow's no-rescues-left line and `planned` in the `isOpenRescue` table (RT18, RT21) — Reason: zero-context and test lens notes, Severity: Minor at most.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
