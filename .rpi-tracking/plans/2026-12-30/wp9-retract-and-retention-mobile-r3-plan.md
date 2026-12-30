<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r3 | agent: plan:wp9-retract-and-retention-mobile-r3 -->
# Implementation Plan: wp9-retract-and-retention-mobile round 3 (sign-out independent of the panel's lifetime)

**Research:** `.rpi-tracking/research/2026-12-30/wp9-retract-and-retention-mobile-r3-research.md`
**Date:** 2026-12-30
**Task kind:** change - rework round 3 of a staged feature (STAGE-INPUT taskKind)
Recurrence verdict: DOWN - the class "a session side effect lost when the calling component unmounts or resets" goes down because the sign-out moves into the mutation's own options, which run without any attached observer, and an unmount-while-pending test fails whenever it is lost again

## Overview

Move the post-deletion sign-out from the Delete panel's per-call `mutate` callback into `useRequestErasure`'s hook-level `onSuccess`, add the four tests round 2's review asks for (RT13, RT14, RT20, RT21), and correct DECISIONS W11 items 6, 7 and 12 with a one-line round 3 record.

## Objectives

### User Requirements

- "sign-out after an accepted deletion (202) must not depend on the panel staying mounted or on a per-call mutate onSuccess. Move it to the hook-level onSuccess of useRequestErasure in features/account/queries.ts" — Source: task item 1 (review r2 F-M2, RT10/RT11/RT12)
- "make 'Keep my account' unable to detach the in-flight request (disabled while pending, or no reset while pending)" — Source: task item 1; already true (`DeleteAccountPanel.tsx:56` `disabled={erase.isPending}`, research Premise 3), kept and still tested
- "unmount the panel while the deletion is pending, then resolve it, and assert sign-out; press Delete again while pending and assert one request; a negative control that fails when the sign-out is lost (not merely the disabled prop); a refusal case that presses Delete a second time to show the retry" — Source: task item 2 (RT13, RT14, RT20, RT21)
- "item 12 states whether check.mjs passed and drops the 'no defect found' claim; item 7 ... carries a VERIFY (David) marker like items 2 and 3. Record round 3 in one line." — Source: task item 3
- "fix the open findings, nothing else"; bounds D6; no edit to `services/`, `scripts/spikes/`, `infra/` — Source: task
- "node scripts/check.mjs exits 0 with the slice staged" — Source: task, Verification

### Derived Objectives

- Item 6's "The panel calls the session's `signOut` once" becomes "The deletion hook calls it once", since the wording no longer holds — Derived from: review r2 F-M2 recommended action; research §Selected Approach, DECISIONS edits
- The panel's header comment says the hook signs out, so the panel's lifetime does not matter — Derived from: review r2 F-M2 recommended action
- The unmount test is recorded red on the round 2 code before the fix, green after — Derived from: research §Tests (RT20) and Conventions Observed (negative control recorded red in the changes log)

## Root Cause and Fix

N/A - change task. For the record: the sign-out is a per-call `mutate` option (`DeleteAccountPanel.tsx:67`), which TanStack Query 5 runs only while the observer has listeners (review r2, `mutationObserver.js:155-168`); the fix puts it in the mutation's own options (`queries.ts`), which `Mutation.execute` runs regardless of observers.

## Context

### Files this plan touches

