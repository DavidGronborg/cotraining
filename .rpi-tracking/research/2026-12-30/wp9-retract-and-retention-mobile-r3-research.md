<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r3 | agent: research:wp9-retract-and-retention-mobile-r3 -->
# Research: wp9-retract-and-retention-mobile round 3 (sign-out independent of the panel's lifetime)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (rounds 1 and 2 staged on top, unchanged)
**Branch:** run/wp9-retract-and-retention-mobile-r3
**Repo:** cotraining (worktree C:/dev/af-wt/wp9-retract-and-retention-mobile-r3)
**Date:** 2026-12-30

Round 2's review (`.rpi-tracking/reviews/2026-12-30/wp9-retract-and-retention-mobile-r2-review.md`) is Needs Rework with one Major (F-M2: RT10, RT11, RT12): after an accepted deletion (202) the sign-out rides on the per-call `onSuccess` of `mutate`, which TanStack Query skips once the panel has unmounted. This research confirms the cause in the code and fixes the approach for round 3: fix the open findings, nothing else. Commands come from the worktree's CLAUDE.md (`node scripts/check.mjs`); `node_modules` is not installed in the worktree yet, so the implementer installs what CLAUDE.md says first.

## Scope and Success Criteria

- Scope in: `features/account/queries.ts` (hook-level sign-out), `DeleteAccountPanel.tsx` (drop the per-call `onSuccess`, header comment), `DeleteAccountPanel.test.tsx` (RT13, RT14, RT20, RT21), `docs/DECISIONS.md` W11 items 7 and 12 and a one-line round 3 record.
- Scope out: `services/`, `scripts/spikes/`, `infra/`; the export panel; the export file adapter; screen 24; a deletion-pending read state; RT9, RT15 (notes). D6 holds: synthetic only, no camera, media, push or realtime I/O, no secrets, no deploy, az, gh or eas call, no git remote.
- Assumptions: the installed TanStack Query is the version the review read (5.108.9; `node_modules` absent here, so the implementer re-checks `mutationObserver.js:74-76,155-168` after install). The hook-level `onSuccess` passed to `useMutation` is held by the `Mutation` itself and runs without an observer; this is the review's claim (RT12) and the plan's first step must prove it by the red-then-green unmount test, not assume it.
- Success criteria:
  - the planner can write the plan without re-investigating the panel, the hook or the test;
  - the selected approach is supported by cited evidence and the tests that would prove it are named.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-retract-and-retention-mobile-r3 --repo C:/dev/af-wt/wp9-retract-and-retention-mobile-r3 --term useRequestErasure --term wp9-retract-and-retention-mobile-r3` from the platform directory: exit 0, 0 hits over 16 worktrees. Rounds 1 and 2 of the same slice are the staged base of this worktree, not a shipped fix of F-M2.
- Task kind: change - STAGE-INPUT taskKind (rework of a staged feature).
- Premise: CONFIRMED - (1) the sign-out is the per-call callback: `apps/mobile/features/account/DeleteAccountPanel.tsx:67` `erase.mutate(undefined, { onSuccess: () => void signOut() })`; (2) the hook has no `onSuccess`: `apps/mobile/features/account/queries.ts:11-16`; (3) Keep is disabled while pending: `DeleteAccountPanel.tsx:56` `disabled={erase.isPending}`, and `ActionButton` turns `busy || disabled` into `disabled` on the Pressable (`apps/mobile/features/auth/ui.tsx:34-39`); (4) no test unmounts the panel while pending: `DeleteAccountPanel.test.tsx:98-126` (busy and Keep cases only; no `unmount` anywhere in the file); (5) no refusal case presses Delete twice: `DeleteAccountPanel.test.tsx:128-140`; (6) DECISIONS item 12 says "passed before the fix" and "found no integration defect": `docs/DECISIONS.md:914`; item 7 has no VERIFY marker: `docs/DECISIONS.md:908`, unlike items 2 and 3 (`:903`, `:904`).

## Research Questions

1. Where exactly is the sign-out wired, and which trigger skips it? Answer: Evidence, Codebase, 1 to 3.
2. Where can the sign-out live so it runs whatever the component's lifetime? Answer: the hook's `useMutation` options; Selected Approach.
3. What must "Keep my account" do while the request is pending? Answer: stay disabled (already so); round 3 adds no reset-while-pending path.
4. Which tests prove the fix, and which fail on the current code? Answer: Selected Approach, Tests.
5. Which DECISIONS lines change, and how? Answer: items 7 and 12, plus one round 3 line.

## Selected Approach

Hook-level sign-out in `useRequestErasure`, the per-call callback removed.

**Rationale:** the review's recommendation (RT10, RT11, RT12) and the only option that removes the dependency on an attached observer, which both round 1's (Keep's `reset`) and round 2's (unmount) failures shared (review §Failure analysis). A mutation's own options run in `Mutation.execute` whatever happens to its observers; the per-call options run only through the observer (`mutationObserver.js:155-168` as cited by the review). Keep's disabled state already closes the reset trigger (`DeleteAccountPanel.tsx:56`) and stays; round 3 does not need a second guard on Keep.

**Pattern reference:** `useRequestErasure`/`useRequestExport` in `apps/mobile/features/account/queries.ts:11-23` (a `useMutation` over `authed`); the session's `signOut` at `apps/mobile/lib/auth/session.ts:306` (async, clears the pair, safe to call with the panel gone).

**Implementation impact (preview, not a plan):**

- `apps/mobile/features/account/queries.ts`: `useRequestErasure` reads `signOut` from `useSession` and adds `onSuccess: () => signOut()` to the `useMutation` options (returning or voiding the promise: the plan picks; returning it makes the mutation wait for the sign-out, voiding it keeps `isSuccess` immediate; the panel's `if (erase.isSuccess) return null` at `DeleteAccountPanel.tsx:37` then behaves as today). Read the function at call time (`useSession.getState().signOut`) if the plan wants independence from the render closure; either passes the tests, because `signOut` is a stable store action. Update the file header (it names no sign-out today).
- `apps/mobile/features/account/DeleteAccountPanel.tsx`: line 67 becomes `erase.mutate()`; the `useSession` import and `signOut` const (`:14`, `:33`) go; the header comment (`:5-8`) says the hook signs out, so the panel's lifetime does not matter, and that Keep is off while pending.
- `apps/mobile/features/account/DeleteAccountPanel.test.tsx` (tests, the only test file written): see below.
- `docs/DECISIONS.md` W11 items 7 and 12 and one round 3 line; item 6's "The panel calls the session's `signOut` once" (`:907`) becomes "The deletion hook calls it once" (its wording no longer holds, review F-M2 recommended action).
- `.rpi-tracking/` plan, changes and review files for round 3 (the pipeline writes them).

**Tests (all in `DeleteAccountPanel.test.tsx`, the harness at `:19-54` unchanged):**

- RT13: hold `mocked` pending (`mockReturnValue(new Promise(...))` as at `:110-111`), open, press Delete, `unmount()` from `render`'s result, then resolve inside `act`, `waitFor` `signOut` called once. The `QueryClient` stays mounted in the test's `client` variable, which is what keeps the mutation alive after unmount in the app too (the client is at the root).
- RT20, the negative control: it must fail on the current code through the lost sign-out, not the prop. The unmount case above is that control: against round 2's code (per-call `onSuccess`) `signOut` is never called and the `waitFor` times out. The plan records the run red on the current code before the fix, and green after (as round 2's changes log did for RT1).
- RT14: while pending, press `account-delete-confirm` a second time and assert `mocked` called once. `ActionButton` disables on `busy` (`ui.tsx:34-39`), so `userEvent.press` on a disabled Pressable sends nothing; the assertion pins it. After resolution, `signOut` once.
- RT21: a refusal case (reuse the `it.each` at `:128-140` or one added case) that rejects once, shows the line, then `mockResolvedValue` and presses Delete again: `mocked` called twice, `signOut` once, panel gone. The header's "the member can press again" (`DeleteAccountPanel.tsx:7`) is then tested.
- Keep the existing RT1 case (`:109-126`); it still holds (Keep disabled, sign-out once) and keeps guarding the reset trigger.

**DECISIONS edits:**

- Item 12 (`docs/DECISIONS.md:914`): state whether `node scripts/check.mjs` passed on the final tree (exit code and the steps) and drop "found no integration defect"; round 2's review found RT1, so the claim contradicts the line itself. Say what the check run shows, with the date, not what it is expected to show; if the run fails on `tests/db` contention again, write that, not "passed".
- Item 7 (`:908`): add `**VERIFY (David).**` as items 2 and 3 carry it (`:903-904`); the text is unchanged otherwise.
- Round 3: one line, e.g. "Round 3 (2026-12-30): sign-out moved to the deletion hook so it runs after the panel unmounts (review RT10 to RT12); tests added."

**Verification (binding):** `node scripts/check.mjs` exit 0 with the slice staged, run alone (CLAUDE.md: one DB-test run at a time; at the r2 review two other `pytest.exe` processes held the shared Postgres, and `tests/db` failed with `setting the password of role ct_owner failed`). The implementer lists `pytest.exe` (tasklist) first; if another run is active, waits or records the blocker honestly rather than claiming a pass. Targeted run meanwhile: `npm test -w @cotraining/mobile -- features/account features/settings lib/api/account`.

## Evidence

### Codebase

- `apps/mobile/features/account/DeleteAccountPanel.tsx:67` - the sign-out is `erase.mutate(undefined, { onSuccess: () => void signOut() })`, a per-call option.
- `apps/mobile/features/account/DeleteAccountPanel.tsx:33,37,54-63` - `signOut` read from `useSession`; `isSuccess` returns null; Keep is `disabled={erase.isPending}` and calls `erase.reset()` then closes.
- `apps/mobile/features/account/queries.ts:11-16` - `useRequestErasure` is `useMutation({ mutationFn })` with no `onSuccess`; imports `useSession` already (`:9`), so no new import there.
- `apps/mobile/features/auth/ui.tsx:34-39` - `ActionButton`: `off = busy || disabled`, the Pressable gets `disabled={off}` and `accessibilityState={{ disabled: off, busy }}`.
- `apps/mobile/lib/auth/session.ts:306-320` - `signOut`: bumps a generation, waits out refreshes in flight, best-effort API sign-out, then `signedOut(null)`; it holds no reference to a component.
- `apps/mobile/features/account/DeleteAccountPanel.test.tsx:98-126,128-140` - the busy case, the RT1 case and the refusal `it.each`; harness `:19-54` mocks `requestErasure` and replaces the session's `authed` and `signOut`.
- `docs/DECISIONS.md:903-904,907,908,914` - items 2, 3 (VERIFY), 6, 7, 12 as quoted in Premise.
- Review r2 (`.rpi-tracking/reviews/2026-12-30/wp9-retract-and-retention-mobile-r2-review.md:33-43,153-157`) - cites TanStack Query 5.108.9 `mutationObserver.js:74-76,155-168` (observer removed on last unsubscribe; per-call `onSuccess` only `if (mutateOptions && this.hasListeners())`), the root Stack route `apps/mobile/app/_layout.tsx:42`, and `services/api/cotraining/http/me.py:219-237` (delete revokes every refresh token). I did not re-read those lines: the worktree has no `node_modules`; the plan's red test is the proof.

### External

- None used. TanStack Query behaviour rests on the review's citations of the installed source, to be re-verified by the red test.

### Conventions Observed

- Mutation hooks in `features/account/queries.ts:11-23` wrap `authed`; side effects that must survive unmount belong in the hook, not the call site.
- A negative control is recorded red before the fix in the changes log (round 2 changes log, RT1).
- DECISIONS items carry `VERIFY (David).` for a member-visible choice (`docs/DECISIONS.md:903-904`).
- Tests use `checkEachTest({ header: false })` and synthetic data (`opaque`, `.synthetic.test`) (`DeleteAccountPanel.test.tsx:15,19,57`).

## Alternatives Evaluated

### Alternative A: keep the per-call callback and guard navigation

- Summary: block the back gesture while pending (`usePreventRemove` or a `beforeRemove` listener) so the panel stays mounted.
- Pros: no change to the hook.
- Cons: touches routing (`app/_layout.tsx`), traps the member on a screen, fails on any other unmount (app backgrounding with a cold restart, a refresh remount), and leaves the sign-out dependent on an observer.
- Rejected because: it treats one trigger again, as rework 1 did for Keep (review §Failure analysis), and widens the diff beyond the task's named files.

### Alternative B: sign-out in the module-level `QueryClient`/`MutationCache` `onSuccess`

- Summary: register a `MutationCache` handler keyed on the mutation.
- Pros: survives everything.
- Cons: couples a global cache to one feature, needs a mutation key and a change to the client setup outside the slice.
- Rejected because: the hook's own options already run without an observer; the task allows "an equivalent that runs regardless of the component's lifetime" but names the hook-level option first.

### Alternative C: sign out in the hook's `onSettled` or inside `mutationFn`

- Summary: call `signOut` after `requestErasure` inside `mutationFn`.
- Pros: also independent of observers.
- Cons: `onSettled` would sign out on a refusal too (wrong: the member must be able to retry); inside `mutationFn` it blurs the API call with the session effect and makes a failed sign-out a failed deletion.
- Rejected because: `onSuccess` is exactly the 202 case (`DeleteAccountPanel.test.tsx:128-140` requires no sign-out on refusal).

## Open Decisions for the User

- Item 7's lost-202 behaviour (the expired notice while the account is being deleted) - options: accept as written with the VERIFY marker (recommended, the task asks only for the marker), or open an API slice for a deletion-pending read state (W10 item 14 A1's alternative). Decision: David, at his read of W11.
- Whether `onSuccess` returns the `signOut` promise (the mutation then stays pending until the device clears the pair) or voids it - recommendation: void it, so `isSuccess` and the panel's `null` do not wait on a best-effort network call; the test asserts the call, not the timing. Not a David decision; the planner records the choice.
- Item 12's check statement depends on a clean `check.mjs` run; if the shared Postgres is busy the line must say so. Recommendation: say what ran.

## Potential Next Research

- Deletion-pending read state - Reason: a lost 202 still ends in the expired notice (item 7). Reference: W10 item 14 A1, round 2 research.
- RT9 expiry re-render in `DownloadDataPanel` and RT15 (panel shows nothing if sign-out is skipped) - Reason: notes only; RT15 is removed as a risk by this fix. Reference: review r2 RT9, RT15.
- The shared-Postgres contention in `tests/db` - Reason: it blocked the binding check in rounds 1 and 2. Reference: review r2 §Validation Re-run.
