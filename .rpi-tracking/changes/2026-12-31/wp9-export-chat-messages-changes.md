<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-export-chat-messages | agent: implement:wp9-export-chat-messages -->
# Changes: the data export covers the pair chat and nudges

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp9-export-chat-messages-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy` "pause" names the workflow's gate handling, not a pause-per-phase request, so no phase pauses were taken)

Repo note: this is the cotraining worktree (`C:/dev/af-wt/wp9-export-chat-messages`, branch `run/wp9-export-chat-messages`, base 71619bb). Commands come from its `CLAUDE.md`. The rpi skills and `SKILLS.lock.json` were read in the platform repo (`C:/dev/AgentFabrikken/AgentFabrikken`); `rpi-implement` 1.0.4 `fc18a1a671ed` matches the lock. `fabrik-data` did not run: the slice changes no schema (no migration, no grant), so its condition `schemaChange` does not hold. No `Agent` tool: all work ran in this agent's own context.

## Summary

The user's data export (`POST /v1/me/export`) now holds `chat.json` (the user's own chat messages and reactions from `timeline_items`, actor = the user) and `nudges.json` (nudges and call-outs the user sent or received from `partner_nudges`, with `sent_by_me` and no sender or recipient id). The partner's messages and reactions stay out (VERIFY David). A declared export-coverage registry (`EXPORTED`, `NOT_EXPORTED`, `EXPORT_READS` in `cotraining.adapters.db.export`) and a pure guard (`tests/test_export_coverage.py`) fail the build when a `PERSONAL_DATA_MAP` table is neither exported nor excused with a reason. No migration: `ct_api` already holds SELECT on both tables; `HEAD_REVISION` stays 0014. AGENTS.md and a W12n DECISIONS section ship with it.

## Changes

### Added

- `services/api/tests/test_export_coverage.py` — the pure export-coverage guard (`export_gaps`), the group/read cross-check and six negative controls

### Modified

- `services/api/cotraining/adapters/db/export.py` — three `_GROUPS` entries (`chat`/`chat_message`, `chat`/`chat_reaction`, `nudges`/`nudge`); the registry `EXPORTED`, `NOT_EXPORTED` and the public `EXPORT_READS`; module docstring
- `services/api/cotraining/app/export/builder.py` — `GROUPS` gains `chat` and `nudges` (before `events`); README lists both files and says the partner's messages and reactions are not part of the export
- `services/api/tests/app/test_export_builder.py` — `_data()` gains chat and nudges rows (a nudge's `session_id` equal to the partner id proves redaction reaches the new files); two asserts in `test_no_partner_id_is_written_anywhere`; new `test_the_readme_names_every_file`; docstring
- `services/api/tests/db/test_export_store.py` — new `test_the_export_holds_the_users_chat_and_nudges_and_none_of_the_partners` (as `ct_api`); imports `Uuid7Ids`, `NudgeRecord`; docstring
- `services/api/AGENTS.md` — the "Erasure, export and retention" bullet: the export's chat and nudges files, and the bold rule that a new `PERSONAL_DATA_MAP` table gets an `EXPORTED` or `NOT_EXPORTED` entry
- `docs/DECISIONS.md` — new section `## W12n decisions (slice wp9-export-chat-messages, 2026-12-31)`, six items, before `## David's decisions`

### Removed

- none

## Validation

### Characterisation (before any edit, at 71619bb)

- `uv run --directory services/api pytest tests/app/test_export_builder.py tests/db/test_export_store.py` — pass (7 passed: 3 builder, 4 db)

### Phase 1: The export reads chat and nudges

- `uv run --directory services/api mypy` — pass ("Success: no issues found in 304 source files")
- `PERSONAL_DATA_MAP` has 25 tables at 71619bb, as the plan counted; `EXPORTED` (15) and `NOT_EXPORTED` (10) are disjoint and cover all 25

### Phase 2: The coverage guard

- `uv run --directory services/api pytest tests/test_export_coverage.py` — pass (8 passed: 2 guards, 6 negative controls, each asserting its exact one-message list)

### Phase 3: Tests of the export

