<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: research:dom-time-rules-r2 -->
# Research: dom-time-rules round 2 (slice-qualify "W2 decision N" references)

**Commit:** 24cbb4c3278df762a614f4e1d4ab8ba9b15c1284
**Branch:** run/dom-time-rules-r2
**Repo:** dom-time-rules-r2 (worktree of C:/dev/cotraining)
**Date:** 2026-12-21

Round 2 of slice dom-time-rules (CoTraining BUILD W2, decision cotraining-D6). The W2 union review finding F-m2: code cites "W2 decision N", but the merged docs/DECISIONS.md has four W2 sections each numbered from 1. F-m4 (tzdata) belongs to wp2-event-store-roles-r2, which owns pyproject.toml and uv.lock. The tracking dir is `.rpi-tracking/`. The repo has CLAUDE.md (read), so its commands apply: `node scripts/check.mjs`.

## Scope and Success Criteria

- Scope in: qualify each "W2 decision N" reference in code with the slice name; reword the DECISIONS.md slice-section entry that asks the integrator for tzdata so it says wp2-event-store-roles-r2 adds it. Out: pyproject.toml, uv.lock, any behaviour, any other file.
- Assumptions: (1) the review's "anywhere else" is covered by the grep over `services/api` plus DECISIONS.md; tracking logs from round 1 are history and are not edited. (2) Wording follows planning_rules.py:7: "docs/DECISIONS.md, W2 decisions for slice dom-time-rules". (3) `check.mjs` is run by the implementer on this tree (not run in research; no code changed).
- Success criteria: the planner can edit without re-investigating; `grep -rn "W2 decision" services/api` shows only slice-qualified references; check.mjs exits 0.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dom-time-rules-r2 --repo <worktree> --term "W2 decision" --term zone_time` exited 1 with 74 hits, all dispositioned: related (round 1 of the same slice in worktree dom-time-rules and its tracking logs, the reviewed base of this branch, and sibling slices' tracking files that quote the phrase) or unrelated. No hit is a commit or branch holding the round-2 change; grep at this commit still shows the unqualified references (see Evidence).
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - the unqualified references exist: services/api/tests/domain/test_zones.py:61 and :79 read "DECISIONS W2 decision 1" (read today). DECISIONS.md has four W2 sections: `grep` shows the dom-time-rules one at docs/DECISIONS.md:94, and the task states three more from other slices merged on main; the slice-section numbering restarts at 1 (line 98 is "1."). The tzdata ask is at docs/DECISIONS.md:98 ("The integrator adds `tzdata` ... outside this slice's files").

## Research Questions

- Which code references cite "W2 decision N" without a slice name? Answer: two, test_zones.py:61 and :79.
- Are other references already qualified, so they stay? Answer: yes, see Evidence.
- Which DECISIONS.md text asks the integrator for tzdata? Answer: docs/DECISIONS.md:98 (and the intro line at :96 says nothing was added to pyproject.toml/uv.lock, which stays true).

## Selected Approach

Edit three strings, nothing else.

**Rationale:** The grep `W2 decision` over the repo (excluding tracking) returns exactly the two skip messages as unqualified code references; planning_rules.py:7 and zones.py:3-4 already name the slice. The tzdata request is only prose in DECISIONS.md:98, so the fix is wording.

**Pattern reference:** services/api/cotraining/domain/planning_rules.py:7 ("docs/DECISIONS.md, W2 decisions for slice dom-time-rules").

**Implementation impact (preview, not a plan):**

- services/api/tests/domain/test_zones.py:61 and :79: change the skip message to `"no tz database in this environment (docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1)"`. Keep the line within the ruff line length (check `ruff format --check` in check.mjs; split the string across two literals if needed). No test logic changes.
- docs/DECISIONS.md:98 (decision 1): replace "The integrator adds `tzdata` as a runtime dependency to `services/api/pyproject.toml` and regenerates `uv.lock` (outside this slice's files)" with a statement that the slice wp2-event-store-roles-r2 adds `tzdata` and regenerates `uv.lock`, as it owns those files. The text "the project needs `tzdata`" in the bold lead stays true. Keep the following "Until then" sentence, since the tests still skip until that slice merges.
- The grep must show no unqualified match afterwards. Note that the grep pattern `W2 decision` also matches `W2 decisions for slice` (zones.py:3, planning_rules.py:7); those are slice-qualified, which satisfies the stated verification.

## Evidence

### Codebase

- services/api/tests/domain/test_zones.py:61 and :79 - `pytest.skip("no tz database in this environment (DECISIONS W2 decision 1)")`: unqualified, to fix.
- services/api/cotraining/domain/planning_rules.py:7 - "docs/DECISIONS.md, W2 decisions for slice dom-time-rules": qualified, unchanged.
- services/api/tests/domain/zones.py:3-4 - "docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1": qualified, unchanged.
- docs/DECISIONS.md:94 - heading "W2 decisions (slice dom-time-rules, 2026-12-21)"; :98 - decision 1 holds the integrator/tzdata sentence.
- services/api/cotraining/settings.py:99 - "W0 decision 5": a W0 reference, not W2; out of scope.
- `grep -rn "decision [0-9]" services/api --include=*.py` (today) lists only the above plus settings.py:99; no other W2 numbered references in code.

### External

- None.

### Conventions Observed

- References name the slice: planning_rules.py:7, zones.py:3-4.
- check.mjs is the one verification entry point (CLAUDE.md Commands); it runs ruff format --check, mypy, pytest.

## Alternatives Evaluated

### Alternative A: drop the number and cite only the section

- Summary: write "docs/DECISIONS.md, W2 decisions for slice dom-time-rules" without "decision 1".
- Pros: shorter, mirrors planning_rules.py:7 exactly.
- Cons: loses which decision explains the skip.
- Rejected because: zones.py:3-4 keeps the number with the slice name, and the task asks to qualify, not to remove.

### Alternative B: also add tzdata here

- Rejected because: the task assigns pyproject.toml and uv.lock to wp2-event-store-roles-r2; adding it here would conflict on merge.

## Open Decisions for the User

- None. The wording is a recommendation within the task's limits; David may reword.

## Potential Next Research

- After wp2-event-store-roles-r2 lands tzdata, the skip in test_zones.py and the "Until then" sentence in DECISIONS.md decision 1 can be revisited. Reference: docs/DECISIONS.md:98. Not this round.
