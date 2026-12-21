<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: review:dom-moment-draw -->
# Review: dom-moment-draw (the pure AC-4.6 moment draw)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-moment-draw-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/dom-moment-draw-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/dom-moment-draw-research.md`
**Reviewed at commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4 (external repo C:/dev/cotraining, worktree C:/dev/af-wt/dom-moment-draw, branch run/dom-moment-draw, uncommitted tree after rework 2)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Round 2. The rework closed every round 1 finding: F-M1 and F-m1 to F-m4 are fixed, and so is note RT4. The lead verified each fix on the current tree rather than taking the changes log's word for it. `node scripts/check.mjs` passes again (all 14 steps, pytest 151 passed). Four in-memory mutants each make the test file fail: the offset-zero mutant (RT1), the cap-short mutant (RT7), removing the UTC normalisation (RT2), and the task's gap-short control. The placement is now Floyd's subset draw followed by the shift. The lead checked it by hand: it is a bijection onto valid placements, so the uniformity claim in the docstring and in W2 decision 4 is now true (RT3, RT9). Two minor items remain. Neither blocks the slice: one is a test-strength suggestion, and the other is deferred because it needs `settings.py`, which this slice may not edit.

Commands came from the worktree's CLAUDE.md ("Commands"). This repository has its own CLAUDE.md, so the platform's commands were not used.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None open. F-M1 (RT1, no test proved placement random) is fixed: see `## Re-review 2`.

### Minor

- **F-m5 (RT17):** The count draw is checked for coverage only, not for frequency — `services/api/tests/domain/test_moment_draw.py:72` — Confidence: 80/100
  - Why: zero-context reviewer, round 2. The 10 000-draw test asserts that every count from min to max occurs. It never bounds how often each count occurs, so a skewed count draw would still pass. Placement has frequency bounds (lines 93-95 and 121), but the count does not.
  - Recommended action: add a frequency bound on the count among the draws that fit max, in the same form as the placement tests. A follow-up, not a reason to rework this slice.
- **F-m6 (RT18, deferred: contract-change):** Settings invariants are checked at every draw instead of when Settings is built — `services/api/cotraining/domain/moment_draw.py:74` — Confidence: 80/100
  - Why: zero-context reviewer. A misconfigured deployment surfaces as a ValueError at the first session Start, not at boot. The check needs to live in `cotraining.settings`, and the task forbids editing `settings.py` in this slice.
  - Recommended action: a later slice that owns `settings.py` validates the snap invariants when Settings is constructed. The guard in `draw_moments` can stay as defence in depth.

### Resolved in round 2

- F-M1 (RT1, RT6): fixed. `test_single_moment_spreads_over_every_second_of_its_slack` and `test_two_moments_reach_both_margins_and_are_uniform_over_placements` (`test_moment_draw.py:82`, `:98`) fail under the offset-zero mutant. The lead re-ran the mutant.
- F-m1 (RT2): fixed. `moment_draw.py:71` normalises to UTC, and `test_non_utc_start_keeps_the_rules_in_absolute_time` (`:141`) fails when the normalisation is removed. The lead re-ran this mutant too.
- F-m2 (RT3, RT9): fixed by making the claim true. `moment_draw.py:95-101` draws the subset with Floyd's algorithm, `top` from slack to slack+count-1. The two-moment test tells this apart from round 1's construction, according to the changes log's control. The lead checked the construction by hand.
- F-m3 (RT7): fixed. Both placement tests assert that the end margin is reached. The cap-short mutant fails them, and the lead re-ran it.
- F-m4 (RT8): fixed. The changes log records six negative controls with equal sha256 before and after (changes log lines 75-81). The lead independently re-ran four of them, in memory, with no file edited.
- RT4: fixed. `services/api/AGENTS.md:5` now states the current state.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

