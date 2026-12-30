<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r2 | agent: review:wp9-retract-and-retention-mobile-r2 -->
# Review: wp9-retract-and-retention-mobile round 2 (Settings data section, confirmed on main ea24027)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp9-retract-and-retention-mobile-r2-plan.md` (round 1's contract: `.rpi-tracking/plans/2026-12-29/wp9-retract-and-retention-mobile-plan.md`)
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp9-retract-and-retention-mobile-r2-changes.md` (round 1: `.rpi-tracking/changes/2026-12-29/wp9-retract-and-retention-mobile-changes.md`)
**Research:** `.rpi-tracking/research/2026-12-30/wp9-retract-and-retention-mobile-r2-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (HEAD, with round 1, round 2 and rework 1 staged on top; worktree C:/dev/af-wt/wp9-retract-and-retention-mobile-r2 of the external repository C:/dev/cotraining)
**Review date:** 2026-12-30

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 5

Re-review 2 (after rework 1). Rework 1's three work items hold: Keep is disabled while the deletion runs (RT1), and DECISIONS W11 items 12 and 7 now say what RT2 and RT3 asked (all three `fixed`). But the team found a second way to lose the sign-out after an accepted deletion, of the same kind as RT1: the sign-out sits on the per-call `onSuccess` of `mutate`, which TanStack Query skips once the panel has unmounted, and Settings is a root Stack screen that the back gesture or the Android back button pops while the DELETE is in flight (F-M2, RT10 and RT11). The fix is small and inside the slice (`features/account/queries.ts`, the panel and its test), so the default applies: fix now. The binding check (`node scripts/check.mjs` exit 0) is still owed on the final tree; rework 2 changes code, so it re-runs anyway.

Commands come from the worktree's `CLAUDE.md`; the rpi skills, `SKILLS.lock.json` and the platform scripts were read in the platform checkout (C:/dev/AgentFabrikken/AgentFabrikken).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- **F-M2 (RT10, RT11):** the sign-out after an accepted deletion is lost when the panel unmounts before the 202 arrives — `apps/mobile/features/account/DeleteAccountPanel.tsx:67` (`erase.mutate(undefined, { onSuccess: () => void signOut() })`), `apps/mobile/features/account/queries.ts:13-15` (the hook's `useMutation` has no `onSuccess`) — Confidence: 90/100
  - Why: check #2/#5, raised by the zero-context reviewer and second opinion B and verified by the lead. In the installed TanStack Query 5.108.9, `MutationObserver.onUnsubscribe` removes the observer from the mutation when the last listener goes (`node_modules/@tanstack/query-core/build/modern/mutationObserver.js:74-76`), and `#notify` runs the per-call `onSuccess` only `if (mutateOptions && this.hasListeners())` (`:155-168`). The request itself keeps running, and the server accepts it: `delete_me` revokes every refresh token (`services/api/cotraining/http/me.py:219-237`). Settings is a root Stack screen (`apps/mobile/app/_layout.tsx:42`), so the back gesture or Android back pops it while Delete shows busy; nothing blocks navigation. The member then never sees the sign-out the panel promises (its header, `DeleteAccountPanel.tsx:5`, and DECISIONS W11 item 6); their next authed call ends in the `auth.error.expired` notice, the path item 7 accepts only for a 202 lost on the network. The member gets no word that the deletion was accepted. Rework 1 closed the Keep path (RT1) but left the same callback on a second path.
  - Recommended action: `/rpi-implement`: move the sign-out to the hook's own `onSuccess` in `useRequestErasure` (`queries.ts`), which the mutation runs whether or not an observer is attached, and drop the per-call one. Add a test that holds the DELETE pending, unmounts the panel, resolves the 202 and expects one sign-out, with a negative control that fails on the current code (RT13). Update the panel's header comment and, if its wording no longer holds, DECISIONS W11 item 6 ("the panel calls the session's signOut once") and item 12. Re-run `node scripts/check.mjs` alone (no other CoTraining DB-test run active) to exit 0.

### Minor

