<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp4b-pair-chat-api -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp4b-pair-chat-api -->
# Changes: wp4b-pair-chat-api (private pair chat API, text and reactions, plain HTTP)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4b-pair-chat-api-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy: pause` names the workflow's gate, not a pause between plan phases)

Paths are relative to the worktree `C:/dev/af-wt/wp4b-pair-chat-api` (external repo `C:/dev/cotraining`, branch `run/wp4b-pair-chat-api`, base `ea24027`). Repo rules from its `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`; verification command `node scripts/check.mjs` (from `CLAUDE.md`). No sub-agent ran: this role holds no Agent tool, so the whole phase ran in this context. The skill texts were read from the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); their headers match `SKILLS.lock.json` (rpi-implement 1.0.4 `fc18a1a671ed`, rpi-conventions 1.1.13 `67c025802547`, fabrik-data 1.0.1 `960379dedae6`). fabrik-data ran because the change alters a schema (revision 0014).

## Summary

The pair chat of E4-11 / AC-4.14 as text messages and reactions over plain HTTP, scoped to the two current members of a pact with no block between them. Revision 0014 (`down_revision = "0010"`) adds `timeline_items` (kinds `message` and `reaction`, a server `seq` identity for order and cursor, a composite self-key so a reaction stays in its message's pact, one reaction per member, message and code) with least-privilege grants and a guarded downgrade. A pure `cotraining.domain.chat`, a `ChatService` (`send`, `react`, `page`, `can_see_item`) over a new `ChatStore` port and `SqlChatStore`, three `/v1` routes (`GET /v1/pacts/{pact_id}/timeline`, `POST .../timeline/messages`, `POST /v1/timeline/{item_id}/reactions`) and a new `require_timeline_member` dependency. A block ends the chat for both sides (the blocker by `left_at`, the blocked person by `blocked_between`, one 404); an ended pact is read-only history (409 `chat_closed`). One event per write with ids and codes only; none for a refusal or a repeated reaction. Erasure clears the erased member's message bodies (map entry, one statement, `ct_erasure` column grants) and keeps the rows. A chat message as a report target is the named follow-up `wp9-report-chat-message`. Contracts regenerated; the slice's DECISIONS section and the `services/api/AGENTS.md` bullet added.

## Changes

### Added

- `services/api/alembic/versions/0014_pair_chat.py` — revision 0014 on 0010: `timeline_items`, its CHECKs, the composite reaction key, `ix_timeline_items_pact_seq`, `ux_timeline_items_reaction`, literal grants, the refuse-with-rows downgrade and its recovery path
- `services/api/cotraining/domain/chat.py` — `TimelineKind`, `ReactionCode`, `WRITABLE_PACT_STATUSES`/`can_write`, the opaque `v1:<seq>` base64url cursor (`encode_cursor`, `decode_cursor`, `InvalidCursor`), `clamp_limit`, `normalise_text`/`InvalidMessage`
- `services/api/cotraining/app/chat/__init__.py` — package docstring
- `services/api/cotraining/app/chat/model.py` — `ChatItem`, `ChatPage`, `ChatNotFound`, `ChatConflict`, `ChatCode.CHAT_CLOSED`, event type names, `PAGE_DEFAULT`/`PAGE_MAX`
- `services/api/cotraining/app/chat/commands.py` — `ChatService` (`send`, `react`, `page`, `can_see_item`)
- `services/api/cotraining/adapters/db/chat.py` — `SqlChatStore`
- `services/api/cotraining/http/chat.py` — the three routes and their request/response models
- `services/api/tests/domain/test_chat.py` — the pure rules (written first, run red)
- `services/api/tests/app/chat_support.py` — `ChatWorld` (two synthetic members, a pact of a chosen status, shared chat/pact/trust stores)
- `services/api/tests/app/test_chat_commands.py` — the service on the fakes
- `services/api/tests/db/test_chat_migration.py` — 0014 on the database: owner, constraints, grants per role, downgrade and its refusal
- `services/api/tests/db/test_chat_store.py` — `SqlChatStore` as `ct_api`, the events twin, the erasure as `ct_erasure` (and a held user)
- `services/api/tests/http/test_chat_routes.py` — the routes on the fakes
- `services/api/tests/http/test_timeline_membership.py` — AC-X7 enumeration of `/v1/timeline/{item_id}` routes, with its negative control
- `.rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-changes.md` — this log

### Modified

- `services/api/cotraining/app/ports.py` — `ChatItemRecord`, `ChatStore` Protocol (a section after the trust ports), `UnitOfWork.chat`
- `services/api/cotraining/app/events.py` — `_HandlerView.chat` forwards the chat store to handlers (added step, see Deviations)
- `services/api/cotraining/adapters/db/uow.py` — property `chat`; docstring line
- `services/api/cotraining/adapters/db/grants.py` — header sentence and the `timeline_items` matrix entry
- `services/api/cotraining/adapters/db/erasure.py` — one `_ERASE_ROWS` statement; docstring line
- `services/api/cotraining/app/erasure/model.py` — `PERSONAL_DATA_MAP["timeline_items"]`
- `services/api/cotraining/composition.py` — `Container.chat` (required, after `admin`) and its `ChatService` in `build_container`
- `services/api/cotraining/http/deps.py` — `require_timeline_member`, `TimelineMember`; docstring paragraph
- `services/api/cotraining/http/__init__.py` — import and include the `chat` router; docstring lines
- `services/api/tools/scan_allowlist.py` — three `ALLOWED_SITES` entries (the conditional file of Step 2.2)
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0014"`
- `services/api/tests/fakes.py` — `ChatTables`, `InMemoryChatStore` (with `snapshot`/`restore`, the reaction rule, the same-pact rule, `erase_bodies`), `FakeUnitOfWork.chat` in its snapshot/commit/rollback, `InMemoryErasureStore.chat` clearing bodies on completion
- `services/api/tests/http/conftest.py` — `_chat(world)` and `chat=` in `container_for` (added step, see Deviations)
- `services/api/tests/http/test_pact_membership.py` — the two pact-scoped chat routes appended to `MEMBER_ROUTES`
- `services/api/tests/app/test_stats_mapper.py` — sibling test `test_the_chat_events_map_to_no_fact` (the plan's preferred option)
- `services/api/tests/app/test_erasure_tick.py` — `_ChatErasureWorld` and one test: the erased member's bodies cleared, the partner's kept, the reaction kept
- `services/api/AGENTS.md` — Conventions bullet "Pair chat" after the "Trust" bullet
- `docs/DECISIONS.md` — section "W12a decisions (slice wp4b-pair-chat-api, 2026-12-30)", 13 items, before `## David's decisions`
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated with `npm run generate -w @cotraining/contracts` (additions only)

### Removed

- None.

## Validation

### Characterisation (before any edit, at `ea24027`)

- `uv run --directory services/api pytest` — the first run (with `-x`) stopped at `tests/db/test_checkin_events.py` on SQLSTATE XX000 "setting the password of role ct_owner failed": a concurrent run of a parallel slice on the shared compose Postgres (the task's note). The second full run overlapped my first edits and its DB tests hit the same XX000 in many cases, so it is no clean baseline count. The non-DB suites passed in both runs; the clean evidence that existing behaviour is preserved is the post-change full run below, in which every existing test, DB tests included, passes unchanged except the planned edits (`HEAD_REVISION`, `MEMBER_ROUTES`, the sibling stats-mapper test, the appended erasure-tick test).

### Phase 1: Migration, grants matrix, head revision

- `uv run --directory services/api pytest tests/db/test_chat_migration.py -q` — pass (5)
- `uv run --directory services/api pytest tests/db/test_erasure_coverage.py tests/db/test_grants.py -q` — pass
- `grep -rn '"0014"' services/api/tests` — only `tests/db/support.py:41`

### Phase 2: Pure domain rules

- `uv run --directory services/api pytest tests/domain/test_chat.py` — red first (collection error: no module), then pass
- `uv run --directory services/api python -m tools.scan` — first 3 findings (50 and 100 in `app/chat/model.py`, 4 in the cursor padding), then clean after three `ALLOWED_SITES` entries

### Phase 3: Port, adapter, unit of work, fakes

- `uv run --directory services/api mypy` — pass (strict, 258 files at that point)
- `uv run --directory services/api pytest tests/app` — pass

### Phase 4: Chat service and its tests

- `uv run --directory services/api pytest tests/app/test_chat_commands.py` — pass (31)
- `uv run --directory services/api pytest tests/db/test_chat_store.py` — pass (6)
- `uv run --directory services/api pytest tests/app/test_stats_mapper.py` — pass

### Phase 5: Erasure

- `uv run --directory services/api pytest tests/db/test_erasure_coverage.py tests/db/test_chat_store.py tests/app/test_erasure_tick.py` — pass
- Negative control: with the `timeline_items` map entry removed, `tests/db/test_erasure_coverage.py` failed naming `('timeline_items', 'actor_id'|'body'|'kind'|'reaction')`; the file was restored from a scratch copy taken just before (the edit is uncommitted, so `git checkout --` would have dropped it) and the entry count re-checked (1), then the test passed again.

### Phase 6: HTTP, composition, membership enumeration

- `uv run --directory services/api pytest tests/http` — pass (includes `test_chat_routes.py`, `test_timeline_membership.py` with its negative control, `test_pact_membership.py`, `test_erasure_access.py`)
- `uv run --directory services/api pytest tests/test_composition.py tests/test_openapi.py tests/test_openapi_auth.py` — pass (in the full run)

### Phase 7: Contracts and docs

- `npm run generate -w @cotraining/contracts` — wrote both files; `git diff --stat packages/contracts`: 403 and 314 insertions, no deletion
- `grep -n "W12a decisions (slice wp4b-pair-chat-api" docs/DECISIONS.md` — line 899
- `grep -n "Pair chat" services/api/AGENTS.md` — line 100

### Phase 8: Project-wide validation

- `uv run --directory services/api ruff check` — pass
- `uv run --directory services/api ruff format --check` — pass
- `uv run --directory services/api mypy` — pass
- `uv run --directory services/api pytest` (DB tests included, compose Postgres on 4711) — pass, no failure, no error
- `uv run --directory services/api python -m tools.scan` — clean
- `git diff --cached --stat -- apps scripts/spikes infra` — empty; `git diff --stat -- services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` — empty (no new dependency)
- `node scripts/check.mjs` with the slice staged (`git add -- docs packages services`; the `.rpi-tracking/` files left unstaged for the main session; nothing unstaged in the slice paths) — **exit 0, "all 18 steps ok (--fast)"**: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (2241 passed, DB tests included), scan, contracts (fresh), mobile lint, typecheck and test (1433 passed), web lint, typecheck, test and build. It took three runs, none of the failures this slice's: run 1 failed `pytest` with SQLSTATE XX000 "setting the password of role ct_owner failed", "role ct_owner cannot be dropped" and a duplicate `pg_authid` role name, all in role setup or teardown, from parallel slices' runs on the shared compose Postgres (the task's note); run 2, after a one-minute wait, passed pytest and failed `mobile test` on a jest 5-second timeout in `components/PactBand.test.tsx` under machine load (`apps/` is untouched by this slice); run 3, after another minute, passed every step.
- Before run 1, `ruff format --check` failed once on three new test files written after the first format pass, and `mypy` on `ChatRig.counts` overriding the base rig's `counts` with another type; both fixed (format; the method renamed `chat_counts`), and `tests/db/test_chat_store.py` plus `test_chat_migration.py` re-run clean (11 passed) after one XX000 retry.

### Manual verification (pending human)

- The DECISIONS section reads as the slice's decisions and names every follow-up — How to verify: read `docs/DECISIONS.md` "W12a decisions (slice wp4b-pair-chat-api, 2026-12-30)" against the plan's Out of Scope — Status: **pending human verification**
- The reaction code list is acceptable to David or the design owner — How to verify: David reads DECISIONS item 7 (plan Open Decision 4) — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `alembic/versions/0014_pair_chat.py`; `uq_timeline_items_seq` is a named UNIQUE constraint instead of an inline `UNIQUE` (same effect) |
| Step 1.2 | `[x]` | `tests/db/support.py:41` |
| Step 1.3 | `[x]` | `cotraining/adapters/db/grants.py` |
| Step 1.4 | `[x]` | `tests/db/test_chat_migration.py`; the revision below the chat is read from its file, not a literal (see Deviations) |
| Step 2.1 | `[x]` | `tests/domain/test_chat.py` red, then `cotraining/domain/chat.py` |
| Step 2.2 | `[x]` | page bounds in `app/chat/model.py`; three `ALLOWED_SITES` entries in `tools/scan_allowlist.py` |
| Step 3.1 | `[x]` | `cotraining/app/ports.py` |
| Step 3.2 | `[x]` | `cotraining/adapters/db/chat.py`, `cotraining/adapters/db/uow.py` |
| Step 3.3 | `[x]` | `tests/fakes.py` |
| Step 3.4 (added) | `[x]` | `cotraining/app/events.py` `_HandlerView.chat` (see Deviations) |
| Step 4.1 | `[x]` | `cotraining/app/chat/{__init__,model,commands}.py`; the read is `ChatService.page`, not `list` (see Deviations) |
| Step 4.2 | `[x]` | `tests/app/chat_support.py`, `tests/app/test_chat_commands.py` |
| Step 4.3 | `[x]` | `tests/db/test_chat_store.py` |
| Step 4.4 | `[x]` | sibling test in `tests/app/test_stats_mapper.py` |
| Step 5.1 | `[x]` | `cotraining/app/erasure/model.py`, `cotraining/adapters/db/erasure.py` |
| Step 5.2 | `[x]` | `tests/app/test_erasure_tick.py` |
| Step 6.1 | `[x]` | `cotraining/composition.py` |
| Step 6.2 | `[x]` | `cotraining/http/deps.py` |
| Step 6.3 | `[x]` | `cotraining/http/chat.py`, `cotraining/http/__init__.py` |
| Step 6.4 | `[x]` | `tests/http/test_chat_routes.py` |
| Step 6.5 | `[x]` | `tests/http/test_pact_membership.py`, `tests/http/test_timeline_membership.py` |
| Step 6.6 (added) | `[x]` | `tests/http/conftest.py` `_chat` and `chat=` (see Deviations) |
| Step 7.1 | `[x]` | `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` |
| Step 7.2 | `[x]` | `docs/DECISIONS.md` |
| Step 7.3 | `[x]` | `services/api/AGENTS.md` |
| Step 8.1 | `[x]` | see Phase 8 |
| Step 8.2 | `[x]` | ruff format reflowed the new files; line-length fixes in two docstrings; `S608` noqa moved to the line ruff reports |
| Step 8.3 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- `cotraining/app/events.py`: `_HandlerView` gained a `chat` property.
  - Reason: `run_command` hands handlers a view that forwards only the stores it names; without it `uow.chat` inside `send`/`react` fails. The plan's file list missed it.
  - Trace: Step 3.1 (added Step 3.4).
- `tests/http/conftest.py`: `_chat(world)` and `chat=_chat(world)` in `container_for`.
  - Reason: `Container.chat` is a required field (the plan's "beside `stats`"), and `container_for` builds every test app's container; without it every HTTP test fails. The plan's file list missed it.
  - Trace: Step 6.1 (added Step 6.6).
- The read is `ChatService.page(...)`, not `list(...)`.
  - Reason: a method named `list` shadows the builtin inside the class body, so mypy resolves later `list[...]` annotations in the class to the method.
  - Trace: Step 4.1.
- `tests/db/test_chat_migration.py` reads the revision below the chat (`0010` here) from the revision file through Alembic's `ScriptDirectory`, instead of a literal.
  - Reason: the landing order re-points `down_revision`; a literal would break the downgrade test at landing.
  - Trace: Step 1.4; task ("Head assertions in tests use HEAD_REVISION, never a literal").
- `ports.py`: the chat section is placed after the trust section (as the plan says) rather than at the file's end; `ChatStore.find_reaction` and `get` as planned.
  - Reason: none beyond the plan; noted because parallel slices may also add sections here.
  - Trace: Step 3.1.
- `InMemoryErasureStore` takes the chat store as a keyword-only `chat=` argument and a public `chat` attribute, which `_ChatErasureWorld` in `test_erasure_tick.py` sets after construction, so `tests/app/erasure_support.py` stays untouched.
  - Reason: the smallest reach into the shared erasure fake (plan Step 3.3, "the way the erasure fake already reaches other in-memory tables").
  - Trace: Step 3.3, Step 5.2.
- `tests/db/test_erasure_store.py` is untouched (as the plan says); the database erasure test lives in `tests/db/test_chat_store.py`, including the held user.
- Concurrency note (task): the compose Postgres is shared with parallel slices; the characterisation runs met SQLSTATE XX000 on `ct_owner`. Every later DB run (after a pause) passed.

## Blockers

None. Every plan step is `[x]`; no plan-research mismatch stopped a step.

## Release Summary

34 staged files: 14 added (7 source, 7 tests) and 20 modified (9 source, `tools/scan_allowlist.py`, 6 tests, 2 docs, 2 generated contract files counted among them by `git diff --cached`: 14 A, 20 M), plus this log, left unstaged with the research and plan for the main session. Revision 0014 is expand-only (one new table, no change to 0001 to 0010) and reversible on an empty table; its downgrade refuses while any chat item exists (recovery: export and delete by hand first). It sits on 0010 in this slice: the W12a landing order re-points `down_revision` and regenerates the contracts after each rebase. No migration is applied anywhere by this phase beyond throwaway `ct_test_*` databases on localhost:4711; nothing is deployed. No new dependency, no new setting (`chat_message_max_chars` exists). Operators: the chat has no realtime channel; clients poll with `after`. Named follow-ups are in DECISIONS item 13.
