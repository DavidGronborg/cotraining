<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: plan:wp4b-pair-chat-api -->
# Implementation Plan: wp4b-pair-chat-api (private pair chat API, text and reactions, plain HTTP)

**Research:** `.rpi-tracking/research/2026-12-30/wp4b-pair-chat-api-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; adds the pair chat to the existing API, trust and erasure code
Recurrence verdict: DOWN - the class "a chat-scoped route reachable by a non-member or a blocked partner" goes down through an OpenAPI-enumerating membership test that fails on any new `/v1/timeline` or pact-scoped chat route lacking the guard, plus a block check inside `ChatService`; and "a new personal-data column that erasure misses" stays caught by the existing coverage guard, which this slice feeds with the map entry

Paths are relative to the worktree `C:/dev/af-wt/wp4b-pair-chat-api` (external repo `C:/dev/cotraining`, branch `run/wp4b-pair-chat-api`, base `ea24027`). `services/api/` is written in full. Repo rules: `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` of the worktree. Verification command: `node scripts/check.mjs` (from `CLAUDE.md`). No sub-agent ran (this role has no Agent tool); the planning was done in this context. Research start gates: already shipped NO, premise CONFIRMED, task kind change: nothing blocks.

## Overview

Add the private pair chat of E4-11 / AC-4.14 as text messages and reactions over plain HTTP: a `timeline_items` table (revision 0014), a pure `domain/chat.py`, a `ChatService` (send, list with an opaque cursor, react) over a `ChatStore` port, three `/v1` routes guarded to the two current members of a pact with no block between them, erasure of message bodies, tests at every layer, regenerated contracts and the slice's DECISIONS section.

## Objectives

### User Requirements

- "the private pair chat API, text messages and reactions only, over plain HTTP (send, list with a cursor, react), scoped to the two current members of a pact" — Source: STAGE-INPUT `task`
- "A block ends the chat as the trust section says" — Source: STAGE-INPUT `task`; research §Access rules (W10 decision 17/19, ARCHITECTURE 3.5 line 167, THREAT-MODEL T5)
- "a chat message is a report target only if that is a small, natural extension of the trust API's closed report_target kind (otherwise named follow-up)" — Source: STAGE-INPUT `task`; research found it is not small (§Alternative A): named follow-up `wp9-report-chat-message`
- "erasure handles the new personal-data columns (PERSONAL_DATA_MAP, ct_erasure grants)" — Source: STAGE-INPUT `task`
- "Snaps in chat, nudges in chat and the live/realtime channel are named follow-ups (D6). Add the slice's own DECISIONS section." — Source: STAGE-INPUT `task`
- "revision 0014 with down_revision 0010 … tests/db/support.py HEAD_REVISION becomes 0014 … Head assertions in tests use HEAD_REVISION, never a literal. Grants follow the existing role pattern (least privilege)." — Source: STAGE-INPUT `task`
- "The plan must list every file it writes, tests and tests/db included. No new dependency." — Source: STAGE-INPUT `task`
- Bounds: no camera, media, push or realtime I/O, no WebSocket, synthetic data only, no secrets, no deploy/az/gh/eas, no git remote, no edit under `apps/`, `scripts/spikes/`, `infra/` — Source: STAGE-INPUT `task` (D6)
- "node scripts/check.mjs exits 0 with the slice staged" — Source: STAGE-INPUT `task`

### Derived Objectives

- One thread per pact ordered by server time (`seq`), visible only to its members; message length capped by `DEFAULTS.chat_message_max_chars` (500) — Derived from: research §Evidence Spec (AC-4.14, SPEC.md:171, :358)
- Every refusal of a chat-scoped route answers the shared 404 body, one enumerating test per route family (AC-X7) — Derived from: research §Evidence Spec (SPEC.md:110)
- One event per write command, payload ids and codes only, never chat text — Derived from: research §Selected Approach (ARCHITECTURE.md:298), `services/api/AGENTS.md` "One event per command"
- A new table adds a grants-matrix entry and an erasure-map entry in the same slice — Derived from: research §Conventions Observed (`grants.py` header, `test_erasure_coverage.py`)
- Contracts regenerated and committed — Derived from: research §Contracts (`packages/contracts/AGENTS.md`)

## Root Cause and Fix

N/A - change: a new feature, not a defect.

## Context

### Files this plan touches

New source:

- `services/api/alembic/versions/0014_pair_chat.py` — add: revision `0014`, `down_revision = "0010"`, table, indexes, CHECKs, grants, guarded downgrade
- `services/api/cotraining/domain/chat.py` — add: pure rules (kinds, reaction codes, writable statuses, cursor, page size)
- `services/api/cotraining/app/chat/__init__.py` — add: package docstring and exports
- `services/api/cotraining/app/chat/model.py` — add: `ChatItem`, `ChatPage`, `ChatNotFound`, `ChatConflict`, event type constants
- `services/api/cotraining/app/chat/commands.py` — add: `ChatService` (`send`, `list`, `react`, `can_see_item`)
- `services/api/cotraining/adapters/db/chat.py` — add: `SqlChatStore`
- `services/api/cotraining/http/chat.py` — add: the three routes and their request/response models

Edited source:

- `services/api/cotraining/app/ports.py` — modify: `ChatItemRecord`, `ChatStore` Protocol, `UnitOfWork.chat`
- `services/api/cotraining/adapters/db/uow.py` — modify: property `chat`
- `services/api/cotraining/adapters/db/grants.py` — modify: header sentence and the `timeline_items` matrix entry
- `services/api/cotraining/adapters/db/erasure.py` — modify: one statement appended to `_ERASE_ROWS`
- `services/api/cotraining/app/erasure/model.py` — modify: `PERSONAL_DATA_MAP["timeline_items"]`
- `services/api/cotraining/composition.py` — modify: `Container.chat`, `ChatService` in `build_container`
- `services/api/cotraining/http/deps.py` — modify: `require_timeline_member`, `TimelineMember`
- `services/api/cotraining/http/__init__.py` — modify: import and include the `chat` router; docstring line

Generated (verification rewrites them):

- `packages/contracts/openapi.json` — regenerate
- `packages/contracts/src/schema.d.ts` — regenerate

New tests:

- `services/api/tests/domain/test_chat.py` — add
- `services/api/tests/app/chat_support.py` — add: a world of two members and a pact over the fakes
- `services/api/tests/app/test_chat_commands.py` — add
- `services/api/tests/db/test_chat_migration.py` — add
- `services/api/tests/db/test_chat_store.py` — add (store as `ct_api`, the events twin, the erasure clearing as `ct_erasure`)
- `services/api/tests/http/test_chat_routes.py` — add
- `services/api/tests/http/test_timeline_membership.py` — add: enumerates `/v1/timeline/{item_id}` routes from OpenAPI

Edited tests:

- `services/api/tests/db/support.py` — modify: `HEAD_REVISION = "0014"` (line 41)
- `services/api/tests/fakes.py` — modify: `ChatTables`, `InMemoryChatStore` (with `snapshot`/`restore`), `FakeUnitOfWork.chat` and its snapshot/restore, chat-body clearing in `InMemoryErasureStore` (line ~1396)
- `services/api/tests/http/test_pact_membership.py` — modify: two entries appended to `MEMBER_ROUTES` (lines 33-52)
- `services/api/tests/app/test_stats_mapper.py` — modify: `chat_message_sent`, `chat_reaction_added` appended to the no-fact list (line ~170)
- `services/api/tests/app/test_erasure_tick.py` — modify: one test, a chat body cleared on completion, the partner's untouched
- `services/api/tests/db/test_erasure_store.py` — read-only reference (the database erasure test lives in `test_chat_store.py` to keep this shared file untouched)

Docs:

- `docs/DECISIONS.md` — modify: new section "W12a decisions (slice wp4b-pair-chat-api, 2026-12-30)" inserted after the last `## W11b …` section, before `## David's decisions`
- `services/api/AGENTS.md` — modify: Overview/Conventions bullet "Pair chat" after the "Trust" bullet

