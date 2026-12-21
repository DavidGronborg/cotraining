<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: review:dom-time-rules-r2 -->
# Review: dom-time-rules round 2 (slice-qualify W2 decision references)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-time-rules-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/dom-time-rules-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/dom-time-rules-r2-research.md`
**Reviewed at commit:** 24cbb4c3278df762a614f4e1d4ab8ba9b15c1284 plus the uncommitted slice edits
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

This is the external repository C:/dev/cotraining (worktree C:/dev/af-wt/dom-time-rules-r2). The rules applied are the worktree's CLAUDE.md, and its verification command is `node scripts/check.mjs`.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50-79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

The five checks:

1. Plan coverage: every plan step (0.1, 1.1, 1.2, 1.3, 2.1, 2.2, 2.3) is `[x]` in the changes log's Plan step status, and each matches a file in the diff (test_zones.py, zones.py, docs/DECISIONS.md). Every step has a Success criterion.
2. Research fidelity: the review commit equals the research commit (24cbb4c). The selected approach was to edit three strings and follow the pattern at services/api/cotraining/domain/planning_rules.py:7, and the diff does exactly that. Citations spot-checked: planning_rules.py:7 (qualified reference, still there), docs/DECISIONS.md:94 (section heading "W2 decisions (slice dom-time-rules, 2026-12-21)"), docs/DECISIONS.md:98 (decision 1, now reworded).
3. Convention compliance: ruff check and ruff format --check pass within check.mjs. The split string literals stay under the 100-character line length.
4. Validation evidence: I re-ran `node scripts/check.mjs` and it exited 0 (see Validation Re-run). The task's grep shows only slice-qualified references.
5. Scope discipline: only the three planned files changed. services/api/pyproject.toml and services/api/uv.lock are untouched and hold no tzdata, as F-m4 requires. The zones.py docstring rewrap goes slightly beyond the bare fix, but the plan's Open Decision and Step 1.2 name it, so it is planned scope and not a finding.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran with no findings; security dropped (no critical path). Budget 2, small diff (total 46.6).
Findings log: written

Every member finding is a NOTE. I fact-checked each against the tree: all hold, and none rises to a finding. RT1 and RT3 describe the same dependency on wp2-event-store-roles-r2, which the task assigns there. RT2 describes a skip that predates this change.

- RT1 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:98 | Decision 1 says wp2-event-store-roles-r2 adds tzdata; this tree has none in pyproject.toml or uv.lock, so the record is true only once that slice lands; check at landing
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/domain/test_zones.py:61 | The ZoneInfo cross-checks still skip without tzdata, and nothing turns the skip into a failure once tzdata is expected; predates this change
- RT3 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:98 | Entry 1 names wp2-event-store-roles-r2 as the tzdata owner, as the task asks; the cross-check skips until that slice merges
- RT4 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/domain/test_zones.py:63 | Skip messages cite the dom-time-rules section and decision 1, matching the heading at DECISIONS.md line 94 and planning_rules.py line 7
- RT5 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:98 | Decision 1 names wp2-event-store-roles-r2 as owner of the tzdata dependency and cites F-m4; the Until-then sentence stays correct in this tree
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/domain/test_zones.py:61 | Both skip messages are split across two literals that name the slice and decision 1; no behaviour change
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/domain/zones.py:3 | Docstring rewrap is cosmetic and slightly beyond F-m2; the plan names it in Step 1.2, so it is planned scope

## Lower-confidence notes (below report threshold)

None.

## Documented Deviations (not findings)

- None in the changes log. The plan's two open decisions (the zones.py rewrap and the exact wording) were taken as recommended.

## Outstanding (not findings)

- Manual criterion: whether the reworded DECISIONS.md decision 1 reads correctly in context is pending human verification (changes log, Manual verification). I read it, and it reads coherently: bold lead, then the owner sentence, then the "Until then" sentence.
- Landing order: decision 1 now says that wp2-event-store-roles-r2 adds tzdata. At landing, confirm that slice lands with or before this one (RT1).
- Rebase: the branch's merge-base with main is 017fc39, but main is now at bc6af4e. The slice has not been rebased onto current main, so the integrator's rebase step applies. This worktree's DECISIONS.md has one W2 section; the other three arrive at integration.

## Validation Re-run (if performed)

- `node scripts/check.mjs`: pass, exit 0, "all 14 steps ok (--fast)"; pytest 207 passed and 6 skipped, mobile 79 passed
- `grep -rn "W2 decision" services/api --include=*.py`: pass. Four lines, each naming slice dom-time-rules: planning_rules.py:7, test_zones.py:63, test_zones.py:84, zones.py:4
- `grep -c tzdata services/api/pyproject.toml services/api/uv.lock`: 0 and 0 (F-m4 is left to wp2-event-store-roles-r2)

## Follow-Up Work

### Deferred from scope (planned)

- Remove the ZoneInfo skip and the "Until then" sentence once wp2-event-store-roles-r2 lands tzdata. Source: research, Potential Next Research.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
