<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: review:dom-time-rules -->
# Review: dom-time-rules (pure time rules for planning)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-time-rules-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/dom-time-rules-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/dom-time-rules-research.md`
**Reviewed at commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4 (working tree: DECISIONS.md modified, six new files under services/api; round 2 after rework)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Repository: worktree `C:/dev/af-wt/dom-time-rules` of the external repository `C:/dev/cotraining`, reviewed against its own `CLAUDE.md` and `services/api/AGENTS.md`. Round 2: the rework closed both round-1 majors (F-M1, F-M2) and the minor (F-m1); the lead verified each fix in the code and re-ran the chain (`node scripts/check.mjs` exit 0). What remains is the `tzdata` dependency, deferred to the integrator as `contract-change` (W2 decision 1), and notes.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None open. Round-1 F-M1 (RT2) and F-M2 (RT7) are fixed; see Re-review 2.

### Minor

None open. Round-1 F-m1 (RT8) is fixed; see Re-review 2.

## Re-review 2

Work list: round-1 findings F-M1 (RT2), F-M2 (RT7), F-m1 (RT8), against the changes log's `## Rework 2`.

- **F-M1 (RT2) fixed.** `services/api/cotraining/domain/planning_rules.py:190` now takes the new start only when approval is strictly before `min(original, proposed)`. `test_resolve_reschedule_to_an_earlier_start_needs_approval_before_it` (`tests/domain/test_planning_rules.py:311`) covers 1 s before, at, after the new start and just before the original; with the old bound (`< original`) its third assertion would return the earlier start, so it can fail. DECISIONS W2 item 6 amended to match.
- **F-M2 (RT7) fixed.** `test_reschedule_into_a_future_week_has_a_lower_bound` (`tests/domain/test_planning_rules.py:257`) puts the slot in the following week and a new start 1 s before that week's local Monday 00:00 (after `now`, asserted), expecting `NEW_OUTSIDE_WEEK`, and the Monday 00:00 boundary itself `ALLOWED`. Without `week_start(original, tz) <=` at `planning_rules.py:177` the first assertion reads `ALLOWED`, so the lower bound is pinned.
- **F-m1 (RT8) fixed.** `test_rule_zone_local_to_utc_agrees_with_zoneinfo_on_transition_days` (`tests/domain/test_zones.py:75`) finds the transition days from `ZoneInfo`, asserts seven days for the two DST zones (six transitions plus the plain day), and compares local-to-UTC for fold 0 and 1 every quarter hour. It skips without tz data like its sibling; the lead ran it under the machine's Python 3.13.14 with tz data: pass, no skip.

### Re-review 2 status

✅ Complete

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran in round 1; in round 2 its member received an empty lensFiles list and reviewed nothing, so the lead covered the test lens itself (below); security dropped (no critical path)
Findings log: written

Fact-check notes: RT1, RT9, RT10 and RT16 are one fact (no tz database in the uv environment), reproduced here: `zoneinfo.TZPATH` is empty and `ZoneInfo('Europe/Copenhagen')` raises `ZoneInfoNotFoundError`. The fix needs `pyproject.toml` and `uv.lock`, which the task forbids this slice, so they are deferred as `contract-change` to the integrator (DECISIONS W2 item 1). RT6's claim was checked: the three domain test files under the machine's Python 3.13.14 (which has tz data) pass with no skip, so the cross-check does hold; the chain still does not run it. RT15 is dismissed: a reordered Weekday enum would not break silently, because `_require_monday` and the dated lock tests fail at once. RT17 is dismissed: the alternative imports a private helper from `snap_window.py`, which another slice of this wave owns; the copy is recorded as decision 9.

Round 2 fact-check notes: RT2, RT7 and RT8 are verified fixed (Re-review 2). RT18 is the RT1 fact again and stays deferred. RT19: `check_reschedule` does return `ALLOWED` for a new start equal to the original (`planning_rules.py:175` and `:177` both pass); whether such a request reaches the quota count is the handler's call, which does not exist yet, so it is a note. RT20, RT25 and RT26 restate RT3, RT12 and RT14 and hold as notes. RT21: with `plan_lock.weekday` MONDAY, `days_before` is 7, which is the literal reading of decision 2; unreachable with the default. RT22, RT23 hold as read. RT24 dismissed as RT15. RT28, RT29, RT30 are necessity options, dismissed: each function is a named step of the plan (`plan.md:119` and `:128`), passed at the plan gate, and pins either the inclusive deadline edge the task asks to test or a settings key by name. RT31, RT32 are the fidelity member's two notes and hold.

Test lens, covered by the lead: every rule the task names has a named test (lock across both Copenhagen DST days, Adelaide and Kolkata; auto-plan truncation and shortfall; reschedule order, quota, week bounds both sides; deadline edges at minus one second and at the instant). Negative controls are recorded with the patch shown to bite: naive UTC in `local_to_utc` turned 26 tests red (round 1), and each rework fix was reverted once and its new test failed (changes log, Rework 2). No source text is parsed, so CRLF folding does not apply; no network, no clock, synthetic instants only. No finding.

