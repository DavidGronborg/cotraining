<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: research:wp4-dual-capture-module -->
# Research: wp4-dual-capture-module (production dual-capture native module, W16b)

**Commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16
**Branch:** run/wp4-dual-capture-module
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-dual-capture-module)
**Date:** 2027-01-01

Build the production dual-capture native module (front and back camera, iOS and Android, simultaneous where the device supports it and sequential otherwise) as a local Expo module `apps/mobile/modules/dual-capture`, reachable only through `apps/mobile/features/capture` with a typed TypeScript wrapper, a JS fallback and a guard test. SPEC AC-4.9, WAVE-PLAN row `wp4-dual-capture-module`, ADR-0004. cotraining-D12 (`delivery/cotraining/decisions/2026-12-31-2.md:8`) lifted D6's build lock, so the spike S-1 becomes evidence from the built feature. No upload, downscale or EXIF work here (wp4-capture-lib). Native code cannot run in jest and no native build is run; device checks become VERIFY items for David's phone.

## Scope and Success Criteria

- Scope in: `apps/mobile/modules/dual-capture/` (Swift, Kotlin, `expo-module.config.json`, podspec, gradle, a thin `index.ts`), `apps/mobile/features/capture/` (typed wrapper, JS fallback, error mapping, tests, the import guard), camera permission strings in da and en in `app.config.ts`, the two app-config tests that currently forbid them, docs (`apps/mobile/AGENTS.md`, `docs/DECISIONS.md` slice section, `docs/adr/0004` status line, `docs/spikes/` S-1 VERIFY checklist).
- Scope out: upload, downscale, EXIF-free re-encode, SAS (wp4-capture-lib); the camera permission adapter for `features/session/permission.ts` and arming the indicator (wp4-capture-lib, W15a decisions 8 and 14); the moment trigger, shutter cue and haptic (wp4-mobile-snapnow and wp4-mobile-live-client); any native build, EAS, az, gh call; `scripts/spikes/`; new npm dependency; migration.
- Assumptions (nobody could be asked; each is recorded again as a decision below where it binds the plan):
  1. `expo-modules-core` 58.2.3 resolves from the root `node_modules` (`C:/dev/cotraining/node_modules/expo-modules-core/package.json`) as a transitive dependency of `expo`; no `package.json` change is needed. The worktree itself has no `node_modules`: the implementer runs `npm ci` at the root (CLAUDE.md Commands).
  2. The S-1 spike has no artefact in this repository (see Evidence). ADR-0004 is therefore treated as "Proposed, built now, confirmed by the device checks".
  3. Platform API names in the Evidence "External" part (`AVCaptureMultiCamSession`, CameraX concurrent cameras) come from the repository's own TECH-SPEC and from the implementer's platform knowledge; they are not verified against vendor docs today and every one becomes a VERIFY item.
