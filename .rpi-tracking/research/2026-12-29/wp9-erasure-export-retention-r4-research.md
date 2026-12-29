<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-erasure-export-retention-r4 | agent: research:wp9-erasure-export-retention-r4 -->
# Research: wp9-erasure-export-retention, round 4 (the integration round beside wp9-report-block-admin)

**Commit:** 6059f15aade5403bab44e70632fda507fc128b34 (cotraining main; rounds 1 to 3 of this slice are staged on top, uncommitted, with 20 files holding unresolved conflict markers)
**Branch:** run/wp9-erasure-export-retention-r4
**Repo:** cotraining (worktree `C:/dev/af-wt/wp9-erasure-export-retention-r4`, external repository `C:/dev/cotraining`)
**Date:** 2026-12-29

Main now holds wp9-report-block-admin (c1e5998: revision 0009 with `reports`, `blocks`, `legal_holds`, the trust API) and wp10-runbook-release-config (c1bedd2). This slice (revision 0010, erasure, export, retention) was built on 94c4633 in parallel with 0009 and is staged here with `git apply --3way`. The round-3 union review (`C:/dev/af-wt/w10c-union/.rpi-tracking/reviews/2026-12-29/wf-wave-wp9-report-block-admin-r3-union-review.md`, read in full) found the slice cannot merge as it stands: F-C1 (two alembic heads, two guards that fail by design, 43 conflict hunks), F-M1 (no grant lets `ct_erasure` or `ct_jobs` read the hold; the erasure of the 0009 columns is undecided), F-m1 (STORE-METADATA says deletion has not landed), F-m2 (RUNBOOK omits the hosted erasure login and the `overdue=` check). This research measures the merged tree and selects how the round resolves it. I read the rpi skills and `SKILLS.lock.json` in the platform checkout: rpi-research 1.1.0 | e8878b30dd5a and rpi-conventions 1.1.13 | 67c025802547; both equal the lock. No Agent tool was available: every lens ran in this context. Rules come from this worktree's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `docs/DECISIONS.md`. Nothing was installed (`.venv` and `node_modules` are absent); the implementer runs `uv sync --project services/api` and `npm ci`. The compose Postgres answers on 127.0.0.1:4711 now.

## Scope and Success Criteria

- Scope in: resolve all 20 conflicted files; re-point 0010 to 0009; a real `LegalHold` adapter, wired in composition and the fakes; the 0010 grants on the 0009 tables; the erasure handling of each 0009 column and its `PERSONAL_DATA_MAP` entries; STORE-METADATA and RUNBOOK text; DECISIONS round 4. Out: `infra/`, `scripts/spikes/`, `apps/`, any camera, media, push or realtime I/O, the export zip's real sink, any remote or deploy. Revision 0009 and the report-block code are main's: they change only where the merge forces it.
- Assumptions (nobody can be asked; each goes into DECISIONS as VERIFY for David where noted):
  - A1. The user row stays after erasure with no personal column (anonymise in place, round-1 decision 1), so a key to it is a pseudonym.
  - A2. An admin placed hold, and nothing weaker, defers an erasure. An open report is not a hold.
  - A3. SQLSTATE XX000 on `ct_owner` is a concurrent DB run on the shared compose Postgres: wait and rerun, and say so.
  - A4. The settings count after the merge is 100 (see Evidence, test_settings).
