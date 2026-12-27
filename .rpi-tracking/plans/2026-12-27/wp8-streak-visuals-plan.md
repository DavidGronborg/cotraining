<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: plan:wp8-streak-visuals -->
# Implementation Plan: wp8-streak-visuals (streak states with animated transitions and a reduced-motion branch)

**Research:** `.rpi-tracking/research/2026-12-27/wp8-streak-visuals-research.md`
**Date:** 2026-12-27
**Task kind:** new - the motion layer does not exist (PactBand.tsx:1-6, research §Start Gates)
Recurrence verdict: DOWN - streak states shipping without a visual or animating under reduced motion; a per-state table test over an exported state list and an Animated-spy reduced-motion test fail the class mechanically

Unattended run (wf-wave, autonomy pause): nobody could be asked, so each research open decision is resolved below by its recommendation and logged under Open Decisions. No Agent tool was used; the plan was written in this context. The verification command is the repo's own (`CLAUDE.md`: `npm ci`, then `node scripts/check.mjs`), not the platform's.

## Overview

Add a motion layer to the shared streak component (`PactBand` and `StreakChip`) on mock data: every `streak_state` keeps its still visual, gains its specified movement (at-risk ring pulse, milestone halo celebrated once per entry, a transition when the state changes) through core `Animated` and the repo's motion tokens, and renders with no animation and the same information when reduced motion is on.

## Objectives

### User Requirements

- "the streak states (E8-7, AC-8.9) as components on mock data: every streak state the domain's streak_state names, with its visual per the design system" — Source: STAGE-INPUT task
- "the transitions animated, and reduced motion honoured (no animation, same information)" — Source: STAGE-INPUT task
- "used by StreakChip and wherever the pact profile shows the streak" — Source: STAGE-INPUT task
- "Tests per state and for reduced motion. All strings in da and en." — Source: STAGE-INPUT task
- "Keep edits to screens to the one-line use of the new component. Do not edit services/, packages/, infra/ or apps/web." — Source: STAGE-INPUT task (file ownership)
- "negative controls: a streak state with no visual fails its test; an animation that runs with reduced motion on fails its test" — Source: STAGE-INPUT task (verification)

### Derived Objectives

