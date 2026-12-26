<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-pact-api-r2 | agent: research:wp2-pact-api-r2 -->
# Research: wp2-pact-api round 2 (pact revision runs as the hosted admin)

**Commit:** 4fb8694d11d6e20719e1383a575ce1146f243a01
**Branch:** run/wp2-pact-api-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp2-pact-api-r2 of C:/dev/cotraining)
**Date:** 2026-12-26

Round 2 of slice wp2-pact-api (CoTraining W4). wp1-identity-hosting landed revisions 0001 and 0002 with guarded schema-CREATE grants so the full migration runs as the Azure Flexible Server admin (a non-superuser CREATEROLE role). Revision 0003 (pacts) does not have them yet; the hosting union review (RT1, RT2) says the second slice to land adds them. This research fixes what round 2 changes. Repo rules read: CLAUDE.md. The AGENTS.md, services/api/AGENTS.md, docs/DEPLOY.md and docs/DECISIONS.md were read for the parts this round touches (DECISIONS lines 302 to 345, DEPLOY lines 35 and 49, AGENTS.md references). The verification command comes from the repo's CLAUDE.md: `node scripts/check.mjs --full`. Dependencies are not installed in this research stage (it writes no code and runs no checks).

## Scope and Success Criteria

- Scope in: (1) guarded grant and revoke in `services/api/alembic/versions/0003_pacts.py`; (2) `services/api/tests/db/test_migration_admin.py` head pin and table list to 0003, plus a 0003 strip control; (3) qualify W4 decision references by slice; (4) the two round-1 minors F-m1 and F-m2 if cheap and safe. Out: `cotraining/domain/`, `apps/`, `infra/`, revisions 0001 and 0002.
- Assumptions: A1, the guard text is copied verbatim from 0002 so the three revisions stay one pattern. A2, no hosted database has been migrated (DECISIONS hosting decision 13), so editing 0003 in place is allowed. A3, the round-1 tree is what the review judged Complete.
- Success criteria for this research:
  - the planner can write the 0003 edit and the test edit without re-reading the revisions;
  - every ambiguous decision reference is listed with its file and line, and the ones outside round-2 ownership are named.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --slug wp2-pact-api-r2 --repo <worktree> --term 0003_pacts --term _SCHEMA_CREATE_GRANT --term pact-api-r2` exited 1 with 26 hits. Dispositions: the `0003_pacts` pickaxe and file hits (4fb8694, de18317, round-1 plan, changes, research and seals, in this and the sibling worktree wp2-pact-api) are round 1, related, not this change. The hosting-r2 commits 40ab52c and 4b9699f and its plan, changes and union-review files hold `_SCHEMA_CREATE_GRANT` or name `0003_pacts` as a landing note: related (they define the pattern and request this round). Nothing carries the 0003 guard: `0003_pacts.py` upgrade has no grant (read below). The worktrees w4-union-hosting-r2 and w4-union-pact-r2 hold only the same review logs.
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - (a) 0003 `upgrade()` runs `ALTER TABLE ... OWNER TO ct_owner` per table with no schema grant: `services/api/alembic/versions/0003_pacts.py:97-103` (its last lines; the loop at the `for table in TABLES` block). (b) 0001 and 0002 hold the guard: `0002_identity.py:134-146` defines `_SCHEMA_CREATE_GRANT` and `_SCHEMA_CREATE_REVOKE`, `0002_identity.py:155` runs the grant, `:159` the revoke; `0001_domain_events.py:181-193` and `:227`, `:232`. (c) `test_migration_admin.py` pins head `("0002",)` at two assertions (the full-upgrade test, before and after the rerun) and its table list is `("domain_events", *IDENTITY_TABLES)`. (d) 0003 `down_revision = "0002"` (`0003_pacts.py:22`), so head is 0003 in this tree.

## Research Questions

1. What exactly must 0003 add, and where, so it matches 0001 and 0002?
2. What changes in `test_migration_admin.py`, and does a 0003 strip control fit the existing `STRIPPED` shape?
3. Which W4 decision references are ambiguous, and which of them can this round edit?
4. Can the round-1 minors F-m1 and F-m2 be fixed cheaply and safely?
5. What does the negative control look like?

## Selected Approach

Copy the guarded grant and revoke from 0002 into 0003, extend the admin test to head 0003 with a fourth strip control, qualify references in the files this round owns plus a convention note in the DECISIONS pact section, fix F-m1 in code with a test, and add F-m2 as a database test.

**Rationale:** The pattern is already proven in two revisions and a test that fails when it is removed; 0003 only repeats it. F-m1 has a one-line cause with the settings-driven helper already present. F-m2 needs only the existing `PactRig` on the real database.

**Pattern reference:** `0002_identity.py:134-159` (constants, grant before the owner loop, revoke after it); `test_migration_admin.py` `STRIPPED` list and `_strip` (which refuses a strip that changes nothing).

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0003_pacts.py`: add `_SCHEMA_CREATE_GRANT` and `_SCHEMA_CREATE_REVOKE` (same DO blocks as 0002:134-149); `upgrade()` runs the grant after `_CREATE`, then the owner loop, then the revoke, then `_GRANTS`. Docstring gains a sentence naming the guard and the hosted admin.
- `services/api/tests/db/test_migration_admin.py`: head `"0003"` at both version asserts; `PACT_TABLES = ("pacts", "pact_members", "invites")` added to the owner loop, the downgrade-absent loop and the docstring; new `STRIPPED` param `0003_pacts.py`, line `    op.execute(_SCHEMA_CREATE_GRANT)\n`, `permission denied for schema public`, id `0003-without-schema-create`. The final end-state assert (ct_owner has no CREATE on public) already covers the revoke.
- `services/api/cotraining/app/pact/commands.py` (F-m1): after `starts_on = week_start_date(...) + 1 week`, advance one week while `plan_lock_at(starts_on, zone, settings) <= now`; test at Sunday 20:00 plus one minute (and exactly 20:00) in `tests/app/test_pact_commands.py`.
- `services/api/tests/db/test_pact_events.py` (F-m2): a race of two accepts of two different invites on one pact, by two users, with `asyncio.gather`; expect one success and one `InviteNotFound`, two members.
- Docs: `docs/DEPLOY.md:35` and `:49`, DECISIONS (below).

