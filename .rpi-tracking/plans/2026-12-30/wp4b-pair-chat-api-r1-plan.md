<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r1 | agent: plan:wp4b-pair-chat-api-r1 -->
# Implementation Plan: wp4b-pair-chat-api, integration round 1

**Research:** `.rpi-tracking/research/2026-12-30/wp4b-pair-chat-api-r1-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; an integration round of a reviewed slice onto a newer main
Recurrence verdict: DOWN - the class "a parallel slice's migration silently sits on a stale base" goes down because the chat migration test reads its base revision from the file and the single `HEAD_REVISION` line is the only literal, so the next landing re-points two lines and the tests follow

## Overview

Resolve the eight conflicted files of the round-0 pair chat on main 5ce5a26 by keeping both sides, re-point revision 0014 onto 0012, confirm the chat's integration with erasure, export, metrics and analytics, and record round 1 in the slice's DECISIONS section.

## Objectives

### User Requirements

- "These files are STAGED WITH CONFLICT MARKERS and must be resolved first, keeping both main's and the slice's intent ... (regenerate from the code the way CLAUDE.md says rather than hand-merge, if that is how they are produced) ... grep for <<<<<<< before anything else." — Source: STAGE-INPUT task
- "(1) Migration: re-point this slice's revision 0014 to down_revision 0012 and set HEAD_REVISION to 0014 in tests/db/support.py; grants stay consistent with 0012's ... do not touch their numbers." — Source: STAGE-INPUT task
- "(2) Check integration with what landed: the erasure map and export cover the chat columns on the new main, the admin metrics and analytics slices (emit an analytics event only where the analytics catalogue already names it). Change nothing else unless it is a defect. Update the slice's DECISIONS section and record round 1. Fix any Major the review finds." — Source: STAGE-INPUT task
- "Bounds (D6): no camera, media, push or realtime I/O (no WebSocket); no real users; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote. Do not edit apps/, scripts/spikes/ or infra/. No new dependency." — Source: STAGE-INPUT task
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT task

### Derived Objectives

- Every conflict is two independent additions at one anchor; keep both so neither main's nor the slice's intent is lost — Derived from: research §Selected Approach (resolution table)
- The contract files are generated; resolve them by regeneration, not by hand — Derived from: research §Selected Approach; worktree `CLAUDE.md` Commands (`npm run generate -w @cotraining/contracts`)
- Docstrings that name 0010 as the chat's base are reworded to 0012 — Derived from: research §Selected Approach, "Migration re-point"
- No chat Analytics event and no export change: the catalogue names no chat event and the export of messages is a recorded follow-up — Derived from: research §Selected Approach, "Integration checks"
- The decision record `delivery/cotraining/decisions/2026-12-30-1.md` already exists in the platform repo (cotraining-D10, checked by the planner); the implementer cites it and does not write it (it is outside this worktree) — Derived from: STAGE-INPUT task

## Root Cause and Fix

N/A - a change (integration round), not a bug.

## Context

### Files this plan touches

- `packages/contracts/openapi.json` — modify: drop markers, then regenerate
- `packages/contracts/src/schema.d.ts` — modify: drop markers, then regenerate
- `services/api/AGENTS.md` — modify: resolve the marker at line 108 keeping both bullets
- `services/api/cotraining/adapters/db/grants.py` — modify: resolve the docstring marker at line 49 keeping both sentences
- `services/api/cotraining/composition.py` — modify: resolve the marker at line 212 keeping both `Container(...)` keyword arguments
- `services/api/cotraining/http/__init__.py` — modify: resolve the docstring marker at line 12
- `services/api/tests/db/support.py` — modify: resolve the marker at line 41 to `HEAD_REVISION = "0014"`
- `services/api/tools/scan_allowlist.py` — modify: resolve the marker at line 19 keeping all four entries
- `services/api/alembic/versions/0014_pair_chat.py` — modify: `Revises:`, `down_revision`, docstring base wording
- `services/api/tests/db/test_chat_migration.py` — modify: docstring wording of `_below_chat` only
- `docs/DECISIONS.md` — modify: W12a slice item 11 and a round-1 subsection
- `services/api/cotraining/app/erasure/model.py`, `services/api/cotraining/adapters/db/erasure.py` — read-only: erasure coverage of `timeline_items`
- `services/api/cotraining/adapters/db/export.py` — read-only: export scope
- `services/api/cotraining/adapters/db/metrics.py`, `services/api/cotraining/app/analytics.py` — read-only: metrics and the closed `AnalyticsEvent` set
- `services/api/alembic/versions/0012_pact_completion_grants.py`, `services/api/tests/db/test_pact_completion_migration.py` — read-only: 0012 is the new base; its test downgrades to `"0010"` through 0014, which stays valid
- `.rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-r1-changes.md` — add (implementer's log)

### Standards to follow

- `C:/dev/af-wt/wp4b-pair-chat-api-r1/CLAUDE.md` and `services/api/AGENTS.md` — the repo's own rules and commands (this is the cotraining repo, not the platform)
- `docs/DECISIONS.md` W12a slice item 11 — tests read the head from `HEAD_REVISION` and the base from the file, never a literal
- rpi-conventions "Merging a reviewed slice" step 3 — keep both sides byte for byte where possible; do not reword main's or the slice's lines beyond the migration's own base wording

### External dependencies

- None new. Toolchain per worktree `CLAUDE.md`: `uv` (Python 3.12), Node 22 with npm, Docker Compose Postgres for the DB tests.

## Adjacent Code

- `services/api/tests/db/test_chat_migration.py:24-34` — `_below_chat()` reads `down_revision` from the chat file, so the re-point needs no code change there; only the docstring "0010 in this slice" changes.
- `services/api/tests/db/test_pact_completion_migration.py:33` — `BEFORE = "0010"` is 0012's own parent; downgrading from head 0014 to 0010 passes through 0014's downgrade (empty table) and 0012's, so it stays correct and does not change.
- `services/api/cotraining/adapters/db/grants.py:232,292,561` — 0012's `pacts`/`pact_members` grants for `ct_jobs` and the chat's `timeline_items` grants are disjoint and already outside the conflict; no change. `tests/db/test_grants.py` compares the head matrix with the migrated database.
- `services/api/cotraining/composition.py:82,87` — both `chat` and `metrics` Container fields and their imports exist; only the call site conflicts.
- `services/api/cotraining/http/__init__.py:110` — `chat.router` is already included; only the docstring conflicts.
- `services/api/cotraining/adapters/db/export.py:25-101` — never selects `timeline_items`; the export of messages is the follow-up of DECISIONS W12a item 13, so no change.

## Simplest Version Considered

The smallest change is: delete the markers keeping both sides, regenerate the contracts, change two lines of 0014 and one of `support.py`. This plan adds the docstring rewording in 0014 and `test_chat_migration.py` (otherwise they misstate the base, a review Minor), the DECISIONS round-1 note (the task asks for it), and the read-only integration checks recorded in the changes log (the task asks for them). Nothing else.

## Implementation Checklist

### [ ] Phase 1: Resolve the conflicts

<!-- parallelizable: false -->

- [ ] Step 1.1: List every conflict marker before editing: `grep -rn '^<<<<<<<\|^=======$\|^>>>>>>>' --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=.rpi-tracking packages services docs` from the worktree root
  - Why: user requirement "grep for <<<<<<< before anything else"; research §Start Gates premise (1)
  - Success: hits only in the eight files named in the task (one block each); record the list in the changes log. A hit in any other file is a stop: record it and resolve it the same keep-both way only if it is a plain two-addition conflict, else hand back to review.
  - Validation: the grep command above
- [ ] Step 1.2: `services/api/AGENTS.md:108-112` — keep main's "Metrics and crash reporting (W12b)" bullet, then the slice's "Pair chat (W12a)" bullet, both unchanged; remove the three marker lines
  - Why: research §Selected Approach table
  - Success: both bullets present, no marker
  - Validation: `grep -c 'Metrics and crash reporting\|Pair chat' services/api/AGENTS.md` gives 2 bullet hits; marker grep empty
- [ ] Step 1.3: `services/api/cotraining/adapters/db/grants.py:49-58` — the docstring keeps `` ``reports`` or ``blocks`` (round 4). `` then main's pact completion sentences (revision 0012), then the slice's pair-chat sentences starting "The pair chat (revision 0014, ...", in revision order; the duplicated `` ``reports`` or ``blocks`` (round 4). `` prefix appears once
  - Why: research §Selected Approach table
  - Success: both paragraphs present in one docstring; module imports
  - Validation: `uv run --directory services/api python -c "import cotraining.adapters.db.grants"`
- [ ] Step 1.4: `services/api/cotraining/composition.py:212-222` — keep both keyword arguments of the `Container(...)` call: main's comment plus `metrics=MetricsService(...)`, then the slice's `chat=ChatService(...)` block
  - Why: research §Selected Approach table (fields at composition.py:82,87)
  - Success: `Container` built with both `metrics` and `chat`
  - Validation: `uv run --directory services/api mypy` (run in Phase 4) and `tests/test_composition.py`
- [ ] Step 1.5: `services/api/cotraining/http/__init__.py:12-22` — keep main's text (`issues it), and ``/v1/admin/metrics`` ...` plus the crash-middleware paragraph), then the slice's timeline sentence (`` ``/v1/pacts/{pact_id}/timeline`` and ... token and membership). ``); drop the slice's `issues it).` line, which main's line already closes
  - Why: research §Selected Approach table (one admin sentence, then the timeline sentence)
  - Success: one admin sentence, the crash paragraph and the timeline sentence; no marker
  - Validation: marker grep empty; `uv run --directory services/api ruff check`
- [ ] Step 1.6: `services/api/tests/db/support.py:41-45` — keep only `HEAD_REVISION = "0014"`
  - Why: user requirement (1); research §Selected Approach table
  - Success: one `HEAD_REVISION` line, value `"0014"`
  - Validation: `grep -n HEAD_REVISION services/api/tests/db/support.py`
- [ ] Step 1.7: `services/api/tools/scan_allowlist.py:19-28` — keep main's PostHog `("cotraining/adapters/analytics/posthog.py", 200)` entry, then the slice's comment and three chat entries
  - Why: research §Selected Approach table
  - Success: four entries after `openapi.py`; the scan passes
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 1.8: `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` — remove the markers keeping both sides (so the files are parseable or at least replaced), then run `npm run generate -w @cotraining/contracts` from the worktree root so both files are rewritten from the code; do not hand-edit the generated output
  - Why: user requirement (regenerate rather than hand-merge); research §Selected Approach and Alternative A; worktree `CLAUDE.md` Commands
  - Success: both files contain `MessageCreate` and `MetricResponse` (generator order), the three timeline paths and `/v1/admin/metrics`; no marker
  - Validation: `npm run check -w @cotraining/contracts` exits 0
- [ ] Step 1.9: Repeat the Step 1.1 grep
  - Why: user requirement (resolve first)
  - Success: no marker in `packages`, `services` or `docs` (tracking files may quote the string in prose; `design/art/token/probes/probe-c-stoneware.png` is a binary false hit, untouched)
  - Validation: the grep command of Step 1.1

### [ ] Phase 2: Re-point the migration onto 0012

<!-- parallelizable: false -->

- [ ] Step 2.1: `services/api/alembic/versions/0014_pair_chat.py:4` `Revises: 0010` to `Revises: 0012`, and `:44` `down_revision ... = "0010"` to `"0012"`
  - Why: user requirement (1); research §Selected Approach "Migration re-point"
  - Success: alembic has one head, 0014, whose parent is 0012
  - Validation: `uv run --directory services/api alembic heads` (if alembic needs a DB URL for that, use the DB tests in Phase 4 instead: `test_upgrade_adds_the_table_owned_by_ct_owner` asserts the head)
- [ ] Step 2.2: Reword the base in the 0014 docstring: line 8 "Nothing of revisions 0001 to 0010 is touched" to "0001 to 0012"; lines 30-31 to "This revision sits on 0012 (the landed head, W12a wp5-miss-rescue-weekclose); parallel rounds 0013 (wp7-triggers-nudges-r1) and 0015 (wp4-session-start-draw-r1) also sit on 0012, and whichever lands later re-points its ``down_revision``." Line 109 ("Literals, not imported from 0001 to 0010") stays
  - Why: research §Selected Approach "Migration re-point"; user requirement "do not touch their numbers"
  - Success: no docstring line names 0010 as the chat's base
  - Validation: `grep -n 0010 services/api/alembic/versions/0014_pair_chat.py` shows only line 109
- [ ] Step 2.3: `services/api/tests/db/test_chat_migration.py:25` docstring "0010 in this slice" to "0012 after round 1"; no code change
  - Why: research §Selected Approach "Migration re-point" and §Adjacent Code
  - Success: `_below_chat()` unchanged, returns `"0012"`
  - Validation: the DB tests in Phase 4
- [ ] Step 2.4: Confirm grants stay consistent with 0012's: read `grants.py` `_GRANTS` for `pacts`/`pact_members` (0012) and `timeline_items` (0014); change nothing unless `tests/db/test_grants.py` fails
  - Why: user requirement (1) "grants stay consistent with 0012's"; research §Selected Approach
  - Success: disjoint tables recorded in the changes log; `test_grants.py` passes
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py tests/db/test_chat_migration.py tests/db/test_pact_completion_migration.py`

