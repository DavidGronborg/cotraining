<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r4 | agent: research:wp4b-pair-chat-api-r4 -->
# Research: wp4b-pair-chat-api-r4 (integration round 4: the pair chat onto main daa305f, behind wp7)

**Commit:** daa305f827cf5904af782f6724886baa88ca553a
**Branch:** run/wp4b-pair-chat-api-r4
**Repo:** cotraining (worktree C:/dev/af-wt/wp4b-pair-chat-api-r4)
**Date:** 2026-12-30

Round 4 of `wp4b-pair-chat-api` (W12k; pipeline `cotraining`; WP4, E4-11, AC-4.14; cotraining-D10, text over HTTP, no realtime). The round-1 work (reviewed Complete in round 0, `.rpi-tracking/reviews/2026-12-30/wp4b-pair-chat-api-review.md`) is staged with `git apply --3way` onto main daa305f, which now holds wp7-triggers-nudges (0013 `partner_nudges`). Ten files carry conflict markers. This research maps them, the migration re-point, the wp7 integration and the erasure coverage, so the plan can resolve them without re-investigating. No code is written here. The cited line numbers are the staged working tree at daa305f.

## Scope and Success Criteria

- Scope in: resolve the ten marked files keeping both sides; re-point 0014 to 0013 and `HEAD_REVISION` to 0014; one alembic head; grants consistent with 0012 and 0013; integrate with wp7 (chat and reaction triggers stay unwired unless wiring is a one-line natural extension the spec requires now); erasure covers `partner_nudges` and `timeline_items`; mark the export gap "must land before any real user (AC-9.3)" in the slice's DECISIONS; record round 4 in one line; regenerate `packages/contracts` if routes changed; fix any Major the review finds.
- Scope out: the data export carrying the user's own chat messages (accepted follow-up, round-0 RT14, DECISIONS item 13), wiring chat to push or outbox, realtime, `apps/`, `scripts/spikes/`, `infra/`, new dependencies, any deploy, az, gh, eas or git remote call.
- Assumptions:
  - A1: "RT14" is the round-0 review's zero-context finding on the export gap; DECISIONS item 13 lists it among the follow-ups. Taken from the task text; not re-opened.
  - A2: Chat and reaction triggers stay unwired (reasoned under Selected Approach).
  - A3: `.rpi-tracking/` files of earlier rounds stay as staged; only the round-4 artefacts are added.
