<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: implement:wp4-dual-capture-module -->
# Changes: wp4-dual-capture-module (production dual-capture native module, W16b)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-dual-capture-module-plan.md`
**Implementation date:** 2027-01-01
**Cadence:** run-to-handoff (unattended; nobody present to ask for pause-per-phase)

Run notes (unattended): the plan and research were read from the worktree `C:/dev/af-wt/wp4-dual-capture-module` (repository `C:/dev/cotraining`, branch `run/wp4-dual-capture-module`, base bf2f5fb). The repository rules came from the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`; the skill text came from the platform's `.claude/skills/rpi-implement/SKILL.md`. No Agent tool was available, so the work ran in this context. fabrik-data did not run: no schema changed and there is no migration. Nothing was committed: the slice is staged (`git add -A apps/mobile docs`) as the verification requires.

## Summary

Added the DualCapture local Expo module at `apps/mobile/modules/dual-capture/`. It has a TS contract of seven functions, one `requireOptionalNativeModule` binding, Swift on AVFoundation (`AVCaptureMultiCamSession`, or one `AVCaptureSession` that swaps inputs) and Kotlin on CameraX (concurrent camera, or one camera at a time). It opens only in the foreground, closes on background, writes only to the cache, and has no network, photo library, microphone or background code. Added its only door, `apps/mobile/features/capture/`: `createDualCapture(native, { maxGapMs })` serialises calls, refuses `capture` before `open` and `open` on capability `none`, rejects a sequential pair over 1500 ms as `gap_exceeded`, maps every failure to a typed `CaptureError` code (AC-4.8), and falls back to JS (capability `none`) where no native module is linked. Added three guard and behaviour tests: the wrapper against a fake native module, the import boundary with a self-check, and the native hard rules read as text with a self-check. The camera permission is now declared in `app.config.ts`: the iOS usage string in da (the default) and en through `locales`, and Android `CAMERA` only. The two app-config test files now assert that state. Updated the docs: `apps/mobile/AGENTS.md`, ADR-0004, a new `docs/spikes/S-1.md` holding the device checks V1 to V12 for David's phone, and a W16b DECISIONS section. No npm dependency, no migration, no upload, no native build.

Rework round 2 (review `.rpi-tracking/reviews/2027-01-01/wp4-dual-capture-module-review.md`, Needs Rework: 1 Critical, 5 Major, 8 Minor entries) fixed every finding. Both native modules now carry a session identity: every open and close starts a new `sessionId`, a capture checks `alive(id)` after each asynchronous step before it binds (Android), swaps or stores (iOS), and `closeSession` settles the capture in flight with `not_open` before it releases the cameras or the photo delegates (F-C1, F-M1, F-m7). Android keeps and removes its `CameraState` observers and clears a recoverable fault on OPEN (F-M3, F-M4). Both platforms delete the photos they already wrote on every partial failure, and a new eighth native function `discard(uris)`, confined to the module's cache directory and called only by the wrapper, deletes a pair the wrapper refuses (F-M5). The wrapper bounds a native capture at `captureTimeoutMs` (default 10000) and moves on (F-M2), and follows a native `not_open` from `setPreview` and a rejected `close` (F-m3, F-m8). The iOS input errors map to `busy` and every configuration is committed (F-m1, F-m6). Android settles a synchronous throw at the start of a capture (F-m2). The native-sources test checks the new guards as text, and checks the two iOS notifications separately (F-m4). New wrapper tests cover the remaining findings (F-m5 among them). S-1 gains V13. DECISIONS items 7, 11, 12 and 13 are amended, and items 15 and 16 are new.

## Changes

### Added

- `apps/mobile/modules/dual-capture/expo-module.config.json` — module registration (apple `DualCaptureModule`, android `expo.modules.dualcapture.DualCaptureModule`)
- `apps/mobile/modules/dual-capture/index.ts` — re-exports the contract types and the binding, nothing else
- `apps/mobile/modules/dual-capture/src/types.ts` — the native contract: `CaptureCapability`, `CaptureMode`, `CameraPermissionState`, `CapturePair` (`front`, `back`, `mode`, `gapMs`), `NativeErrorCode`, `DualCaptureNative`
- `apps/mobile/modules/dual-capture/src/native.ts` — the only `requireOptionalNativeModule<DualCaptureNative>('DualCapture')`, imported from `expo`
- `apps/mobile/modules/dual-capture/AGENTS.md` — the module directory's rules
- `apps/mobile/modules/dual-capture/ios/DualCapture.podspec` — pod `DualCapture`, iOS 16.4 (as the installed expo-secure-store), `ExpoModulesCore`, `AVFoundation`
- `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift` — the iOS module: seven `AsyncFunction`s, `applicationState == .active` check on the main queue, resign-active, background and `OnAppEntersBackground` close, multi-cam with a hardware-cost fallback to sequential, interruption, runtime-error and system-pressure mapping, JPEGs in `Caches/DualCapture/`
- `apps/mobile/modules/dual-capture/android/build.gradle` — library with `expo-module-gradle-plugin`, namespace `expo.modules.dualcapture`, CameraX `camera-core`, `camera-camera2`, `camera-lifecycle` pinned at 1.4.2
- `apps/mobile/modules/dual-capture/android/src/main/AndroidManifest.xml` — empty manifest (no permission, no service)
- `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt` — the Android module: seven `AsyncFunction`s, `Lifecycle.State.RESUMED` check, `OnActivityEntersBackground` and `OnDestroy` unbind, `ConcurrentCamera` binding or sequential rebind, `CameraState` error mapping, JPEGs in `cacheDir/DualCapture/`
- `apps/mobile/features/capture/errors.ts` — `CaptureErrorCode`, `CaptureError`, `toCaptureError`
- `apps/mobile/features/capture/dual-capture.ts` — `createDualCapture`, `fallbackDualCapture`, `DEFAULT_MAX_GAP_MS`, the app's `dualCapture`
- `apps/mobile/features/capture/index.ts` — the feature's public surface
- `apps/mobile/features/capture/AGENTS.md` — the feature directory's rules
- `apps/mobile/features/capture/dual-capture.test.ts` — 44 tests: the wrapper against a fake native module, and the fallback
- `apps/mobile/features/capture/boundary.test.ts` — 21 tests: the import boundary across `apps/mobile`, with a self-check over 11 bad and 6 good snippets
- `apps/mobile/features/capture/native-sources.test.ts` — 21 tests: the native hard rules as text, with a self-check
- `docs/spikes/S-1.md` — the S-1 device checklist V1 to V12 for David

### Modified

- `apps/mobile/app.config.ts` — header comment (camera declared always, why); `CAMERA_USAGE` da and en marked `COPY FOR DAVID AND COUNSEL TO READ`; `ios.infoPlist` `NSCameraUsageDescription` (da) and `CFBundleAllowMixedLocalizations`; `android.permissions: ['android.permission.CAMERA']`; top-level `locales` da and en
- `apps/mobile/app.config.test.ts` — the D6 describe becomes "W16b: the shell declares the camera only…": it asserts da and en strings, the default, mixed localizations, the same with no flags set, no microphone, photo library or background key, Android `CAMERA` only. The `expo-camera`, `expo-notifications` and `aps-environment` assertions are kept unchanged
- `apps/mobile/app.config.push.test.ts` — with push on: the camera key is exactly `NSCameraUsageDescription`, Android `CAMERA`, no `expo-camera`; the header comment's "D6 block" sentence updated
- `apps/mobile/AGENTS.md` — the Camera row (line 49), the Boundaries line 55 (the checks now exist), line 56's permission clause (the camera is declared since W16b), and two new layout rows `features/capture/` and `modules/dual-capture/`. No other line reflowed
- `docs/adr/0004-dual-capture-module.md` — status Accepted (built W16b), S-1 in `docs/spikes/S-1.md`; a paragraph on the two extra functions, `gapMs`, the wrapper's rules, the error codes, the fallback and the guards
- `docs/DECISIONS.md` — new section `## W16b decisions (slice wp4-dual-capture-module, 2027-01-01)`, 14 items, added only (19 lines added, 0 removed)

