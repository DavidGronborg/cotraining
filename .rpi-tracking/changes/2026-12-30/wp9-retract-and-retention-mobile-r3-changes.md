<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r3 | agent: implement:wp9-retract-and-retention-mobile-r3 -->
# Changes: wp9-retract-and-retention-mobile round 3 (sign-out independent of the panel's lifetime)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp9-retract-and-retention-mobile-r3-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended, wf-wave; nobody to ask for pause-per-phase)

Commands come from the worktree's `CLAUDE.md` (external repository C:/dev/cotraining); the rpi skills and `SKILLS.lock.json` were read in the platform checkout.

## Summary

The sign-out after an accepted deletion (202) moved from the Delete panel's per-call `mutate` callback into `useRequestErasure`'s own `onSuccess` (`features/account/queries.ts`), which TanStack Query runs whether or not a component still observes the mutation. The panel now calls `erase.mutate()` with no options and no longer imports the session. Keep stays disabled while the request runs (unchanged from round 2). Three tests were added: unmount while pending then resolve (RT13; red on round 2's code, the behavioural negative control RT20), a second press while pending sends one request (RT14), and a refusal followed by a second press retries and signs out once (RT21). DECISIONS W11 item 6 now says the hook signs out, item 12 states the check result and drops the "no integration defect" claim, and item 13 records round 3 in one line.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-30/wp9-retract-and-retention-mobile-r3-changes.md` — this log

### Modified

- `apps/mobile/features/account/queries.ts` — `useRequestErasure` gets `onSuccess: () => { void useSession.getState().signOut(); }`; header comment says why the sign-out lives here (RT10, RT12)
- `apps/mobile/features/account/DeleteAccountPanel.tsx` — `onPress={() => erase.mutate()}`; `useSession` import and `signOut` const removed; header comment: the hook signs out, Keep cannot reset an in-flight request
- `apps/mobile/features/account/DeleteAccountPanel.test.tsx` — three cases added (RT13/RT20, RT14, RT21); header comment names them
- `docs/DECISIONS.md` — W11 item 6 (the hook signs out), item 12 (check result, no "no defect" claim), item 13 (round 3 line)

### Removed

- None.

## Validation

### Phase 1: Install and characterise

- `npm ci` — pass; `git status --porcelain package-lock.json` empty
- `npm ls @tanstack/react-query -w @cotraining/mobile` — `@tanstack/react-query@5.108.9`
- Installed TanStack source (Step 1.2), `node_modules/@tanstack/query-core/build/modern/`:
  - `mutationObserver.js:74-75` `onUnsubscribe() { if (!this.hasListeners()) this.#currentMutation?.removeObserver(this); }`
  - `mutationObserver.js:158` `if (mutateOptions && this.hasListeners()) {` — the per-call callbacks need a listener
  - `mutation.js:195-196` `await this.#mutationCache.config.onSuccess?.(...)` then `await this.options.onSuccess?.(...)` — the mutation's own options run with no observer guard
- `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel` on round 2's code with the new cases — **RED as intended: 1 failed, 12 passed, 13 total**. The failing case is exactly "signs out after the 202 even when the panel has gone (review RT10, RT13)": `Expected number of calls: 1, Received number of calls: 0` on `signOut`. This is RT20's negative control: it fails through the lost sign-out, not through a prop. The second-press (RT14) and retry (RT21) cases pass on round 2's code (characterisation of existing behaviour).

### Phase 2: Move the sign-out to the hook

- `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel` — **GREEN: 13 passed, 13 total** (includes the RT1 Keep case and every success case with `signOut` called exactly once, so no double sign-out)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `grep -n "signOut\|useSession" apps/mobile/features/account/DeleteAccountPanel.tsx` — prints nothing

### Phase 3: DECISIONS W11

- `grep -n "The panel calls the session" docs/DECISIONS.md` — nothing
- `grep -n "expired notice. VERIFY (David)" docs/DECISIONS.md` — one line (item 7)
- `grep -n "no integration defect" docs/DECISIONS.md` — nothing
- `grep -n "Round 3 (2026-12-30)" docs/DECISIONS.md` — one line (item 13)

### Phase 4: Project-wide validation

- `npm test -w @cotraining/mobile -- features/account features/settings lib/api/account` — pass: 7 suites, 73 tests
- `uv sync --project services/api` — pass
- `node scripts/check.mjs` (worktree root, slice staged, run alone) — **pass: exit 0, `check: all 18 steps ok (--fast)`** (pytest 2135 passed; mobile 97 suites, 1489 tests). Run at 10:37 after waiting about 30 minutes for a gap: other CoTraining `pytest.exe` runs were active from 09:50 (`tasklist`), and the check started only when none was. Item 12 was then rewritten from this output (a docs-only edit); `node scripts/secret-scan.mjs` re-run on the staged tree after it: 0 findings.

### Manual verification (pending human)

- On a device, leaving Settings by the back gesture while "Delete account" runs still ends signed out — How to verify: David, on a TestFlight build against a synthetic account — Status: **pending human verification**
- Item 7's lost-202 behaviour is acceptable — How to verify: David reads W11 item 7 (VERIFY marker) — Status: **pending human verification**

## Rework 3

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M2 (RT10, RT11) | `features/account/queries.ts`, `features/account/DeleteAccountPanel.tsx` | Sign-out in the hook's own `onSuccess`; the panel's per-call callback removed; Keep stays disabled while pending |
| F-m3 (RT12) | `features/account/queries.ts` | Hook-level `onSuccess` in `useRequestErasure` |
| F-m4 (RT13) | `features/account/DeleteAccountPanel.test.tsx` | Unmount while pending, resolve, expect one sign-out and one request |
| F-m5 (RT14) | `features/account/DeleteAccountPanel.test.tsx` | Second press while pending, expect one request |
| F-m6 (RT20) | `features/account/DeleteAccountPanel.test.tsx` | The unmount case is the behavioural control: red on round 2's code with `signOut` 0 calls |
| F-m7 (RT21) | `features/account/DeleteAccountPanel.test.tsx` | Refusal, then a second press: two requests, one sign-out |
| Task item 3 | `docs/DECISIONS.md` | Items 6, 12, 13; item 7 already carried VERIFY (David) |

No stray paths found: every dirty path at start was round 1 and 2's staged slice or this round's research and plan.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci`; lockfile unchanged; `uv sync` run before Phase 4 |
| Step 1.2 | `[x]` | Installed source quoted above |
| Step 1.3 | `[x]` | Unmount case added (with `await view.unmount()`, see Deviations) |
| Step 1.4 | `[x]` | Red on round 2's code: 1 failed, 12 passed |
| Step 1.5 | `[x]` | Second-press case; passes on round 2's code |
| Step 1.6 | `[x]` | Refusal-then-retry case; passes |
| Step 1.7 | `[x]` | Test header comment |
| Step 2.1 | `[x]` | `queries.ts` hook-level `onSuccess`, signOut read at call time and voided |
| Step 2.2 | `[x]` | `queries.ts` header comment |
| Step 2.3 | `[x]` | Panel: `erase.mutate()`, import and const removed |
| Step 2.4 | `[x]` | Panel header comment |
| Step 2.5 | `[x]` | 13 of 13 green |
| Step 3.1 | `[x]` | Item 6 |
| Step 3.2 | `[x]` | Already present on item 7 since round 2's rework (RT3); no edit needed |
| Step 3.3 | `[x]` | Item 12 rewritten from the Phase 4 run |
| Step 3.4 | `[x]` | Item 13 |
| Step 4.1 | `[x]` | 7 suites, 73 tests |
| Step 4.2 | `[x]` | Waited for no other `pytest.exe`; `node scripts/check.mjs` exit 0, all 18 steps, slice staged (not committed) |
| Step 4.3 | `[x]` | No minor fixes needed |
| Step 4.4 | `[x]` | Not needed: nothing beyond minor, no environmental failure |
| Step 4.5 | `[x]` | `git status --porcelain`: only the plan's files plus rounds 1-2's staged slice; nothing under `services/`, `scripts/spikes/`, `infra/` |

## Additional or Deviating Changes

- `view.unmount()` written as `await view.unmount()` in the unmount case
  - Reason: in `@testing-library/react-native` 14.1.1 `unmount` is async; un-awaited, it left the renderer broken for every later case in the file (7 failed instead of 1). The repo's other tests await it (`components/streak-motion.test.tsx`, `features/pact/InviteEntryScreen.test.tsx`).
  - Trace: Step 1.3
- Step 3.2 made no edit: item 7 already reads `**A lost 202 ends in the existing expired notice. VERIFY (David).**`
  - Reason: round 2's rework added it (RT3, fixed in re-review 2)
  - Trace: Step 3.2

## Blockers

None.

## Release Summary

Four source or doc files changed in this round (`queries.ts`, `DeleteAccountPanel.tsx`, its test, `docs/DECISIONS.md`) on top of rounds 1 and 2's staged slice; no new dependency, no schema change, no Python change. Nothing to deploy; the device check of leaving Settings mid-deletion is David's on a TestFlight build. Recommended next: re-review of round 3 (`/rpi-review wp9-retract-and-retention-mobile-r3`).