- Success criteria for this research:
  - the planner can resolve every marker hunk without re-reading the files, because each hunk's resolution is stated below;
  - the migration re-point, the grants consistency check and the wp7 verdict are supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4b-pair-chat-api-r4 --repo <worktree> --term pair_chat --term 0014_pair_chat` exited 2 (its `git grep` failed in `C:/dev/af-wt/wp4b-pair-chat-api-r3`, a prunable worktree whose directory is gone: `git worktree list` marks it prunable), so the search was repeated by hand in C:/dev/cotraining. `git log --all --oneline -i -F --grep=pair_chat` prints nothing; `git ls-tree -r main --name-only | grep -E "alembic/versions/001[34]|app/chat"` lists only `0013_partner_nudges.py` (no `0014`, no `app/chat`); `git log -S"timeline_items" main -- services` hits only 0013's file, whose body (`git show main:...0013_partner_nudges.py | grep timeline_items|chat|reaction`) has no such text, so the hit is the `chat` word in a docstring, unrelated. Branches `run/wp4b-pair-chat-api-r3` (merged: an ancestor of main at afb9468, no chat commit) and `-r4` (this one, at main daa305f) are earlier rounds of this same slice, not shipped work. The slice has not landed.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - (1) Ten files carry markers: `grep -n '^<<<<<<<'` finds them in `adapters/db/grants.py:52,564`, `adapters/db/uow.py:10,111`, `app/erasure/model.py:133`, `app/events.py:102`, `app/ports.py:110`, `composition.py:84`, `tests/db/support.py:41`, `tests/fakes.py:1299,1324,1364,1403,1421,1454,1498`, `tests/http/conftest.py:91,122`, `tests/http/test_pact_membership.py:52`, exactly the task's ten. No other source file has any (`packages/contracts/openapi.json`, `schema.d.ts`, `docs/DECISIONS.md` and `services/api/AGENTS.md` auto-merged: `grep` on openapi.json prints none). (2) 0014 is on 0012: `alembic/versions/0014_pair_chat.py:45` `down_revision = "0012"`; 0013 is on 0012 too (`0013_partner_nudges.py:39`), so today there are two heads. (3) `HEAD_REVISION` is a conflict: `tests/db/support.py:42` "0013" against `:44` "0014". (4) wp7 defines chat and reaction triggers unwired: `cotraining/domain/notify.py:136-137` `Trigger.chat_message` and `Trigger.reaction` are `_rule(Recipient.recipient, Timing.unwired)`; `notify.py:88` `unwired` means "no producer yet". (5) The staged contracts already hold both route families: `openapi.json:3984` `/v1/pacts/{pact_id}/nudges`, `:4418` `/timeline`, `:4517` `/timeline/messages`. (6) The export gap is already a named follow-up: DECISIONS item 13 (staged `docs/DECISIONS.md:1042`) lists "the user's own messages in the data export (AC-9.3)".

## Research Questions

1. Which hunks conflict and how is each resolved, keeping both sides?
2. What must change for 0014 to revise 0013, and what else names "0012" as the chat's base?
3. Are the grants of 0012, 0013 and 0014 consistent, and does the declared matrix match?
4. Does wp7 leave anything the chat must wire now?
5. Does erasure cover both `partner_nudges` and `timeline_items`?
6. What must the DECISIONS edit say, and what verification is binding (shared Postgres)?

## Selected Approach

Resolve every hunk keeping both sides (wp7's `nudges` first, the chat's `chat` after, as the round-1 log did for `metrics=`/`chat=`), re-point 0014 and `HEAD_REVISION`, leave the chat and reaction triggers unwired, and record the round in DECISIONS with the export gap marked must-land-before-real-users.

**Rationale:** Every conflict is an adjacent-addition conflict: wp7 added a `nudges` member where the chat added a `chat` member, with no shared logic (hunks listed under Evidence). The two features touch disjoint tables (`partner_nudges` against `timeline_items`; `grants.py:564-584`), so 0014 on 0013 needs no grant change. Wiring the chat triggers means producing outbox rows for a push that D6 forbids ("no push"), and the chat DECISIONS item 8 already says "No outbox row: nobody is pushed" and item 13 names "push for a chat message through the outbox" a follow-up; the spec text for AC-4.14 needs text and reactions over HTTP (item 2), not a notification. So wiring is more than one line and stays a named follow-up.

**Pattern reference:** the round-1 keep-both resolution (DECISIONS "Integration round 1" item 1, `docs/DECISIONS.md:1049`; changes log `wp4b-pair-chat-api-r1-changes.md`) and wp7-triggers-nudges-r1's resolution of ten marked files (`.rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md:63`), which regenerated contracts rather than hand-merged.

**Implementation impact (preview, not a plan):**

- Hunk resolutions (all keep both; nudges first, chat second unless noted):
  - `adapters/db/grants.py:52-61` docstring: keep the 0013 paragraph, then the 0014 paragraph (the `=======` splits two paragraphs; both are whole sentences). `:564-584`: both dict entries. The `<<<<<<<` hunk ends mid-dict: `"partner_nudges": {API: _api(), READONLY: RoleGrant(...),` then `},` is shared after `>>>>>>>`. Resolution: close `partner_nudges` with `},`, then add the whole `timeline_items` entry, which keeps the single shared `},` as its own close.
  - `adapters/db/uow.py:10-16` docstring: one sentence naming `nudges` (W12a) and `chat` (W12a); `:111-119` both properties, with a blank line between. Check the `SqlNudgeStore` and `SqlChatStore` imports both exist (auto-merged lines; not marked).
  - `app/erasure/model.py:133-146`: both map entries (`partner_nudges`, then `timeline_items`), the comments kept.
  - `app/events.py:102-108`, `app/ports.py:110-116`, `composition.py:84-88` (`nudges: NudgeService`, `chat: ChatService` as adjacent `Container` fields; the dataclass has defaults only from `erasure`, so order is irrelevant), `tests/db/support.py:41-45` (take `"0014"`, one assignment, and fix the "next revision edits this one line" comment stays), `tests/http/conftest.py:91-105` (the `_nudges` and `_chat` helpers are two functions that share a body tail: split into two complete functions, each with its `return ...Service(uow_factory=...)`), `:122-126` (both `Container` kwargs), `tests/http/test_pact_membership.py:52-59` (both route lists), `tests/fakes.py` seven hunks (docstring list, constructor argument, `_saved_*`, property, snapshot, reset, restore: both sides each; the constructor body also needs `self._chat = chat or InMemoryChatStore()` beside the nudge one, check the auto-merged lines).
- `alembic/versions/0014_pair_chat.py`: `Revises: 0014's docstring line 4`, `down_revision` (line 45) to "0013", and the docstring paragraph at lines 30-32 (names parallel rounds and "lands later re-points"), the module docstring needs the 0013 base stated.
- `tests/db/support.py`: `HEAD_REVISION = "0014"`; `tests/db/test_chat_migration.py:25-29` docstring (names "0012 after round 1"); the test reads `chat.down_revision` from the file, so it needs no value change.
- Stale text naming 0012 as the chat's base: DECISIONS item 11 (`docs/DECISIONS.md:1043`) and "Integration round 1" item 2 (the latter is history, keep), the AGENTS.md chat bullet if it names the base, and `grants.py` docstring (no mention found).
- `docs/DECISIONS.md`: a one-line "Integration round 4" entry; item 13 export bullet gains "must land before any real user (AC-9.3)"; item 11 updated to the 0013 base.
- `packages/contracts`: `openapi.json` and `schema.d.ts` auto-merged with no markers; regenerate with the CLAUDE.md command (`npm run generate -w @cotraining/contracts`) and confirm no diff, or take the diff. The routes themselves did not change in this round.

