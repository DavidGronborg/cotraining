<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-dual-capture-module-r2 | agent: review:wp4-dual-capture-module-r2 -->
# Review: wp4-dual-capture-module-r2 (rework round 2 of the production dual-capture module, W16d)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-dual-capture-module-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-r2-changes.md`
**Research:** `.rpi-tracking/research/2027-01-01/wp4-dual-capture-module-r2-research.md`
**Reviewed at commit:** 14750ffe23430cd4425e6e01cbb34ac476509be0 with the slice staged, uncommitted, in C:/dev/af-wt/wp4-dual-capture-module-r2 (repository C:/dev/cotraining, branch run/wp4-dual-capture-module-r2)
**Review date:** 2027-01-01

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 8 (F-m1 to F-m8, from the 10 SUGGEST rows: RT20 joins RT4 and RT18 joins RT17)

Every item of this round's work list is fixed in code and, where the native code cannot run, pinned as text with a negative control: RT31 (with RT35), RT32/RT49, RT41, RT44/RT34 and RT48. Round 1's first-pass fixes are present. The DECISIONS line is written, and the hand merges of `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` read in a sound order. The one unmet line of the task is its verification: `node scripts/check.mjs` exits 1. The cause is main's own line, not this slice's: the secret scan flags `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md:149`, which main committed in ed449a4. It lies outside the slice's bounds, and main 14750ff is red on the same scan. Every other step of check.mjs passes in my re-run. This review files it as a pre-existing item (RT1), not a slice defect, and lists it under Outstanding. **It must be fixed on main before this slice lands.**

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None. Check #4 would raise a Critical for a failing validation. It does not apply here: the failing step is caused by a pre-existing file on main that the slice neither adds nor may edit (confidence 0 as a finding against this change, per Confidence). It is carried as RT1 and under Outstanding.

### Minor

- **F-m1 (RT4, RT20):** two wrapper instances share one native singleton. `createAppDualCapture` and the default `dualCapture` each keep their own serial chain and `opened` flag over the same native module. A caller that builds an instance per render, or uses both instances, loses the one-call-at-a-time rule. Nothing documents that a caller builds one instance and keeps it. — `apps/mobile/features/capture/dual-capture.ts:209`, `:212` — Confidence: 90/100
  - Why: raised by zero-context and second opinion B, and checked against the code (`chain` and `opened` at dual-capture.ts:88-89, inside `createDualCapture`). It was a NOTE in round 1 (RT33). This round's factory makes it reachable. No caller exists yet, so the lead files it as Minor, not Major.
  - Recommended action: state in the wrapper header and in `features/capture/AGENTS.md` that the app builds one instance, once, and never uses `dualCapture` beside it. Or have the factory share one chain per native module.
- **F-m2 (RT6):** DECISIONS item 3 contradicts item 17. Item 3 still says `gapMs` is "the measured time between the two exposures", while item 17, `types.ts` and ADR-0004 say it includes the swap or rebind. — `docs/DECISIONS.md:1271` — Confidence: 95/100
  - Why: the changes log names this deviation and leaves it to review. The plan's grep covered `apps/mobile` and `docs/adr` only.
  - Recommended action: reword item 3's sentence, or mark it superseded by item 17.
- **F-m3 (RT7):** on Android, the stated rule "close at once on resign-active and background" is narrower in code. The Android module closes on `OnActivityEntersBackground` and `OnDestroy` only. A paused but visible activity keeps the camera bound. — `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:94`; rule in `apps/mobile/modules/dual-capture/AGENTS.md` — Confidence: 80/100
  - Recommended action: add an ON_PAUSE close on Android, or narrow the documented rule to background on Android.
- **F-m4 (RT5):** the timeout path relies on native call order, and nothing states it. On the timeout the wrapper calls native `close` without awaiting it and releases the chain, so a re-open can reach native before that close runs. — `apps/mobile/features/capture/dual-capture.ts:121` — Confidence: 80/100
  - Recommended action: add a comment that names the native ordering (the iOS `queue`, the Android main thread), or a test that re-opens while the old capture is still pending. Carried from RT40.
- **F-m5 (RT12):** the RT31 text test does not pin `sessionFault = "busy"` in `restoreFront`, so deleting that line passes every test. — `apps/mobile/features/capture/native-sources.test.ts:210` — Confidence: 95/100
  - Recommended action: add one `toContain('sessionFault = "busy"')` to the helper section.