Read-only references:

- `services/api/alembic/versions/0009_reports_blocks.py`, `0010_erasure_export_retention.py` — migration, grants and downgrade-guard pattern
- `services/api/cotraining/app/trust/commands.py`, `services/api/cotraining/adapters/db/trust.py`, `services/api/cotraining/http/reports.py` — layer pattern
- `services/api/cotraining/app/pact/commands.py:409-467` — block semantics; `ports.py:315` `lock_pact`, `:961` `blocked_between`
- `services/api/cotraining/http/fields.py:62-67`, `services/api/cotraining/settings.py:81` — text limits
- `services/api/tests/http/test_session_membership.py` — the enumerating-test pattern
- `services/api/tests/db/test_erasure_coverage.py`, `tests/db/test_grants.py`, `tests/test_alembic_revisions.py`, `tests/db/test_migration.py` — guards that must pass unchanged

### Standards to follow

- `services/api/AGENTS.md` Conventions — test first for domain logic, the scan (no clock/random in `domain/`, no literal equal to a settings default under `cotraining/`), migrations expand-contract and frozen (no `cotraining` import, literal grants), one event per command proven on fakes and on the DB, payloads carry ids never text, the erasure coverage rule
- `services/api/AGENTS.md` / `CLAUDE.md` — ruff lint and format, mypy `--strict`, pytest
- `packages/contracts/AGENTS.md` — generated files are never hand-edited; one generate command
- `docs/DECISIONS.md` — slice section shape "Wn decisions (slice <slug>, date)", numbered items and named follow-ups

### External dependencies

- None new. Existing stack only (FastAPI, Pydantic, SQLAlchemy async/asyncpg, Alembic, pytest); compose Postgres on 4711 for `tests/db` (skips when unreachable unless `--full`).

## Adjacent Code

- `services/api/cotraining/app/pact/commands.py:409-467` (`PactService.block`) — writes the `blocks` row and the blocker's `left_at`; the chat reads both through `uow.trust.blocked_between` and `require_member`. Unchanged: the block already does what the chat needs, and its lock order (pacts first) is kept by locking the pact before reading block state in `send`/`react`.
- `services/api/cotraining/http/deps.py:93-118` (`require_member`, `require_session_member`) — unchanged; `require_timeline_member` is added beside them in the same shape.
- `services/api/cotraining/domain/trust.py:5-28` and `0009_reports_blocks.py:65` (closed `report_target`) — unchanged: chat message as a report target is the named follow-up `wp9-report-chat-message` (Open Decision 1).
- `services/api/cotraining/adapters/legal_hold.py` — unchanged: no hold can name a chat message before that follow-up.
- `services/api/cotraining/app/stats/mapper.py:10` — unchanged; unknown event types map to no fact, proven by the test edit.
- `services/api/cotraining/app/export/builder.py` — unchanged; chat in the export is a named follow-up (Open Decision 6).
- `services/api/cotraining/domain/push_copy.py:60` (`Trigger.chat_message`) — unchanged; push for chat is owned by `wp7-triggers-nudges`.