- Five states exactly, `building | at_risk | rescued | lost | milestone`, matching `services/api/cotraining/domain/streak.py:4,29-34` — Derived from: research §Research Questions
- No new dependency (core `Animated`, `useNativeDriver: true`); durations and curves from `lib/tokens` `motion`/`easing`; scale factors as named values in `components/metrics.ts` — Derived from: research §Selected Approach, §Conventions Observed
- No animation starts before the reduce-motion setting is known (the hook's first value is `false` until the promise resolves) — Derived from: research §Evidence (useReducedMotion.ts:1-22), §Open Decisions
- Every existing testID, label and still look stays byte-identical in meaning, so `PactBand.test.tsx`'s landed cases keep passing — Derived from: research §Selected Approach

## Root Cause and Fix

N/A - new work, not a bug: the still visuals exist and the motion layer is added.

## Context

### Files this plan touches

- `apps/mobile/components/useReducedMotion.ts` — modify: add `useReduceMotionSetting(): boolean | null` (null until read); `useReducedMotion()` keeps its signature and returns `setting ?? false`
- `apps/mobile/components/useReducedMotion.test.ts` — modify: add the `null`-until-read case for the new export; existing cases unchanged
- `apps/mobile/components/streak-motion.tsx` — add: `useStreakMotion(state)` returning the Animated styles for band, ring and halo, or none when reduced or unknown
- `apps/mobile/components/streak-motion.test.tsx` — add: per-state motion tests, reduced-motion tests, transition and milestone-once tests
- `apps/mobile/components/PactBand.tsx` — modify: export `STREAK_STATES`; `Band` wraps band, ring and halo in `Animated.View` fed by `useStreakMotion`; a `testID` per state's visual on the band box; header comment updated
- `apps/mobile/components/PactBand.test.tsx` — modify: a table test iterating `STREAK_STATES` (a visual for every state), run with reduced motion off and on
- `apps/mobile/components/metrics.ts` — modify: add `PULSE_SCALE`, `HALO_START_SCALE`, `ENTER_OPACITY` with their source
- `apps/mobile/AGENTS.md` — modify: the `components/` row names `streak-motion.tsx`; one Conventions line on the reduced-motion branch
- `docs/DECISIONS.md` — modify: new section `## W7 decisions (slice wp8-streak-visuals, 2026-12-27)` after the `wp5-manual-checkin-api` W7 section, before `## David's decisions`
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — read-only reference (no new string is planned; if the implementer adds one, it goes in both and the key-set test covers it)
- `apps/mobile/lib/tokens/source.ts`, `apps/mobile/lib/tokens/index.ts` — read-only reference (`motion`, `easing`)
- `apps/mobile/features/pact/PactProfileScreen.tsx:166`, `apps/mobile/features/today/TodayScreen.tsx:83` — read-only reference: they already render `<PactBand …/>`, which gains the motion with no screen edit
- `services/api/cotraining/domain/streak.py` — read-only reference (state names)

### Standards to follow

- `CLAUDE.md` (repo) — install with `npm ci`; verify with `node scripts/check.mjs`; docs ship with code
- `AGENTS.md` (repo root) and `apps/mobile/AGENTS.md` — no raw colour or size in a component (tokens or `metrics.ts`); marks from Views, no icon, emoji or image; component tests beside the component; no camera, push or realtime code
- `docs/DECISIONS.md` W2 `streak_state` and W3 shared-components sections — the five states and precedence; "celebrated once" is the app's to track (docs/DECISIONS.md:184)
- Platform design record (read only): `delivery/cotraining/design/UX-SPEC.md:210,232`, `DESIGN-SYSTEM.md:32`, `SPEC.md:216` (AC-8.9)

### External dependencies

- React Native core `Animated`, `Easing`, `AccessibilityInfo` — already in the app (Expo SDK 58); no new package
- jest-expo ~58.0.17 and @testing-library/react-native — existing test stack

## Adjacent Code

- `apps/mobile/components/CameraLivePill.tsx:6-7` — names a deferred pulse "for the motion work"; it does not change here (camera indicator, out of this slice's component set); the decision section records that it can reuse `useStreakMotion`'s pattern later.
- `apps/mobile/components/useReducedMotion.ts` — the only reader of the setting; changes additively so its current callers and test keep their behaviour.
- `apps/mobile/lib/tokens/tokens.contrast.test.ts:34-51` — contrast pairs for the streak chips; motion changes no colour, so it does not change.
- `apps/mobile/features/pact/PactProfileScreen.tsx:166`, `features/today/TodayScreen.tsx:83` — the two screen uses; unchanged (they render the shared component).

## Simplest Version Considered

The smallest change: inside `Band`, start an `Animated.loop` on the ring and a one-shot on the halo unless `useReducedMotion()` is true, with a test that spies on `Animated`. This plan adds three things to it: (1) a state-change transition, because the task requires "the transitions animated"; (2) a `null`-until-known setting, because otherwise the first frame animates on a device with reduce motion on, which is exactly the failure AC-8.9 forbids; (3) an exported `STREAK_STATES` list with a per-state visual test, because the task's first negative control ("a state with no visual fails its test") needs a test that enumerates the states rather than a hand-written case list.

## Implementation Checklist

### [ ] Phase 1: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 1.1: Install dependencies in the worktree: `npm ci` at `C:/dev/af-wt/wp8-streak-visuals` (and `uv sync --project services/api` for the check's Python steps)
  - Why: repo CLAUDE.md Commands
  - Success: both exit 0
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 1.2: Characterise: run the mobile tests for the streak component before any edit and record the pass count in the changes log
  - Why: CLAUDE.md non-negotiable 2 (characterisation before AI code); research §Selected Approach (existing testIDs and labels stay)
  - Success: `PactBand.test.tsx` and `useReducedMotion.test.ts` pass on 58b2d7a
  - Validation: `npm test -w @cotraining/mobile -- components/PactBand.test.tsx components/useReducedMotion.test.ts`

### [ ] Phase 2: The setting and the named values

<!-- parallelizable: false -->

- [ ] Step 2.1: In `apps/mobile/components/useReducedMotion.ts`, add `export function useReduceMotionSetting(): boolean | null` holding the current body with initial state `null`; redefine `useReducedMotion()` as `useReduceMotionSetting() ?? false` with the same doc comment
  - Why: research §Open Decisions (reduced-motion first frame); derived objective "no animation before the setting is known"
  - Success: `useReducedMotion` callers compile unchanged; the new hook returns `null` on the first render and the resolved value after
  - Validation: `npm test -w @cotraining/mobile -- components/useReducedMotion.test.ts`
- [ ] Step 2.2: In `apps/mobile/components/useReducedMotion.test.ts`, add a case: the mocked `isReduceMotionEnabled` promise unresolved gives `null`; resolved `true` gives `true`; a `reduceMotionChanged` event updates it
  - Why: user requirement (tests for reduced motion)
  - Success: new case passes; old cases untouched
  - Validation: same command as 2.1
- [ ] Step 2.3: In `apps/mobile/components/metrics.ts`, add `PULSE_SCALE = 1.08` (the at-risk ring's peak scale, UX-SPEC 10 "runs a ring"), `HALO_START_SCALE = 0.6` (the milestone halo's start scale before its spring-in, DESIGN-SYSTEM streak states), `ENTER_OPACITY = 0` (the band's opacity at the start of a state transition), each with a one-line source comment
  - Why: apps/mobile/AGENTS.md "no raw size in a component"; research §Implementation impact
  - Success: three named exports, each commented
  - Validation: `npm run typecheck -w @cotraining/mobile` (or the check's mobile typecheck step)

### [ ] Phase 3: The motion layer

<!-- parallelizable: false -->

- [ ] Step 3.1: Create `apps/mobile/components/streak-motion.tsx` exporting `useStreakMotion(state: StreakState): { band?: AnimatedStyle; ring?: AnimatedStyle; halo?: AnimatedStyle }` (types from `react-native` `Animated.WithAnimatedValue<ViewStyle>`), with a file header citing UX-SPEC 10/12, AC-8.9 and E8-7
  - Behaviour: reads `useReduceMotionSetting()`; when it is `true` or `null`, returns `{}` and calls no `Animated` builder (the still branch is today's render). When it is `false`:
    - at_risk: an `Animated.loop(Animated.sequence([timing to PULSE_SCALE, timing to 1]))` on the ring's scale, each leg `motion.slow` with `Easing.bezier(...easing.easeOut)`, `useNativeDriver: true`, started in an effect and stopped on cleanup or when the state leaves at_risk;
    - milestone: on entry into `milestone` (first mount in milestone, or a change into it), one `Animated.timing` of the halo scale from `HALO_START_SCALE` to 1 over `motion.slow` with `Easing.bezier(...easing.spring)`, no loop; it does not replay on a re-render in the same state; entry is tracked with a ref of the previous state;
    - every state: when the `state` value changes after mount, the band's opacity runs from `ENTER_OPACITY` to 1 over `motion.base` with `Easing.bezier(...easing.easeOut)`; no transition on first mount.
  - If the setting flips to `true` while an animation runs, the effect cleanup stops it and the values are reset to their rest value (1).
  - Why: research §Selected Approach and §Implementation impact; user requirement "transitions animated, reduced motion honoured"
  - Success: file compiles; no raw number other than 1 (rest) and the metrics imports; `Animated` the only motion API
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.2: In `apps/mobile/components/PactBand.tsx`, export `export const STREAK_STATES = ['building', 'at_risk', 'rescued', 'lost', 'milestone'] as const satisfies readonly StreakState[]` beside the type, and a type-level check that it covers the union (`StreakState extends (typeof STREAK_STATES)[number] ? true : never` assigned to a const)
  - Why: user requirement "every streak state the domain's streak_state names"; negative control (a)
  - Success: removing a state from the list or adding one to the union without the list fails tsc
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.3: In `PactBand.tsx` `Band`, call `useStreakMotion(state)`; render the halo, ring and band as `Animated.View` with `style={[existing, motion.x]}`; keep every testID (`pact-band`, `pact-ring`, `pact-halo`, `pact-repair`, `pact-strike`) and the `DIMMED` opacity on the band itself (the transition opacity goes on a wrapping `Animated.View` so the two do not fight); add `testID={`streak-visual-${state}`}` to the band box; update the header comment (lines 1-6) to say motion lives in `streak-motion.tsx` and the still render is the reduced-motion branch
  - Why: research §Selected Approach; user requirement "used by StreakChip and wherever the pact profile shows the streak" (both `StreakChip` and `PactBand` render `Band`, and the two screens render `PactBand`)
  - Success: `StreakChip` and `PactBand` both animate through the one `Band`; no screen file changes
  - Validation: `npm test -w @cotraining/mobile -- components/PactBand.test.tsx` (the landed cases still pass)

### [ ] Phase 4: Tests

<!-- parallelizable: false -->

- [ ] Step 4.1: In `apps/mobile/components/PactBand.test.tsx`, add a `describe.each` over `STREAK_STATES` × `[StreakChip, PactBand]` × reduced motion `[false, true]` (mock `AccessibilityInfo.isReduceMotionEnabled`): each renders `streak-visual-<state>`, its expected mark from a `visualOf: Record<StreakState, mark | 'glow'>` table (building: no mark, ground `band-glow`; the others their testID), and the same accessibility label in both reduced settings; the table is `Record<StreakState, …>` so a missing state fails tsc, and the test asserts `Object.keys(visualOf)` equals `STREAK_STATES`
  - Why: user requirement "tests per state"; "same information" (AC-8.9)
  - Success: 5 × 2 × 2 cases pass
  - Validation: `npm test -w @cotraining/mobile -- components/PactBand.test.tsx`
- [ ] Step 4.2: Create `apps/mobile/components/streak-motion.test.tsx` with `jest.spyOn(Animated, 'timing' | 'loop' | 'spring')` and a mocked setting:
  - reduced on: for each of the five states, mount, flush the setting promise, rerender into every other state; assert `timing`, `loop` and `spring` were called 0 times;
  - setting unknown (promise unresolved): mount at_risk and milestone; assert 0 calls;
  - reduced off: at_risk calls `loop` once and stops it on unmount; milestone calls `timing` once on mount, not again on a same-state rerender, and once more after leaving and re-entering milestone; a change building → rescued calls `timing` for the band transition; first mount in building, rescued or lost calls nothing;
  - reduced flipping on mid-loop (emit `reduceMotionChanged` true) stops the loop.
  - Why: user requirement "tests for reduced motion"; research §Implementation impact (b)
  - Success: all cases pass
  - Validation: `npm test -w @cotraining/mobile -- components/streak-motion.test.tsx`
- [ ] Step 4.3: Run negative control (a): make `Band` render nothing for one state (for example remove the `pact-halo` branch, or the `streak-visual-` testID for `lost`); the Phase 4.1 test must fail; restore with `git -C C:/dev/af-wt/wp8-streak-visuals checkout -- apps/mobile/components/PactBand.tsx` only if the file was committed, otherwise undo the exact edit and diff against the saved copy; record the failing output in the changes log
  - Why: STAGE-INPUT verification (negative control: a state with no visual fails its test)
  - Success: the test fails with the control, passes after the restore
  - Validation: `npm test -w @cotraining/mobile -- components/PactBand.test.tsx`
- [ ] Step 4.4: Run negative control (b): in `streak-motion.tsx` drop the reduced check (treat the setting as always `false`); the reduced-on cases of 4.2 must fail; restore and record as in 4.3
  - Why: STAGE-INPUT verification (an animation that runs with reduced motion on fails its test)
  - Success: fails with the control, passes after the restore
  - Validation: `npm test -w @cotraining/mobile -- components/streak-motion.test.tsx`

### [ ] Phase 5: Docs

<!-- parallelizable: false -->

- [ ] Step 5.1: In `apps/mobile/AGENTS.md`, the `components/` row adds `streak-motion.tsx` (the streak motion, read through `useReduceMotionSetting`); add one Conventions bullet: an animation starts only when the reduce-motion setting is known and `false`, and its still branch carries the same information
  - Why: repo CLAUDE.md (docs ship with code); research §Scope
  - Success: row and bullet present
  - Validation: (manual verification)
- [ ] Step 5.2: Append `## W7 decisions (slice wp8-streak-visuals, 2026-12-27)` to `docs/DECISIONS.md` after the `wp5-manual-checkin-api` section and before `## David's decisions`, numbered decisions: core `Animated`, no reanimated; motion values and token sources; milestone celebrated once per entry while mounted (durable memory waits for a served `streak_state`); unknown setting = no motion; `StreakChip` still has no screen caller; no new strings
  - Why: STAGE-INPUT file ownership; research §Open Decisions
  - Success: section present with that exact heading
  - Validation: `grep -n "W7 decisions (slice wp8-streak-visuals, 2026-12-27)" docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Stage the slice and run the project-wide check
  - Commands: `git -C C:/dev/af-wt/wp8-streak-visuals add -A apps/mobile docs .rpi-tracking` (staging only, never a commit), then `node scripts/check.mjs` from the worktree root
- [ ] Step 6.2: Fix minor issues inline (lint, format, obvious type errors)
- [ ] Step 6.3: For anything beyond minor (for example jest-expo's `Animated` mock not allowing the spies, or the check failing on a step this slice does not touch): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The slice passes the repo's one check — Command: `node scripts/check.mjs` (slice staged) exits 0 — Traces to: STAGE-INPUT verification
- Every state has a visual in both components, with reduced motion on and off — Command: `npm test -w @cotraining/mobile -- components/PactBand.test.tsx` — Traces to: user requirement "every streak state … with its visual"
- No `Animated` builder runs with reduced motion on or unknown; the specified ones run with it off — Command: `npm test -w @cotraining/mobile -- components/streak-motion.test.tsx` — Traces to: AC-8.9, user requirement "reduced motion honoured"
- Negative control (a) fails then passes — Command: Step 4.3 — Traces to: STAGE-INPUT negative control
- Negative control (b) fails then passes — Command: Step 4.4 — Traces to: STAGE-INPUT negative control
- Nothing outside ownership changed — Command: `git -C C:/dev/af-wt/wp8-streak-visuals diff --cached --name-only` lists only `apps/mobile/components/*`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` and `.rpi-tracking/*` — Traces to: STAGE-INPUT file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The motion reads as specified on a device (ring pulses at risk, halo springs in once at a milestone, a calm fade on a state change, nothing moves with Reduce Motion on) — How to verify: David, in a development build, temporarily feeds mock states to `PactBand` on Today and toggles iOS Settings → Accessibility → Motion → Reduce Motion — Traces to: E8-7, AC-8.9

## Testing

Characterisation first: Step 1.2 records the landed `PactBand.test.tsx` and `useReducedMotion.test.ts` passing before any edit, and they keep passing unchanged (testIDs and labels are preserved). New suites: the per-state table in `PactBand.test.tsx` (5 states × 2 components × 2 reduced settings) and `streak-motion.test.tsx` (spies on `Animated.timing`, `Animated.loop`, `Animated.spring` for reduced on, unknown and off, transitions, milestone-once and a mid-loop flip). Negative controls: Steps 4.3 and 4.4, each run and restored, with the failing output in the changes log (and the restore checked by a rerun passing, never assumed). All data is synthetic mock props; no network, no camera, push or realtime code.

Why it was not caught: N/A - new work; no earlier test claimed motion or a reduced-motion branch.

## Falsifiable Verification

- Every `streak_state` has a visual in `StreakChip` and `PactBand`. Fails when: the `STREAK_STATES` table test reports a missing `streak-visual-<state>` or mark, or tsc reports a state missing from `visualOf` or `STREAK_STATES`.
- Reduced motion on means no animation. Fails when: `streak-motion.test.tsx` reports `Animated.timing`, `loop` or `spring` called more than 0 times with the setting `true` or unresolved.
- Reduced motion on keeps the same information. Fails when: a state's accessibility label or mark differs between the reduced-on and reduced-off renders.
- Transitions animate with reduced motion off. Fails when: a state change calls no `Animated.timing`, at_risk calls no `Animated.loop`, or milestone's halo timing is called 0 times on entry or twice in one stay.
- The slice stays within ownership and the repo check. Fails when: `node scripts/check.mjs` exits non-zero, or the staged name list contains a path under `services/`, `packages/`, `infra/`, `apps/web` or a screen file.

## Bug Class and Guard

N/A - new work, not a bug fix.

## Risks

- jest-expo mocks or wraps `Animated` so `jest.spyOn` does not see calls — Mitigation: spy on the `Animated` object imported from `react-native` in the test (the same module the component imports); if the spies still see nothing with reduced off, the reduced-off cases fail visibly (they assert calls > 0), so the guard cannot pass vacuously; stop per Step 6.3.
- `Animated.loop` keeps a timer alive and the test leaks — Mitigation: stop the loop in the effect cleanup; tests unmount and use `jest.useFakeTimers()` where a loop runs.
- The transition opacity and the at-risk `DIMMED` opacity collide on one view — Mitigation: the transition opacity sits on a wrapping `Animated.View` (Step 3.3).
- Changing `useReducedMotion` breaks a caller — Mitigation: its signature and behaviour after the read are unchanged; only the new export returns `null`; existing test passes (Step 2.2).
- First mount in `milestone` celebrates on every screen visit — Accepted for now: celebrated once per entry while mounted (Open Decisions 1); the durable store waits for a served streak.

## Open Decisions (resolve before implementing)

- Milestone "celebrated once" memory — Recommended: once per entry into `milestone` while mounted, no storage (assumed in this unattended run: the API serves no `streak_state` yet, docs/DECISIONS.md:416, 471). Impact if deferred: a remount in milestone replays the halo spring once; a later slice persists it per pact.
- Reduced-motion first frame — Recommended: a new `useReduceMotionSetting()` returning `null` until read, and no motion while `null` (assumed). Impact if deferred: one frame of motion on a Reduce Motion device.
- `StreakChip` screen caller — Recommended: none in this slice (assumed; adding one exceeds the one-line screen bound). Impact if deferred: the chip's motion is proven by tests only until a chat-header or Today slice uses it.
- New strings — Recommended: none (assumed; motion adds no words and the still branch carries the same label). Impact if deferred: none; any string an implementer adds goes in both `da.ts` and `en.ts`.

## Out of Scope

- Server-served `streak_state` on the pact response and week view — Reason: `services/` is outside ownership; research §Potential Next Research.
- Durable once-per-milestone store across launches — Reason: needs a served streak; Open Decisions 1.
- Streak screen 18 (`/streak`) — Reason: a screen, beyond the one-line bound.
- `CameraLivePill` pulse — Reason: the camera indicator is not a streak component; its pulse is a later motion slice.
- `react-native-reanimated` — Reason: a native dependency and a rebuild David would run (research Alternative A).
- A `useTheme()` dark-theme switch — Reason: W2 decision 7, separate slice.
- Any git commit, push, remote, cloud or eas command — Reason: D6 bounds; the main session owns commits.
