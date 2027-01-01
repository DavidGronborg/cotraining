<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: plan:wp4-dual-capture-module -->
# Implementation Plan: wp4-dual-capture-module (production dual-capture native module, W16b)

**Research:** `.rpi-tracking/research/2027-01-01/wp4-dual-capture-module-research.md`
**Date:** 2027-01-01
**Task kind:** new - STAGE-INPUT `taskKind` is `new`; neither `apps/mobile/modules/` nor `apps/mobile/features/capture/` exists at bf2f5fb (research Start Gates)
Recurrence verdict: DOWN - camera code reached from outside its boundary, or capturing outside the foreground, goes down because an import-boundary guard test and a native-source text guard fail the build on every such use

Run notes (unattended): nobody could be asked. Every research Open Decision (D-a to D-f) is taken on its recommendation and recorded as a numbered item of the slice's DECISIONS section (Step 5.2); two planner decisions are added (P-1, P-2 below). The planner had no Agent tool and did the checks in its own context. Repository rules come from the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`; the verification command is CLAUDE.md's `node scripts/check.mjs` (= `--fast`) with the slice staged, as the task says.

## Overview

Build the local Expo module `DualCapture` at `apps/mobile/modules/dual-capture/` (Swift and Kotlin, front and back camera, simultaneous where supported and sequential otherwise), reachable only through a typed, injectable, error-mapping wrapper in `apps/mobile/features/capture/` with a JS fallback, guarded by an import-boundary test and a native-source test, with camera permission strings in da and en in `app.config.ts`.

## Objectives

### User Requirements

- "Build the production dual-capture native module (front and back camera, both platforms, both modes the SPEC names: simultaneous where the device supports it and sequential fallback) as a local Expo module in the app (expo-modules-core is already part of Expo; no new npm dependency)" — Source: task text; SPEC AC-4.9 (`delivery/cotraining/SPEC.md:163`, research Evidence 2)
- "exposed only through apps/mobile features/capture with a typed TS wrapper, a JS fallback for tests, and a guard test that nothing outside features/capture imports the module" — Source: task text; ADR-0004 (research Evidence 1); `apps/mobile/AGENTS.md:55`
- "No upload here (wp4-capture-lib does downscale, EXIF-free re-encode and SAS upload later)" — Source: task text
- "Native code cannot run in jest: test the TS wrapper against a mocked native module, and write the device checks as VERIFY items for David's phone" — Source: task text
- "Camera permission strings in da and en in the app config" — Source: task text
- "Record the slice's decisions in its own DECISIONS section" — Source: task text
- Bounds: synthetic only, no secrets, no deploy/az/gh/eas call, no git remote, never run a native build; edit only `apps/mobile` and `docs`; do not edit `scripts/spikes/`; no new npm dependency; no migration — Source: task text
- "node scripts/check.mjs exits 0 with the slice staged" — Source: task text (Verification)

### Derived Objectives

- The module keeps ADR-0004's hard rules: refuses to open unless the app is active, closes on background, writes only to the cache directory, has no network code — Derived from: research Evidence 1, 2 (AC-4.10, AC-4.11)
- `capability()` returns exactly `simultaneous | sequential | none` — Derived from: research Evidence 4 (`TECH-SPEC.md:306`)
- The wrapper enforces `dual_capture_max_gap_ms` (default 1500) on sequential pairs — Derived from: research Evidence 4 (`TECH-SPEC.md:352`), D-b
- Automatic failures (camera in use, permission revoked, thermal) surface as typed error codes so the later slice can fall back to the prompt path — Derived from: research Evidence 2 (AC-4.8)
- Importing `features/capture` in jest, web or a simulator never throws — Derived from: research Evidence 13 (jest-expo throws for an unmocked `requireNativeModule`)
- The existing D6 app-config tests change to assert the new permission state and keep asserting no `expo-camera`, no microphone, no photo library — Derived from: research Evidence 8
- S-1 evidence comes from the built feature: a device VERIFY checklist in `docs/spikes/S-1.md` — Derived from: research Evidence 3, D-f; cotraining-D12

## Root Cause and Fix

N/A - new work: there is no defect, only a module that does not yet exist.

## Context

### Files this plan touches

Add:

- `apps/mobile/modules/dual-capture/expo-module.config.json` — add: module registration (`platforms: ["apple","android"]`, `apple.modules: ["DualCaptureModule"]`, `android.modules: ["expo.modules.dualcapture.DualCaptureModule"]`)
- `apps/mobile/modules/dual-capture/index.ts` — add: re-exports `src/types.ts` types and `src/native.ts` binding, nothing else
- `apps/mobile/modules/dual-capture/src/types.ts` — add: the native contract (types only)
- `apps/mobile/modules/dual-capture/src/native.ts` — add: the only `requireOptionalNativeModule<DualCaptureNative>('DualCapture')` call, imported from `expo`
- `apps/mobile/modules/dual-capture/AGENTS.md` — add: short rules for the module directory
- `apps/mobile/modules/dual-capture/ios/DualCapture.podspec` — add
- `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift` — add
- `apps/mobile/modules/dual-capture/android/build.gradle` — add
- `apps/mobile/modules/dual-capture/android/src/main/AndroidManifest.xml` — add: empty manifest (no permission here; the app config declares CAMERA)
- `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt` — add
- `apps/mobile/features/capture/errors.ts` — add: `CaptureErrorCode`, `CaptureError`, `toCaptureError(e)`
- `apps/mobile/features/capture/dual-capture.ts` — add: `createDualCapture(native, options)`, the fallback, the default instance
- `apps/mobile/features/capture/index.ts` — add: the feature's public surface
- `apps/mobile/features/capture/AGENTS.md` — add
- `apps/mobile/features/capture/dual-capture.test.ts` — add: wrapper against a fake native module, and the fallback
- `apps/mobile/features/capture/boundary.test.ts` — add: the import guard with self-check
- `apps/mobile/features/capture/native-sources.test.ts` — add: text guard over the Swift and Kotlin sources and the module config
- `docs/spikes/S-1.md` — add: the device VERIFY checklist