## Simplest Version Considered

The smallest change is one table and `send`/`list` routes behind `require_member`. That misses two requirements: reactions (task) and the block rule, because a block leaves the blocked partner a current member (`pact/commands.py:409-467`), so `require_member` alone would let the blocked person keep reading. This plan adds the reaction kind in the same table (no second system, SPEC A8), the `blocked_between` check in the service, the cursor, and the erasure and grant entries the guard tests demand. It does not add report targets, idempotency keys, rate limits or export, each named below.

## Implementation Checklist

### [ ] Phase 1: Migration, grants matrix, head revision

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `services/api/alembic/versions/0014_pair_chat.py`, `revision = "0014"`, `down_revision = "0010"`, imports nothing from `cotraining`, docstring with the recovery path (as 0009/0010). Upgrade, as `ct_owner` with `_SCHEMA_CREATE_GRANT`/REVOKE around the ownership change exactly as 0009 does:
  - `CREATE TABLE timeline_items (id uuid PRIMARY KEY, seq bigint GENERATED ALWAYS AS IDENTITY NOT NULL UNIQUE, pact_id uuid NOT NULL REFERENCES pacts(id), actor_id uuid NOT NULL REFERENCES users(id), kind text NOT NULL, ref_id uuid NULL, body text NULL, reaction text NULL, created_at timestamptz NOT NULL, CONSTRAINT uq_timeline_items_id_pact UNIQUE (id, pact_id), CONSTRAINT fk_timeline_items_ref FOREIGN KEY (ref_id, pact_id) REFERENCES timeline_items (id, pact_id), CONSTRAINT ck_timeline_items_kind CHECK (kind IN ('message','reaction')), CONSTRAINT ck_timeline_items_reaction_code CHECK (reaction IS NULL OR reaction IN ('thumbs_up','strong','clap','heart')), CONSTRAINT ck_timeline_items_shape CHECK ((kind = 'message' AND ref_id IS NULL AND reaction IS NULL) OR (kind = 'reaction' AND body IS NULL AND ref_id IS NOT NULL AND reaction IS NOT NULL)))`
  - `CREATE INDEX ix_timeline_items_pact_seq ON timeline_items (pact_id, seq)`; `CREATE UNIQUE INDEX ux_timeline_items_reaction ON timeline_items (ref_id, actor_id, reaction) WHERE kind = 'reaction'`
  - Grants (literals): `ct_api` `SELECT, INSERT` on the table; `ct_readonly` `SELECT (id, seq, pact_id, actor_id, kind, ref_id, reaction, created_at)`; `ct_erasure` `SELECT (actor_id, kind)` and `UPDATE (body)`; `ct_jobs` nothing.
  - Downgrade: `DO $$ BEGIN IF EXISTS (SELECT 1 FROM timeline_items) THEN RAISE EXCEPTION … END IF; END $$`, revoke the grants, drop the table.
  - Why: research §The design in detail (table, grants, downgrade); task (revision numbers, least privilege). The `ct_erasure` `SELECT (actor_id, kind)` refines research's `SELECT (id, actor_id)`: PostgreSQL needs SELECT on every column the erasure `WHERE` reads, and `id` is not read (Open Decision 9).
  - Success: `alembic upgrade head` reaches 0014 and `downgrade -1` back to 0010 on an empty table; the downgrade refuses with a row present.
  - Validation: `uv run --directory services/api pytest tests/db/test_chat_migration.py tests/db/test_migration.py tests/test_alembic_revisions.py -rs`
- [ ] Step 1.2: Set `HEAD_REVISION = "0014"` at `services/api/tests/db/support.py:41`.
  - Why: task ("HEAD_REVISION becomes 0014").
  - Success: every existing migration test asserting the head passes against 0014; `grep -rn '"0014"' services/api/tests` lists only `tests/db/support.py`.
  - Validation: `uv run --directory services/api pytest tests/db -rs`
