<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-manual-checkin-mobile | agent: review:wp5-manual-checkin-mobile -->
# Review: wp5-manual-checkin-mobile (the mobile half of cotraining-D8's manual loop)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-manual-checkin-mobile-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp5-manual-checkin-mobile-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp5-manual-checkin-mobile-research.md`
**Reviewed at commit:** b9eac95f51af99fd04e0e2f012ac1a6ff090b5b0 (the slice is staged on top, uncommitted)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Round 2. The rework closed all six findings from round 1 (F-M1 and F-m1 to F-m5), and I checked each fix against the code; see `## Re-review 2`. No member raised a BLOCK or a REQUEST_CHANGES. Three new Minor findings stand. One is a wording edge on the verify view. The other two are test gaps. None of them stops the goal of the slice. My own re-run is green: lint, typecheck, the mobile suite (65 suites, 975 tests) and `node scripts/check.mjs`. The first `check.mjs` run failed one test in a file this slice does not touch; the second run passed all 18 steps (see Validation Re-run).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m6 (RT17):** The verify view shows "Approves automatically at (time) unless you dispute it" after that time has passed — `apps/mobile/features/verify/VerifyScreen.tsx:204,234` — Confidence: 85/100. `approvesAt` is set from the status alone and is never compared with `now`. Once the window closes, `canVerify` (line 63) takes the keys away, but the line still shows a past time and invites a dispute the screen no longer offers. The hosted tick has no database yet (W7 check-in-mobile decision 12), so this state can happen today. Suggested fix: show the line only while `now` is before `approvesAt`, and otherwise say the session is waiting for the tick.
- **F-m7 (RT23):** The trimmed dispute reason is not tested — `apps/mobile/features/verify/VerifyScreen.test.tsx:171` — Confidence: 80/100. `VerifyScreen.tsx:72` sends `reason.trim()`, but both tests that send a reason type `synthetic reason` with no spaces around it (lines 171 and 279), so removing the trim fails no test. W7 check-in-mobile decision 7 records the trim as behaviour.
- **F-m8 (RT24):** No test reaches the offline branch of the pact profile's This week section — `apps/mobile/features/pact/PactProfileScreen.tsx:142` — Confidence: 80/100. `PactProfileScreen.test.tsx:300` tests the error case only. The network cases at lines 87 and 166 reject the pact list, not `getWeek`. UX-SPEC 5 lists offline as its own state.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 790, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Round 2. The rows RT1 to RT16 are round 1's, unchanged except for their status: the six findings that were fixed and re-verified now read `fixed`. No member raised a BLOCK. I checked every second-opinion claim against the code:

- `services/api/cotraining/settings.py:58,77,78,158,159` hold the mirrored numbers.
- `services/api/cotraining/app/checkin/commands.py:262` raises `not_session_owner`.
- `apps/mobile/features/plan/queries.ts:20-22` shows that `pactPlanKey` is a prefix of both week keys.

All of these claims hold, so none is dismissed. Two member findings repeat an earlier row and are counted there rather than given a new row:

