<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-dual-capture-module-r2 | agent: implement:wp4-dual-capture-module-r2 -->
# Changes: wp4-dual-capture-module-r2 (rework round 2 of the production dual-capture module, W16d)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-dual-capture-module-r2-plan.md`
**Research:** `.rpi-tracking/research/2027-01-01/wp4-dual-capture-module-r2-research.md`
**Work list (read-only):** `.rpi-tracking/reviews/2027-01-01/wp4-dual-capture-module-review-carried.md` (round 1's open findings)
**Implementation date:** 2027-01-01
**Cadence:** run-to-handoff (unattended, `/wf-wave` run wf-wave-wp4-dual-capture-module-r2; nobody was present, so no pause)
**Worktree:** `C:/dev/af-wt/wp4-dual-capture-module-r2`, branch `run/wp4-dual-capture-module-r2`, base main 14750ff. Nothing committed; the slice is staged.

## Summary

This round fixes round 1's open review findings in `apps/mobile/modules/dual-capture/` and `apps/mobile/features/capture/`. RT31 and RT35 (Android): one `restoreFront` helper rebinds the front camera, or sets a critical `busy` fault, on every sequential exit after the back bind. A synchronous throw of the nested back shot is now caught and settled. RT32 and RT49: a `bindNative` binder and an exported `createAppDualCapture(options)` now carry the server's `dual_capture_max_gap_ms` (and `captureTimeoutMs`) to the real module, and the docs say that sequential `gapMs` includes the swap or rebind. RT44 and RT34 (iOS): a named-target `useInput` replaces the unnamed toggle `swapInputs`. No call drops its result any more, and a front precheck before the first shot refuses `busy` after a refused swap back, so labels can never invert. RT41: the F-M4 and F-M1 order assertions now check that each index is found. RT48: capability is documented as an upper bound, with `pair.mode` authoritative. Round 1's first-pass fixes were confirmed present and tested. This round adds a text assertion that every Android sequential failure exit deletes the front file. Round 2 is recorded as DECISIONS item 17, and S-1 gains device check V14. Lint, typecheck, mobile tests and 17 of 18 `check.mjs` steps pass. The secret-scan step fails on a line that main committed in ed449a4 (`wp4-mobile-live-client-plan.md:149`). It fails the same way on main 14750ff, and it lies outside this slice's bounds (see Blockers).

## Changes

### Added

- `.rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-r2-changes.md` — this log.

### Modified

- `apps/mobile/modules/dual-capture/android/src/main/java/expo/modules/dualcapture/DualCaptureModule.kt`:
  - new `restoreFront(p, o, front, id)`: returns when `!alive(id)`, otherwise `bindOne(... DEFAULT_FRONT_CAMERA ...)`, and on a throw `sessionFault = "busy"`, `faultCritical = true`;
  - it is called on the back-bind catch, the back-shot `{ e ->`, a new catch around the nested `shoot(back, ...)` (RT35) and the success path, which replaces the inline rebind;
  - the header comment covers RT31 and the gap scope (RT49).
- `apps/mobile/modules/dual-capture/ios/DualCaptureModule.swift`:
  - `swapInputs` and its `@discardableResult` are replaced by `useInput(_ session:, _ target:) -> Bool`, which swaps to a named input;
  - `captureInTurn` runs a front precheck before the first `shoot(output)`, a guarded swap to back, and `if !self.useInput(session, self.frontInput) { /* RT44 comment */ }` after the second shot (OD-1: the pair just taken is kept);
  - the header comment covers RT44, RT49 and RT48.
- `apps/mobile/modules/dual-capture/src/types.ts` — `CaptureCapability` is documented as an upper bound with `pair.mode` authoritative (RT48). The `CapturePair.gapMs` comment no longer says "between the two exposures": it says the first saved photo to the second, including the swap or rebind (RT49, RT36).
- `apps/mobile/features/capture/dual-capture.ts` — `bindNative(native)` and `export const createAppDualCapture = bindNative(nativeDualCapture)`. The header bullet names the factory and the gap scope.
- `apps/mobile/features/capture/index.ts` — exports `createAppDualCapture`. `bindNative` is not exported (research Alternative C).
- `apps/mobile/features/capture/dual-capture.test.ts` — imports `createAppDualCapture` and `bindNative`, and adds `describe('createAppDualCapture and bindNative (review round 3, RT32)')` with 3 tests:
  - `maxGapMs` passes through, and 1500 is the default;
  - `captureTimeoutMs` passes through, under fake timers;
  - the real factory is the fallback under jest-expo.
- `apps/mobile/features/capture/native-sources.test.ts`:
  - RT41: every index in the F-M4 test is asserted `> -1` before it is compared, and `waiters.removeAll()` in the F-M1 test likewise;
  - the Swift guard test now ends its section at `private func useInput(` and guards `self.useInput(`;
  - new RT31/RT35 test: the helper's shape, no inline front rebind in `capture()`, at least 3 failure exits after the back bind, each running `discardFile(f)` and `restoreFront(` before its `job.settle(`, and the success path restoring after the closed exit;
  - new RT44 test: no `swapInputs` and no `@discardableResult`, no `useInput(` call on its own line, the front precheck before the first shot;
  - new `failureExits` and `exitsMissing` matchers with 4 self-checks, one of which removes each failure-exit `restoreFront` call from the real Kotlin text and expects it flagged (3 of 3).
- `apps/mobile/features/capture/AGENTS.md` — the `dual-capture.ts` table row (`captureTimeoutMs`, `bindNative`, `createAppDualCapture`). The `maxGapMs` rule now names `createAppDualCapture({ maxGapMs })`. A new rule says capability is an upper bound, `pair.mode` is authoritative and sequential `gapMs` includes the swap or rebind. The S-1 range is now V1 to V14.
- `apps/mobile/modules/dual-capture/AGENTS.md` — two new rules: the Android `restoreFront` and the iOS `useInput` with the front precheck, and capability as an upper bound with the gap scope.
- `apps/mobile/AGENTS.md` — only the `features/capture/` layout row changed: it now says to build the instance with `createAppDualCapture({ maxGapMs })`, that capability is an upper bound and that `pair.mode` is authoritative. The rest of the hand merge was checked and not changed (Validation, Phase 5).
- `docs/adr/0004-dual-capture-module.md` — the `gapMs` sentence is replaced, with capability as an upper bound and `mode` authoritative. One review-round-3 sentence covers the factory, the Android restore and the iOS named swap.
- `docs/spikes/S-1.md`:
  - V2 expects that `gapMs` includes the swap and that `front` is always the selfie camera over ten consecutive captures (RT44);
  - V4 expects that `gapMs` includes the rebind;
  - new row V14 (RT31) and a VERIFY bullet for V14.
- `docs/DECISIONS.md`, slice section `## W16b decisions (slice wp4-dual-capture-module, 2027-01-01)` — item 3 now names `createAppDualCapture({ maxGapMs })` (item 17). The new one-line item 17 records rework round 2, just before `## David's decisions`. The `wp4-mobile-live-client` section was not touched.

### Removed

- None. `swapInputs` is replaced, not removed without a replacement.

## Validation

### Phase 0: Setup and characterisation

- `npm ci` (worktree root) — pass. `git status --porcelain package-lock.json apps/mobile/package.json` printed nothing.
- `npm --prefix apps/mobile test -- features/capture` on the staged round-1 tree before any edit — pass: 3 suites, **107/107** (characterisation count).

### Phase 1: Android (RT31, RT35)

- Pinned by the Phase 4 text test. No native build (task bounds).

### Phase 2: Factory (RT32/RT49)

- `npx jest --ci features/capture/dual-capture.test.ts` — pass, 59/59.
- Negative control: `bindNative` was edited to pass `{}` in place of `options`. Result: **2 failed** (the `maxGapMs` and `captureTimeoutMs` pass-through tests), 57 passed. It was reverted by editing the line back, and the revert was confirmed by grep.
- `npm --prefix apps/mobile run typecheck` — pass.

### Phase 3: iOS (RT44/RT34)

- Pinned by the Phase 4 text test. No native build.

### Phase 4: Text assertions (RT31, RT41, RT44)

- `npx jest --ci features/capture/native-sources.test.ts` — pass, **36/36**.
- Negative controls, each run against the real source file, then reverted by editing it back through one script (apply, then revert, with an exact-anchor check). Afterwards the diff stat of both native files was unchanged, and the suite passed 36/36 again:
  - RT41: `unwatchAll()` removed from Kotlin `closeSession` → **1 failed** (the F-M4 test). Before this round that assertion compared -1 with an index and passed.
  - RT31: `restoreFront(p, o, front, id)` removed from the back-bind catch → **2 failed** (the RT31 test and the matcher self-check, which then counts 2 of 3).
  - RT44: the front precheck removed from `captureInTurn` → **1 failed** (the RT44 test).

### Phase 5: Documentation

- `grep -rn "between the two exposures" apps/mobile docs/adr` — no output (pass).
- `grep -c '<<<<<<<\|>>>>>>>' apps/mobile/AGENTS.md docs/DECISIONS.md` — 0 and 0 (pass).
- `grep -n "^17\. \*\*Rework round 2" docs/DECISIONS.md` — line 1285, directly before `## David's decisions` (pass).
- `grep -n V14 docs/spikes/S-1.md` — the check row (line 31) and the VERIFY bullet (line 40) (pass).
- `createAppDualCapture` appears in `apps/mobile/features/capture/AGENTS.md` and `docs/DECISIONS.md` (pass).
- Hand-merge check of `apps/mobile/AGENTS.md`, Boundaries:
  - the order is sound: the dual-capture bullet first, the shared D6/D12 bullet second (it keeps W16b live-client's `lib/live/` text, the socket rule in `features/live/` and `features/live/source-guard.test.ts`, then this slice's camera-declaration sentence), Push third;
  - the wording reads fine; both slices' "W16b" tags stand, and the slice names tell them apart;
  - no conflict marker;
  - `docs/DECISIONS.md` keeps both sections: `wp4-mobile-live-client` at line 1249, `wp4-dual-capture-module` at 1265, both before `## David's decisions`.

### Phase 6: Project-wide validation (slice staged: `git add apps/mobile docs .rpi-tracking`, no commit)

- `npm --prefix apps/mobile run lint` — pass (zero warnings).
- `npm --prefix apps/mobile run typecheck` — pass.
- `npm --prefix apps/mobile test` — the first run reported 7 failed and 2268 passed (run under parallel load). **Retry 1:** 2275/2275 pass. The first run's failures were not in `features/capture`, whose 3 suites passed alone just before. I took it as the task's "jest timeout under load".
- Bounds: `git diff --cached --name-only HEAD` lists no path under `scripts/spikes/`, `apps/mobile/features/live/`, `services/` or `infra/`, no `package.json`/`package-lock.json` change and no migration (the grep found nothing).
- `node scripts/check.mjs` — **exit 1**: `secret scan FAIL`, with one finding, `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md:149 generic-assignment`. The line quotes the live channel's synthetic first auth frame and is not a credential. The file is main's (commit ed449a4, wp4-mobile-live-client), not this slice's. `node scripts/secret-scan.mjs` run read-only in `C:/dev/cotraining` at 14750ff reports the same single finding, so main is red on it too. The staged diff of this slice adds no finding. See Blockers.
- `node scripts/check.mjs --keep-going` — every other step passes: scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (191 s; no XX000 or deadlock, no retry needed), scan, contracts, mobile lint, mobile typecheck, mobile test, web lint, web typecheck, web test, web build. 1 step failed, the secret scan above.

### Manual verification (pending human)

- Android front rebind after a failed back camera — How to verify: S-1 V14 on a device without a concurrent pair — Status: **pending human verification**
- iOS labels stay correct over consecutive sequential captures — How to verify: S-1 V2 (ten captures, `front` always the selfie camera) — Status: **pending human verification**
- The native sources compile — How to verify: S-1 V11 (David's first EAS/Gradle build; no agent builds native) — Status: **pending human verification**
- The hand-merged `apps/mobile/AGENTS.md` Boundaries bullets read well — How to verify: the reviewer reads lines 56-62 — Status: **pending human verification** (the implementer's check above found the order and wording sound)

## Rework 2

Work list: the carried review's open findings (`.rpi-tracking/reviews/2027-01-01/wp4-dual-capture-module-review-carried.md`).

| Finding | Files changed | Note |
|---|---|---|
| RT31 (Major) | `DualCaptureModule.kt`, `native-sources.test.ts`, `docs/spikes/S-1.md`, `modules/dual-capture/AGENTS.md`, `docs/DECISIONS.md`, ADR-0004 | `restoreFront` on every sequential exit after the back bind; critical `busy` when the rebind fails too; text test with 3 exits and self-checks; VERIFY V14 |
| RT35 (folded into RT31) | `DualCaptureModule.kt`, `native-sources.test.ts` | the nested back `shoot` is wrapped: discard, restore, settle |
| RT32/RT49 (Major) | `dual-capture.ts`, `index.ts`, `dual-capture.test.ts`, `types.ts`, both AGENTS.md files, `apps/mobile/AGENTS.md`, ADR-0004, `S-1.md`, `DECISIONS.md`, native headers | `bindNative` and `createAppDualCapture`; 3 tests plus a negative control; gap-scope wording everywhere the gap is described |
| RT36 (passing) | `types.ts`, ADR-0004 | the "between the two exposures" wording is gone |
| RT41 (Minor) | `native-sources.test.ts` | every compared index is asserted found; negative control recorded |
| RT44/RT34 (Minor) | `DualCaptureModule.swift`, `native-sources.test.ts`, `S-1.md` V2 | `useInput` named swap, no dropped result, front precheck; text test and negative control |
| RT48 (Minor) | `types.ts`, both AGENTS.md files, `apps/mobile/AGENTS.md`, ADR-0004, Swift header | capability is an upper bound; `pair.mode` is authoritative |
| First-pass fixes (confirm) | `native-sources.test.ts` | all present (research RQ6 table). Android background-close rebind: `alive(id)` plus the F-C1 text test; iOS `closeSession` settles waiters: F-M1 test, now with a found-check; serial-chain bound: the `dual-capture.test.ts` F-M2 tests; `sessionFault` clearing: the F-M3 test; observers removed: the F-M4 test, with RT41 closing its hole; orphaned cache photos: the wrapper tests plus the discard-confinement test, and this round adds the `discardFile(f)` needle on every Android sequential failure exit |

No path that was dirty at the start was restored, reverted or deleted. No stray path was found.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`; lockfile unchanged |
| Step 0.2 | `[x]` | characterisation 107/107 |
| Step 1.1 | `[x]` | `restoreFront` after `alive(` |
| Step 1.2 | `[x]` | 4 call sites; no inline front rebind in `capture()` |
| Step 1.3 | `[x]` | Kotlin header |
| Step 2.1 | `[x]` | `bindNative`, `createAppDualCapture`, header bullet |
| Step 2.2 | `[x]` | `index.ts` exports the factory only |
| Step 2.3 | `[x]` | 3 tests; negative control 2 failed, reverted |
| Step 3.1 | `[x]` | `useInput` replaces `swapInputs` |
| Step 3.2 | `[x]` | precheck, guarded swap to back, used swap-back result (OD-1) |
| Step 3.3 | `[x]` | Swift header |
| Step 4.1 | `[x]` | RT31/RT35 test plus `failureExits`/`exitsMissing` with self-checks; end marker deviates (see below) |
| Step 4.2 | `[x]` | Swift guard test retargeted; RT44 test |
| Step 4.3 | `[x]` | RT41 found-checks; negative control 1 failed, reverted |
| Step 5.1 | `[x]` | `types.ts` |
| Step 5.2 | `[x]` | `features/capture/AGENTS.md` |
| Step 5.3 | `[x]` | `modules/dual-capture/AGENTS.md` |
| Step 5.4 | `[x]` | one row in `apps/mobile/AGENTS.md`; merge check recorded |
| Step 5.5 | `[x]` | ADR-0004 |
| Step 5.6 | `[x]` | S-1 V2, V4, V14, VERIFY |
| Step 5.7 | `[x]` | DECISIONS item 3 and item 17 |
| Step 6.1 | `[?]` | all but the secret scan pass; the secret scan fails on main's file (see Blockers) |
| Step 6.2 | `[x]` | bounds hold |
| Step 6.3 | `[x]` | nothing minor to fix |
| Step 6.4 | `[x]` | the check.mjs failure is documented and handed to Review and David |

## Additional or Deviating Changes

- The Step 4.1 sequential-section end marker: the plan gave `'// A synchronous throw'`. The test's `strip()` removes comments from `KOTLIN`, so that marker can never be found. The section instead ends at the front shot's own failure callback, `}, { e -> job.settle(Result.failure(e)) })`, held in the constant `SEQ_END`. It excludes the outer catch just as the plan intended. The comment on the RT35 catch starts `// RT35: a synchronous throw`, so no comment text depends on it.
  - Reason: the plan's marker does not survive `strip()`; this is a small adjustment with the same scope.
  - Trace: Step 4.1.
- Step 4.1's "delete any one `restoreFront(` call" criterion is a self-check over the real Kotlin text. It removes each failure-exit call in turn, expects each to be flagged (3 of 3), and was also run once as a negative control on the source file itself. The success-path call is pinned separately by the RT31 test.
  - Reason: the plan asked for both a string self-check and a deletion proof; this does both.
  - Trace: Step 4.1.
- The RT44 test also asserts the `useInput` signature, `self.useInput(session, self.backInput)` and `if !self.useInput(session, self.frontInput)` in `captureInTurn`.
  - Reason: it pins OD-1's form as well as the precheck.
  - Trace: Step 4.2.
- `features/capture/AGENTS.md`'s device-check range now reads V1 to V14 (was V1 to V13), and S-1's VERIFY list gained a V14 bullet.
  - Reason: V14 is new this round, and the file named the range.
  - Trace: Step 5.2, Step 5.6.
- `docs/DECISIONS.md` item 3 still carries round 1's phrase "the measured time between the two exposures". The plan limited item 3's edit to naming the factory, and item 17 records the corrected gap scope.
  - Reason: this follows the plan (items 1-16 unchanged except item 3's name). The reviewer may want the phrase aligned.
  - Trace: Step 5.7.
- RT43 (NOTE, out of scope): not added.

## Blockers

- `node scripts/check.mjs` exits 1 on `secret scan` with one finding: `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md:149 generic-assignment`, the synthetic first auth frame of the live channel, quoted in a plan that main committed in ed449a4 (wp4-mobile-live-client). Main 14750ff fails the same scan. This slice cannot fix it within its bounds: the task limits edits to `apps/mobile` and `docs`, which excludes an allowlist entry in `scripts/secret-scan.mjs`, and `.rpi-tracking/plans/**` is a forbidden path.
  - Options:
    - (a) David or a main-side fix adds one allowlist entry with a reason in `scripts/secret-scan.mjs`, as the W15e entry at line 96 does for the push-sender plan;
    - (b) a main-side edit rewords that plan line so it matches no rule;
    - (c) the reviewer accepts the slice on `check.mjs --keep-going`, where every other step passes, with the fix as a separate main commit before landing.
  - Recommended: (a), on main before this slice lands, then rerun `node scripts/check.mjs` with the slice staged.

## Release Summary

Round 2 touches 14 files, all inside `apps/mobile` and `docs`, plus this log:

- native: `DualCaptureModule.kt`, `DualCaptureModule.swift`, `src/types.ts`;
- wrapper: `dual-capture.ts`, `index.ts`;
- tests: `dual-capture.test.ts`, `native-sources.test.ts`;
- docs: three AGENTS.md files, ADR-0004, S-1, DECISIONS.

There is no new dependency, no migration, no native build and no deploy. The app surface adds `createAppDualCapture(options)` from `@/features/capture`. A later capture screen should build its instance with the server's `dual_capture_max_gap_ms` rather than use `dualCapture`. Device behaviour stays VERIFY for David: S-1 V14 (new; the Android recovery after a failed back camera), V2 (iOS labels over consecutive captures, and the gap including the swap), V4 and V11. Before landing, main needs the secret-scan allowlist fix for the wp4-mobile-live-client plan line (Blockers); this slice's own staged diff adds no finding.