- [ ] Step 1.3: Add the `timeline_items` entry to the declared matrix in `services/api/cotraining/adapters/db/grants.py` (appended after the last table entry, ~line 523) with the same privileges as Step 1.1, and one header sentence: "The pair chat (revision 0014, W12a wp4b-pair-chat-api): `ct_api` reads and inserts `timeline_items` and never updates or deletes it; `ct_readonly` reads every column except `body`; `ct_erasure` reads `actor_id` and `kind` and updates only `body`; `ct_jobs` has nothing."
  - Why: research §Grants; `grants.py` header ("a table without an entry fails that test").
  - Success: `tests/db/test_grants.py` passes at head.
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py -rs`
- [ ] Step 1.4: Add `services/api/tests/db/test_chat_migration.py` (pattern `tests/db/test_reports_migration.py`): the table, its CHECKs (a message with `reaction`, a reaction without `ref_id`, an unknown kind, an unknown code all refused), the cross-pact composite FK refuses a reaction pointing into another pact, the unique reaction index refuses a duplicate, `ct_api` cannot UPDATE or DELETE (`INSUFFICIENT_PRIVILEGE`), `ct_readonly` cannot read `body`, `ct_jobs` cannot read the table, `ct_erasure` can `UPDATE timeline_items SET body = NULL WHERE actor_id = … AND kind = 'message'` and cannot read `body`; downgrade refuses with a row and succeeds empty; the head assertion uses `HEAD_REVISION`, never a literal. Synthetic users and pacts only.
  - Why: task (grants least privilege, head assertions); `services/api/AGENTS.md` Migrations.
  - Success: all tests pass against compose Postgres.
  - Validation: `uv run --directory services/api pytest tests/db/test_chat_migration.py -rs`

### [ ] Phase 2: Pure domain rules

<!-- parallelizable: true -->

- [ ] Step 2.1: Write `services/api/tests/domain/test_chat.py` first (red), then add `services/api/cotraining/domain/chat.py`: `TimelineKind(StrEnum)` `message`, `reaction`; `ReactionCode(StrEnum)` `thumbs_up`, `strong`, `clap`, `heart`; `WRITABLE_PACT_STATUSES = frozenset({"pending","active","paused"})` and `can_write(status: str) -> bool`; `encode_cursor(seq: int) -> str` and `decode_cursor(raw: str) -> int` (opaque url-safe base64 of a versioned string, e.g. `v1:<seq>`; raises `InvalidCursor` on anything malformed, negative or non-integer); `clamp_limit(requested: int | None, default: int, maximum: int) -> int`; `normalise_text(raw: str, max_chars: int) -> str` (strip; refuse empty, longer than `max_chars`, or containing `\x00`, raising `InvalidMessage`). No clock, no random, no I/O; the page default and maximum come from the caller (settings), not literals here.
  - Why: research §Domain; AGENTS.md "Test first for domain logic", the scan.
  - Success: the domain tests pass; `python -m tools.scan` reports no finding under `cotraining/domain/chat.py`.
  - Validation: `uv run --directory services/api pytest tests/domain/test_chat.py` and `uv run --directory services/api python -m tools.scan`
- [ ] Step 2.2: Add no new setting (research §Implementation impact: none needed); define the page default and maximum as module constants in `services/api/cotraining/app/chat/model.py` (`PAGE_DEFAULT = 50`, `PAGE_MAX = 100`) and, if the scan flags either because it equals another settings default, add one `ALLOWED_SITES` entry in `services/api/tools/scan_allowlist.py` with its reason. (Conditional file; list it in the changes log only if touched.)
  - Why: research §Cursor and order; AGENTS.md "The scan".
  - Success: scan passes.
  - Validation: `uv run --directory services/api python -m tools.scan`

### [ ] Phase 3: Port, adapter, unit of work, fakes

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/cotraining/app/ports.py` add (appended after `TrustStore`, ~line 961+) a frozen dataclass `ChatItemRecord(id, seq, pact_id, actor_id, kind, ref_id, body, reaction, created_at)` and a `ChatStore` Protocol: `insert_message(item_id, pact_id, actor_id, body, at) -> ChatItemRecord`; `insert_reaction(item_id, pact_id, actor_id, ref_id, code, at) -> ChatItemRecord | None` (None when the unique index already holds it); `find_reaction(ref_id, actor_id, code) -> ChatItemRecord | None`; `get(item_id) -> ChatItemRecord | None`; `page(pact_id, *, before_seq: int | None, after_seq: int | None, limit: int) -> list[ChatItemRecord]` (ascending by `seq`; with `before` or none it takes the newest `limit` below the bound, then returns them ascending). Add `chat: ChatStore` to `UnitOfWork` (line 42).
  - Why: research §Pattern reference (`TrustStore`, `UnitOfWork`).
  - Success: mypy strict passes over `ports.py`.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.2: Add `services/api/cotraining/adapters/db/chat.py` `SqlChatStore` over the unit of work's connection (pattern `adapters/db/trust.py`): `INSERT … RETURNING`, the reaction as `INSERT … ON CONFLICT (ref_id, actor_id, reaction) WHERE kind = 'reaction' DO NOTHING RETURNING …`, `page` with `ORDER BY seq DESC LIMIT :n` for newest/before and `ORDER BY seq ASC LIMIT :n` for after, reversed to ascending in Python. Add property `chat` to `services/api/cotraining/adapters/db/uow.py` beside `trust` (line 87).
  - Why: research §Selected Approach; §Pattern reference.
  - Success: `tests/db/test_chat_store.py` (Step 4.3) passes as `ct_api`.
  - Validation: `uv run --directory services/api pytest tests/db/test_chat_store.py -rs`
- [ ] Step 3.3: In `services/api/tests/fakes.py` add `ChatTables` and `InMemoryChatStore` (same contract as Step 3.1, an in-memory `seq` counter, the unique reaction rule, `snapshot`/`restore` as `InMemoryTrustStore` at line 652), wire `FakeUnitOfWork.chat` (line 1104) into its snapshot/restore so a raised handler rolls the chat back, and in `InMemoryErasureStore` (line 1396) clear `body` of the erased user's `message` items when it completes a request (the store needs a reference to the chat tables, passed the way the erasure fake already reaches other in-memory tables).
  - Why: research §Implementation impact (fakes); AGENTS.md "One event per command is proven twice".
  - Success: the app tests (Phase 4) run on the fakes; existing fake-based tests still pass.
  - Validation: `uv run --directory services/api pytest tests/app`