- **F-m3 (RT12):** put the sign-out at hook level in `useRequestErasure` — `apps/mobile/features/account/queries.ts:13` — Confidence: 90/100. This is F-M2's fix, listed so the work list names the file.
- **F-m4 (RT13):** no test unmounts the panel while the deletion is pending and then resolves it — `apps/mobile/features/account/DeleteAccountPanel.test.tsx:98` — Confidence: 95/100. The test F-M2 needs.
- **F-m5 (RT14):** the busy case checks `accessibilityState` but never presses Delete again while pending to show that one request is sent — `apps/mobile/features/account/DeleteAccountPanel.test.tsx:98` — Confidence: 80/100. `ActionButton` disables on `busy` (`features/auth/ui.tsx:33,39`), so this hardens a test rather than closing a gap in the code.
- **F-m6 (RT20):** the RT1 negative control fails at the disabled-state assertion, so it proves the prop, not the lost sign-out — `apps/mobile/features/account/DeleteAccountPanel.test.tsx:115` — Confidence: 80/100. Acceptable as it stands; the unmount test of F-M2 is where a behavioural control belongs.
- **F-m7 (RT21):** no refusal case presses Delete a second time to show that the header's "the member can press again" holds — `apps/mobile/features/account/DeleteAccountPanel.test.tsx:132` — Confidence: 80/100.

### Fixed in rework 1 (verified in re-review 2)

- **F-M1 (RT1):** fixed. Keep takes `disabled={erase.isPending}` (`DeleteAccountPanel.tsx:56`), the header says why (`:7-8`), and the new case holds the DELETE pending, shows Keep disabled, presses it, resolves the 202 and expects one sign-out (`DeleteAccountPanel.test.tsx:109-125`). The changes log records the control red before the fix (1 failed, 9 passed) and 10 of 10 after; the lead's targeted run passes (below).
- **F-m1 (RT2):** fixed. Item 12 (`docs/DECISIONS.md:914`) now states the check results, before and after the fix.
- **F-m2 (RT3):** fixed. Item 7 (`docs/DECISIONS.md:908`) carries **VERIFY (David).**

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, opus (assumed) implementer)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 77, pinned always) ran; security dropped (no critical path).
Findings log: written

Round 1 of this review: the team saw only round 2's four files, so the lead covered round 1's code itself, with the test lens (rows RT1 to RT9 below; their statuses are updated for round 2, nothing else). Round 2 (re-review after rework 1): the team saw the rework's files, `DeleteAccountPanel.tsx`, its test and `docs/DECISIONS.md`, plus the tracking files.