- the zero-context note on `features/checkin/queries.ts:31` (an empty route parameter) is RT5;
- the zero-context note on `docs/DECISIONS.md:532` (the Danish copy awaits David's read) is RT11.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/today/TodayScreen.tsx:84 | A session started late on Sunday stays live past midnight, but Plan week shows only the current and next week and Today reads the running session from the current week only, so the owner gets no End
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/checkin/verdict.ts:143 | pendingForMe ignores the verdict window, so Today can offer Verify on a session whose window has closed, while SessionRow gates Verify on canVerify
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/checkin/CheckInPanel.tsx:101 | The under-minimum warning only moves the text from inkSoft to ink, so the line that says ending now counts as missed looks like the other labels
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/checkin/CheckInPanel.tsx:37 | The done flag is local state and never resets, so the started confirmation stays for the whole session and a later re-proof Start stays hidden until a remount
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/VerifyScreen.tsx:164 | An empty session parameter leaves the query disabled and pending, so the skeleton would show forever; the router does not produce one in practice
- RT6 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/plan/PlanScreen.test.tsx:662 | The Plan week owner control asserts verify-approve and verify-dispute are absent, but those ids never render on Plan week, so those two assertions cannot fail
- RT7 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/verify/VerifyScreen.test.tsx:251 | The already-decided conflict is tested on Approve only; Dispute shares the path but has no case where it is refused as decided and the session is read again
- RT8 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/checkin/CheckInPanel.test.tsx:169 | No test renders my own locked-week row through the real SessionRow and panel, so the props SessionRow passes to the panel are only type-checked
- RT9 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/api/checkin.test.ts:84 | The CHECKIN_CODES case loops over the mobile list itself and cannot catch a refusal code the API adds or renames; the planning precedent does the same
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/today/TodayScreen.tsx:93 | Start is not offered on Today; a running session gets a secondary key to Plan week, an open decision the plan took to keep one primary key on Today
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/i18n/da.ts:1 | The Danish checkin and verify copy was written by the implementer and still awaits David's read, as the plan's manual criteria say
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/checkin/verdict.ts:62 | A verified session with an unknown verdict source reads as unknown, in words; consistent with the server and handled
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/checkin/verdict.ts:84 | dayEndOf uses the slot's local day, the server uses scheduled_day; they differ only after a reschedule that moves one and not the other, and the server still refuses
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/verify/VerifyScreen.tsx:65 | The length check reads the raw reason and the trimmed reason is sent; safe, since trimming only shortens it, and the server stays the authority on blank
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/verdict.ts:127 | canVerify closes the window from the device clock; a skewed clock can show or hide the keys wrongly, and the server refusal maps to already decided
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/today/TodayScreen.tsx:68 | Today reads this week and last week only; a pending session from further back cannot occur within the 24 hour window
- RT17 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/VerifyScreen.tsx:234 | The approves-automatically line shows on status alone, so past the window it names a time already gone and invites a dispute while canVerify has removed the keys
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/checkin/CheckInPanel.tsx:92 | With no tick to auto-end a live session, the ends-by-itself line keeps a past time and the elapsed count grows past the session maximum; End still works
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/checkin/CheckInPanel.tsx:93 | A live session without started_at shows zero minutes so far and the below-minimum warning; only the running-since line is guarded on started_at
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/VerifyScreen.tsx:202 | The owner name and timezone come from the current pact, not the session pact, so a deep link to an earlier pact session would show the current partner
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/VerifyScreen.tsx:40 | window_closed reads as already decided while the verdict line still says waiting for a verdict, until a tick processes the closed window
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-27/wp5-manual-checkin-mobile-changes.md:146 | The manual criteria, the Danish copy read and the device check against the local API, still await a person; listed under Outstanding
- RT23 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/verify/VerifyScreen.test.tsx:171 | The dispute reason is sent trimmed, but every test types a reason with no blanks around it, so dropping the trim fails no test
- RT24 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.tsx:142 | The offline branch of the pact profile This week section is reached by no test; only the non-network week error is tested
- RT25 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/checkin/CheckInPanel.test.tsx:88 | Expected times are fixed text for Europe/Copenhagen and da; deterministic because both are passed in, but a timezone fixture change needs edits
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/checkin/rules.ts:6 | The mirrored limits match settings.py and stay in step only through rules.test.ts, which check.mjs runs on every slice
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/checkin.ts:67 | The server can also refuse with not_session_owner, which falls to the generic conflict kind; the UI never offers owner-only actions to the other member
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/checkin/queries.ts:36 | Invalidating the pact plan key refreshes every cached week, since it is a prefix of both the current-week and the dated-week keys; holds
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/verdict.ts:55 | necessity: the rescued verdict and the unknown fallback widen the verdict union past the five named states; each maps to a real server status, cheap to keep
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/rules.ts:19 | The mirrored settings match settings.py and the drift test guards them; no action

## Lower-confidence notes (below report threshold)

Confidence 50–79: listed for the record, not filed as findings. (Confidence < 50 is omitted.)

- RT5 empty route parameter — `apps/mobile/features/verify/VerifyScreen.tsx:164` — Confidence: 55/100 — expo-router does not produce an empty `[session]` segment.
- RT8 and RT9 test-coverage notes — see the rows above — Confidence: 60/100 — gaps against a precedent the plan accepted, not defects.
- RT18, RT19 and RT21: wording edges while no tick runs — `apps/mobile/features/checkin/CheckInPanel.tsx:92-93`, `apps/mobile/features/verify/VerifyScreen.tsx:40` — Confidence: 60/100 — real but cosmetic. RT19 needs a live session without `started_at`, which the server does not produce.
- RT20 session of an earlier pact — `apps/mobile/features/verify/VerifyScreen.tsx:202` — Confidence: 50/100 — needs a deep link to an old session. No screen in the app links to one.
- A flaky `InviteEntryScreen.test.tsx` case ("shows a skeleton while the pact is loading") — Confidence: 55/100 — it failed once inside `check.mjs` and passed alone and on the next full run. The slice does not touch that file. The slice did make the suite 168 tests larger, which adds load under jest. If it fails again, it is a new case for a flake fix.

## Documented Deviations (not findings)

- `REPROOF_LIMIT` mirrored in `features/checkin/rules.ts` and drift-tested — Rationale: `canStart` needs the limit (changes log, Additional or Deviating Changes).
- Extra pure helpers `elapsedMinutes`, `autoEndAt` and `isBeforeSlot` — Rationale: testable without a clock.
- `VerdictLine` takes `prefix` instead of `tz` — Rationale: Today and the profile show the line without a row around it.
- Verify view has no `checkin.noPhoto` line, relies on `canVerify` alone, and sends the dispute reason trimmed — Rationale: recorded in the changes log and in W7 check-in-mobile decision 7.
- Test-only harness changes (`mockRouter`, `retryDelay: 0`) and one assertion line added to `CameraLivePill.routes.test.tsx` — Rationale: needed by the new cases; no existing assertion changed.
- The owner negative control on Today and Plan week bites only when the surface's own owner term is removed — Rationale: each surface is defended twice; documented in the log.
- Rework 2: Today mounts `CheckInPanel` with secondary keys for my session still live in the week before. This extends W7 check-in-mobile decision 4, which put Start on Plan week only — Rationale: Plan week no longer shows that week; the keys are secondary, so AC-8.3's one primary key holds (recorded in DECISIONS decision 4).
- Rework 2: the warning is bold ink at body size, not `warning-solid` — Rationale: ink on the page is a tested contrast pair.

## Outstanding (not findings)

- The Danish copy of the `checkin` and `verify` blocks reads natively — pending David's read (changes log, Manual verification).
- A device run of Start, End and the verify view against the local API, with the camera-live pill unaffected — pending David (no agent runs `eas`).
- The hosted tick still has no database login (W7 check-in decision 14), so hosted sessions are neither auto-approved nor missed until an `infra/` slice adds one. RT17, RT18 and RT21 are the visible side of this.

## Validation Re-run (if performed)

Run in the worktree, with the commands from the repository's CLAUDE.md:

- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm test -w @cotraining/mobile` — pass, 65 suites and 975 tests, which matches the changes log
- `node scripts/check.mjs` (the slice staged), first run — exit 1: `mobile test` failed 1 of 975 tests, in `features/pact/InviteEntryScreen.test.tsx`, a file the slice does not touch. The other 17 steps passed. That suite passed alone (15 of 15).
- `node scripts/check.mjs`, second run — exit 0, "all 18 steps ok (--fast)", 975 of 975 tests.

Plan coverage: every step from 0.1 to 7.5 and every Rework 2 row is `[x]` in the log's Plan step status, each with a file. Scope: the staged paths are only `apps/mobile/**` and `docs/DECISIONS.md`, which gains 19 lines and loses none. The untracked paths are the five tracking files. Nothing is under `services/`, `packages/`, `infra/` or `apps/web/`.

## Re-review 2

Round 2 reads the tree after `## Rework 2` of the changes log. I checked each round-1 finding against the code:

- **F-M1 (RT1), fixed.** `TodayScreen.tsx` computes `runningBefore = myLiveSession(previous.data, myId)` (verdict.ts:168). It mounts `CheckInPanel` for that session with `secondary` (`today-running-before`). `canEnd` depends only on owner and `live` (verdict.ts:108), so End shows whatever the previous week's status is. The new Today test and its negative control are recorded in the log. My suite run includes them.
- **F-m1 (RT2), fixed.** `pendingForMe(weeks, myId, now)` filters through `canVerify` (verdict.ts:149-156), and Today passes `useNow()`.
- **F-m2 (RT3), fixed.** `styles.warn` is body size, weight 700, in ink (CheckInPanel.tsx:125).
- **F-m3 (RT4), fixed.** `done` comes from `accepted.from === session.status` (CheckInPanel.tsx:53-54), so the confirmation goes once the status moves on.
- **F-m4 (RT6), fixed.** `PlanScreen.test.tsx:664` asserts that the only `plan-verify-` key is the partner's.
- **F-m5 (RT7), fixed.** `VerifyScreen.test.tsx:267` runs Dispute over `terminal_state`, `illegal_transition` and `window_closed`, and checks the re-read.

The new findings are RT17 to RT30. Three are SUGGEST (F-m6 to F-m8), and the rest are NOTE.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- An API list of sessions awaiting my verdict — Source: research Alternative C, plan Out of Scope.
- Rescue (AC-5.6), the streak visual, and the camera loop on `/session/*` — Source: plan Out of Scope.

### Discovered during review (new)

- A test comparing `CHECKIN_CODES` with the API's refusal enums — Reason: RT9; it would catch a code the API adds or renames. Severity: NOTE.
- F-m6 to F-m8 (RT17, RT23, RT24) — Reason: confirmed Minor findings in round 2. They are small, contained in this slice's own files, and can go into a short rework before the land or into the next slice that touches `features/verify`. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
