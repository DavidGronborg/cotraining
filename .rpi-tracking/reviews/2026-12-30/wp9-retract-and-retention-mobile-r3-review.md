<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r3 | agent: review:wp9-retract-and-retention-mobile-r3 -->
# Review: wp9-retract-and-retention-mobile round 3 (sign-out independent of the panel's lifetime)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp9-retract-and-retention-mobile-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp9-retract-and-retention-mobile-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp9-retract-and-retention-mobile-r3-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (rounds 1 to 3 staged on top, uncommitted)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Round 3 closes round 2's open work list (F-M2: RT10, RT11; F-m3 to F-m7: RT12, RT13, RT14, RT20, RT21) and the task's DECISIONS items. The sign-out after the 202 now lives in `useRequestErasure`'s own `onSuccess` (`apps/mobile/features/account/queries.ts:18-20`), the panel calls `erase.mutate()` with no per-call options (`DeleteAccountPanel.tsx:95`) and no longer reads the session, and Keep stays `disabled={erase.isPending}` (`:84`). The lead re-ran the targeted tests (73 of 73), re-ran the negative control itself (round 2's per-call wiring restored: 1 failed, 12 passed, `signOut` 0 calls; restored with `git checkout --` and sha1-verified), and re-ran the binding `node scripts/check.mjs` with the slice staged: exit 0, all 18 steps. Only NOTE rows remain.

Commands came from the worktree's `CLAUDE.md` (external repository C:/dev/cotraining); the rpi skills and `SKILLS.lock.json` were read in the platform checkout. Skill headers loaded: rpi-review v1.0.8 1e94c1dec59a, rpi-conventions v1.1.13 67c025802547 (platform copy and preloaded copy match), both equal to the lock.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

### Five checks

1. **Plan coverage.** Every step 1.1 to 4.5 is `[x]` in the changes log's `## Plan step status`, each with a matching file or a recorded run. Step 3.2 made no edit because item 7 already carried the marker (documented deviation). No finding.
2. **Research fidelity.** The research commit equals HEAD (ea24027), so no citation drift. The implementation is the selected approach (hook-level `onSuccess`, per-call callback removed, `useSession.getState()` read at call time, promise voided as Open Decision 2 recommends). Spot-checked: `queries.ts:14-22`, `DeleteAccountPanel.tsx:62,84,95`, `features/auth/ui.tsx` busy/disabled (via the RT14 test), `lib/auth/session.ts:306-322` (signOut catches its API call). The installed TanStack source citations are recorded in the changes log (`mutationObserver.js:74-75,158`, `mutation.js:195-196`) and agree with the red/green behaviour the lead reproduced. No finding.
3. **Convention compliance.** Mutation hooks stay in `features/account/queries.ts`; tests use `checkEachTest({ header: false })` and synthetic values (`opaque`, `api.synthetic.test`, a zero UUID); `await view.unmount()` matches the repo's other tests. Lint and typecheck pass inside `check.mjs`. No finding.
4. **Validation evidence.** Re-run by the lead (below): targeted suites green, `check.mjs` exit 0. The negative control (RT20) was reproduced, not taken from the log. Manual criteria are pending David, recorded under Outstanding. No finding.
5. **Scope discipline.** Round 3 changed only `queries.ts`, `DeleteAccountPanel.tsx`, its test, `docs/DECISIONS.md` and the r3 tracking files, all listed in the plan's Files section (the test file included). Nothing under `services/`, `scripts/spikes/` or `infra/`. Item 6's wording change is a plan Derived Objective from review r2 F-M2. No finding.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 102, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Lead's verification. No member raised a BLOCK. Fact-checks: RT1 is dismissed because its stated cause does not hold, the session's `signOut` catches its own API call (`lib/auth/session.ts:313-317`); only the device-side clear could reject, a residual kept under Lower-confidence notes. RT2 is dismissed because nothing in `apps/mobile` wires TanStack's `onlineManager` or sets `networkMode` (grep over `apps/mobile` finds neither), so a mutation never pauses offline here; an offline Delete fails with the network refusal, as the refusal cases show. RT6 is confirmed by the lead's own `check.mjs` run (exit 0, 18 steps, pytest 2135 passed, mobile 97 suites and 1489 tests). RT7 is answered by the lead's patched run: with round 2's per-call wiring restored, exactly one case failed, on `signOut` 0 calls. Second-opinion claims RT10 to RT14 hold against the cited code. Citations were corrected to the lines in the staged file where a member cited a diff position (RT3, RT4, RT10, RT13).

