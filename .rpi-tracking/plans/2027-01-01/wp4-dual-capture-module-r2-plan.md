<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-dual-capture-module-r2 | agent: plan:wp4-dual-capture-module-r2 -->
# Implementation Plan: wp4-dual-capture-module-r2 (rework round 2 of the production dual-capture module, W16d)

**Research:** `.rpi-tracking/research/2027-01-01/wp4-dual-capture-module-r2-research.md`
**Date:** 2027-01-01
**Task kind:** change - STAGE-INPUT `taskKind`; a rework round of an existing, unmerged feature (research §Start Gates)
Recurrence verdict: DOWN - the class "a native capture failure path that leaves the session unusable or mislabelled" goes down because one shared Kotlin restore helper, a named-target iOS input swap whose result cannot be dropped, and text assertions that fail when any failure exit skips them pin every exit, not only the ones fixed today

Start gates (research §Start Gates): already shipped NO, premise CONFIRMED, task kind change. Nothing blocks. Unattended: the planner ran with nobody present; the Agent tool is not available, so the design check the skill may delegate was done in this context against the staged Kotlin, Swift and test sources (line numbers below re-read at plan time and match the research).

## Overview

Fix round 1's open review findings (Major RT31, RT32/RT49; Minor RT41, RT44/RT34, RT48, with RT35 folded into RT31) in `apps/mobile/modules/dual-capture/` and `apps/mobile/features/capture/`, update the docs that describe them, and record round 2 in one line of the slice's DECISIONS section.

## Objectives

### User Requirements

- "Major RT31: an Android sequential capture whose back bind or back shot fails never rebinds the front camera and sets no fault ... restore the front binding or set a recoverable fault on every failure path, with a test where feasible and a VERIFY item." — Source: task (STAGE-INPUT `task`)
- "Major RT32/RT49: export a factory bound to the native module that takes the max gap, so the server setting dual_capture_max_gap_ms reaches the real module instead of a fixed 1500; record that sequential gapMs includes the swap or rebind." — Source: task
- "RT41 (the F-M4 order assertions must fail when unwatchAll is removed: assert each index is found)" — Source: task
- "RT44/RT34 (iOS must not ignore a refused swap back to front; the next pair's front and back must stay correctly labelled)" — Source: task
- "RT48 (document that capability is an upper bound and pair.mode is authoritative)" — Source: task
- "confirm round 1's first-pass fixes (the Android background-close rebind, iOS closeSession settling in-flight PhotoWaiters, a bound on the wrapper's serial chain, sessionFault clearing, CameraState observers removed, orphaned cache photos deleted) are present and tested; fix any that are not." — Source: task
- "Record round 2 in one line in the slice's DECISIONS section." — Source: task
- "apps/mobile/AGENTS.md ... and docs/DECISIONS.md (keep-both) were merged by hand: check order and wording." — Source: task
- Bounds: edit only `apps/mobile` and `docs`; not `scripts/spikes/` or `features/live`; no new npm dependency; no migration; never a native build; synthetic only; no deploy, az, gh, eas or git remote call. — Source: task
- "node scripts/check.mjs exits 0 with the slice staged." — Source: task

### Derived Objectives

