<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: review:wp4-dual-capture-module -->
# Review: wp4-dual-capture-module (production dual-capture native module, W16b)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-dual-capture-module-plan.md`
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-changes.md`
**Research:** `.rpi-tracking/research/2027-01-01/wp4-dual-capture-module-research.md`
**Reviewed at commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp4-dual-capture-module), review round 2
**Review date:** 2027-01-01

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 2
- Minor: 4

Round 2 of the review. Every round-1 finding is fixed, and the lead checked each fix against the code (see Re-review 2). The session identity, the settle-on-close, the observer bookkeeping, the discard path and the capture bound all hold. `check.mjs` passes, and the capture and app.config suites pass (265 tests). Two Major findings remain. First, on Android, a sequential capture whose back bind or back shot fails leaves the session wedged: the front camera is never bound again, native `open` answers early because `openMode` is still set, and every later capture fails until the caller closes explicitly. Android devices without a concurrent pair, which is most of them, use this path. Second, the gap limit is documented as a server setting "the caller passes", but no caller outside `features/capture` can build a wrapper over the real native module, so `dual_capture_max_gap_ms` cannot reach production. Both fixes are small and sit inside the diff.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- none

### Major

- **F-M1 (RT31):** On Android, a failed back bind or back shot in a sequential capture leaves the session with no front camera bound, and it never recovers until an explicit close — `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:372` (and :392) — Confidence: 85/100
  - Why: the zero-context reviewer raised it, and the lead verified it against the code. `bindOne` runs `unwatchAll`, then `unbindAll`, then `bindToLifecycle` (:254-259). When the back bind throws (:372), nothing is bound. When the back shot fails (:392), only the back camera is bound. In both cases the capture settles with a failure but leaves `openMode`, `frontCapture` and `backCapture` as they were, and `sessionFault` is not set. It also drops the observers, so nothing will set it later. The next `capture` passes every check at :324-328 and calls `takePicture` on a front `ImageCapture` that is not bound. The lead's reading of CameraX is that this reports an invalid-camera error, which `faultOf` maps to `capture_failed`; the zero-context reviewer read it as `not_open`. Either way the session is wedged. With `capture_failed` the wrapper stays open and fails every capture. With `not_open` the wrapper marks itself closed, and the next `open` returns at :121 without binding because `openMode` is set. Only the success path rebinds the front camera (:386), and when that rebind fails it marks the fault (:388-389). The two failure paths do neither.
  - Recommended action: `/rpi-implement`. On both failure paths, try to bind the front camera again. If that fails, set `sessionFault` to `busy` with `faultCritical`, as :388 does, or close the session so that `open` rebinds. Add a native-sources text assertion that every sequential failure path after the back bind rebinds the front camera or marks the session fault. Extend S-1 with a device step for the case, for example another app holding the back camera.
- **F-M2 (RT32, RT49):** The server setting `dual_capture_max_gap_ms` cannot reach the real module: `features/capture` offers `createDualCapture(native, options)` but not the native binding, and `dualCapture` is fixed at the 1500 default — `apps/mobile/features/capture/dual-capture.ts:199` (surface at `apps/mobile/features/capture/index.ts:14`) — Confidence: 90/100
  - Why: the zero-context reviewer raised it, citing `index.ts:243`. That file has 17 lines, so the row carries the lead's citation, `dual-capture.ts:199`. Second opinion B makes the same point at `dual-capture.ts:55`. `features/capture/AGENTS.md:18`, DECISIONS item 3 and the research (D-b) all say that the gap limit is a parameter because it is a server setting "the caller that reads it passes". Code outside `features/capture` cannot import `nativeDualCapture`, because `boundary.test.ts` forbids it. Its only options are `dualCapture`, which has the default baked in, and `createDualCapture`, which needs a native object it cannot get. The plan's Step 3.3 gave this surface, so the implementer followed the plan. But the property the plan states, a limit the server sets, does not hold, and AC-4.9's bound is tied to that setting.
  - Recommended action: `/rpi-implement`. Inside `features/capture`, export a factory bound to the native module, for example `createAppDualCapture(options)`, which returns `createDualCapture(nativeDualCapture, options)`. Test that it passes `maxGapMs` and `captureTimeoutMs` through under jest-expo (where it is the fallback), and update `features/capture/AGENTS.md` and DECISIONS item 3 to name it.

### Minor

- **F-m1 (RT41):** The F-M4 order assertions pass when `unwatchAll()` is missing from `closeSession` or `bindOne`, because `indexOf` answers -1 — `apps/mobile/features/capture/native-sources.test.ts:131` (and :133) — Confidence: 95/100. Assert `toBeGreaterThan(-1)` first, as :128-129 do for `pending?.settle(`
- **F-m2 (RT44, RT34):** iOS sequential ignores the result of the swap back to the front camera. If it is refused, the back input stays in, and the next capture labels a back photo `front` and a front photo `back`, with no error — `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:406` (the toggle at :431) — Confidence: 80/100. Swap to a named target input, or fail the pair and set `sessionFault` when the swap back is refused
- **F-m3 (RT48):** iOS `capability()` answers `simultaneous` whenever multi-cam is supported, but `openSession` falls back to sequential when the hardware or pressure cost is over 1.0 — `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:174` (fallback at :244) — Confidence: 85/100. Say in `types.ts`, the ADR and `features/capture/AGENTS.md` that capability is an upper bound and that `pair.mode` is what a snap records
- **F-m4 (RT49):** merged into F-M2. The device half of the claim (the Android rebind may exceed 1500 ms) is already a device check: S-1 V2, V4 and `docs/spikes/S-1.md:38`

The Minor count is 4 SUGGEST rows (RT41, RT44, RT48, RT49). RT49 is listed with F-M2, and RT34 is the NOTE behind F-m2.

## Re-review 2

The rework round changed 13 of the 24 files. The lead read the changes log's rework table and checked each round-1 finding against the code:

- RT1 (F-C1): fixed. `alive(id)` runs before each `bindOne` in a callback (kt:366, :380), and `closeSession` increments `sessionId` and settles `pending` (kt:297-299).
- RT2 and RT22 (F-M1): fixed. Swift `closeSession` settles `pending` before `waiters.removeAll()` (swift:281, :296).
- RT3, RT19 and RT24 (F-M5): fixed. Native code deletes partial files (kt:343-358, :373, :381, :393; swift:369, :415), and the wrapper calls `discard` for a refused pair (dual-capture.ts:178), which only touches files inside the module's cache directory (kt:434-442).
- RT4 (F-M3): fixed. The fault clears on OPEN unless it is critical (kt:269).
- RT5, RT18: fixed (swift:206-212, :216-243, :256-259).
- RT6, RT25: fixed. The synchronous start sits inside a `try` (kt:333-401), and `Pending` settles once (kt:66-84).
- RT7, RT26: fixed (dual-capture.ts:184-191, :151-161).
- RT8 and RT11: fixed. The two notifications are asserted separately (native-sources.test.ts:105-106).
- RT12: fixed (the rejected-open test in dual-capture.test.ts).
- RT17: fixed. The observers are kept in `watched` and removed before each unbind (kt:63, :255, :285-288, :300).
- RT23 (F-M2): fixed. `bounded` is in place (dual-capture.ts:114-139), and the changes log records its fake-timer tests and its negative control.
- The NOTE rows (RT9, RT10, RT13 to RT16, RT20, RT21, RT27 to RT30) stay confirmed. RT13 and RT14 are still open, and the test lens repeats them as RT42 and RT43.

The zero-context reviewer found the two new Major findings. The lens reviewer and the second opinions raised no BLOCK. No round-1 finding came back.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

- Round 1: the native lifecycle edges when a close lands during a capture. On Android a background close was followed by a rebind. On iOS the photo delegates were dropped, so the promise never settled. Around these sat the unbounded wrapper chain, the sticky Android fault, the leaked observers and the orphan files.
- Round 2: the native recovery edges when one step of an Android sequential capture fails (RT31), and the reachability of a wrapper option from outside the boundary (RT32).
- The causes are not the same. Every round-1 fix held, and no round-1 finding came back. They belong to one class, though: native state that a failure path leaves inconsistent. Round 1 fixed the close paths. Round 2 found the failure paths inside a sequential capture that the same review did not reach. RT32 is new in kind: the plan's surface (Step 3.3) does not deliver a property the plan itself states. Both fixes are small and stay inside the diff. The next rework should list every exit of the sequential capture on both platforms and give each one the same rule: rebind the front camera, or mark the fault.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 379, pinned always) ran; security dropped (score 0, reason: no critical path). The lead found nothing the security lens would raise: no secret, no network code, synthetic data only, and `discard` is confined to the module's cache directory
Findings log: written

Round 2. The round-1 rows (RT1 to RT30) keep their text, and only their status changed. The lead verified each fixed row against the code (Re-review 2). There was no BLOCK in this round. The lead fact-checked every second-opinion claim against the cited lines, and none was dismissed. RT49's device half is already covered by S-1, so the row is merged into F-M2. RT32's member citation, `index.ts:243`, points past the end of a 17-line file, so the row carries the lead's citation.

- RT1 | BLOCK | fixed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:296 | Sequential capture rebinds the back then front camera after a background close, with no check that the session is still open
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:239 | closeSession drops the only strong references to in-flight photo delegates, so the capture promise never settles
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:47 | A rejected pair or a partial native failure leaves its cached photos behind with no owner to delete them
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:213 | The Android session fault is never cleared, so one recoverable CameraState error fails every later capture until reopen
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:174 | A device-input throw on iOS open maps to capture_failed instead of busy
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:263 | capturing is set before shoot resolves the context, so a synchronous throw leaves it stuck true
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:114 | close marks the wrapper closed before native close settles, and no test covers a rejected close
- RT8 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/capture/native-sources.test.ts:69 | The resign-active and background rule is one regex alternation, so dropping either observer still passes
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:311 | The measured sequential gap includes the swap and the second photo processing, not only the exposure gap the docs name
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app.config.ts:174 | The camera permission now ships in every build profile, production included, which is David's decision at merge
- RT11 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/capture/native-sources.test.ts:69 | Same alternation as RT8: the test title promises both notifications but the regex passes with one
- RT12 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/capture/dual-capture.test.ts:158 | No test pins that a rejected native open leaves the wrapper closed
- RT13 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/capture/boundary.test.ts:35 | The boundary matcher needs the literal module path, so a sibling under modules importing a relative path gets past it
- RT14 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/capture/dual-capture.test.ts:56 | Only sequential pairs are checked against the gap limit, and no test pins the simultaneous case
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/spikes/S-1.md:14 | Native code was never compiled or run, and checks V1 to V12 wait for David's devices by design
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-changes.md:90 | One full mobile jest run failed under load and was not captured, then passed twice, logged as retry 1
- RT17 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:240 | Observers are removed through use cases already unbound, so none is removed and each rebind adds more
- RT18 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:171 | A throwing device input leaves beginConfiguration unbalanced in both open paths
- RT19 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:313 | When one side of a simultaneous capture fails, the other side's saved photo stays in the cache
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:13 | Neither native exception form was compiled, so V11 must confirm both expose the code errors.ts reads
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/app.config.ts:176 | The inline locales shape and local-module autolinking hold against the installed config packages
- RT22 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:225 | closeSession clears waiters and capturing without settling the capture in flight, so its promise may never settle
- RT23 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/capture/dual-capture.ts:72 | The serial chain has no bound, so one native call that never settles blocks every later call including close
- RT24 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/capture/dual-capture.ts:46 | Photos of a pair rejected as gap_exceeded or malformed stay in the native cache, and the module has no delete call
- RT25 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:253 | A close during an Android capture clears capturing while callbacks are pending, so a late finish hits the wrong state
- RT26 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/capture/dual-capture.ts:93 | setPreview leaves the opened flag true on a native not_open, unlike capture, which resets it
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:15 | The error code round trip to JS needs a device check that a busy or thermal rejection keeps its code
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/app.config.ts:176 | That the da and en locale strings resolve in the built Info.plist is prebuild or device evidence only
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:112 | necessity: the preview flag is stored but nothing reads it in this slice, so it could wait for the view slice
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/android/build.gradle:9 | necessity: nothing here proves ConcurrentCamera works on the pinned CameraX 1.4.2, which V12 covers
- RT31 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:392 | Android sequential: a failed back bind or back shot never rebinds front and sets no fault, so every later capture fails and native open returns early until close
- RT32 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:199 | The public surface has no factory bound to the native module and dualCapture is fixed at 1500, so no caller can apply the server gap setting to the real module
- RT33 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:199 | A second createDualCapture instance over the same native module has its own chain and opened flag, so one call at a time holds per instance only
- RT34 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:406 | iOS sequential: a refused swap back to front makes the next capture shoot the back camera first and label it front
- RT35 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:378 | The nested back shoot runs in the front save callback outside the try, so a throw there escapes to the executor and leaves pending set
- RT36 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:401 | gapMs is measured between the two processed-photo callbacks, not between exposures as types.ts and the ADR state
- RT37 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:371 | The second camera shoots at once after bind or swap, before exposure and focus settle, a photo quality point for S-1 V2 and V4
- RT38 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/capture/boundary.test.ts:43 | The boundary matcher does not catch react-native NativeModules.DualCapture or the global expo modules object as ways to reach the module
- RT39 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:110 | iOS open checks the app state on main and opens on the queue, so a resign-active queued first can leave the camera open while inactive
- RT40 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:120 | On the capture timeout native close runs outside the serial chain and relies on native call order, which no test or doc states
- RT41 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/capture/native-sources.test.ts:131 | The F-M4 order checks pass when unwatchAll is removed from closeSession or bindOne, since indexOf -1 is less than any index
- RT42 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/capture/boundary.test.ts:35 | Still open from round 1 as RT13: a sibling under modules importing the relative path gets past the boundary guard
- RT43 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/capture/dual-capture.test.ts:67 | Still open from round 1 as RT14: no test pins that a simultaneous pair over the gap limit is accepted
- RT44 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:406 | Sequential capture ignores whether the swap back to the front camera worked, so a refused swap makes the next front photo come from the back camera
- RT45 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:222 | Multi-cam setup picks no multi-cam capable activeFormat, as Apple's sample does, so a device may fall back or fail at start; a device check item
- RT46 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:202 | open resolves right after startRunning is called, so a capture straight after open may fail on some devices; cover it in the device check
- RT47 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:195 | CameraInfo lensFacing and cameraSelector on CameraX 1.4.2 are unverified without a compile, already flagged as V12
- RT48 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:174 | iOS capability answers simultaneous whenever multi-cam is supported, but open may fall back to sequential, so capability is an upper bound the docs should state
- RT49 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/capture/dual-capture.ts:55 | Sequential gapMs includes the swap or rebind, so Android may exceed 1500 often; S-1 covers the device half, and the limit must be settable by the server
- RT50 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:143 | necessity: setPreview and the preview option only store a flag nothing reads in this slice; kept to avoid a later contract change
- RT51 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:209 | Android reports blocked only when it cannot ask again, iOS for denied and restricted; worth one device check line
- RT52 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:272 | Android never emits thermal, as DECISIONS 10 and S-1 record, so the AC-4.8 thermal failure surfaces as busy or capture_failed there
- RT53 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/capture/dual-capture.ts:103 | Beyond the plan: discard and a capture timeout were added in review round 2, documented in the file header and DECISIONS
- RT54 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app.config.ts:76 | The permission copy differs from the plan wording and names the pact partner as the only viewer; still marked for David and counsel

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- RT35 can also wedge: a throw in the nested back `shoot` (kt:378), for example a context that is gone, leaves `pending` set. The wrapper's 10 s bound then moves on, but native answers `busy` to every capture until close — `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:328` — Confidence: 60/100 — it needs the React context to be gone in the middle of a capture, which is rare. The F-M1 rework can wrap the nested steps in the same settle-on-throw rule.
- Research placed the JS fallback in `modules/dual-capture/src/fallback.ts`, and the build keeps it in `features/capture/dual-capture.ts` — `apps/mobile/features/capture/dual-capture.ts:71` — Confidence: 60/100 — the research text is a preview, not a plan, and keeping the fallback behind the boundary serves the rule.

## Documented Deviations (not findings)

- The W16b DECISIONS section sits before `## David's decisions` — Rationale: the file's order (changes log §Additional or Deviating Changes).
- The camera usage copy differs from the plan's proposed wording — Rationale: the proposed wording was untrue against SPEC 3.7. The copy stays marked for David and counsel.
- `DEFAULT_MAX_GAP_MS`, `DEFAULT_CAPTURE_TIMEOUT_MS` and `fallbackDualCapture` are exported from `features/capture` — Rationale: the tests, and the caller that reads the server setting.
- The wrapper closes itself on a native `not_open`, and the chain continues after a failed call — Rationale: it follows the native close on background.
- Round 2: an eighth native function, `discard`, which `DualCapture` does not show — Rationale: F-M5. Cleanup stays inside the module and the wrapper.
- Round 2: on a timeout, native close is asked for outside the chain and is not awaited — Rationale: native may be what is stuck. RT40 notes the ordering assumption.
- Round 2: Android `closeSession` posts itself to the main looper — Rationale: observer removal must run on the main thread.
- The boundary guard also scans JS and test files, and the other jest mock forms — Rationale: a mock outside the boundary is a leak too.
- The Swift multi-cam path falls back to sequential when the hardware or pressure cost is over 1.0 — Rationale: this is the SPEC's fallback (S-1 V2). F-m3 asks that the docs say so.
- Android never reports `thermal` — Rationale: CameraX gives no signal for it (DECISIONS item 10).
- STATUS.json was not written — Rationale: the external repository has none, and `writes` names none.

## Outstanding (not findings)

- The module compiles and runs on devices, in both modes and on both platforms — pending David: `docs/spikes/S-1.md` V1 to V13, after his own build (changes log §Manual verification).
- The camera permission copy in da and en — pending David and counsel (`CAMERA_USAGE` in `apps/mobile/app.config.ts`).
- The CameraX version and the native API names against the vendor docs — pending David or a later research step (S-1 V12).
- The camera permission is declared in every build profile (AC-X12). This is David's decision at merge (DECISIONS item 5).

## Validation Re-run (if performed)

- `npm test -w @cotraining/mobile -- features/capture app.config` — pass (5 suites, 265 tests)
- `node scripts/check.mjs` (worktree root, slice staged) — pass, "check: all 18 steps ok (--fast)", first run, no retry
- `git diff --cached --name-only bf2f5fb -- '**/package.json' package-lock.json scripts/spikes` — prints nothing (no new npm dependency, `scripts/spikes/` untouched)
- The research commit equals the review-time HEAD (bf2f5fb), so the citations cannot have drifted.

## Follow-Up Work

### Deferred from scope (planned)

- Upload, downscale, EXIF-free re-encode and deleting used files — Source: plan §Out of Scope (wp4-capture-lib).
- The `CameraPermission` adapter, the preview view, `android.package` — Source: plan §Out of Scope.

### Discovered during review (new)

- S-1 device checks for RT45 (the multi-cam active format), RT46 (a capture straight after open) and RT51 (the permission-state mapping) — Reason: they can only be shown on a device, Severity: NOTE.
- Tighten the boundary matcher for relative imports from inside `modules/` and for the `NativeModules` forms (RT13, RT38) — Reason: guard edge cases, Severity: NOTE.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-dual-capture-module` (it reads this review log as its work list).
