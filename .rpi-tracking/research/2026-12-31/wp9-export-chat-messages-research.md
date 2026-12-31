<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-export-chat-messages | agent: research:wp9-export-chat-messages -->
# Research: the data export covers the pair chat and nudges

**Commit:** 71619bb5fb671da35c34cd08c58e3f460a0e5015
**Branch:** run/wp9-export-chat-messages
**Repo:** cotraining (worktree C:/dev/af-wt/wp9-export-chat-messages)
**Date:** 2026-12-31

Slice `wp9-export-chat-messages` (W12n, pipeline cotraining, decisions cotraining-D9 and D10). The user's data export (`POST /v1/me/export`) was built in W10 before the W12a slices added `timeline_items` (revision 0014, pair chat) and `partner_nudges` (revision 0013). `docs/DECISIONS.md:1058` item 13 names "the user's own messages in the data export ... must land before any real user" as an accepted follow-up. This research establishes what the export reads today, what shape it takes, which grants it needs, and how a coverage test can fail when a personal-data table is neither exported nor excused.

Repo note: `CLAUDE.md` exists in the worktree; build and test commands are taken from it (`node scripts/check.mjs`, `uv run --directory services/api pytest`). Paths below are relative to `services/api/` unless they start with `docs/`.

## Scope and Success Criteria

- Scope in: the export builder and store (`cotraining/app/export/builder.py`, `cotraining/adapters/db/export.py`), the user's own chat messages and reactions and the nudges they sent and received, a coverage test over `PERSONAL_DATA_MAP`, DECISIONS section, AGENTS.md/README text of the export, tests (unit and `tests/db`). Out: `apps/`, `scripts/spikes/`, `infra/`, snaps and media, push, realtime, the partner's message text, a report target for chat (`wp9-report-chat-message`).
- Assumptions:
  - The task's "AC-9.3 data export coverage" is DECISIONS item 13's label. In the binding SPEC, AC-9.2 is the export and deletion (`SPEC.md:221` in the platform repo) and AC-9.3 is media retention (`SPEC.md:222`). The slice names itself "AC-9.3" in commit text; the DECISIONS section should say "AC-9.2 (export; item 13 of wp4b-pair-chat-api calls it AC-9.3)".
  - The export keeps its one-zip, built-in-the-request shape (W10 item 3); only groups are added.
  - Unattended: choices below are taken on the recommendations; David may override.
