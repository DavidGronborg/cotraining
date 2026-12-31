<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-export-chat-messages | agent: plan:wp9-export-chat-messages -->
# Implementation Plan: the data export covers the pair chat and nudges

**Research:** `.rpi-tracking/research/2026-12-31/wp9-export-chat-messages-research.md`
**Date:** 2026-12-31
**Task kind:** change - extends the existing W10 export (AC-9.2) with two groups and adds an export-coverage guard
Recurrence verdict: DOWN - the class "a personal-data table the export silently ignores" goes down because a declared export-coverage registry beside the store, checked by a pure test against every table of PERSONAL_DATA_MAP, fails the build when a later slice adds a mapped table without exporting it or naming why not

Repo note: the worktree `C:/dev/af-wt/wp9-export-chat-messages` (cotraining, branch `run/wp9-export-chat-messages`, base 71619bb) has its own `CLAUDE.md`; every command below comes from it (`node scripts/check.mjs`, `uv run --directory services/api ...`). Paths are relative to the worktree root. Unattended run: no `Agent` tool, so research verification was done in this agent's own context (read `export.py`, `builder.py`, `erasure/model.py`, `tests/db/test_export_store.py`, `tests/app/test_export_builder.py`, `tests/db/test_erasure_coverage.py`, `tests/db/test_chat_store.py`, `adapters/db/nudges.py`, `tests/fakes.py:1547-1580`); every cited finding held at 71619bb.

## Overview