- Success criteria for this research:
  - The planner can write the file list, module surface, test list and config edits without re-investigating the repository.
  - The selected approach rests on cited ADR, SPEC and installed-package evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-dual-capture-module --repo C:/dev/af-wt/wp4-dual-capture-module --term dual-capture --term DualCapture --term wp4-dual-capture-module` exited 0 with hits only for the string `dual-capture` or `DualCapture` in earlier slices' prose (wp0-skeleton, wp0-mobile-shell, wp1-mobile-signin-profile, wp1-identity-api, wp4-spike-s2-hosted, wp1-signin-live-r1, wp7-push-client research and plans, and `apps/mobile/AGENTS.md`'s ADR-04 mentions): all related or unrelated, none the same change. `apps/mobile/modules/` and `features/capture/` do not exist at this commit (`ls` of both failed). `git worktree list` shows this worktree as the only `wp4-dual-capture-module`; the sibling worktrees are `wp4-mobile-live-client` (features/live) and `wp4-media-pipeline-r3` (services, infra), different changes.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; nothing like the module exists.
- Premise: N/A - new work, no existing behaviour to confirm. (The two claims the task makes about the repository were checked anyway: `expo-modules-core` is part of Expo, Evidence Codebase 12; S-1 is not in `docs/spikes/`, Evidence Codebase 3.)

## Research Questions

1. What does the ADR and SPEC require of the module's surface, modes and hard rules?
2. Is S-1 evidence present in the repository, and what does that mean for the build?
3. Where does an Expo local module live, and how is it autolinked and written, with no new dependency?
4. How does the TS wrapper become testable in jest with the native module absent?
5. How is "only `features/capture` imports the module" enforced, given the repo's guard-test pattern?
6. How are camera permission strings declared in da and en, and which existing tests forbid them?
7. What does the wrapper hand the later slices (permission port, capture-lib, snap-now, live client) and what stays out?

## Selected Approach

**A local Expo module `DualCapture` at `apps/mobile/modules/dual-capture/` (Swift + Kotlin, Expo Modules API) with a thin TS binding, wrapped by `apps/mobile/features/capture/` (typed, error-mapped, injectable), with a JS fallback, source-text guard tests for the import boundary and for the native sources' hard rules, and permission strings declared unconditionally in `app.config.ts` through `locales` plus a default `infoPlist` string.**

**Rationale:** ADR-0004 fixes the module name, location, five-function surface and hard rules (`docs/adr/0004-dual-capture-module.md:7`), and TECH-SPEC rejected expo-camera (one active camera) and react-native-vision-camera (no multi-camera known) (`delivery/cotraining/design/TECH-SPEC.md:43-45`). Expo's autolinker finds `./modules` by default (`node_modules/expo-modules-autolinking/build/commands/autolinkingOptions.js:201`), so the module needs no config plugin and no dependency. jest-expo already replaces `requireNativeModule` with a mock that throws when no mock exists (`node_modules/jest-expo/src/preset/setup.js:341-347`), so the binding must be injected or mocked: a factory `createDualCapture(native)` in the wrapper makes that a parameter rather than a jest hack.

**Pattern reference:** the module skeleton mirrors an installed Expo module, `node_modules/expo-secure-store` (`expo-module.config.json`, `ios/*.podspec`, `android/build.gradle`, `SecureStoreModule.swift:8-19`, `SecureStoreModule.kt:35-42`); the boundary test mirrors `apps/mobile/lib/push/boundary.test.ts:1-50` (read sources as text, fold `\r\n`, drop comments, list offenders); the port-with-injected-adapter shape mirrors `apps/mobile/features/session/permission.ts:1-50`.

**Implementation impact (preview, not a plan):**

- New `apps/mobile/modules/dual-capture/`: `expo-module.config.json` (platforms apple, android; module name `DualCapture`), `ios/DualCapture.podspec` + `DualCaptureModule.swift`, `android/build.gradle` + `src/main/java/expo/modules/dualcapture/DualCaptureModule.kt`, `src/types.ts` (the contract), `src/native.ts` (the only `requireOptionalNativeModule('DualCapture')`), `src/fallback.ts` (JS fallback: `capability` `none`, everything else rejects `unsupported`), `index.ts`.
- New `apps/mobile/features/capture/`: `dual-capture.ts` (the wrapper, `createDualCapture(native)` and the default instance), `errors.ts` (code mapping), `index.ts` (the feature's public surface), tests: `dual-capture.test.ts` (mocked native), `boundary.test.ts` (the guard), `native-sources.test.ts` (native text guard), plus the feature's `AGENTS.md`.
- `apps/mobile/app.config.ts`: `ios.infoPlist.NSCameraUsageDescription` (default, da), `CFBundleAllowMixedLocalizations`, `locales` da and en, `android.permissions: ['android.permission.CAMERA']`; `app.config.test.ts:134-148` and `app.config.push.test.ts:74-80` change to assert the new state.
- Docs: `apps/mobile/AGENTS.md` (Camera row, Boundaries, Structure), `docs/DECISIONS.md` (new W16b section), `docs/adr/0004-dual-capture-module.md` (status line and the extra functions), `docs/spikes/S-1.md` (VERIFY checklist for David's phone; a new file, not under `scripts/spikes/`).

## Evidence

### Codebase

1. `docs/adr/0004-dual-capture-module.md:5-7` - status "Proposed; S-1 confirms or sends it back". Surface: `capability()`, `open({preview})`, `setPreview(on)`, `capture() -> {front, back, mode}`, `close()`. Refuses to open unless the app is active (iOS `UIApplication.State.active`, Android lifecycle `RESUMED`), never runs in the background, writes only to the app cache directory (excluded from backup), no network code. Imports only from `features/capture/` (T17).
2. `delivery/cotraining/SPEC.md:163` (AC-4.9) - simultaneous where supported (iPhone multi-camera; Android reporting concurrent front and back), otherwise one after the other within `dual_capture_max_gap_ms`; each snap records `capture_mode` `simultaneous` or `sequential`; device test on one supported and one unsupported device. SPEC:161 (AC-4.8): automatic failure (camera in use, permission revoked, thermal limit) falls back to the prompt path. SPEC:164 (AC-4.10): nothing captured in the background. SPEC:165 (AC-4.11): the OS camera indicator is never suppressed.
3. `docs/spikes/` holds only `S-2.md` and `results/`; `scripts/spikes/` holds only `s2/`. No S-1 harness or document exists. `delivery/cotraining/build/WAVE-PLAN.md:68` lists `wp4-spike-s1-dual-capture` as "only if David confirms"; it is not in the tree. cotraining-D12 made S-1 "evidence from the built feature" (task text; `decisions/2026-12-31-2.md:8`).
4. `delivery/cotraining/design/TECH-SPEC.md:12` - Swift `AVCaptureMultiCamSession` / `AVCaptureSession`; Kotlin CameraX with concurrent camera. `:306` - `devices.dual_capture` is `simultaneous`, `sequential` or `none`, so `capability()` returns exactly those three. `:352` - `dual_capture_max_gap_ms` 1500 for the sequential fallback. `:43-45` - expo-camera is a fallback only; vision-camera rejected.
5. `apps/mobile/AGENTS.md:49,55,56` - Camera row "own Expo module `modules/dual-capture` (ADR-04), from WP4 only"; "imported only from `features/capture/`; a code-level check will enforce it"; "No camera, microphone or photo permission in `app.config.ts` until then" and the camera permission is a port supplied by wp4-capture-lib. This slice changes line 56's permission clause (the strings land here; the port adapter stays capture-lib's).
6. `apps/mobile/features/session/permission.ts:10-50` - `CameraPermission` port (`available`, `status`, `request`, `openSettings`), `CameraPermissionProvider`; "Nothing here imports a native module or touches a camera". `apps/mobile/features/capture/` does not exist.
7. `apps/mobile/app.config.ts:32-34` and `:96-127` - no `locales`, no `infoPlist` camera key, no `android` block (no `android.package` either: a hosted Android build needs it, out of scope here, see Potential Next Research). `plugins` is a list built from flags.
8. `apps/mobile/app.config.test.ts:134-148` asserts no `Camera|Microphone|PhotoLibrary` infoPlist key and no `expo-camera` plugin; `apps/mobile/app.config.push.test.ts:74-80` asserts the same with push on. The infoPlist assertion must change; the `expo-camera` assertion stays true and should stay.
9. `apps/mobile/lib/push/boundary.test.ts:1-50` - the guard pattern: `code()` folds `\r\n` and strips comments, `sources()` walks dirs skipping `node_modules dist .expo ios android`, lists offenders with `relative`. The SKIP set includes `ios` and `android` directories, so a guard walking `apps/mobile` skips the module's native folders (the native text guard reads them by explicit path instead).
10. `apps/mobile/components/modal-guard.test.ts` scans every source file of `apps/mobile`, so new `.ts` under `modules/` is scanned; it imports nothing from the module and is unaffected.
11. `apps/mobile/tsconfig.json:4-7` includes `**/*.ts(x)` (so `modules/dual-capture/**/*.ts` is type-checked); `eslint.config.js` ignores only `dist` and `.expo`. `.gitignore` ignores `apps/mobile/ios/` and `apps/mobile/android/` (root-anchored), so `apps/mobile/modules/dual-capture/ios` and `android` are tracked.
12. `node_modules/expo-modules-core/package.json` version 58.2.3 in `C:/dev/cotraining/node_modules` (681 entries); the worktree has no `node_modules`. `node_modules/expo-modules-core/src/requireNativeModule.ts:16-43` - `requireNativeModule` throws `Cannot find native module`; `requireOptionalNativeModule` returns null. `expo/package.json` lists no `nativeModulesDir` override; the autolinker default is `./modules` (`expo-modules-autolinking/build/commands/autolinkingOptions.js:201`) and marks such modules `isLocal` (`types.d.ts:14`).
13. `node_modules/jest-expo/src/preset/setup.js:273-347` - the preset mocks `expo-modules-core`; `requireNativeModule(name)` returns a mock from `<package>/mocks/<name>` or throws. A module without a mock throws at import unless the binding uses `requireOptionalNativeModule` (returns null, handled by the fallback).
14. `node_modules/expo-secure-store` (already a dependency) - `expo-module.config.json` shape (`platforms`, `apple.modules`, `android.modules`), podspec (`s.dependency 'ExpoModulesCore'`, `static_framework`), `android/build.gradle` (`com.android.library`, `expo-module-gradle-plugin`, `namespace`), Swift `Name(...)` / `AsyncFunction(...)` (`ios/SecureStoreModule.swift:8-19`), Kotlin `Name`/`AsyncFunction ... Coroutine` (`android/.../SecureStoreModule.kt:35-42`).
15. `node_modules/@expo/config-types/build/ExpoConfig.d.ts:185-189` - `locales` is `{[lang]: string | object}` with platform keys nested under `ios`/`android`. `node_modules/@expo/config-plugins/build/utils/locales.js:68-115` - a string is a JSON path, any other value is used inline; top-level non-platform keys apply to both platforms. `node_modules/@expo/config-plugins/build/ios/Locales.js` writes `<lang>.lproj/InfoPlist.strings` from it. The locales plugin is in prebuild's default plugins (`@expo/prebuild-config/build/plugins/withDefaultPlugins.js:103,136`).
16. `apps/mobile/AGENTS.md:35` and `docs/DECISIONS.md` W15a decisions 8, 9, 14 - the indicator stays `off` until a capture slice arms the camera; the permission adapter, arming and `setIndicator('live')` are named follow-ups of wp4-capture-lib and wp4-mobile-snapnow, not this slice.
17. `docs/DECISIONS.md` headings follow `## W<wave> decisions (slice <slug>, <date>)` with numbered items, VERIFY (David) tags on taste or risk items (e.g. `## W15a decisions` at line 1155).

