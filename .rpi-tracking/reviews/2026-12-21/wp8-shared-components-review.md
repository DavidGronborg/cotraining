<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: review:wp8-shared-components -->
# Review: wp8-shared-components (W3, shared mobile components, synthetic only)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp8-shared-components-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp8-shared-components-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp8-shared-components-research.md`
**Reviewed at commit:** 4440ada24763377be1ebf872aafde8188deaa174 (HEAD, with the slice staged and uncommitted in worktree C:/dev/af-wt/wp8-shared-components of C:/dev/cotraining)
**Review date:** 2026-12-21 (round 1); round 2 run on 2026-12-22 under the run's date

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 3

Round 2 of the review. Every round-1 work item is fixed, and I checked each fix in the code (see Re-review 2). `node scripts/check.mjs` exits 0 again, with 282 mobile tests. One new gap goes back to rework. The modal guard is AC-4.11's only automated defence against modals, and its presentation list misses two values that expo-router itself treats as modal: `pageSheet` and `containedTransparentModal`. A route that uses either passes the chain. The fix is one regex and two self-check cases. Three minor items should go into the same round. Round 2's iOS announcement fix speaks twice while a `LiveAwareModal` is open, and no test covers that case. The guard does not scan `lib/`. The route-level test runs on jest's default 5 s timeout and was seen to fail once under load.

The repo's rules come from `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md` in the worktree. The verification command came from that `CLAUDE.md`.

## Findings

Every finding reported here has confidence of 80 or more. Lower-confidence observations have their own section below. This is the work list for round 3. Round 1's findings (F-M1 and F-m1 to F-m7, rows RT1 to RT20) are all fixed or closed, and Re-review 2 lists them.

### Critical

None.

### Major

- **F-M1 (RT21):** The modal guard's presentation regex leaves out `pageSheet` and `containedTransparentModal`. Evidence: `apps/mobile/components/modal-guard.test.ts:24`. The regex lists `modal`, `formSheet`, `transparentModal`, `containedModal` and `fullScreenModal`. Confidence: 95/100
  - Why: check #4 (the validation covers only part of what it claims to cover). expo-router's `node_modules/expo-router/build/react-navigation/native-stack/utils/getModalRoutesKeys.js:13` counts both missing values as modal. `pageSheet` in particular is a native iOS sheet presented above the root tree, which is exactly what the guard exists to refuse. DECISIONS W3 item 2 lists the same five values, so the documentation has the same gap.
  - Recommended action: in `/rpi-implement` (rework round), add `pageSheet` and `containedTransparentModal` to `MODAL_PRESENTATION`. Add a self-check case for each in the first `it`, and add both values to DECISIONS W3 item 2.

### Minor

- **F-m1 (RT22):** The guard scans only `app/`, `features/` and `components/` (`apps/mobile/components/modal-guard.test.ts:11`). A `Modal` re-export or import under `lib/` gets past it, but `apps/mobile/AGENTS.md` says only `LiveAwareModal` may import `Modal`. Confidence: 90/100. Add `lib` to `SCANNED`, and `types` if it can hold code. The "scan is not empty" test already shows how to prove a directory is scanned.
- **F-m2 (RT23, RT33, RT34):** Two pills announce while a `LiveAwareModal` is open. Evidence: `apps/mobile/components/LiveAwareModal.tsx:17` mounts a second `CameraLivePill` while the root one stays mounted. Each pill's effect at `apps/mobile/components/CameraLivePill.tsx:37` calls `announceForAccessibility` on iOS. So opening a modal re-announces the current state, and every later state change is announced twice. `LiveAwareModal.test.tsx` has no case for it. Confidence: 90/100 (read in the code; how VoiceOver queues two calls is the device check's). This is a regression from round 2's F-m6 fix. Announce from one place, for example the root pill only or a store subscription, and add a test that opens the modal, changes state and counts the announce calls.
- **F-m3 (RT27):** The route-level AC-4.11 suite renders the real `app/` through `renderRouter` with jest's default 5 s per-test timeout (`apps/mobile/components/CameraLivePill.routes.test.tsx:90`). The test lens saw it fail once in a full jest run (281 of 282). The changes log records the suite taking about 28 s on a cold run. It passed in each of my three full runs (the gate and two jest runs), so the failure is load-dependent. Confidence: 80/100. A suite-level timeout, for example `jest.setTimeout` in that file, keeps a cold transform from failing the gate. The factory has paid for flaky suites before.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 395, pinned always); security dropped (score 0, no critical path)
Findings log: written