Lead's verification of round 2's team: RT10 and RT11 are the same defect, confirmed against the installed `mutationObserver.js:74-76,155-168` and the root Stack route at `app/_layout.tsx:42`. The fidelity check's one unmet requirement (check.mjs exit 0 after the fix) is confirmed: the changes log's two post-fix runs failed in pytest `tests/db` on the shared Postgres (`setting the password of role ct_owner failed`), and at this review two other `pytest.exe` processes were running, so the lead did not start a third DB-test run. It is a documented blocker on a `[?]` step, so it sits under Outstanding, and rework 2 re-runs the check anyway. Dismissed: RT18, because the task asks for one line in the slice's DECISIONS section and item 12 is one line, and RT2 asked for the check results in it; RT25, because the router declares 503 on every route (`services/api/cotraining/http/me.py:34-38`, "Reachable on every route"), so the comment in `lib/api/account.ts:10` holds for delete as well. RT23's claim that the mutate-level `onSuccess` still fires holds only while the panel stays mounted; RT10 is the case where it does not.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | lead | apps/mobile/features/account/DeleteAccountPanel.tsx:175 | Keep stays pressable while the deletion is in flight; its reset detaches the mutation, so the 202 never signs out and the member reads the closed panel as the account kept
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | docs/DECISIONS.md:914 | Item 12 says check.mjs ran but not that it passed; state the result so the record carries the evidence and not only the action
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | docs/DECISIONS.md:908 | Item 7 accepts that a lost 202 signs out with the expired notice while the account is being deleted, a member-visible choice with no VERIFY David marker unlike items 2 and 3
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:905 | Item 3 says AC-9.2 holds at the API only, not end to end in the app, until the file adapter and a new development build, both David's decisions
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:910 | The Settings negative control narrows to push words and Screen 24 retract is not built although the slice is named retract-and-retention; both are explained
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:906 | Within 30 days is a target, not a guarantee; the confirmation copy states it plainly, so David and counsel read the exact strings before release
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:914 | The round-2 line does not record the check result; the changes log carries exit 0
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp9-retract-and-retention-mobile-r2-changes.md:1 | Round 2 research, plan and changes files are untracked, not staged; the main session stages tracking files with the commit
- RT9 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/features/account/DownloadDataPanel.tsx:234 | The ready or expired state is computed only on render, so a panel left open past expires_at keeps showing ready until something re-renders it
- RT10 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | apps/mobile/features/account/DeleteAccountPanel.tsx:67 | Sign-out is a per-call mutate onSuccess, which TanStack v5 skips once the observer unmounts; leaving Settings before the 202 skips sign-out though erasure was requested
- RT11 | REQUEST_CHANGES | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/account/DeleteAccountPanel.tsx:64 | Sign-out rides on the per-call onSuccess of mutate, skipped if the panel unmounts first by back navigation, so a 202 then never signs out; same failure as RT1 by another path
- RT12 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/account/queries.ts:13 | Put the sign-out in the hook-level onSuccess of useRequestErasure, which fires after unmount, and add a test that unmounts mid-request
- RT13 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/account/DeleteAccountPanel.test.tsx:98 | No test unmounts the panel while the request is pending and then resolves it, so the navigate-away case is unguarded; the RT1 test covers only Keep
- RT14 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/account/DeleteAccountPanel.test.tsx:98 | The busy test checks the accessibility state but never presses Delete a second time while pending to prove only one request is sent
- RT15 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/account/DeleteAccountPanel.tsx:37 | After success the panel returns null and relies on signOut to change the screen; if signOut is skipped, Settings shows no delete row and no hint that deletion is pending
- RT16 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:910 | Item 12 records the tests/db pytest steps as failing on a shared Postgres after the fix; the full check still has to be re-run green before landing
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:914 | Verification is not met after the RT1 fix: the post-fix pytest tests/db run failed on contention, so check.mjs must be re-run alone before landing
- RT18 | SUGGEST | dismissed | - | af-crosscheck | fidelity | docs/DECISIONS.md:914 | Item 12 is a very long paragraph that records the review defect and the check status; consider moving the check status into the changes log only
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/account/DeleteAccountPanel.tsx:56 | The RT1 fix, Keep disabled while pending, matches the header comment at line 7 and its test
- RT20 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/account/DeleteAccountPanel.test.tsx:115 | The RT1 negative control fails at the disabled-state check, so it proves the prop and not the lost sign-out; acceptable while Keep is disabled
- RT21 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/account/DeleteAccountPanel.test.tsx:132 | No refusal case presses Delete a second time to show that a second request is sent, as the component header promises
- RT22 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/account/DeleteAccountPanel.test.tsx:87 | Sends once is shown with a single press; double-tap protection rests on the busy state, covered through accessibilityState only
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/account/DeleteAccountPanel.tsx:56 | Keep is disabled while pending, so reset cannot detach the mutation before onSuccess calls signOut; holds while the panel stays mounted
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:914 | Item 12 says the full check passed before the RT1 fix and failed after it only in the tests/db steps on the shared Postgres; a green re-run is owed
- RT25 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | apps/mobile/features/account/DeleteAccountPanel.tsx:38 | The delete route documents only 202 and 404, so the panel's 503 mapping is over-handling and the account.ts comment on 503 holds only for export
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:914 | The round-2 line records check.mjs red on tests/db after the fix and defers a re-run; the landing needs that clean run on the final tree
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/account/DeleteAccountPanel.tsx:56 | necessity: the reset in Keep is now reachable only when idle, so it only clears a shown refusal; it is still needed for that, so keep it

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The export panel does not re-evaluate expiry over time (RT9) — `apps/mobile/features/account/DownloadDataPanel.tsx:234` — Confidence: 60/100 — the TTL is 24 hours, so a screen left open that long is rare; Open has no adapter yet, and the file route answers 404 for an expired export, which the panel maps to its error line.

## Documented Deviations (not findings)

- The catalogue block is `accountData`, not `account` — Rationale: `da.ts` already has a top-level `account` block for the account bar (round 1 changes log, Additional or Deviating Changes; DECISIONS W11 item 5).
- "e-mailadresse" / "email address" instead of a bare "address" — Rationale: W10 item 12, the freed address is the sign-in email (round 1 changes log).
- `accountData.intro` rendered and `testID="settings-data"` added — Rationale: the catalogue test fails on an unused key, and the testID proves the section is absent while loading (round 1 changes log).
- Round 2's tracking files left untracked — Rationale: the plan asked only for `docs/DECISIONS.md` to be staged (round 2 changes log).