Add `chat` (the user's own messages and reactions from `timeline_items`) and `nudges` (nudges and call-outs the user sent or received, from `partner_nudges`) to the data export, read as `ct_api` with its existing grants and no migration, and add an export-coverage registry plus a pure test that fails on any `PERSONAL_DATA_MAP` table neither exported nor excused with a reason.

## Objectives

### User Requirements

- "the user's data export (services/api/cotraining/app/export/, adapters/db/export.py) includes the personal data the W12a slices added: the user's own pair chat messages and reactions (timeline_items where they are the actor) and the nudges they sent and received (partner_nudges)" — Source: STAGE-INPUT `task`
- "only what is the requester's own personal data; the partner's message text is included only if the spec says so, otherwise mark VERIFY for David and leave it out" — Source: STAGE-INPUT `task`; research §Evidence (SPEC silent, `SPEC.md:221-222`, `:171`)
- "Extend the export coverage test so that a table holding a user key in PERSONAL_DATA_MAP that the export ignores fails the test, unless it is listed with a reason" — Source: STAGE-INPUT `task`
- "ct_erasure or the export role gets least-privilege SELECT on the columns it reads, in a migration only if one is needed: revision 0016 with down_revision 0014 and HEAD_REVISION 0016" — Source: STAGE-INPUT `task`; resolved by research §Selected Approach: no privilege is missing, so no migration
- "Add the slice's own DECISIONS section" — Source: STAGE-INPUT `task`
- "The plan must list every file it writes, tests and tests/db included. No new dependency." — Source: STAGE-INPUT `task`
- "node scripts/check.mjs exits 0 with the slice staged" — Source: STAGE-INPUT `task` (Verification)
- Bounds D6: no camera, media, push or realtime I/O; synthetic data only; no secrets; no deploy, az, gh or eas call; no git remote; no edit to `apps/`, `scripts/spikes/`, `infra/` — Source: STAGE-INPUT `task`

### Derived Objectives

- The export names no partner: no partner user id, no partner message text, no partner reaction; a direction is a boolean from the user's side (`sent_by_me`) — Derived from: research §Conventions Observed (`export.py:44`, `:94`); `builder.py:50-57`
- The zip README lists `chat.json` and `nudges.json` and says the partner's messages and reactions are not in the export — Derived from: research §Selected Approach; `builder.py:33-47`
- A README that omits a group's file fails a test, so the next group cannot ship undocumented — Derived from: the recurrence verdict (same class, the README half)
- `services/api/AGENTS.md` states the new rule (a new `PERSONAL_DATA_MAP` table needs an export registry entry) beside the existing erasure rule — Derived from: CLAUDE.md non-negotiable 7 (docs ship with the code); `services/api/AGENTS.md:114`
- `HEAD_REVISION` stays `"0014"`; nothing under `alembic/`, `grants.py`, `tests/db/support.py` changes, so the parallel `wp4-session-start-draw-r3` (0015 on 0014) needs no re-point — Derived from: research §Selected Approach, §Alternatives A

## Root Cause and Fix

N/A - change: an existing feature is extended to two tables added after it shipped; no defect (`docs/DECISIONS.md:1068` "not a defect").

## Context

### Files this plan touches

- `services/api/cotraining/adapters/db/export.py` — modify: three `_GROUPS` entries (`chat` x2, `nudges`), the registry `EXPORTED` and `NOT_EXPORTED`, and the public `EXPORT_READS`; module docstring
- `services/api/cotraining/app/export/builder.py` — modify: `GROUPS` gains `"chat"` and `"nudges"`; `README` lists both files and the partner exclusion
- `services/api/tests/test_export_coverage.py` — add: the pure export-coverage guard and its negative controls (no database)
- `services/api/tests/app/test_export_builder.py` — modify: `_data()` gains `chat` and `nudges` rows; a new README test
- `services/api/tests/db/test_export_store.py` — modify: one new test, the user's chat and nudges in the zip as `ct_api`, no partner text or id
- `services/api/AGENTS.md` — modify: the export bullet in "Erasure, export and retention" (line 114)
- `docs/DECISIONS.md` — modify: a new section `## W12n decisions (slice wp9-export-chat-messages, 2026-12-31)` inserted before `## David's decisions` (line 1074)
- `.rpi-tracking/changes/2026-12-31/wp9-export-chat-messages-changes.md` — add (by Implement: its changes log)
- Read-only reference: `services/api/cotraining/app/erasure/model.py` (`PERSONAL_DATA_MAP`, 25 tables at 71619bb), `services/api/alembic/versions/0013_partner_nudges.py`, `services/api/alembic/versions/0014_pair_chat.py`, `services/api/cotraining/adapters/db/grants.py:562-576`, `services/api/cotraining/adapters/db/nudges.py`, `services/api/cotraining/app/ports.py` (`NudgeRecord`, `ChatStore.insert_message`, `insert_reaction`), `services/api/tests/db/test_erasure_store.py` (`scenario`, `NAME_A`, `NAME_B`), `services/api/tests/db/test_chat_store.py` (insert pattern), `services/api/tests/db/test_erasure_coverage.py` (guard shape), `services/api/tests/fakes.py:1547-1580` (`InMemoryExportStore`, unchanged: it serves whatever a test puts in `extra`)

Not touched: `services/api/alembic/**`, `services/api/cotraining/adapters/db/grants.py`, `services/api/tests/db/support.py`, `services/api/cotraining/app/ports.py`, `services/api/tests/fakes.py`, `docs/legal/**` (no file enumerates the export's files; `privacy-policy.en.md:231` names only the route), `apps/`, `scripts/spikes/`, `infra/`, `packages/contracts/` (the zip's files are no contract; the mobile app only downloads the zip, `docs/DECISIONS.md:986-989`).

Verification artefacts: none. No snapshot, golden directory, generated fixture or lockfile is rewritten (`uv.lock` and `package-lock.json` unchanged: no new dependency).

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (worktree root) — commands, bounds, synthetic data only
- `services/api/AGENTS.md` — SQLAlchemy only under `cotraining.adapters`; `cotraining.app` imports none (the registry therefore lives in the adapter, and the builder never imports it)
- `docs/DECISIONS.md` section format — `## W<wave> decisions (slice <slug>, <date>)` with numbered items, VERIFY markers for David
- ruff (`E, F, W, I, B, UP, S`), `ruff format`, mypy strict — on every Python file touched; constant SQL strings carry no f-string (no S608 noqa needed)
- `python -m tools.scan` — clock/random guard (AC-X4) and the literal scan (AC-X1): test data uses the existing synthetic markers (`text-synthetic-...`, `user-synthetic-...`); no wall-clock call in tests (use `rig.clock`)

### External dependencies

- None new. PostgreSQL in `cotraining-postgres-1` (compose) for `tests/db`, as today.

## Adjacent Code

- `services/api/cotraining/adapters/db/export.py:105-108` `_PARTNERS` — reads every other member of the user's pacts; these ids become `others`, which the builder replaces with `"partner"`. Unchanged: the new groups select no sender, recipient or actor column, so they carry no partner id to replace; the redaction stays as the second line of defence.
- `services/api/cotraining/app/export/builder.py:50-57` `_redact` — replaces any string equal to a partner id. Unchanged.
- `services/api/cotraining/adapters/db/chat.py` (`SqlChatStore`, ct_api) and `adapters/db/nudges.py` (`SqlNudgeStore`, ct_api) — read and insert the same tables under the same role. Unchanged: they are why `ct_api` keeps table-wide SELECT (narrowing it to columns would break them; research §Alternative A).
- `services/api/cotraining/adapters/db/erasure.py` — clears `timeline_items.body` of an erased user as `ct_erasure`. Unchanged: an erased or erasing user cannot export (sign-in and every authenticated route refuse a user with `erasure_requested_at`, `services/api/AGENTS.md:114`), so the export never meets a cleared body of its own requester.
- `services/api/tests/fakes.py:1547` `InMemoryExportStore` — app-level fake; serves `extra`. Unchanged: the app tests of the export service do not depend on the group list.
- `services/api/tests/db/test_erasure_coverage.py` — the erasure guard over catalogs. Unchanged; the new guard is its export twin over the map, not over catalogs (the erasure guard already keeps the map equal to the schema).

## Simplest Version Considered

The smallest change: three SQL entries in `_GROUPS` and two names in `GROUPS`, plus one db test. That meets "the export includes chat and nudges" but not "a table the export ignores fails the test": nothing would stop the next W-wave table from being left out again, which is exactly how this follow-up arose (`docs/DECISIONS.md:1058` item 13). This plan adds the registry and a pure guard (required by the task), and one README test (cheap; the same class). It adds no migration, no new role and no port change.

## Implementation Checklist

### [ ] Phase 1: The export reads chat and nudges

<!-- parallelizable: false -->

- [ ] Step 1.1: Append three entries to `_GROUPS` in `services/api/cotraining/adapters/db/export.py`, after the `("game", "forfeit", ...)` entry (line 97) and before `("events", ...)` (line 98), with exactly this SQL:
  - `("chat", "chat_message", "SELECT id, pact_id, seq, body, created_at FROM timeline_items WHERE actor_id = :user_id AND kind = 'message' ORDER BY seq")`
  - `("chat", "chat_reaction", "SELECT id, pact_id, seq, ref_id, reaction, created_at FROM timeline_items WHERE actor_id = :user_id AND kind = 'reaction' ORDER BY seq")`
  - `("nudges", "nudge", "SELECT id, pact_id, kind, session_id, local_day, (sender_id = :user_id) AS sent_by_me, created_at FROM partner_nudges WHERE sender_id = :user_id OR recipient_id = :user_id ORDER BY created_at, id")`
  - Split each string across lines as the existing entries do (line length). No `actor_id`, `sender_id` or `recipient_id` in any select list.
  - Why: user requirement (own messages and reactions; nudges sent and received); research §Selected Approach "Shape"; convention `export.py:94` (`owed_by_me`).
  - Success: `export_data` returns `groups["chat"]` and `groups["nudges"]`; a reaction's `ref_id` is an item id, never text.
  - Validation: `uv run --directory services/api mypy` and the db test of Step 3.3.
- [ ] Step 1.2: Add, after `_GROUPS` in `services/api/cotraining/adapters/db/export.py`, the coverage registry, typed `Mapping`:
  - `EXPORTED: Mapping[str, tuple[str, str]]` — table -> (export group, the name the group's SQL reads it by). Entries: `users` -> (`profile`, `users`); `domain_events` -> (`events`, `ct_export_events`); `auth_identities` -> (`sign_in`, same); `devices` -> (`devices`, same); `pacts` -> (`pacts`, same); `pact_members` -> (`pacts`, same); `pact_weeks` -> (`planning`, same); `week_plans` -> (`planning`, same); `planned_sessions` -> (`planning`, same); `reschedule_requests` -> (`planning`, same); `xp_entries` -> (`game`, same); `badge_awards` -> (`game`, same); `forfeit_entries` -> (`game`, same); `timeline_items` -> (`chat`, same); `partner_nudges` -> (`nudges`, same).
  - `NOT_EXPORTED: Mapping[str, str]` — table -> reason, one line each: `refresh_tokens` ("a sign-in credential (a token hash), never handed out"); `magic_links` ("a short-lived sign-in credential keyed by the address, which profile.json already holds"); `invites` ("a one-time code hash; an accepted invite is the membership in pacts.json"); `notification_outbox` ("a delivery queue pruned after sending; its text is derived from rows the export holds"); `game_facts` ("the projector's input; its results are game.json and checkins.json (VERIFY David)"); `erasure_requests` ("an open request refuses every authenticated route, so no export can see one"); `data_exports` ("the export's own bookkeeping, read through GET /v1/me/exports/{export_id}"); `reports` ("a safety record; whether a user's own reports belong in the export is open (VERIFY David, named follow-up)"); `blocks` ("a safety record; open as reports (VERIFY David, named follow-up)"); `legal_holds` ("an admin's freeze, not the user's data (VERIFY David)").
  - `EXPORT_READS: Mapping[str, str]` — group -> every SQL text the store runs for it, joined with a newline, built from `_USER` (as `profile`) and `_GROUPS`; public so the test needs no private import.
  - A comment above the registry: a new table in `PERSONAL_DATA_MAP` gets an entry in exactly one of the two, or `tests/test_export_coverage.py` fails. Extend the module docstring with one sentence on chat and nudges and the registry.
  - Why: user requirement (coverage, "unless it is listed with a reason"); research §Selected Approach "Coverage registry", §Alternative D (explicit registry plus SQL cross-check; `domain_events` is read through `ct_export_events`, `users` through `_USER`).
  - Success: the two registries' keys are disjoint and their union equals `set(PERSONAL_DATA_MAP)` (25 tables at 71619bb; if the count differs, cover every key the map has, and say so in the changes log).
  - Validation: Step 2.1's test.
- [ ] Step 1.3: In `services/api/cotraining/app/export/builder.py`, set `GROUPS` to `("profile", "sign_in", "devices", "pacts", "planning", "checkins", "game", "chat", "nudges", "events")` and add two README lines after `game.json`: `- chat.json: the messages you wrote in your pacts' chats and the reactions you gave` and `- nudges.json: the nudges and call-outs you sent and received (sent_by_me says which)`. Replace the closing paragraph with: `Your pact partner's identifiers are shown as "partner". Your partner's messages and reactions are your partner's data and are not part of this export. Snaps are not part of this export yet.`
  - Why: user requirement (partner text left out, VERIFY); research §Selected Approach; `builder.py:87-89` writes one file per `GROUPS` name.
  - Success: the zip has `chat.json` and `nudges.json` between `game.json` and `events.json`.
  - Validation: `uv run --directory services/api pytest tests/app/test_export_builder.py`.

### [ ] Phase 2: The coverage guard

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `services/api/tests/test_export_coverage.py` (pure; no database), docstring citing this slice and AC-9.2. Contents:
  - A pure function `export_gaps(tables, exported, excused, groups, reads) -> list[str]` returning one message per problem, sorted: a map table in neither registry (`"<table>: not exported and no reason"`); a table in both; a registry key that is not a map table; an `EXPORTED` group not in the builder's `GROUPS`; an `EXPORTED` read-name that does not occur as a whole word (`re.search(rf"\b{re.escape(name)}\b", sql)`) in `reads[group]`; a `NOT_EXPORTED` reason that is blank.
  - `test_every_personal_data_table_is_exported_or_excused`: `export_gaps(set(PERSONAL_DATA_MAP), EXPORTED, NOT_EXPORTED, GROUPS, EXPORT_READS) == []`, failure message naming `cotraining.adapters.db.export.EXPORTED` / `NOT_EXPORTED`.
  - Negative controls, each asserting the exact message list: (a) `timeline_items` removed from `EXPORTED` -> exactly `["timeline_items: not exported and no reason"]`; (b) a synthetic table `"t_synthetic"` added to the map set -> exactly its message; (c) `partner_nudges` claimed as group `"nowhere"` -> the not-in-GROUPS message; (d) `partner_nudges` claimed with read-name `"partner_nudge"` (a prefix) against the real reads -> the not-read message (proves the whole-word match); (e) `refresh_tokens` with reason `" "` -> the blank-reason message; (f) `users` in both registries -> the both message.
  - `test_the_store_reads_every_builder_group`: `set(EXPORT_READS) == set(GROUPS)`, that is: every name in `GROUPS` is a key of `EXPORT_READS` (each zip file has SQL behind it) and every key of `EXPORT_READS` is in `GROUPS` (no SQL writes to a file the zip never has).
  - Why: user requirement (coverage test fails on an ignored table unless listed with a reason); research §Q4, pattern `tests/db/test_erasure_coverage.py:84-120`.
  - Success: all pass at the slice; each negative control reports exactly its one gap.
  - Validation: `uv run --directory services/api pytest tests/test_export_coverage.py`.

### [ ] Phase 3: Tests of the export

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/tests/app/test_export_builder.py` `_data()`, add `"chat": [{"record": "chat_message", "id": "item-demo-1", "pact_id": "pact-demo-1", "seq": 3, "body": "text-synthetic-of-a"}]` and `"nudges": [{"record": "nudge", "id": "nudge-demo-1", "kind": "nudge", "sent_by_me": False, "session_id": str(B)}]` (the `str(B)` proves redaction reaches the new files too). Extend `test_no_partner_id_is_written_anywhere` with `json.loads(files["nudges.json"])[0]["session_id"] == PARTNER` and `json.loads(files["chat.json"])[0]["body"] == "text-synthetic-of-a"`.
  - Why: derived objective (no partner id anywhere); `builder.py:50-57`.
  - Success: the existing three tests and the extensions pass; the file-order test adapts through `GROUPS` (`test_export_builder.py:51`).
  - Validation: `uv run --directory services/api pytest tests/app/test_export_builder.py`.
- [ ] Step 3.2: Add `test_the_readme_names_every_file` to `services/api/tests/app/test_export_builder.py`: every `f"{group}.json"` for `group in GROUPS` occurs in `README`, and `README` contains `"not part of this export"` in the sentence on the partner's messages (assert the substring `"partner's messages and reactions"`).
  - Why: derived objective (README lists the new files and the exclusion).
  - Success: passes; removing the `chat.json` line from README fails it (negative control, Step 4.2).
  - Validation: same command.
- [ ] Step 3.3: Add `test_the_export_holds_the_users_chat_and_nudges_and_none_of_the_partners` to `services/api/tests/db/test_export_store.py`. After `s = await scenario(rig, erasure_engine)`, in one `SqlUnitOfWork(rig.engine)` (ct_api), with `ids = Uuid7Ids(rig.clock)`: A inserts message `TEXT_A = "text-synthetic-of-a"`, B inserts message `TEXT_B = "text-synthetic-of-b"`, A reacts `"clap"` to B's message, B reacts `"clap"` to A's message (`uow.chat.insert_message(id, pact_id, actor, body, at)`, `uow.chat.insert_reaction(id, pact_id, actor, ref_id, code, at)`, as `tests/db/test_chat_store.py:95-105`); `uow.nudges.insert(NudgeRecord(...))` one `kind="nudge"` A -> B and one B -> A (`session_id=None`, `local_day=rig.clock.now().date()`); commit. Advance the clock past `export_reuse_minutes`, `request_export(s.a)`, read the zip. Assert:
  - `chat.json`: exactly one `chat_message` with `body == TEXT_A`, exactly one `chat_reaction` whose `ref_id` is B's message id and `reaction == "clap"`; no record of B's reaction (count of `chat_reaction` is 1).
  - `nudges.json`: two `nudge` records, `sorted(r["sent_by_me"] for r in rows) == [False, True]`, no key `sender_id` or `recipient_id`.
  - `TEXT_B.encode()`, `str(s.b).encode()` and `NAME_B.encode()` occur in no file.
  - Imports: `Uuid7Ids` (`cotraining.adapters.auth.ids`), `NudgeRecord` (`cotraining.app.ports`); keep `__all__ = ["rig"]`. Update the module docstring with one sentence (W12n).
  - Why: user requirement (own messages, reactions, nudges sent and received; no partner text); proves `ct_api`'s existing SELECT suffices (no migration; research §Q3).
  - Success: passes against a migrated database at head 0014.
  - Validation: `uv run --directory services/api pytest tests/db/test_export_store.py`.

### [ ] Phase 4: Docs and validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Docs.
  - `services/api/AGENTS.md:114`: after "packs the user's rows and their own events (...)", add "and since W12n (`wp9-export-chat-messages`) the user's own chat messages and reactions (`chat.json`) and the nudges and call-outs they sent and received (`nudges.json`), never the partner's messages or reactions"; and after the bold erasure rule add a bold sentence: "**A new table in `PERSONAL_DATA_MAP` also gets an entry in `cotraining.adapters.db.export.EXPORTED` (the group that reads it) or `NOT_EXPORTED` (why not) in the same slice**, or `tests/test_export_coverage.py` fails."
  - `docs/DECISIONS.md`: insert before `## David's decisions` a section `## W12n decisions (slice wp9-export-chat-messages, 2026-12-31)` with numbered items: (1) the export gains `chat.json` and `nudges.json`; this closes wp4b-pair-chat-api item 13's follow-up ("must land before any real user"); the label is AC-9.2 (export), item 13 calls it AC-9.3; (2) only the user's own messages and reactions; the partner's messages and the partner's reactions on the user's messages stay out, because the SPEC is silent and they are the partner's data: **VERIFY David** (and counsel, `docs/legal/QUESTIONS-FOR-COUNSEL.md`); (3) a received nudge is included with `sent_by_me` false, carrying a code, a day and a session id, never the sender's id: **VERIFY David** that it counts as the recipient's data; (4) no migration: the export runs as `ct_api`, which holds SELECT on both tables since 0013 and 0014; column-level SELECT would break the chat and nudge stores on the same role; `HEAD_REVISION` stays 0014, so `wp4-session-start-draw-r3` (0015) re-points nothing; (5) the export-coverage registry (`EXPORTED`, `NOT_EXPORTED`) and its guard; the excused tables and reasons, with reports, blocks, legal_holds and game_facts marked **VERIFY David** and an export of reports and blocks a named follow-up; (6) the README names each file and the exclusion, guarded by a test.
  - Why: user requirement (DECISIONS section); CLAUDE.md rule 7.
  - Success: both texts present; no other DECISIONS section edited.
  - Validation: `(manual verification)` by reading the diff of the two files.
- [ ] Step 4.2: Negative controls, each a one-line edit made after Phases 1-3 and reverted by hand (never `git checkout --`, which would also undo the slice's uncommitted edits, and never a temp-copy restore): (a) delete the `timeline_items` entry from `EXPORTED` -> `tests/test_export_coverage.py::test_every_personal_data_table_is_exported_or_excused` fails naming `timeline_items`; (b) delete the `chat.json` README line -> `test_the_readme_names_every_file` fails; (c) drop `AND kind = 'message'` from the `chat_message` SQL -> the Step 3.3 db test fails (a reaction counted as a message). Record each failing output line in the changes log, and after each revert confirm `git -C C:/dev/af-wt/wp9-export-chat-messages diff --stat` equals the stat taken before the control.
  - Why: rpi-plan Testing (negative controls); memory "verify the verification step".
  - Success: each control fails for the stated reason, and the tree returns to the slice state.
  - Validation: the pytest commands above; `git -C C:/dev/af-wt/wp9-export-chat-messages diff --stat`.
- [ ] Step 4.3: Run project-wide validation with the slice staged: `git -C C:/dev/af-wt/wp9-export-chat-messages add -A services/api docs` then `node scripts/check.mjs` from the worktree root (it runs secret scan, ruff check, ruff format --check, mypy, pytest including tests/db, tools.scan, contracts, mobile lint/typecheck/test). If it fails only in `tests/db` with `XX000` on `ct_owner`, a duplicate `pg_authid` key or a deadlock: poll every minute (up to 60 minutes) until `docker exec cotraining-postgres-1 psql -U postgres -Atc "SELECT count(*) FROM pg_database WHERE datname LIKE 'ct_test_%'"` prints 0, rerun, up to 12 times, and log each retry in the changes log. Staging is not committing: never commit, push or stash.
  - Commands: `uv sync --project services/api` (install, per CLAUDE.md), `node scripts/check.mjs`.
- [ ] Step 4.4: Fix minor issues inline (ruff format, import order, line length, mypy types).
- [ ] Step 4.5: For anything beyond minor (a grant missing after all, a failing unrelated suite): stop, document in the changes log, hand back to Review. If a column grant proves needed, the task's fallback is revision 0016 with `down_revision` 0014 and `HEAD_REVISION` 0016; that is a plan change and goes back through the plan gate, not into this slice silently.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The export holds the user's chat and nudges and none of the partner's — Command: `uv run --directory services/api pytest tests/db/test_export_store.py` — Traces to: user requirement (chat, nudges, own data only)
- Every `PERSONAL_DATA_MAP` table is exported or excused, and each negative control reports exactly its gap — Command: `uv run --directory services/api pytest tests/test_export_coverage.py` — Traces to: user requirement (coverage test)
- The zip has `chat.json` and `nudges.json`, deterministic, no partner id, README names every file — Command: `uv run --directory services/api pytest tests/app/test_export_builder.py` — Traces to: research §Selected Approach; derived objectives
- No migration: head stays 0014 — Command: `git -C C:/dev/af-wt/wp9-export-chat-messages diff --name-only 71619bb -- services/api/alembic services/api/tests/db/support.py services/api/cotraining/adapters/db/grants.py` prints nothing — Traces to: user requirement (migration only if needed); research §Alternative A
- No edit outside the listed files and none in `apps/`, `scripts/spikes/`, `infra/` — Command: `git -C C:/dev/af-wt/wp9-export-chat-messages status --short` lists only the files of "Files this plan touches" — Traces to: Bounds D6
- The whole check is green with the slice staged — Command: `node scripts/check.mjs` (worktree root) exits 0 — Traces to: STAGE-INPUT Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The partner's messages and reactions stay out of the export, and a received nudge is in it — How to verify: David reads DECISIONS W12n items 2 and 3 and accepts or overrides (VERIFY) — Traces to: user requirement ("mark VERIFY for David")
- The excused tables' reasons are acceptable (reports, blocks, legal_holds, game_facts) — How to verify: David reads `NOT_EXPORTED` and DECISIONS W12n item 5 — Traces to: research §Open Decisions
- The DECISIONS and AGENTS.md texts read correctly — How to verify: Review reads the diff of `docs/DECISIONS.md` and `services/api/AGENTS.md` — Traces to: user requirement (DECISIONS section); CLAUDE.md rule 7

## Testing

Characterisation first: before any edit, run `uv run --directory services/api pytest tests/app/test_export_builder.py tests/db/test_export_store.py` at 71619bb and record the pass count in the changes log; the existing four db tests and three builder tests must still pass unchanged after the slice (the existing export's behaviour is preserved: same groups, same rows, same redaction; only files are added). Suites: the pure coverage guard (`tests/test_export_coverage.py`), the builder unit tests (`tests/app/test_export_builder.py`), the db test as `ct_api` (`tests/db/test_export_store.py`), then the whole `node scripts/check.mjs`. Negative controls: the six in-test controls of Step 2.1 and the three manual controls of Step 4.2.

Why it was not caught: N/A - change; the export predates both tables, and no export-coverage guard existed (the erasure guard covers erasure only).

## Falsifiable Verification

- The user's own messages and reactions are in `chat.json`. Fails when: the db test finds no `chat_message` with `TEXT_A`, or no `chat_reaction` referencing B's message.
- The partner's text and reactions are not in the export. Fails when: `TEXT_B` occurs in any zip file, or `chat.json` holds two `chat_reaction` records.
- Nudges both ways are in `nudges.json` with a direction and no ids of people. Fails when: the db test sees fewer than two `nudge` records, `sent_by_me` values other than one True and one False, or a `sender_id`/`recipient_id` key, or `str(s.b)` anywhere.
- A `PERSONAL_DATA_MAP` table the export ignores fails the guard unless excused. Fails when: negative control (a) or Step 4.2 (a) passes instead of reporting `timeline_items: not exported and no reason`.
- A registry entry cannot claim a read that does not happen. Fails when: negative control (d) reports no gap.
- No migration and no grant change were needed. Fails when: the db test raises `InsufficientPrivilege` as `ct_api`, or the `git diff --name-only` of Success Criteria prints a path.
- The existing export is unchanged apart from the two files. Fails when: an existing test of `test_export_store.py` or `test_export_builder.py` fails or had to be edited beyond Step 3.1's additions.

## Bug Class and Guard

N/A - change: no defect is fixed; the recurrence guard for the coverage class is the registry test of Step 2.1, required by the task.

## Risks

- `PERSONAL_DATA_MAP` has a different table count than the research's "28" (this plan counts 25 at 71619bb) — Mitigation: the registry covers every key the map actually has; the guard computes from the map, never from a hard-coded count.
- A later slice (`wp4-session-start-draw-r3` or another W12 slice) adds a mapped table before this lands — Mitigation: the guard fails on rebase and names the table; the integrator adds a registry entry (the intended effect).
- `tools.scan`'s literal scan flags a new string — Mitigation: reuse the `-synthetic-` markers the repo's tests already use; run `uv run --directory services/api python -m tools.scan` early in Phase 3.
- tests/db role-migration contention (`XX000`, `pg_authid`, deadlock) — Mitigation: the poll-and-retry procedure of Step 4.3, each retry logged.
- A Windows CRLF tree breaks a source-text test — Mitigation: the guard reads Python constants, never source text, so no line-ending fold is needed.
- Exporting `session_id` of a call-out names the partner's session — Mitigation: it is an opaque session id, not a user id, and the act (the call-out) is the user's; recorded in DECISIONS item 3 under the VERIFY.

## Open Decisions (resolve before implementing)

- The partner's chat messages and the partner's reactions on the user's messages — Recommended: leave out (the SPEC is silent; the partner's data), VERIFY David and counsel. Impact if deferred: none for this slice; including them later is an additive group change.
- A received nudge in the recipient's export — Recommended: include with `sent_by_me` false (the task names nudges "sent and received"), VERIFY David. Impact if deferred: none; removing it later is a one-clause SQL change.
- Coverage scope: the task says "a table holding a user key"; this plan guards every table of `PERSONAL_DATA_MAP` (a superset; `pact_weeks` holds no user key and is claimed by `planning`) — Recommended: every table, because classifying "user key" per column would need a second registry and the superset costs one entry. Impact if deferred: none.
- Excused tables (`reports`, `blocks`, `legal_holds`, `game_facts` and the credential and queue tables) — Recommended: excused with the reasons of Step 1.2 now; an export of the user's own reports and blocks is a named follow-up. Impact if deferred: none; each is one registry move.
- File names `chat.json` and `nudges.json` — Recommended: as named; no client reads the zip's files yet. Impact if deferred: none.

Assumptions taken because nobody could be asked (unattended): every recommendation above is acted on; the slice cites AC-9.2 with item 13's "AC-9.3" noted; no migration because `ct_api` already holds SELECT on both tables (verified at `0013_partner_nudges.py:69`, `0014_pair_chat.py:100`).

## Out of Scope

- A migration, a new export role or column-level grants — Reason: no privilege is missing (research §Alternative A); the task allows one only if needed.
- The partner's messages and reactions — Reason: not the requester's data; SPEC silent; VERIFY David.
- Chat snaps and any media in the export — Reason: D6 bounds (no media I/O); snaps are a WP4 follow-up (`builder.py` README).
- Exporting reports, blocks, legal holds, game facts — Reason: open questions for David; named follow-up.
- Reporting a chat message (`wp9-report-chat-message`) and chat retention after a pact ends — Reason: separate follow-ups (`docs/DECISIONS.md:1058` item 12 and item 13).
- Moving the zip build into the media job — Reason: W10 named follow-up (`docs/DECISIONS.md:848`).
- `apps/`, `scripts/spikes/`, `infra/`, `packages/contracts/`, `docs/legal/` — Reason: Bounds D6; no file there enumerates the export's contents.
- Commit, push, deploy, any `az`/`gh`/`eas` call — Reason: Bounds D6; the main session owns commits.
