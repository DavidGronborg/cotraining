<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: research:wp4b-pair-chat-api -->
# Research: wp4b-pair-chat-api (private pair chat API, text and reactions, plain HTTP)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp4b-pair-chat-api
**Repo:** wp4b-pair-chat-api (worktree of C:/dev/cotraining)
**Date:** 2026-12-30

The pair chat of SPEC E4-11 / AC-4.14, pulled forward before the WP4 gate by cotraining-D10 as text and reactions over plain HTTP. The chat is the pact timeline reshaped (SPEC A8): one thread per pact, ordered by server time, visible to the pact's two members only. This slice adds a `timeline_items` table (migration 0014), a send / list / react API, the erasure handling of the new text column, and its tests. Snaps in chat, nudges, system items, push and the realtime channel are named follow-ups (D6, D10). Repo rules were taken from `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md` of the worktree (it has them); verification is `node scripts/check.mjs`. Paths below are relative to the worktree, and `services/api/` is shortened to `api/`. No sub-agent ran: the Agent tool is not available to this role, so every lens (locate, analyse, pattern) was run in this context.

## Scope and Success Criteria

- Scope in: migration 0014 (table `timeline_items`, indexes, grants, down path); pure domain rules; a `ChatService` (send, list with cursor, react); the HTTP routes; the block, leave and erasure behaviour; fakes and tests; contracts regeneration; the slice's DECISIONS section; the `api/AGENTS.md` overview line.
- Scope out (named follow-ups): chat snaps and `media_asset_id`; nudges; system items (session started, snap captured, session ended); replies (`reply_to_id`); the realtime channel and `chat.item` frames; push for chat (the outbox row, owned by `wp7-triggers-nudges`); a chat message as a report target (see Open Decisions 1); the admin's view of reported chat text; the chat in the data export; a per-user message rate limit; a client idempotency key; retention of chat bodies after a pact ends.
- Assumptions (nobody can be asked; each is repeated under Open Decisions where David may overturn it):
  - A1. Route paths follow SPEC API table (SPEC.md:327): `GET /v1/pacts/{pact_id}/timeline`, `POST /v1/pacts/{pact_id}/timeline/messages`, `POST /v1/timeline/{item_id}/reactions`.
  - A2. The chat is writable while the pact is `pending`, `active` or `paused`, both members are current and no block exists between them; it is readable by a current member of the pact, who is not in a block with the other member, also after the pact has ended (history).
  - A3. Reactions are thread items of kind `reaction` that point at a message (`ref_id`), from a closed code list.
  - A4. Revision 0014 sits on 0010 in this tree (task); the landing order re-points `down_revision`.
