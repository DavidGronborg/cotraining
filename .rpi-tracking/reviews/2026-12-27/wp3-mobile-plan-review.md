<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: review:wp3-mobile-plan -->
# Review: wp3-mobile-plan (screen 6, Plan week, /plan)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp3-mobile-plan-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp3-mobile-plan-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp3-mobile-plan-research.md`
**Reviewed at commit:** 6b410b8502a6fefa86f06187cf7c0ecbfd2c7e67 (the slice is staged, uncommitted, in C:/dev/af-wt/wp3-mobile-plan)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

Round 2. Rework round 2 fixed round 1's one Major (RT1) and seven Minors (RT2, RT3, RT7, RT8, RT9, RT13, RT14), and the lead confirmed each fix against the code and its test. Five new Minors remain. They are row-local display polish in SessionRow, one formatter cost and one untested error branch. None of them makes the screen state something false or write something wrong, and the server refuses every request the UI should have withheld. They are carried forward under Follow-Up Work. The next slice (wp5-manual-checkin-mobile) works in the same files.

Repo rules: this is a worktree of the external repository C:/dev/cotraining. Its CLAUDE.md, AGENTS.md and apps/mobile/AGENTS.md governed check #3, and the verification command is `node scripts/check.mjs` from that CLAUDE.md. The rpi skills and SKILLS.lock.json were read in the platform. No Agent tool was available, so all five checks ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None. F-M1 (RT1) from round 1 is fixed: `PlanScreen.tsx:258` renders `plan-me-unknown` with Retry when `me` is null, and `Who.myId` is a `string`. The tests at `PlanScreen.test.tsx:189` and `:202` cover it, and the changes log records that its negative control fails.

### Minor

- **F-m8 (RT17):** A partner answer row keeps `sent` as `answered` for as long as it stays mounted. See `apps/mobile/features/plan/SessionRow.tsx:111`. Confidence: 80/100. The server's `check_reschedule` (`services/api/cotraining/domain/planning_rules.py:157`) blocks only a pending second request, so a partner may ask again after a decline. On a mounted screen that refetches, the new request then shows no Approve or Decline key. Clear `sent` when the row's `reschedule` changes.
- **F-m9 (RT18):** "Request sent" stays after the request settles and the week is refetched, and it sits next to "The move was declined". See `apps/mobile/features/plan/SessionRow.tsx:103`. Confidence: 85/100.
- **F-m10 (RT19):** The chosen `startAt` in MovePicker is never cleared when a tick drops that time from `rescheduleTargets`. Ask to move stays enabled, and the server refuses it as `new_in_past`. See `apps/mobile/features/plan/SessionRow.tsx:86`. Confidence: 85/100.
- **F-m11 (RT20):** `zoneParts` builds a new `Intl.DateTimeFormat` on every call, and `offsetAt` and `localToInstant` call it, so an open MovePicker builds several hundred formatters on each tick. See `apps/mobile/features/plan/week.ts:26`. Confidence: 80/100. Cache one formatter per zone.
- **F-m12 (RT24):** The next-week error and offline branch has no test. See `apps/mobile/features/plan/PlanScreen.tsx:218`. Confidence: 90/100. `plan-next-error` appears in no test file. Only the no-next-week and success branches are covered.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, the check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 534.5, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Round 2. Rows RT1 to RT16 are round 1's and are unchanged except for their status. A row is `fixed` only where the lead read the fix and its test in this tree:

- Row RT1: `PlanScreen.tsx:258` and tests `:189` and `:202`.
- Row RT2: `PlanScreen.tsx:200` and test `:208`.
- Row RT3: `SessionRow.tsx:111` and `queries.ts:71`.
- Row RT5, RT11 and RT14: `useNow.ts` and the fake-timer test at `PlanScreen.test.tsx:403`.
- Row RT7: `CameraLivePill.routes.test.tsx:181`.
- Row RT8: the same file at `:92` and `:213`.
- Row RT9: `PlanScreen.test.tsx:126` and `:133`.
- Row RT13: `PlanScreen.tsx:72` and test `:318`.

RT6 still holds as a NOTE: `queries.ts:40` still retries a `week_outside_pact` refusal. No member raised a BLOCK this round.

The lead checked every round-2 claim against the code, and none was dismissed:

- Row RT17: the server allows a new request after a decline (`planning_rules.py:157` checks only quota and times, and `model.py:23` blocks only a pending second request).
- Row RT20: `zoneParts` constructs its formatter inline at `week.ts:26`.
- Row RT21: no query in the app sets `refetchOnWindowFocus`, `refetchInterval` or a focus manager.
- Row RT24: no test file contains `plan-next-error`.
- Row RT29 and RT32: the constant at `rules.ts:21` is hand-copied, and the drift case in `rules.test.ts` checks it against settings.
- Row RT30: `check_reschedule` has no one-per-day rule.
- Row RT31: `PLANNING_CODES` is checked by count only.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/plan/PlanScreen.tsx:47 | With me unread, plansOf takes the first plan as the partner's, often my own; target falls to 0 and a locked week lists my sessions under the partner heading; no guard or test
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/plan/PlanScreen.tsx:185 | WeekSection renders every status other than locked as an editable planning week, including succeeded and failed, which the server treats as locked; latent
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/plan/SessionRow.tsx:152 | After a successful answer the Approve and Decline keys stay live until the refetch lands, so a second tap shows the already_answered refusal
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/week.ts:26 | Pact-zone arithmetic relies on Intl timeZone and formatToParts, proven on Node only; Hermes support is a pending device check
- RT5 | NOTE | fixed | - | af-reviewer | zero-context | apps/mobile/features/plan/PlanScreen.tsx:264 | now is read once per render, so an open screen can offer Move past a slot start; the server refuses it with its own words
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/queries.ts:40 | useWeek skips retries only for not-found; a week_outside_pact refusal is as permanent and is retried twice first
- RT7 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/components/CameraLivePill.routes.test.tsx:171 | The route-enumeration assertion does not name the plan route, so its camera-live coverage rests only on the file-system scan
- RT8 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/components/CameraLivePill.routes.test.tsx:90 | The seeded pact is pending, so the plan route renders only its inactive state in the camera-live test, never the planner
- RT9 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/plan/PlanScreen.test.tsx:124 | The test named for both skeletons covers only the pact load; rename it to match what it checks
- RT10 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/api/planning.test.ts:96 | PLANNING_CODES is checked by count only, not against the server codes, so a renamed code would read as a generic conflict
- RT11 | NOTE | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/features/plan/PlanScreen.tsx:264 | now is read once per render; the server refuses a late reschedule with slot_started and the screen shows its plain words
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/planning.ts:25 | The response guards check a few fields and trust the rest to the generated contract, acceptable for a typed client
- RT13 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/plan/PlanScreen.tsx:75 | Save always sends the default label and empty tags, so a re-save rewrites stored labels and tags; they do not round-trip
- RT14 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/plan/PlanScreen.tsx:264 | Nothing ticks now, so an open screen offers Reschedule or Answer past a slot start until it re-renders; the server refuses it
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/auth/ui.tsx:1 | Changed outside the plan file list for an optional testID on ActionButton; documented as a deviation and as W7 decision 11
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/plan/week.ts:48 | Zone arithmetic depends on Intl formatToParts under Hermes; the plan lists a device check as a manual criterion
- RT17 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/SessionRow.tsx:111 | The answer row keeps sent as answered while mounted, so a new partner request after a decline shows no Approve or Decline keys after a refetch
- RT18 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/SessionRow.tsx:103 | Request sent stays after the request settles and is refetched, shown beside the declined text until Move is pressed again
- RT19 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/SessionRow.tsx:86 | MovePicker keeps a chosen time after a tick drops it from the targets, so Ask to move stays enabled and the server refuses it as new_in_past
- RT20 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/week.ts:26 | zoneParts builds a new Intl formatter per call, so an open MovePicker builds hundreds per tick; one cached formatter per zone avoids it
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/PlanScreen.tsx:236 | No focus or interval refetch and no refresh control, so a partner plan or request shows only after a remount or my own mutation
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/PlanScreen.tsx:84 | The day choice is read from the saved plan once at mount, so a refetched newer plan is not shown and a save would replace it
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/PlanScreen.tsx:134 | A plan, move or answer refusal keeps showing after the choice changes, until the next attempt
- RT24 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/plan/PlanScreen.tsx:218 | The next-week error and offline branch with Retry has no test; only the no-next-week and success branches are covered
- RT25 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/plan/PlanScreen.test.tsx:74 | Every planning case gives plan and pact member the same target, so no test tells which source the screen counts against
- RT26 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/plan/SlotPicker.tsx:79 | The canAddSlot early return in pressDay has no test of its own; only the disabled chip is exercised
- RT27 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/plan/week.ts:25 | Pact-zone arithmetic relies on Intl formatToParts in Hermes, proven only on Node; a device check is a manual step
- RT28 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/plan/week.ts:134 | The quota counts each session latest visible request, so it can undercount after a decline and a newer request; the server stays authoritative
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/pact/rules.ts:21 | RESCHEDULES_PER_USER_PER_WEEK is hand-copied from the server setting; drift costs only a refused call, and a drift case exists
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/plan/week.ts:177 | rescheduleTargets hides days the member already trains on, a rule the server reschedule check does not have; stricter, so safe
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/planning.ts:112 | PLANNING_CODES is hand-copied with no test tying it to the server enum; a renamed code degrades to conflict
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/rules.ts:22 | The reschedule quota constant mirrors the server by hand; the server quota_exhausted refusal still arrives mapped
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/plan/useNow.ts:11 | necessity: the 15 s ticking clock is beyond the task text but backs the AC-3.4 control by withdrawing Move once a slot starts; keep it

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. Anything below 50 is left out.