Modify:

- `apps/mobile/app.config.ts` — modify: header comment (lines 25-31), `ios.infoPlist` (`NSCameraUsageDescription` da default, `CFBundleAllowMixedLocalizations: true`), top-level `locales` `{ da: { ios: {...} }, en: { ios: {...} } }` inline, `android: { permissions: ['android.permission.CAMERA'] }`
- `apps/mobile/app.config.test.ts` — modify: the D6 describe at lines 134-148
- `apps/mobile/app.config.push.test.ts` — modify: the assertion at lines 74-80
- `apps/mobile/AGENTS.md` — modify: Camera row (line 49), Boundaries (lines 55-56), Structure (add `modules/` and `features/capture/`); append only
- `docs/adr/0004-dual-capture-module.md` — modify: status line and the Decision paragraph (two extra functions, `gapMs`)
- `docs/DECISIONS.md` — modify: append a new section `## W16b decisions (slice wp4-dual-capture-module, 2027-01-01)` at the end

Read-only reference:

- `docs/adr/0004-dual-capture-module.md`, `delivery/cotraining/SPEC.md` (platform repo) AC-4.8 to AC-4.11, `delivery/cotraining/design/TECH-SPEC.md` lines 12, 43-45, 306, 352, 397 (platform repo)
- `apps/mobile/lib/push/boundary.test.ts:1-50` — guard pattern (`code()`, `sources()`, SKIP set)
- `apps/mobile/components/modal-guard.test.ts` — self-check over bad and good snippets
- `apps/mobile/features/session/permission.ts:10-50` — port shape and the `PermissionState` values to match
- `node_modules/expo-secure-store/` (root `node_modules`) — module skeleton: `expo-module.config.json`, `ios/*.podspec`, `android/build.gradle`, `SecureStoreModule.swift:8-19`, `SecureStoreModule.kt:35-42`
- `node_modules/expo/build/Expo.d.ts:5` — `requireOptionalNativeModule` is re-exported from `expo`
- `node_modules/jest-expo/src/preset/setup.js:273-347` — how the preset mocks native modules
- `docs/spikes/S-2.md` — shape of a spike document
- `scripts/spikes/` — never edited

### Standards to follow

- Worktree `CLAUDE.md` (Commands, Non-negotiables; `Repeat threshold: 3`) — the whole slice
- `AGENTS.md` (root) and `apps/mobile/AGENTS.md` — mobile conventions, boundaries, i18n, no raw values
- `docs/DECISIONS.md` format `## W<wave> decisions (slice <slug>, <date>)`, numbered items, `VERIFY (David)` tags — research Evidence 17
- Source-text tests fold `\r\n` before matching (research Conventions; Git LF vs Windows CRLF)
- Synthetic data only: file URIs like `file:///cache/synthetic-front.jpg`; no image, no real name

### External dependencies

- `expo-modules-core` 58.2.3, transitive through `expo` ~58.1.4 (root `node_modules`); TS code imports `requireOptionalNativeModule` from `expo` (re-export, `Expo.d.ts:5`), never from `expo-modules-core` directly, so no package.json edit and no extraneous-import lint risk (decision P-1)
- iOS: AVFoundation (`AVCaptureMultiCamSession`, `AVCaptureSession`, `AVCapturePhotoOutput`) — system framework; facts not verified against vendor docs (research External), every one a VERIFY item
- Android: CameraX `androidx.camera:camera-core`, `camera-camera2`, `camera-lifecycle` as Gradle dependencies of the module (not npm; decision P-2), concurrent camera via `ProcessCameraProvider.availableConcurrentCameraInfos` (CameraX 1.3+, Android 11+) — not verified against vendor docs, VERIFY items
- jest-expo preset (installed) — tests

## Adjacent Code

- `apps/mobile/features/session/permission.ts:10-50` — the `CameraPermission` port reads the same permission; it does not change here. The wrapper's `permissionStatus()`/`requestPermission()` return the same state names so wp4-capture-lib can adapt it without a mapping table (research Evidence 6, 16).
- `apps/mobile/app.config.test.ts:134-148`, `app.config.push.test.ts:74-80` — assert the absence of camera strings; they change, because the strings now land (research Evidence 8). The `expo-camera` absence assertions stay.
- `apps/mobile/lib/push/boundary.test.ts` — the same guard shape; not changed. Its SKIP set skips `ios`/`android` dirs, so the new native-source guard reads those files by explicit path (research Evidence 9).
- `apps/mobile/components/modal-guard.test.ts` — scans every source file, including the new `modules/` TS; no change, must still pass (research Evidence 10).
- `apps/mobile/features/live/` (sibling slice `wp4-mobile-live-client`) — not touched; this slice edits the same `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`, so it appends only (research Conflict watch).

## Simplest Version Considered

The smallest version meeting the task: the module directory with the five ADR functions, a wrapper that passes calls through, one test with a mocked module, the boundary guard and the two permission strings. This plan adds: (1) `permissionStatus`/`requestPermission` (D-a), so capture-lib needs no camera dependency for its permission port; (2) `gapMs` and the wrapper's gap rule (D-b), because AC-4.9 bounds the sequential gap and `mode` alone cannot enforce it; (3) typed error codes (AC-4.8's failure list needs them to fall back); (4) the native-source text guard, because the foreground, cache-only and no-network rules are the ones jest cannot exercise and the repeat threshold of 3 is low; (5) `docs/spikes/S-1.md`, because D12 made S-1 evidence from the built feature and there is no other place the device checks live.

## Implementation Checklist

### [ ] Phase 0: Install

