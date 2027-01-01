# Agent instructions: apps/mobile/features/capture

The typed door to the DualCapture module (`modules/dual-capture`, ADR-0004; W16b, slice `wp4-dual-capture-module`). Everything in the app that uses the camera goes through `index.ts` here.

| Path | Holds |
| --- | --- |
| `dual-capture.ts` | `createDualCapture(native, { maxGapMs, captureTimeoutMs })`, the binder `bindNative` (tests bind a fake; not exported from `index.ts`), the app factory `createAppDualCapture(options)`, the JS fallback `fallbackDualCapture` and the default-options instance `dualCapture` |
| `errors.ts` | `CaptureError` and its codes (`not_active`, `permission_denied`, `unsupported`, `busy`, `thermal`, `not_open`, `capture_failed`, `gap_exceeded`), `toCaptureError` |
| `index.ts` | the public surface |
| `dual-capture.test.ts` | the wrapper against a fake native module, and the fallback |
| `boundary.test.ts` | the import guard (T17), with a self-check over good and bad snippets |
| `native-sources.test.ts` | the native hard rules read as text from the Swift, Kotlin, manifest, Gradle, podspec and module config |

## Rules

- This directory and `modules/dual-capture/` are the only places that import the module; a test that needs a camera injects a fake through `createDualCapture(fake)`, never `jest.mock` of the module.
- The rules are here, not in native code: one call at a time, `capture` only after `open`, `open` refused without a native call on a device with capability `none`, a sequential pair over `maxGapMs` rejected `gap_exceeded`, every failure a typed code. A pair the wrapper refuses is deleted through native `discard` before the rejection; `discard` is not part of `DualCapture`, the type the app sees. A native capture that has not settled after `captureTimeoutMs` (default `DEFAULT_CAPTURE_TIMEOUT_MS`, 10000) is `capture_failed`, the wrapper closes itself and asks native to close, and a pair that arrives after that is discarded (W16b decisions 15 and 16). That bound is the only timer; no retry, no React, no network.
- `maxGapMs` is a parameter because `dual_capture_max_gap_ms` is a server setting (default 1500, TECH-SPEC:352): the caller that reads it builds its instance with `createAppDualCapture({ maxGapMs })`, which binds the real module (review round 3, RT32).
- `capability()` is an upper bound: `open` may settle on sequential (iOS over the multi-cam hardware or pressure budget), so `pair.mode` is authoritative and is what a snap records (RT48). Sequential `gapMs` runs from the first saved photo to the second, so it includes the swap (iOS) or rebind (Android), and the gap limit applies to that figure (RT49).
- Out of scope here and owned by `wp4-capture-lib`: downscale, the EXIF-free re-encode, the SAS upload, deleting the cache files of a pair it received, and the `CameraPermission` adapter for `features/session/permission.ts` (the permission states already use that port's names).
- The native code has never been compiled or run by an agent; device behaviour is `docs/spikes/S-1.md` V1 to V14, David's to record.
