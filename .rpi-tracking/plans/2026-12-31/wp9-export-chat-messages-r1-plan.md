<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-export-chat-messages-r1 | agent: plan:wp9-export-chat-messages-r1 -->
# Implementation Plan: wp9-export-chat-messages round 1 (snap_moments in the export registry, robust controls, planned_minutes)

**Research:** `.rpi-tracking/research/2026-12-31/wp9-export-chat-messages-r1-research.md`
**Date:** 2026-12-31
**Task kind:** change - STAGE-INPUT `taskKind`; integration round 1 of wp9-export-chat-messages onto main c34951f
Recurrence verdict: DOWN - the class "export coverage controls broken by an unrelated new mapped table" goes down because every negative control asserts against the real tree's baseline gaps, so a new mapped table fails only the real-tree guard, which names it

Repository: cotraining (worktree `C:/dev/af-wt/wp9-export-chat-messages-r1`). Build, test and lint commands come from that worktree's `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`). No Agent tool was available; this plan was written in the planner's own context. Round 0's work is staged, not committed; line numbers below are of the staged tree.

## Overview

Give `snap_moments` a `NOT_EXPORTED` entry with a reason marked VERIFY for David, rewrite the six export-coverage negative controls to assert only the planted gap relative to the real tree's gaps, export `planned_sessions.planned_minutes` in the planning `session` record (union review F-m1/RT2), and record round 1 in the W12n DECISIONS section.

## Objectives

### User Requirements

- "Give snap_moments its entry as the spec and wp4-session-start-draw's DECISIONS say: moments are server-side and the user must not read them in advance (ct_api has INSERT only), so decide between NOT_EXPORTED with a reason or exporting only the columns that are the user's own personal data after the session ended, without fire_at for an open session; mark VERIFY for David where the spec does not settle it." — Source: STAGE-INPUT task (1)
- "Make the coverage test's negative controls robust to new tables (assert the planted table is reported, not an exact list)." — Source: STAGE-INPUT task (2)
- "Fix the union review's Minor if it is in this slice." — Source: STAGE-INPUT task (3); the Minor is F-m1/RT2 (`planned_minutes`), `.rpi-tracking/reviews/2026-12-31/w12n-union-review-carried.md:37-39`
- "No migration unless needed (then 0016 on 0015, HEAD_REVISION 0016)." — Source: STAGE-INPUT task
- "Record round 1 in one line in the slice's DECISIONS section." — Source: STAGE-INPUT task
- "node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT Verification

### Derived Objectives

- No migration: `NOT_EXPORTED` needs none, and `ct_api` already has table-wide SELECT on `planned_sessions` — Derived from: research §Selected Approach, §Rationale bullets 1 and 5
- W12n item 4's "`HEAD_REVISION` stays 0014" is stale on main (head 0015) and gets reworded; item 5's excused list gains `snap_moments` — Derived from: research §Scope assumption (3), §Implementation impact
- RT3 (DECISIONS keep-both) needs no work: both sections are present — Derived from: research §Scope assumption (2)

## Root Cause and Fix

N/A - change: an integration round. Main's dad4878 added a mapped table after round 0 was reviewed; the guard did its job, and this round answers it.

## Context

### Files this plan touches

- `services/api/cotraining/adapters/db/export.py` — modify: `NOT_EXPORTED` gains `snap_moments` (:152-168); the planning `session` SELECT gains `planned_minutes` (:66-68)
- `services/api/tests/test_export_coverage.py` — modify: the six negative controls (:75-105) and their section comment
- `services/api/tests/db/test_export_store.py` — modify: assert `planned_minutes` is a key of every planning `session` record (near :60)
- `docs/DECISIONS.md` — modify: W12n section items 4 and 5, and a new item 7 (the round-1 line)
- `services/api/cotraining/app/erasure/model.py` — read-only reference (:143-147, the `snap_moments` map entry)
- `services/api/alembic/versions/0015_snap_moments.py` — read-only reference (the grant docstring)
- `services/api/cotraining/adapters/db/grants.py` — read-only reference (:396-399, :431)
- `services/api/cotraining/app/export/builder.py` — read-only reference: it passes rows through without a field list, and its README line "planning.json: your weekly plans, planned sessions and reschedule requests" (:43) stays true
- `services/api/AGENTS.md` — read-only reference: its export paragraph (:114) names no excused table and no session field, so it needs no change
- `services/api/tests/app/test_export_builder.py` — read-only reference: the builder is generic, so no builder assertion is needed for one more column