### [ ] Phase 4: Chat service and its tests

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `services/api/cotraining/app/chat/model.py` (`ChatItem` view: `id, kind, actor_id, created_at, body, ref_id, reaction`; `ChatPage(items, older, newer)`; `ChatNotFound`; `ChatConflict(code)` with code `chat_closed`; `CHAT_MESSAGE_SENT = "chat_message_sent"`, `CHAT_REACTION_ADDED = "chat_reaction_added"`; page constants per Step 2.2), `services/api/cotraining/app/chat/__init__.py` and `services/api/cotraining/app/chat/commands.py` `ChatService(uow_factory, clock, ids, settings)`:
  - `send(user_id, pact_id, text) -> ChatItem`: one `run_command`; inside, `uow.pacts.lock_pact(pact_id)`; refuse `ChatNotFound` when the pact is missing, the caller is not a current member or `uow.trust.blocked_between(user, partner)`; refuse `ChatConflict("chat_closed")` when `not can_write(status)` or the partner is not a current member; `normalise_text` with `settings.chat_message_max_chars`; insert; one event `chat_message_sent {pact_id, user_id, item_id}`.
  - `react(user_id, item_id, code) -> tuple[ChatItem, bool]` (created flag): one `run_command`; `get(item_id)`; `ChatNotFound` unless the item is a `message`; lock its pact; the same membership/block/write checks as `send`; `insert_reaction`; on a new row one event `chat_reaction_added {pact_id, user_id, item_id, ref_id, reaction}`; on a duplicate return the existing row with `created=False` and write no event (raise nothing, write nothing, so `run_command` still commits nothing — implement the duplicate as a read before the insert plus the `ON CONFLICT` fallback, and use the existing no-event path `run_command` offers, or a plain unit of work read when the duplicate is found before the write).
  - `list(user_id, pact_id, before, after, limit) -> ChatPage`: one read unit of work; current member and not blocked, else `ChatNotFound` (also for an ended pact's remaining member: readable, Open Decision 5); `before` and `after` together raise `ValueError` mapped to 422 by the router; fetch `limit + 1` to set `older`; `newer` is the cursor of the newest returned item, or the request's `after` when the page is empty.
  - `can_see_item(user_id, item_id) -> bool`: the item exists, its pact has the caller as a current member, no block.
  - Payloads never carry `body` (ARCHITECTURE.md:298).
  - Why: research §Service, §Access rules, §Cursor and order.
  - Success: Step 4.2 tests pass.
  - Validation: `uv run --directory services/api pytest tests/app/test_chat_commands.py`
- [ ] Step 4.2: Add `services/api/tests/app/chat_support.py` (two synthetic members, a pact in a chosen status, a block helper reusing `PactService.block`) and `services/api/tests/app/test_chat_commands.py`: send and list round-trip in `seq` order; exactly one event per send and per new reaction, zero for a duplicate reaction and every refusal; payload keys exactly the ids and codes (no `body`); 501-char and empty and NUL text refused; a non-member, an unknown pact, a blocked pair in both directions (blocker and blocked) all `ChatNotFound`; a `completed`/`ended` pact refuses write `chat_closed` and allows read to a remaining non-blocked member; a partner who left makes write `chat_closed` for the remaining member; a reaction on a reaction is `ChatNotFound`; paging with `before`, `after`, `limit` clamp, malformed cursor refused; a handler that raises rolls the chat back (fake snapshot).
  - Why: research §Service, §Access rules; AGENTS.md "One event per command".
  - Success: all pass on the fakes.
  - Validation: `uv run --directory services/api pytest tests/app/test_chat_commands.py`
- [ ] Step 4.3: Add `services/api/tests/db/test_chat_store.py`: `SqlChatStore` as `ct_api` (insert, page bounds, duplicate reaction returns None); the events twin (a row count per command, zero per refusal, as `tests/db/test_trust_events.py`); erasure as `ct_erasure` clears the erased user's message bodies, keeps their reaction rows and the partner's messages and another pact's rows intact, and a user held by a legal hold has nothing cleared.
  - Why: AGENTS.md "proven … on the database as ct_api"; task (erasure).
  - Success: pass against compose Postgres.
  - Validation: `uv run --directory services/api pytest tests/db/test_chat_store.py -rs`
- [ ] Step 4.4: Append `"chat_message_sent"` and `"chat_reaction_added"` to the tuple in `test_the_trust_events_map_to_no_fact` at `services/api/tests/app/test_stats_mapper.py:~170` (keep it one appended block with a comment naming the slice), or add a sibling test `test_the_chat_events_map_to_no_fact` if appending would rename the trust test's meaning (implementer's choice; prefer the sibling test to avoid a shared-line conflict with parallel slices).
  - Why: research §Implementation impact; stats mapper no-op rule.
  - Success: test passes.
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_mapper.py`

### [ ] Phase 5: Erasure

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `"timeline_items": {"actor_id": _P, "kind": _N, "body": _C, "reaction": _N}` to `PERSONAL_DATA_MAP` in `services/api/cotraining/app/erasure/model.py` (appended at the end of the mapping), and append `"UPDATE timeline_items SET body = NULL WHERE actor_id = :user_id AND kind = 'message'"` to `_ERASE_ROWS` in `services/api/cotraining/adapters/db/erasure.py` (line ~122-135).
  - Why: task (PERSONAL_DATA_MAP, ct_erasure grants); research §Erasure; AGENTS.md erasure coverage rule. `ref_id` and `pact_id` reference non-user tables and need no entry (research §Erasure).
  - Success: `tests/db/test_erasure_coverage.py` passes; Step 4.3's erasure test passes.
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py tests/db/test_chat_store.py -rs`
- [ ] Step 5.2: Add one test to `services/api/tests/app/test_erasure_tick.py` (appended at the end): an erased member's chat message body is `None` after completion on the fakes, the partner's message keeps its text, reactions stay.
  - Why: task (erasure); research §Erasure (fake clearing).
  - Success: test passes.
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py`

### [ ] Phase 6: HTTP, composition, membership enumeration

<!-- parallelizable: false -->

- [ ] Step 6.1: In `services/api/cotraining/composition.py` add `chat: ChatService` to `Container` (beside `stats`, line ~74) and build it in `build_container` (beside `StatsService`, line ~176) with the same uow factory, clock and ids the trust services take.
  - Why: research §Pattern reference.
  - Success: `tests/test_composition.py` passes.
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 6.2: Add `require_timeline_member(item_id: UUID, user_id: CurrentUser, container: ContainerDep) -> UUID` and `TimelineMember` to `services/api/cotraining/http/deps.py` after `SessionMember` (line ~107), backed by `container.chat.can_see_item`, answering `NOT_FOUND` 404.
  - Why: research §Routes; pattern `require_session_member` (`deps.py:109-118`).
  - Success: Step 6.5 enumerating test passes.
  - Validation: `uv run --directory services/api pytest tests/http/test_timeline_membership.py`
- [ ] Step 6.3: Add `services/api/cotraining/http/chat.py` (router prefix `/v1`, dependency `current_user`, pattern `http/reports.py`): `GET /v1/pacts/{pact_id}/timeline` (`PactMember`; query `limit`, `before`, `after`; 200 `TimelinePage {items, older, newer}`; both cursors or a malformed one 422); `POST /v1/pacts/{pact_id}/timeline/messages` (`PactMember`; body `MessageCreate {text}` `extra="forbid"`, `max_length=DEFAULTS.chat_message_max_chars` via `http/fields.py`'s pattern; 201 `TimelineItem`); `POST /v1/timeline/{item_id}/reactions` (`TimelineMember`; body `ReactionCreate {reaction: ReactionCode}` `extra="forbid"`; 201 new, 200 duplicate). Map `ChatNotFound` to 404 `NOT_FOUND`, `ChatConflict` to 409 with the code as `detail`, `InvalidMessage`/`InvalidCursor` to 422. Include the router in `services/api/cotraining/http/__init__.py` (import list and `include_router`) and add one docstring line: "`/v1/pacts/{pact_id}/timeline` and `.../timeline/messages`, and `/v1/timeline/{item_id}/reactions` (the pair chat, text and reactions over HTTP, W12a; bearer token and membership)."
  - Why: research §Routes; SPEC.md:327 (A1); AC-X7.
  - Success: Step 6.4 passes; the routes appear in the OpenAPI schema.
  - Validation: `uv run --directory services/api pytest tests/http/test_chat_routes.py`
- [ ] Step 6.4: Add `services/api/tests/http/test_chat_routes.py` (pattern `tests/http/test_report_routes.py`, fakes via `create_app`): 201 send and its body; 422 for empty, 501 chars, NUL, extra field; list order and cursors; 409 `chat_closed` on an ended pact; 404 with the shared body for a blocked partner on all three routes; react 201 then 200 on repeat with one event; 404 reacting to a reaction or an unknown item.
  - Why: research §Routes; task.
  - Success: pass.
  - Validation: `uv run --directory services/api pytest tests/http/test_chat_routes.py`
- [ ] Step 6.5: Append the two pact-scoped routes to `MEMBER_ROUTES` in `services/api/tests/http/test_pact_membership.py` (after line 51, one block with the comment "# The pair chat (W12a, wp4b-pair-chat-api)."), and add `services/api/tests/http/test_timeline_membership.py` (copy of `test_session_membership.py`: every OpenAPI path under `/v1/timeline/{item_id}` answers 404 with the shared body to a non-member; the enumeration covers every such route; a negative control proves the enumeration flags a route without the guard).
  - Why: AC-X7 (SPEC.md:110); recurrence verdict mechanism.
  - Success: both pass, and the negative control fails as designed inside its own assertion.
  - Validation: `uv run --directory services/api pytest tests/http/test_pact_membership.py tests/http/test_timeline_membership.py`

### [ ] Phase 7: Contracts and docs

<!-- parallelizable: false -->

- [ ] Step 7.1: Run `npm run generate -w @cotraining/contracts` to rewrite `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts`; never hand-edit.
  - Why: research §Contracts; `packages/contracts/AGENTS.md`.
  - Success: `check.mjs` step `contracts` reports fresh; `git -C <worktree> diff --stat packages/contracts` shows only the chat paths and schemas added.
  - Validation: `node scripts/check.mjs` (step contracts)
- [ ] Step 7.2: Add `## W12a decisions (slice wp4b-pair-chat-api, 2026-12-30)` to `docs/DECISIONS.md`, after the last `## W11b …` section and before `## David's decisions`, with numbered items: (1) one `timeline_items` table, kinds `message`/`reaction`, later kinds widen the CHECK (SPEC A8); (2) routes per SPEC.md:327; (3) write allowed in `pending`/`active`/`paused` with both members current, else 409 `chat_closed`; (4) a block ends the chat for both sides: the blocker by `left_at`, the blocked person by `blocked_between`, 404 in both directions (THREAT-MODEL T5, W10 decisions 17 and 19); (5) a remaining member reads an ended pact's history; (6) order by `seq`, opaque cursor, `before`/`after` polling, no counts, the late-commit gap accepted; (7) reaction codes `thumbs_up`, `strong`, `clap`, `heart`, closed, a repeat is a 200 receipt with no event; (8) events `chat_message_sent`, `chat_reaction_added` carry ids and codes, never text, and map to no game fact; (9) grants per revision 0014; (10) erasure clears the erased user's message bodies and keeps the row as a pseudonym; (11) migration 0014 sits on 0010 in this tree, the landing order re-points `down_revision`. Follow-ups named: `wp9-report-chat-message` (chat message as a report target, with the legal-hold adapter, `ct_jobs` grant and an admin read route); chat snaps and `media_asset_id`; nudges; system items; replies (`reply_to_id`); the realtime `chat.item` channel (D6, D10); push for chat (`wp7-triggers-nudges`); chat in the data export; chat retention after a pact ends; a send rate limit (T11); a client idempotency key.
  - Why: task ("Add the slice's own DECISIONS section"; named follow-ups); research §Open Decisions.
  - Success: the section exists with its heading line and items; `tests/test_layout.py` still passes.
  - Validation: `grep -n "W12a decisions (slice wp4b-pair-chat-api" docs/DECISIONS.md`