### External

- Not verified today: no vendor documentation was fetched (WebFetch was not used). The platform facts below are the implementer's starting points and each is a VERIFY item, not a cited finding: iOS `AVCaptureMultiCamSession.isMultiCamSupported` and the multi-cam format constraints (`isMultiCamSupported` formats, hardware cost, two inputs and two photo/video outputs); Android CameraX concurrent camera (`ProcessCameraProvider.availableConcurrentCameraInfos`, Android 11+ per SPEC Q1 at `SPEC.md`/TECH-SPEC Q1 line 397). The implementer reads the installed SDK headers where possible and notes anything unchecked.

### Conventions Observed

- Port with injected adapter and a "not available" default - `features/session/permission.ts:10-50`.
- Source-text guards with `\r\n` folded, comments dropped - `lib/push/boundary.test.ts:18-39`, `components/modal-guard.test.ts`.
- One DECISIONS section per slice, numbered, VERIFY tags - `docs/DECISIONS.md:1155`.
- Each package directory has its own `AGENTS.md` - CLAUDE.md Structure; a new `features/capture/AGENTS.md` (and a short one in the module directory) follows it.
- Provenance and synthetic-data rules: tests use synthetic file names such as `file:///cache/synthetic-front.jpg`; no real image, no secret.

## Alternatives Evaluated