- Success criteria for this research:
  - The planner can list every write, the 20 conflicted files and the files the conflicts do not mark but the merge breaks (found below), without re-investigating.
  - Each design choice (grants, column handling, hold reading) has one selected answer with the evidence behind it.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-erasure-export-retention --repo <worktree> --term 0010_erasure_export_retention --term wp9-erasure-export-retention --term LegalHoldAdapter` exited 0 with 70 hits, dispositioned: (1) pickaxe c1bedd2 and c1e5998 are the sibling slices' commit messages, which name this round as pending ("the erasure integration round updates the deletion lines", "settles the ct_erasure and ct_jobs grants"): related, not the same change; (2) pickaxe 0996608 is an unrelated union-review log; (3) branches `run/wp9-erasure-export-retention` (313dd99) and `-r3` (94c4633) "merged into HEAD": checked, they sit at or before the base commit, and `git ls-tree -r HEAD` finds no `0010`, `erasure` or `legal_hold` file but `docs/adr/0005-erasure-append-only.md`, so none holds this slice's code; (4) head-file and worktree-file hits are the sibling slices' tracking files naming this slice: related; (5) the w10c-union worktree holds the union review and findings logs only. No hit is this change merged or in progress under another branch.
- Task kind: change - STAGE-INPUT `taskKind` is `change`: a hardening and integration of existing slices.
- Premise: CONFIRMED - each claim the task rests on, at 6059f15 plus the staged tree: (a) 0010 has `down_revision = "0008"` (`services/api/alembic/versions/0010_erasure_export_retention.py:58`) and 0009 has `"0008"` (`0009_reports_blocks.py:44`), so two heads; (b) `tests/db/support.py:41` `HEAD_REVISION = "0010"`; (c) `composition.legal_hold()` returns `NoLegalHoldYet()` (`composition.py:82-89`), and `tests/test_legal_hold_seam.py:32-39` fails whenever a migration mentions `legal_hold` while it does (0009 does, at `0009_reports_blocks.py:95`); (d) 0009 says "`ct_jobs` and `ct_erasure` get nothing" (`0009_reports_blocks.py:24-25`) and `grants.py` gives `legal_holds` only `API` and `READONLY` (`grants.py:513-516`); (e) 20 files hold markers: `git grep -n -E '^(<<<<<<<|>>>>>>>)'` prints 2 lines per hunk and the file list matches the task's 20 (`docs/DECISIONS.md`, `grants.py`, `uow.py`, `events.py`, `app/pact/commands.py`, `ports.py`, `composition.py`, `settings.py`, the 9 migration tests, `fakes.py`, `http/conftest.py`, `test_settings.py`); (f) STORE-METADATA line 155 and 182 and RUNBOOK lines 82 to 87 read as the union review quotes them.

## Research Questions

1. What breaks in the merged tree besides the 43 marked hunks? (Answered: Evidence, "Beyond the markers".)
2. Which reads does a real `LegalHold` adapter need, and which login runs it? (Answered: Selected Approach, items 2 and 3.)
3. What do `ct_erasure` and `ct_jobs` need on `reports`, `blocks` and `legal_holds`, and nothing more? (Answered: nothing on `reports` and `blocks`; column SELECT on three `legal_holds` columns.)
4. What does erasure do with each 0009 column, and how do `user_held` and `held_subjects` read a `report_target` hold?
5. What does each of the 20 conflicts need (keep both, or code)?
6. Which tests and docs change that the markers do not show?

## Selected Approach

**Anonymise in place, with a read-only SQL `LegalHold`:** 0010 is re-pointed to 0009; 0010 grants `ct_erasure` and `ct_jobs` SELECT on exactly three `legal_holds` columns and nothing on `reports` and `blocks`; a `SqlLegalHold(engine)` adapter reads active holds by subject; every 0009 user column is classified `KEEP_PSEUDONYM`, so the completion step writes nothing to the 0009 tables; the merge resolves conflicts by keeping both sides, with three code merges (pact renewal, head assertions, `fakes.py`).

**Rationale:** the completion step already keeps every key to the user row as a pseudonym and strips ids from event payloads (`erasure.py:120-132`, round-1 decision 1 at `docs/DECISIONS.md:836`). 0009's columns are keys to `users` or, for `reports.target_id` and `legal_holds.subject_id`, a user id (profile target) or a planned-session id (session target) held without a foreign key; none is free text (reports have codes only, decision 1 of the report slice). Pseudonymising them needs no UPDATE or DELETE grant, keeps a block working for the surviving member, keeps a report and its hold intact under the admin's own freeze, and keeps 0010's new grants to three read columns.

**Pattern reference:** `PERSONAL_DATA_MAP` entries for `pact_members`, `reschedule_requests`, `forfeit_entries` as `KEEP_PSEUDONYM` (`app/erasure/model.py:69-92`); the pruner grants of `0010` (`0010_erasure_export_retention.py:149-158`) and the `RoleGrant(column_privileges=...)` shape in `grants.py:496-516`; `SqlRetentionUnit(engine)` for an adapter that owns its connections (`adapters/db/retention.py:85-100`).

**Implementation impact (preview, not a plan):**

1. Migration chain. `0010_erasure_export_retention.py`: `Revises: 0009`, `down_revision = "0009"`, docstring names 0009 (reports, blocks, legal holds) and 0010 (erasure and export) and drops "whichever slice lands second". `tests/db/support.py:41` stays `"0010"`.
2. Adapter. `adapters/legal_hold.py`: replace `NoLegalHoldYet` with `SqlLegalHold(engine)`. Read-only, one short connection per call, plain `text()` as `retention.py`:
   - `user_held(u)`: true when an active hold (`released_at IS NULL`, `subject_kind = 'report_target'`) has `subject_id = u` (a profile report's target is the user) or `subject_id` is a planned session whose `user_id = u` (a session report's target).
   - `held_subjects("user", ids)`: the same set-wise, returning the ids held that way.
   - Any other kind returns an empty set: the retention row kinds (`refresh_token`, `magic_link`, `invite`, `outbox`, `data_export`, `retention/tick.py:50-55`) name no hold subject, and `media_asset` has no mapping until the WP4 slice widens `reports.target_kind` (D6; `reports` allow only `profile` and `session`, `0009_reports_blocks.py:67`).
   - Keep the module's seam-test docstring updated.
3. Wiring. `composition.legal_hold(engine)` takes the tick's own engine, so the erasure tick reads as `ct_erasure` (`composition.py:237-252`) and retention as `ct_jobs` (`composition.py:261-270`). The seam test becomes a wiring test: composition returns a `SqlLegalHold`, `NoLegalHoldYet` is gone, a negative control proves a stub fails the check.
4. Grants (in 0010, mirrored in `grants.py` and `tests/db/test_grants.py`): `GRANT SELECT (released_at, subject_id, subject_kind) ON legal_holds TO ct_erasure` and `... TO ct_jobs`; the downgrade revokes both before the 0009 tables go. `planned_sessions` needs nothing new: `ct_erasure` already holds `SELECT (id, pact_week_id, user_id)` (`0010_erasure_export_retention.py:131`) and `ct_jobs` holds `_api()` there (`grants.py:353-357`). `reports` and `blocks` get nothing for either login, stated in the docstring and asserted.
5. Erasure map (`PERSONAL_DATA_MAP`, all `KEEP_PSEUDONYM`, `_P`): `reports.reporter_id`, `reports.closed_by` (a catalog fact the union review missed: it is a foreign key to `users`, `0009...py:57`), `reports.target_id`; `blocks.blocker_id`, `blocks.blocked_id`; `legal_holds.subject_id`, `placed_by`, `released_by`. The text columns the widened guard reads, `reports.target_kind`, `reason`, `status`, `outcome` and `legal_holds.subject_kind`, are `KEEP_NOT_PERSONAL` (`_N`). `adapters/db/erasure.py` needs no new statement. Say why in the `Handling` comments.
6. DECISIONS (slice section, round 4): each choice below marked VERIFY (David); amend the report-block section's decision 12 to point at this round.
7. Docs per F-m1 and F-m2, named open items only; no `infra/`.

**The VERIFY choices (David may overturn each):**

- V1. A block keeps working after the blocker or the blocked person is erased: the row stays, both ids as pseudonyms. Reason: an erased blocker cannot sign in again (round-1 decision 12), and an erased blocked person cannot either, so the row is dead weight but harmless; deleting it would need DELETE on `blocks`, and "block then report" (report decision 14) reads that row. Alternative: delete the erased user's blocker rows (needs `GRANT SELECT, DELETE ON blocks TO ct_erasure`).
- V2. A report under review is not kept under hold: only an admin placed hold defers completion. An open report on an erased target stays in the queue as metadata (queue shows metadata only, report decision 10). The 24-hour target (`due_at`, `report_review_hours` 24) is much shorter than the 30-day completion. Alternative: treat an open report on a user as a deferral too.
- V3. An erased reporter's report stays as filed, its `reporter_id` a pseudonym; a hold's report is not deferred by its reporter. Reason: the hold preserves the target's evidence (report decision 11 and 20), not the reporter's.
- V4. `user_held` reads a hold on a profile target by the user id and a hold on a session target through the session's owner; no other subject exists today.
- V5. Event payload keys of the trust events (`reporter_id`, `blocked_id`, `subject_id` where they equal the erased user's id) are removed by the existing sweep when the user is erased, as for every command. The `reports` and `legal_holds` rows keep the link. Lower-confidence note in the union review ("scrub also strips ids from trust events") is confirmed as intended.

## Evidence

### Codebase

- `services/api/alembic/versions/0010_erasure_export_retention.py:58` and `0009_reports_blocks.py:44` - both `down_revision = "0008"`. 0010's grant list is `_GRANTS` (`:114-164`, mirrored by `_REVOKES` `:166-201`); the downgrade guard is `_REFUSE_WITH_ERASURES` (`:215`). Only the statement lists change; ownership and function code stay.
- `0009_reports_blocks.py:51-109` - the tables. FK to `users`: `reports.reporter_id`, `reports.closed_by`, `blocks.blocker_id`, `blocks.blocked_id`, `legal_holds.placed_by`, `released_by`. Uuid with no FK: `reports.target_id`, `legal_holds.subject_id`. `blocks.pact_id`, `reports.pact_id`, `legal_holds.report_id` key to `pacts` and `reports`, not `users`. Text columns: `reports.target_kind`, `reason`, `status`, `outcome`; `legal_holds.subject_kind`. `ck_legal_holds_subject_kind` allows only `report_target` (`:105`). `ux_legal_holds_active` is a partial unique index on `(subject_kind, subject_id) WHERE released_at IS NULL` (`:110`), so the adapter's lookup is indexed.
- `tests/db/test_erasure_coverage.py:25-55, 78-96` - the guard reads `users` FKs, unkeyed uuid columns and text columns, and fails on a column missing from `PERSONAL_DATA_MAP` or `NOT_A_USER_ID`. The nine 0009 columns above plus five text columns fail it today. `closed_by` is not in the union review's list; the guard would have caught it.
- `cotraining/app/erasure/model.py:60-107` - the map; `KEEP_PSEUDONYM` is "a key to the user row, which keeps no personal column" (`:34`).
- `cotraining/adapters/db/erasure.py:120-132, 240-265` - the completion: events, rows deleted or cleared, `_CLEAR_USER` sets `erased_at`. No statement touches the 0009 tables.
- `cotraining/app/erasure/tick.py:105` - `await self._hold.user_held(request.user_id)` runs before the completion transaction; held requests are marked `held` and asked again each beat. `cotraining/app/retention/tick.py:108-114` - `held_subjects(kind, ids)` and `held_subjects(USER, users)`.
- `cotraining/app/trust/commands.py:305-329` - a hold's `subject_id` is `report.target_id` and `subject_kind = 'report_target'`. A closed report may be held (`:301-304`, decision 20).
- `cotraining/app/ports.py:1185-1196` - the `LegalHold` protocol: `user_held`, `held_subjects(kind, ids)`. No port change.
- `cotraining/composition.py:73-99` (conflict) and `:179-195`; `build_erasure_tick` `:237-252` builds an engine from `COTRAINING_DATABASE_URL_ERASURE` (login `ct_erasure`); `build_retention_tick` `:261-270` uses `create_engine_from_env()` (`ct_jobs`). Both call `legal_hold()` with no argument today (`:276`, `:294` in the merged file).
- `tests/test_tick.py:624-668` - `build_erasure_tick` and `build_retention_tick` types are asserted, so the signature change reaches them only through composition.
- `tests/fakes.py:1589-1603` - `StubLegalHold` (users and subjects sets, records what was asked); `InMemoryTrustStore.holds` exists (`:645`, `:721-748`). A fake over the in-memory trust store and sessions lets command-level tests run against the real semantics.

### Beyond the markers (what the merge breaks that no marker shows)

- `tests/db/test_reports_migration.py` (main's, not conflicted) asserts the head is `"0009"` after a default `upgrade` (`:75`, `:175`) and after a refused downgrade (`:196`). At head 0010 these fail. The downgrade-refusal test fails by `:196` as one transaction wraps every revision (the comment at `tests/db/test_migration_admin.py:287`), so a refusal in 0009 rolls back 0010's downgrade too and leaves the version at `0010`: use `HEAD_REVISION`.
- `tests/db/test_reports_migration.py:148-153` asserts `ct_jobs` and `ct_erasure` are refused `SELECT count(*)` on all three tables. After the F-M1 grant that is false for `legal_holds` only; the test must name `reports` and `blocks` refused and `legal_holds` readable in three columns, with column and write refusals asserted.
- `tests/db/test_migration_admin.py:127, 161` (conflict, keep `HEAD_REVISION`); the parametrised case at `:241-251` (keep both: `0009-without-schema-create` and `0010-without-schema-create`); the docstring at `:6-16` names 0009 and 0010 both.
- `tests/test_settings.py:142-148`: main asserts 90 keys, this slice 98; the merged count is 100 (main's 90 already counts its 2 trust keys; this slice adds 10), and both key blocks are kept.
- Nine migration tests assert `"0009"` on one side and `HEAD_REVISION` on the other: take `HEAD_REVISION` (the task says so); the other 0009 sites inside a test that downgrades or checks a pre-head state stay literal.
- `0010...py:49` docstring ("whichever slice lands second re-points", "Revision 0009 ... built in parallel") and `0009...py:24-25` ("get nothing"): 0009 is main's frozen text; leave it, and let DECISIONS decision 12 and the grants docstring carry the supersession. `docs/DECISIONS.md:859` and `:877` (the erasure slice's own "NoLegalHoldYet stays wired" lines) and `:842`, `:845` are round-4's to amend or supersede.
- `git grep` finds `NoLegalHoldYet` in `adapters/legal_hold.py`, `composition.py`, the seam test and `DECISIONS`: all four change.

### The 20 conflicts (what each needs)

- Keep both sides, no code: `docs/DECISIONS.md` (main's report-block and wp10 sections first, then this slice's, `:783-878`), `adapters/db/grants.py` (docstring only, `:36-51`, add the 0010 `legal_holds` sentence), `adapters/db/uow.py` (docstring, `trust` and `erasure`/`exports` members), `app/events.py` (the `trust` property and the `erasure`/`exports` properties), `app/ports.py` (3 spots: the unit's properties, the trust record block, the erasure/export blocks), `composition.py` (the `Container` fields `reports`, `admin` plus `erasure`, `exports`, and the second hunk at `:179-195`), `settings.py` (both setting blocks), `tests/http/conftest.py` (`reports`, `admin` plus `erasure`, `exports`), `tests/test_settings.py` (both key blocks, count 100).
- Code, not keep-both: `app/pact/commands.py:515-528` (keep BOTH checks in the loop over current members: main's `blocked_between` pair test and this slice's `erasure_requested_at` test; both raise `PARTNER_LEFT`; tests: each refusal and one pair where one member is blocked and one requested deletion); the head assertions in the nine migration test files (`HEAD_REVISION`); `tests/fakes.py` 8 hunks (imports `LegalHoldRecord` and `LegalHold`; the unit's constructor, the saved snapshots, members `trust`, `exports`, `erasure`, `snapshot` and `restore` for all three).
- The migration docstrings at `tests/db/test_migration_admin.py:6-16` merge into one sentence naming 0009 and 0010.

### Conventions Observed

- Revisions are frozen history: literals only, no `cotraining` import (`tests/test_alembic_revisions.py:8-38`); the head matrix lives in `grants.py` and `tests/db/test_grants.py` compares it with the live catalog (`services/api/AGENTS.md`, Migrations).
- Unattended decisions are numbered items in the slice's `docs/DECISIONS.md` section with VERIFY marks; round 3 is item 16 (`docs/DECISIONS.md:870-878`), so round 4 is item 17.
- Test discipline: DB tests run as the real roles against the compose Postgres (`tests/db/support.py`), one run at a time against the shared database; a negative control proves each guard.

### External

- None. No URL claim is made.

## Alternatives Evaluated

### Alternative A: delete the erased user's blocks, reports and holds' user columns

- Summary: the completion deletes `blocks` rows of the erased user and nulls or deletes `reports` they filed.
- Pros: nothing about the erased user persists in 0009 tables.
- Cons: needs DELETE and UPDATE grants for `ct_erasure` on three tables, `reports.reporter_id` and `blocker_id` are `NOT NULL` and in primary keys (`0009...py:54, 85-86`), a report row cannot go while a hold references it (`legal_holds.report_id`), and deleting a block un-blocks the surviving member's counterpart.
- Rejected because: the columns are keys to a row that holds no personal data after erasure, so deleting adds privilege and an irreversible loss without privacy gain; the existing map pseudonymises every comparable key.

### Alternative B: a `LegalHold` port call inside the unit of work (`uow.trust`)

- Summary: read holds through `uow.trust` in the erasure and retention transactions.
- Pros: one transaction, no race between the check and the completion.
- Cons: `ct_api`'s `TrustStore` runs as `ct_api` and a unit as `ct_erasure` cannot use its write-shaped methods; it changes the `LegalHold` port (`app/ports.py:1185`) and both ticks, which round 3 reviewed as Complete.
- Rejected because: the port is already keyed by user and subject "so the real adapter is a query, not a port change" (`docs/DECISIONS.md` erasure item 11). The race (a hold placed after the check and before the completion, within one beat) stays a named follow-up.

### Alternative C: grant reads on `reports` and `blocks` as well

- Summary: let the adapter join `reports` to read `target_kind` from the report row.
- Pros: exact reading by kind.
- Cons: more privilege, and no benefit: `subject_id` matches a user id or a session id and uuids do not collide in practice; `ux_legal_holds_active` keys on `(subject_kind, subject_id)`.
- Rejected because: F-M1 asks for exactly what is needed; two column-level reads on `legal_holds` plus the grants already held on `planned_sessions` suffice.

### Alternative D: renumber this slice's revision or re-order on main

- Summary: rename 0010 or make 0009 revise 0010.
- Rejected because: 0009 is on main and landed; 0010 follows it. The task fixes the order, and `HEAD_REVISION` is already `0010`.

## Open Decisions for the User

- V1 to V5 above, each marked VERIFY (David) in DECISIONS. Recommendation: accept as selected; the alternatives each cost privilege or an irreversible delete.
- Whether an erased user's reports and blocks belong in the data export (AC-9.3). Today the export's `events` section carries the events the user acted in, so a report filed or a block made appears as an event but not as a table row. Recommendation: leave out of this round; name it a follow-up. It changes the export's content (a new category read), so it needs David's decision before code.
- Whether the admin may place a hold on a target already erased (the hold would freeze a row with no personal column). Recommendation: leave allowed; it freezes nothing personal. Outside this round; a note only.

## Potential Next Research

- The race between the hold check and the completion transaction (`erasure/tick.py:105` then `_complete`) - Reason: a hold placed in between does not stop an erasure that already passed the check. Reference: `app/erasure/tick.py:101-130`; round-4 DECISIONS names it.
- `media_asset` mapping once the WP4 gate widens `reports.target_kind` - Reason: the adapter returns an empty set for any kind but `user` until then. Reference: `0009...py:67`, report-slice decision 1, D6.
- The hosted erasure login (Key Vault secret, `main.bicep`, `verify.mjs`) and the `overdue=` weekly check - Reason: named open items only in RUNBOOK; the infra work is David's slice. Reference: union review F-m2, erasure decision 7.
- A real export sink and the in-app screens and web link for deletion - Reason: store answer waits on them. Reference: erasure decision 13, `docs/STORE-METADATA.md:182`.

## Plan input: every path the round writes

The plan lists all as writes (paths under `services/api/` unless `docs/`, `packages/` or `.rpi-tracking/`):

- The 20 conflicted files: `docs/DECISIONS.md`, `cotraining/adapters/db/grants.py`, `adapters/db/uow.py`, `app/events.py`, `app/pact/commands.py`, `app/ports.py`, `composition.py`, `settings.py`, `tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_migration_admin.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py`, `tests/fakes.py`, `tests/http/conftest.py`, `tests/test_settings.py`.
- The round's other files: `alembic/versions/0010_erasure_export_retention.py`, `cotraining/adapters/legal_hold.py`, `cotraining/app/erasure/model.py`, `tests/test_legal_hold_seam.py`, `tests/db/test_grants.py`, `tests/db/test_erasure_coverage.py` (only if the 0009 negative controls need it), `tests/db/test_reports_migration.py`, a new `tests/db/test_legal_hold_store.py` (the adapter as `ct_erasure` and `ct_jobs`, a held and a released subject, the refused reads on `reports` and `blocks`), `tests/db/test_erasure_store.py` (a held user's request waits, a released one completes, a block and a report survive), `tests/app/test_pact_commands.py` and `tests/app/test_erasure_tick.py` or `test_retention_tick.py` where the fake hold changes, `tests/test_tick.py` if the composition signature moves it, `docs/STORE-METADATA.md`, `docs/RUNBOOK.md`, `services/api/AGENTS.md` (the legal-hold and grants sentences), and the generated contract only if a route changes (none is planned).
- `.rpi-tracking/` plan, changes, review and findings files of round 4.
- Verification: `node scripts/check.mjs` exits 0 with the slice staged (Postgres up, `uv sync`, `npm ci` first) and `git grep -n -E '^(<<<<<<<|>>>>>>>)'` prints nothing; also `npm run check -w @cotraining/contracts` runs inside check.