- `uv run --directory services/api pytest tests/app/test_export_builder.py` — pass (4 passed: the 3 existing, unchanged apart from Step 3.1's additions, and the README test)
- `uv run --directory services/api pytest tests/db/test_export_store.py` — pass (5 passed: the 4 existing unchanged and the new one; no `InsufficientPrivilege` as `ct_api`, so no grant is missing)
- `uv run --directory services/api ruff check` — pass; `ruff format --check` — two files reformatted by `ruff format` (line joins in the two new tests), then pass; `python -m tools.scan` — pass ("scan: clean")

### Phase 4: Docs and validation

Negative controls (Step 4.2), each a one-line edit reverted by exact-string replacement (no `git checkout --`, no temp copy). The sha1 of the whole `git diff` was `c30d9b341deacb3e3d21bb3cf7615b613d75d732` before the controls and the same after them (a stronger check than `--stat`):

- (a) `timeline_items` removed from `EXPORTED` -> `test_every_personal_data_table_is_exported_or_excused` failed: `Left contains one more item: 'timeline_items: not exported and no reason'`
- (b) the `chat.json` README line removed -> `test_the_readme_names_every_file` failed: `assert all(f"{group}.json" in README for group in GROUPS)` / `assert False`
- (c) `AND kind = 'message'` dropped from the `chat_message` SQL -> the new db test failed: `assert ['text-synthetic-of-a', None] == ['text-synthetic-of-a']` (A's reaction counted as a message)

Project-wide (Step 4.3), with the slice staged (`git add -A services/api docs`; nothing committed, pushed or stashed):

- `uv sync --project services/api` — pass
- `node scripts/check.mjs` run 1 — fail in one step only: `contracts: check failed: openapi-typescript is not installed: run npm ci at the repository root` (pytest 2502 passed, every other step ok). An environment gap of the fresh worktree, not the slice and not the tests/db role contention, so it was no retry of that procedure
- `npm ci` (CLAUDE.md's install step; no lockfile or tracked file changed) — pass
- `node scripts/check.mjs` run 2 — **pass, exit 0**: `check: all 18 steps ok (--fast)` (pytest 2502 passed, mobile 1545 passed, contracts, web, secret scan, scan all ok). No tests/db `XX000`, `pg_authid` or deadlock retry was needed

No migration (Success Criteria): `git diff --name-only 71619bb -- services/api/alembic services/api/tests/db/support.py services/api/cotraining/adapters/db/grants.py` prints nothing.

### Manual verification (pending human)

- The partner's messages and reactions stay out of the export, and a received nudge is in it — How to verify: David reads DECISIONS W12n items 2 and 3 and accepts or overrides (VERIFY) — Status: **pending human verification**
- The excused tables' reasons are acceptable (reports, blocks, legal_holds, game_facts) — How to verify: David reads `NOT_EXPORTED` in `services/api/cotraining/adapters/db/export.py` and DECISIONS W12n item 5 — Status: **pending human verification**
- The DECISIONS and AGENTS.md texts read correctly — How to verify: Review reads the diff of `docs/DECISIONS.md` and `services/api/AGENTS.md` — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `adapters/db/export.py`: three `_GROUPS` entries, SQL as planned, no person id in a select list |
| Step 1.2 | `[x]` | `adapters/db/export.py`: `EXPORTED`, `NOT_EXPORTED`, `EXPORT_READS` (built by `_reads()`), comment, docstring |
| Step 1.3 | `[x]` | `app/export/builder.py`: `GROUPS`, README |
| Step 2.1 | `[x]` | `tests/test_export_coverage.py` |
| Step 3.1 | `[x]` | `tests/app/test_export_builder.py` `_data()` and the redaction asserts |
| Step 3.2 | `[x]` | `tests/app/test_export_builder.py::test_the_readme_names_every_file` |
| Step 3.3 | `[x]` | `tests/db/test_export_store.py` new test |
| Step 4.1 | `[x]` | `services/api/AGENTS.md`, `docs/DECISIONS.md` |
| Step 4.2 | `[x]` | three controls failed as stated; tree restored (diff sha1 equal) |
| Step 4.3 | `[x]` | `node scripts/check.mjs` with the slice staged |
| Step 4.4 | `[x]` | `ruff format` on the two new tests; nothing else needed |
| Step 4.5 | `[x]` | nothing beyond minor: no grant missing, no unrelated suite failed in the slice's own runs |

## Additional or Deviating Changes

- The README's closing paragraph is wrapped across two lines (the plan gave it as one sentence string).
  - Reason: the 100-column limit (`ruff` E501 applies inside the string); the asserted substrings each sit on one line.
  - Trace: Step 1.3
- The README test also asserts `"not part of this export"` as its own substring, beside `"partner's messages and reactions"`.
  - Reason: the plan's Step 3.2 names both phrases; the wrap puts them on different lines, so they are asserted separately.
  - Trace: Step 3.2
- `test_export_builder.py` imports `README` from the builder and its docstring names W12n.
  - Reason: Step 3.2's test reads `README`.
  - Trace: Step 3.2
- No `delivery/<slug>/STATUS.json` was written.
  - Reason: the cotraining worktree has no `delivery/` directory; the stage is reported by the `build` events to Central instead.
  - Trace: out-of-band (agent procedure step 6)

## Blockers

None. Every plan step is `[x]`; nothing stopped progress. (Heading kept although empty because the workflow requires it.)

## Release Summary

Seven files affected in the cotraining worktree (one added, six modified) plus this changes log. No migration, no grant, no dependency, no contract change (`packages/contracts` untouched: the zip's files are no API schema). Deployment notes: none; the export gains two files on the next build. Open for David: DECISIONS W12n items 2, 3 and 5 (VERIFY). Integration: if `wp4-session-start-draw-r3` or another slice adds a `PERSONAL_DATA_MAP` table and lands first, `tests/test_export_coverage.py` fails on rebase and names the table; the integrator adds its `EXPORTED` or `NOT_EXPORTED` entry.