## Outstanding (not findings)

- `node scripts/check.mjs` exit 0 on the final tree — from changes log §Blockers (Rework 1: check.mjs `[?]`; pytest `tests/db` failed twice on the shared local Postgres while other DB-test runs used it). Rework 2 re-runs it alone.
- Round 1's open decisions (W11 items 2, 3, 5, 6, 7, 10) still read as David wants — from changes log §Manual verification (pending human)
- The `accountData` copy, da and en, read by David and counsel (scope, "within 30 days", shared history) — from round 1 changes log §Manual verification
- Device check: VoiceOver and TalkBack order, focus never on Delete, the ready line spoken, largest text, da and en, on a TestFlight build — from changes log §Manual verification (W11 item 11)
- Deferring the export file opener (no `expo-file-system` / `expo-sharing`) — David, W11 item 3

## Validation Re-run (if performed)

Round 1 of this review:

- `npm test -w @cotraining/mobile -- features/account features/settings lib/api/account lib/api/http lib/i18n components/modal-guard` — pass: 11 suites, 111 tests
- `node scripts/check.mjs` (worktree root, slice staged) — fail in this re-run, environmental: steps 1 to 8 ok, then pytest 6 failed and 23 errors, all under tests/db and all one error, setting the password of role ct_owner failed (SQLSTATE XX000), from the local Postgres that other CoTraining runs were using at the same moment; check.mjs stops at the first failed step, so the mobile steps did not run here.

Re-review 2:

- `npm test -w @cotraining/mobile -- features/account features/settings lib/api/account` — pass: 7 suites, 70 tests (includes the RT1 case)
- `node scripts/check.mjs` — not re-run: two other `pytest.exe` processes were running on the machine (tasklist), and CoTraining runs one DB-test run at a time. Rework 2 changes code, so its run on the final tree is the binding one.

## Follow-Up Work

### Deferred from scope (planned)

- The export file adapter (fetch through `getExportFile` under `authed`, expo-file-system, expo-sharing, a new development build) — Source: round 2 plan §Out of Scope, DECISIONS W11 item 3
- Screen 24, retract a snap — Source: round 2 plan §Out of Scope, DECISIONS W11 item 10
- A deletion-pending read state — Source: round 2 research §Potential Next Research (W10 item 14 A1)

### Discovered during review (new)

- Keep my account while the deletion is pending (F-M1) — Reason: round 1's code was never reviewed; found by reading the panel against TanStack Query's reset semantics, Severity: major (fixed in rework 1)
- Leaving Settings while the deletion is pending (F-M2) — Reason: the team's re-review of rework 1 read the same callback against TanStack Query's unsubscribe semantics, Severity: major

## Re-review 2

Scope: rework 1's files (`DeleteAccountPanel.tsx`, `DeleteAccountPanel.test.tsx`, `docs/DECISIONS.md` items 7 and 12) and the changes log's Rework 1 section, against review round 1's work list, plus the team's findings on those files.

- Plan coverage: every rework row is `[x]` except check.mjs, `[?]` with a documented blocker (Outstanding).
- Research fidelity: unchanged; the API cross-check against `me.py` and `settings.py` on main still holds. RT25 dismissed (503 is declared on the router).
- Conventions: the fix stays inside the panel, no new dependency, no path under `services/`, `infra/` or `scripts/spikes/` (`git status`).
- Validation: targeted mobile tests pass; the full check is owed (Outstanding).
- Scope: rework 1 changed only its work list's files.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

- Review round 1: one major, F-M1 (RT1): Keep's reset detached the deletion mutation while it was in flight, so the per-call `onSuccess` that signs out never ran.
- Review round 2: one major, F-M2 (RT10, RT11): unmounting the panel while the deletion is in flight detaches the same per-call `onSuccess`, by TanStack Query's unsubscribe rather than by reset.
- Same cause, different trigger: the sign-out depends on an observer that stays attached, and rework 1 closed one way of detaching it rather than removing the dependency. Moving the sign-out to the hook-level `onSuccess` removes both triggers at once. The second cause, check.mjs red on pytest `tests/db`, is the same in both rounds and is environmental (the shared local Postgres), not the slice's.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp9-retract-and-retention-mobile-r2` (it reads this review log as its work list).
