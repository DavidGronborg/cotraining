<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: review:wp8-shared-components-r2 -->
# Review: wp8-shared-components round 2 (AC-4.11 guard, one announcer, route-suite timeout)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp8-shared-components-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp8-shared-components-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp8-shared-components-r2-research.md`
**Reviewed at commit:** 98895c4302b1a4c7b58905537637d7ff722f005e plus the staged slice (10 files, uncommitted)
**Review date:** 2026-12-22

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

The four open round-1 items are fixed: RT21, RT22, RT23/RT33/RT34 and RT27. The ten items the task lists as fixed hold at HEAD. `node scripts/check.mjs` exits 0 when this review reruns it (18 steps, mobile 295/295). What is left is five small guard and test-coverage suggestions. None of them blocks the AC-4.11 goal.

Context: this worktree belongs to the external repository `C:/dev/cotraining`. Its rules come from its `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`, and the verification command `node scripts/check.mjs` comes from that `CLAUDE.md`. The rpi skills were read from the platform. No Agent tool was available, so all five checks ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT2, RT6):** the guard's skip set matches a directory name at any depth — `apps/mobile/components/modal-guard.test.ts:48` — Confidence: 90/100
  - Why: `files()` checks `SKIPPED.has(name)` for every directory it walks, so a source folder named `ios`, `android`, `dist` or `.expo` under `lib/`, `features/` or `components/` would go unscanned. Line 3's header says no directory can be forgotten. No such folder exists today: `find` lists none outside `node_modules`.
  - Recommended action: skip those names only at the workspace root (match the root-relative path), and add a self-check.
- **F-m2 (RT3):** nothing enforces the one-caller rule for `announceForAccessibility` — `apps/mobile/AGENTS.md:74` — Confidence: 85/100
  - Why: AGENTS.md says `LiveAnnouncer` is the only caller and is never mounted inside `LiveAwareModal`. The plan checks this with a one-time grep, which this review repeated: only `LiveAnnouncer.tsx` and test files match. No test enforces it the way the modal guard enforces the Modal rule. A second caller elsewhere would get through unless it happened to change a counted call.
  - Recommended action: add a short source-scan test next to the modal guard.
- **F-m3 (RT4):** the presentation regex accepts a different quote on each side — `apps/mobile/components/modal-guard.test.ts:37` — Confidence: 85/100
  - Why: `QUOTE` is a class used twice, not a back-reference. The only effect is that the guard flags more, never less.
  - Recommended action: optional. A back-reference makes the match stricter.
- **F-m4 (RT11):** a quoted key is not caught, and AGENTS.md does not list it as unseen — `apps/mobile/components/modal-guard.test.ts:32` — Confidence: 85/100
  - Why: the regex needs the bare word `presentation` followed by optional space and a colon, so `'presentation': 'pageSheet'` passes the guard. The guard's header (line 9) and AGENTS.md list only a variable and a third-party library as unseen.
  - Recommended action: let the key be quoted, or add the form to the unseen list in the header and AGENTS.md.
- **F-m5 (RT14):** necessity: the iOS announce-once assertions overlap across three suites — `apps/mobile/components/LiveAwareModal.test.tsx:61` — Confidence: 80/100
  - Why: the modal case is the only one with a second pill. The route-level case and the `LiveAnnouncer` unit test assert the same count. This is an option, not a defect: the overlap is cheap, and negative control 3 shows the three tests failing together.
  - Recommended action: keep as is, or trim. Your choice.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 105, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

