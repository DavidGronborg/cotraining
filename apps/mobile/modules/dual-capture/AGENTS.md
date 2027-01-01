# Agent instructions: apps/mobile/modules/dual-capture

The DualCapture local Expo module (ADR-0004; built in W16b, slice `wp4-dual-capture-module`): front and back photo capture, simultaneous where the device supports it and one after the other otherwise. Expo's autolinker finds it under `apps/mobile/modules/` with no config plugin and no npm dependency.

| Path | Holds |
| --- | --- |
| `expo-module.config.json` | the registration: `DualCaptureModule` (apple), `expo.modules.dualcapture.DualCaptureModule` (android) |
| `src/types.ts` | the contract: eight functions (the seven the app calls, and `discard`, which only the wrapper calls), `CapturePair` (`front`, `back`, `mode`, `gapMs`), the native error codes |
| `src/native.ts` | the one `requireOptionalNativeModule('DualCapture')` (null where the module is not linked) |
| `index.ts` | re-exports the two above, nothing else |
| `ios/` | `DualCapture.podspec` and `DualCaptureModule.swift` (AVFoundation: `AVCaptureMultiCamSession` or one `AVCaptureSession`) |
| `android/` | `build.gradle` (CameraX, one pinned version), an empty manifest, `DualCaptureModule.kt` (CameraX concurrent camera or one camera at a time) |

## Rules

- Imported only from `features/capture/` (T17). `features/capture/boundary.test.ts` fails on any other import, `require`, `jest.mock` or `require*NativeModule('DualCapture')`, and on a `require*NativeModule` call in this directory outside `src/native.ts`.
- Native stays thin: open, capture, close and report facts (mode, measured gap, a failure code). The rules (the gap limit, the error mapping, one capture at a time, the fallback) live in `features/capture/dual-capture.ts`, where jest tests them.
- The hard rules, checked as text by `features/capture/native-sources.test.ts`: open only while the app is active (iOS `applicationState == .active`, Android `Lifecycle.State.RESUMED`); close at once on resign-active and background; write only to the app cache directory; no network, photo library, media store, microphone, background mode or foreground service; never suppress the OS camera indicator.
- Session identity (W16b decision 16): every open and close starts a new session id; a capture checks `alive(id)` after every asynchronous step before it binds, swaps or stores, `closeSession` settles the capture in flight with `not_open` before it releases anything, and every partial failure deletes the photos it already wrote. `discard` deletes only files directly inside the module's own cache directory. `native-sources.test.ts` checks the guards as text.
- Sequential failure and labelling (review round 3): on Android every sequential exit after the back bind calls `restoreFront`, which rebinds the front camera or, when that bind fails too, holds a critical `busy` fault until `close` (RT31, RT35); on iOS the sequential path swaps to a named input through `useInput`, whose result is never dropped, and refuses a capture `busy` when the front input cannot be restored before its first shot (RT44). `native-sources.test.ts` checks both as text.
- `capability` is an upper bound (iOS `openSession` may settle on sequential over the multi-cam hardware or pressure budget); a pair's `mode` is authoritative (RT48). Sequential `gapMs` runs from the first saved photo to the second and so includes the swap or rebind (RT49).
- The manifest declares no permission: `app.config.ts` declares `android.permission.CAMERA` and the iOS usage strings.
- Every change to when or how the camera is used is David's decision at merge (AC-X12).
- An agent never runs a native build (`expo prebuild`, `pod install`, Gradle, `eas build`). Nothing here has been compiled by an agent; the device checks are `docs/spikes/S-1.md`.