- **F-m6 (RT13):** the RT44 precheck is located only by index. A `_ = useInput(session, frontInput)` would pass, because the dropped-result regex only matches a call that starts its line. — `apps/mobile/features/capture/native-sources.test.ts:234` — Confidence: 90/100
  - Recommended action: assert the `guard useInput(session, frontInput) else` form.
- **F-m7 (RT14):** no test proves that `createAppDualCapture` binds `nativeDualCapture`. Under jest-expo the native module is null, so `bindNative(null)` would pass the same test. — `apps/mobile/features/capture/dual-capture.test.ts:399` — Confidence: 90/100
  - Recommended action: add a text assertion on dual-capture.ts:209, or an `isolateModules` test with `doMock`.
- **F-m8 (RT17, RT18):** after a failed Android front rebind, the recovery is undocumented in the wrapper. A critical `busy` holds, native `open` resolves early because `openMode` is still set, and the wrapper keeps `opened` true. Only `close` followed by `open` recovers, and only the module's AGENTS.md says so; the wrapper header does not. — `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:126`, `apps/mobile/features/capture/dual-capture.ts:152` — Confidence: 85/100
  - Why: the plan made this a choice (OD-3: leave `open` unchanged until S-1 V14). The documentation gap remains.
  - Recommended action: one header bullet in dual-capture.ts: "on `busy` after a sequential capture, close then open".

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, implementer opus (assumed); the only requirement marked unmet is the check.mjs exit 0, re-verified below as main's pre-existing secret-scan finding)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 382, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Every member claim was checked against its cited line. No BLOCK was raised. No claim failed its fact-check, so no row is dismissed. The lead reclassified three findings. Fidelity's check.mjs REQUEST_CHANGES (RT1) becomes a NOTE: main's line, pre-existing, not this diff. Zero-context's two-instance REQUEST_CHANGES (RT4) becomes a SUGGEST: no caller exists yet, and it was a NOTE in round 1. Test's duplicate of RT1 (RT16) stays a NOTE.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-r2-changes.md:107 | check.mjs exits 1 only on the secret scan over a plan line main committed in ed449a4; main is red too and the slice adds no finding; fix on main before landing
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:323 | The Android restore and fault path is text-checked only; S-1 V14 stays open for a device
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-r2-changes.md:105 | The first full mobile run failed 7 under load and passed on retry 1, noted as the task allows
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:209 | The factory and the default instance each keep their own chain and opened flag over one native module, so two instances break one call at a time
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:118 | On the capture timeout native close is not awaited and the chain moves on; the native ordering this relies on is neither stated nor tested
- RT6 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1271 | DECISIONS item 3 still calls gapMs the time between the two exposures, contradicting item 17, the types and the ADR
- RT7 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:94 | Android closes on background only, while the module rule says close on resign-active and background for both platforms
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:382 | Android sequential gap covers the rebind and may often exceed 1500 ms; S-1 V4 measures it
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:398 | iOS and Android measure the sequential gap from slightly different callbacks, so a recorded gap is not comparable across platforms
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:508 | willResignActive also fires for the permission alert and a pulled banner, so a session opened before asking permission closes
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/capture/dual-capture.ts:40 | checkedPair accepts equal front and back URIs and a simultaneous pair with a nonzero gap; a cheap extra check
- RT12 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/capture/native-sources.test.ts:210 | The RT31 test pins faultCritical in restoreFront but not the busy fault line, so deleting it passes every test
- RT13 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/capture/native-sources.test.ts:234 | The RT44 precheck is located by index only, so a discarded-result form of the same call still passes
- RT14 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/capture/dual-capture.test.ts:399 | Nothing proves createAppDualCapture binds the native module; binding null passes the same test under jest-expo
- RT15 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:534 | iOS fault clearing on interruption end has no text assertion; only the Kotlin clearing is pinned
- RT16 | NOTE | confirmed | - | af-reviewer | test | .rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-r2-changes.md:107 | Same as RT1: check.mjs exits 1 on main's secret-scan finding; every other step passes
- RT17 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:126 | After a critical busy from restoreFront, native open resolves early, so only close then open recovers
- RT18 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/capture/dual-capture.ts:152 | The wrapper keeps opened true after that busy and its header does not name the close then open recovery
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/capture/dual-capture.ts:107 | Only capture is bounded by the timer; a hung native open or close still blocks the chain, outside this round
- RT20 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/capture/dual-capture.ts:212 | Same as RT4: the default instance and a factory instance keep separate state over one native module; document that a caller picks one
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift:316 | After a refused swap back iOS sets no fault, so each capture retries and answers busy until it succeeds or close; labels stay right
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt:318 | A successful pair whose restoreFront fails still resolves and holds a critical busy, intended by RT31; V14 covers it
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/capture/dual-capture.ts:86 | The gap limit is enforced in the wrapper only and native never receives it, by the rules-in-TS design
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/capture/native-sources.test.ts:163 | RT41 fix confirmed: each index is asserted found before it is compared

