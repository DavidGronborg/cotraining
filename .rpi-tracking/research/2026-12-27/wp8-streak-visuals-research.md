<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: research:wp8-streak-visuals -->
# Research: wp8-streak-visuals (streak states with animated transitions and a reduced-motion branch)

**Commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6
**Branch:** run/wp8-streak-visuals
**Repo:** cotraining (worktree C:/dev/af-wt/wp8-streak-visuals)
**Date:** 2026-12-27

W7c slice of the CoTraining BUILD (decision cotraining-D6, synthetic only). E8-7 and AC-8.9 ask for a visual per `streak_state`, animated transitions, a once-only milestone celebration and a reduced-motion version. The five states already have still visuals in `PactBand.tsx`; what is missing is motion, the reduced-motion branch that reads the setting, per-state and reduced-motion tests, and the milestone "celebrated once" mechanism.

## Scope and Success Criteria

- Scope in: `apps/mobile/components` (PactBand/StreakChip motion, a motion hook or helper, tests), da/en strings if any new, a `W7 decisions (slice wp8-streak-visuals, 2026-12-27)` section in `docs/DECISIONS.md`, and the `apps/mobile/AGENTS.md` components row. Out: `services/`, `packages/`, `infra/`, `apps/web`; screens beyond the existing one-line `PactBand` use; any server wiring of `streak_state` (the API serves none yet, docs/DECISIONS.md:416, 471).
- Assumptions: (1) no `react-native-reanimated` is in the app (a grep for `Animated|reanimated|useReducedMotion` over apps/mobile finds only `CameraLivePill.tsx` comments and the hook itself), so core `Animated` with `useNativeDriver: true` is used and no dependency is added; (2) "wherever the pact profile shows the streak" is satisfied by `PactBand` on the profile (`PactProfileScreen.tsx:166`) and Today (`TodayScreen.tsx:83`), which already render the shared component, so no screen edit is needed; (3) the milestone is celebrated once per entry into `milestone` by the component; durable once-per-milestone memory across launches waits for a served streak (the app tracks it, docs/DECISIONS.md:184), recorded as an open decision.
- Success criteria for this research:
  - the planner can begin without re-investigating the component, tokens, i18n or the reduced-motion hook;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-streak-visuals --repo C:/dev/af-wt/wp8-streak-visuals --term StreakVisual --term wp8-streak-visuals --term streak-visuals` exit 0, 0 hits across commits, pickaxe, branches, files and 8 worktrees.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; the motion layer does not exist (PactBand.tsx:1-6 says "No animation ships here ... the motion work adds the movement").
- Premise: N/A - new work; the facts it builds on are cited under Evidence.

## Research Questions

- Which states exist and where is each drawn? Five: `building | at_risk | rescued | lost | milestone` (`services/api/cotraining/domain/streak.py:4,29-34`; `PactBand.tsx:16`), each with a testID mark (`PactBand.tsx:43-68`).
- What motion is specified? At risk runs a ring with hours left; milestone is a solid chip with halo, celebrated once; every animation has a reduced-motion branch carrying the same information (UX-SPEC.md:210; DESIGN-SYSTEM.md:32; SPEC.md:216 for AC-8.9).
- What motion tokens and hook exist? `motion` durations `micro 125, base 250, slow 450` and `easing` curves in `lib/tokens/source.ts:253-268`, re-exported at `lib/tokens/index.ts:30`; `useReducedMotion()` at `components/useReducedMotion.ts:6-22`, tested in `useReducedMotion.test.ts`.
- How are strings handled? `pact.state.*`, `pact.weeks_*`, `pact.hoursLeft_*` exist in da and en (`lib/i18n/en.ts:29-39`); a test compares key sets (apps/mobile/AGENTS.md Conventions). Motion adds no visible words, so no new string is required; any added (for example a screen-reader announcement on reaching a milestone) goes in both catalogues.

## Selected Approach

Add a small motion layer to `components/PactBand.tsx` with core `Animated`, gated by `useReducedMotion()`, in a new `components/streak-motion.tsx`; keep every existing testID and label unchanged.

**Rationale:** the still visuals and their tests already carry the "same information" requirement (PactBand.test.tsx:30-60, label and mark per state), so the reduced-motion branch is exactly today's render and motion is purely additive. Core `Animated` needs no dependency, and `useReducedMotion` is the repo's own gate (useReducedMotion.ts:1 says an animation's still branch reads it).

**Pattern reference:** `components/useReducedMotion.ts:6-22` (the gate), `lib/tokens/source.ts:253-268` (durations and easing), `PactBand.tsx:43-68` (state marks), `CameraLivePill.tsx:6-7` (names the same deferred pulse for the motion work).

**Implementation impact (preview, not a plan):**

- `apps/mobile/components/streak-motion.tsx` (new): `useStreakMotion(state)` returning Animated values, or null when reduced. At-risk ring pulse loop (`motion.slow`, `easing.easeOut`) only when not reduced; state transition cross-fade and band scale (`motion.base`) when the `state` prop changes (previous state in a ref; none on first mount except the milestone entry); milestone halo scale-in once per entry into `milestone` (`easing.spring` through `Easing.bezier`), no loop. Timings from `motion`, curves from `easing`, scale factors as named values in `metrics.ts` with their source (no raw numbers).
- `PactBand.tsx`: `Band` wraps ring, halo and band in `Animated.View`; testIDs `pact-ring`, `pact-halo`, `pact-band`, `pact-repair`, `pact-strike` and all labels stay.
- `PactBand.test.tsx` and a new `streak-motion.test.tsx`: each of the five states rendered with reduced motion off and on, same label and marks both ways; negative controls: (a) a state with no visual fails its test (the table test iterates every `StreakState`; removing a `look` entry fails tsc and the test); (b) with reduced motion on, spies on `Animated.timing`, `Animated.loop` and `Animated.spring` must not be called, and the control flips the mock to off and the same assertion must fail.
- da/en catalogues only if a string is added; `apps/mobile/AGENTS.md` components row; `docs/DECISIONS.md` W7 section.

## Evidence

### Codebase

- `apps/mobile/components/PactBand.tsx:1-6` - header: "No animation ships here ... the milestone halo and the glow are still, which is also their reduced-motion branch (AC-8.9); the motion work adds the movement".
- `PactBand.tsx:16-22` - `StreakState` union and `StreakProps` (at_risk requires `hoursLeft`; type-tested at PactBand.test.tsx:88-93).
- `PactBand.tsx:24-31` - `look` record keyed by `StreakState` (a missing state is a type error).
- `PactBand.tsx:43-68` - `Band` draws ring (at risk), halo (milestone), repair (rescued), strike (lost); `StreakChip` (71-86) and `PactBand` (89-104) both use it.
- `apps/mobile/components/PactBand.test.tsx:30-60` - per-state label and mark table for both components in da; 62-86 halo colour, dimmed band, plural, English "Nobody's fault".
- `apps/mobile/features/pact/PactProfileScreen.tsx:166` and `features/today/TodayScreen.tsx:83` - both render `<PactBand state="building" weeks={0} />` as a placeholder; no served streak (docs/DECISIONS.md:416, 471). `StreakChip` has no screen caller yet.
- `apps/mobile/components/useReducedMotion.ts:1-22` - reads `AccessibilityInfo.isReduceMotionEnabled` and `reduceMotionChanged`; the initial value is `false` until the promise resolves, so a first frame could animate unless the animation starts from an effect after the read.
- `apps/mobile/lib/tokens/source.ts:253-268` - `motion` and `easing`; comment: "The reduced-motion branch (1 ms) is the consumer's."
- `apps/mobile/components/metrics.ts:20-24` - `DIMMED` and `ROUND` are the named non-scale values; new factors go here.
- `services/api/cotraining/domain/streak.py:4-34,76-93` - states and precedence `lost > milestone > at_risk > rescued > building`; docs/DECISIONS.md:184 says the single celebration of AC-8.9 is "the app's to track".
- `apps/mobile/lib/tokens/tokens.contrast.test.ts:34-51` - contrast pairs for the at-risk, alive and lost chips; motion adds no pair.
- `apps/mobile/AGENTS.md` Boundaries - no camera, push or realtime code; plain `Animated` is none of these.

### External

- None used. React Native `Animated` is core; its behaviour under jest-expo is proven by the plan's tests, not by a doc claim.

### Conventions Observed

- Components read tokens only, no raw colour or size (apps/mobile/AGENTS.md Conventions; PactBand.tsx:9-11).
- Marks drawn from Views, no icon library, emoji or image; a test asserts no `Image` (PactBand.test.tsx:46-47).
- Colour is never the only signal; each state has a shape (UX-SPEC.md:232).
- Every screen string in da and en with a key-set comparison test.
- Component tests sit beside the component.

## Alternatives Evaluated

### Alternative A: react-native-reanimated

- Summary: worklets for the ring and halo.
- Pros: smoother, layout transitions.
- Cons: a new native dependency in an SDK 58 development build (babel plugin, a native rebuild David would run); none installed today.
- Rejected because: three small effects do not justify a dependency and a rebuild; core `Animated` suffices.

### Alternative B: five separate per-state components

- Summary: split `PactBand` into one component per state.
- Pros: isolation per state.
- Cons: breaks the single `StreakProps` union, duplicates `look`, risks the landed tests.
- Rejected because: PactBand.tsx:16-31 is already the per-state table, and the slice keeps screen edits to one line.

### Alternative C: wire the hook only, leave visuals still

- Summary: no movement.
- Rejected because: E8-7 and AC-8.9 require animated transitions and a celebrated milestone.

## Open Decisions for the User

- Milestone "celebrated once" memory - (a) once per entry into `milestone` while mounted, no storage (assumed, recommended now: the API serves no streak); (b) persist the celebrated milestone per pact and count once the server serves `streak_state` (a later slice).
- Reduced-motion first frame - the hook starts at `false`; assumed the motion layer starts animations from an effect after the setting is read. Alternative: let `useReducedMotion` return `null` while unknown (the file is in `components/`, within ownership).
- `StreakChip` has no screen caller; assumed it stays so (adding it to Today or the chat header is beyond the one-line screen bound).

## Potential Next Research

- Server-served `streak_state` on the pact response and week view - Reason: both screens show the W5 placeholder. Reference: docs/DECISIONS.md:416, 471, 495.
- Durable once-per-milestone celebration store - Reason: AC-8.9 "celebrated once" across launches. Reference: docs/DECISIONS.md:184.
- Streak screen 18 (`/streak`) - Reason: UX-SPEC.md:107,153 list it; not in this slice.