- Success criteria for this research:
  - the planner can write the plan without re-investigating the trust, erasure, grants or HTTP membership patterns;
  - the selected approach is supported by cited evidence, and the cost of the one contested item (chat message as report target) is itemised.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --repo C:/dev/af-wt/wp4b-pair-chat-api --slug wp4b-pair-chat-api --term timeline_items --term "pair chat" --term wp4b` (run from the platform) returned 29 hits, all the term `timeline_items` inside the tracking files of slice wp9-report-block-admin (commit c1e5998 and its plan and research, copied into sibling worktrees), which name `timeline_items` only as a later snap/chat concern: unrelated. `git log --all -i --grep=pair-chat --grep=wp4b` finds nothing; the only branch is this slice's own `run/wp4b-pair-chat-api`; `grep -rn timeline_items services/api` finds no code.
- Task kind: change - STAGE-INPUT `taskKind`; it adds a feature to the existing API, trust and erasure code.
- Premise: CONFIRMED - the task rests on: (1) a report target kind is closed and `chat_message` is its named later value: `api/cotraining/domain/trust.py:5` and `:24`, `api/alembic/versions/0009_reports_blocks.py:65` (`CHECK (target_kind IN ('profile', 'session'))`), `docs/DECISIONS.md` W10 item 1; (2) a block ends the chat's pact for the blocker only, the blocked person staying a current member: `api/cotraining/app/pact/commands.py:409-467` (`block` sets the blocker's `left_at`, leaves the partner's `pact_members` row untouched, writes a `blocks` row) and W10 decision 19; (3) erasure is a per-column map with a coverage test: `api/cotraining/app/erasure/model.py:48`, `api/tests/db/test_erasure_coverage.py:88-110`; (4) `chat_message_max_chars = 500` exists: `api/cotraining/settings.py:81`; (5) no chat table or route exists: grep above; (6) the head revision is 0010: `api/tests/db/support.py:41`.

## Research Questions

1. What does the spec require of the chat, and which routes? (answered: Evidence, Spec)
2. What existing slice is the pattern to mirror, layer by layer? (trust and stats: Conventions Observed)
3. What table, constraints and grants does migration 0014 need, and how does the grant pattern work? (Selected Approach, Evidence)
4. How does a block end the chat, given that the blocked person stays a current member? (Evidence, Block; this is the one place the existing membership guard is not enough)
5. How is a cursor, "ordered by server time", built without exposing counts? (Selected Approach)
6. Is a chat message a small, natural report target? (answered NO, with the itemised cost: Alternatives, Open Decisions 1)
7. What does erasure need for the new personal data? (Evidence, Erasure)
8. Which tests and generated files must change, and which files are shared with parallel slices? (Selected Approach, Implementation impact; Open Decisions 8)

## Selected Approach

**One new table `timeline_items`, one `ChatService` over a new `ChatStore` port, three routes, block and leave enforced inside the service, erasure clears message bodies; chat messages as report targets deferred as a named follow-up.**

**Rationale:** SPEC A8 says the chat is the existing timeline reshaped, not a second system, and the Brief names the table `timeline_items (pact_id, actor_id, kind, ref_id, body)` (BRIEF.md:245), so one table holds messages and reactions and later snaps, nudges and system items by widening a CHECK. Every layer of the slice has an exact precedent in wp9-report-block-admin and wp6-projections-stats-api (below), so no new pattern is introduced. A report target of kind `chat_message` is not small: it also needs the legal-hold adapter, a grant for `ct_jobs`, and a way for the admin to read the text, none of which exists (Alternatives, Open Decisions 1).

**Pattern reference:** trust slice, layer for layer: migration `api/alembic/versions/0009_reports_blocks.py` (expand statements, `_GRANTS`, `_REVOKES`, downgrade guard, `_SCHEMA_CREATE_GRANT`); port `api/cotraining/app/ports.py:925` (`TrustStore`); adapter `api/cotraining/adapters/db/trust.py`; service `api/cotraining/app/trust/commands.py:136` (`ReportService`, one event per command through `run_command`); router `api/cotraining/http/reports.py`; fakes `api/tests/fakes.py:638-750` and `FakeUnitOfWork` `:1104`; membership guard `api/cotraining/http/deps.py:93` and `:109`.

### The design in detail (for the planner)

**Table `timeline_items`** (migration 0014, revision `0014`, `down_revision = "0010"`; expand only):

| Column | Type | Note |
|---|---|---|
| `id` | uuid PK | `Uuid7Ids` (`composition.py`) |
| `seq` | bigint `GENERATED ALWAYS AS IDENTITY` | the server-time order and the cursor; the same device as `domain_events.seq` (`0001`) |
| `pact_id` | uuid NOT NULL FK `pacts(id)` | |
| `actor_id` | uuid NOT NULL FK `users(id)` | the sender (Brief and SPEC name it `actor_id`) |
| `kind` | text NOT NULL | `CHECK (kind IN ('message','reaction'))`; a later revision widens it (`chat_snap`, `nudge`, `session_started`, `snap_captured`, `session_ended`) |
| `ref_id` | uuid NULL FK `timeline_items(id)` | the reacted-to message; reserved name from the Brief |
| `body` | text NULL | message text; NULL only after erasure |
| `reaction` | text NULL | closed code list in a CHECK |
| `created_at` | timestamptz NOT NULL | injected clock |

CHECKs: message rows hold `ref_id IS NULL AND reaction IS NULL`; reaction rows hold `body IS NULL AND ref_id IS NOT NULL AND reaction IS NOT NULL`. Index `(pact_id, seq)` for the list; unique partial index `(ref_id, actor_id, reaction) WHERE kind = 'reaction'` so a duplicate reaction is an `ON CONFLICT DO NOTHING` receipt, as `ux_reports_open_target` is (0009). Optional integrity extra for the plan: a composite FK `(ref_id, pact_id)` to a `UNIQUE (id, pact_id)` so a reaction cannot point into another pact; otherwise the service checks it. The body length is not a DB CHECK (the limit is a setting; a CHECK on 500 would drift and would also forbid the cleared body); the service and the request model enforce `chat_message_max_chars`.

**Grants** (least privilege, literals in the revision, the same matrix in `adapters/db/grants.py`, compared by `tests/db/test_grants.py`; the table is owned by `ct_owner` with `_SCHEMA_CREATE_GRANT`/`REVOKE` around the ownership change as 0009 and 0010 do):

- `ct_api`: `SELECT, INSERT` on the table; no UPDATE, no DELETE (a message cannot be edited or deleted in this slice). An identity column needs no separate sequence grant (`domain_events` is written by `ct_api` the same way).
- `ct_readonly`: `SELECT` on every column except `body` (the pattern of `planned_sessions.label` and `forfeit_text`, grants.py header).
- `ct_erasure`: `SELECT (id, actor_id)` and `UPDATE (body)`: exactly what `UPDATE timeline_items SET body = NULL WHERE actor_id = :user_id AND kind = 'message'` needs (the shape of the 0010 grants, e.g. `UPDATE (dispute_reason, label, tags) ON planned_sessions`).
- `ct_jobs`: nothing (no job reads chat; retention of chat bodies is a follow-up).

Downgrade (recovery path in the docstring, as 0009/0010): refuse while the table holds rows (`RAISE EXCEPTION`), revoke grants, drop the table; a human exports and deletes rows by hand first.

**Domain** (`api/cotraining/domain/chat.py`, pure, no I/O): `TimelineKind` (`message`, `reaction`), `ReactionCode` (closed list, Open Decisions 4), `can_write(pact_status)` (pending, active, paused), cursor encode and decode, page-size clamp.

**Service** (`api/cotraining/app/chat/{__init__,model,commands}.py`): `ChatService.send(user, pact, text)`, `.list(user, pact, before|after, limit)`, `.react(user, item, code)`, `.can_see_item(user, item)`; exceptions `ChatNotFound` (404 for every refusal, AC-X7) and `ChatConflict` with stable code `chat_closed` (409). Every write runs in `run_command` with one event whose payload holds ids and codes only, never text (ARCHITECTURE 7, line 298): `chat_message_sent {pact_id, user_id, item_id}` and `chat_reaction_added {pact_id, user_id, item_id, ref_id, reaction}`. The pact row is locked (`uow.pacts.lock_pact`) before the status, membership and block checks, so a send racing a block either commits first or sees the ended pact; `block` locks pacts first (`pact/commands.py:430-434`) and never holds an item row, so there is no lock cycle. The list is a read in one unit of work with the same checks.

**Access rules** (the one new rule beyond `require_member`): `require_member` answers "current member" (`deps.py:93-98`), and a block does not clear the blocked person's row, so the service also asks `uow.trust.blocked_between(user, partner)` (`ports.py:961`; the register of decision 18 in `pact/commands.py:299`, `:522` already uses it) and answers 404 on a block, in both directions. This follows THREAT-MODEL T5 ("A member who has left or been blocked loses read access to the pact's snaps at once", THREAT-MODEL.md:48) and ARCHITECTURE 3.5 line 167 ("Block or leave ends the partner's read access at once"). A blocker has `left_at` set, so the router guard already answers 404. A partner who left (not a block) is no longer a current member (404); the remaining member keeps read access to the ended pact's history and write answers 409 `chat_closed`.

**Cursor and order:** items are ordered by `seq` ascending (oldest first, the chat's reading order; "ordered by server time", AC-4.14). `GET .../timeline?limit=&before=&after=`: no cursor returns the newest `limit` items; `before` pages back; `after` is the polling form (there is no realtime in this slice); `before` and `after` together answer 422. The cursor is an opaque string over `seq` (domain functions, malformed values 422). `seq` is global, so the cursor is opaque and the response carries no count. Residual: an identity value is allocated before commit, so a poller using `after` can in theory skip an item that commits late; with two members and one writer at a time this is accepted and named in DECISIONS (an alternative is `(created_at, id)`, which has the same shape of gap).

**Routes** (`api/cotraining/http/chat.py`, router prefix `/v1`, router dependency `current_user`):

- `GET /v1/pacts/{pact_id}/timeline` - `PactMember`, then the service's block check; 200.
- `POST /v1/pacts/{pact_id}/timeline/messages` - `PactMember`; body `{text}` with `extra="forbid"`, 1 to `DEFAULTS.chat_message_max_chars` after stripping, and no NUL (asyncpg refuses it, which would be a 500); 201 with the item.
- `POST /v1/timeline/{item_id}/reactions` - a new dependency `require_timeline_member` in `deps.py` (the shape of `require_session_member`, `deps.py:109-118`, backed by `ChatService.can_see_item`), body `{reaction}` a closed code; 201 for a new reaction, 200 for the same reaction again (no write, no event); 404 for an unknown item, a non-member, a blocked pair and for a target that is itself a reaction; 409 `chat_closed`.

**Erasure** (`api/cotraining/app/erasure/model.py:48`, `api/cotraining/adapters/db/erasure.py:122`): `PERSONAL_DATA_MAP["timeline_items"] = {"actor_id": _P, "kind": _N, "body": _C, "reaction": _N}`. `ref_id` and `pact_id` are keyed to non-user tables and need no entry (the coverage query lists `users` FKs, unkeyed uuids and text columns only). One statement joins `_ERASE_ROWS`: `UPDATE timeline_items SET body = NULL WHERE actor_id = :user_id AND kind = 'message'`. The row stays with its `actor_id` pseudonym, as a session row does (W10 decision 1); the partner sees a removed message, never the text. The in-memory `InMemoryErasureStore` in `tests/fakes.py:1396` gets the same clearing. Reactions hold no text and stay.

**Contracts:** `npm run generate -w @cotraining/contracts` rewrites `packages/contracts/openapi.json` and `src/schema.d.ts`; both are committed (AGENTS.md of the package); `check.mjs` step `contracts` fails when stale.

**Implementation impact (preview, not a plan).** Files the plan must list (all relative to the worktree):

- New source: `services/api/alembic/versions/0014_pair_chat.py`; `services/api/cotraining/domain/chat.py`; `services/api/cotraining/app/chat/__init__.py`, `model.py`, `commands.py`; `services/api/cotraining/adapters/db/chat.py`; `services/api/cotraining/http/chat.py`.
- Edited source: `services/api/cotraining/app/ports.py` (`ChatItemRecord`, `ChatStore`, `UnitOfWork.chat`); `services/api/cotraining/adapters/db/uow.py` (property `chat`); `services/api/cotraining/adapters/db/grants.py` (matrix entry and header text); `services/api/cotraining/adapters/db/erasure.py` (one statement); `services/api/cotraining/app/erasure/model.py` (map entry); `services/api/cotraining/composition.py` (`Container.chat`, `ChatService` in `build_container`); `services/api/cotraining/http/deps.py` (`require_timeline_member`); `services/api/cotraining/http/__init__.py` (router and docstring).
- Generated: `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts`.
- New tests: `services/api/tests/domain/test_chat.py`; `services/api/tests/app/chat_support.py`, `test_chat_commands.py`; `services/api/tests/db/test_chat_migration.py`, `test_chat_store.py`; `services/api/tests/http/test_chat_routes.py`, `test_timeline_membership.py`.
- Edited tests: `services/api/tests/db/support.py` (`HEAD_REVISION = "0014"`); `services/api/tests/fakes.py` (`InMemoryChatStore`, `FakeUnitOfWork.chat` and its snapshot/restore, chat clearing in the erasure fake); `services/api/tests/http/test_pact_membership.py` (`MEMBER_ROUTES`: the two pact-scoped routes); `services/api/tests/db/test_erasure_store.py` and `tests/app/test_erasure_commands.py` or `test_erasure_tick.py` (a chat body cleared, the partner's rows and the other pact's rows untouched, a held request clears nothing); `services/api/tests/app/test_stats_mapper.py` (the two new event types map to no fact, `:171`).
- Docs: `docs/DECISIONS.md` (the slice's own section, "W12a decisions (slice wp4b-pair-chat-api, 2026-12-30)", with its follow-ups); `services/api/AGENTS.md` (overview: the chat routes, `cotraining.app.chat`, migration 0014).
- No `apps/`, `scripts/spikes/`, `infra/` change; no new dependency; no new setting (`chat_message_max_chars` exists).

## Evidence

### Spec (platform repo, read-only; AgentFabrikken `delivery/cotraining/`)

- `SPEC.md:171` (AC-4.14): text, chat snaps, reactions, nudges and system items in one thread per pact, ordered by server time; limited to `chat_message_max_chars`; visible only to the pact's members; report and block on every message and snap (AC-9.1).
- `SPEC.md:304`: `timeline_items` "becomes the pair chat"; `kind` gains `message`, `chat_snap`, `session_started`, `snap_captured`, `session_ended`; adds `media_asset_id` and `reply_to_id`; "reactions and nudges stay as kinds. A comment is a `message`".
- `SPEC.md:327`: `GET /pacts/{id}/timeline` is the thread; `POST /pacts/{id}/timeline/messages`; `POST /timeline/{id}/reactions` unchanged; live updates through the realtime channel (out of scope, D10).
- `SPEC.md:383` (A8): one thread per pact, "not a second system; its route names keep `/timeline`". `SPEC.md:110` (AC-X7): a non-member gets 404 on every chat-scoped route, one test per route, enumerated from the OpenAPI schema. `SPEC.md:358`: `chat_message_max_chars` 500. `SPEC.md:220` (AC-9.1), `:341` (a chat message pushes like a comment; the push is a follow-up here).
- `BRIEF.md:245`: `timeline_items (pact_id, actor_id, kind, ref_id, body)`. `design/ARCHITECTURE.md:298`: "Event payloads carry ids, not names, emails or chat text (chat text lives in `timeline_items.body`, deletable)"; `:297`: erasure deletes or redacts "own `timeline_items` bodies". `design/ARCHITECTURE.md:167`: "Block or leave ends the partner's read access at once". `THREAT-MODEL.md:48` (T5) and `:59` (T11: chat floods, rate limits, a named follow-up here).
- `delivery/cotraining/decisions/2026-12-30-1.md` (D10): `wp4b-pair-chat-api` text-only over HTTP, D6 holds. `build/WAVE-PLAN.md:143`: its row, WP4, E4-11, AC-4.14, W11.

### Codebase (commit ea24027)

- Reports are a closed kind: `api/cotraining/domain/trust.py:5-7`, `:23-28`; `api/alembic/versions/0009_reports_blocks.py:65`; the widening is "a follow-up revision after the WP4 gate widens the CHECK and the enum together": `docs/DECISIONS.md` W10 item 1.
- The report resolver and the block-then-report path, which a chat target would copy: `api/cotraining/app/trust/commands.py:89-132` (`_blocked_from_pact`, `_session_pact`).
- The legal-hold adapter knows only users and planned sessions: `api/cotraining/adapters/legal_hold.py:2-14` ("a media_asset or any other kind is never held until the WP4 slice widens it"), `:30-37` and `:39-48` (the SQL); `ct_jobs` and `ct_erasure` read `legal_holds (released_at, subject_id, subject_kind)` only (`0010` header and grants).
- A block: `api/cotraining/app/pact/commands.py:409-467`; `blocked_between` is used by accept and renew: `:299`, `:522`; port `api/cotraining/app/ports.py:961`.
- Router membership guards: `api/cotraining/http/deps.py:93-98` (`require_member`: current member, 404), `:109-118` (`require_session_member`); the enumerating tests `api/tests/http/test_pact_membership.py:34-52` (`MEMBER_ROUTES`) and `tests/http/test_session_membership.py`.
- Command pattern, one event per command: `api/cotraining/app/trust/commands.py:136-239`; events carry ids and codes (`:61-67`).
- Erasure: map `api/cotraining/app/erasure/model.py:48-132`; the statements `api/cotraining/adapters/db/erasure.py:122-135` and `erase_user` `:240-265`; the guard test `api/tests/db/test_erasure_coverage.py:20-110` fails on an unmapped text column, user FK or unkeyed uuid; the erasure user-hold check `app/erasure/tick.py:105`.
- Grants: declared matrix `api/cotraining/adapters/db/grants.py` (header and entries `:503-523`), compared with the catalogs by `tests/db/test_grants.py`; revisions never import `cotraining` (`tests/test_alembic_revisions.py:35-45`).
- Head assertions: `api/tests/db/support.py:41` (`HEAD_REVISION = "0010"`), used by 25+ migration tests (grep).
- Unknown event types map to no fact: `api/cotraining/app/stats/mapper.py:10`.
- Contracts: `packages/contracts/AGENTS.md` (generate and commit both files; stale check in `check.mjs:110`).
- DB tests need compose Postgres on 4711 and skip when unreachable (`tests/db/conftest.py:4`); on 2026-12-30 the port answered from this machine.

### External

- None used. No library or service outside the existing stack is needed.

### Conventions Observed

- Vertical slice per feature: domain (pure) -> app service + model -> `ports.py` Protocol -> `adapters/db/<x>.py` over the unit of work's connection -> `http/<x>.py` router -> `composition.py` -> fakes in `tests/fakes.py` -> tests per layer (`tests/domain`, `tests/app`, `tests/db`, `tests/http`) - trust (`app/trust`, `adapters/db/trust.py`, `http/reports.py`) and stats.
- One 404 body for every refusal of a pact-, session- or chat-scoped route (`deps.NOT_FOUND`, AC-X7); a refused state is 409 with a stable code as `detail` (W4 decision 6).
- Request models forbid extra fields (`reports.py:ReportCreate`); free text has an explicit max length from `DEFAULTS` (`http/fields.py:62-67`).
- Migration style: expand only, literal role names, `_SCHEMA_CREATE_GRANT` around ownership, a downgrade guard that refuses while user rows exist, recovery path in the docstring (0009, 0010).
- A new table adds a grants-matrix entry and an erasure-map entry in the same slice, or two guard tests fail (`grants.py` header, `test_erasure_coverage.py`).
- Each slice adds a DECISIONS section "Wn decisions (slice <slug>, date)" with numbered items, and the follow-ups it names (`docs/DECISIONS.md:783`, `:832`).

## Alternatives Evaluated

### Alternative A: chat message as a report target in this slice

- Summary: widen `ck_reports_target_kind` and `ReportTargetKind` with `chat_message`; resolve a message to a pact in `ReportService` (member of the pact, not own, plus the block-then-report path of decision 19).
- Pros: AC-9.1 "report on every chat message" met at once; reuses `_session_pact`'s shape.
- Cons: the knock-on set is large, and part of it is unsafe if left out. (1) `SqlLegalHold` knows users and sessions only (`adapters/legal_hold.py:30-48`): a hold on a message would not defer its author's erasure, which would clear the held evidence (body = NULL), so the adapter's two SQL statements change, `ct_jobs` gains `SELECT (id, actor_id)` on the table, and `tests/test_legal_hold_seam.py` and the legal-hold store tests change. (2) The admin queue shows metadata only (W10 decision 10) and has no way to read a message: a report would be unreviewable until an admin read route with its own event exists (the media analogue, `report_media_viewed`, is already a named follow-up). (3) The 0014 CHECK widening needs its own downgrade guard on reports. (4) Files owned by other slices in the same wave (`trust.py`, `commands.py`, `legal_hold.py`) would be touched.
- Rejected because: not "a small, natural extension" (task wording); it is a self-contained follow-up slice `wp9-report-chat-message` after this one (Potential Next Research). Risk if rejected: none today, because no message report can exist, so no hold or erasure inconsistency can arise.

### Alternative B: chat text in `domain_events` payloads (no new table)

- Summary: store messages as events.
- Rejected because: ARCHITECTURE 7 (`ARCHITECTURE.md:298`) says event payloads carry ids, not chat text; the event log is append-only and the erasure trigger only removes payload keys (`0001`, DECISIONS W10 item 1), so a body could not be cleared by the 30-day erasure.

### Alternative C: separate `chat_messages` and `chat_reactions` tables

- Summary: two tables, joined at read time.
- Pros: tighter per-table CHECKs.
- Rejected because: SPEC A8 and the Brief want one thread with kinds (`SPEC.md:304`, `:383`); ordering messages and reactions (and later snaps, nudges, system items) in one thread would need a union and a shared sequence; the next slices would add a third and fourth table.

### Alternative D: reaction as a column or JSON on the message

- Rejected because: SPEC says reactions "stay as kinds" of the timeline (`SPEC.md:304`); a column cannot hold two members' reactions without JSON (a free-form personal column the erasure guard must classify) and cannot be ordered in the thread.

### Alternative E: reaction route nested under the pact (`/v1/pacts/{pact_id}/timeline/{item_id}/reactions`)

- Pros: the existing `require_member` and the existing enumerating test cover it; no new dependency.
- Rejected (as a recommendation, David may choose it) because: `SPEC.md:327` says `POST /timeline/{id}/reactions` unchanged; the cost of the spec path is one dependency and one enumerating test (`test_timeline_membership.py`), both copies of the session pattern.

## Open Decisions for the User

1. **Chat message as a report target - recommended: named follow-up `wp9-report-chat-message`.** Options: (a) defer (recommended; see Alternative A: legal-hold adapter, `ct_jobs` grant, admin read of text, three files of other slices); (b) include now (adds about 8 files and an admin read route; a plan can be written on request). Until it lands AC-9.1 for chat messages is open; the block (pair-level) already works on the chat's pact.
2. **Route for reactions - recommended: the spec path `POST /v1/timeline/{item_id}/reactions`** (Alternative E is the nested path).
3. **When may a member write - recommended: pact `pending`, `active` or `paused`, both members current, no block.** Alternative: `active` and `paused` only (a pending pact has no second signature yet). SPEC is silent; pending allows "say hi" after the invite is accepted.
4. **Reaction codes - recommended: `thumbs_up`, `strong`, `clap`, `heart`, stored as a closed CHECK and enum, rendered by the mobile slice as drawn marks (the design system has no emoji, UX-SPEC.md:222).** David or the design owner may replace the list; a later revision widens the CHECK.
5. **Reading an ended pact's chat - recommended: a remaining current member who is not in a block may read the history; write answers 409 `chat_closed`.** Alternative: 404 once the pact is terminal.
6. **Data export carries the user's own messages - recommended: named follow-up** (the export builder, its README text, and the determinism tests belong to the erasure/export slice; the chat is empty before real users). Say so in the DECISIONS section.
7. **Message rate limit (THREAT-MODEL T11) and a client idempotency key (UX-SPEC.md:151, "Not sent. Retry")**: both named follow-ups; neither is in AC-4.14. A retry after a lost response currently posts a duplicate; adding a nullable `client_id` column later is an expand-only revision.
8. **Landing order.** The slice shares edit points with parallel W12a slices that also reserve revisions: `api/tests/db/support.py:41` (`HEAD_REVISION`), `api/cotraining/app/ports.py` (`UnitOfWork`), `api/tests/fakes.py` (`FakeUnitOfWork`), `api/cotraining/composition.py` (`Container`), `api/cotraining/http/__init__.py`, `api/cotraining/adapters/db/grants.py`, `docs/DECISIONS.md`, `packages/contracts/*` (regenerate after each rebase) and `tests/http/test_pact_membership.py` (`MEMBER_ROUTES`). Expect textual conflicts at landing and a re-pointed `down_revision`; the implement phase should keep each edit one block, appended at the end of its list. Migration-grade merges of two additions to one list are `rebased` for the review seal; a hand-resolved line is an `integration-edit` and costs a re-review (rpi-conventions).

## Potential Next Research

- `wp9-report-chat-message` - Reason: closes AC-9.1 for chat; needs the legal-hold adapter, an admin read route with an event, and the enum and CHECK widening. Reference: Alternative A; `api/cotraining/adapters/legal_hold.py:2-14`.
- Chat snaps, nudges, system items, replies and the realtime `chat.item` frame (after the WP4 gate) - Reason: widen `kind`, add `media_asset_id` and `reply_to_id`; snaps go through the media job. Reference: `SPEC.md:304`, `ARCHITECTURE.md:163`.
- Push for a chat message through the outbox (`Trigger.chat_message` exists, `api/cotraining/domain/push_copy.py:60`, `:391`) - Reason: owned by `wp7-triggers-nudges`; quiet hours AC-7.3; no chat body in the payload (UX-SPEC.md:220).
- Chat in the data export and chat retention after a pact ends - Reason: AC-9.2 and RETENTION.md. Reference: `api/cotraining/app/export/builder.py`.
- Rate limit on send (T11) and an idempotency key - Reason: see Open Decisions 7.
- Operational note for the implement and review phases: the API's DB tests share the compose Postgres with parallel slices; SQLSTATE XX000 on `ct_owner` or a lock error is a concurrent run: wait a minute and rerun, and note it.
