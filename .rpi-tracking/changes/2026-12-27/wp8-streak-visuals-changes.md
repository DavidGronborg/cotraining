<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: implement:wp8-streak-visuals -->
# Changes: wp8-streak-visuals (streak states with animated transitions and a reduced-motion branch)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp8-streak-visuals-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended wf-wave run; autonomy pause applies to gates, not phases)

Unattended: no Agent tool; every phase ran in this context. Commands come from the repo's `CLAUDE.md` (`npm ci`, `uv sync --project services/api`, `node scripts/check.mjs`), not the platform's.

## Summary

The five `streak_state` values keep their still visuals and gain their movement through one hook, `useStreakMotion` in the new `apps/mobile/components/streak-motion.tsx`: the at-risk ring pulses in a loop, the milestone halo springs in once per entry, and any state change fades the band box in. It uses core `Animated` on the native driver, the `motion`/`easing` tokens and three named scales in `metrics.ts`. Motion starts only when the new `useReduceMotionSetting()` is known and `false`; while it is `null` or `true` no `Animated` builder runs and the still render (same marks, same words) shows. `Band` (rendered by both `StreakChip` and `PactBand`, and so by Today and the pact profile, with no screen edit) wraps its box, ring and halo in `Animated.View` and gives the box a `streak-visual-<state>` testID. `STREAK_STATES` is exported and checked against the `StreakState` union at compile time. Tests: a per-state table (5 states x 2 components x Reduce Motion on/off) and `streak-motion.test.tsx` (spies on `Animated.timing`, `loop`, `spring`). No new strings.

## Changes

### Added

- `apps/mobile/components/streak-motion.tsx` — `useStreakMotion(state)`: ring pulse (at_risk), halo once per entry (milestone), band fade on state change; returns no style and runs no builder while reduced motion is on or unknown
- `apps/mobile/components/streak-motion.test.tsx` — 10 cases: reduced on for every state and every transition (0 builder calls), unknown setting (0 calls), mid-loop flip stops the pulse; reduced off: loop at risk and stop on unmount, halo once per entry, fade on change and nothing on a first mount in building, rescued or lost

### Modified

- `apps/mobile/components/useReducedMotion.ts` — new `useReduceMotionSetting(): boolean | null` (null until read); `useReducedMotion()` = `setting ?? false`, signature unchanged
- `apps/mobile/components/useReducedMotion.test.ts` — two cases: null until the system answers then follows the change event; `useReducedMotion` false while unknown
- `apps/mobile/components/metrics.ts` — `PULSE_SCALE` 1.08, `HALO_START_SCALE` 0.6, `ENTER_OPACITY` 0, each with its source
- `apps/mobile/components/PactBand.tsx` — header comment; `STREAK_STATES` plus a compile-time union check; `Band` calls `useStreakMotion`, renders box, halo and ring as `Animated.View`, box testID `streak-visual-<state>`; every existing testID, label and still style kept
- `apps/mobile/components/PactBand.test.tsx` — `visualOf: Record<StreakState, …>` table and a `describe.each` over both components x Reduce Motion false/true x `STREAK_STATES` (20 cases), plus a list-coverage case; `jest.restoreAllMocks()` in `afterEach`
- `apps/mobile/AGENTS.md` — `components/` row names `streak-motion.tsx` and `useReduceMotionSetting`; one Conventions bullet on the reduced-motion rule
- `docs/DECISIONS.md` — new section `## W7 decisions (slice wp8-streak-visuals, 2026-12-27)` (7 decisions) before `## David's decisions`

### Removed

- none

## Validation

### Phase 1: Install and baseline

- `npm ci` — pass (audit notice only)
- `uv sync --project services/api` — pass
- Characterisation on 58b2d7a before any edit: `npm test -w @cotraining/mobile -- components/PactBand.test.tsx components/useReducedMotion.test.ts` — pass (2 suites, 20 tests)

### Phase 2: The setting and the named values

- `npx jest --ci components/PactBand.test.tsx components/useReducedMotion.test.ts` — pass (22 tests; the 20 landed cases unchanged)
- `npx tsc --noEmit` (apps/mobile) — pass after one fix (see Additional or Deviating Changes)

### Phase 3: The motion layer

- `npx tsc --noEmit` — pass; `npx eslint components --max-warnings 0` — pass

### Phase 4: Tests