- Success criteria for this research:
  - The planner can write every file path without re-investigating the export, the grants or the coverage guard.
  - The selected approach is supported by cited evidence, including the finding that no migration is needed.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-export-chat-messages --repo C:/dev/af-wt/wp9-export-chat-messages --term partner_nudges --term "export chat" --term PERSONAL_DATA_MAP` returned hits only on related work, all dispositioned as related, none the same change: 67bdffe (wp7-triggers-nudges, adds `partner_nudges`), fc3248e (wp4b-pair-chat-api, adds `timeline_items`, states the export as a follow-up), d13173a (wp9-erasure-export-retention, the existing export), the union review logs 71619bb and daa305f. No branch or worktree named for this slice other than the current one.
- Task kind: change - STAGE-INPUT `taskKind` is `change`: it extends an existing feature (the export) and a guard test.
- Premise: CONFIRMED - (1) the export leaves chat and nudges out: `cotraining/adapters/db/export.py:24-97` lists eleven groups and none reads `timeline_items` or `partner_nudges`; `cotraining/app/export/builder.py:25-34` `GROUPS` has eight files, no chat or nudges; `docs/DECISIONS.md:1068` says "The export still leaves chat messages out: the follow-up of item 13, not a defect". (2) `ct_api` already holds SELECT on both tables: `alembic/versions/0013_partner_nudges.py:69` `GRANT SELECT, INSERT ON partner_nudges TO ct_api`; `alembic/versions/0014_pair_chat.py:100` `GRANT SELECT, INSERT ON timeline_items TO ct_api` (whole table, `body` included), mirrored in `cotraining/adapters/db/grants.py:562-570`. (3) No export coverage test exists: `tests/db/test_erasure_coverage.py` guards the erasure map only, and `grep -rn PERSONAL_DATA_MAP` finds no export user (only erasure files and `ports.py:1223`). (4) The head is 0014 (`tests/db/support.py:46`; `alembic/versions/` ends at `0014_pair_chat.py`).

## Research Questions

1. What does the export read today, who runs it, and how is the zip shaped?
2. What does the spec say about an export's content for chat and nudges, and about the partner's message text?
3. Which role reads the data, and does it need a new grant or a migration?
4. How should a coverage test fail on a personal-data table the export ignores?
5. What touches the zip's file list (README, tests, docs, mobile, contracts)?

## Selected Approach

Add two export groups, `chat` and `nudges`, read as `ct_api` with the existing grants and no migration; add a declared export-coverage registry beside the store and a pure test over `PERSONAL_DATA_MAP`.

**Rationale:** The export runs as `ct_api` (`adapters/db/export.py:3`), which already has table-wide SELECT on both new tables (0013:69, 0014:100), so least privilege is already met by the existing grants and no revision 0016 is needed; HEAD_REVISION stays 0014 and the parallel `wp4-session-start-draw-r3` (0015 on 0014) has nothing to re-point. The store already appends one SQL per row kind to `_GROUPS` (`export.py:24-97`), the builder writes one JSON file per name in `GROUPS` (`builder.py:25-34`, `:96-99`), and the partner-id redaction (`builder.py:50-56`) plus the `created_by_me` convention (`export.py:47`, `:80`) already handle "own data only, partner as `partner`". The SPEC is silent on the partner's message text, so it is left out and marked VERIFY.

**Pattern reference:** `cotraining/adapters/db/export.py:76-87` (a group entry with `owed_by_me` instead of a partner id); `tests/db/test_erasure_coverage.py:84-97` (a map-versus-catalog guard with named negative controls).

**Shape (preview, not a plan):**

- `chat` group (file `chat.json`), two record kinds, only rows where `actor_id = :user_id`:
  - `chat_message`: `id, pact_id, seq, body, created_at` (the user's own text; `body` is NULL after erasure, but an erased user cannot export, `DECISIONS` W10 item 14 A1).
  - `chat_reaction`: `id, pact_id, ref_id (the message reacted to), reaction, created_at`. `ref_id` is an item id, not a person or text, so the partner's message text stays out. Order by `seq`.
- `nudges` group (file `nudges.json`): one `nudge` kind over `partner_nudges WHERE sender_id = :user_id OR recipient_id = :user_id`, columns `id, pact_id, kind, session_id, local_day, created_at` and `(sender_id = :user_id) AS sent_by_me`, no sender or recipient id, order by `created_at, id`. A nudge is a code (`nudge`, `call_out`), never text (`0013:56`).
- Not included: reactions the partner put on the user's messages and the partner's messages (the partner's personal data; the SPEC does not grant them). Marked VERIFY for David.
- `GROUPS` gains `"chat"` and `"nudges"` after `"game"` and before `"events"` or at the end; the README lists the two files and states that the partner's messages and reactions are not part of the export.
- Coverage registry: a constant beside the store that gives, for each table of `PERSONAL_DATA_MAP`, either the export group that reads it or a reason it is not exported. The test fails on a table with neither, on a registry entry for a table no longer in the map, on an entry that claims a group the builder has no file for, and on a table claimed as exported whose name does not appear in any group's SQL.

**Implementation impact (files the plan lists):**

- `cotraining/adapters/db/export.py` (two `_GROUPS` entries; the registry)
- `cotraining/app/export/builder.py` (`GROUPS`, `README`)
- `tests/app/test_export_builder.py` (the file list is derived from `GROUPS`, so it adapts; add chat and nudges rows to `_data`)
- `tests/db/test_export_store.py` (the user's messages, reactions and both-direction nudges appear, no partner id and no partner text; erasure of A leaves B's export free of A's text is already covered by erasure tests)
- `tests/db/test_export_coverage.py` or `tests/app/test_export_coverage.py` (new; see Q4)
- `docs/DECISIONS.md` (a "W12n decisions (slice wp9-export-chat-messages, 2026-12-31)" section), `services/api/AGENTS.md` export bullet (line 114), possibly `docs/legal` and `docs/STORE-METADATA.md` only if they enumerate export files (grep found no file list there).
- No migration, no change to `tests/db/support.py`, `alembic/`, `grants.py`.

## Evidence

### Codebase

- `cotraining/adapters/db/export.py:1-9` - the store runs as `ct_api`; every group reads only the user's own rows; a partner appears only by id which the builder replaces; events come through `ct_export_events(:user_id)` so `ct_api` keeps no SELECT on `domain_events`.
- `cotraining/adapters/db/export.py:24-97` - `_GROUPS`: tuples `(group, kind, sql)` for sign_in, devices, pacts, planning (three kinds), checkins, game (three kinds), events. No chat, no nudges.
- `cotraining/adapters/db/export.py:47`, `:80-84` - `(p.created_by = :user_id) AS created_by_me` and `owed_by_me`: the convention for saying a direction without naming the partner.
- `cotraining/adapters/db/export.py:98-101` - `_PARTNERS`: every other member of a pact the user belongs to (`pact_members`, including members who left); these ids become `others`.
- `cotraining/adapters/db/export.py:113-123` - `_bound` binds `:user_id` as uuid and `:user_text` as text; a new group needs only `:user_id`.
- `cotraining/adapters/db/export.py:174-190` - `export_data` loops `_GROUPS`, `groups.setdefault(group, []).extend(...)`, so two kinds can share one group (as planning does).
- `cotraining/app/export/builder.py:25-34` - `GROUPS` (eight names, file order); `:36-49` README text listing each file; `:50-56` `_redact` replaces any string equal to a partner id with `"partner"`; `:96-99` one `<group>.json` per `GROUPS` entry from `data.groups.get(group, ())`.
- `cotraining/app/ports.py:1132-1139` - `ExportData(user_id, groups, others)`; `ports.py:1237` the `export_data` port. Neither changes.
- `tests/app/test_export_builder.py:51` - the member list is `["README.txt", *(f"{group}.json" for group in GROUPS)]`, so a new group needs no edit there; `:60-61` uses `profile.json` and `devices.json`.
- `tests/db/test_export_store.py:36-77` - the db test reads the zip as A and asserts no partner id and no `NAME_B`; the scenario comes from `tests/db/test_erasure_store.py:90`.
- `cotraining/app/erasure/model.py:48-139` - `PERSONAL_DATA_MAP` has 28 tables; the last two entries are `partner_nudges` (`:136`) and `timeline_items` (`:142`); `NOT_A_USER_ID` at `:147`.
- `alembic/versions/0014_pair_chat.py:47-67` - `timeline_items` columns: `id, seq, pact_id, actor_id, kind('message'|'reaction'), ref_id, body, reaction, created_at`; `:99-104` grants: `ct_api` SELECT, INSERT; `ct_readonly` every column but `body`; `ct_erasure` SELECT `(actor_id, kind)` and UPDATE `(body)`.
- `alembic/versions/0013_partner_nudges.py:47-59` - `partner_nudges` columns `id, pact_id, sender_id, recipient_id, kind('nudge'|'call_out'), session_id, local_day, created_at`; `:68-70` `ct_api` SELECT, INSERT, `ct_readonly` SELECT; no `ct_erasure` privilege.
- `cotraining/adapters/db/grants.py:562-576` - the declared matrix the same; `tests/db/test_grants.py` compares it to the database.
- `tests/db/support.py:46` - `HEAD_REVISION = "0014"`; `alembic/versions/` lists 0001-0010, 0012, 0013, 0014 (no 0011, no 0015).
- `tests/db/test_erasure_coverage.py:84-97` and `:100-110`, `:112-120` - the existing guard shape: schema set minus mapped set, a named negative control that removes one entry and expects exactly that column reported.
- `docs/DECISIONS.md:1058` item 13 - "the user's own messages in the data export (AC-9.3; accepted follow-up, round-0 RT14; **must land before any real user**)"; `:1068` and `:1072` repeat it; `docs/DECISIONS.md:838` item 3 of W10 states the export's shape and that the file is the user's only.
- Platform repo `delivery/cotraining/SPEC.md:221-222` - AC-9.2 is the export; AC-9.3 retention; `SPEC.md:171` AC-4.14 says the chat is "visible only to the pact's members". A grep of the SPEC, `design/*.md`, `RETENTION.md`, `THREAT-MODEL.md` and `DATA-MAP.md` for export together with chat, message, nudge, partner or timeline found no sentence that says whether an export holds the partner's messages.

### External

- None. No external service or document is involved. No new dependency.

### Conventions Observed

- One group per file, several record kinds per group via `record` key (`_row`, `export.py:~141`) - `export.py:50-72` (planning), `:76-92` (game).
- A direction is a boolean from the user's perspective, never the partner's id - `export.py:47`, `:80`.
- Frozen migration history and no migration unless a privilege is missing - `0014` docstring, `grants.py` header.
- Coverage guards read a registry, fail with the name of the missing item, and carry a negative control - `tests/db/test_erasure_coverage.py:84-120`.
- Tests that parse source text fold CRLF first (memory: worktree LF, main CRLF); relevant only if the registry test reads `export.py` text.

## Alternatives Evaluated

### Alternative A: a migration granting `ct_export` or column-level SELECT for the export

- Summary: a new revision 0016 (down_revision 0014) with a dedicated export role or a column grant on `body`.
- Pros: exact column privileges per reader.
- Cons: `ct_api` already holds table SELECT on both tables (0013:69, 0014:100) and runs the export (`export.py:3`); narrowing it would break the chat routes that read the same table as `ct_api`. A new revision also forces `HEAD_REVISION` and re-pointing with `wp4-session-start-draw-r3`.
- Rejected because: no privilege is missing; the task allows a migration only if one is needed.

### Alternative B: put chat and nudges into the existing `events` or `game` group

- Summary: no new files, rows appended to an existing group.
- Pros: no README or file-list change.
- Cons: `events.json` is the user's actor events from `ct_export_events`; mixing record kinds of a different origin muddies the one-file-per-group README and the "what is in each file" promise (`builder.py:36-49`).
- Rejected because: separate named files match the convention and let the README say what is and is not in them.

### Alternative C: include the partner's messages in the thread (full conversation export)

- Summary: export every `timeline_items` row of the user's pacts, partner text redacted to ids only or included.
- Pros: a readable conversation.
- Cons: the partner's text is the partner's personal data and nobody has granted it; AC-4.14 limits visibility to the pact's members, not export; the W10 export promise is "the user's own data" (`export.py:3`).
- Rejected because: the task says only the requester's own data, and where the spec is silent mark VERIFY and leave out. Kept as an open decision.

### Alternative D: a catalog-driven coverage test that parses the SQL for table names only

- Summary: the test extracts `FROM`/`JOIN` table names from `_GROUPS` and requires every `PERSONAL_DATA_MAP` table be there or excused.
- Pros: nothing to declare.
- Cons: `FROM ct_export_events(...)` reads `domain_events` indirectly; `users` is read by `_USER`, outside `_GROUPS`; a regex over SQL is fragile.
- Rejected as the sole mechanism: use an explicit registry (table to group or reason) and check the claimed tables against the SQL text as a second assertion. This is the selected approach's test.

## Open Decisions for the User

- The partner's chat text and reactions on the user's messages — options: leave out (recommended; the spec is silent and it is the partner's data), or include. VERIFY (David, and counsel with `docs/legal/QUESTIONS-FOR-COUNSEL.md`). The slice leaves them out.
- A received nudge in the user's export — it is the partner's act toward the user, carrying only a code, a day and a session id. Recommended: include with `sent_by_me` false (the task names nudges "sent and received"); VERIFY (David) that a received nudge counts as the user's personal data.
- Export file names `chat.json` and `nudges.json` — recommended; alternative a single `chat.json` holding nudges too. A name is not a contract yet (no client reads the zip's files; `docs/DECISIONS.md:986-989` mobile slice only downloads the zip).
- Reason text for each table not exported (refresh_tokens, magic_links, invites, notification_outbox, erasure_requests, data_exports, reports, blocks, legal_holds and others): the research proposes reasons (a credential, a delivery queue, an admin or safety record, a derived or internal row), but whether a user's reports and blocks should be in an export is a separate question. VERIFY (David); listed as excused with reasons now, an export of them is a named follow-up.
- Label: the slice and its DECISIONS section cite AC-9.2 (export), with item 13's "AC-9.3" noted. Recommended; no action needed from David unless he wants the SPEC amended.

## Potential Next Research

- `wp9-report-chat-message` — Reason: AC-9.1 is open for chat messages; widening the report target touches a `ct_jobs` grant. Reference: `docs/DECISIONS.md:1058` item 12.
- Export of the user's own reports and blocks — Reason: they are personal data excused in the registry. Reference: `cotraining/app/erasure/model.py:101-123`.
- Moving the zip build into the media job with the 5-minute link — Reason: W10 named follow-up (WP4, D6). Reference: `docs/DECISIONS.md:848` item 13.
- Retention of chat bodies after a pact ends — Reason: item 13 follow-up; affects what an export of an ended pact holds. Reference: `docs/DECISIONS.md:1058`.
- Sibling slice `wp4-session-start-draw-r3` (0015) is parallel; because this slice adds no revision, nothing re-points. If the plan finds a column grant needed after all, revision 0016 with `down_revision` 0014 and `HEAD_REVISION` 0016 is the task's stated fallback.
