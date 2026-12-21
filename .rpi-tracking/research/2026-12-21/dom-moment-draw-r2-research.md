<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: research:dom-moment-draw-r2 -->
# Research: dom-moment-draw round 2 (two review minors)

**Commit:** a35468e7d295505aeee172c25855edbeee49de48
**Branch:** run/dom-moment-draw-r2
**Repo:** cotraining (worktree of C:/dev/cotraining)
**Date:** 2026-12-21

Round 2 of the W2 slice dom-moment-draw closes two minors (F-m1, F-m3) from the W2 union review. Both are documentation edits. Skill text loaded: rpi-research v1.1.0 e8878b30dd5a and rpi-conventions v1.1.11 e98bc35f780e, which equal SKILLS.lock.json for rpi-research (1.1.0, e8878b30dd5a) and rpi-conventions's header (1.1.11); the lock's rpi-conventions entry was not compared beyond that. The repo has its own CLAUDE.md, whose check command is `node scripts/check.mjs` (AGENTS.md:46 of services/api names it too).

## Scope and Success Criteria

- Scope in: rewrite the Overview paragraph of `services/api/AGENTS.md` (F-m1); add or amend a DECISIONS entry in the W2 dom-moment-draw section (F-m3). Out: any code change, including the guard at `moment_draw.py:39`; `zone_time.py` (another branch).
- Assumptions: the review's file:line references are right where checked below; round 1's code and tests are unchanged and green on this rebased tree (to be run by implement, not here).
- Success criteria:
  - The planner can write both edits without re-investigating.
  - The verification is `node scripts/check.mjs` exit 0 and the 10 000-draw test passing.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --slug dom-moment-draw-r2 --term moment_draw --term AGENTS.md --repo C:/dev/cotraining` exited 1 with 479 hits. Dispositioned by source: all listed hits are round 1's own tracking files in this worktree (the base this round extends), sibling W2 worktrees (dom-state-machines, dom-state-machines-r2, wp2-union) that mention moment_draw in plans or the union review, and the generic term "AGENTS.md" matching nearly every file. None carries the round-2 edits: AGENTS.md still makes the claim below, and DECISIONS names no zone_time.
- Task kind: change - STAGE-INPUT taskKind is `change`.
- Premise: CONFIRMED - (1) `services/api/AGENTS.md:5` says the package "has its first domain module, `cotraining.domain.moment_draw`". (2) The guard is `_require_aware` at `services/api/cotraining/domain/moment_draw.py:39-41` (the task calls it line 39; the name is `_require_aware`, private), used at lines 46, 52, 53 and 70. (3) `docs/DECISIONS.md` has no mention of `zone_time` (grep returned nothing) and no decision that names the guard merge. Decisions 1-9 of the W2 dom-moment-draw section (DECISIONS.md:94-106) were read.

## Research Questions

- Which text must F-m1 rewrite, and what may it claim? Answer: the single Overview sentence at AGENTS.md:5; it may name `cotraining.domain.moment_draw` as one module with its W2 purpose and not claim order or count.
- Which DECISIONS entry names the guard merge? Answer: none does. Decision 8 (DECISIONS.md:105) is the nearest: it concerns `started_at` UTC normalisation and says `window_end`/`in_window` follow-up is "recorded as follow-up work". No existing entry covers the duplicate guard, so the entry is new.

## Selected Approach

Two text edits, no code: (a) reword AGENTS.md:5; (b) append a decision 10 to the W2 dom-moment-draw section.

**Rationale:** The task bounds the change to these two files and forbids touching code. The numbered-list convention in DECISIONS.md:96-106 means a new item 10 is the least disruptive way to record a decision that no entry yet holds, and it leaves decisions 1-9 (cited by round-1 review and changes log by number) intact.

**Pattern reference:** DECISIONS.md:98-106 (numbered, bold lead phrase, reason, follow-up noted as in decision 8's last sentence).

**Implementation impact (preview, not a plan):**

- `services/api/AGENTS.md:5`: describe `cotraining.domain` as the package of pure domain modules (no clock, random or I/O, per AGENTS.md Boundaries), name `moment_draw` as one module (the AC-4.6 moment draw and AC-4.7 capture window), and drop "first". Keep the existing sentences about `GET /health`, `cotraining.settings` and the idle jobs, which are not under review. Do not name zone_time, planning_rules or machine modules as present: they are on other branches, so naming them would make this file false until W2 lands.
- `docs/DECISIONS.md`, after line 106: item 10, "The timezone-aware guard is duplicated on purpose for now". Content: `_require_aware` in moment_draw.py and `zone_time.require_aware` (dom-time-rules, other W2 branch) do the same check; they cannot be merged on this branch because `zone_time` is not here; the target is `zone_time.require_aware`, and moment_draw should import it in a follow-up slice after W2 lands; no file in this wave deletes the local guard. Date and wording follow the section's "taken unattended" convention.
- No code, test or settings change. If `check.mjs` fails on the rebased tree, fix only the cause.

## Evidence

### Codebase

- services/api/AGENTS.md:5 - Overview paragraph with the "first domain module" claim (F-m1's target).
- services/api/AGENTS.md:15-24 - Boundaries: `cotraining.domain` is pure functions and dataclasses; the Overview can point to it generally.
- services/api/AGENTS.md:46 - `node scripts/check.mjs` runs every check.
- services/api/cotraining/domain/moment_draw.py:39-41 - `_require_aware(value, name)` raises `ValueError(f"{name} must be timezone-aware")` for a naive datetime; callers at 46, 52, 53, 70.
- docs/DECISIONS.md:94-106 - W2 dom-moment-draw decisions 1-9; decision 8 is about UTC normalisation, not the guard; no `zone_time` reference anywhere in the file.
- docs/DECISIONS.md:5-7 - this log records smaller build choices with their reason.
- scripts/check.mjs exists (scripts/ lists check.mjs, ci-workflow.test.mjs, hosting-setup.ps1, secret-scan.mjs, secret-scan.test.mjs).
- `zone_time.require_aware` itself was not read: it is on the dom-time-rules branch, outside this worktree. Its name and the F-m3 claim come from the task and the union review; they are not verified here.

### External

- None.

### Conventions Observed

- Decisions are numbered per slice section, bold lead phrase, reason, then a follow-up where needed - DECISIONS.md:98-106.
- Fixtures and examples use synthetic data only - services/api/AGENTS.md Conventions.

## Alternatives Evaluated

### Alternative A: amend decision 8 instead of adding decision 10

- Summary: append a sentence about the guard to decision 8.
- Pros: no new number.
- Cons: decision 8 is about UTC normalisation; mixing topics hides the follow-up from readers searching for it.
- Rejected because: DECISIONS.md:105 has a different subject, and the task says "decision 9 or whichever names the merge" while none does; a new entry is the honest record.

### Alternative B: make moment_draw import zone_time now

- Summary: remove the duplicate.
- Rejected because: `zone_time` is on another branch, and the task says to leave the code.

## Open Decisions for the User

- None. Recommendation recorded above (new decision 10, follow-up slice after W2 lands).

## Potential Next Research

- Follow-up slice after W2 lands: point moment_draw at `zone_time.require_aware` and delete `_require_aware` - Reason: removes the duplicate. Reference: F-m3 of the W2 union review.
- `window_end`/`in_window` still read local-zone arithmetic (DECISIONS.md:105) - Reason: recorded follow-up from round 1; out of scope here.