### [ ] Phase 3: Integration checks and DECISIONS

<!-- parallelizable: false -->

- [ ] Step 3.1: Erasure — confirm `PERSONAL_DATA_MAP["timeline_items"]` in `services/api/cotraining/app/erasure/model.py` and the `UPDATE timeline_items SET body = NULL ...` statement in `services/api/cotraining/adapters/db/erasure.py` survived the 3-way apply; record the verdict "covered" with citations in the changes log
  - Why: user requirement (2); research §Selected Approach "Integration checks"
  - Success: both present; `tests/db/test_erasure_coverage.py` passes
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py tests/db/test_erasure_store.py`
- [ ] Step 3.2: Export, metrics, analytics — record in the changes log, no code change: export does not include `timeline_items` (DECISIONS W12a item 13 follow-up, not a defect); `adapters/db/metrics.py` reads no chat table; `AnalyticsEvent` names no chat event, so the chat emits no Analytics event
  - Why: user requirement (2) "emit an analytics event only where the analytics catalogue already names it", "change nothing else unless it is a defect"; research §Selected Approach "Integration checks" and Alternative C
  - Success: three verdicts with file citations in the changes log; `git diff --cached --stat` shows no change to `export.py`, `metrics.py` or `analytics.py`
  - Validation: `git -C C:/dev/af-wt/wp4b-pair-chat-api-r1 diff --cached --stat -- services/api/cotraining/adapters/db/export.py services/api/cotraining/adapters/db/metrics.py services/api/cotraining/app/analytics.py` prints nothing
- [ ] Step 3.3: `docs/DECISIONS.md` W12a slice section (line 982 on) — reword item 11 to "Revision 0014 sits on 0012 (round 1; the landed head after wp5-miss-rescue-weekclose); parallel rounds 0013 (wp7-triggers-nudges-r1) and 0015 (wp4-session-start-draw-r1) also sit on 0012, and whichever lands later re-points `down_revision`", keeping its remaining sentences; add a subsection `### Integration round 1 (main 5ce5a26, 2026-12-30)` after item 13 listing: the eight files resolved keep-both, the contracts regenerated, the re-point, the integration verdicts (erasure covered; export a follow-up; metrics untouched; no Analytics event), and the decision record cotraining-D10 (`delivery/cotraining/decisions/2026-12-30-1.md` in the platform repo). Do not touch other slices' sections
  - Why: user requirement (2) "Update the slice's DECISIONS section and record round 1"
  - Success: item 11 names 0012; the round-1 subsection exists inside the slice's section, before `## David's decisions`
  - Validation: `grep -n "Integration round 1\|sits on 0012" docs/DECISIONS.md`

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Stage the slice (`git -C C:/dev/af-wt/wp4b-pair-chat-api-r1 add -A -- packages services docs .rpi-tracking`; staging is not a commit) and run `node scripts/check.mjs` from the worktree root
  - Commands: `node scripts/check.mjs`; on a failure, the narrower commands of worktree `CLAUDE.md` (`uv run --directory services/api ruff check`, `ruff format --check`, `mypy`, `pytest`, `python -m tools.scan`, `npm run check -w @cotraining/contracts`)
  - Concurrency: SQLSTATE XX000 on `ct_owner`, a lock error or a `ct_test_*` collision is a concurrent run: wait until `docker exec cotraining-postgres-1 psql -U postgres -Atc "select datname from pg_database where datname like 'ct_test_%'"` prints nothing, rerun, up to 8 times, and note each retry in the changes log (research §Open Decisions)
- [ ] Step 4.2: Fix minor issues inline (ruff format, an import order, a docstring line length)
- [ ] Step 4.3: Anything beyond minor (a failing test that is not a concurrency error, a grant mismatch, a generator diff that changes another slice's schema): stop, document it in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- No conflict marker left in `packages`, `services` or `docs` — Command: the Step 1.1 grep — Traces to: user requirement (resolve first)
- Contracts match the code — Command: `npm run check -w @cotraining/contracts` — Traces to: user requirement (regenerate); research §Selected Approach
- Head is 0014 on 0012, grants consistent — Command: `uv run --directory services/api pytest tests/db/test_chat_migration.py tests/db/test_pact_completion_migration.py tests/db/test_grants.py` — Traces to: user requirement (1)
- Erasure covers the chat columns — Command: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py` — Traces to: user requirement (2)
- The whole verification passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement "Verification"

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Both sides' intent survives each resolution — How to verify: compare each resolved hunk with the `ours`/`theirs` blocks quoted in the changes log — Traces to: user requirement "keeping both main's and the slice's intent"
- The export gap for chat messages stays an accepted follow-up — How to verify: David reads DECISIONS W12a item 13 and the round-1 note — Traces to: research §Open Decisions