No member raised a BLOCK in round 2. The lead fact-checked every round 2 claim, and each one holds. Second opinion A: `git grep snap_window` over services and scripts finds nothing except `snap_window_seconds`, the scan allowlist has no `snap_window` entry, and the snap settings exist at `settings.py:69-73`. Second opinion B: neither `window_end` nor `in_window` has a caller outside the test file. Fidelity: its requirement rows hold. The lead read the test file it had not read in full, and the 10 000-draw test is at line 62. Fidelity cited `DECISIONS.md:98` for the 15-minute point, which actually sits at line 100 (W2 decision 3), so RT24 carries the corrected line. The zero-context reviewer cited the settings checks at line 72, but they start at line 74, and RT18 uses 74. RT19 duplicates RT5. RT20, RT25 and RT27 all describe the window-function zone behaviour that is already listed as follow-up work. Round 1 rows keep their reviewer, lens, citation and summary, and only their status changes.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/domain/test_moment_draw.py:62 | No test checks that placement is random; an offset-zero mutant passes all 22 tests (lead reproduced). Assert that placement spreads over its slack range.
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/moment_draw.py:92 | Wall-clock arithmetic in a non-UTC tzinfo can break the margins across a DST fold; the Clock port is UTC, so it is not hit today. Normalise started_at to UTC.
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/moment_draw.py:63 | The docstring claims placement is uniform over valid placements, but sorting independent draws over-weights distinct offsets. Use a draw without replacement or reword it.
- RT4 | NOTE | fixed | - | af-reviewer | zero-context | services/api/AGENTS.md:5 | The overview sentence starts In W0 but now lists the W2 module moment_draw. Reword it to the current state.
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/moment_draw.py:88 | Drawing the count and then clamping it weights short sessions toward the fit value. Documented as W2 decision 2, and the same under the default settings.
- RT6 | NOTE | fixed | - | af-reviewer | zero-context | services/api/tests/domain/test_moment_draw.py:62 | Nothing checks placement spread; the same gap as RT1.
- RT7 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/domain/test_moment_draw.py:46 | The end margin is checked only as an upper bound; a mutant that never reaches the last valid second passes every test (lead reproduced).
- RT8 | SUGGEST | fixed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-21/dom-moment-draw-changes.md:62 | Only the gap rule has a recorded negative control; the margin, count and spread assertions have none.
- RT9 | NOTE | fixed | - | af-reviewer | test | docs/DECISIONS.md:101 | W2 decision 4 claims placement is uniform over valid placements; that is inexact for sorted draws with replacement. Reword it or make it exact.
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:100 | Inclusive bounds make the 15-minute minimum session fit two fixed moments. It is flagged as a SPEC question for David and is not a defect.
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/domain/test_moment_draw.py:158 | The seven window tests moved over unchanged, so the AC-4.7 capture-window behaviour is preserved.
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/moment_draw.py:84 | Inclusive margins and gap give the minimum session two fixed moments; this matches AC-4.6 as written.
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/moment_draw.py:88 | Draw-then-clamp biases small sessions toward the fit value; this is AC-4.6 read literally, documented in W2 decision 2.
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/moment_draw.py:74 | necessity: the settings validation goes beyond AC-4.6 but guards against division by zero and an inverted range; keep it, and the Settings type could own it later.
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:30 | W0 decision 10 still names snap_window; W2 decision 1 settles it, and no code reference to the removed module remains.
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/moment_draw.py:92 | The round trip holds: the offsets, gap shifts and margin stay within the margin bounds at one-second granularity.
- RT17 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/domain/test_moment_draw.py:72 | The count draw is checked for coverage only; a skewed count draw would pass. Add a frequency bound on the count like the placement tests have.
- RT18 | SUGGEST | deferred | contract-change | af-reviewer | zero-context | services/api/cotraining/domain/moment_draw.py:74 | Settings invariants are checked at each draw, so misconfiguration fails at the first Start, not at boot; moving the check into Settings needs settings.py, outside this slice.
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/moment_draw.py:92 | Draw-then-clamp skews the count toward the fit value when min is below fit and fit is below max; same as RT5, documented as W2 decision 2.
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/moment_draw.py:44 | window_end and in_window do not normalise to UTC as draw_moments now does; latent while callers pass UTC, recorded as follow-up in W2 decision 8.
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/moment_draw.py:36 | Cosmetic: the refusal message reads fits 1 moments when one moment fits; the counts-only property holds.
- RT22 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_moment_draw.py:40 | The test fit oracle repeats the module fit formula, so a shared off-by-one would pass; the pinned boundary and refusal tests anchor it independently.
- RT23 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_moment_draw.py:188 | The refusal test asserts fits equals 1, true only for the default margin, gap and session minimum; deriving it from settings would survive a change.
- RT24 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:100 | The 15-minute minimum session fits exactly two fixed moments under inclusive bounds; already a SPEC question for David, same as RT10.
- RT25 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/moment_draw.py:44 | window_end and in_window do not normalise the zone; recorded as follow-up, and AC-4.12 missed-moment counting is out of scope here.
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:98 | snap_window deletion is recorded in DECISIONS and AGENTS.md; no dangling import or scan-allowlist entry for it remains.
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/moment_draw.py:44 | window_end and in_window ignore the UTC normalisation draw_moments applies; already recorded as follow-up, not a defect today.
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/moment_draw.py:44 | necessity: window_end and in_window have no caller in this slice; kept under W0 decision 10 for AC-4.7, and deleting them would also be valid.

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded for reference, not filed as findings. (Below 50 is left out.)