- `apps/mobile/features/account/queries.ts` — modify: hook-level `onSuccess` in `useRequestErasure`; header comment
- `apps/mobile/features/account/DeleteAccountPanel.tsx` — modify: `erase.mutate()` with no per-call options; drop the `useSession` import and `signOut` const; header comment
- `apps/mobile/features/account/DeleteAccountPanel.test.tsx` — modify (test): add the unmount case (RT13/RT20), the second-press case (RT14), the refusal-then-retry case (RT21); header comment
- `docs/DECISIONS.md` — modify: W11 items 6, 7, 12 and one round 3 line
- `.rpi-tracking/changes/2026-12-30/wp9-retract-and-retention-mobile-r3-changes.md` — add: the implementer's changes log (red and green runs, check.mjs result)
- `apps/mobile/features/auth/ui.tsx` — read-only reference (`ActionButton` disables on `busy || disabled`, `:34-39`)
- `apps/mobile/lib/auth/session.ts` — read-only reference (`signOut`, `:306-320`)
- `node_modules/@tanstack/query-core/build/**/mutationObserver.js`, `mutation.js` — read-only reference after install (confirm the cited lines)
- `.rpi-tracking/reviews/2026-12-30/wp9-retract-and-retention-mobile-r2-review.md` — read-only (the work list)
- `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md` — read-only (commands and rules)

No other file is written. No snapshot, golden directory or generated fixture is rewritten; `npm ci` installs from the committed `package-lock.json` and does not rewrite it.

### Standards to follow

- `CLAUDE.md` (worktree) — commands (`npm ci`, `node scripts/check.mjs`), no secrets, one DB-test run at a time
- `apps/mobile/AGENTS.md` — mobile conventions (TanStack Query hooks in `features/*/queries.ts`, tests with `checkEachTest({ header: false })`, synthetic fixtures)
- `docs/DECISIONS.md` W11 — `**VERIFY (David).**` marker form as in items 2 and 3

### External dependencies

- `@tanstack/react-query` / `@tanstack/query-core` — installed version (review cites 5.108.9); no new dependency
- `@testing-library/react-native` — `render(...)` result's `unmount`, `act`, `waitFor`, `userEvent`

## Adjacent Code

- `apps/mobile/features/account/queries.ts:18-23` `useRequestExport` — same `useMutation` shape; no session side effect, does not change
- `apps/mobile/features/account/DeleteAccountPanel.tsx:37` `if (erase.isSuccess) return null` — unchanged; with `onSuccess` voiding `signOut`, `isSuccess` arrives as today
- `apps/mobile/features/account/DeleteAccountPanel.tsx:54-63` Keep (`disabled={erase.isPending}`, `reset()` then close) — unchanged; reset is reachable only when idle and still clears a shown refusal (RT27)
- `apps/mobile/features/account/DownloadDataPanel.tsx` — out of scope (RT9 note); no change
- `apps/mobile/lib/auth/session.ts:306` `signOut` — called, not changed

## Simplest Version Considered