## Testing

No behaviour changes in this round beyond the migration's base, so there is no new characterisation. The existing suites carry it: `tests/db/test_chat_migration.py` (head and downgrade to the base read from the file), `tests/db/test_pact_completion_migration.py` (0012's own downgrade, through 0014), `tests/db/test_grants.py` (head matrix equals the migrated database), `tests/db/test_erasure_coverage.py` (every user-referencing column mapped), the chat suites of round 0, `tests/test_composition.py` (Container wiring), and `npm run check -w @cotraining/contracts` (stale-client check). Negative control: before Step 2.1, with `HEAD_REVISION = "0014"` and `down_revision = "0010"`, alembic would see two heads (0012 and 0014) and the chat migration tests would fail; the implementer may run `uv run --directory services/api pytest tests/db/test_chat_migration.py -x` once before Step 2.1 to show that red, and records the result either way.

Why it was not caught: N/A - a change, not a bug.

## Falsifiable Verification

- Alembic has a single head 0014 whose parent is 0012. Fails when: `test_upgrade_adds_the_table_owned_by_ct_owner` reports a version other than `0014`, or alembic raises "Multiple head revisions".
- The contract files are exactly what the generator writes from the merged code. Fails when: `npm run check -w @cotraining/contracts` reports a stale client or a `tsc` error.
- Both the metrics and the chat are wired. Fails when: `mypy` reports a missing `chat` or `metrics` argument to `Container`, or `tests/test_composition.py` fails.
- Erasure covers `timeline_items`. Fails when: `tests/db/test_erasure_coverage.py` names a `timeline_items` column as unmapped.
- No Analytics, export or metrics code changed. Fails when: the Step 3.2 `git diff --cached --stat` prints a line.
- The whole slice is green. Fails when: `node scripts/check.mjs` exits non-zero for a reason other than a recorded concurrency retry.