<!-- parallelizable: false -->

- [ ] Step 0.1: Install Node workspaces at the worktree root `C:/dev/af-wt/wp4-dual-capture-module`
  - Why: research Assumption 1 (the worktree has no `node_modules`); CLAUDE.md Commands
  - Success: `npm ci` exits 0 and `node_modules/expo-modules-core/package.json` exists in the worktree
  - Validation: `npm ci` then `node -e "console.log(require('expo-modules-core/package.json').version)"`; if `services/api` tooling is missing, `uv sync --project services/api` too (check.mjs runs it)

### [ ] Phase 1: The module's TS contract and binding

<!-- parallelizable: false -->

- [ ] Step 1.1: Add the contract at `apps/mobile/modules/dual-capture/src/types.ts`
  - Content: `export type CaptureCapability = 'simultaneous' | 'sequential' | 'none'`; `export type CaptureMode = 'simultaneous' | 'sequential'`; `export type CameraPermissionState = 'granted' | 'undetermined' | 'blocked'`; `export type CapturePair = { front: string; back: string; mode: CaptureMode; gapMs: number }` (file URIs in the cache directory; `gapMs` 0 when simultaneous); `export type NativeErrorCode = 'not_active' | 'permission_denied' | 'unsupported' | 'busy' | 'thermal' | 'not_open' | 'capture_failed'`; `export interface DualCaptureNative { capability(): Promise<CaptureCapability>; open(options: { preview: boolean }): Promise<void>; setPreview(on: boolean): Promise<void>; capture(): Promise<CapturePair>; close(): Promise<void>; permissionStatus(): Promise<CameraPermissionState>; requestPermission(): Promise<CameraPermissionState> }`. These are exactly the names of `CameraPermissionState` in `features/session/permission.ts:11`.
  - Why: research Plan Notes (Module contract); ADR-0004; D-a; D-b; TECH-SPEC:306
  - Success: file exists, types only, no runtime import
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.2: Add the binding at `apps/mobile/modules/dual-capture/src/native.ts`: `import { requireOptionalNativeModule } from 'expo'; export const nativeDualCapture = requireOptionalNativeModule<DualCaptureNative>('DualCapture');` (type `DualCaptureNative | null`). This is the only file in the repository naming the native module.
  - Why: research Evidence 12, 13 (`requireOptionalNativeModule` returns null instead of throwing); decision P-1
  - Success: typecheck passes; no `requireNativeModule(` anywhere in the module
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.3: Add `apps/mobile/modules/dual-capture/index.ts` re-exporting the types from `./src/types` and `nativeDualCapture` from `./src/native`; and `apps/mobile/modules/dual-capture/expo-module.config.json` with `platforms` `apple` and `android`, `apple.modules: ["DualCaptureModule"]`, `android.modules: ["expo.modules.dualcapture.DualCaptureModule"]` (shape of `node_modules/expo-secure-store/expo-module.config.json`)
  - Why: research Evidence 12, 14 (autolinker finds `./modules` by default; config shape)
  - Success: both files exist; JSON parses
  - Validation: `node -e "JSON.parse(require('fs').readFileSync('apps/mobile/modules/dual-capture/expo-module.config.json','utf8'))"`