- [ ] Step 7.3: Add a "Pair chat" bullet to `services/api/AGENTS.md` Conventions after the "Trust" bullet: `cotraining.app.chat` (`ChatService` send, list, react; one event per write, no text in payloads), the three routes and their guards (`require_member` plus `blocked_between`; `require_timeline_member`, enumerated by `tests/http/test_timeline_membership.py`), revision 0014 and its grants, the erasure statement, and the rule that a new chat route adds its guard and enumeration entry.
  - Why: CLAUDE.md non-negotiable 7 (docs ship with the code); research §Implementation impact (Docs).
  - Success: the bullet exists.
  - Validation: `grep -n "Pair chat" services/api/AGENTS.md`

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp4b-pair-chat-api add -A` of the slice paths only; the implement phase stages, never commits).
  - Commands: `uv run --directory services/api ruff check`; `uv run --directory services/api ruff format --check`; `uv run --directory services/api mypy`; `uv run --directory services/api pytest`; `uv run --directory services/api pytest tests/db -rs` (compose Postgres on 4711; on SQLSTATE XX000 on `ct_owner` or a lock error, wait a minute and rerun, and note it in the changes log); `uv run --directory services/api python -m tools.scan`; `node scripts/check.mjs` (must exit 0).
- [ ] Step 8.2: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 8.3: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `node scripts/check.mjs` exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- Migration 0014 upgrades and downgrades, head is 0014, grants match the matrix — Command: `uv run --directory services/api pytest tests/db/test_chat_migration.py tests/db/test_migration.py tests/db/test_grants.py -rs` — Traces to: task Migrations
- Erasure covers every new personal column and clears bodies — Command: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py tests/db/test_chat_store.py tests/app/test_erasure_tick.py -rs` — Traces to: task erasure
- Every chat route answers 404 to a non-member or blocked pair — Command: `uv run --directory services/api pytest tests/http/test_pact_membership.py tests/http/test_timeline_membership.py tests/http/test_chat_routes.py` — Traces to: AC-X7, task (block ends the chat)
- One event per write, none per refusal or duplicate, no text in payloads — Command: `uv run --directory services/api pytest tests/app/test_chat_commands.py tests/db/test_chat_store.py -rs` — Traces to: AGENTS.md one event per command; ARCHITECTURE.md:298
- No literal head revision in tests — Command: `grep -rn "\"0014\"" services/api/tests` lists only `tests/db/support.py` — Traces to: task
- No new dependency — Command: `git -C C:/dev/af-wt/wp4b-pair-chat-api diff --stat -- services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` is empty — Traces to: task
- No edit under `apps/`, `scripts/spikes/`, `infra/` — Command: `git -C C:/dev/af-wt/wp4b-pair-chat-api diff --cached --stat -- apps scripts/spikes infra` is empty — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The DECISIONS section reads as the slice's decisions and names every follow-up — How to verify: read `docs/DECISIONS.md` "W12a decisions (slice wp4b-pair-chat-api, 2026-12-30)" against this plan's Out of Scope — Traces to: task
- The reaction code list is acceptable to David / the design owner — How to verify: David reads Open Decision 4 — Traces to: research Open Decisions 4