- The refusal test hard-codes `fits == 1` (RT23) — `services/api/tests/domain/test_moment_draw.py:188` — Confidence: 60/100 — it is correct today, and it breaks only if SPEC 6A settings change.

## Documented Deviations (not findings)

- The "every count occurred" assertion pools every session that fits `max`. Rationale: the longest session alone gets too few draws under the wide settings (changes log §Additional or Deviating Changes).
- The `_first_fit` test helper was added. Rationale: the plan named no way to compute the smallest session that fits.
- The refusal test asserts more than planned. Rationale: it makes the secrecy check explicit.
- The W2 section of DECISIONS.md sits before "David's decisions". Rationale: the file's existing layout.
- Rework 2 changed the construction rather than rewording its claim. Rationale: the same number of random calls, and the claim becomes true.
- The spring-forward test uses a synthetic `tzinfo`, not `zoneinfo`. Rationale: this Python has no tzdata, and adding `tzdata` would be a new dependency, which the task forbids.

## Outstanding (not findings)

- W2 decision 3: the 15-minute minimum session draws two fixed instants. This is a SPEC 6A question for David (changes log §Blockers).
- Manual criterion: the negative controls broke the rules and were restored. The changes log records equal sha256 values. The lead's own mutants ran in memory and the tree is unchanged (`git status` shows only the slice's files). David should still confirm it.
- Manual criterion: no message exposes an instant. The lead read `SessionTooShort.__init__` (`moment_draw.py:33-36`): it formats counts only, and every other `raise` uses a fixed string. David should still confirm it.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (worktree root) — pass: "all 14 steps ok (--fast)", pytest 151 passed, mypy clean, scan clean, mobile 79 passed
- In-memory mutant, offset pinned to zero (RT1) — fail as intended: both placement tests
- In-memory mutant, offset capped one second short of the slack (RT7) — fail as intended: both placement tests
- In-memory mutant, UTC normalisation removed (RT2) — fail as intended: the spring-forward test
- In-memory mutant, gap one second short (the task's control) — fail as intended: both 10 000-draw parametrisations, the two-moment test and the three boundary tests
- Each mutant asserted that its patch applied and that the patched function was the one under test. A scratchpad script exec'd the patched function into the module namespace, and no worktree file was edited.
- `git grep snap_window` over services and scripts, `snap_window_seconds` excluded — no output
- Research fidelity: the research commit equals HEAD (50b18a6), so citations have not drifted. File ownership holds: `git status` lists only the six planned files and the tracking files.

## Follow-Up Work

### Deferred from scope (planned)

- Wiring the Start route, the `fire_at` column, the scheduler and mapping `SessionTooShort` to a response — Source: plan §Out of Scope (`wp4-session-start-draw`)
- The AC-4.6 route-enumeration secrecy test and AC-4.12 missed-moment counting — Source: plan §Out of Scope
- Reconciling SPEC 6A `session_min_minutes` with the margin and gap — Source: research §Potential Next Research

### Discovered during review (new)

- `window_end`/`in_window` keep wall-clock arithmetic in a non-UTC zone (RT20, RT25, RT27) — Reason: draw_moments is normalised now, but the window functions are not, Severity: Minor
- A frequency bound on the count draw (RT17) — Reason: coverage alone lets a skewed draw pass, Severity: Minor
- Settings validates the snap invariants when it is built (RT18) — Reason: misconfiguration fails at the first Start instead of at boot, Severity: Minor

## Re-review 2

Round 2 reads the tree after rework 2. Every plan step and every added rework step is marked `[x]` in the changes log's `## Plan step status`, and each one has its file. No change falls outside scope: the same six files as round 1, and `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs` and the scan allowlist are untouched. Every round 1 finding with severity SUGGEST or higher is fixed, and the lead verified each fix by re-running the mutant that had exposed it. No new major or critical finding emerged.

### Re-review 2 status

✅ Complete

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