### [ ] Phase 2: Native sources

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `apps/mobile/modules/dual-capture/ios/DualCapture.podspec` mirroring expo-secure-store's podspec: name `DualCapture`, `s.platforms = { :ios => '15.1' }` (or the value the installed expo-secure-store podspec uses), `s.source_files = '**/*.{h,m,swift}'`, `s.dependency 'ExpoModulesCore'`, `s.static_framework = true`, `s.frameworks = 'AVFoundation'`; version and summary literal, no remote source URL other than a placeholder `{ git: '' }` as local Expo modules use
  - Why: research Evidence 14
  - Success: file exists; names `ExpoModulesCore` and `AVFoundation`
  - Validation: `(manual verification)` — first native build is David's (VERIFY)
- [ ] Step 2.2: Add `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift`: `public class DualCaptureModule: Module` with `definition()` holding `Name("DualCapture")` and `AsyncFunction`s `capability`, `open`, `setPreview`, `capture`, `close`, `permissionStatus`, `requestPermission`. Rules: `capability` returns `simultaneous` when `AVCaptureMultiCamSession.isMultiCamSupported` and both a front and a back wide-angle device exist, `sequential` when both exist without multi-cam, `none` otherwise (simulator). `open` checks on the main queue that `UIApplication.shared.applicationState == .active` else rejects `not_active`; checks `AVCaptureDevice.authorizationStatus(for: .video) == .authorized` else `permission_denied`; `capability` `none` rejects `unsupported`; configures an `AVCaptureMultiCamSession` with two inputs and two `AVCapturePhotoOutput`s (no audio input), or one `AVCaptureSession` switching inputs for sequential. Observe `UIApplication.willResignActiveNotification` and `didEnterBackgroundNotification` and stop and release the session at once; `OnDestroy` closes. Observe `AVCaptureSession.wasInterruptedNotification` / `runtimeError` to map `busy` and `systemPressureState` level `.critical`/`.shutdown` to `thermal`. `capture` before `open` rejects `not_open`; a second `capture` while one runs rejects `busy`. Sequential: capture front, switch, capture back, `gapMs` measured with a monotonic clock (`DispatchTime`/`CACurrentMediaTime`). Photos written as JPEG to `FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)`, file names from `UUID()`, returned as `file://` URIs. No `URLSession`, no `PHPhotoLibrary`, no `UIBackgroundModes`, no audio. Errors raised as `Exception` subclasses whose `code` is one of the `NativeErrorCode` strings.
  - Why: ADR-0004 hard rules; AC-4.8 to AC-4.11; research Plan Notes (Native, iOS); research External (unverified API names become VERIFY items)
  - Success: file exists and the native-source guard (Step 4.3) passes over it
  - Validation: `npm test -w @cotraining/mobile -- native-sources`; compile is `(manual verification)` on David's build
- [ ] Step 2.3: Add `apps/mobile/modules/dual-capture/android/build.gradle` mirroring `node_modules/expo-secure-store/android/build.gradle` (`com.android.library`, `expo-module-gradle-plugin`, `namespace "expo.modules.dualcapture"`), with dependencies `androidx.camera:camera-core`, `camera-camera2`, `camera-lifecycle` pinned to one version (1.4.x; record the exact one in DECISIONS, decision P-2), and `apps/mobile/modules/dual-capture/android/src/main/AndroidManifest.xml` with an empty `<manifest>` (no permission, no service)
  - Why: research Evidence 14; decision P-2; AC-4.10 (no foreground service)
  - Success: both files exist; manifest declares no `<service>` and no `uses-permission`
  - Validation: native-source guard (Step 4.3); compile is `(manual verification)`
- [ ] Step 2.4: Add `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt`: `class DualCaptureModule : Module()` with `Name("DualCapture")` and the same seven `AsyncFunction`s (coroutine or promise form as in `SecureStoreModule.kt:35-42`). Rules: `capability` returns `simultaneous` when `ProcessCameraProvider.availableConcurrentCameraInfos` holds a front-back pair, `sequential` when a front and a back camera exist, `none` otherwise. `open` rejects `not_active` unless the current activity (`appContext.currentActivity` as `LifecycleOwner`) is at least `Lifecycle.State.RESUMED`; rejects `permission_denied` unless `CAMERA` is granted (`appContext.permissions`); binds `ImageCapture` use cases for both cameras concurrently (`ConcurrentCamera`) or one at a time for sequential, to the activity lifecycle. `OnActivityEntersBackground` and `OnDestroy` unbind and release at once. `CameraState` errors map to `busy` (camera in use / max cameras in use) and `thermal` where CameraX reports it (`ERROR_DO_NOT_DISTURB_MODE_ENABLED` and similar map to `busy`; record the mapping). `capture` before `open` rejects `not_open`; concurrent `capture` rejects `busy`. Files written to `context.cacheDir` with `UUID` names via `ImageCapture.OutputFileOptions` on a `File`, returned as `file://` URIs; `gapMs` from `SystemClock.elapsedRealtime()`. No `HttpURLConnection`, OkHttp, `Socket`, `MediaStore`, `getExternal*Dir`, no foreground service. Errors are `CodedException`s with the `NativeErrorCode` string as code.
  - Why: ADR-0004; AC-4.8 to AC-4.11; research Plan Notes (Native, Android)
  - Success: file exists and the native-source guard passes over it
  - Validation: `npm test -w @cotraining/mobile -- native-sources`; compile is `(manual verification)`
- [ ] Step 2.5: Add `apps/mobile/modules/dual-capture/AGENTS.md`: import only from `features/capture/`; native stays thin (capture and report facts; rules live in the wrapper); the four hard rules; no network, no photo library, cache only; every change to when or how the camera is used is David's (AC-X12); no native build from an agent
  - Why: research Conventions (each package directory has its own AGENTS.md); CLAUDE.md non-negotiable 7
  - Success: file exists
  - Validation: `(manual verification)`

### [ ] Phase 3: The wrapper in features/capture

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/features/capture/errors.ts`: `export type CaptureErrorCode = NativeErrorCode | 'gap_exceeded'`; `export class CaptureError extends Error { readonly code: CaptureErrorCode }`; `export function toCaptureError(e: unknown): CaptureError` that maps an error whose `code` is a known code to that code and anything else to `capture_failed` (message kept, no PII added)
  - Why: AC-4.8 (typed failures for the prompt-path fallback); research Plan Notes (error codes)
  - Success: typecheck passes; Step 3.4 tests cover each mapping
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.2: Add `apps/mobile/features/capture/dual-capture.ts`: `export type DualCapture = { capability, open, setPreview, capture, close, permissionStatus, requestPermission }` (same signatures as `DualCaptureNative`); `export function createDualCapture(native: DualCaptureNative | null, options: { maxGapMs?: number } = {}): DualCapture` with `maxGapMs` default 1500. Behaviour: with `native === null` (the JS fallback) `capability` resolves `none`, `permissionStatus`/`requestPermission` resolve `undetermined` (the session port's not-available value, `features/session/permission.ts:26-31`, which never reads as blocked); `open`, `setPreview`, `capture` reject `CaptureError('unsupported')`; `close` resolves. With a native module: every native rejection goes through `toCaptureError`; `open` rejects `unsupported` without calling native `open` when `capability()` is `none`; `capture` before `open` rejects `not_open` without calling native; calls are serialised through one promise chain (a second `capture` waits, never overlaps); a sequential pair with `gapMs > maxGapMs` rejects `gap_exceeded` and is never returned; a result with an unknown `mode` or an empty URI rejects `capture_failed`; `close` is idempotent and resets the open state; no retry, no React, no network, no timer. Export `export const dualCapture = createDualCapture(nativeDualCapture)` importing `nativeDualCapture` from `../../modules/dual-capture`.
  - Why: task (typed wrapper, JS fallback); research Plan Notes (Wrapper); D-b; Alternative D rejected (rules in TS, not native)
  - Success: typecheck and Step 3.4 tests pass
  - Validation: `npm test -w @cotraining/mobile -- features/capture`
- [ ] Step 3.3: Add `apps/mobile/features/capture/index.ts` exporting `dualCapture`, `createDualCapture`, `CaptureError`, and the types (`CaptureCapability`, `CaptureMode`, `CapturePair`, `CaptureErrorCode`, `CameraPermissionState`, `DualCapture`), re-exported as types from the module; and `apps/mobile/features/capture/AGENTS.md` (the only door to `modules/dual-capture`; no upload, downscale, EXIF or permission-port adapter here, those are wp4-capture-lib's; the gap limit is a parameter because it is a server setting)
  - Why: task ("exposed only through features/capture"); research Plan Notes
  - Success: files exist; typecheck passes
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.4: Add `apps/mobile/features/capture/dual-capture.test.ts` with a hand-written fake `DualCaptureNative` (jest.fn per method, synthetic URIs `file:///cache/synthetic-front.jpg`, `file:///cache/synthetic-back.jpg`). Cases: capability passes each of the three values through; simultaneous pair returned as is with `gapMs` 0; sequential pair with `gapMs` 1500 returned; sequential with `gapMs` 1501 rejects `gap_exceeded`; custom `maxGapMs` honoured; each `NativeErrorCode` thrown by the fake maps to the same `CaptureError.code`; an unknown error maps to `capture_failed`; `open` with capability `none` rejects `unsupported` and the fake's `open` is not called; `capture` before `open` rejects `not_open` and the fake's `capture` is not called; two `capture` calls do not overlap (the fake records start/end order); `close` twice resolves and a later `capture` rejects `not_open`; malformed native result rejects `capture_failed`; fallback (`createDualCapture(null)`): `capability` `none`, `open` rejects `unsupported`, `close` resolves; importing `./index` under jest-expo does not throw and `dualCapture.capability()` resolves `none` (the preset's `requireOptionalNativeModule` yields null — if it yields a mock object instead, assert instead that import does not throw and record the observed value in the changes log)
  - Why: task (test the TS wrapper against a mocked native module; JS fallback for tests); research Evidence 13
  - Success: all cases pass
  - Validation: `npm test -w @cotraining/mobile -- features/capture/dual-capture`

### [ ] Phase 4: Guards

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `apps/mobile/features/capture/boundary.test.ts` mirroring `lib/push/boundary.test.ts:1-50` (`code()` folds `\r\n` and strips comments; `sources()` walks `apps/mobile` skipping `node_modules dist .expo ios android`). Offender: any `.ts/.tsx/.js/.jsx` file outside `features/capture/` and `modules/dual-capture/` whose code contains an import specifier ending in `modules/dual-capture` (or a subpath) in static `import ... from`, `export ... from`, dynamic `import(...)`, `require(...)` or `jest.mock(...)` form, or the string `'DualCapture'` / `"DualCapture"` passed to `requireNativeModule`, `requireOptionalNativeModule` or `NativeModulesProxy`. Inside `modules/dual-capture/`, only `src/native.ts` may call `require*NativeModule`. Expect offenders `[]`, listed by `relative` path.
  - Why: task (guard test); ADR-0004 T17; `apps/mobile/AGENTS.md:55`; research Evidence 9
  - Success: passes on the tree; the self-check (Step 4.2) proves it can fail
  - Validation: `npm test -w @cotraining/mobile -- features/capture/boundary`
- [ ] Step 4.2: In the same file, a self-check block (as in `components/modal-guard.test.ts`) running the offender matcher over inline snippets: bad — `import { x } from '../../modules/dual-capture'`, `import('../../modules/dual-capture/src/native')`, `require('../modules/dual-capture')`, `jest.mock('../../modules/dual-capture')`, `requireOptionalNativeModule('DualCapture')`, `export * from '../modules/dual-capture'`; good — `import { dualCapture } from '../capture'`, a comment `// modules/dual-capture`, a string in prose not in an import form. `apps/mobile/tsconfig.json` defines no path alias at bf2f5fb, so relative specifiers are the forms to catch; match on the specifier ending (`modules/dual-capture` plus optional subpath) so an alias added later is caught too.
  - Why: a guard without a failing control is decoration (rpi-plan Falsifiable Verification); repeat threshold 3
  - Success: each bad snippet is flagged, each good one is not
  - Validation: `npm test -w @cotraining/mobile -- features/capture/boundary`
- [ ] Step 4.3: Add `apps/mobile/features/capture/native-sources.test.ts` reading by explicit path (fold `\r\n`, strip `//` and `/* */` comments) `ios/DualCaptureModule.swift`, `android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt`, `android/src/main/AndroidManifest.xml`, `android/build.gradle`, `ios/DualCapture.podspec`, `expo-module.config.json`. Assertions: both native files contain `Name("DualCapture")` and each of the seven function names; Swift contains `applicationState` and `.active`, `willResignActiveNotification` or `didEnterBackgroundNotification`, `cachesDirectory`; Kotlin contains `Lifecycle.State.RESUMED`, `OnActivityEntersBackground`, `cacheDir`; neither contains `URLSession`, `URLRequest`, `NWConnection`, `HttpURLConnection`, `okhttp`, `Socket(`, `PHPhotoLibrary`, `UIImageWriteToSavedPhotosAlbum`, `MediaStore`, `getExternalFilesDir`, `getExternalStorage`, `documentDirectory`, `AVCaptureDeviceInput(device: audio` / `.audio`, `RECORD_AUDIO`, `startForeground`; manifest has no `uses-permission` and no `<service`; gradle has no `okhttp`/`retrofit`/`ktor`; config JSON lists `DualCaptureModule` for apple and `expo.modules.dualcapture.DualCaptureModule` for android. Add a self-check: the matcher flags a synthetic Swift line `URLSession.shared` and a Kotlin line `MediaStore.Images` given inline.
  - Why: ADR-0004 hard rules, AC-4.10, AC-4.14 (no microphone), research Plan Notes (Tests); native code cannot run in jest, so its rules are checked as text
  - Success: passes on the tree; self-check flags the bad lines
  - Validation: `npm test -w @cotraining/mobile -- features/capture/native-sources`

### [ ] Phase 5: App config, tests and docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Edit `apps/mobile/app.config.ts`: (a) replace the header sentence "No camera, microphone or photo library permission is declared (D6)." with: camera only, declared always because the DualCapture module is autolinked into every build and iOS terminates a process touching the camera without `NSCameraUsageDescription` (W16b, D-d); no microphone or photo library; (b) in `ios` add `infoPlist: { NSCameraUsageDescription: CAMERA_USAGE.da, CFBundleAllowMixedLocalizations: true }`; (c) add top-level `locales: { da: { ios: { NSCameraUsageDescription: CAMERA_USAGE.da } }, en: { ios: { NSCameraUsageDescription: CAMERA_USAGE.en } } }` inline (the file imports no other repository file, line 30-31, so the strings stay in this file, not in `lib/i18n`); (d) add `android: { permissions: ['android.permission.CAMERA'] }`; (e) a `const CAMERA_USAGE` with da and en strings, marked `// COPY FOR DAVID AND COUNSEL TO READ` (W15a decision 11). Proposed copy — da: "CoTraining bruger kameraet foran og bagpå til at tage et billede af dig og din træningsmakker, når du selv starter en session. Billedet deles kun med din makker." en: "CoTraining uses the front and back cameras to take a photo of you and your training partner when you start a session. The photo is shared only with your partner." Check the wording against SPEC's sharing rule before writing; if SPEC says otherwise, follow SPEC and note it.
  - Why: task (permission strings in da and en); D-d; D-e; research Evidence 7, 15
  - Success: `buildConfig` returns the keys above with and without `COTRAINING_PUSH`; no `NSMicrophoneUsageDescription`, no `NSPhotoLibrary*`, no `UIBackgroundModes`
  - Validation: `npm test -w @cotraining/mobile -- app.config`
- [ ] Step 5.2: Edit `apps/mobile/app.config.test.ts:134-148`: rename the describe to say the shell declares camera only (W16b); assert `infoPlist.NSCameraUsageDescription` is a non-empty string equal to `locales.da.ios.NSCameraUsageDescription`, `locales.en.ios.NSCameraUsageDescription` non-empty and different from da, `CFBundleAllowMixedLocalizations` true, no key matching `/Microphone|PhotoLibrary/`, no `UIBackgroundModes`, `android.permissions` equals `['android.permission.CAMERA']`; keep `not.toContain('expo-camera')` and `not.toContain('expo-notifications')`. Edit `apps/mobile/app.config.push.test.ts:74-80` the same way (camera present, no microphone/photo, no `expo-camera`).
  - Why: research Evidence 8; Derived Objectives
  - Success: both files pass; the old "no Camera key" assertion is gone, the `expo-camera` one remains
  - Validation: `npm test -w @cotraining/mobile -- app.config`
- [ ] Step 5.3: Edit `apps/mobile/AGENTS.md`: Camera row (line 49) — "own Expo module `modules/dual-capture` (ADR-04), built in W16b; reached only through `features/capture/`"; Boundaries (line 55) — the check now exists (`features/capture/boundary.test.ts`, `native-sources.test.ts`); line 56 — camera permission strings declared in `app.config.ts` (W16b), no microphone or photo permission, the `CameraPermission` port adapter stays wp4-capture-lib's; Structure — add `modules/dual-capture/` and `features/capture/`. Change those lines only; do not reflow others (sibling slice edits the same file).
  - Why: research Evidence 5; CLAUDE.md non-negotiable 7; Conflict watch
  - Success: the three facts read as above; `git diff` touches only those lines plus added rows
  - Validation: `git -C C:/dev/af-wt/wp4-dual-capture-module diff --stat apps/mobile/AGENTS.md`
- [ ] Step 5.4: Edit `docs/adr/0004-dual-capture-module.md`: status line "Accepted (built W16b); S-1 device checks in `docs/spikes/S-1.md` confirm it or send it back (cotraining-D12)"; Decision paragraph adds `permissionStatus()`, `requestPermission()` and `capture() -> {front, back, mode, gapMs}`, the wrapper's gap rule, the error codes; keep everything else
  - Why: D-a, D-b, research Assumption 2
  - Success: the ADR names seven functions and `gapMs`
  - Validation: `(manual verification)`
- [ ] Step 5.5: Add `docs/spikes/S-1.md` (shape of `docs/spikes/S-2.md`): purpose (S-1 as evidence from the built feature, D12); how to run (David's dev-client build, a throwaway debug screen is not shipped — the checks call `features/capture` from the capture slices or a dev menu David chooses; state this is open); VERIFY table with result columns empty for David: (V1) iPhone with multi-cam returns `simultaneous`, both JPEGs open, front and back correct; (V2) iPhone without multi-cam (or simulating it) returns `sequential`, `gapMs` ≤ 1500; (V3) Android with a concurrent front-back pair returns `simultaneous`; (V4) Android without returns `sequential`; (V5) backgrounding while open closes the session and the OS camera indicator goes off within a second; (V6) open while the app is inactive (Control Centre pulled down / split-screen paused) rejects `not_active`; (V7) OS indicator shows during every open session, never suppressed (AC-4.11); (V8) permission dialog text reads in Danish on a da device and English on an en device; (V9) camera in use by another app gives `busy`; (V10) files land in the cache directory and are not in the Photos app or a backup; (V11) the module compiles in the first EAS build for iOS and a local Android build; (V12) the platform API names (`AVCaptureMultiCamSession`, `availableConcurrentCameraInfos`, CameraX version) behave as the code assumes. Synthetic data only; no real photo is committed.
  - Why: task (device checks as VERIFY items); D-f; SPEC AC-4.9 (one supported and one unsupported device)
  - Success: file exists with V1-V12
  - Validation: `(manual verification)`
- [ ] Step 5.6: Append to the end of `docs/DECISIONS.md` a section `## W16b decisions (slice wp4-dual-capture-module, 2027-01-01)` with numbered items: 1 module location and name (ADR-0004); 2 D-a extra permission functions; 3 D-b `gapMs` and `gap_exceeded`, `maxGapMs` a parameter; 4 D-c `setPreview` toggles the preview output only, no preview view; 5 D-d permission strings unconditional, copy `COPY FOR DAVID AND COUNSEL TO READ`, VERIFY (David), AC-X12 at merge is David's; 6 D-e Android declares `CAMERA` only, no usage string exists there; 7 D-f S-1 is `docs/spikes/S-1.md`, results David's; 8 P-1 `requireOptionalNativeModule` from `expo`, not a direct `expo-modules-core` import; 9 P-2 CameraX Gradle dependencies (exact version) are native, not npm, VERIFY (David); 10 the error-code list and its AC-4.8 mapping; 11 the cache files are never deleted here, capture-lib owns deletion; 12 the VERIFY list pointing at S-1 V1-V12 (native code untested by any agent build); 13 `android.package` still absent (next research). Append only.
  - Why: task ("Record the slice's decisions in its own DECISIONS section"); research Evidence 17; Conflict watch
  - Success: the section exists at the end; no earlier line changed
  - Validation: `git -C C:/dev/af-wt/wp4-dual-capture-module diff docs/DECISIONS.md` shows only added lines

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run the mobile checks, then the slice verification with the slice staged
  - Commands: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, then `git -C C:/dev/af-wt/wp4-dual-capture-module add -A apps/mobile docs` and `node scripts/check.mjs` from the worktree root. If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or with a jest timeout under load, wait and rerun up to 12 times, noting each retry in the changes log. Staging is not committing; never commit.
  - Success: `node scripts/check.mjs` exits 0
- [ ] Step 6.2: Run the negative controls (Testing) and restore with `git checkout --` / delete the scratch file; confirm `git status` is back to the slice's own changes
- [ ] Step 6.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 6.4: For anything beyond minor (a guard that cannot be made to fail, a jest-expo behaviour contrary to research Evidence 13, a secret-scan hit): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Slice verification green — Command: `node scripts/check.mjs` (slice staged) — Traces to: task Verification
- Wrapper behaviour, fallback, error mapping, gap rule — Command: `npm test -w @cotraining/mobile -- features/capture/dual-capture` — Traces to: user requirement (typed wrapper, mocked native, JS fallback); D-b; AC-4.8
- Import boundary enforced — Command: `npm test -w @cotraining/mobile -- features/capture/boundary` — Traces to: user requirement (guard test); ADR-0004 T17
- Native sources keep the hard rules as text — Command: `npm test -w @cotraining/mobile -- features/capture/native-sources` — Traces to: ADR-0004; AC-4.10, AC-4.14
- Permission strings da and en, camera only — Command: `npm test -w @cotraining/mobile -- app.config` — Traces to: user requirement (permission strings)
- No new npm dependency — Command: `git -C C:/dev/af-wt/wp4-dual-capture-module diff --name-only bf2f5fb -- '**/package.json' package-lock.json` prints nothing — Traces to: task Bounds
- Nothing outside `apps/mobile`, `docs` and the tracking dir changed, and `scripts/spikes/` untouched — Command: `git -C C:/dev/af-wt/wp4-dual-capture-module status --porcelain` lists only those paths — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The module compiles and runs on devices, both modes, both platforms — How to verify: David runs `docs/spikes/S-1.md` V1-V12 on his phone(s) after his own EAS/dev build — Traces to: AC-4.9; D-f; task ("device checks as VERIFY items")
- Camera permission copy in da and en is acceptable — How to verify: David (and counsel) read `CAMERA_USAGE` in `app.config.ts` — Traces to: D-d; AC-X12
- The CameraX version and the native API names match the vendors' docs — How to verify: David or a later research step checks `android/build.gradle` and S-1 V12 — Traces to: research External

## Testing

Characterisation first: before editing, run `npm test -w @cotraining/mobile -- app.config` and record that the D6 assertions pass at bf2f5fb (the existing behaviour the edit intentionally changes: "no camera key" becomes "camera key, nothing else"). The `expo-camera`/`expo-notifications` absence assertions and the push tests are characterisation that must stay green unchanged in meaning.

Suites: the whole mobile jest suite through `node scripts/check.mjs` (lint, typecheck, test), which also runs `components/modal-guard.test.ts` and `lib/push/boundary.test.ts` over the new files.

Negative controls (Step 6.2; each must go red, then be restored):

1. Add a scratch file `apps/mobile/features/home/zz-capture-leak.ts` with `import { nativeDualCapture } from '../../modules/dual-capture';` — `boundary.test.ts` must fail naming that file. Delete the file.
2. Insert `let s = URLSession.shared` in `DualCaptureModule.swift` — `native-sources.test.ts` must fail. Restore with `git checkout --` only if the file is committed; otherwise remove the line by hand and re-run to see green.
3. Change the wrapper's gap comparison to `>=` 100000 (or drop it) — the `gap_exceeded` case in `dual-capture.test.ts` must fail. Revert.
4. Remove `NSCameraUsageDescription` from `locales.en` — `app.config.test.ts` must fail. Revert.

Verify each control actually changed the file (a no-op patch proves nothing) before reading its red.

Why it was not caught: N/A - new work; there was no earlier behaviour to miss.

## Falsifiable Verification

- Nothing outside `features/capture/` and `modules/dual-capture/` imports the module. Fails when: `boundary.test.ts` passes while negative control 1's leaking file exists, or fails on the clean tree.
- The JS fallback makes the feature importable in jest and returns `none`. Fails when: importing `features/capture` in `dual-capture.test.ts` throws `Cannot find native module`, or `createDualCapture(null).capability()` resolves anything but `none`.
- A sequential pair over `maxGapMs` is never returned. Fails when: the test with `gapMs` 1501 resolves a pair instead of rejecting `gap_exceeded`.
- Every native failure reaches the caller as a typed code. Fails when: any of the seven codes thrown by the fake arrives with a different `code`, or an unknown error arrives with a code other than `capture_failed`.
- The native sources carry no network, photo-library, microphone or background code and do carry the foreground and cache checks. Fails when: `native-sources.test.ts` passes with negative control 2 applied, or any banned token is found by `grep -nE "URLSession|HttpURLConnection|MediaStore|PHPhotoLibrary|RECORD_AUDIO|startForeground" -r apps/mobile/modules/dual-capture`.
- The app config declares camera permission strings in da and en and nothing else camera-adjacent. Fails when: `buildConfig` output lacks `locales.da.ios.NSCameraUsageDescription` or `locales.en.ios.NSCameraUsageDescription`, or contains a `Microphone`/`PhotoLibrary` key, `UIBackgroundModes` or `expo-camera`.
- No npm dependency was added. Fails when: `git diff --name-only bf2f5fb` lists any `package.json` or `package-lock.json`.
- The module actually captures on devices in both modes. Fails when: S-1 V1-V4 record a wrong mode, a missing file, or `gapMs` over 1500 on David's devices (manual; the only falsifier of the native code).

## Bug Class and Guard

N/A - new work, not a bug fix; the guards here (import boundary, native-source text) are requirements of the task and ADR-0004, not a response to a recurring defect.

## Risks

- Native code is written without compiling or running it (no native build allowed) — Mitigation: keep native thin and mirror the installed expo-secure-store module; text guard for the hard rules; S-1 V11 makes the first build David's explicit check; DECISIONS marks all native behaviour VERIFY (David).
- Platform API names or CameraX version assumptions are wrong (research External not verified) — Mitigation: read installed SDK headers where available; every such fact is an S-1 V12 item; the wrapper's fallback path keeps the app usable when the module returns `none` or rejects.
- jest-expo's mock of `expo`/`expo-modules-core` returns something other than null for `requireOptionalNativeModule` — Mitigation: the wrapper's factory takes the native as a parameter, so the tests never depend on the preset; Step 3.4 records the observed value.
- Autolinked module with no `NSCameraUsageDescription` would crash iOS — Mitigation: D-d declares the string unconditionally, asserted with and without push.
- Merge conflict with `wp4-mobile-live-client` in `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` — Mitigation: append-only edits, a separate section, no reflow.
- `modal-guard.test.ts` or ESLint objects to the new TS files — Mitigation: run the full mobile suite in Step 6.1; fix inline if minor.
- Permission copy promises something SPEC does not (sharing scope) — Mitigation: Step 5.1 checks the copy against SPEC; copy is marked for David and counsel.

## Open Decisions (resolve before implementing)

All are taken unattended on the recommendation and recorded in the DECISIONS section (Step 5.6); David may override at the plan gate.

- D-a Extra functions `permissionStatus()` and `requestPermission()` — Recommended: add (capture-lib then needs no camera dependency). Impact if deferred: capture-lib may need `expo-camera`, a new dependency.
- D-b `capture()` returns `gapMs`; the wrapper rejects a sequential pair over `maxGapMs` (default 1500) with `gap_exceeded` — Recommended: add. Impact if deferred: AC-4.9's gap bound cannot be enforced.
- D-c `setPreview(on)` toggles the preview output only; no native preview view this slice — Recommended: no view. Impact if deferred: none now; a capture slice adds a view if the screen needs one.
- D-d Permission strings unconditional, not behind a flag — Recommended: unconditional. Impact if deferred: a build without the flag crashes on first camera touch. This changes when the camera can be asked for (AC-X12): David decides at merge.
- D-e Android declares `android.permission.CAMERA` only — Recommended: as stated. Impact if deferred: none.
- D-f `docs/spikes/S-1.md` is the device VERIFY checklist — Recommended: write it. Impact if deferred: AC-4.9's device test has no home.
- P-1 Import `requireOptionalNativeModule` from `expo` rather than `expo-modules-core` — Recommended: from `expo` (direct dependency; same function re-exported at `Expo.d.ts:5`). Impact if deferred: an import of a transitive package that lint or a future hoisting change may break.
- P-2 CameraX comes in as Gradle dependencies of the module (`camera-core`, `camera-camera2`, `camera-lifecycle`, one pinned 1.4.x version) — Recommended: accept; they are native, not npm, so the "no new npm dependency" bound holds, and there is no other way to reach concurrent cameras on Android. Impact if deferred: no Android implementation. David may read this as a new dependency; flagged VERIFY (David).
- How David triggers S-1 on the device (a dev-only screen or the capture slices' UI) — Recommended: leave to the capture slices; this slice ships no screen. Impact if deferred: S-1 runs when the first capture UI lands.

## Out of Scope

- Upload, downscale, EXIF-free re-encode, SAS — Reason: wp4-capture-lib (task).
- The `CameraPermission` port adapter in `features/session/permission.ts` and arming the camera indicator — Reason: wp4-capture-lib (W15a decisions 8, 14; research Scope out).
- Moment trigger, shutter cue, haptic, any capture screen — Reason: wp4-mobile-snapnow and wp4-mobile-live-client.
- A native preview view (`DualCapturePreview`) — Reason: D-c.
- Deleting cache files after use — Reason: capture-lib owns the file lifecycle (research Potential Next Research).
- `android.package` and Play setup — Reason: out of this slice (research Potential Next Research).
- Any native build, EAS, az, gh call, git remote, deploy, migration — Reason: task Bounds.
- `scripts/spikes/` and any S-1 harness there — Reason: task Bounds.
- `expo-camera` or `react-native-vision-camera` — Reason: research Alternatives A and B rejected; no new npm dependency.
