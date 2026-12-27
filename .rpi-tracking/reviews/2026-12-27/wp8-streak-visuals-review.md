<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: review:wp8-streak-visuals -->
# Review: wp8-streak-visuals (streak states with animated transitions and a reduced-motion branch)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp8-streak-visuals-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp8-streak-visuals-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp8-streak-visuals-research.md`
**Reviewed at commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6 (slice staged, uncommitted; worktree C:/dev/af-wt/wp8-streak-visuals of C:/dev/cotraining)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The repository is the external CoTraining repo. Its rules come from its own `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`, and the verification command is `node scripts/check.mjs`. The rpi skills and `SKILLS.lock.json` were read in the platform checkout. rpi-conventions v1.1.13 | 67c025802547 and rpi-review v1.0.8 | 1e94c1dec59a both match the lock.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- none

### Major

- none

### Minor

- **F-m1 (RT1):** In the motion tests, every faked composite animation shares one `stop` mock. The mid-loop and unmount assertions would therefore pass if any animation stopped, not only the pulse loop. Evidence: `apps/mobile/components/streak-motion.test.tsx:23` (asserted at lines 74 and 87). Confidence: 85/100.
  - Why: this came from check 4 and the test lens. In today's code only the pulse can be running in those two tests, so the assertions hold. A later change that adds a second animation to `at_risk` would weaken them without anyone noticing.
  - Recommended action: in a later touch, give `Animated.loop` its own `stop` mock. This does not block the slice.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); fidelity ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 100.5, pinned always) picked; security dropped (no critical path)
Findings log: written

The zero-context reviewer's citations at `streak-motion.test.tsx:197`, `streak-motion.tsx:359` and `:362` and `PactBand.tsx:133` point past the end of those files. In the rows below, each one is re-cited to the line that holds the code it describes. Second opinion A's summary says the `useReducedMotion` default is kept "for CameraLivePill". `CameraLivePill.tsx:7` only names the hook in a comment, and no non-test code calls `useReducedMotion` (grep over apps/mobile). The claim is wrong, and it changes nothing (see RT16). Second opinion B said its read of the rpi-review SKILL.md failed. Its claims were fact-checked like the others.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/components/streak-motion.test.tsx:23 | One shared stop mock serves every faked animation, so the mid-loop and unmount stop assertions do not pin the pulse loop itself
- RT2 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/components/streak-motion.test.tsx:23 | Same as RT1 from the test lens; a separate stop mock for loop would pin the claim
- RT3 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/components/streak-motion.tsx:61 | StrictMode double effects would lose the halo spring; apps/mobile mounts no StrictMode, so the path is not reached today
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/useReducedMotion.ts:14 | Pre-existing: isReduceMotionEnabled has no catch; a rejection leaves the setting null, which is the safe no-motion direction
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/streak-motion.tsx:64 | The halo spring is a timing on the spring bezier, as the changes log documents; the local name spring may mislead a reader
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/streak-motion.tsx:82 | The fade sets the band box opacity to 0 on each state change after mount; the chip words stay readable, only the decorative band blinks
- RT7 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/components/streak-motion.test.tsx:57 | The unknown-setting test makes no state change while the setting is null, so the fade effect alone is not exercised there
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:511 | StreakChip has no screen caller; its motion is reached through the shared Band, documented in W7 decision 7
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/components/streak-motion.tsx:60 | A milestone entry while the setting is unknown waits, then celebrates once the setting reads false, as intended
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/streak-motion.tsx:80 | The fade effect records the previous state while the setting is unknown, so a change before the answer gets no fade; harmless
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/PactBand.tsx:22 | STREAK_STATES is kept by hand in step with the Python streak enum; no cross-language check exists
- RT12 | SUGGEST | deferred | access-blocked | af-crosscheck | second-opinion-b | apps/mobile/components/streak-motion.tsx:82 | The fade starts in a passive effect, so a state change may paint one frame at full opacity first; only a device run can show it
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/streak-motion.tsx:55 | A remount in milestone celebrates again; documented in W7 decision 3 as a known limit until a served streak exists
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:511 | The pact profile shows the streak through PactBand, which shares Band, so the ask is met without a StreakChip caller
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/PactBand.test.tsx:111 | The no-visual control rests on the STREAK_STATES and visualOf table; the changes log records the control run failing 8 cases
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/components/useReducedMotion.ts:28 | necessity: useReducedMotion now has no non-test caller; the wrapper keeps a landed export and could go later

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: listed for the record and not filed as findings. Anything below 50 is left out.