Round 2. Rows RT1 to RT20 are round 1's, with only their status changed. No member raised a BLOCK. I fact-checked every second-opinion claim against the code. RT35 is dismissed, as RT15 was in round 1: `useReducedMotion` is plan Step 1.5's deliverable, kept for the AC-8.9 motion work (DECISIONS W3 item 9). RT36 is dismissed because the contrast table already asserts `on-live` on `live` in both themes (`tokens.contrast.test.ts:31`). Several member citations point past the end of their files (`modal-guard.test.ts:139` and `:126`, `CameraLivePill.tsx:107`, `ScreenHeader.tsx:183`, `Cast.tsx:181`). For those, the new rows cite the line where each claim holds. RT13 is marked fixed for the import forms. A presentation set through a variable stays out of the guard's reach, and the file header, AGENTS.md and DECISIONS W3 item 2 now say so. The lead added no rows of its own.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/components/PactBand.tsx:29 | Milestone halo is band-edge on a band ground, 2.24 light and 2.67 dark, under the 3:1 UI floor, and the pair is absent from the contrast table
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/lib/tokens/tokens.contrast.test.ts:57 | At-risk ring row pairs rescue with surface-page but the ring sits on a rescue-soft chip; the real pair passes, the table tests the wrong ground
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/lib/tokens/tokens.contrast.test.ts:52 | Row says text-primary on surface-raised covers header labels but ScreenHeader paints surface-page; only the why text and DECISIONS item 7 mislead
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/components/modal-guard.test.ts:10 | Modal guard matches only a named Modal import; a namespace import, a require or a re-export passes it
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/PactBand.tsx:57 | Rescued repair strokes are ink over band, 9.59 light but 1.32 dark; matters once a theme hook switches to dark
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/CameraLivePill.tsx:65 | Android elevation 1000 also sizes the drop shadow; check the pill shadow in the device test
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/PactBand.tsx:28 | Lost and building bands are near invisible on their grounds; acceptable while the band object stays decorative and words carry the state
- RT8 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/components/CameraLivePill.test.tsx:105 | Reduced-motion test cannot fail because the pill never reads the setting; it repeats the capturing test
- RT9 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/components/modal-guard.test.ts:9 | Modal guard misses namespace imports, require, js or jsx files and third-party sheets; widen it and add self-check cases
- RT10 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/live/live-store.ts:1 | The while-foregrounded part of AC-4.11 has no test by D6 design; the capture slice must cover it
- RT11 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/live/live-store.test.ts:38 | D6 source check matches only single-quoted imports and literal fetch calls
- RT12 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/components/CameraLivePill.routes.test.tsx:36 | Route enumerator counts only ts and tsx files; one route exists today
- RT13 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/components/modal-guard.test.ts:12 | Guard misses a namespace import, RN.Modal, a require, or a presentation set through a variable
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/CameraLivePill.tsx:56 | The fixed accessible name says the camera is live even in the off and ready states; the value carries the state
- RT15 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/components/useReducedMotion.ts:5 | necessity: useReducedMotion and its test have no consumer yet and could be dropped
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/components/CameraLivePill.tsx:46 | Pill reaches insets top plus 48 while the header reserves insets top plus 44, so it overlaps the header row by 4 pt
- RT17 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/components/CameraLivePill.tsx:44 | accessibilityLiveRegion is Android only; on iOS a state change is not announced
- RT18 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/live/live-store.ts:34 | necessity: reset duplicates endLive and is used only by tests
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:190 | Pill paint order above native modals and focus order are handed to the AC-4.11 device test, documented as pending
- RT20 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/components/TabBar.tsx:1 | Tab bar and header are not wired into expo-router Tabs; later screen slices wire them, per DECISIONS item 1
- RT21 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | apps/mobile/components/modal-guard.test.ts:24 | Modal presentation regex omits pageSheet and containedTransparentModal, both modal to expo-router, so a route using either passes the AC-4.11 guard
- RT22 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/components/modal-guard.test.ts:11 | Guard scans only app, features and components; a Modal import or re-export under lib escapes it
- RT23 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/components/CameraLivePill.tsx:37 | With a LiveAwareModal open two pills are mounted; on iOS each announces, so the state is spoken twice, and the modal pill re-announces on mount
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/ScreenHeader.tsx:31 | Header reserves the pill clearance even when no session is live, about 48 pt of empty space under the status bar; intended per DECISIONS W3 item 1
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app/_layout.tsx:16 | The pill sits absolute top-left over every route; a screen without ScreenHeader, such as the existing home screen, is covered there while live
- RT26 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/Cast.tsx:26 | Partner avatar label already holds the name and the Text beside it repeats it, so a screen reader may read the name twice
- RT27 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/components/CameraLivePill.routes.test.tsx:90 | Route-level suite failed once in a full jest run and passed on rerun; it renders the real app dir on the default 5 s per-test timeout
- RT28 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/components/nav.test.tsx:45 | Header clearance test uses the constants the pill and header share, so a pill taller than its minimum under large text is left to the device check
- RT29 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/components/PactBand.test.tsx:53 | Halo colour test checks the light theme only; the dark value is unexercised until a theme hook switches themes
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/LiveAwareModal.tsx:15 | Pill above the modal content depends on native Modal and safe-area context on device; jest cannot show it, the AC-4.11 device test decides
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/app/_layout.tsx:16 | The pill relies on the safe-area provider expo-router supplies at its root; the routes test covers it, a device check should confirm the insets
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/tokens/tokens.contrast.test.ts:21 | The on-band row's why text now also names the milestone halo; a text change only, the thresholds are unchanged
- RT33 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/LiveAwareModal.tsx:17 | A second pill mounts inside the modal while the root one stays, so on iOS each state change is announced twice; announce from one place
- RT34 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/LiveAwareModal.test.tsx:1 | Modal test does not count announcements or labelled pills per state change, so a duplicate announcement regression passes
- RT35 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/components/useReducedMotion.ts:5 | necessity: no component calls useReducedMotion yet; drop it from this slice or wire it in
- RT36 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/components/CameraLivePill.tsx:21 | Pill is fixed to the light theme; its live and on-live pair would need its contrast asserted for dark when dark mode lands
- RT37 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/modal-guard.test.ts:5 | Guard is source text only and says so; a presentation set through a variable or a third-party sheet is left to the device test
- RT38 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:16 | Pill is last in the root layout, so it paints above the stack but is not first in reading order; DECISIONS item 11 hands this to the device test
- RT39 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/components/modal-guard.test.ts:5 | Guard cannot see a presentation set through a variable or a third-party sheet library; documented, the device test decides