## Evidence

### Codebase

- `services/api/alembic/versions/0014_pair_chat.py:44-45` - `revision "0014"`, `down_revision "0012"`; docstring `:30-32` says the later lander re-points.
- `services/api/alembic/versions/0013_partner_nudges.py:38-39` - `revision "0013"`, `down_revision "0012"`; its docstring `:9` says "the landing order re-points `down_revision` (on 0012 since round 1)". Both on 0012 gives two heads until 0014 moves.
- `services/api/alembic/versions/0014_pair_chat.py:60-68` (`_GRANTS`) - `ct_api` SELECT, INSERT on `timeline_items`; `ct_readonly` SELECT (all but `body`); `ct_erasure` SELECT (`actor_id`, `kind`) and UPDATE (`body`); `_REVOKES` mirror. `ct_jobs` nothing. Tables disjoint from 0013's `partner_nudges` (`ct_api` read and insert, `ct_readonly` read, `ct_jobs`/`ct_erasure` nothing: grants.py hunk `:564-569`, `test_nudge_migration.py:1-6`).
- `services/api/cotraining/adapters/db/grants.py:564-584` - the matrix is keyed by table; the two entries live in different keys, so a keep-both resolution needs no merge of privileges. `tests/db/test_grants.py` compares the matrix with the migrations (0014's docstring says so), so after the re-point it must go green with both tables.
- `services/api/cotraining/app/erasure/model.py:133-146` - `PERSONAL_DATA_MAP`: wp7 maps `partner_nudges {sender_id: _P, recipient_id: _P, kind: _N}` (pseudonyms; the completion writes nothing here, `ct_erasure` holds no privilege); the chat maps `timeline_items {actor_id: _P, kind: _N, body: _C, reaction: _N}`. `adapters/db/erasure.py:137` runs `UPDATE timeline_items SET body = NULL WHERE actor_id = :user_id AND kind = 'message'`; `tests/db/test_erasure_coverage.py:88,157` asserts every column is in the map or not-a-user-id, and `tests/db/test_erasure_store.py:221` walks the map. So "erasure covers both" holds once both entries are kept; the coverage test is the proof.
- `services/api/cotraining/domain/notify.py:136-137, :88, :13-14` - `chat_message` and `reaction` triggers exist as `Timing.unwired`; `push_copy.py:391-397` already has chat_message copy. Wiring needs a producer that writes outbox rows through `ChatService`, which no spec line for AC-4.14 in this slice asks for; DECISIONS item 8 (`docs/DECISIONS.md:1038`) and item 13 record it as the named follow-up.
- `services/api/cotraining/http/__init__.py:10-19, :48, :106` - the nudges router is registered and the chat docstring added; the chat router include line is staged (`M http/__init__.py`, no marker); the planner checks both `include_router` lines exist.
- `services/api/tests/db/support.py:41-45` - `HEAD_REVISION` conflict ("0013" against "0014"); `tests/db/test_chat_migration.py:71,174,183` and `test_checkin_migration.py:44,160` assert the head through `HEAD_REVISION`.
- `services/api/tests/db/test_nudge_migration.py:120-129` - downgrades to "0012" and asserts "0013 alone went"; with 0014 above 0013 the downgrade runs 0014's refuse-while-rows check first (empty table: passes), so the test should still pass, but the planner must run it (not assumed).
- `docs/DECISIONS.md:1029-1054` - the chat's section; item 13 (`:1042`) lists the export follow-up; item 11 (`:1043`) names the 0012 base; "Integration round 1" at `:1047`.
- `.rpi-tracking/reviews/2026-12-30/wp4b-pair-chat-api-review.md` - round-0 review Complete, 0 Critical, 0 Major, 7 Minor (RT1 cursor docstring, RT2 length check, RT6 open string types, RT8/9 block-route enumeration, RT10 negative control, RT14 export, others).
- Postgres: container `cotraining-postgres-1` is up (`docker ps`); `psql -U postgres` is refused ("role postgres does not exist"), so the `ct_test_*` poll must use the repository's role (check `scripts/check.mjs` / compose env), not assumed.

### External

- None. Repository code and the platform's decision record only.

### Conventions Observed

- Both-sides keep on adjacent additions, the earlier landed feature first - round 1's `metrics=`/`chat=` order (DECISIONS `:1049`), wp7-r1 (`wp7-triggers-nudges-r1-changes.md:63`).
- The head is read from `HEAD_REVISION`, never a literal - `tests/db/support.py:41-45`, `test_nudge_migration.py` docstring.
- Frozen history: grants in a migration are literals, the declared matrix in `grants.py` mirrors the head - 0014's docstring `:26-28`.
- Hunk-by-hunk resolution scripts live outside the repo (wp9 r4 used a scratchpad script: `wp9-erasure-export-retention-r4-changes.md:87`).

## Alternatives Evaluated

### Alternative A: Wire the chat and reaction triggers now

- Summary: a producer in `ChatService` writes an outbox row per message and reaction using `Trigger.chat_message` and `Trigger.reaction`.
- Pros: closes the "unwired" rows in wp7.
- Cons: more than one line (outbox write, quiet hours, copy variants, recipient lookup, tests, a push payload without a body); contradicts chat DECISIONS item 8; touches wp7's tick and delivery tests.
- Rejected because: D6 forbids push; item 8 and item 13 name it a follow-up; the task allows it only as a one-line natural extension, and `notify.py:136-137` shows none.

### Alternative B: Keep 0014 on 0012 and re-point 0013 instead

- Summary: make 0013 revise 0014.
- Pros: none.
- Cons: wp7 is already on main as 0013; editing a landed migration is forbidden by the frozen-history convention.
- Rejected because: 0013 is merged at 67bdffe; the task names 0014 to be re-pointed.

### Alternative C: Regenerate every conflicted test helper from scratch

- Summary: rewrite `fakes.py` and `conftest.py` rather than merging hunks.
- Pros: none.
- Cons: a large diff and a risk of dropping wp7's nudge fakes.
- Rejected because: hunks are adjacent additions that keep both.

## Open Decisions for the User

- None blocking. Assumed and logged: chat and reaction triggers stay unwired (follow-up named in DECISIONS item 13); the export gap is marked must-land-before-any-real-user and not reopened (task, round-0 RT14).
- Round-0 minors RT1 to RT10 remain open as polish; the task says fix any Major, and the review found none. Recommendation: do not widen the round with them.

## Potential Next Research

- Chat and reaction push through the outbox (`Trigger.chat_message`, `Trigger.reaction`) - Reason: the only consumer of wp7's unwired rows; needs D6 lifted. Reference: `notify.py:136-137`, DECISIONS item 13.
- The user's own chat messages in the data export - Reason: must land before any real user (AC-9.3). Reference: DECISIONS item 13, round-0 RT14.
- `wp9-report-chat-message` - Reason: AC-9.1 for chat stays open. Reference: DECISIONS item 12.
- The `scripts/already-shipped.mjs` failure on a prunable worktree - Reason: it exits 2 on any prunable worktree, so the gate falls back to a manual search. Reference: the Start Gates note above; a `git worktree prune` in C:/dev/cotraining by David would clear it.