- RT6, a 409 `week_outside_pact` retried twice. See `apps/mobile/features/plan/queries.ts:40`. Confidence: 75/100.
- RT10 and RT31, PLANNING_CODES checked by count only. See `apps/mobile/lib/api/planning.test.ts:96`. Confidence: 70/100.
- RT21 and RT22, no background refetch, and a planner seeded once at mount. See `apps/mobile/features/plan/PlanScreen.tsx:236` and `:84`. Confidence: 70/100. A save that replaces a newer plan needs a second device or the partner. The server takes the whole week as written.
- RT28, a quota undercount after a decline and a newer request. See `apps/mobile/features/plan/week.ts:134`. Confidence: 60/100.

## Documented Deviations (not findings)

- `features/auth/ui.tsx`: `ActionButton` takes an optional `testID`. Rationale: W7 decision 11.
- `features/plan/refusal.ts` and the extra `plan.refusal.*` and other catalogue keys. Rationale: one mapping serves two components, and UX-SPEC 5 says a missing value shows its words.
- The reschedule hooks take the pact id. Rationale: invalidation.
- Rework 2: `useRespondReschedule`'s `onSettled` fires the invalidation without awaiting it, so an accepted answer drops its keys at once (W7 decision 14). The me-unknown state reuses `pactTerms.meUnknown`, the words Today shows.
- `useNow.ts` (rework 2, F-m7). Rationale: RT14. W7 decisions 12 to 14 were added to `docs/DECISIONS.md`.

## Outstanding (not findings)

- Manual 1: Hermes `Intl` time-zone formatting on a device build. Pending human verification.
- Manual 2: the screen in da and en, and the camera-live pill visible over the expanded reschedule row, on a device. Pending human verification.
- Manual 3: changed files against the plan. Review checked this again in round 2. `git status` shows only `apps/mobile/**`, `docs/DECISIONS.md` and `.rpi-tracking/**`.
- `docs/DECISIONS.md` W7 section: the parallel slice wp5-manual-checkin-api adds its own W7 section at the same anchor. Keep both blocks when rebasing.

## Validation Re-run (if performed)

- `npm test -w @cotraining/mobile -- features/plan features/today features/pact components/CameraLivePill.routes.test.tsx components/modal-guard.test.ts lib/api`: pass, 21 suites and 326 tests (317 in round 1).
- `npm run typecheck -w @cotraining/mobile`: pass.
- `npm run lint -w @cotraining/mobile`: pass, zero warnings.
- `node scripts/check.mjs`: not re-run (it includes about 1,458 pytest cases). The changes log records exit 0 on all 18 steps with the slice staged after rework 2 (mobile 58 suites, 807 tests).

Check results:

- #1 Plan coverage: every plan step is `[x]` in the log, including the added step 5.6 and the rework-2 row.
- #2 Research fidelity: the research commit equals HEAD, so no citation has drifted. The rework kept the pure `week.ts` pattern and the Today me-unknown pattern.
- #3 Conventions: there is no Modal, the copy is in both catalogues, the tokens come from theme, and the route file only re-exports.
- #4 Validation: green and recorded. Every rework fix has a negative control that is shown to fail.
- #5 Scope: nothing changed under services, infra, apps/web or packages.

## Re-review 2

Every round-1 Major and Minor is fixed and verified against the code and its tests. The team found no BLOCK and no REQUEST_CHANGES in round 2. The five new Minors (RT17 to RT20, RT24) are polish: the server refuses every request the UI should have withheld, and nothing on screen is false about whose plan is whose.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- Check-in UI on `CheckInEntry`. Source: the task, next slice wp5-manual-checkin-mobile.
- Label and tags editing. Source: plan §Simplest Version Considered.

### Discovered during review (new)

- Reset SessionRow's local `sent` and MovePicker's `startAt` when the server state or targets change. Reason: RT17, RT18 and RT19. Severity: Minor. This suits wp5-manual-checkin-mobile, which works in SessionRow.
- Cache one `Intl.DateTimeFormat` per zone in `week.ts`. Reason: RT20. Severity: Minor.
- A PlanScreen test for the next-week error and offline branch. Reason: RT24. Severity: Minor.
- A drift test that holds PLANNING_CODES equal to the server's 409 codes. Reason: RT10 and RT31. Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