## Re-review 2

### Re-review 2 status

⚠️ Needs Rework

### Round-1 work list, verified in the code

- F-M1 (RT1): fixed. The milestone `edge` is now `on-band` (`apps/mobile/components/PactBand.tsx`, the `look` table). Its pair, `on-band` on `band`, is a `text` row in both themes (`tokens.contrast.test.ts:21`), and the row's `why` now names the halo. A PactBand test pins the halo colour. DECISIONS W3 item 7 is corrected.
- F-m1 (RT4, RT9, RT13): fixed. The guard catches a named import beside a default, a re-export, `X.Modal` and `X['Modal']` through a namespace or default import, and a `require` in a file that names `Modal`. It scans js and jsx files, and every bypass form has a self-check case (`modal-guard.test.ts:62-81`).
- F-m2 (RT2): fixed, with the `rescue` on `rescue-soft` row.
- F-m3 (RT3): fixed. The misleading row is gone, and the header's pair is already in the table.
- F-m4 (RT8): fixed. The test that could not fail is removed.
- F-m5 (RT16): fixed. `PILL_CLEARANCE` = `PILL_OFFSET` + `PILL_RESERVE` (`metrics.ts:18`). The pill's top is `insets.top + PILL_OFFSET`, and the header pads `insets.top + PILL_CLEARANCE` (`ScreenHeader.tsx:31`). A nav test asserts the clearance.
- F-m6 (RT17): fixed for a single pill, with `announceForAccessibility` on iOS (`CameraLivePill.tsx:37-40`). The changes log records a negative control. With two pills mounted the fix announces twice, which is new finding F-m2 (RT23, RT33, RT34).
- F-m7 (RT18): fixed. `reset` is removed, and `endLive` restores the initial state (`live-store.ts:32`).

### Round 2 findings