- RT1 | REQUEST_CHANGES | deferred | contract-change | af-reviewer | zero-context | services/api/tests/domain/test_zones.py:61 | No tz database in the uv environment, so DST tests run only on the test RuleZone and production ZoneInfo fails until tzdata is added; the fix is pyproject and uv.lock, forbidden to this slice
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/planning_rules.py:189 | resolve_reschedule accepts an approval given after the proposed new start, returning a start already in the past
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planning_rules.py:127 | auto_plan keeps duplicate templates at the same instant and counts both toward the target; untested
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planning_rules.py:105 | slot_template forces fold 0, so a second-occurrence fall-back slot carries over one hour earlier; matches decision 4, untested
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planning_rules.py:173 | check_reschedule does not reject a negative used_this_week count
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:98 | The RuleZone against ZoneInfo agreement is shown only outside the project toolchain; lead reproduced it under Python 3.13, the chain does not run it
- RT7 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/cotraining/domain/planning_rules.py:177 | No test reaches the lower bound of the reschedule week check, so the documented two-sided deviation can be removed with all tests green
- RT8 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/domain/test_zones.py:66 | The ZoneInfo cross-check compares only UTC-to-local offsets, never local-to-UTC with fold 0 and 1 on transition days
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_zones.py:61 | In the project environment the ZoneInfo cross-check skips three times; AC-X5 against real IANA data waits on tzdata
- RT10 | SUGGEST | deferred | contract-change | af-crosscheck | fidelity | docs/DECISIONS.md:98 | The real-zone link depends on the integrator adding tzdata; the cross-check skips in the uv environment
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/zone_time.py:42 | Fold 0 places a spring-forward gap time after the gap, as decision 4 records and the tests pin
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/zone_time.py:42 | local_to_utc relies on a PEP 495 tzinfo; a fixed-offset zone has no DST, as the module doc expects
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/planning_rules.py:53 | plan_lock_at derives days before from Weekday definition order, which is Monday first in settings
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/planning_rules.py:105 | The slot_template to auto_plan round trip is lossy at DST edges, consistent with decision 4
- RT15 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/planning_rules.py:53 | Suggests a test pinning Weekday order; dismissed because the Monday check and dated lock tests already fail on a reorder
- RT16 | SUGGEST | deferred | contract-change | af-crosscheck | second-opinion-b | services/api/cotraining/domain/zone_time.py:42 | Production raises ZoneInfoNotFoundError until tzdata is a dependency; the integrator tracks it
- RT17 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/zone_time.py:28 | necessity: require_aware duplicates the snap_window helper; dismissed, reuse would import a private name from a file another slice owns
- RT18 | SUGGEST | deferred | contract-change | af-reviewer | zero-context | docs/DECISIONS.md:98 | Round 2: tzdata is still absent, so the chain never runs the ZoneInfo cross-check; same fact as RT1, the fix is pyproject and uv.lock outside this slice
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planning_rules.py:175 | check_reschedule allows a new start equal to the original, so a no-op request could spend the weekly quota if a caller counts it
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planning_rules.py:127 | auto_plan keeps duplicates, including two fall-back slots that reduce to one fold-0 time; restates RT3 and RT4
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planning_rules.py:54 | A Monday plan_lock weekday locks a full week ahead, the literal reading of decision 2; unreachable with the default and untested
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/zone_time.py:42 | local_to_utc drops any tzinfo on the time it is given instead of refusing it; callers pass naive times today
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/zone_time.py:69 | In a zone whose DST change falls at midnight, local 00:00 does not exist and week or day bounds land at 01:00; consistent with decision 4, untested
- RT24 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/zone_time.py:25 | Suggests a test pinning Weekday order; dismissed as RT15, a reorder breaks weekday_of and the dated lock tests at once
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/zone_time.py:40 | Fold-0 behaviour relies on a PEP 495 tzinfo, checked on the rule zones and out of band only until tzdata lands; restates RT12
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/planning_rules.py:98 | A gap or second-occurrence slot carried over by auto_plan shifts by an hour and keeps the shift in later weeks; restates RT14, per decision 4
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/zone_time.py:28 | require_aware copies the private snap_window helper and the two can drift; decision 9 hands the merge to the snap_window owner
- RT28 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/planning_rules.py:226 | necessity: is_past could be dropped; dismissed, it is a plan step and pins the inclusive deadline edge the task asks to test
- RT29 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/planning_rules.py:218 | necessity: week_close_at could wait for its job; dismissed, it is a planned deadline rule in this slice scope
- RT30 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/planning_rules.py:198 | necessity: the thin deadline wrappers could be inlined; dismissed, they are plan steps that bind the settings keys by name in one place
- RT31 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/planning_rules.py:190 | resolve_reschedule needs approval before the earlier of the original and new start, stricter than AC-3.4 wording; documented as W2 decision 6
- RT32 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:98 | The ZoneInfo cross-check skips in the uv environment, so production zone agreement stays a manual check until tzdata is added

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- auto_plan duplicates (RT3, RT20) — `services/api/cotraining/domain/planning_rules.py:127` — Confidence: 55/100 — last week's locked plan may legitimately never hold two slots at one instant; the handler's input decides.
- Negative used_this_week (RT5) — `services/api/cotraining/domain/planning_rules.py:173` — Confidence: 50/100 — only a caller bug reaches it.
- No-op reschedule allowed (RT19) — `services/api/cotraining/domain/planning_rules.py:175` — Confidence: 60/100 — real behaviour, but whether it costs quota depends on the handler that counts requests, which does not exist yet.
- Permanent one-hour drift of a carried-over gap or second-occurrence slot (RT26) — `services/api/cotraining/domain/planning_rules.py:98` — Confidence: 55/100 — follows decision 4; whether David wants the original wall time kept is a product call.