- `npx jest --ci components/` — pass (11 suites, 137 tests)
- Negative control (a), a state with no visual: the milestone halo branch disabled (`{false && state === 'milestone' && (`) in `PactBand.tsx` — `PactBand.test.tsx` fails, `Tests: 8 failed, 32 passed, 40 total` (the milestone draws, halo colour and 4 per-state table cases across both components). Restored from a saved copy; sha1 `d0eacf58…` before and after; rerun `Tests: 40 passed, 40 total`.
- Negative control (b), animation with reduced motion on: `const moving = true || setting === false;` in `streak-motion.tsx` — `streak-motion.test.tsx` fails, `Tests: 7 failed, 3 passed, 10 total` (the 5 reduced-on states, the unknown setting, the mid-loop flip). Restored from a saved copy; sha1 `9cad8e86…` before and after; rerun `Tests: 10 passed, 10 total`.

### Phase 5: Docs

- `grep -n "W7 decisions (slice wp8-streak-visuals, 2026-12-27)" docs/DECISIONS.md` — pass (line 501)

### Phase 6: Project-wide validation

- `git -C C:/dev/af-wt/wp8-streak-visuals add -A apps/mobile docs .rpi-tracking` then `node scripts/check.mjs` — pass, exit 0: `check: all 18 steps ok (--fast)` (secret scan, scripts test, infra verify self-test and verify, uv sync, ruff check and format, mypy, pytest, scan, contracts, mobile lint, typecheck and test (748 passed), web lint, typecheck, test and build)
- `git diff --cached --name-only` — only `apps/mobile/components/*`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` and `.rpi-tracking/*`

### Manual verification (pending human)

- The motion reads as specified on a device (ring pulses at risk, halo springs in once at a milestone, a calm fade on a state change, nothing moves with Reduce Motion on) — How to verify: in a development build, temporarily feed mock states to `PactBand` on Today and toggle iOS Settings > Accessibility > Motion > Reduce Motion — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci`, `uv sync --project services/api` |
| Step 1.2 | `[x]` | 20/20 before edits |
| Step 2.1 | `[x]` | `useReducedMotion.ts` |
| Step 2.2 | `[x]` | `useReducedMotion.test.ts` |
| Step 2.3 | `[x]` | `metrics.ts` |
| Step 3.1 | `[x]` | `streak-motion.tsx` |
| Step 3.2 | `[x]` | `PactBand.tsx` `STREAK_STATES` + union check |
| Step 3.3 | `[x]` | `PactBand.tsx` `Band` |
| Step 4.1 | `[x]` | `PactBand.test.tsx` |
| Step 4.2 | `[x]` | `streak-motion.test.tsx` |
| Step 4.3 | `[x]` | negative control (a) failed, then passed after restore |
| Step 4.4 | `[x]` | negative control (b) failed, then passed after restore |
| Step 5.1 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.2 | `[x]` | `docs/DECISIONS.md` |
| Step 6.1 | `[x]` | staged; `node scripts/check.mjs` |
| Step 6.2 | `[x]` | no minor fixes needed beyond the type name |
| Step 6.3 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- The plan named `Animated.WithAnimatedValue<ViewStyle>` in Step 3.1 and I first wrote `WithAnimatedObject`; tsc refused it, and `WithAnimatedValue` (the plan's name, the type RN 0.88 exports) is used.
  - Reason: a one-line type fix. Trace: Step 3.1.
- The fade on a state change sits on the band box (`bandBox`, now an `Animated.View`), which already wraps the band, ring and halo, rather than on an additional wrapper; the at-risk `DIMMED` opacity stays on the inner `pact-band` view, so the two do not collide.
  - Reason: the box is the wrapping view the plan asked for; a second wrapper would add a node and no behaviour. Trace: Step 3.3.
- The halo spring uses `Animated.timing` with the `easing.spring` curve (the plan's wording), not `Animated.spring`; the tests still spy on `spring` so any future use under reduced motion fails.
  - Reason: as planned; noted so a reviewer does not read "spring" as `Animated.spring`. Trace: Step 3.1.
- `PactBand.test.tsx` `afterEach` gains `jest.restoreAllMocks()`, so the per-state cases' `AccessibilityInfo` spy does not leak into the landed cases.
  - Reason: test hygiene for the added spies. Trace: Step 4.1.
- No i18n catalogue change: no new string (plan Open Decision 4).
  - Trace: out-of-band confirmation.

## Blockers

None. The only open item is the manual device check (see Validation, Manual verification), which is pending a human and blocks nothing in this slice.

## Release Summary

10 files: 2 added (`streak-motion.tsx`, `streak-motion.test.tsx`), 8 modified (`useReducedMotion.ts` and its test, `metrics.ts`, `PactBand.tsx` and its test, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`, plus this log). No new dependency, no native change, no screen edit, nothing under `services/`, `packages/`, `infra/` or `apps/web`. No schema change. The motion values (1.08, 0.6, 0, 450 ms, 250 ms) are proposals for David to tune on a device; the manual device check is pending. Nothing to deploy: the change reaches a device with the next development build or JS bundle David makes.