## Testing

Characterisation first: before any edit, run `uv run --directory services/api pytest` and `pytest tests/db -rs` at `ea24027` and record the pass counts in the changes log; existing behaviour to preserve is the existing suites passing unchanged except the `HEAD_REVISION` bump and the appended `MEMBER_ROUTES` entries and stats-mapper names. New tests per layer: domain (`tests/domain/test_chat.py`, red first), app on fakes (`tests/app/test_chat_commands.py`, `test_erasure_tick.py` addition), database as the real roles (`tests/db/test_chat_migration.py`, `test_chat_store.py`), HTTP (`tests/http/test_chat_routes.py`, `test_timeline_membership.py`, `test_pact_membership.py`). Negative controls: the timeline enumeration test carries a guard-less route that must be flagged (pattern `test_enumeration_flags_a_route_without_the_session_check`); the migration test proves the refusals (`ct_api` UPDATE/DELETE, `ct_readonly` on `body`, `ct_jobs` on the table, a cross-pact reaction); the erasure coverage guard already fails on an unmapped column, so a run with the map entry removed must fail it (run once locally, restore with `git -C <worktree> checkout -- services/api/cotraining/app/erasure/model.py`, note in the changes log). All data synthetic.

Why it was not caught: N/A - change, a new feature; no defect escaped.

## Falsifiable Verification