These are RT21 to RT39 above. F-M1 (RT21) and the minor findings F-m1 to F-m3 go to round 3. The NOTE rows are confirmed observations, either handed to the device check or recorded as accepted design.

## Failure analysis

- Round 1 cause: a colour pair under its contrast floor (the milestone halo), which the contrast table did not cover. Seven minor items went with it.
- Round 2 cause: the modal guard's list of modal presentations is incomplete. A smaller regression also came from round 2's own fix for the iOS announcement.
- Are they the same? No. They are different defects in different files. They share a pattern, though: in both rounds the slice's own guard (the contrast table, the modal guard) covered less than it claimed. Round 3 should check each list it writes against its source of truth, here expo-router's `getModalRoutesKeys`, and not write it from memory.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- On Android, a polite live region in the window behind an open `Modal` may still be announced, so two regions may both fire. Evidence: `apps/mobile/components/CameraLivePill.tsx:55`. Confidence: 60/100. Whether TalkBack reads a background window's live region depends on the platform, and the F-m2 fix (one announcer) would settle it anyway.

## Documented Deviations (not findings)

- Phases 2-5 ran one after another, not in parallel, because the implementer has no Agent tool. The phases' files are disjoint. (Changes log, item 1.)
- `LiveAwareModal` has no `SafeAreaProvider` of its own. The pill reads the root context. (Changes log, item 2.)
- `CameraLivePill` and `PactBand` do not read `useReducedMotion`, because no animation ships. (Changes log, item 3; DECISIONS item 9.)
- One step was added: `useReducedMotion.test.ts`. (Changes log, item 4.)
- Extra UI pairs, `DIMMED`/`ROUND` in metrics, `LensMark struck`, and the RNTL 14 query workarounds. (Changes log, items 5-9.)
- The research proposed extending `lib/theme.ts`. The plan instead reads `themes.light` from `lib/tokens` directly (plan Out of Scope; DECISIONS item 3). The implementation follows the plan.
- Round 2 removed the `text-primary` on `surface-raised` row rather than re-pointing it, because no component draws that pair. (Changes log, Rework 2, F-m3.)

## Outstanding (not findings)

- On iOS and Android, check that the pill paints above a native modal, a form sheet and a Stack modal, and comes back after the app returns to the foreground. Pending human verification on the AC-4.11 device test.
- Check that the pill is first in screen-reader focus order, and that VoiceOver speaks each state change once. Pending human verification with VoiceOver and TalkBack.
- Have a native reader check the Danish copy in the camera, pact, cast and nav groups. Pending human verification.
- Compare the components against `delivery/cotraining/prototypes/`. Pending human verification.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (worktree, slice staged): pass, exit 0, "check: all 14 steps ok (--fast)"; mobile lint, typecheck and contracts ok; mobile jest 19 suites, 282 passed.
- `npm test -w @cotraining/mobile`, run twice in full: 282 passed both times. `components/CameraLivePill.routes` alone: 5 passed in 5.9 s.
- expo-router's modal set: `node_modules/expo-router/build/react-navigation/native-stack/utils/getModalRoutesKeys.js:13` lists `modal`, `transparentModal`, `containedModal`, `containedTransparentModal`, `fullScreenModal`, `formSheet` and `pageSheet`. The guard has five of these seven.
- The negative control for the route test was not re-run. The changes log records it for round 2: 2 failed, then the file was restored from the index and 5 passed. The only change to the route test in round 2 is its teardown.
- Research fidelity: HEAD is still the research commit (4440ada), so no citation has moved.

## Follow-Up Work

### Deferred from scope (planned)

- Wiring the tab bar into expo-router Tabs — Source: plan Out of Scope; research Alternative C
- Animations (the pill pulse, the band glow, the halo motion) and the `useReducedMotion` consumers — Source: plan Out of Scope (AC-8.9)
- `useTheme()` and dark switching. RT5 (ink on band in dark) and RT29 (dark halo) depend on it — Source: plan Out of Scope
- The AC-4.11 device test — Source: research Potential Next Research

### Discovered during review (new)

- The capture slice must test the "while foregrounded" behaviour once it feeds the store — Reason: RT10, Severity: Note
- The home screen has no ScreenHeader, so the pill covers its top-left corner while live. The W4 screens should adopt `ScreenHeader` — Reason: RT25, Severity: Note

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp8-shared-components` (it reads this review log as its work list).