### Alternative A: expo-camera, sequential only

- Summary: add `expo-camera` and take two pictures in a row.
- Pros: no native code to maintain, works in jest with its own mocks.
- Cons: never `simultaneous`; a new npm dependency.
- Rejected because: TECH-SPEC allows it only if S-1 fails and David accepts (`TECH-SPEC.md:45`); S-1 has not failed, the task forbids a new dependency, and `expo-camera` in config is still asserted absent (`app.config.test.ts:147`).

### Alternative B: react-native-vision-camera

- Summary: the community camera library.
- Pros: rich API.
- Cons: large dependency on the camera path; no simultaneous multi-camera known (`TECH-SPEC.md:44`).
- Rejected because: same; and it would need a config plugin and a dependency.

### Alternative C: config plugin plus separate npm package under `packages/`

- Summary: publish the module as a workspace package and link it as a dependency.
- Pros: reusable.
- Cons: adds a dependency edge and a second boundary; ADR-0004 names `modules/dual-capture` and the guard keys on that path (`AGENTS.md:55`).
- Rejected because: ADR-0004 and the "no new dependency" bound.

### Alternative D: module exposes the wrapper logic itself (no `features/capture` layer)

- Summary: put error mapping and the gap rule in Swift and Kotlin.
- Pros: one place.
- Cons: the logic cannot be tested in jest; twice in two languages.
- Rejected because: the task requires a typed TS wrapper testable against a mocked native module; native code stays thin (capture, report facts) and the wrapper holds the rules.