- Fold RT35 (a synchronous throw of the nested back `shoot` escapes the front callback and leaves `pending` set) into the RT31 fix: it is a failure exit of the same branch. — Derived from: research §Scope assumptions, §RQ1 exit map
- Make the option pass-through observable under jest-expo, where `nativeDualCapture` is null, by binding the native module through an exported binder. — Derived from: research §RQ2, §Alternative B
- Correct `types.ts`'s claim that `gapMs` is "between the two exposures" (RT36) while writing the RT49 wording. — Derived from: research §RQ5
- Add one text assertion that every Android sequential failure exit after the front shot deletes the front file, since the native partial-failure deletes have no assertion. — Derived from: research §RQ6 (planner's choice, taken: the new RT31 test reads the same exits)

## Root Cause and Fix

N/A - task kind is change (a rework round of review findings), not a bug with one confirmed root cause; each finding's cause and fix is stated in its checklist step.

## Context

### Files this plan touches

All paths relative to the worktree `C:/dev/af-wt/wp4-dual-capture-module-r2`.

- `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt` — modify (RT31, RT35: `restoreFront` helper; header comment)
- `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift` — modify (RT44/RT34: `useInput` replaces `swapInputs`; front precheck; header comment)
- `apps/mobile/modules/dual-capture/src/types.ts` — modify (RT48, RT49, RT36 doc comments)
- `apps/mobile/modules/dual-capture/AGENTS.md` — modify (RT48/RT49 wording; new native rules)
- `apps/mobile/features/capture/dual-capture.ts` — modify (RT32: `bindNative`, `createAppDualCapture`; header)
- `apps/mobile/features/capture/index.ts` — modify (export `createAppDualCapture`; `bindNative` stays internal, Step 2.2)
- `apps/mobile/features/capture/dual-capture.test.ts` — modify (RT32 tests)
- `apps/mobile/features/capture/native-sources.test.ts` — modify (RT41, RT31, RT44 text assertions; section marker; matcher self-check)
- `apps/mobile/features/capture/AGENTS.md` — modify (table row, `maxGapMs` rule, RT48/RT49)
- `apps/mobile/AGENTS.md` — modify only the `features/capture/` row (RT48); merge check otherwise read-only
- `docs/adr/0004-dual-capture-module.md` — modify (line 11 `gapMs` sentence; capability upper bound; factory)
- `docs/spikes/S-1.md` — modify (V14 for RT31; V2/V4 gap wording; V2 labelling across consecutive captures for RT44)
- `docs/DECISIONS.md` — modify (slice section `## W16b decisions (slice wp4-dual-capture-module, 2027-01-01)`: item 3 names the factory; new item 17)
- `apps/mobile/features/capture/boundary.test.ts` — read-only reference (the `INSIDE` rule the factory must respect)
- `.rpi-tracking/reviews/2027-01-01/wp4-dual-capture-module-review-carried.md` — read-only (the work list)
- `.rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-r2-changes.md` — add (Implement's log; not this plan's edit)

### Standards to follow

- `CLAUDE.md` (worktree) — Commands (`npm ci`, `node scripts/check.mjs`); `Repeat threshold: 3`.
- `AGENTS.md`, `apps/mobile/AGENTS.md` — mobile rules; the Boundaries bullets.
- `apps/mobile/features/capture/AGENTS.md` — tests inject a fake through `createDualCapture(fake)`, never `jest.mock` of the module; the wrapper holds the rules.
- `apps/mobile/modules/dual-capture/AGENTS.md` — native stays thin; nothing compiled by an agent; device checks live in S-1.
- Git stores LF; a test that parses source text folds `\r\n` first (the existing `native-sources.test.ts` loader already does: keep using its `KOTLIN`/`SWIFT` constants).

### External dependencies

- None new. CameraX 1.4.2 and AVFoundation names unchanged (S-1 V12). `bindToLifecycle` behaviour after a failed bind is unverified by an agent: new device check V14 (research §External).

## Adjacent Code

- `DualCaptureModule.kt:254-259` `bindOne` — unwatches, `unbindAll`, binds one camera; reused unchanged by `restoreFront`.
- `DualCaptureModule.kt:292-312` `closeSession` — bumps `sessionId`, settles `pending`, clears `sessionFault`/`faultCritical`; unchanged. It is why `restoreFront` must check `alive(id)` first (a closed session must not be rebound: F-C1).
- `DualCaptureModule.kt:318-328` `capture` entry — rejects with `sessionFault` when set; unchanged, it is what makes a critical `busy` fault visible to every later capture.
- `DualCaptureModule.kt:333-362` simultaneous branch — unchanged; it binds nothing after an asynchronous step.
- `DualCaptureModule.kt:121-123` `open` early return while `openMode != null` — unchanged (research Open Decisions: reopening a faulted session is next research).
- `DualCaptureModule.swift:343-376` `captureBoth` (multi-cam) — unchanged; it swaps nothing.
- `DualCaptureModule.swift:279-297` `closeSession` — unchanged.
- `DualCaptureModule.swift:502-527` `observeSession` (`interruptionEnded` clears `sessionFault`, `:518`) — unchanged; the reason RT44 uses a precheck rather than `sessionFault`.
- `dual-capture.ts:81-199` `createDualCapture` and `dualCapture` — `createDualCapture` unchanged; `dualCapture` stays the default-options instance.
- `features/live/` — reads nothing from capture; out of bounds.

## Simplest Version Considered

Smallest: on Android copy the existing rebind-or-fault block into the two failure callbacks; on iOS check the swap-back result; add `createAppDualCapture = (o) => createDualCapture(nativeDualCapture, o)`; add `> -1` checks; add doc sentences. This plan adds three things to it: (1) one `restoreFront` helper instead of copies, so the next exit added cannot forget it and one text test pins all call sites; it also covers RT35's nested throw, which the copy would miss; (2) a named-target `useInput` plus a front precheck at the start of each sequential capture, because checking only the swap-back result cannot decide what the next pair's first shot is (the toggle is what inverts labels); (3) a `bindNative` binder, because under jest-expo `nativeDualCapture` is null and the pass-through of `maxGapMs`/`captureTimeoutMs` could not otherwise be tested (research §Alternative B).

## Implementation Checklist

### [ ] Phase 0: Setup and characterisation

<!-- parallelizable: false -->

- [ ] Step 0.1: Install Node workspaces at the worktree root: `npm ci` (no new dependency; `package-lock.json` must be unchanged afterwards).
  - Why: research header (node_modules empty); CLAUDE.md Commands
  - Success: `npm ci` exits 0; `git -C C:/dev/af-wt/wp4-dual-capture-module-r2 status --porcelain package-lock.json apps/mobile/package.json` prints nothing
  - Validation: `npm ci`
- [ ] Step 0.2: Characterise: run the capture suites on the staged tree before any edit and record the pass count in the changes log.
  - Why: CLAUDE.md non-negotiable 2 (characterisation before AI code merges); research §RQ6
  - Success: `features/capture` tests pass; count recorded
  - Validation: `npm --prefix apps/mobile test -- features/capture`

### [ ] Phase 1: Android sequential failure exits (RT31, RT35)

<!-- parallelizable: true -->

- [ ] Step 1.1: Add `private fun restoreFront(p: ProcessCameraProvider, o: LifecycleOwner, front: ImageCapture, id: Long)` to `DualCaptureModule.kt`, placed directly after `private fun alive(` (kt:314) and before `private fun capture(`. Body: `if (!alive(id)) return`; then `try { bindOne(p, o, CameraSelector.DEFAULT_FRONT_CAMERA, front) } catch (e: Exception) { sessionFault = "busy"; faultCritical = true }`. One-line comment: every sequential exit after the back bind calls it before it settles, so the session is front-bound again or holds a critical `busy` fault until `close` (RT31).
  - Why: research §RQ1 (helper from the success block kt:385-390), §Selected Approach
  - Success: the function exists with the `alive(id)` check as its first statement, a `bindOne(` with `DEFAULT_FRONT_CAMERA`, and `faultCritical = true` in its catch
  - Validation: Step 4.1 text test
- [ ] Step 1.2: In `capture()`'s sequential branch (kt:363-397) call `restoreFront(p, o, front, id)` on every exit after the back bind is attempted, before `job.settle(...)`:
  - the back-bind catch (kt:372-377): `discardFile(f)`, `restoreFront(p, o, front, id)`, settle `busy` (unchanged message);
  - the nested `shoot(back, ...)` call (kt:378): wrap it in `try { ... } catch (e: Exception) { discardFile(f); restoreFront(p, o, front, id); job.settle(Result.failure(DualCaptureException(faultOf(e), e.message ?: "Capture failed"))) }` (RT35);
  - the back-shot failure callback `{ e -> ... }` (kt:392-395): `discardFile(f)`, `restoreFront(p, o, front, id)`, settle the error;
  - the success path (kt:385-390): replace the inline try/catch with `restoreFront(p, o, front, id)`.
  The two `if (!alive(id))` closed exits (kt:366-369, :380-384) stay as they are and do not call it. The front-shot failure (kt:396) stays: front is still bound.
  - Why: research §RQ1 exit table; review RT31 recommended action; RT35
  - Success: four `restoreFront(` call sites in `capture()`; no remaining inline `bindOne(p, o, CameraSelector.DEFAULT_FRONT_CAMERA` in `capture()`; every `{ e ->` and `catch (e: Exception)` inside the sequential branch after `{ f ->` has `discardFile(f)` and `restoreFront(` before its `job.settle`
  - Validation: Step 4.1 text test
- [ ] Step 1.3: Update the `DualCaptureModule.kt` header comment (lines 1-13): add one sentence, "Sequential failure (review round 3, RT31): every exit after the back bind is attempted restores the front binding through `restoreFront`, or, when that bind fails too, holds a critical `busy` fault until `close`, so a failed capture never leaves the session unbound." Also state that sequential `gapMs` runs from the front saved callback to the back saved callback and so includes the back bind (RT49).
  - Why: research §Selected Approach (header), §RQ5
  - Success: header names `restoreFront` and the gap wording
  - Validation: (manual verification) read the header

### [ ] Phase 2: Native-bound factory (RT32/RT49)

<!-- parallelizable: true -->

- [ ] Step 2.1: In `apps/mobile/features/capture/dual-capture.ts`, after `createDualCapture` and before `export const dualCapture` (line 199), add:
  - `export function bindNative(native: DualCaptureNative | null): (options?: DualCaptureOptions) => DualCapture { return (options = {}) => createDualCapture(native, options); }`
  - `export const createAppDualCapture = bindNative(nativeDualCapture);` with a comment: the app builds its instance here with the server's `dual_capture_max_gap_ms` (and, if ever needed, `captureTimeoutMs`); `dualCapture` is the default-options instance.
  Update the file header bullet at line 8: `maxGapMs` reaches the real module through `createAppDualCapture({ maxGapMs })`; sequential `gapMs` includes the swap (iOS) or rebind (Android).
  - Why: research §RQ2, §Alternative B; review RT32/RT49
  - Success: both exports exist; `npm --prefix apps/mobile run typecheck` passes
  - Validation: `npm --prefix apps/mobile run typecheck`
- [ ] Step 2.2: In `apps/mobile/features/capture/index.ts` add `createAppDualCapture` to the `./dual-capture` export list (alphabetical, after `DEFAULT_MAX_GAP_MS`/type entries, before `createDualCapture`). Do not export `bindNative` from the door: it takes a raw native module, which outside callers must not hold (research §Alternative C); tests import it from `./dual-capture` directly.
  - Why: research §RQ2, §Alternative C (ADR-0004, T17)
  - Success: `import { createAppDualCapture } from '@/features/capture'` typechecks; `bindNative` is not in `index.ts`
  - Validation: `npm --prefix apps/mobile run typecheck`
- [ ] Step 2.3: Add to `apps/mobile/features/capture/dual-capture.test.ts` a `describe('createAppDualCapture and bindNative (RT32)')` with, using the existing `fake(...)` helper (test lines 21-34), no `jest.mock`:
  - `bindNative(fake)({ maxGapMs: 2500 })` accepts a sequential pair with `gapMs: 2000`, and `bindNative(fake)()` rejects the same pair `gap_exceeded` (default 1500);
  - `bindNative(fake)({ captureTimeoutMs: 50 })` with a native `capture` that never settles rejects `capture_failed` after advancing fake timers 50 ms, following the pattern at test lines 196-235;
  - `createAppDualCapture({ maxGapMs: 5 })` under jest-expo answers capability `none` (the fallback), as line 362 shows for `dualCapture`.
  - Why: research §RQ2; review RT32 test request
  - Success: three new tests pass; a negative control (temporarily make `bindNative` ignore `options`) fails the first two; it is recorded in the changes log and reverted by editing the line back (the tree is staged, not committed, so no `git checkout --`)
  - Validation: `npm --prefix apps/mobile test -- features/capture/dual-capture.test.ts`

### [ ] Phase 3: iOS sequential labelling (RT44/RT34)

<!-- parallelizable: true -->

- [ ] Step 3.1: In `DualCaptureModule.swift` replace `swapInputs` (lines 428-442, with its `@discardableResult`) by `private func useInput(_ session: AVCaptureSession, _ target: AVCaptureDeviceInput?) -> Bool` with no `@discardableResult`. Body: `guard let frontIn = frontInput, let backIn = backInput, let into = target else { return false }`; `if session.inputs.contains(into) { return true }`; `let out = into === frontIn ? backIn : frontIn`; then the existing begin/remove/`canAddInput` refusal re-add/commit logic, answering false on refusal and true after the add. Comment: swaps to a named input, so a refused swap can never invert which camera the next shot uses (RT44).
  - Why: research §RQ4
  - Success: no `swapInputs` and no `@discardableResult` left in the file; `useInput` answers `Bool`
  - Validation: Step 4.2 text test
- [ ] Step 3.2: In `captureInTurn` (swift:378-426):
  - before the first `shoot(output)` (line 384), add `guard useInput(session, frontInput) else { finish(.failure(fault("busy", "The front camera could not be switched back in"))); return }` (implicit self, synchronous: no asynchronous step precedes it, so no `alive(id)` guard is needed);
  - the swap to back (line 395): `guard self.useInput(session, self.backInput) else { ... }` with the existing `busy` failure;
  - the swap back (line 406): replace `self.swapInputs(session)` with
    `if !self.useInput(session, self.frontInput) {` / `  // RT44: the back input is still in. This pair is correct (front was shot with the front input in, back with the back input in); the next capture's front precheck refuses busy until the swap succeeds.` / `}`
    (OD-1). The store and `finish` block below is unchanged, so the pair just taken is returned either way, and no `useInput` result is dropped.
  - Why: research §RQ4 (a), (b), (c)
  - Success: `captureInTurn` calls `useInput(` before its first `shoot(output)`; every `useInput(` call's result is used
  - Validation: Step 4.2 text test
- [ ] Step 3.3: Update the Swift header comment: the sequential path swaps to a named input and refuses a capture `busy` when the front input cannot be restored (RT44); sequential `gapMs` runs from the first photo callback to the second and so includes the swap and second processing (RT49); `capability()` is an upper bound (`openSession` may settle on sequential over the hardware or pressure budget, swift:195-200, :244-246) (RT48).
  - Why: research §RQ4, §RQ5
  - Success: header carries the three sentences
  - Validation: (manual verification) read the header

### [ ] Phase 4: Text assertions (RT31, RT41, RT44)

<!-- parallelizable: false -->

- [ ] Step 4.1: In `apps/mobile/features/capture/native-sources.test.ts` add `it('Kotlin restores the front camera or holds a fault on every sequential failure after the back bind (RT31, RT35)')`:
  - `const helper = section(KOTLIN, 'private fun restoreFront(', 'private fun capture(')`; expect `helper.indexOf('if (!alive(id)) return')` to be `> -1` and less than `helper.indexOf('DEFAULT_FRONT_CAMERA')` (itself `> -1`), and `helper` to contain `faultCritical = true`;
  - `const body = section(KOTLIN, 'private fun capture(', 'private fun shoot(')`; `const seq = section(body, '{ f ->', '// A synchronous throw')` (the sequential branch only: the outer `catch (e: Exception)` at kt:398, which settles a synchronous throw before any file exists, lies after that comment and is excluded); expect `body` not to contain `CameraSelector.DEFAULT_FRONT_CAMERA`;
  - for each failure entry in `seq` (every `catch (e: Exception)` and every `{ e ->` after the first `bindOne(p, o, CameraSelector.DEFAULT_BACK_CAMERA`), the text between the entry and the next `job.settle(` contains `discardFile(f)` and `restoreFront(`; expect at least 3 such entries (back-bind catch, nested-shoot catch, back-shot `{ e ->`), so the test fails if the loop finds none;
  - the success path: the text between `{ b ->`'s `if (!alive(id))` block end and `Result.success(` contains `restoreFront(`.
  Also add one self-check in `describe('the session-guard matcher (self-check)')`-style for the entry scan: a source string with a catch that lacks `restoreFront(` is flagged. Implement the scan as a small local function `exitsMissing(seq, needles)` beside `unguarded`, returning the offsets of entries whose settle-span lacks a needle, and self-check it with one failing and one passing string.
  - Why: research §Selected Approach (native-sources), review RT31 "a test where feasible"; §RQ6 gap (discard on failure)
  - Success: the test passes on the Phase 1 tree; deleting any one `restoreFront(` call from `KOTLIN` (the test's in-memory text, via the self-check) makes `exitsMissing` non-empty
  - Validation: `npm --prefix apps/mobile test -- features/capture/native-sources.test.ts`
- [ ] Step 4.2: In the same file:
  - the Swift unguarded test (lines 150-157): change the section end `'@discardableResult'` to `'private func useInput('` and the call list `'self.swapInputs('` to `'self.useInput('`;
  - add `it('Swift swaps to a named input, never drops the result and checks front before the first shot (RT44)')`: `SWIFT` does not contain `swapInputs` nor `@discardableResult`; `SWIFT` does not match `/^\s*(self\.)?useInput\(/m` (a call on its own line drops its result); `const turn = section(SWIFT, 'private func captureInTurn(', 'private func useInput(')`; `turn.indexOf('useInput(session, frontInput)')` is `> -1` and less than `turn.indexOf('shoot(output)')` (itself `> -1`).
  - Why: research §RQ4, §Selected Approach; review RT44/RT34
  - Success: both tests pass on the Phase 3 tree
  - Validation: `npm --prefix apps/mobile test -- features/capture/native-sources.test.ts`
- [ ] Step 4.3: RT41: in the F-M4 test (lines 125-135) assign `const closeUnwatch = close.indexOf('unwatchAll()')`, `const closeUnbind = close.indexOf('provider?.unbindAll()')`, `const bindUnwatch = bind.indexOf('unwatchAll()')`, `const bindUnbind = bind.indexOf('p.unbindAll()')`, expect each `toBeGreaterThan(-1)` before the two order comparisons. In the F-M1 Swift test (lines 142-148) add `expect(close.indexOf('waiters.removeAll()')).toBeGreaterThan(-1)`. Negative control: run the test once with `unwatchAll()` removed from the in-memory text (e.g. a throwaway local `KOTLIN.replace(...)` in a scratch copy of the assertion, not committed) and record in the changes log that it fails.
  - Why: research §RQ3; review RT41
  - Success: the F-M4 test fails when `unwatchAll()` is absent and passes on the tree
  - Validation: `npm --prefix apps/mobile test -- features/capture/native-sources.test.ts`

### [ ] Phase 5: Documentation (RT48, RT49, RT36, round record)

<!-- parallelizable: true -->

- [ ] Step 5.1: `apps/mobile/modules/dual-capture/src/types.ts`: on `CaptureCapability` (lines 5-6) say it is what the device can do at most; `open` may settle on sequential (iOS over the multi-cam hardware or pressure budget); `CapturePair.mode` is what a pair records and is authoritative (AC-4.9). On `CapturePair.gapMs` (lines 14-18) replace "between the two exposures" with: measured from the first saved photo to the second, so in sequential mode it includes the swap (iOS) or rebind (Android); 0 when simultaneous; the gap limit applies to this figure.
  - Why: research §RQ5; review RT48, RT49, RT36
  - Success: both comments carry the wording; typecheck passes
  - Validation: `npm --prefix apps/mobile run typecheck`
- [ ] Step 5.2: `apps/mobile/features/capture/AGENTS.md`: table row for `dual-capture.ts` (line 7) becomes `createDualCapture(native, { maxGapMs, captureTimeoutMs })`, `bindNative`, the app factory `createAppDualCapture(options)`, the fallback `fallbackDualCapture` and the default instance `dualCapture`; Rules line 18 becomes: `maxGapMs` is a parameter because `dual_capture_max_gap_ms` is a server setting (default 1500, TECH-SPEC:352): the caller that reads it builds its instance with `createAppDualCapture({ maxGapMs })`; add a Rules bullet: capability is an upper bound, `pair.mode` is authoritative, sequential `gapMs` includes the swap or rebind.
  - Why: research §RQ5, §RQ2
  - Success: the file names `createAppDualCapture` and the three facts
  - Validation: (manual verification) read the file
- [ ] Step 5.3: `apps/mobile/modules/dual-capture/AGENTS.md`: add the two native rules (Android: every sequential exit after the back bind calls `restoreFront`; iOS: swaps to a named input via `useInput`, whose result is never dropped, with the front precheck) and the capability/`gapMs` facts.
  - Why: research §Selected Approach (docs)
  - Success: file names `restoreFront`, `useInput`, the upper-bound rule
  - Validation: (manual verification) read the file
- [ ] Step 5.4: `apps/mobile/AGENTS.md`: in the `features/capture/` layout row add "capability is an upper bound; `pair.mode` is authoritative; build the instance with `createAppDualCapture({ maxGapMs })`". Merge check (task): confirm the Boundaries bullets read dual-capture bullet first, shared D6/D12 bullet second (keeping W16b live-client's `lib/live/`, socket rule and `source-guard.test.ts` text), Push third, and no conflict marker; change nothing else. Record the result in the changes log.
  - Why: research §RQ7, §RQ5; task merge check
  - Success: one row edited; `grep -c '<<<<<<<\|>>>>>>>' apps/mobile/AGENTS.md docs/DECISIONS.md` prints 0 for both
  - Validation: `grep -c '<<<<<<<\|>>>>>>>' apps/mobile/AGENTS.md docs/DECISIONS.md`
- [ ] Step 5.5: `docs/adr/0004-dual-capture-module.md` line 11: replace "`gapMs` is the measured time between the two exposures" with the Step 5.1 wording; add that capability is an upper bound and `pair.mode` authoritative; add that the app builds its wrapper with `createAppDualCapture({ maxGapMs })` so the server setting reaches the real module (review round 3).
  - Why: research §RQ5; review RT32, RT48, RT49
  - Success: line 11 no longer says "between the two exposures"
  - Validation: `grep -n "between the two exposures" docs/adr/0004-dual-capture-module.md apps/mobile/modules/dual-capture/src/types.ts` prints nothing
- [ ] Step 5.6: `docs/spikes/S-1.md`: add row `| V14 | An Android sequential capture whose back camera fails (review round 3, RT31) | on an Android device without a concurrent pair, open, then hold the back camera from another app (a camera app in split screen) and capture; release it and capture again | the first capture fails typed (`busy` or the camera code); the front preview comes back; the second capture works, or fails `busy` on every try until `close` then `open`, after which it works; no orphan file in `cacheDir/DualCapture/` | | |` after V13; in V2 and V4 expected results add "`gapMs` includes the swap (iOS) or rebind (Android)"; in V2 add "over ten consecutive captures `front` is always the selfie camera (RT44)". Add V14 to the VERIFY list at lines 34-39.
  - Why: research §Selected Approach (docs), §External; task "a VERIFY item"
  - Success: V14 row exists and the VERIFY list names it
  - Validation: `grep -n "V14" docs/spikes/S-1.md`
- [ ] Step 5.7: `docs/DECISIONS.md`, slice section `## W16b decisions (slice wp4-dual-capture-module, 2027-01-01)` (lines 1265-1284): in item 3 (the wrapper/`maxGapMs` item) name `createAppDualCapture`; append exactly one line as item 17 directly after item 16 and before `## David's decisions`: `17. **Rework round 2 (slice wp4-dual-capture-module-r2, review round 3; RT31, RT32/RT49, RT35, RT41, RT44/RT34, RT48).** Android restores the front camera or holds a critical \`busy\` fault after every sequential failure; the app builds its wrapper with \`createAppDualCapture({ maxGapMs })\`; sequential \`gapMs\` includes the swap or rebind; iOS swaps to a named input and refuses the next capture \`busy\` when the front input cannot be restored (the pair just taken is kept); capability is an upper bound and \`pair.mode\` authoritative. VERIFY (David): S-1 V14.` Do not touch the `wp4-mobile-live-client` section at line 1249.
  - Why: task ("Record round 2 in one line in the slice's DECISIONS section"); research §RQ7, Open Decisions
  - Success: item 17 is one line, sits before `## David's decisions`; items 1-16 unchanged except item 3's name
  - Validation: `grep -n "^17\. \*\*Rework round 2" docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp4-dual-capture-module-r2 add apps/mobile docs .rpi-tracking`, no commit).
  - Commands: `npm --prefix apps/mobile run lint`, `npm --prefix apps/mobile run typecheck`, `npm --prefix apps/mobile test`, then `node scripts/check.mjs` from the worktree root. If check.mjs fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun up to 12 times, logging each retry in the changes log (task: parallel W16c).
- [ ] Step 6.2: Confirm bounds: `git -C C:/dev/af-wt/wp4-dual-capture-module-r2 diff --cached --name-only HEAD` lists no path under `scripts/spikes/`, `apps/mobile/features/live/`, `services/`, `infra/`, no `package.json`/`package-lock.json` change, no migration.
- [ ] Step 6.3: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 6.4: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- Capture suites pass, including the new RT31, RT32, RT41, RT44 tests — Command: `npm --prefix apps/mobile test -- features/capture` — Traces to: task RT31/RT32/RT41/RT44
- Mobile lint and typecheck pass — Command: `npm --prefix apps/mobile run lint` and `npm --prefix apps/mobile run typecheck` — Traces to: CLAUDE.md Commands
- No stale gap wording — Command: `grep -rn "between the two exposures" apps/mobile docs/adr` prints nothing — Traces to: research §RQ5 (RT36)
- No conflict markers from the hand merge — Command: `grep -c '<<<<<<<\|>>>>>>>' apps/mobile/AGENTS.md docs/DECISIONS.md` prints 0 for each — Traces to: task merge check
- No forbidden path or dependency change — Command: `git -C C:/dev/af-wt/wp4-dual-capture-module-r2 diff --cached --name-only HEAD` — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Android front rebind after a failed back camera — How to verify: S-1 V14 on a device without a concurrent pair — Traces to: RT31
- iOS labels stay correct over consecutive sequential captures — How to verify: S-1 V2 (ten captures, `front` always the selfie camera) — Traces to: RT44/RT34
- The native sources compile — How to verify: S-1 V11 (David's first EAS/Gradle build; no agent builds native) — Traces to: task Bounds
- Wording of the hand-merged `apps/mobile/AGENTS.md` Boundaries bullets reads well — How to verify: reviewer reads lines 56-62 — Traces to: task merge check

## Testing

Characterisation first: Step 0.2 runs `features/capture` on the staged round-1 tree and records the count before any edit. The native code cannot run under jest (no native build is allowed), so its rules are pinned as text in `native-sources.test.ts` with the existing `section`/`unguarded` pattern and a new `exitsMissing` scan, each with a self-check that proves the matcher flags a bad string. The wrapper factory is tested against the hand-written fake native module through `bindNative(fake)`, never `jest.mock`. Negative controls: RT41 (the F-M4 test fails with `unwatchAll()` removed), RT32 (the pass-through tests fail when `bindNative` ignores its options), RT31 (the `exitsMissing` self-check flags a catch without `restoreFront(`). Each control is run, recorded in the changes log, and reverted by editing back (never by a `/tmp` restore). Device behaviour stays VERIFY in S-1 (V2, V4, V11, V14).

Why it was not caught: N/A - change, not a bug fix (round 1's text tests asserted the success path only and compared indices without a found check; the review caught it).

## Falsifiable Verification

- Every Android sequential failure exit after the back bind restores the front binding or holds a fault. Fails when: the RT31 test reports an entry offset from `exitsMissing`, or fewer than 3 failure entries are found.
- `restoreFront` never rebinds a closed session. Fails when: the helper section's `if (!alive(id)) return` index is -1 or after `DEFAULT_FRONT_CAMERA`.
- The server's max gap reaches the wrapper over the real module. Fails when: `bindNative(fake)({ maxGapMs: 2500 })` rejects a 2000 ms sequential pair, or `bindNative(fake)()` accepts it.
- The capture timeout passes through the factory. Fails when: `bindNative(fake)({ captureTimeoutMs: 50 })` has not rejected `capture_failed` after 50 ms of fake time.
- The F-M4 order assertions detect a removed `unwatchAll()`. Fails when: the F-M4 test passes on text with `unwatchAll()` removed.
- iOS never drops a swap result and checks front before the first shot. Fails when: `SWIFT` matches `/^\s*(self\.)?useInput\(/m`, contains `swapInputs`/`@discardableResult`, or `useInput(session, frontInput)` is missing or after `shoot(output)` in `captureInTurn`.
- The docs state the upper bound and gap scope. Fails when: `grep -rn "between the two exposures" apps/mobile docs/adr` prints a line, or `grep -n createAppDualCapture apps/mobile/features/capture/AGENTS.md docs/DECISIONS.md` prints nothing.
- The slice passes the repository check. Fails when: `node scripts/check.mjs` exits non-zero for a reason other than the named parallel flakes after 12 retries.

## Bug Class and Guard

N/A - task kind is change; the rework closes review findings of an unmerged feature rather than a shipped defect class. (The mechanical text assertions added in Phase 4 are the slice's own tests, not a class guard.)

## Risks

- `restoreFront`'s own bind can throw again and leave nothing bound — Mitigation: it then sets critical `busy`; `capture` rejects typed until `close`/`open` (kt:327, :310-311); V14 measures how often.
- Step 3.2's comment-only `if` on the swap back may look empty to a reviewer — Mitigation: OD-1 fixes the form and its comment says why the pair is kept.
- The `exitsMissing` scan is text-based and brittle to reformatting — Mitigation: it asserts a minimum entry count (3) so a format change that hides entries fails loudly rather than passing.
- `npm ci` or check.mjs flakes from parallel W16c (`tests/db` XX000, deadlock, jest timeout) — Mitigation: the task's 12-retry rule, each retry logged.
- Naming drift: DECISIONS items 15-16 call round 1's first-pass fixes "review round 2", while the task calls this rework "round 2" — Mitigation: item 17 says "Rework round 2 (slice wp4-dual-capture-module-r2, review round 3)" so both numberings resolve.
- A negative control left in place — Mitigation: revert by editing back; Step 6.1's full test run after the controls.

## Open Decisions (resolve before implementing)

- OD-1: How iOS uses the swap-back result after the second shot (Step 3.2). — Recommended: an `if !self.useInput(session, self.frontInput) { /* comment only */ }` whose body is the RT44 comment: the result is read, the pair just taken is kept, no new state is added, and the next capture's front precheck refuses `busy`. Rejected: a new `lastSwapRefused` flag (state that can go stale), `_ =` (drops the result), failing the pair (OD-2). Impact if deferred: the implementer invents a form, and a dropped result fails Step 4.2.
- OD-2: A refused swap back on iOS keeps the pair just taken and rejects the next capture `busy`, rather than failing the pair. — Recommended: keep the pair (research §RQ4, §Alternative D). Impact if deferred: none; David may override via DECISIONS item 17.
- OD-3: After a failed Android front rebind the session holds a critical `busy` until the caller's `close` then `open`; `open` is not changed to reopen a faulted session. — Recommended: leave it this round; revisit with S-1 V14 data (research Open Decisions). Impact if deferred: a caller that never closes stays on the prompt path, which is the fallback the spec already names (AC-4.8).
- OD-4: The factory is named `createAppDualCapture` and the binder `bindNative`, and only the factory is exported from `features/capture/index.ts`. — Recommended: as stated (review RT32 example; research §Alternative C). Impact if deferred: none.
- OD-5: DECISIONS numbering: item 17 labelled "Rework round 2 ... review round 3". — Recommended: as stated (Risks). Impact if deferred: readers conflate rounds.

## Out of Scope

- RT13/RT42 (boundary matcher misses a relative import from a sibling under `modules/`) and RT38 (`NativeModules.DualCapture`) — Reason: NOTE severity, not in this round's work list (research §Potential Next Research).
- RT43 (a simultaneous pair over the gap limit is accepted) — Reason: NOTE; the implementer may add the one-line test in `dual-capture.test.ts` only if it costs nothing, otherwise leave it.
- `open` reopening a session that holds a critical fault — Reason: needs S-1 V14 data first (OD-3).
- Wiring `createAppDualCapture` into a screen that reads `dual_capture_max_gap_ms` from the server — Reason: no caller exists yet in this slice's paths; the capture screen is a later WP4 slice.
- Any native build, EAS, Gradle or device run — Reason: task Bounds; David's S-1 V11.
- `scripts/spikes/`, `apps/mobile/features/live/`, `services/`, `infra/` — Reason: task Bounds; W16c owns services and infra.
- New npm dependency, migration — Reason: task Bounds.