- A state change may show one frame at full opacity before the fade (RT12). Evidence: `apps/mobile/components/streak-motion.tsx:82`. Confidence: 60/100. Whether a passive effect runs before the frame paints depends on how the update was scheduled, and only a device can show it. The pending manual device check covers this.
- The halo spring would be lost under StrictMode (RT3). Evidence: `apps/mobile/components/streak-motion.tsx:61`. Confidence: 50/100. It would matter only if a StrictMode wrapper is added later. Setting `celebrated` after `start`, or resetting it in the cleanup, would make the effect idempotent.

## Documented Deviations (not findings)

- The halo uses `Animated.timing` on the `easing.spring` curve, not `Animated.spring`. Rationale: the plan's wording. The tests still spy on `spring` (changes log, Additional or Deviating Changes).
- The fade sits on the existing band box rather than on an added wrapper. `DIMMED` stays on the inner `pact-band`, so the two opacities do not collide. Rationale: the box already wraps band, ring and halo (changes log).
- `WithAnimatedValue` replaces the first draft's `WithAnimatedObject`, which was a one-line type fix.
- `jest.restoreAllMocks()` was added to the `PactBand.test.tsx` `afterEach` for spy hygiene.
- The `apps/mobile/AGENTS.md` edit is outside the task's named file ownership. Plan Step 5.1 includes it, and the repo's rule is that a package's AGENTS.md ships with its code (CLAUDE.md line 29). This is a documented scope change, not a finding.

## Outstanding (not findings)

- Manual device check, pending human verification: the ring pulses at risk, the halo springs in once at a milestone, a state change fades calmly, and nothing moves with Reduce Motion on. Taken from the changes log's Manual verification section. It also settles RT12.
- The motion values (1.08, 0.6, 0, 450 ms, 250 ms) are proposals for David to tune on a device (W7 decision 2).

## Validation Re-run (if performed)

I re-ran the verification myself in the worktree with the slice staged:

- `node scripts/check.mjs`: pass, exit 0. The output reads `check: all 18 steps ok (--fast)` (75 s). The steps were secret scan, ruff, mypy, pytest, contracts, mobile lint, typecheck and test, and web lint, typecheck, test and build.

I did not re-run the negative controls. The changes log records both, each failing and then passing again after a restore checked by sha1: (a) 8 of 40 failed with the milestone halo branch disabled; (b) 7 of 10 failed with the reduced check bypassed. Their patches are specific and plausible against the code.

Check notes:

- **Check 1, plan coverage:** all 17 plan steps are `[x]` in the log's Plan step status, and each maps to a changed file or a recorded command.
- **Check 2, research fidelity:** HEAD equals the research commit 58b2d7a, so the citations cannot have drifted. I spot-checked `PactBand.tsx` (Band, look, the union), `useReducedMotion.ts`, `CameraLivePill.tsx:6-7` and `lib/tokens` motion and easing (used through `motion.slow` and `motion.base`, `easing.easeOut` and `easing.spring`). The implementation follows the selected approach: core Animated in `streak-motion.tsx`, gated by the setting, with every testID kept.
- **Check 3, conventions:** sizes are named in `metrics.ts` with sources, durations and curves are tokens, marks are Views, no strings were added, and lint passes.
- **Check 4, validation evidence:** covered by the re-run above.
- **Check 5, scope:** nothing under `services/`, `packages/`, `infra/` or `apps/web`, no screen edit, and no dependency added.
- **Bounds (D6):** synthetic data only; no secret, cloud, remote or eas command; no camera, push or realtime code.

## Follow-Up Work

### Deferred from scope (planned)

- A served `streak_state` and durable once-per-milestone memory. Source: plan Out of Scope.
- A screen caller for `StreakChip`, and streak screen 18. Source: plan Out of Scope.
- The `CameraLivePill` pulse. Source: plan Out of Scope.

### Discovered during review (new)

- Separate `stop` mocks per builder in `streak-motion.test.tsx` (RT1). Reason: it pins the stop assertions. Severity: minor.
- A cross-language check keeping `STREAK_STATES` equal to the Python streak enum (RT11). Reason: today only review would catch drift. Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