### Standards to follow

- `C:/dev/af-wt/wp9-export-chat-messages-r1/CLAUDE.md` and `services/api/AGENTS.md` — verification command, the "a new mapped table gets an export entry in the same slice" rule
- Registry reason style: a reason in plain words, ending `(VERIFY David)` or `(VERIFY David, named follow-up)` when unsettled — `export.py:159-167`
- Decisions numbered within the slice's section, round lines as items — `docs/DECISIONS.md` W12a section
- ruff check, ruff format, mypy strict, all via `node scripts/check.mjs`

### External dependencies

- None. No new dependency (task bound).

## Adjacent Code

- `services/api/cotraining/app/erasure/model.py:146` — `snap_moments` in `PERSONAL_DATA_MAP` (codes only). Does not change: it is main's, and the erasure guard keeps it equal to the schema.
- `services/api/cotraining/adapters/db/export.py:78-84` — the `check_in` read of `planned_sessions`. Does not change: `planned_minutes` is a planning value (the Start's asked length), so it goes in the `session` record, which lists the session's own fields; `check_in` holds the check-in outcome.
- `services/api/cotraining/adapters/db/planning.py:136` — the planning store's column list includes `planned_minutes`. Read only: confirms the column name.
- `services/api/tests/test_export_coverage.py:64-68` — the real-tree guard. Does not change: it must keep asserting `_gaps() == []`, which the new entry makes true.

## Simplest Version Considered

The smallest change that clears RT1 is the one `NOT_EXPORTED` line for `snap_moments`. This plan adds: (a) baseline-relative negative controls, because the exact-list controls broke all six on the next mapped table (research Alternative B, rejected), and the task requires it; (b) `planned_minutes` in one SELECT plus one assertion, because the task asks to fix the Minor and main's W12a item 11 assigns it to wp9 (research Alternative C, rejected); (c) the DECISIONS edits, because the task requires the round line and item 4 is stale.

## Implementation Checklist

### [ ] Phase 1: Registry and export read

<!-- parallelizable: true -->

- [ ] Step 1.1: Add `"snap_moments"` to `NOT_EXPORTED` in `services/api/cotraining/adapters/db/export.py` (after `"legal_holds"`, :167) with the reason: `"the session's secret snap moments: the API role may only insert them (revision 0015), and before the moment job nothing in a row is the user's own beyond the scheduled codes; exporting an ended session's moments without fire_at is a named follow-up (VERIFY David, named follow-up)"`. Wrap the string as the neighbours do (implicit concatenation, line length per ruff).
  - Why: user requirement (1); research §Selected Approach and §Rationale bullets 1-3 (0015 grants `ct_api` INSERT only; W12a item 8; spec silent, so VERIFY)
  - Success: `snap_moments` is a key of `NOT_EXPORTED` and not of `EXPORTED`; `test_every_personal_data_table_is_exported_or_excused` passes
  - Validation: `uv run --project services/api pytest services/api/tests/test_export_coverage.py -q`
- [ ] Step 1.2: Add `planned_minutes` to the planning `session` SELECT in `services/api/cotraining/adapters/db/export.py:66-68`, after `rescue_of`: `"status, rescheduled_from, created_at, rescue_of, planned_minutes FROM planned_sessions "`.
  - Why: user requirement (3), union review F-m1/RT2; research §Rationale bullet 5 (`ct_api` has table-wide SELECT, `grants.py:396-399`)
  - Success: the SQL text names `planned_minutes`; no grant or migration changes
  - Validation: Step 2.2's db test

### [ ] Phase 2: Tests

<!-- parallelizable: true -->

- [ ] Step 2.1: Rewrite the six negative controls in `services/api/tests/test_export_coverage.py:75-105`. Add a helper `_planted(**overrides) -> set[str]` returning `set(_gaps(**overrides)) - set(_gaps())`, and change each control to `assert _planted(...) == {"<its message>"}` with the same planted case and message as today (timeline_items left out; `t_synthetic`; group `nowhere`; claimed read `partner_nudge`; blank reason for `refresh_tokens`; `users` both exported and excused). Change the section comment to: `# --- negative controls: each adds exactly its one gap to the real tree's gaps ---` (pad to the existing width). Keep the real-tree guard (:64-68) unchanged.
  - Why: user requirement (2); research §Rationale bullet 4 (the set-difference shape is the fully robust one)
  - Success: all eight tests pass; with the Step 1.1 entry temporarily removed, only `test_every_personal_data_table_is_exported_or_excused` fails (negative control of the rewrite)
  - Validation: `uv run --project services/api pytest services/api/tests/test_export_coverage.py -q`, then the removal check in Phase 4
- [ ] Step 2.2: In `services/api/tests/db/test_export_store.py`, after the planning assertion (:60), add: `sessions = [r for r in planning if r["record"] == "session"]` and `assert sessions and all("planned_minutes" in r for r in sessions)`.
  - Why: user requirement (3); union review F-m1 recommended action ("a builder and db test"; the builder is generic, so the db test carries it)
  - Success: the test passes with Step 1.2 and fails without it
  - Validation: `uv run --project services/api pytest services/api/tests/db/test_export_store.py -q` (needs the compose database `check.mjs` uses)

### [ ] Phase 3: Decisions

<!-- parallelizable: true -->

- [ ] Step 3.1: In `docs/DECISIONS.md`, W12n section, item 4: replace the sentence "`HEAD_REVISION` stays 0014, so `wp4-session-start-draw-r3` (0015 on 0014) re-points nothing for this slice." with "This slice adds no revision: on main the head is 0015 (wp4-session-start-draw), and `HEAD_REVISION` stays 0015."
  - Why: research §Scope assumption (3)
  - Success: item 4 no longer names 0014 as the head
  - Validation: `grep -n "HEAD_REVISION" docs/DECISIONS.md` (manual read of the W12n hit)
- [ ] Step 3.2: In item 5, add `snap_moments` to the excused list after `legal_holds` ("..., `blocks` and `legal_holds`, and `snap_moments`") and extend its VERIFY sentence: "the reasons for the last five; an export of the user's own reports and blocks, and of an ended session's moments without `fire_at` once the moment job writes them (a read path for the export role, revision 0016 or later), are named follow-ups."
  - Why: user requirement (1) (VERIFY David); research §Rationale bullet 3
  - Success: item 5 names `snap_moments` and its follow-up
  - Validation: `grep -n "snap_moments" docs/DECISIONS.md`
- [ ] Step 3.3: Append item 7 to the W12n section, one line: "7. **Round 1 (onto main c34951f, union review RT1 and RT2).** `snap_moments` is excused (`ct_api` may only insert a moment, W12a item 8; VERIFY David); the coverage test's negative controls assert only the gap they plant, so a new mapped table fails the real-tree guard alone; the planning `session` record gains `planned_minutes`, answering W12a item 11's export half; no migration."
  - Why: user requirement (Record round 1 in one line)
  - Success: item 7 exists directly after item 6
  - Validation: (manual verification) read the section

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Install as CLAUDE.md says: `uv sync --project services/api` and `npm ci` in the worktree.
- [ ] Step 4.2: Negative control of Step 2.1: remove the `snap_moments` line from `NOT_EXPORTED`, run `uv run --project services/api pytest services/api/tests/test_export_coverage.py -q`, expect exactly 1 failed / 7 passed (the real-tree guard), then restore with `git -C C:/dev/af-wt/wp9-export-chat-messages-r1 diff` checked to show the line back (never a /tmp restore). Record the counts in the changes log.
- [ ] Step 4.3: Stage the slice (`git -C <worktree> add` of the four files) and run `node scripts/check.mjs` from the worktree; it must exit 0. If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load (the parallel wp4b-mobile-chat slice), wait and rerun, up to 12 times, logging each retry.
- [ ] Step 4.4: Fix minor issues inline (ruff format, line length, mypy).
- [ ] Step 4.5: For anything beyond minor: stop, document it in the changes log, and hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The export coverage guard passes on the merged tree, 8 of 8 — Command: `uv run --project services/api pytest services/api/tests/test_export_coverage.py -q` — Traces to: user requirement (1), RT1
- With the `snap_moments` entry removed, only the real-tree guard fails (1 failed, 7 passed) — Command: same, after the temporary removal in Step 4.2 — Traces to: user requirement (2)
- The export's planning `session` records carry `planned_minutes` — Command: `uv run --project services/api pytest services/api/tests/db/test_export_store.py -q` — Traces to: user requirement (3), RT2
- No new revision: `ls services/api/alembic/versions` shows 0015 as the last file — Command: `ls services/api/alembic/versions` — Traces to: task "No migration unless needed"
- The whole check exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- David accepts `snap_moments` as NOT_EXPORTED with the named follow-up, rather than exporting an ended session's moments now — How to verify: read the `NOT_EXPORTED` reason in `export.py` and W12n items 5 and 7 — Traces to: user requirement (1) "mark VERIFY for David"
- David accepts `planned_minutes` as the user's own data in `planning.json` — How to verify: read W12n item 7 — Traces to: research §Open Decisions

## Testing

Characterisation first: before any edit, run `uv run --project services/api pytest services/api/tests/test_export_coverage.py -q` on the staged tree and record the 7-failed/1-passed result the union review measured (RT1). Then the suites: `tests/test_export_coverage.py` (pure), `tests/db/test_export_store.py` (database), and the whole `node scripts/check.mjs`. Negative controls: Step 4.2 removes the new entry and expects only the real-tree guard to fail; Step 2.2's assertion fails if Step 1.2's column is removed (the implementer may confirm by reverting the column once and restoring via `git diff`).

Why it was not caught: N/A - change; round 0 was green on its own base, and the union review's trial merge caught the gap as designed.

## Falsifiable Verification

- Every mapped table, `snap_moments` included, is exported or excused. Fails when: `test_every_personal_data_table_is_exported_or_excused` reports `snap_moments: not exported and no reason`.
- A negative control is independent of the real tree's other gaps. Fails when: with the `snap_moments` entry removed, more than one test of `test_export_coverage.py` fails.
- Each negative control still detects its planted defect. Fails when: a control passes with its planted case removed (its `_planted` set is then empty, so `== {message}` must fail; a pass shows a broken helper).
- The export holds the user's `planned_minutes`. Fails when: `test_the_export_holds_the_users_data_and_no_partner_id` raises on the `planned_minutes` assertion.
- The API role still cannot read a moment. Fails when: `git -C <worktree> diff --cached --stat` lists any file under `services/api/alembic/versions/` or `grants.py`.

## Bug Class and Guard

N/A - change: an integration round on a working guard; no defect class is being fixed.

## Risks

- `_gaps()` (the baseline) raising or differing between calls — Mitigation: it is pure over module constants; both calls see the same values.
- A planted case that coincides with a real-tree gap would be hidden by the set difference — Mitigation: the real tree's gap set is empty after Step 1.1 (the real-tree guard asserts it), so nothing is hidden on a green tree; on a red tree the guard fails first.
- `tests/db` flakes from the parallel wp4b-mobile-chat slice (XX000 on `ct_owner`, deadlock, jest timeout) — Mitigation: the task's rerun rule, up to 12 retries, each logged.
- `planned_minutes` is NULL for a body-less Start, so the record holds `null` — Mitigation: the assertion checks the key, not a value; null is a truthful export.

## Open Decisions (resolve before implementing)

- Moments in the export — Recommended: NOT_EXPORTED now with the reason in Step 1.1 and the named follow-up (export an ended session's `delivery`, `status`, `missed_reason`, `triggered_at` without `fire_at` once the moment job writes them, through a read path for the export role, revision 0016 or later). Decided here because nobody can be asked (assumption); marked VERIFY David. Impact if deferred: none for this round; the alternative needs a migration that weakens 0015's secrecy grant.
- `planned_minutes` in `planning.json` — Recommended: export it this round (Step 1.2). Impact if deferred: a known gap in the user's export before real users (AC-9.2); reverting is one column.
- Negative-control shape: set difference (`_planted`) versus `sorted(baseline + [planted])` — Recommended: set difference, the fully robust shape research names. Impact if deferred: none.

## Out of Scope

- Exporting any `snap_moments` column — Reason: `ct_api` holds INSERT only (revision 0015); it needs a migration and a security-model decision; named follow-up behind the moment job.
- A column-level export guard (union review follow-up) — Reason: a new mechanism beyond this round's task; named in research §Potential Next Research.
- The partner's side of the chat and received nudges (W12n items 2 and 3) — Reason: they stay VERIFY as round 0 decided.
- `apps/`, `scripts/spikes/`, `infra/`, any new dependency, deploy, az, gh, eas, git remote — Reason: task bounds (D6).
- `services/api/AGENTS.md` and the builder README — Reason: neither names excused tables or session fields, so neither goes stale.