I checked every member finding against the code. No member raised a BLOCK. I fact-checked each second-opinion claim. The router list in `node_modules/expo-router/build/utils/stackPresentation.js` holds the same seven entries as the guard. The drift reader is at `modal-guard.test.ts:59-65`. The setTimeout is at `CameraLivePill.routes.test.tsx:22`. The quoted-key gap is real, and line 9 and AGENTS.md:75 leave it off the unseen list. All of them hold, so none is dismissed. Some citations are a few lines off: second opinion B's `:19` points at the regex block, but the skip set is at `:15` and is applied at `:48`. The rows keep the members' citations as given. Two members raised the same point in places: RT2 and RT6 are one skip-depth point, and RT7 and RT11 are one quoted-key point. Each member keeps its own row.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/components/modal-guard.test.ts:61 | The drift test reads the router build file by path and regex; a router layout change fails it loudly, which is acceptable.
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/components/modal-guard.test.ts:48 | The skip set is matched against a folder name at any depth, so a source folder named ios or android under components or lib would escape the guard.
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/AGENTS.md:74 | AGENTS.md names LiveAnnouncer the only announce caller and never mounted in LiveAwareModal, but no test enforces either rule; a source-scan test would.
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/components/modal-guard.test.ts:37 | The presentation regex allows a different quote on each side; harmless, since it only widens what the guard flags.
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/LiveAnnouncer.tsx:20 | A locale switch while live speaks the state again on iOS, as the removed pill effect did; with a modal open Android has two polite live regions (DECISIONS 5).
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/components/modal-guard.test.ts:48 | Same skip-depth gap from the test lens: skip only the top-level native project folders and add a self-check.
- RT7 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/components/modal-guard.test.ts:40 | A quoted presentation key with a modal value is not caught; it belongs on the header list of forms left to review.
- RT8 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/components/CameraLivePill.routes.test.tsx:22 | The 60 s file-level timeout closes RT27 and is scoped to this file; warm runs take about 6 s, so it masks no hang elsewhere.
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/modal-guard.test.ts:63 | A router upgrade that moves stackPresentation.js fails the drift test loudly, but the failure message would not name the cause.
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/CameraLivePill.routes.test.tsx:21 | The file-wide timeout applies as intended; the member did not run the suite under load.
- RT11 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/modal-guard.test.ts:32 | A quoted presentation key slips through the regex, and AGENTS.md does not list that form as unseen.
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/modal-guard.test.ts:19 | The skip set matches ios, android, dist or .expo at any depth, while AGENTS.md describes the skip as top-level generated folders.
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/LiveAnnouncer.tsx:21 | The announce effect depends on the words, so a locale switch while live re-announces in the new language; no test pins it either way.
- RT14 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/LiveAwareModal.test.tsx:61 | necessity: the iOS announce-once checks overlap across the modal, route and unit suites; the modal case alone has a second pill.

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. Anything below 50 is left out.

- The route suite's flake under load (RT27) is fixed only by a longer limit, and nobody ran the suite under load — `apps/mobile/components/CameraLivePill.routes.test.tsx:22` — Confidence: 60/100 — the changes log has three warm runs of about 6 s and this review's full chain, which is not proof under contention.

## Documented Deviations (not findings)

- The pill's header comment no longer names `announceForAccessibility`, so the plan's grep check finds it only in `LiveAnnouncer.tsx`. Rationale: Step 2.2 and Step 5.6 (changes log, Additional or Deviating Changes).
- `jest.restoreAllMocks()` is added to two `afterEach` blocks, so `Platform.OS` does not stay `ios` after a test. Rationale: Steps 2.6 and 3.2.
- `ROUTE_TEST_TIMEOUT_MS` sits before the `jest.mock` calls. Rationale: Step 3.1 (Babel hoists the mocks).
- `QUOTE` is a named constant. Rationale: Step 1.1, readability.
- The slice is left staged, not committed. Rationale: Step 5.4. The task's verification runs with the slice staged.

## Outstanding (not findings)

- The AC-4.11 device check on a development build. It covers whether VoiceOver speaks each change once with a `LiveAwareModal` open, and TalkBack's behaviour with two polite live regions. Changes log, Manual verification (pending human).
- The changes log lists "the ten fixed items' evidence lines match HEAD" as pending human. This review checked each one against the code: RT1 at `PactBand.tsx:29` and `tokens.contrast.test.ts:21`, RT4, RT9 and RT13 in the round-1 guard (the namespace, require, re-export and `SOURCE` regexes are all present), and RT8 and RT18 by grep. All hold.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (with the slice staged, from the worktree root): pass, exit 0, `check: all 18 steps ok (--fast)`, mobile `Tests: 295 passed, 295 total`.
- `grep -rln announceForAccessibility apps/mobile` (ts and tsx, outside node_modules): only `components/LiveAnnouncer.tsx` and four test files.
- `node_modules/expo-router/build/utils/stackPresentation.js` lines 11-19: the same seven modal presentations as `MODAL_PRESENTATIONS`.
- Negative controls (a pageSheet route without the pill fails the guard; the old halo pair fails the contrast test): not rerun. The changes log shows them red, then green, with the failing output. The restore left `lib/tokens` unchanged in `git status`.

## Follow-Up Work

### Deferred from scope (planned)

- RT5, RT29, RT36 (dark-theme strokes) wait for `useTheme()`. RT6, RT19, RT30, RT31, RT38 and Android's two live regions wait for the AC-4.11 device check. RT7, RT24, RT25, RT26 belong to the W4 screens' slice. RT37 and RT39 are a presentation set through a variable. Source: plan, Out of Scope, and the changes log, Items left.

### Discovered during review (new)

- Anchor the guard's skip set to the workspace root (F-m1). Reason: a future native-named source folder would escape the guard. Severity: minor.
- A source-scan test for the one-announcer rule (F-m2). Reason: the rule is documented and checked by grep, not by a test. Severity: minor.
- Catch quoted presentation keys, or document the gap (F-m4). Severity: minor.

## Iteration Path

- ✅ Complete → review done. The user may proceed with commit and merge, but first clears the item under "Outstanding": the AC-4.11 device check on a development build. The minor suggestions can go into a later slice or a rework round, as David chooses.