- A blocked partner cannot read or write the chat. Fails when: `tests/http/test_chat_routes.py` shows a 200 or 201 for the blocked person on `GET /v1/pacts/{pact_id}/timeline`, `POST …/messages` or `POST /v1/timeline/{item_id}/reactions`.
- A non-member gets the shared 404 on every chat route. Fails when: `tests/http/test_pact_membership.py` or `test_timeline_membership.py` reports a route returning anything but 404 `{"detail": "not found"}`, or a chat route missing from the enumeration.
- Erasure leaves no chat text of the erased user. Fails when: after completion, `SELECT body FROM timeline_items WHERE actor_id = <erased> AND kind = 'message'` in `tests/db/test_chat_store.py` returns a non-NULL value, or `test_erasure_coverage.py` reports `timeline_items` unmapped.
- No event payload carries chat text. Fails when: a `chat_message_sent` payload in `tests/app/test_chat_commands.py` or the DB twin holds a key other than `pact_id`, `user_id`, `item_id`.
- Grants are least privilege. Fails when: `tests/db/test_grants.py` reports a difference, or `test_chat_migration.py` lets `ct_api` UPDATE/DELETE or `ct_readonly` read `body`.
- Head revision is 0014 without a literal head assertion. Fails when: `alembic heads` prints anything but `0014`, or `grep -rn '"0014"' services/api/tests` finds a file other than `tests/db/support.py`.
- The slice verifies. Fails when: `node scripts/check.mjs` exits non-zero with the slice staged.

## Bug Class and Guard

N/A - change: no defect class is fixed; the new routes enter the existing AC-X7 enumeration and erasure coverage guards.

## Risks

- Parallel W12a slices edit the same lists (`HEAD_REVISION`, `UnitOfWork`, `FakeUnitOfWork`, `Container`, `http/__init__.py`, `grants.py`, `MEMBER_ROUTES`, `DECISIONS.md`, contracts) — Mitigation: each edit one appended block at the end of its list; contracts regenerated after each rebase; `down_revision` re-pointed at landing (research Open Decision 8).
- Shared compose Postgres with parallel runs gives XX000 on `ct_owner` or lock errors — Mitigation: wait a minute, rerun, note it in the changes log.
- A send racing a block — Mitigation: `send`/`react` lock the pact (`lock_pact`) before reading membership and block state; `block` locks pacts first and never holds an item row, so no cycle.
- `seq` allocated before commit can let an `after` poller skip a late-committing item — Mitigation: accepted with two members and HTTP polling; named in DECISIONS item 6; realtime follow-up replaces polling.
- The composite self-FK `(ref_id, pact_id)` with `UNIQUE (id, pact_id)` adds an index — Mitigation: small table, it makes a cross-pact reaction impossible in the database rather than only in the service.
- A duplicate reaction path that writes an event by accident — Mitigation: the zero-event assertion for a duplicate on fakes and on the database.

## Open Decisions (resolve before implementing)

Unattended: each is decided as recommended and logged here; David may overturn at the plan gate.

1. Chat message as a report target — Recommended: named follow-up `wp9-report-chat-message` (not a small extension: legal-hold adapter, `ct_jobs` grant, admin read route, three other slices' files; research Alternative A). Impact if deferred: AC-9.1 for chat messages stays open; the pair-level block already works.
2. Reaction route path — Recommended: `POST /v1/timeline/{item_id}/reactions` (SPEC.md:327) with `require_timeline_member`. Impact if deferred: none; the nested path is the alternative.
3. When a member may write — Recommended: pact `pending`, `active` or `paused`, both members current, no block. Impact if deferred: a narrower rule (`active`/`paused`) is one-line in `domain/chat.py`.
4. Reaction codes — Recommended: `thumbs_up`, `strong`, `clap`, `heart` (closed CHECK and enum; drawn marks, no emoji, UX-SPEC.md:222). Impact if deferred: a later revision widens or replaces the CHECK.
5. Reading an ended pact's chat — Recommended: a remaining current member not in a block may read; writes answer 409 `chat_closed`. Impact if deferred: switching to 404 is a service change and test edit.
6. Chat in the data export — Recommended: named follow-up. Impact if deferred: export lacks chat until then; no real users exist.
7. Send rate limit (T11) and a client idempotency key — Recommended: named follow-ups. Impact if deferred: a retry after a lost response posts a duplicate; an expand-only `client_id` column fixes it later.
8. Landing order — Recommended: append-only edits, re-point `down_revision` at landing, regenerate contracts after rebase. Impact if deferred: textual conflicts at landing.
9. `ct_erasure` column grants — Recommended: `SELECT (actor_id, kind)`, `UPDATE (body)` (research said `SELECT (id, actor_id)`; PostgreSQL needs SELECT on columns in the `WHERE`, which reads `kind`, not `id`). Impact if deferred: the research grant would fail the erasure statement with 42501.

## Out of Scope

- Chat message as a report target (`wp9-report-chat-message`) — Reason: not a small extension (Open Decision 1)
- Chat snaps, `media_asset_id`, media I/O — Reason: D6; after the WP4 gate
- Nudges in chat and system items (session started, snap captured, session ended) — Reason: D6; task names them follow-ups
- Replies (`reply_to_id`) — Reason: not in this slice's AC; widening revision later
- Realtime channel, WebSocket, `chat.item` frames — Reason: D6/D10, HTTP only
- Push for a chat message (outbox row) — Reason: owned by `wp7-triggers-nudges`; no push I/O (D6)
- Admin view of reported chat text — Reason: depends on the report-target follow-up
- Chat in the data export; chat retention after a pact ends — Reason: AC-9.2 and RETENTION follow-ups (Open Decision 6)
- Per-user send rate limit; client idempotency key — Reason: not in AC-4.14 (Open Decision 7)
- Any edit under `apps/`, `scripts/spikes/`, `infra/`; any new dependency or setting — Reason: task bounds
- Deploy, `az`, `gh`, `eas`, git remote, commit — Reason: task bounds; the main session owns commits; A10
