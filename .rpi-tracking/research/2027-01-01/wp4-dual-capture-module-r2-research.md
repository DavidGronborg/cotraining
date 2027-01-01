<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-dual-capture-module-r2 | agent: research:wp4-dual-capture-module-r2 -->
# Research: wp4-dual-capture-module-r2 (rework round 2 of the production dual-capture module, W16d)

**Commit:** 14750ffe23430cd4425e6e01cbb34ac476509be0 (round 1's whole work is staged on top of it, uncommitted)
**Branch:** run/wp4-dual-capture-module-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-dual-capture-module-r2)
**Date:** 2027-01-01

Round 2 of `wp4-dual-capture-module` (WP4, E4-7, AC-4.9; cotraining-D12). Round 1's slice review (carried at `.rpi-tracking/reviews/2027-01-01/wp4-dual-capture-module-review-carried.md`, Needs Rework) left two Major findings (RT31, RT32/RT49) and four Minor ones (RT41, RT44/RT34, RT48). This research answers what each fix touches and confirms that round 1's first-pass fixes are present and tested. All `file:line` citations are to the staged tree under `apps/mobile/` in this worktree. `node_modules` is not installed in the worktree (`ls node_modules` is empty): the implementer runs `npm ci` first (CLAUDE.md Commands). No test was run in this phase.

## Scope and Success Criteria