### Removed

- none

### Modified in rework round 2

- `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt` — session id and `alive(id)` guards; a `Pending` settled once, also by `closeSession`; the kept observers removed before every unbind; a recoverable fault cleared on OPEN; partial-failure file deletion; `discard`; `closeSession` posts itself to the main looper
- `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift` — session id and `alive(id)` guards; a `Pending` settled by `closeSession` before `waiters.removeAll()`; partial-failure file deletion; `discard`; `deviceInput` maps to `busy`; `beginConfiguration` always balanced
- `apps/mobile/modules/dual-capture/src/types.ts` — `discard(uris)` in the contract (eight functions)
- `apps/mobile/features/capture/dual-capture.ts` — `DualCapture` omits `discard`; the `captureTimeoutMs` bound (`DEFAULT_CAPTURE_TIMEOUT_MS`); refused pairs discarded; `setPreview` follows `not_open`; `close` closes in `finally`
- `apps/mobile/features/capture/index.ts` — exports `DEFAULT_CAPTURE_TIMEOUT_MS`
- `apps/mobile/features/capture/dual-capture.test.ts` — new tests: discard, the timeout under fake timers, a rejected open, `setPreview` `not_open`, a rejected close
- `apps/mobile/features/capture/native-sources.test.ts` — eight functions; the two iOS notifications separately; the session-guard, close-settles, observer, fault-clear and discard-confinement assertions; a self-check for the guard matcher
- `apps/mobile/features/capture/AGENTS.md`, `apps/mobile/modules/dual-capture/AGENTS.md`, `docs/adr/0004-dual-capture-module.md`, `docs/spikes/S-1.md` (V13), `docs/DECISIONS.md` (items 7, 11, 12 and 13 amended, 15 and 16 added, all inside this slice's own W16b section)

## Validation

### Phase 0: Install

- `npm ci` (worktree root): pass (exit 0; deprecation warnings only)
- `uv sync --project services/api`: pass (exit 0)
- `node -e "console.log(require('expo-modules-core/package.json').version)"`: pass (`58.2.3`)
- Characterisation before any edit: `npm test -w @cotraining/mobile -- app.config` at bf2f5fb: pass (2 suites, 155 tests). The D6 "no Camera key" assertion held there, and this slice changes it on purpose

### Phase 1: The module's TS contract and binding

- `npm run typecheck -w @cotraining/mobile`: pass
- `expo-module.config.json` parses (the native-sources test `JSON.parse`s it and asserts both class names): pass

### Phase 2: Native sources

- `npm test -w @cotraining/mobile -- features/capture/native-sources`: pass (21/21)
- Compile: manual verification, David's first native build (S-1 V11). No native build was run

### Phase 3: The wrapper in features/capture

- `npm test -w @cotraining/mobile -- features/capture/dual-capture`: pass (44/44)
- Observed under jest-expo: `requireOptionalNativeModule('DualCapture')` yields `null` (the preset's `requireMockModule` finds no mock), so `dualCapture` is `fallbackDualCapture` and `capability()` resolves `none`. The test asserts this identity

### Phase 4: Guards

- `npm test -w @cotraining/mobile -- features/capture/boundary`: pass (21/21)
- `npm test -w @cotraining/mobile -- features/capture/native-sources`: pass (21/21)

### Phase 5: App config, tests and docs

- `npm test -w @cotraining/mobile -- app.config`: pass (2 suites, 158 tests)
- `git diff docs/DECISIONS.md`: added lines only (19 added, 0 removed)
- `git diff --stat apps/mobile/AGENTS.md`: 5 insertions, 3 deletions (3 lines rewritten in place, 2 new layout rows), nothing reflowed

### Phase 6: Project-wide validation

- `npm run lint -w @cotraining/mobile`: pass (zero warnings)
- `npm run typecheck -w @cotraining/mobile`: pass
- `npm test -w @cotraining/mobile`: run 1 failed and was not captured (npm printed only the lifecycle error tail). Run 2 passed (133 suites, 2106 tests). Run 3, with full output logged, passed (133 suites, 2106 tests, exit 0) with no FAIL line. I read run 1 as a load flake while the sibling slices ran, the jest-timeout case the task allows, and record it as retry 1. It cannot be named
- `git add -A apps/mobile docs`, then `node scripts/check.mjs` from the worktree root: **pass, exit 0**, "check: all 18 steps ok (--fast)", on the first run (no tests/db retry needed)
- No new npm dependency: `git diff --name-only bf2f5fb -- '**/package.json' package-lock.json` prints nothing (the staged set holds no package file)
- Paths: `git status --short` lists only `apps/mobile/**`, `docs/**` and the untracked `.rpi-tracking/`. `scripts/spikes/` is untouched

### Negative controls (Step 6.2)

Each control changed its file (shown before the run), went red, and was restored. A `git status` afterwards showed no unstaged change, so the tree equals the staged slice that passed check.mjs.

1. Scratch `apps/mobile/features/home/zz-capture-leak.ts` importing `../../modules/dual-capture`: `boundary.test.ts` 1 failed and named `features/home/zz-capture-leak.ts`. The file was deleted
2. `let s = URLSession.shared` appended to `DualCaptureModule.swift`: `native-sources.test.ts` 1 failed on `/\bURLSession\b/`. Restored with `git checkout --` (from the index)
3. The gap comparison changed to `> maxGapMs + 100000` (one occurrence confirmed): `dual-capture.test.ts` 2 failed (the 1501 ms case and the custom-limit case). Restored
4. `locales.en.ios` emptied (one occurrence confirmed): `app.config.test.ts` 1 failed. Restored

### Rework round 2

- `npm test -w @cotraining/mobile -- features/capture`: pass (3 suites, 107 tests)
- `npm run lint -w @cotraining/mobile`: pass (zero warnings)
- `npm run typecheck -w @cotraining/mobile`: pass, after one inline fix (a hoisted helper lost the `native` null narrowing; a `const impl` carries it)
- `npm test -w @cotraining/mobile`: pass (133 suites, 2127 tests), first run
- `git add -A apps/mobile docs`, then `node scripts/check.mjs`: **pass, exit 0**, "check: all 18 steps ok (--fast)", first run, no retry
- `git diff --cached --name-only bf2f5fb -- '**/package.json' package-lock.json scripts/spikes`: prints nothing
- Negative controls. The round's code was staged first, so the index held the new text. Each control was shown changed by `git diff --stat`, went red, and was restored with `git checkout --` from the index:
  1. the Kotlin `alive(id)` guard before the back `bindOne` removed: the F-C1 guard test failed;
  2. the Swift `pending?.settle` moved after `waiters.removeAll()`: the F-M1 test failed;
  3. the Swift `alive(id)` guard before `store` in `captureBoth` removed: the store-guard test failed;
  4. `bounded(...)` dropped around `native.capture()`: both timeout tests failed;
  5. the wrapper's `discard` call removed: both discard tests failed;
  6. `close` without `finally`: the F-m3 test failed.

  `git diff --stat` was empty afterwards.

### Manual verification (pending human)

- A capture interrupted by home or Control Centre (or the notification shade) settles `not_open`, leaves no camera on and no file behind, in both modes and on both platforms. How to verify: `docs/spikes/S-1.md` V13. Status: **pending human verification**

- The module compiles and runs on devices, in both modes and on both platforms. How to verify: David runs `docs/spikes/S-1.md` V1 to V12 on his phone(s) after his own EAS or dev build. Status: **pending human verification**
- The camera permission copy in da and en is acceptable. How to verify: David (and counsel) read `CAMERA_USAGE` in `apps/mobile/app.config.ts`. Status: **pending human verification**
- The CameraX version and the native API names match the vendors' docs. How to verify: David or a later research step checks `android/build.gradle` (1.4.2) and S-1 V12. Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2027-01-01/wp4-dual-capture-module-review.md`, every finding. The NOTE rows (RT9, RT10, RT13 to RT16, RT20, RT21, RT27 to RT30) are not findings and were left as they are.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-C1 (RT1) | `DualCaptureModule.kt`, `native-sources.test.ts` | session id, `alive(id)` before every `bindOne` in a callback; a late file is deleted and the capture settles `not_open`; a text assertion with a self-check |
| F-M1 (RT2, RT22) | `DualCaptureModule.swift`, `native-sources.test.ts` | a `Pending` settled `not_open` in `closeSession` before `waiters.removeAll()`; `alive(id)` before every swap and store; a text assertion |
| F-M2 (RT23) | `dual-capture.ts`, `index.ts`, `dual-capture.test.ts`, `docs/DECISIONS.md` item 15 | `captureTimeoutMs` (default 10000): `capture_failed`, the wrapper closed, native close asked for without waiting, a late pair discarded; fake-timer tests |
| F-M3 (RT4) | `DualCaptureModule.kt`, `native-sources.test.ts` | a recoverable fault clears on OPEN with no error; only `ErrorType.CRITICAL` (and a failed front rebind) holds until close |
| F-M4 (RT17) | `DualCaptureModule.kt`, `native-sources.test.ts` | observers kept as (LiveData, Observer) pairs and removed before every unbind and rebind |
| F-M5 (RT3, RT19, RT24) | both native files, `types.ts`, `dual-capture.ts`, `dual-capture.test.ts`, `docs/DECISIONS.md` item 11 | native deletes the photos it wrote on every partial failure. A new native `discard(uris)` (chosen over URIs in the error), confined to the module's cache directory, is called by the wrapper before it rejects a pair `gap_exceeded` or malformed |
| F-m1 (RT5) | `DualCaptureModule.swift` | `deviceInput` maps an `AVCaptureDeviceInput` throw to `busy` |
| F-m2 (RT6) | `DualCaptureModule.kt` | the capture start sits in a `try`; a synchronous throw settles the capture |
| F-m3 (RT7) | `dual-capture.ts`, `dual-capture.test.ts` | `opened = false` in `finally` after native close; a test for a rejected close |
| F-m4 (RT8, RT11) | `native-sources.test.ts` | the two notifications asserted one by one |
| F-m5 (RT12) | `dual-capture.test.ts` | a rejected native open leaves the wrapper closed |
| F-m6 (RT18) | `DualCaptureModule.swift` | `openMultiCam` commits on a throw; `openSequential` makes its inputs before `beginConfiguration` |
| F-m7 (RT25) | `DualCaptureModule.kt` | `capturing` replaced by `pending`; a late settle touches only its own `Pending` |
| F-m8 (RT26) | `dual-capture.ts`, `dual-capture.test.ts` | a native `not_open` from `setPreview` closes the wrapper |
| Follow-up: a device check for an interrupted capture | `docs/spikes/S-1.md` V13, `docs/DECISIONS.md` items 7 and 13 | added, as the review's "Discovered during review" list asks |

No path that was dirty at the start was restored, reverted or deleted. No stray path was found.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci` and `uv sync` exit 0; expo-modules-core 58.2.3 |
| Step 1.1 | `[x]` | `modules/dual-capture/src/types.ts` |
| Step 1.2 | `[x]` | `modules/dual-capture/src/native.ts` |
| Step 1.3 | `[x]` | `modules/dual-capture/index.ts`, `expo-module.config.json` |
| Step 2.1 | `[x]` | `ios/DualCapture.podspec` (iOS 16.4, the installed expo-secure-store's value) |
| Step 2.2 | `[x]` | `ios/DualCaptureModule.swift` |
| Step 2.3 | `[x]` | `android/build.gradle` (CameraX 1.4.2), empty `AndroidManifest.xml` |
| Step 2.4 | `[x]` | `android/.../DualCaptureModule.kt` |
| Step 2.5 | `[x]` | `modules/dual-capture/AGENTS.md` |
| Step 3.1 | `[x]` | `features/capture/errors.ts` |
| Step 3.2 | `[x]` | `features/capture/dual-capture.ts` |
| Step 3.3 | `[x]` | `features/capture/index.ts`, `features/capture/AGENTS.md` |
| Step 3.4 | `[x]` | `features/capture/dual-capture.test.ts` (44 tests) |
| Step 4.1 | `[x]` | `features/capture/boundary.test.ts` |
| Step 4.2 | `[x]` | the self-check block in the same file |
| Step 4.3 | `[x]` | `features/capture/native-sources.test.ts` |
| Step 5.1 | `[x]` | `app.config.ts`; copy checked against SPEC 3.7 (see Deviations) |
| Step 5.2 | `[x]` | `app.config.test.ts`, `app.config.push.test.ts` |
| Step 5.3 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.4 | `[x]` | `docs/adr/0004-dual-capture-module.md` |
| Step 5.5 | `[x]` | `docs/spikes/S-1.md` |
| Step 5.6 | `[x]` | `docs/DECISIONS.md` W16b section (placement: see Deviations) |
| Step 6.1 | `[x]` | lint, typecheck, test, then check.mjs staged: exit 0 |
| Step 6.2 | `[x]` | four negative controls red, restored |
| Step 6.3 | `[x]` | one inline fix: the `export` dropped from the boundary test's matcher (a test file exports nothing) |
| Step 6.4 | `[x]` | nothing beyond minor found: every guard fails under its control, jest-expo behaves as research Evidence 13 says, no secret-scan hit |

## Additional or Deviating Changes

- **The DECISIONS section sits before `## David's decisions`, not at the very end of the file.**
  - Reason: every slice section in `docs/DECISIONS.md` (the last is W14e at line 1225) comes before the two closing sections, `## David's decisions` and `## Spec inconsistencies and their resolution`. Putting it after them would break the file's order. The edit still only adds lines (19 added, 0 removed)
  - Trace: Step 5.6
- **The camera usage copy differs from the plan's proposed wording.**
  - Reason: Step 5.1 asked for a check against SPEC. The proposed "take a photo of you and your training partner when you start a session" is untrue: the moments are drawn during a live session, and the back camera faces the scene, not the partner. The text now says the front and back cameras take the photos of a session the person started, and that only the pact partner sees them (SPEC 3.7). It stays marked for David and counsel
  - Trace: Step 5.1
- **`DEFAULT_MAX_GAP_MS` and `fallbackDualCapture` are also exported from `features/capture`.**
  - Reason: the tests assert the default 1500 and that the app's instance is the fallback under jest. The caller that reads `dual_capture_max_gap_ms` can name the default
  - Trace: Steps 3.2 and 3.3
- **The wrapper also closes itself when native answers `not_open`, and the chain keeps going after a failed call.**
  - Reason: the native side closes on background (ADR-0004). Without this the wrapper would believe a closed session is open, and one rejection would stall every later call. Both are tested
  - Trace: Step 3.2
- **The boundary guard also scans `.js`/`.jsx` and test files, and it checks `jest.doMock`, `requireActual` and `unmock` as well as `jest.mock`.**
  - Reason: the plan names the file types. Test files are included because a test that mocks the module outside the boundary is a leak too (research Plan Notes: "tests included")
  - Trace: Step 4.1
- **The native-sources test also asserts `OnAppEntersBackground` in Swift, the CameraX pin format, and the podspec's single dependency.**
  - Reason: these are cheap text facts that back the same hard rules and P-2
  - Trace: Step 4.3
- **The Swift multi-cam path falls back to sequential when `hardwareCost` or `systemPressureCost` exceeds 1.0.**
  - Reason: a device can report multi-cam support but still refuse the pair at the chosen formats. Sequential is the SPEC's fallback, and the pair then reports `mode: sequential`. S-1 V2 checks it
  - Trace: Step 2.2
- **Android thermal: no CameraX signal is read, so `thermal` never comes from Android.**
  - Reason: the plan asked to map thermal "where CameraX reports it". CameraX reports no thermal error this module reads, and `ERROR_DO_NOT_DISTURB_MODE_ENABLED` and `ERROR_CAMERA_DISABLED` map to `busy`. This is recorded in DECISIONS item 10 and S-1
  - Trace: Step 2.4
- **Step 5.2: the push test's header comment was updated** ("D6 block left as it is" would no longer be true).
  - Trace: Step 5.2
- **STATUS.json was not written.**
  - Reason: this external repository has no `delivery/<slug>/STATUS.json`, and STAGE-INPUT `writes` is `**` without naming one. The stage's status goes through the `fabrikken_emit_event` telemetry
  - Trace: out-of-band (agent procedure step 6)

- **Round 2: the native contract has an eighth function, `discard`, which the app's `DualCapture` type does not show.**
  - Reason: F-M5's recommended action offered `discard` or the URIs in the error. `discard` keeps the cleanup inside the module and the wrapper. Hiding it from `DualCapture` keeps deleting used files wp4-capture-lib's job (DECISIONS item 11)
  - Trace: rework F-M5
- **Round 2: on a capture timeout the wrapper asks native to close outside the serial chain, and does not wait.**
  - Reason: native may be what is stuck, and waiting would bring the stall back. Native runs calls in order (the iOS serial queue, the Android main queue), so a later `open` still runs after that close
  - Trace: rework F-M2
- **Round 2: Android `closeSession` posts itself to the main looper when it is called on another thread**, instead of posting only `unbindAll`.
  - Reason: `LiveData.removeObserver` and the session state must change on the main thread
  - Trace: rework F-M4

## Blockers

None.

## Release Summary

Round 2 changed 13 of them again; the file set is unchanged. 24 files in the slice: 18 added and 6 modified under `apps/mobile/` and `docs/`, all staged and none committed. The worktree also holds the untracked tracking directory.

- **Native code, never compiled.** The first iOS EAS build and the first Android build with the module are David's (S-1 V11). If either fails to compile, the JS side stays safe: `requireOptionalNativeModule` answers null and the app falls back to capability `none`. But a compile failure blocks the build itself, so the first build should be a development build.
- **The camera permission is now declared in every build.** This covers the iOS usage string (da, en) and Android `CAMERA`, whatever the flags. This is an AC-X12 change, David's at merge.
- **New native dependency.** CameraX 1.4.2 comes in through Gradle for Android. It is not an npm package.
- **Nothing runs the camera yet.** No screen calls `features/capture`, so no user-visible behaviour changes until wp4-capture-lib and the capture slices wire it. The `CameraPermission` adapter is still absent, so the session screen still says camera sessions are not in this app yet.
- **Sibling conflicts.** `wp4-mobile-live-client` edits `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`. Both edits here are additive: two new layout rows, three lines rewritten in place, and one new section before `## David's decisions`. Expect a keep-both resolution at the union.
- **Round 2 adds a native function and a timer.** `discard` is the eighth native function, and only the wrapper calls it. A native capture is bounded at 10 s. S-1 V13 is the device check for the paths where a close lands during a capture. None of it was compiled.
- Not needed: no migration, no deploy, no secret, no remote call.
