<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp8-a11y-pass-2 | agent: review:wp8-a11y-pass-2 -->
# Review: CoTraining accessibility pass 2 (slice wp8-a11y-pass-2)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp8-a11y-pass-2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp8-a11y-pass-2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp8-a11y-pass-2-research.md`
**Reviewed at commit:** 844fb5cdee98abe31887ecf72b8c6503748dff72 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp8-a11y-pass-2 of C:/dev/cotraining)
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

Every plan step is marked done in the changes log, with a matching file. The slice stays inside its file ownership: nothing changed under services, packages, infra, scripts or apps/web, and `features/auth/ui.tsx` and `features/home` are untouched. I reran lint, typecheck and the 16 in-scope jest suites, and all are green. The three negative controls the task names are in place: two are committed tests, and three are mutation runs recorded with hashes. The fidelity check reads aligned.

Four minor findings remain, in five rows (RT1, RT2, RT3, RT6, RT7). The most substantive is RT1, a latent extra "Updated" on the recap screen. No code path at this commit reaches it, so I downgraded it from REQUEST_CHANGES. None of the four blocks landing. The landing session can tidy them, or a follow-up slice can.

Rules applied: the repository's own `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md` (STAGE-INPUT `repo`). The skill texts were read in the platform directory: `rpi-review` v1.0.8 (1e94c1dec59a) and `rpi-conventions` v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`. The preloaded `rpi-conventions` copy carries the same header. The `Agent` tool is not available to this role, so all five checks ran in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** On the recap, a week Retry can make a later background recovery of the recap say "Updated" again — `apps/mobile/features/recap/RecapScreen.tsx:144` — Confidence: 80/100
  - Why: zero-context finding, which I verified against the code. `retriedWeek` stays equal to `week.errorUpdatedAt` until the week errors again, because react-query keeps `errorUpdatedAt` after a success. `shown` falls to false while the recap holds cached data with `isError` true, then rises again when the recap recovers. That turns the message from null back to the string, so `useAnnounce` speaks it with no press. This contradicts W9 decision 2 ("never on a background refetch"). It is latent at this commit for two reasons. The app configures no `focusManager` or `onlineManager` (`lib/query-client.ts:6` is a bare `QueryClient`). And the recap screen itself runs no mutation that invalidates `pactRecapKey`. So no background refetch of the recap happens while the screen is mounted. I downgraded it from REQUEST_CHANGES to minor for that reason.
  - Recommended action: compare the week clause with the recap's own state, for example by also requiring that the recap has not errored since the retry, or by clearing the token once spoken. Add the test of RT2.
- **F-m2 (RT2):** The recap's week-Retry path, and a background error and recovery of the recap, have no announcement test — `apps/mobile/features/recap/RecapScreen.test.tsx:248` — Confidence: 85/100
  - Why: zero-context finding, which I verified. The only iOS test on the recap covers the recap-read Retry. Today has a background-refetch test for its pact, but the recap has none, so RT1 passes the suite.
  - Recommended action: add both tests beside the existing one.
- **F-m3 (RT3):** The test named "keeps the day in every zone" varies no zone — `apps/mobile/features/plan/week.test.ts:176` — Confidence: 90/100
  - Why: zero-context finding, which I verified. The test formats one date under the process zone. `weekdayLongText` always formats with `timeZone: 'UTC'`, so a zone bug could not make this test fail.
  - Recommended action: run it under a far-off zone, or rename it to what it shows.
- **F-m4 (RT6, RT7):** The iOS platform replacement and the announce spy are restored only at the end of the test body — `apps/mobile/features/today/TodayScreen.test.tsx:269`, `apps/mobile/features/plan/PlanScreen.test.tsx:100` — Confidence: 85/100
  - Why: test-lens finding, which I verified. `jest.config.js` sets no `restoreMocks`. A failing assertion therefore leaves `Platform.OS` as ios for later tests in the same file, and that turns one failure into several misleading ones. The same pattern appears in the new iOS tests of TodayStreak, StreakScreen and RecapScreen. It is harmless while the tests pass.
  - Recommended action: restore in an `afterEach`, or use try/finally.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); fidelity ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 245, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

The team reported no BLOCK, so I had no BLOCK to re-verify. I fact-checked every member claim against the tree, with these results:

- Row RT1 is confirmed but downgraded to SUGGEST: the code permits it, and nothing at this commit reaches it.
- Row RT5 is dismissed: its citation is past the end of the 146-line file. Its claim holds and stands as RT10.
- Row RT12 is dismissed, for two reasons. Its citation is past the end of the 269-line file. And its re-announce claim does not hold for Today, because a new error changes `errorUpdatedAt`, so the retry token no longer matches.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.tsx:144 | After a week Retry, a recap background error and recovery speaks Updated again with no press; latent, since no focus or online manager and no recap invalidation runs while mounted
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.test.tsx:248 | Only the recap-read Retry has an iOS announcement test; the week-read Retry path and a recap background error and recovery are untested
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/plan/week.test.ts:176 | The test named keeps the day in every zone formats one date under one zone, so a zone bug could not make it fail
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/today/TodayScreen.tsx:78 | Two announce calls in ThisWeek can speak Updated twice when both weeks recover; TodayStreak omits the isError guard the others carry, harmless but inconsistent
- RT5 | NOTE | dismissed | - | af-reviewer | zero-context | apps/mobile/features/plan/SlotPicker.tsx:391 | The day chip spoken name does not keep the visible word order in English; the citation is past the end of the file, and the claim stands as RT10
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/today/TodayScreen.test.tsx:269 | Platform OS and the announce spy are restored only at the end of the test body, so one failing assertion leaks ios into later tests
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/plan/PlanScreen.test.tsx:100 | The same unguarded restore is in the onIos helper and in the new iOS tests of RecapScreen, StreakScreen and TodayStreak
- RT8 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/today/TodayScreen.test.tsx:281 | A waitFor on a call count of one passes at the first call, so a later second announcement would go unseen
- RT9 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/recap/RecapScreen.test.tsx:155 | The recap description assertions hard-code the Danish sentences instead of composing them from the da catalogue
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/plan/SlotPicker.tsx:48 | Day chips are spoken in full but show a short form, so in English the visible text does not begin the name; W9 decision 1 records it for the device check
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/plan/SlotPicker.tsx:104 | The Danish spoken day name does not hold the visible label verbatim, a label-in-name gap for voice control documented in W9 decision 1
- RT12 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | apps/mobile/features/today/TodayScreen.tsx:733 | Retry re-announce reasoning; the citation is past the end of the file, and on Today a new error changes errorUpdatedAt so no re-announce follows
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/plan/week.ts:114 | The long day name relies on Hermes Intl locale data on the device, which jest cannot show; it belongs to the device check
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/today/TodayScreen.tsx:81 | necessity: two retry states with two announce calls in ThisWeek; one shared announce would do
- RT15 | NOTE | confirmed | - | af-reviewer | lead | .rpi-tracking/research/2026-12-28/wp8-a11y-pass-2-research.md:56 | Several research line citations do not resolve at the research commit; the plan re-checked each fact by symbol and recorded it

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. These are surfaced for the record and not filed as findings.

- Research line citations (RT15) — `.rpi-tracking/research/2026-12-28/wp8-a11y-pass-2-research.md:56` — Confidence: 60/100 — The research cites, for example, `TodayStreak.tsx:261-300` in a 74-line file, so it should not have passed its FAR gate as written. The plan caught this (plan line 12) and re-checked each fact by symbol at 844fb5c. The implementation does not rest on any unchecked claim.
- Double "Updated" on Today (RT4, RT14) — `apps/mobile/features/today/TodayScreen.tsx:83` — Confidence: 55/100 — It can happen only when both week Retries land together. The changes log says this is intended.

## Documented Deviations (not findings)

- The Retry state holds the error it answered (`errorUpdatedAt`), not the plan's boolean. Rationale: a boolean would speak again on a later background recovery, and resetting it in an effect fails lint (from changes log §Additional or Deviating Changes).
- Today's pact Retry also covers the nothing-cached error. Rationale: both Retry keys read one query.
- Label in name is weaker in English than the plan assumed. Rationale: Intl's short and long orders differ, so the test asserts containment, and W9 decision 1 records the cost.
- `useStreakWords` is exported, and the recap uses a `StreakChange` component. Rationale: one source for the chip's words.
- `testID="pact-band-words"` is on the band's word row. Rationale: RNTL's `parent` cannot reach the host row.
- Mutation 5.2 on PactBand leaves the recap green. Rationale: the recap carries its own joined name, and its own mutations (5.2b, 5.2c) fail.
- An added mutation, Step 5.4, on Today's announcement.
- The routes test asks for a header. Rationale: every route a test ends on has one.

## Outstanding (not findings)

- The mutation negative controls (Phase 5): the changes log records each one's failing line and before/after hashes. The review did not re-run them. Status: pending human verification (changes log §Manual verification).
- The VoiceOver and TalkBack pass on a TestFlight build, in Danish and English: reading order and focus, the joined names, the long day names, whether the announcements are spoken, the streak link read once, the largest text size with wrapping, measured 44 pt targets, Android live regions, switch control and keyboard focus, reduced motion, and the Danish word "Opdateret". This is David's hand step (E8-6).
- A visual comparison at the default text size against the previous build.

## Validation Re-run (if performed)

- `npm run lint -w @cotraining/mobile` — pass (exit 0, zero warnings)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm test -w @cotraining/mobile -- features/today features/plan features/streak features/recap components/PactBand.test.tsx components/motion-guard.test.ts components/CameraLivePill.routes.test.tsx features/pact/routes.test.tsx lib/i18n/catalogues.test.ts` — pass (16 suites, 366/366)
- `git diff --cached 844fb5c --stat -- services packages infra scripts apps/web` — empty (scope holds)
- `node scripts/check.mjs`: not re-run by the review. Its pytest step uses the shared local Postgres that a parallel slice is using. The changes log records it green with the slice staged (all 18 steps).

## Follow-Up Work

### Deferred from scope (planned)

- `features/home/HomeScreen.tsx` clean-up (unrouted, two unlabelled pressables). Source: plan §Out of Scope, W9 decision 4.
- A chain-level jest worker cap in `scripts/check.mjs`. Source: research §Potential Next Research.

### Discovered during review (new)

- Close RT1 with RT2's tests: tie the recap's week clause to the recap's own error state. Reason: a latent re-announcement that a future focus or online manager would expose. Severity: minor.
- Guard the iOS restores in afterEach (RT6, RT7), and make the zone test vary a zone (RT3). Severity: minor.

## Iteration Path

- ✅ Complete → review done. The user may proceed with commit and merge, but first clears the items under "Outstanding": the device check with VoiceOver and TalkBack is David's, and a merge into this client repository is David's A10 action.