The smallest change: add `onSuccess` to `useRequestErasure` and change line 67 to `erase.mutate()`, plus the one unmount test. This plan adds the three other tests (RT14, RT21, and naming the unmount test as RT20's behavioural control) and the DECISIONS lines because the task names each; it adds nothing else. Keep's guard is not changed (already disabled while pending).

## Implementation Checklist

### [ ] Phase 1: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 1.1: Install per `CLAUDE.md`: `npm ci` at the worktree root (and `uv sync --project services/api` for the check)
  - Why: research §Scope (no `node_modules` in the worktree)
  - Success: `node_modules/@tanstack/query-core` exists; `git -C <worktree> status --porcelain package-lock.json` is empty
  - Validation: `npm ls @tanstack/react-query -w @cotraining/mobile`
- [ ] Step 1.2: Read the installed `mutationObserver.js` (`mutate`, `#notify`) and `mutation.js` (`execute`) and record in the changes log that per-call callbacks need listeners and the mutation's own `options.onSuccess` does not
  - Why: research §Scope Assumptions (re-check the review's citation after install)
  - Success: the changes log quotes the two guarded calls with their lines
  - Validation: (manual verification)
- [ ] Step 1.3: Add to `apps/mobile/features/account/DeleteAccountPanel.test.tsx` the unmount case: `mocked.mockReturnValue(new Promise((resolve) => (answer = resolve)))`; `const view = await render(<DeleteAccountPanel />, { wrapper })`; open; press `account-delete-confirm`; wait for busy; `view.unmount()`; `await act(async () => answer({ erasure_request_id: REQUEST_ID }))`; `await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1))`; `expect(mocked).toHaveBeenCalledTimes(1)`. Name it "signs out after the 202 even when the panel has gone (review RT10, RT13)"
  - Why: task item 2 (RT13); research §Tests
  - Success: the test exists and asserts only the sign-out and the one request after unmount, not a prop
  - Validation: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel`
- [ ] Step 1.4: Run the file on the round 2 code and record the unmount case RED in the changes log (the `waitFor` on `signOut` times out). This is RT20's negative control: it fails through the lost sign-out
  - Why: task item 2 (RT20); research §Tests
  - Success: exactly the new unmount case fails, with `signOut` called 0 times; every other case passes
  - Validation: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel`
- [ ] Step 1.5: Add the second-press case: hold the request pending, open, press Delete, wait for busy, press `account-delete-confirm` again, `expect(mocked).toHaveBeenCalledTimes(1)`, then resolve inside `act` and `waitFor` `signOut` once. Name it "a second press while it runs sends nothing more (review RT14)"
  - Why: task item 2 (RT14); research §Tests
  - Success: the case passes on the round 2 code too (a characterisation of `ActionButton`'s busy-disable); recorded as such
  - Validation: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel`
- [ ] Step 1.6: Add the refusal-then-retry case: `mocked.mockRejectedValueOnce(new ApiError('network', 'no answer'))` then the default resolved value from `beforeEach`; open; press Delete; `waitFor` the offline line; `expect(signOut).not.toHaveBeenCalled()`; press Delete again; `waitFor` `signOut` once; `expect(mocked).toHaveBeenCalledTimes(2)`; panel gone. Name it "after a refusal the member can press again (review RT21)". Keep the existing `it.each` unchanged
  - Why: task item 2 (RT21); research §Tests
  - Success: the case passes; `mocked` is called twice and `signOut` once
  - Validation: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel`
- [ ] Step 1.7: Update the test file's header comment (`:1-3`) to name the unmount, second-press and retry cases
  - Why: derived (docs ship with the code)
  - Success: the header lists what the file proves
  - Validation: (manual verification)

### [ ] Phase 2: Move the sign-out to the hook

<!-- parallelizable: false -->

- [ ] Step 2.1: In `apps/mobile/features/account/queries.ts` `useRequestErasure` (`:11-16`), add `onSuccess: () => { void useSession.getState().signOut(); }` to the `useMutation` options. Read the action at call time (no render closure), and void the promise so `isSuccess` does not wait on the best-effort network sign-out (research Open Decision 2, recommendation adopted)
  - Why: task item 1 (RT12); research §Selected Approach
  - Success: the hook's options carry `onSuccess`; typecheck passes
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.2: Update `queries.ts`'s header comment: the deletion hook signs out once after the 202, in the mutation's own options, so it runs whether or not the panel is still mounted (review RT10)
  - Why: review r2 F-M2 recommended action
  - Success: the header names the sign-out and why it lives here
  - Validation: (manual verification)
- [ ] Step 2.3: In `apps/mobile/features/account/DeleteAccountPanel.tsx`, change line 67 to `onPress={() => erase.mutate()}`; remove `import { useSession } from '../../lib/auth/session';` (`:14`) and `const signOut = useSession((s) => s.signOut);` (`:33`). Keep `disabled={erase.isPending}` on Keep (`:56`) unchanged
  - Why: task item 1 (RT10, RT11); research §Selected Approach
  - Success: no `signOut` and no `useSession` in the panel; lint has no unused import
  - Validation: `npm run lint -w @cotraining/mobile`
- [ ] Step 2.4: Update the panel's header comment (`:5-8`): after the 202 the deletion hook signs out once, so leaving Settings while the request runs does not lose it (review RT10); Keep is off while the request runs, so it cannot reset an in-flight request (review RT1)
  - Why: review r2 F-M2 recommended action
  - Success: the comment matches the code
  - Validation: (manual verification)
- [ ] Step 2.5: Re-run the panel's tests and record the unmount case GREEN, every other case green, in the changes log
  - Why: task item 2 (RT13, RT20); research §Tests
  - Success: all cases in `DeleteAccountPanel.test.tsx` pass, including the RT1 Keep case
  - Validation: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel`

### [ ] Phase 3: DECISIONS W11

<!-- parallelizable: false -->

- [ ] Step 3.1: `docs/DECISIONS.md` W11 item 6: replace "The panel calls the session's `signOut` once" with "The deletion hook (`useRequestErasure`) calls the session's `signOut` once, in the mutation's own options, so it runs even when the panel has unmounted"; the rest unchanged
  - Why: review r2 F-M2 recommended action; research §DECISIONS edits
  - Success: item 6 no longer says the panel signs out
  - Validation: `grep -n "The panel calls the session" docs/DECISIONS.md` prints nothing
- [ ] Step 3.2: Item 7: change the bold lead to `**A lost 202 ends in the existing expired notice. VERIFY (David).**`, as items 2 and 3 carry it; text otherwise unchanged
  - Why: task item 3
  - Success: item 7 carries the marker
  - Validation: `grep -n "expired notice. VERIFY (David)" docs/DECISIONS.md` prints one line
- [ ] Step 3.3: Item 12: remove "and found no integration defect"; replace the check sentence with what the Phase 4 run on the final tree shows: `node scripts/check.mjs` exit code and step count, with the date 2026-12-30, or, if it did not exit 0, which step failed and why. Write it after Phase 4, from the run's output, never in advance
  - Why: task item 3; research §DECISIONS edits
  - Success: item 12 states whether check.mjs passed on the round 3 tree and makes no "no defect" claim
  - Validation: `grep -n "no integration defect" docs/DECISIONS.md` prints nothing
- [ ] Step 3.4: Add one line after item 12: `13. **Round 3 (2026-12-30): the sign-out moved to the deletion hook** (review RT10 to RT12), so it runs after the panel unmounts; tests hold the request pending and unmount, press twice, and retry after a refusal (RT13, RT14, RT20, RT21).`
  - Why: task item 3
  - Success: one line, numbered 13
  - Validation: `grep -n "Round 3 (2026-12-30)" docs/DECISIONS.md` prints one line

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Targeted tests: `npm test -w @cotraining/mobile -- features/account features/settings lib/api/account`
  - Success: exit 0
- [ ] Step 4.2: Before the binding check, list running `pytest.exe` (`tasklist | grep -i pytest`); if another CoTraining DB-test run is active, wait for it; then run `node scripts/check.mjs` alone with the slice staged (`git -C <worktree> add` of the files above; never commit)
  - Success: exit 0, every step passes; the exit code and step count go into the changes log and DECISIONS item 12 (Step 3.3)
- [ ] Step 4.3: Fix minor issues inline (lint, formatting, obvious type errors) and re-run
- [ ] Step 4.4: For anything beyond minor, or a check that cannot pass for an environmental reason (shared Postgres contention): stop, mark the step `[?]` in the changes log with the output, write that in item 12, and hand back to Review; never record a pass that did not run
- [ ] Step 4.5: Confirm the diff touches only the files listed under Files this plan touches: `git -C <worktree> status --porcelain`
  - Success: no path under `services/`, `scripts/spikes/` or `infra/`, and no other source file

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The unmount case fails on the round 2 code and passes after Phase 2 — Command: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel` — Traces to: task item 2 (RT13, RT20)
- A second press while pending sends one request — Command: same — Traces to: task item 2 (RT14)
- A refusal followed by a second press sends twice and signs out once — Command: same — Traces to: task item 2 (RT21)
- The panel holds no sign-out: `grep -n "signOut\|useSession" apps/mobile/features/account/DeleteAccountPanel.tsx` prints nothing (comments aside) — Traces to: task item 1
- The hook signs out: `grep -n "onSuccess" apps/mobile/features/account/queries.ts` prints the line in `useRequestErasure` — Traces to: task item 1
- DECISIONS: the greps of Steps 3.1 to 3.4 — Traces to: task item 3
- The binding check — Command: `node scripts/check.mjs` exit 0 with the slice staged — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- On a device, leaving Settings by the back gesture while "Delete account" runs still ends signed out — How to verify: David, on a TestFlight build against a synthetic account — Traces to: review RT10, RT11
- Item 7's lost-202 behaviour is acceptable — How to verify: David reads W11 item 7 (VERIFY marker) — Traces to: task item 3

## Testing

Characterisation first: Steps 1.3 to 1.6 add the four cases against the round 2 code before any source change. The unmount case is expected red there (it is RT20's behavioural negative control: it fails because `signOut` is never called, not because of a prop), the second-press and retry cases are expected green (they pin existing behaviour the header promises). Phase 2 changes the source and the whole file runs green; the existing RT1 Keep case stays and still guards the reset trigger. Suites: the targeted mobile Jest run, then `node scripts/check.mjs` (lint, typecheck, mobile test, pytest and the rest).

Why it was not caught: N/A - change task; for the record, no case unmounted the panel while the request was pending.

## Falsifiable Verification

- The sign-out runs after the panel has unmounted. Fails when: the unmount case reports `expect(signOut).toHaveBeenCalledTimes(1)` received 0 calls after Phase 2
- The negative control is real. Fails when: the unmount case passes on the round 2 code in Step 1.4 (then it does not detect the lost sign-out and must be rewritten before Phase 2)
- One request per pending deletion. Fails when: the second-press case reports `mocked` called 2 times
- A refusal allows a retry and does not sign out. Fails when: the retry case reports `signOut` called before the second press, or `mocked` called other than 2 times
- No double sign-out from hook plus call site. Fails when: any success case reports `signOut` called 2 times
- The binding check passes. Fails when: `node scripts/check.mjs` exits non-zero

## Bug Class and Guard

N/A - change task (rework of a staged feature); the unmount test is the slice's own guard against the defect returning.

## Risks

- The installed TanStack version differs and the hook-level `onSuccess` does not run without an observer — Mitigation: Step 1.2 reads the installed source; Step 2.5's green unmount case proves it; if red, stop and hand back (Alternative B, a `MutationCache` handler, would be a new plan)
- Shared local Postgres contention fails `tests/db` again — Mitigation: Step 4.2 checks for other `pytest.exe` first and runs the check alone; Step 4.4 records the blocker honestly
- `unmount()` while a `userEvent` press is still settling warns about act — Mitigation: wait for the busy state before unmounting, resolve inside `act`
- A stale render closure for `signOut` — Mitigation: read `useSession.getState().signOut` at call time

## Open Decisions (resolve before implementing)

- Whether the hook-level `onSuccess` returns or voids the `signOut` promise — Recommended: void it (research Open Decision 2), so `isSuccess` does not wait on a best-effort network call; taken here, not David's. Impact if deferred: none, decided.
- Item 7's lost-202 behaviour — Recommended: accept as written with the VERIFY marker; a deletion-pending read state is an API slice. Impact if deferred: none for this round; David decides at his read of W11.
- Item 12's wording depends on the check run — Recommended: write what ran (Step 3.3 after Phase 4). Impact if deferred: none.

## Out of Scope

- `services/`, `scripts/spikes/`, `infra/` — Reason: task bounds (D6)
- The export panel, `export-file.ts`, RT9 (expiry re-render) — Reason: notes, not open findings; "fix the open findings, nothing else"
- RT15 (panel shows nothing if sign-out is skipped) — Reason: a note, removed as a risk by this fix
- Screen 24 (retract a snap) and a deletion-pending read state — Reason: W11 items 10 and 7; need David and an API change
- Blocking back navigation while pending (Alternative A) and a `MutationCache` handler (Alternative B) — Reason: rejected in research §Alternatives Evaluated
- Committing, pushing, any deploy, az, gh or eas call — Reason: D6 and A10; the main session owns commits