## Evidence

### Codebase

- `services/api/alembic/versions/0003_pacts.py:1-18` - docstring "Expand only"; imports only `op`; no schema grant. `upgrade()` at the end: `_CREATE` loop, then per table `ALTER TABLE {table} OWNER TO ct_owner` and `REVOKE ALL ... FROM PUBLIC`, then `_GRANTS`. `downgrade()` drops the tables in reverse order, so no revoke is needed there (the revoke runs inside the upgrade transaction).
- `services/api/alembic/versions/0002_identity.py:134-159` - guard constants: `DO $$ BEGIN IF NOT (SELECT rolsuper FROM pg_roles WHERE rolname = current_user) THEN GRANT/REVOKE CREATE ON SCHEMA public ... ct_owner; END IF; END $$`; grant before the owner loop (`:155`), revoke after (`:159`). The superuser path skips both, so compose and every other test are unchanged.
- `services/api/alembic/versions/0001_domain_events.py:181-193, 227, 232` - same constants. 0001 also grants the five roles to the admin (`_grant_roles_to_admin_sql`, wall 1); 0003 needs no part of that, because the admin already holds SET and INHERIT on `ct_owner` from 0001 (hosting decisions 14 and 15). Non-hosted case recorded in decision 15.
- `services/api/tests/db/test_migration_admin.py` - full-upgrade test asserts head `("0002",)` twice and owners for `("domain_events", *IDENTITY_TABLES)` and absence on downgrade; `STRIPPED` has three params; `_strip` asserts the line occurs exactly once, so a 0003 param works only if the constant line appears once in 0003 (it will, in `upgrade()` only). `_database_owner_admin` grants roles WITH ADMIN, no SET, no INHERIT, matching Azure. `test_a_strip_of_an_absent_line_is_refused` is unaffected.
- Negative control is therefore already encoded: with the line stripped, 0003 fails at `ALTER TABLE pacts OWNER TO ct_owner` with `permission denied for schema public` (the message 0002's control shows). The task's manual control is the same removal in the real file followed by `git checkout --`; the STRIPPED param makes it permanent.
- F-m1: `services/api/cotraining/app/pact/commands.py:322` `starts_on = week_start_date(now, zone) + timedelta(weeks=1)`. `domain/planning_rules.py:45-56` `plan_lock_at(week_start_day, tz, settings)` returns the lock instant for a Monday (Sunday 20:00 default); `decide_lock` (`:59`) locks at or after `lock_at`, so a lock at exactly `now` has passed. `settings` is `self._settings` (used at commands.py:288). `plan_lock_at` is in `cotraining.domain.planning_rules`; `commands.py` already imports `cotraining.domain.zone_time` and `cotraining.domain.pact` (`:45-63`), so no layering change. Existing tests at `tests/app/test_pact_commands.py:219,228` use a Monday and a Wednesday: both keep their `starts_on` (12-28, 03-15). DECISIONS pact decision 8 states "first local Monday strictly after the activation date (so the first plan lock ... is still ahead)": the fix makes that sentence true.
- F-m2: `tests/app/test_pact_commands.py:158` is the sequential fake test; `tests/db/test_pact_store.py:141` races one code. `tests/db/test_pact_events.py` has `PactRig` (real database as `ct_api`, a `user()` helper, `pacts` service) and `joined()`. `accept_invite` (`commands.py:272-296`) locks the pact with `lock_pact` before counting members, which is what the test pins. Note `mark_invite_accepted`'s single-use guard does not help here (different invite ids), so only the row lock stops a third member; removing the lock would turn the test red if the second accept's member count ran before the first committed.
- Ambiguous W4 decision references (file:line, which section they mean):
  - `docs/DEPLOY.md:35` "W4 decisions 10 and 14" = hosting (10 unverified facts; 14 the two walls); `:49` "W4 decision 5" = hosting (event jobs get no secret).
  - `infra/main.bicep:60` (7), `:411` (5), `:615` (3): hosting; infra is forbidden to edit this round.
  - `services/api/AGENTS.md:22` "W4 decisions 2 and 9", `:89` "W4 decisions 2 to 8" and "W4 decision 9": pact-api. Round 1 edited this file (11 lines changed in 4fb8694).
  - pact-api code comments: `adapters/db/uow.py:56`, `app/pact/commands.py:6,264,391,427,513`, `app/pact/model.py:13,38`, `app/ports.py:66,269`, `composition.py:82`. Comments in round-1 files; domain/ is not among them.
  - `0001_domain_events.py:16` "W4 round 2 decision 13" is already qualified; revisions are out of bounds.
  - DECISIONS has two sections headed "## W4 decisions" (`docs/DECISIONS.md:302` hosting, `:327` pact-api), both numbered from 1, plus hosting "Round 2" decisions 13 to 17 that continue the same list.

### External

- None. No cloud call is allowed (D6); the Azure facts stay unproven until David's first `mode: migrate` (DEPLOY.md:35).

### Conventions Observed

- Guarded grant before the owner loop and revoke right after, so the end-state ACL equals the superuser path's - `0001_domain_events.py:227-232`, `0002_identity.py:155-159`, hosting decision 14.
- A negative control per guard in `STRIPPED`, with `_strip` refusing a no-op strip - `test_migration_admin.py`.
- Repeated wave headings are tolerated; the repo has two W3 sections (hosting union RT2 note) - `docs/DECISIONS.md:178,193,213,258,275`.
- Frozen history: revisions carry literals, never imports from `cotraining` - `0003_pacts.py` docstring.

## Alternatives Evaluated

### Alternative A: one shared helper module for the grant SQL

- Summary: move the two constants into an importable module used by all three revisions.
- Pros: one definition.
- Cons: touches 0001 and 0002 (out of bounds) and breaks the "frozen history, literals only" rule.
- Rejected because: the revisions are explicitly off limits and 0001 and 0002 already duplicate the constants (`0001:181-193`, `0002:134-149`).

### Alternative B: a permanent grant of CREATE on public to ct_owner

- Summary: grant once and never revoke.
- Cons: leaves an ACL entry that blocks `DROP ROLE` on downgrade (hosting decision 14).
- Rejected because: decision 14 chose the temporary grant for exactly that reason.

### Alternative C: F-m1 by correcting decision 8 instead of the code

- Summary: state that a Sunday-evening activation starts on a Monday whose lock has passed.
- Pros: no code change.
- Cons: leaves a pact whose first week cannot be planned in time; W6 would have to special-case it.
- Rejected because: the review's first recommended action is the code fix, it is three lines, and decision 8's stated intent matches the fix. This is a behaviour change only for activations after the Sunday lock (the start moves one week later), nothing reads `starts_on` before W6, and none of the four pact rules changes.

### Alternative D: qualify every reference including infra and code comments

- Pros: no ambiguity anywhere.
- Rejected because: `infra/` is forbidden and comments in `domain/`-adjacent files are outside the named ownership; a convention note in the DECISIONS pact section resolves them with no code edit (see Open Decisions).

## Open Decisions for the User

- Qualify references beyond the owned files - recommendation: edit `docs/DEPLOY.md:35` and `:49` ("W4 hosting decisions 10 and 14", "W4 hosting decision 5"), `services/api/AGENTS.md:22` and `:89` ("W4 pact-api decisions ..."; a round-1 file, docs only), retitle the two DECISIONS headings with no renumbering (the existing headings already carry the slice, so add the qualifier `hosting` or `pact-api` to the "W4 decisions" phrase in text), and add one sentence under the pact-api heading: unqualified "W4 decision N" in `services/api` source and comments means this section, in `infra/` the hosting section. Leave `infra/main.bicep` references and the code comments, and record that. Proceeding on this recommendation as the default.
- F-m1 fix (code) versus text correction - recommendation: code fix (Alternative C). Proceeding on it; David may revert to the text correction.

## Potential Next Research

- Tick wiring of `expire_pauses` and `complete_due` - Reason: pact-api decision 9, W6. Reference: `commands.py:427`.
- Left minors, to record in the plan and changes: none of the round-1 NOTEs are fixed except as listed; F-m1 and F-m2 are both planned. If F-m2's two-code race proves flaky on the database it is dropped and recorded with that reason, not retried blindly.
- Linux: the test environment here is Windows; the 0003 grant runs inside the same migration transaction as 0001 and 0002, no new platform risk, but Linux CI has not run (no remote).