## Open Decisions for the User

Each is taken unattended on the recommendation and recorded in the slice's DECISIONS section; David may override.

- **D-a. Extra module functions beyond ADR-0004's five: `permissionStatus()` and `requestPermission()` (recommended: add).** Without them wp4-capture-lib would need `expo-camera` or another dependency just to implement the `CameraPermission` port (`features/session/permission.ts:13-22`). Both are thin (`AVCaptureDevice.authorizationStatus/requestAccess`, Android runtime permission through `appContext.permissions`). The ADR is updated in the same slice. Alternative: keep five, and let capture-lib decide (risk: a dependency).
- **D-b. `capture()` result adds `gapMs` (0 when simultaneous) beyond `{front, back, mode}` (recommended: add).** The wrapper needs the measured gap to enforce `dual_capture_max_gap_ms` (default 1500, `TECH-SPEC.md:352`) and to report a pair that missed it; `mode` alone cannot. The wrapper rejects a sequential pair over the limit with `gap_exceeded` and never returns it as a snap. The limit is a wrapper parameter (`maxGapMs`), not a hard-coded native value, because it is a server setting.
- **D-c. `setPreview(on)` in this slice toggles the preview output only; no native preview view is built (recommended).** A view is untestable here and the capture slices decide what the screen shows; the ADR's comment that the 3 s cue covers a cold open (`ADR-0004 Consequences`) means the preview can stay off. Alternative: ship a `DualCapturePreview` ExpoView now (more unverifiable native code in a build David cannot test from here).
- **D-d. Permission strings unconditional in `app.config.ts`, not behind a flag (recommended).** The module is autolinked into every build, and an iOS process that touches the camera without `NSCameraUsageDescription` is terminated. A flag like `COTRAINING_PUSH` would leave that trap for a build without the flag. Copy (the da and en strings) is marked `COPY FOR DAVID AND COUNSEL TO READ` like the consent text (W15a decision 11); AC-X12 (a change to when or how the camera is used) applies at merge: David decides.
- **D-e. Android permission text.** Android has no per-language usage string for the system dialog; only `android.permissions: ['android.permission.CAMERA']` is declared, and the in-app rationale is the i18n catalogue's (capture-lib). No microphone, no photo library, no background modes are declared (AC-4.14, AC-4.10).
- **D-f. No S-1 document exists; this slice writes `docs/spikes/S-1.md` as the device VERIFY checklist (recommended).** One supported and one unsupported device per SPEC AC-4.9; results are David's to record. `scripts/spikes/` is not touched.

## Potential Next Research

- Android `android.package` and Google Play setup are absent in `app.config.ts`; a hosted Android build needs them - Reason: out of this slice, but the module's Kotlin package and Gradle namespace (`expo.modules.dualcapture`) are independent of it. Reference: `app.config.ts:96-127`.
- CameraX concurrent-camera device share and the thermal behaviour on real devices - Reason: SPEC Q1 asks for the share falling to sequential; only David's devices can answer. Reference: TECH-SPEC Q1 (`TECH-SPEC.md:397`).
- Deleting the cache JPEGs after capture-lib re-encodes - Reason: the module writes to the cache and never cleans up (ADR: writes only to cache); capture-lib owns deletion. Reference: ADR-0004.
- The native `DualCapturePreview` view and the camera-live pill `capturing` state - Reason: D-c. Reference: `apps/mobile/AGENTS.md:35`.