## Documented Deviations (not findings)

- `week_close_at` parameter named `week_end_at` — Rationale: avoids shadowing the imported `week_end` (changes log §Additional or Deviating Changes).
- Monday guard in `plan_lock_at` and `auto_plan`; fold reset in `slot_template` and `local_to_utc` — Rationale: one fold-0 policy and a Monday week start.
- Two-sided `NEW_OUTSIDE_WEEK` — Rationale: "same pact week" is an interval (its test gap, F-M2, is fixed in round 2).
- `resolve_reschedule` bound tightened to the earlier of the original and the new start — Rationale: round-1 F-M1; DECISIONS W2 item 6 amended.
- Extra tests beyond the plan's list, and DECISIONS item 9 — Rationale: pin the aware-comparison risk and record the helper copy.
- No `delivery/<slug>/STATUS.json` — Rationale: the delivery record is in the platform repository, which the task forbids editing.

## Outstanding (not findings)

- The ZoneInfo cross-check passing in the project environment — from changes log §Manual verification (pending human): waits on tzdata (W2 decision 1). The lead ran it out of band under Python 3.13.14: no failure, no skip.
- David reads the nine W2 decisions in `docs/DECISIONS.md` — from changes log §Manual verification (pending human).

## Validation Re-run (if performed)

Round 1, by the lead:

- Plan coverage: all eleven steps `[x]` in the changes log's Plan step status, each with its file. Pass.
- Research fidelity: research commit 50b18a6 equals HEAD, no citation drift. `zone_time.py` and `planning_rules.py` follow the Selected Approach (tzinfo argument, fold 0, date-plus-time construction, Settings last positional). Pass.
- Conventions: domain imports no clock, random or I/O; no rule literals; ruff, mypy and the scan pass in the chain.
- Scope: `git status` shows only `docs/DECISIONS.md` modified and the six new files under `services/api`, plus `.rpi-tracking/`. No forbidden file touched.
- `uv run pytest tests/domain -rs` (services/api) — pass: 79 passed, 3 skipped (the ZoneInfo cross-check, no tz database).
- `uv run python -m tools.scan` — pass: clean.
- `python -m pytest tests/domain/test_zones.py tests/domain/test_zone_time.py tests/domain/test_planning_rules.py` under the machine's Python 3.13.14 with tz data — pass, no skip.
- `node scripts/check.mjs` (worktree root) — pass: all 14 steps ok (--fast).
- Negative control — not re-run (the lead writes no source file); the changes log records 26 red and a sha256-verified restore.

Round 2, by the lead:

- Plan coverage: the three rework rows in the changes log's Plan step status are `[x]`, each with its files. Pass.
- Scope: `git status --porcelain` in the worktree still shows only `docs/DECISIONS.md` modified, the six new files under `services/api`, and `.rpi-tracking/`. HEAD unchanged at 50b18a6. Pass.
- `node scripts/check.mjs` (worktree root) — pass: all 14 steps ok (--fast); pytest 207 passed, 6 skipped (the two ZoneInfo cross-checks, three keys each); scan clean; mobile test 79 passed.
- `python -m pytest -p no:cacheprovider tests/domain/test_zones.py tests/domain/test_zone_time.py tests/domain/test_planning_rules.py` (services/api) under Python 3.13.14 with tz data — pass, no skip.
- Negative controls for the rework — not re-run (the lead writes no source file); read against the tests: each new assertion fails under the reverted bound, as the changes log's Rework 2 records.

## Follow-Up Work

### Deferred from scope (planned)

- Add `tzdata` as a runtime dependency in `services/api/pyproject.toml` and `uv.lock`, then confirm both cross-checks run without skip — Source: plan §Out of Scope, DECISIONS W2 item 1 (RT1, RT10, RT16, RT18). Track it as blocking before any handler calls these rules with a `ZoneInfo`.
- Handlers, tick job, notifications and the WP5/WP7 rules — Source: plan §Out of Scope.

### Discovered during review (new)

- Whether auto_plan should collapse templates that map to the same instant — Reason: RT3, RT20, Severity: note.
- Whether a reschedule to the unchanged start should be refused or left uncounted by the handler — Reason: RT19, Severity: note.
- Whether a carried-over slot should keep its original wall time rather than the fold-0 shifted one — Reason: RT26, Severity: note.
- Fold `zone_time.require_aware` and `snap_window._require_aware` into one helper once `dom-moment-draw` lands — Reason: RT27, Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