## Bug Class and Guard

N/A - a change (integration round), not a bug fix.

## Risks

- The generator orders or formats the contracts differently from either side — Mitigation: never hand-edit the output; `check-stale.mjs` is the judge.
- A concurrent DB-test run on the shared compose Postgres reads as a failure — Mitigation: the wait-and-retry rule of Step 4.1, up to 8 times, each retry logged.
- A sibling round (0013 or 0015) lands first and makes 0014 a second head again — Mitigation: out of this round by the task's rule; whichever lands later re-points, and the tests read the base from the file.
- Rewording a main line inside a resolved hunk reads as `integration-edit` at the seal — Mitigation: keep both sides' lines byte for byte except the one duplicated `issues it).` / `(round 4).` prefix, which the round-1 review checks.

## Open Decisions (resolve before implementing)

- Chat messages in the data export — Recommended: keep it the named follow-up of DECISIONS W12a item 13 (the export slice owns the builder and its determinism tests). Impact if deferred: AC-9.3 for chat messages stays open until that follow-up; assumed unattended.
- Which of 0013, 0014, 0015 lands last — Recommended: no decision this round; the task says whichever lands later re-points. Impact if deferred: none for this round.

## Out of Scope

- The revision numbers of wp7-triggers-nudges-r1 (0013) and wp4-session-start-draw-r1 (0015) — Reason: the task says not to touch them.
- Adding `timeline_items` to the export, a chat Analytics event or a chat metric — Reason: the task says change nothing else unless it is a defect; none is (research Alternative C).
- Writing `delivery/cotraining/decisions/2026-12-30-1.md` — Reason: it already exists in the platform repo and sits outside this worktree; the round only cites it.
- `apps/`, `scripts/spikes/`, `infra/`, any dependency, any realtime, media or push I/O — Reason: bounds D6.
- The `scripts/already-shipped.mjs` failure on a prunable worktree — Reason: a platform slice (research §Potential Next Research).