## Plan Notes (for rpi-plan; not decisions)

- **Module contract (`modules/dual-capture/src/types.ts`)**: `CaptureCapability = 'simultaneous' | 'sequential' | 'none'`; `CaptureMode = 'simultaneous' | 'sequential'`; `capability(): Promise<CaptureCapability>`, `open({preview}): Promise<void>`, `setPreview(on): Promise<void>`, `capture(): Promise<{front: string; back: string; mode: CaptureMode; gapMs: number}>`, `close(): Promise<void>`, `permissionStatus(): Promise<'granted'|'undetermined'|'blocked'>`, `requestPermission()` likewise. File values are `file://` URIs in the cache directory. Native error codes: `not_active`, `permission_denied`, `unsupported`, `busy` (camera in use), `thermal`, `not_open`, `capture_failed`; the wrapper maps them to one typed `CaptureError` with a `code`, matching AC-4.8's failure list.
- **Wrapper (`features/capture/dual-capture.ts`)**: `createDualCapture(native: DualCaptureNative | null, {maxGapMs = 1500})`; with `null` it is the JS fallback (`capability` `none`, `open` rejects `unsupported`), so simulators, web and jest never throw at import. It serialises calls (one open session; `capture` before `open` is `not_open`), never retries, never touches React or the network. The default instance binds `requireOptionalNativeModule('DualCapture')` inside `modules/dual-capture/src/native.ts` only.
- **Native, iOS**: `definition()` with `Name("DualCapture")`; open refuses unless `UIApplication.shared.applicationState == .active` (main thread); observe resign-active and background and close the session at once; photos to `FileManager` caches directory; `AVCaptureMultiCamSession` when `isMultiCamSupported`, else a single `AVCaptureSession` switching front then back (`capability` `sequential`); `none` with no camera (simulator). **Native, Android**: `Name("DualCapture")`; open refuses unless the current activity lifecycle is at least `RESUMED`; `OnActivityEntersBackground` closes; CameraX concurrent binding when `availableConcurrentCameraInfos` lists a front-back pair, else sequential rebind; files in `context.cacheDir`. No `URLSession`, `HttpURLConnection`, OkHttp or socket; no `UIBackgroundModes`, no foreground service.
- **Tests (jest)**: wrapper against a fake native (capability mapping, simultaneous result, sequential within the gap, sequential over the gap rejected, each error code mapped, `open` refused before capability none, `capture` before `open`, calls serialised, `close` idempotent); the fallback with `native = null`; `boundary.test.ts`: no file outside `features/capture/` and `modules/dual-capture/` (tests included) references `modules/dual-capture`, `DualCapture` native name or `requireNativeModule('DualCapture')`, in static, dynamic or `require` form, with a self-check over bad and good snippets like `modal-guard.test.ts`; `native-sources.test.ts` reads the Swift and Kotlin text (fold `\r\n`) and fails on a network API, a photo-library or `MediaStore` use, a missing foreground check, a path outside caches/`cacheDir`; the app-config tests assert `NSCameraUsageDescription` in da and en, `CFBundleAllowMixedLocalizations`, no microphone, no photo library, no `UIBackgroundModes`, no `expo-camera`.
- **VERIFY items (David's phone, into `docs/spikes/S-1.md` and the DECISIONS section)**: iPhone with multi-camera support returns `simultaneous` and both files open; an older iPhone or a multi-cam-unsupported one returns `sequential` with `gapMs` at most 1500; Android device with concurrent cameras and one without; backgrounding during open closes the session and the OS camera indicator goes off; the OS indicator is never suppressed; permission strings read in Danish and English; the module builds at all (first native build is David's, EAS).
- **Conflict watch**: `wp4-mobile-live-client` (this wave) also edits `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`; append new rows and a new section only, never reflow existing ones. The verification is `node scripts/check.mjs` with the slice staged; the DB-test retries the task names apply only to `tests/db`.