- Scope in: `apps/mobile/modules/dual-capture/` (Kotlin, Swift, `src/types.ts`), `apps/mobile/features/capture/` (wrapper, index, tests, AGENTS.md), `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` (one line in the slice's section), `docs/adr/0004-dual-capture-module.md`, `docs/spikes/S-1.md`. Out: `scripts/spikes/`, `features/live/`, any new npm dependency, any migration, any native build.
- Assumptions:
  - The review's line numbers were taken at bf2f5fb; the staged files are unchanged by the rebase onto 14750ff (the slice touches no file main changed except `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`, merged by hand).
  - RT35 (nested back `shoot` throw, confidence 60) is folded into the RT31 fix because it is a failure path of the same sequential capture; the review's Failure analysis asks for every exit to get the same rule.
  - `recoverable fault` in the task means: the session reports a typed code on every later capture and a caller's explicit `close` then `open` clears it (`closeSession` resets `sessionFault` and `faultCritical`, kt:310-311).
- Success criteria:
  - The planner can write every edit below without re-reading the native files.
  - Each Major has a testable assertion, or a named device check where jest cannot reach.
  - The `apps/mobile/AGENTS.md` merge check is answered.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-dual-capture-module-r2 --repo <worktree> --term createAppDualCapture --term wp4-dual-capture-module-r2 --term dual_capture_max_gap_ms` (run from the platform) exited 0 and reported 26 hits, all for `dual_capture_max_gap_ms` (the term names a server setting that earlier plans and research mention: commits 8dbd90d and 739d8fd, `wp9-policy-drafts` and `wp0-skeleton` tracking files, and the same files seen again in sibling worktrees). Disposition: unrelated. No hit for `createAppDualCapture` or the slug. `git branch -a --list "*dual-capture*"` shows only this branch. `grep -rn createAppDualCapture apps docs .rpi-tracking` hits only the review's recommendation. Round 1's own work is the staged tree here, not merged to main, and is this round's base, not a duplicate.
- Task kind: change - STAGE-INPUT `taskKind`; a rework round of an existing, unmerged feature.
- Premise: CONFIRMED - each claim the task rests on, against the staged tree:
  - RT31: Android sequential back-bind failure: `bindOne` runs `unwatchAll()`, `p.unbindAll()`, then `bindToLifecycle` (`DualCaptureModule.kt:254-259`); when the back bind throws, the catch at `kt:372-377` discards the front file and settles `busy`, with no rebind and no `sessionFault`. When the back shot fails, `kt:392-395` discards the front file and settles the error, again no rebind and no fault. `openMode`, `frontCapture`, `backCapture` are untouched on both paths, and `open` returns early while `openMode != null` (`kt:121-123`). Only the success path rebinds front and marks a fault on failure (`kt:385-390`).
  - RT32/RT49: `dualCapture` is `createDualCapture(nativeDualCapture)` with no options (`dual-capture.ts:199`); `index.ts:8-16` exports `createDualCapture` and `dualCapture` only; `nativeDualCapture` is exported by `modules/dual-capture/index.ts:14` and `boundary.test.ts` forbids any import of the module outside `features/capture/` and `modules/dual-capture/` (`boundary.test.ts:52`). So no outside caller can build a wrapper over the real native module. `features/capture/AGENTS.md` says "the caller that reads it passes it" (AGENTS.md line on `maxGapMs`), which the surface cannot deliver. The Android gap is measured from the front saved callback to the back saved callback, so it includes the back bind (`kt:365`, `:379`); iOS from the first photo callback to the second, so it includes the swap and second processing (`swift:386`, `:401`).
  - RT41: `native-sources.test.ts:131` and `:133` compare `indexOf('unwatchAll()')` to another index with no `-1` check (only `:128-129` check `pending?.settle(`).
  - RT44/RT34: `swift:406` calls `self.swapInputs(session)` and drops the result; the function is `@discardableResult` and toggles by `session.inputs.contains(frontIn)` (`swift:428-442`). After a refused swap back, the back input stays in, and the next `captureInTurn` shoots `output` assuming front (`swift:384`), then swaps to the other input and labels the results `front` and `back` by position (`swift:409-411`), so the labels are inverted.
  - RT48: iOS `capability()` answers `simultaneous` whenever `isMultiCamSupported` (`swift:174`), but `openSession` falls back to sequential when `openMultiCam` answers false (hardware or pressure cost above 1.0, `swift:195-200`, `:244-246`). `types.ts:5-6` and the ADR say nothing about this.

## Research Questions

1. RQ1 (RT31): What is every exit of the Android sequential capture after the first bind, and which ones leave the session without a front binding?
2. RQ2 (RT32/RT49): What is the smallest surface inside `features/capture` that lets a caller pass `maxGapMs` (and `captureTimeoutMs`) to the real module, and how is it tested under jest-expo, where the native module is null?
3. RQ3 (RT41): Which assertions in `native-sources.test.ts` pass when the guarded call is removed?
4. RQ4 (RT44/RT34): How should iOS sequential keep front and back labelled correctly when a swap is refused?
5. RQ5 (RT48, RT49): Where must the documentation say that capability is an upper bound, `pair.mode` is authoritative and sequential `gapMs` includes the swap or rebind?
6. RQ6: Are round 1's first-pass fixes present and tested?
7. RQ7: Is the hand merge of `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` in order and wording?

### Answers

**RQ1. Exit map of `capture()` in sequential mode (`kt:363-397`).** Front is bound at open (`kt:248`). Each exit:

| Exit | Lines | Cameras bound after | Today | Needs |
| --- | --- | --- | --- | --- |
| front shot fails | `kt:396` | front | settles the error; front is still bound | nothing |
| closed before back bind | `kt:366-369` | none (closeSession ran) | settles `not_open` | nothing |
| back bind throws | `kt:370-377` | none (`unbindAll` ran, the bind threw) | settles `busy`; no rebind, no fault | restore front or fault |
| back shot throws synchronously (nested, outside the try) | `kt:378` inside the front callback | back | escapes to the executor, `pending` stays set (RT35) | restore front or fault, settle |
| back shot fails | `kt:392-395` | back | settles the error; no rebind, no fault | restore front or fault |
| closed after back shot | `kt:380-384` | none (closeSession ran) | settles `not_open` | nothing; must not rebind |
| success | `kt:385-391` | front, or fault set | rebinds; sets `busy` + critical on failure | keep; share the helper |

The closed exits must not rebind: `closeSession` bumps `sessionId` and nulls `openMode` (`kt:297`, `:309`), and a back-shot `onError` can arrive after it with `ERROR_CAMERA_CLOSED` (`faultOf`, `kt:444-447`). So the shared helper checks `alive(id)` first. `capture()` at `kt:327` rejects with `sessionFault` when set, so a critical `busy` makes every later capture fail typed, and `close` then `open` recovers it (`kt:310-311`, `:121`).

**RQ2.** `createDualCapture(native, options)` already takes both options (`dual-capture.ts:81-86`). The missing piece is a function that closes over `nativeDualCapture`. Under jest-expo `nativeDualCapture` is null (DECISIONS item 8: "Observed under jest-expo 2027-01-01: null"), so `createDualCapture(null, ...)` returns the fallback and the options cannot be observed. The way to test that options pass through is to bind the native module by a function that takes it: `bindNative(native) => (options) => createDualCapture(native, options)`, exported as `createAppDualCapture = bindNative(nativeDualCapture)`. A test calls `bindNative(fake)({ maxGapMs: 2500 })` and shows a 2000 ms sequential pair accepted where the default rejects it, and `{ captureTimeoutMs }` shortens the bound under fake timers (the pattern at `dual-capture.test.ts:196-235`). A second test shows the real `createAppDualCapture({ maxGapMs: 5 })` is the fallback in jest (capability `none`), as `dual-capture.test.ts:362` shows for `dualCapture`. No `jest.mock` is needed, which keeps `features/capture/AGENTS.md`'s rule ("inject a fake through `createDualCapture(fake)`, never `jest.mock` of the module").

**RQ3.** `native-sources.test.ts:131` (`close.indexOf('unwatchAll()')` before `unbindAll`) and `:133` (`bind.indexOf('unwatchAll()')` before `p.unbindAll()`) pass when `unwatchAll()` is removed, because -1 is less than any index. The same shape sits at `:147` for Swift (`settle` is asserted `> -1` at `:146`, but `waiters.removeAll()` is not). The fix is an `indexOf(...)` `toBeGreaterThan(-1)` for each index before comparing, with a negative control (delete the call from the source text held in the test, see Evidence on how the existing self-checks work at `:199-210`).

**RQ4.** The iOS fault is the unnamed toggle. Replace `swapInputs` with a swap to a named target input: `useInput(session, target) -> Bool` (answers true when the target is already in, swaps otherwise, and re-adds the removed input when the swap is refused, as `swift:434-438` does now). Then (a) at the start of `captureInTurn`, call it for `frontInput` and reject `busy` (without a shot) if it answers false, so a session whose previous swap back was refused never shoots the wrong camera as `front`; (b) for the swap to back, keep the existing guard at `swift:395`; (c) after the second shot, call it for `frontInput` and use the result: when refused, the pair just taken is still correct (its front was taken with the front input in, its back with the back input in, and the swap to back had succeeded), so it is returned, and the refusal is caught by (a) at the next capture. The result must not be dropped: remove `@discardableResult`. Every failure path of the second shot already runs the swap back before `store` (`swift:406` precedes `:411`), so (c) covers them by the same call. Considered and rejected: failing the pair on a refused swap back (discards a good pair) and setting `sessionFault` (an `interruptionEnded` notification clears it, `swift:518`, while the wrong input is still in).

**RQ5.** The statement goes in four places: `modules/dual-capture/src/types.ts:5-6` (`CaptureCapability`, and `CapturePair.gapMs` at `:14-18`), `docs/adr/0004-dual-capture-module.md` (line 11 carries the `gapMs` sentence), `features/capture/AGENTS.md` (Rules) and `apps/mobile/AGENTS.md` (the `features/capture/` row). Wording: capability is what the device can do at most; `open` may settle on sequential (iOS over the hardware or pressure cost budget, `swift:244`); `pair.mode` is what a snap records (AC-4.9). Sequential `gapMs` is measured from the first saved photo to the second saved photo and so includes the swap or rebind (Android `kt:365,379`; iOS `swift:386,401`); the limit applies to that figure, and S-1 V2/V4 measure it on hardware (`docs/spikes/S-1.md:19,21,38`). The review notes the types.ts claim "between the two exposures" (`types.ts:15`) is wrong for the same reason (RT36) and the doc fix corrects it in passing.

**RQ6. Round 1's first-pass fixes.** All present; each with its test:

| Fix | Code | Test |
| --- | --- | --- |
| Android background-close rebind (F-C1, RT1) | `alive(id)` before each `bindOne` in a callback (`kt:366`, `:380`); `closeSession` bumps `sessionId` (`kt:297`) | `native-sources.test.ts:117-123` (text: `unguarded(body, 'bindOne(', 'if (!alive(id))', ...)`, with a self-check at `:199-210`); device check V13 |
| iOS closeSession settles in-flight PhotoWaiters (F-M1, RT2/RT22) | `pending?.settle` before `waiters.removeAll()` (`swift:281`, `:296`) | `native-sources.test.ts:142-148` (text; the `-1` weakness of RT41 does not affect `settle`, which has an index check, but `waiters.removeAll()` has none) |
| bound on the wrapper's serial chain (F-M2, RT23) | `bounded` (`dual-capture.ts:114-139`) | `dual-capture.test.ts:196-235` (fake timers; the carried review records a negative control) |
| sessionFault clearing (F-M3, RT4) | `kt:269` | `native-sources.test.ts:137-140` (text) |
| CameraState observers removed (F-M4, RT17) | `watched`, `unwatchAll` (`kt:63`, `:285-288`), used in `closeSession` and `bindOne` | `native-sources.test.ts:125-135` (text, with the RT41 hole) |
| orphan cache photos deleted (F-M5, RT3/RT19/RT24) | native `discardFile` and partial-failure deletes (`kt:343-358`, `:373`, `:381`, `:393`; `swift:369`, `:415`), wrapper `discard` (`dual-capture.ts:102-110`, `:175-181`) | `dual-capture.test.ts:151-194` (wrapper); `native-sources.test.ts:159-164` (discard confinement, text). The native partial-failure deletes have no text assertion. |

Gaps to fix this round: RT41 (the observer test's hole) and, as a small addition, no test pins that the native failure paths delete the files they wrote. That second gap is not a review finding; the planner may add one text assertion (every sequential failure exit in Kotlin calls `discardFile(f)`) while it writes the RT31 assertion, or leave it (the carried review lists it as confirmed, not open).

**RQ7. Merge check.** `git diff --cached HEAD -- apps/mobile/AGENTS.md` shows the slice adds two layout rows (`features/capture/`, `modules/dual-capture/`), changes the Camera tech row, replaces the first Boundaries bullet (`AGENTS.md:58`), and edits the second bullet (`:59`), which keeps W16b live-client's text (`lib/live/`, the socket rule in `features/live/`, `source-guard.test.ts`) and adds "Since W16b `app.config.ts` declares the camera, always ... wp4-capture-lib supplies the adapter". No conflict markers (`grep -c '<<<<<<<\|>>>>>>>'` is 0 in both files). Order is sound: the dual-capture bullet first, the shared D6/D12 bullet second, Push third. One wording point to confirm by the implementer: the two slices' "W16b" tags are both used (`features/live/` rows say "W16b", the new rows say "W16b, wp4-dual-capture-module"), which reads fine because the slice name disambiguates. `docs/DECISIONS.md`: two W16b sections sit at lines 1249 (`wp4-mobile-live-client`) and 1265 (`wp4-dual-capture-module`), both before `## David's decisions` (line 1286); keep-both holds and the dual-capture section ends with item 16. This round adds item 17 there.

## Selected Approach

Fix RT31 with one shared Kotlin helper, RT32 with a native-bound factory over an injectable binder, RT44 with a named-target input swap plus a front-input precheck, and the rest as test and doc edits, all inside the allowed paths.

**Rationale:** Every change stays in files the slice already owns and uses its patterns: the session-identity guard (`alive(id)`, `kt:314`) for the closed exits, the `unguarded` text matcher for the native rule (`native-sources.test.ts:58-66`), the fake native module for wrapper tests (`dual-capture.test.ts:21-34`), and the existing doc places. It follows the review's own recommended actions for RT31, RT32, RT41, RT44 and RT48, and its Failure analysis (one rule for every exit: rebind front or mark the fault). It needs no new dependency, no new native function and no contract change.

**Pattern reference:** `DualCaptureModule.kt:385-390` (the success path's rebind-or-fault block, which becomes the helper); `dual-capture.ts:81-86` (`createDualCapture` options); `native-sources.test.ts:58-66` (`unguarded`) and `:199-210` (matcher self-check).

**Implementation impact (preview, not a plan):**

- `modules/dual-capture/android/.../DualCaptureModule.kt`: add `restoreFront(p, o, front, id)`: returns at once when `!alive(id)`; else `bindOne(p, o, DEFAULT_FRONT_CAMERA, front)` in a try, on a throw `sessionFault = "busy"` and `faultCritical = true`. Call it on the back-bind failure (`kt:372`), the back-shot failure (`kt:392`), a nested `shoot(back, ...)` throw (RT35, wrap `kt:378` in a try whose catch restores front, discards the front file and settles the failure) and on the success path (replacing `kt:385-390`). Each calls it before `job.settle`, so the next `capture` sees the restored state. Update the file header to say every exit after the back bind restores front or marks the fault.
- `modules/dual-capture/ios/DualCaptureModule.swift`: replace `swapInputs` by a named-target `useInput(_ session:, _ target:) -> Bool` without `@discardableResult`; precheck front at the start of `captureInTurn`; use the result after the second shot (see RQ4). Update the header comment.
- `features/capture/dual-capture.ts` and `index.ts`: add `bindNative(native)` (name for the planner to fix) and `createAppDualCapture`; export `createAppDualCapture`; update the file header (the gap limit and timeout reach the real module through it; `gapMs` includes the swap or rebind). `dualCapture` stays as the default-options instance.
- `features/capture/native-sources.test.ts`: RT41 index assertions; a new test that every failure exit after the Android back bind calls `restoreFront(` (use `unguarded` with `restoreFront(` as the guard and the catch, `{ e ->`, and `{ b ->` entries), that `restoreFront` checks `alive(id)`, calls `bindOne(` with the front selector and sets `faultCritical = true`; a Swift test that no `useInput(` call discards its result and that `captureInTurn` calls it for the front input before its first `shoot(`; fix the section end marker at `:152` (`@discardableResult`, which goes away) to the next function's name; add matcher self-checks for the new guard.
- `features/capture/dual-capture.test.ts`: tests for `bindNative(fake)(options)` (gap limit and timeout pass through) and for the real `createAppDualCapture` being the fallback under jest-expo.
- Docs: `modules/dual-capture/src/types.ts` (capability upper bound, `mode` authoritative, `gapMs` wording), `modules/dual-capture/AGENTS.md`, `features/capture/AGENTS.md` (table row, `maxGapMs` rule names `createAppDualCapture`), `apps/mobile/AGENTS.md` (the `features/capture/` row), `docs/adr/0004-dual-capture-module.md`, `docs/spikes/S-1.md` (new V14 for RT31: on an Android device without a concurrent pair, hold the back camera from another app during a capture; the capture fails typed, and a later capture works or fails `busy` until `close` and `open`; note in the VERIFY list that the gap includes the swap), `docs/DECISIONS.md` (item 3 names the factory; a one-line item 17 for round 2).
- Verification: `node scripts/check.mjs` exits 0 with the slice staged (`npm ci` first). The slice's native behaviour stays VERIFY (S-1); jest proves only the text rules and the wrapper.

## Evidence

### Codebase

- `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:254-259` - `bindOne` unwatches, `unbindAll`, then binds one camera; a throw in the bind leaves nothing bound.
- `DualCaptureModule.kt:318-328` - `capture` returns `not_open` without the state, rejects with `sessionFault` when set, `busy` when `pending`.
- `DualCaptureModule.kt:363-397` - the sequential branch (exit map in RQ1).
- `DualCaptureModule.kt:385-390` - the one place that rebinds front and marks `busy` + `faultCritical` on failure.
- `DualCaptureModule.kt:292-312` - `closeSession`: posts to main, bumps `sessionId`, settles `pending`, unwatches, unbinds, clears state and fault.
- `DualCaptureModule.kt:121-123` - `open` returns early while `openMode != null`.
- `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:384-424` - `captureInTurn`; `:406` the dropped swap result; `:428-442` `swapInputs` toggles.
- `DualCaptureModule.swift:172-175, 187-203, 244-246` - capability versus the multi-cam fallback.
- `DualCaptureModule.swift:279-297` - `closeSession` settles `pending` before `waiters.removeAll()`.
- `apps/mobile/features/capture/dual-capture.ts:81-86, 198-199` - options and the fixed default instance.
- `apps/mobile/features/capture/index.ts:8-16` - the public surface; no native-bound factory.
- `apps/mobile/modules/dual-capture/index.ts:14`, `src/native.ts:10` - `nativeDualCapture` is `requireOptionalNativeModule<DualCaptureNative>('DualCapture')`, null when not linked.
- `apps/mobile/features/capture/boundary.test.ts:52` - `INSIDE` allows only `features/capture/` and `modules/dual-capture/`.
- `apps/mobile/features/capture/native-sources.test.ts:45-66` - `section` and `unguarded`; `:68-69` the entry lists; `:117-135, 142-157` the tests to edit; `:152` the section end marker `@discardableResult` that the Swift change removes.
- `apps/mobile/features/capture/dual-capture.test.ts:21-34` (fake native), `:196-235` (fake-timer pattern), `:362` (the app instance is the fallback under jest-expo).
- `apps/mobile/features/capture/AGENTS.md` - `maxGapMs` rule and the `dual-capture.ts` table row to update.
- `apps/mobile/modules/dual-capture/src/types.ts:5-6, 14-18` - the capability and `gapMs` docs.
- `docs/DECISIONS.md:1265-1284` - the slice's section, items 1 to 16; `:1286` `## David's decisions`.
- `docs/spikes/S-1.md:18-30, 34-39` - V1 to V13 and the VERIFY list.

### External

- None. No platform API was checked against vendor documentation this round: the CameraX and AVFoundation names stay S-1 V12, unchanged. The recovery behaviour of `bindToLifecycle` after a failed bind is not verified by an agent and is the new device check V14.

### Conventions Observed

- The native rule is asserted as text with `section` and `unguarded`, each with a self-check - `native-sources.test.ts:45-66, 199-210`.
- The wrapper is tested against a hand-written fake native module, never `jest.mock` - `dual-capture.test.ts:21-34`; `features/capture/AGENTS.md` Rules.
- Each review round adds one numbered decision item and keeps the earlier ones - `docs/DECISIONS.md:1265-1284` (items 15 and 16 are round 2).
- Native rules that cannot be run are a numbered S-1 check, V1 to V13 - `docs/spikes/S-1.md:18-30`.

## Alternatives Evaluated

### Alternative A: On a failed back bind or shot, close the session so `open` rebinds

- Summary: call `closeSession()` on the failure paths instead of rebinding front; the wrapper sees `not_open` and marks itself closed; the caller reopens.
- Pros: one line; no second bind attempt that can fail again.
- Cons: the wrapper's next `capture` is `not_open`, so every caller must reopen after a capture failure, and a close settles other state (it bumps `sessionId` and clears `pending` while the settle is in flight).
- Rejected because: the review's recommended action names rebind first and a fault second; a rebind keeps the session usable when the back camera was only briefly held (RT31), and the success path already does the same (`kt:385-390`).

### Alternative B: A `createAppDualCapture(options)` that calls `createDualCapture(nativeDualCapture, options)` directly

- Summary: the review's own example.
- Pros: the smallest diff.
- Cons: under jest-expo `nativeDualCapture` is null (DECISIONS item 8), so the option pass-through cannot be observed; the review's "test that it passes `maxGapMs` and `captureTimeoutMs` through under jest-expo" cannot be met by it.
- Rejected because: the binder form is the same function with one more indirection and gives a real test. `createAppDualCapture` still exists with the review's name.

### Alternative C: Export `nativeDualCapture` from `features/capture` and let callers build their own

- Summary: re-export the binding.
- Pros: callers keep full control.
- Cons: breaks the reason for the door (ADR-0004, T17): callers would hold the raw native module, including `discard`.
- Rejected because: `DualCapture` deliberately omits `discard` (`dual-capture.ts:27`); a factory returning `DualCapture` keeps that.

### Alternative D: iOS fail the pair or set `sessionFault` when the swap back is refused

- Summary: the review's other option for RT44.
- Pros: reports the refusal at once.
- Cons: discards a correct pair; `sessionFault` clears on `interruptionEnded` (`swift:518`) while the wrong input stays in.
- Rejected because: the front precheck at the next capture covers the refusal with no lost pair and no state that can go stale.

## Open Decisions for the User

- None blocking. Decisions taken unattended, recorded in the plan and DECISIONS item 17 for David to override:
  - A refused swap back on iOS returns the pair just taken and rejects the next capture `busy` (RQ4); the alternative is failing the pair.
  - After a failed Android front rebind the session holds a critical `busy` fault until the caller's `close` then `open`; this round does not make `open` reopen a faulted session (recommendation: leave it, since the caller falling back to the prompt path already closes; revisit if S-1 V14 shows it is common).
  - The factory is named `createAppDualCapture`, after the review's example.

## Potential Next Research

- RT13/RT42 (boundary matcher misses a relative import from a sibling under `modules/`) and RT38 (`NativeModules.DualCapture`) - Reason: guard edge cases, NOTE severity, not part of this round's work list. Reference: carried review rows RT13, RT38, RT42.
- RT43 (no test pins that a simultaneous pair over the gap limit is accepted) - Reason: NOTE, a one-line test the implementer may add while in `dual-capture.test.ts`. Reference: carried review RT14, RT43.
- A `open` that reopens a session holding a critical fault - Reason: would make the fault after a failed rebind self-healing; needs S-1 V14 data first. Reference: `DualCaptureModule.kt:121-123`.
