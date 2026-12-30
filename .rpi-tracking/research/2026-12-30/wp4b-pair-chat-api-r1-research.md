<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r1 | agent: research:wp4b-pair-chat-api-r1 -->
# Research: wp4b-pair-chat-api, integration round 1

**Commit:** 5ce5a26dc94384ed052992ccd30e3bb71207c0ad
**Branch:** run/wp4b-pair-chat-api-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp4b-pair-chat-api-r1)
**Date:** 2026-12-30

Round 1 of the pair chat (E4-11, AC-4.14, cotraining-D10: text and reactions over HTTP, no realtime). The round-0 work (review Complete, `.rpi-tracking/reviews/2026-12-30/wp4b-pair-chat-api-review.md`) was applied to main 5ce5a26 with `git apply --3way`. Main gained the admin metrics, the Analytics port, the recap screen, the static verify screen and migration 0012 (wp5-miss-rescue-weekclose). This research settles how to resolve eight conflicted files, how to re-point migration 0014 onto 0012, and whether the chat integrates with the erasure map, the export, the metrics and the analytics catalogue. Research only: nothing was edited.

## Scope and Success Criteria

- Scope in: the eight conflicted files; migration 0014's `down_revision` and `HEAD_REVISION`; the erasure map, export, metrics and analytics integration checks; the DECISIONS update. Out: other slices' revision numbers (0013 wp7-triggers-nudges-r1, 0015 wp4-session-start-draw-r1), apps/, scripts/spikes/, infra/, any new dependency, any realtime, media or push I/O.
- Assumptions: "ours" in the markers is main (0012 and the W12b work), "theirs" is the slice; every conflict is two independent additions, so the resolution keeps both.
- Success criteria:
  - the planner can resolve each conflict without re-reading the files, from the table under Selected Approach;
  - the migration re-point lists every literal that names 0010 as the chat's base;
  - the integration verdicts (erasure, export, metrics, analytics) each carry a citation.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` exited 2 (`git grep` failed in `C:/dev/af-wt/wp4b-pair-chat-api`, a prunable round-0 worktree whose directory is gone), so the search was repeated by hand as the skill allows. `git log --all -i -F --grep` and `-S` for `timeline_items` and `0014_pair_chat` hit only c1e5998 (wp9-report-block-admin, which names `timeline_items` in prose as a future report target) and the slice's own branch `run/wp4b-pair-chat-api-r1`; `git branch -a --list "*pair-chat*"` gives only the round branches; `git grep timeline_items main -- services` is empty. Worktree grep hits are the slice's own tracking files and `wp7-triggers-nudges-r1`'s plan (related, a later slice). Disposition: the same change exists only on this slice's branches, not on main. This is a round of that slice, so the work proceeds.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the task rests on these claims. (1) The eight files carry conflict markers: confirmed by `grep -n '^<<<<<<<'`, one block each (openapi.json:1071, schema.d.ts:1494, AGENTS.md:108, grants.py:49, composition.py:212, http/__init__.py:12, tests/db/support.py:41, scan_allowlist.py:19). Other grep hits for the marker string are tracking files that quote it in prose. (2) 0014 sits on 0010: `alembic/versions/0014_pair_chat.py:4` and `:44`. (3) Main's head is 0012: `alembic/versions/0012_pact_completion_grants.py:28-29` (`revision "0012"`, `down_revision "0010"`), and `tests/db/support.py:42` "ours" says `HEAD_REVISION = "0012"`. (4) Main has no chat: `git grep timeline_items main -- services` is empty.

## Research Questions

1. What does each of the eight conflicts hold, and can both sides be kept?
2. How are `openapi.json` and `schema.d.ts` produced, and should they be regenerated?
3. Which lines name 0010 as the chat revision's base, and what has to change for 0012?
4. Does the erasure map cover the chat columns on the new main?
5. Does the data export cover chat columns?
6. Do the admin metrics or the Analytics catalogue need a chat event or column?

## Selected Approach

Resolve every conflict by keeping both sides, regenerate the two contract files from code, re-point 0014 onto 0012, change nothing else, and record round 1 in the slice's DECISIONS section.

**Rationale:** Each conflict is two unrelated additions at the same anchor (a model, an allowlist entry, a container field, a paragraph), so keeping both loses neither intent. The contract files are generated (`CLAUDE.md:48`, `packages/contracts/package.json:13-14`), so a hand merge would risk drift from the code; regeneration is the documented path and `npm run check -w @cotraining/contracts` (`check-stale.mjs`) proves them.

**Pattern reference:** the round-0 decision 11 (`docs/DECISIONS.md` W12a decisions, item 11: "the landing order re-points `down_revision`"; tests read `HEAD_REVISION` and the revision below the chat from its file, never a literal).

**Implementation impact (preview, not a plan):**

| File | Resolution |
| --- | --- |
| `packages/contracts/openapi.json` (marker 1071-1154), `packages/contracts/src/schema.d.ts` (1494-1518) | Both sides add a component (`MetricResponse` is main's, `MessageCreate` the slice's) at the same sorted anchor. Resolve to a clean tree state, then run `npm run generate -w @cotraining/contracts` so the files are rewritten from the code. Components sort alphabetically: `MessageCreate` before `MetricResponse`. Confirm with `npm run check -w @cotraining/contracts`. |
| `services/api/AGENTS.md:108-112` | Keep both bullets: main's "Metrics and crash reporting (W12b)" and the slice's "Pair chat (W12a)". |
| `services/api/cotraining/adapters/db/grants.py:49-58` | Keep both sentences in the module docstring in revision order: pact completion (0012), then the pair chat (0014). The `_GRANTS` code for 0012 (grants.py:232, 292) and the chat block (grants.py:561) are already outside the conflict. |
| `services/api/cotraining/composition.py:212-222` | Keep both keyword arguments of the `Container(...)` call: `metrics=MetricsService(...)` and `chat=ChatService(...)`. The fields exist: `chat: ChatService` (composition.py:82) and `metrics: MetricsService | None = None` (composition.py:87); both imports are present (composition.py:33, 39, 46). |
| `services/api/cotraining/http/__init__.py:12-22` | Keep main's `/v1/admin/metrics` sentence and the crash-middleware paragraph; add the pair-chat sentence. Do not drop the closing `).` of the admin sentence: main's version ends it with "metrics ... counts and rates only)." and the slice's with "issues it).", so the merged text needs one admin sentence and then the timeline sentence. `chat.router` is already included (`http/__init__.py:110`). |
| `services/api/tests/db/support.py:41-45` | Take `HEAD_REVISION = "0014"`: the slice's line is the head once 0014 sits on 0012. |
| `services/api/tools/scan_allowlist.py:19-28` | Keep both: main's PostHog `(cotraining/adapters/analytics/posthog.py, 200)` entry and the slice's three chat entries (`domain/chat.py` 4; `app/chat/model.py` 50 and 100). |

Migration re-point (question 3): change exactly these, nothing else.

- `alembic/versions/0014_pair_chat.py:4` `Revises: 0010` to `0012`; `:44` `down_revision = "0010"` to `"0012"`.
- The docstring at `0014_pair_chat.py:8` ("Nothing of revisions 0001 to 0010 is touched") and `:30-31` ("This revision sits on 0010 in its slice; ... (0011 to 0013 are reserved ...)") now misstate the base: reword to 0012 (the landed head) and keep the note that a later landing re-points it. `:109` ("Literals, not imported from 0001 to 0010") is still true as a statement about frozen history and may stay or widen to 0012.
- `tests/db/test_chat_migration.py:25` docstring says the revision below the chat is "0010 in this slice": the test reads it from the file, so only the wording changes. Verify that its helper accepts a base of 0012 (it reads the file, per decision 11).
- `docs/DECISIONS.md` W12a item 11 ("Revision 0014 sits on 0010 in this slice") becomes round-1 text: now on 0012; 0013 (wp7-triggers-nudges-r1) and 0015 (wp4-session-start-draw-r1) also sit on 0012 and whichever lands later re-points. Do not touch their numbers.
- Grants stay consistent with 0012's: the two touch disjoint tables. 0012 changes `pacts` and `pact_members` grants for `ct_jobs` (`grants.py:232`, `:292`); 0014 grants only `timeline_items` (`grants.py:561`). `tests/db/test_grants.py` compares the head matrix with the migrated database and will show any slip.

Integration checks (questions 4 to 6), no code change needed:

- Erasure: covered. `PERSONAL_DATA_MAP["timeline_items"] = {actor_id: pseudonym, kind: not personal, body: cleared, reaction: not personal}` is in `cotraining/app/erasure/model.py` (staged diff, after the `legal_holds` entry) and the clearing statement `UPDATE timeline_items SET body = NULL WHERE actor_id = :user_id AND kind = 'message'` is in `cotraining/adapters/db/erasure.py` `_ERASE_ROWS`. `tests/db/test_erasure_coverage.py:88,157` and `test_erasure_store.py:221` iterate the map, so the coverage test catches a missing column. Main's 0012 adds no table with user columns beyond `pacts`/`pact_members` grants (already mapped).
- Export: not covered, and that is the recorded decision. `cotraining/adapters/db/export.py` selects users, identities, devices, pacts, weeks, sessions, xp, badges, forfeits and events (lines 25-101) and never `timeline_items`. DECISIONS W12a item 13 names "the user's own messages in the data export (AC-9.3)" as a follow-up, and the round-0 research (Open Decision 6) recommended the same, because the builder and its determinism tests belong to the erasure/export slice. No change.
- Admin metrics: not affected. `cotraining/adapters/db/metrics.py` reads `pact_weeks`, `planned_sessions`, `pacts`, `pact_members` and `invites` only (lines 31-76); it reads no chat table, and the chat does not alter a pact's lifecycle.
- Analytics: no chat event is named in the catalogue. `AnalyticsEvent` (`cotraining/app/analytics.py`) is the closed set `session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`, `rescue_claimed`. Per the task, emit none from the chat. The chat's own domain events (`chat_message_sent`, `chat_reaction_added`) are the event log's, not Analytics'.

## Evidence

### Codebase

- `services/api/alembic/versions/0014_pair_chat.py:4,44` - revision 0014 on 0010; the docstring lines 8, 30-31 and 109 name 0010.
- `services/api/alembic/versions/0012_pact_completion_grants.py:3,28-29` - 0012 on 0010; its docstring (line 19-20) says 0011 is unused and it lands first of W12a's migrations.
- `ls services/api/alembic/versions` shows 0010, 0012, 0014: no 0011, 0013, 0015 in this tree.
- `services/api/tests/db/support.py:40-45` - the head line is the only literal; other tests import `HEAD_REVISION` (`test_chat_migration.py:14,71,174,183`, `test_checkin_migration.py:12,44,160`, `test_erasure_migration.py:20,56`).
- `services/api/cotraining/composition.py:82,87,212-222` - both Container fields exist and both are built.
- `services/api/cotraining/http/__init__.py:46,110` - `chat` is imported and its router included.
- `packages/contracts/package.json:13-14` and `CLAUDE.md:48` - `generate` rewrites `openapi.json` and the TS client; `check` is `scripts/check-stale.mjs`.
- `docs/DECISIONS.md` W12a decisions 982-998: item 11 (migration order), item 13 (named follow-ups, export of messages).

### External

- None.

### Conventions Observed

- Two additions to one list are kept side by side; the seal treats a keep-both resolution as byte-for-byte (`rpi-conventions`, "Merging a reviewed slice", step 3). Any edit of a line inside a block reads `integration-edit` and needs a re-review, so do not reword main's or the slice's lines beyond the migration's own base wording.
- Tests read the head from `HEAD_REVISION` and the revision below from the file, never a literal (DECISIONS W12a item 11).
- Generated contract files are regenerated, not hand-merged (`CLAUDE.md:48`).

## Alternatives Evaluated

### Alternative A: Hand-merge `openapi.json` and `schema.d.ts`

- Summary: delete the markers and keep both blocks by hand.
- Pros: no tooling run.
- Cons: a misplaced brace or ordering slip gives a file `check-stale.mjs` rejects; the `MessageCreate` before `MetricResponse` order is the generator's.
- Rejected because: the task says to regenerate when that is how they are produced, and `CLAUDE.md:48` says it is.

### Alternative B: Renumber 0014 to 0013 or 0016

- Summary: pick a number that avoids the sibling rounds.
- Pros: none that the task wants.
- Cons: the task fixes 0014 on 0012 and says whichever lands later re-points; renumbering collides with the siblings' reservations.
- Rejected because: STAGE-INPUT task item (1).

### Alternative C: Add the chat to the data export or emit an Analytics event now

- Summary: extend `export.py` and `AnalyticsEvent`.
- Pros: closes AC-9.3 for chat.
- Cons: the export builder and its determinism tests are another slice's; `AnalyticsEvent` has no chat name, and a new name is a reviewed code change.
- Rejected because: the task says change nothing else unless it is a defect; the export gap is a recorded follow-up (DECISIONS W12a item 13), not a defect of this slice.

## Open Decisions for the User

- Export of chat messages stays a named follow-up - recommended (DECISIONS W12a item 13; the export slice owns the builder). Alternative: include `timeline_items` in the export now, which touches `export.py`, `builder.py` and their tests.
- Which of the three parallel migrations (0013, 0014, 0015) lands last re-points - no decision for this round; the task says to leave the others' numbers alone. 0014 is the head after this round only until a sibling lands.
- The DB tests share one compose Postgres with other runs: an XX000 on `ct_owner`, a lock error or a `ct_test_*` collision is a concurrent run. Wait until no `ct_test_*` database remains in `cotraining-postgres-1`, rerun up to 8 times, and note each retry in the changes log.

## Potential Next Research

- `wp9-report-chat-message` (a chat message as a report target) - Reason: AC-9.1 for chat stays open. Reference: DECISIONS W12a item 12.
- Chat in the data export and chat retention after a pact ends - Reason: AC-9.2/9.3. Reference: `cotraining/adapters/db/export.py`, DECISIONS W12a item 13.
- The `scripts/already-shipped.mjs` failure on a prunable worktree (exit 2 on a missing directory) - Reason: the Gate 1 search cannot run while a pruned worktree is listed; the fix is a platform slice, not this one. Reference: `git worktree list` shows `C:/dev/af-wt/wp4b-pair-chat-api ... prunable`.