## Lower-confidence notes (below report threshold)

Confidence 50–79. Recorded here, not filed as findings. (Confidence < 50 is omitted.)

- The Android sequential gap may exceed 1500 ms on many devices, so sequential pairs would fall back to the prompt path — `DualCaptureModule.kt:382` — Confidence: 60/100 — a belief about device timing; S-1 V4 measures it (RT8).

## Documented Deviations (not findings)

- The Step 4.1 section end marker is `SEQ_END` (the front shot's failure callback), not the plan's comment marker, because `strip()` removes comments. — Rationale: same scope; from changes log §Additional or Deviating Changes.
- The RT31 deletion proof runs as a self-check over the real Kotlin text (3 of 3) and once as a source-file negative control. — Rationale: the plan asked for both; from the changes log.
- The RT44 test also pins the `useInput` signature and the OD-1 form. — Rationale: from the changes log.
- The `features/capture/AGENTS.md` device-check range now reads V1 to V14. — Rationale: V14 is new this round.
- DECISIONS item 3's gap phrase was left as it was, per the plan's limit on that item. Filed here as F-m2 (RT6), because the two items now contradict each other.

## Outstanding (not findings)

- **Before landing:** fix main's secret-scan finding at `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md:149`. Then rerun `node scripts/check.mjs` with the slice staged and see exit 0. The changes log offers an allowlist entry in `scripts/secret-scan.mjs`, with a reason (option a), or rewording the line on main (option b). That choice is David's or a main-side slice's, not this slice's (from changes log §Blockers).
- Manual, pending David: S-1 V14 (the Android front rebind after a failed back camera), V2 (iOS labels over ten consecutive sequential captures), V4 (the Android gap including the rebind) and V11 (the native sources compile). No agent compiled or ran the native code.
- The hand-merged `apps/mobile/AGENTS.md` Boundaries (lines 56-58). I read it: the dual-capture bullet comes first, then the shared D6/D12 bullet with the live-client text followed by this slice's camera sentence, then Push. No conflict marker. The wording reads sound. `docs/DECISIONS.md` keeps both sections (wp4-mobile-live-client, then wp4-dual-capture-module), both before `## David's decisions`.

## Validation Re-run (if performed)

- `node scripts/check.mjs --keep-going` (worktree, slice staged) — exit 1. `secret scan FAIL` with 1 finding, at main's `wp4-mobile-live-client-plan.md:149`. Every other step passes: scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (149 s, no XX000 or deadlock, no retry), scan, contracts, mobile lint, mobile typecheck, mobile test, web lint, web typecheck, web test and web build.
- `node scripts/secret-scan.mjs` (worktree) — 1 finding, the same main-committed line. `git log` names ed449a4 as the commit that added that file. The slice's staged paths add no finding.
- `git rev-parse HEAD` — 14750ffe, equal to the research commit, so there is no citation drift. The staged tree is the reviewed tree.

## Follow-Up Work

### Deferred from scope (planned)

- `open` reopening a session that holds a critical fault (OD-3) — Source: plan §Out of Scope; waits for S-1 V14 data.
- RT13/RT42 and RT38 (boundary matcher gaps), RT43 (the simultaneous over-gap test) — Source: plan §Out of Scope.
- Wiring `createAppDualCapture` to the server's `dual_capture_max_gap_ms` in a capture screen — Source: plan §Out of Scope (a later WP4 slice).

### Discovered during review (new)

- The Minor findings F-m1 to F-m8 above are cheap doc and test additions. They fit a short follow-up, or the capture-lib slice that first calls the factory — Severity: Minor.
- Main's secret-scan red (RT1) also blocks the parallel W16c slice's check.mjs. Fix it once on main — Severity: outside this slice.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