- RT1 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/features/account/queries.ts:19 | signOut is voided with no catch so a rejection would be unhandled; dismissed because signOut catches its own API call, only the device clear could reject
- RT2 | NOTE | dismissed | - | af-reviewer | zero-context | apps/mobile/features/account/queries.ts:16 | Default online network mode could pause an offline Delete; dismissed because the app wires no onlineManager and sets no networkMode, so the mutation fails offline
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/account/DeleteAccountPanel.tsx:95 | mutate does not dedupe, so the only guard against a second DELETE while one runs is ActionButton ignoring presses when busy; the RT14 test pins it
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/account/DeleteAccountPanel.tsx:62 | Leaving Settings mid-request and returning mounts a fresh observer showing the closed Delete action; a second press sends another DELETE, the path item 7 accepts
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:914 | Item 12 is headed Round 2 but records the check pass on the round 3 tree; item 13 records no run of its own, so the evidence sits under the earlier round
- RT6 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:914 | Item 12 records check.mjs as passed on all 18 steps; the lead re-ran it with the slice staged and it exited 0
- RT7 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/account/DeleteAccountPanel.test.tsx:130 | The RT20 control had no patched-run proof in the tree; the lead restored the per-call wiring and the unmount case alone failed with signOut 0 calls
- RT8 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/account/DeleteAccountPanel.test.tsx:147 | RT14 and RT21 passed on round 2 code as characterisation, so no red run proves them; RT14 still discriminates if the busy guard is removed
- RT9 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/account/DeleteAccountPanel.test.tsx:130 | The RT20 negative control is a one-time red run recorded in the changes log with no reproducible patch asserted to apply; acceptable for a rework round
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/account/DeleteAccountPanel.test.tsx:147 | The second-press case passes because the busy button is natively disabled, not through a separate dedupe guard
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/account/queries.ts:19 | The voided signOut is best effort by design, so an unobserved rejection is acceptable
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/account/queries.ts:19 | signOut is read at call time inside the hook-level onSuccess and TanStack runs mutation-option callbacks without observers; the unmount test covers it
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/account/DeleteAccountPanel.tsx:62 | If the panel unmounts mid-flight and the request is then refused, nothing shows the error; the account is untouched and the member has left Settings
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:914 | Item 12 now states check.mjs passed and drops the no-defect claim; the pass was the implementer's statement until the lead re-ran it

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Below 50 is omitted.)

- The voided `signOut` could still reject if the device-side clear (`signedOut(null)`, token store) throws — `apps/mobile/lib/auth/session.ts:319` — Confidence: 50/100 — the API call is caught; a failing secure-store clear is not known to occur.
- Item 12's round 3 check sentence sits under a Round 2 heading — `docs/DECISIONS.md:914` — Confidence: 60/100 — wording only; item 13 could carry it. Not a task requirement.

## Documented Deviations (not findings)

- `await view.unmount()` instead of `view.unmount()` — Rationale: `unmount` is async in `@testing-library/react-native` 14.1.1; un-awaited it broke later cases (from changes log §Additional or Deviating Changes).
- Step 3.2 made no edit — Rationale: item 7 already read `**A lost 202 ends in the existing expired notice. VERIFY (David).**` since round 2's rework (RT3) (from changes log §Additional or Deviating Changes).

## Outstanding (not findings)

- On a device, leaving Settings by the back gesture while Delete account runs still ends signed out — David, on a TestFlight build against a synthetic account (changes log §Manual verification, pending human).
- Item 7's lost-202 behaviour is acceptable — David reads W11 item 7 (VERIFY marker) (changes log §Manual verification, pending human).
- Rounds 1 to 3 are staged, not committed; the r3 research, plan and changes files are untracked. The main session stages and commits them with the slice.

## Validation Re-run (if performed)

- `npm test -w @cotraining/mobile -- features/account features/settings lib/api/account` — pass: 7 suites, 73 tests
- Negative control: round 2's per-call `onSuccess` restored in `DeleteAccountPanel.tsx` and the hook-level `onSuccess` removed from `queries.ts` (both replacements asserted to apply), then `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel` — fail as intended: 1 failed, 12 passed, `Expected number of calls: 1, Received number of calls: 0`; both files restored with `git checkout --` and their sha1 checked equal to before
- `node scripts/check.mjs` (worktree root, slice staged, no `pytest.exe` running) — pass: exit 0, `check: all 18 steps ok (--fast)`; pytest 2135 passed, mobile 97 suites, 1489 tests; `git status` unchanged after it

## Follow-Up Work

### Deferred from scope (planned)

- Deletion-pending read state, so a lost 202 or a second press after a remount does not end in the expired notice — Source: research §Potential Next Research, W11 item 7
- RT9 of round 2 (export expiry re-render in `DownloadDataPanel`) — Source: plan §Out of Scope
- Screen 24, retract a snap — Source: W11 item 10

### Discovered during review (new)

- None at Minor or above.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
