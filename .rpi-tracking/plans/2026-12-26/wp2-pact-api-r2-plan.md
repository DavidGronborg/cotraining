<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-pact-api-r2 | agent: plan:wp2-pact-api-r2 -->
# Implementation Plan: wp2-pact-api round 2 (revision 0003 runs as the hosted admin)

**Research:** `.rpi-tracking/research/2026-12-26/wp2-pact-api-r2-research.md`
**Date:** 2026-12-26
**Task kind:** change - STAGE-INPUT taskKind; research Start Gates record the same kind, no blocking gate (already shipped NO, premise CONFIRMED)
Recurrence verdict: DOWN - the class "a revision that migrates only as a superuser" goes down because the admin test runs every revision to head as a non-superuser, pins the head and carries one stripped-grant control per revision, so a revision without the guard fails the test on its landing

Repo: C:/dev/cotraining, worktree C:/dev/af-wt/wp2-pact-api-r2, branch run/wp2-pact-api-r2, research commit 4fb8694. Repo rules from `CLAUDE.md` (no CLAUDE.md gap: the verification command is the repo's own, `node scripts/check.mjs --full`). The plan was written in the planner's own context (no Agent tool in a workflow role agent). Line numbers below were re-read on 4fb8694 by the planner.

## Overview

Give revision 0003 the guarded schema-CREATE grant and revoke that 0001 and 0002 carry, move the hosted-admin migration test to head 0003 with the pact tables and a 0003 control, qualify the W4 decision references by slice, and fix the round-1 minors F-m1 (Sunday-evening start) and F-m2 (no database race of two invites).

## Objectives

### User Requirements

- "give revision 0003 (services/api/alembic/versions/0003_pacts.py) the same guarded GRANT CREATE ON SCHEMA public TO ct_owner before its owner loop and the revoke after it, following the pattern revisions 0001 and 0002 now use for a non-superuser CREATEROLE admin" — Source: task; hosting union review RT1.
- "move services/api/tests/db/test_migration_admin.py's head pin and table list to 0003 with the pact tables" — Source: task; RT1.
- "qualify the W4 decision references by slice (hosting or pact-api) where they are now ambiguous, in docs/DEPLOY.md and the DECISIONS sections" — Source: task; RT2.
- "Negative control: without the 0003 grant, the full-upgrade admin test fails with permission denied for schema public; restore with git checkout --" — Source: task.
- "Also fix the round-1 review's two minors if cheap and safe; record each one you leave with its reason. Keep everything else from round 1." — Source: task; review `.rpi-tracking/reviews/2026-12-22/wp2-pact-api-review.md` F-m1 (RT3) and F-m2 (RT4).
- "`node scripts/check.mjs --full` exits 0 with this slice's files staged; ... round 1's 404 enumerator control still passes" — Source: task, Verification.
- Bounds: synthetic only (example.test names), no secrets, no cloud call, no git remote, no push or realtime (D6) — Source: task.

### Derived Objectives

- A permanent 0003 control in `STRIPPED`, so the task's manual negative control stays encoded — Derived from: research §Selected Approach, §Evidence (negative control).
- The temporary grant leaves no ACL entry: the existing end-state assert (`has_schema_privilege(ct_owner, public, CREATE)` is false) covers 0003's revoke — Derived from: research §Evidence; hosting decision 14.
- `starts_on` is the first Monday whose plan lock is still ahead, which is what pact-api decision 8 already says — Derived from: research §Evidence F-m1, §Alternatives C.
- The stale "both revisions" sentence in `services/api/AGENTS.md:50` names three revisions — Derived from: docs ship with the code; research §Open Decisions (AGENTS.md edits).

## Root Cause and Fix

N/A - change: the task kind is change. The gap (0003 alters owners with no schema grant) is a known landing note from the hosting union review, not a defect found in production; nothing hosted has been migrated (hosting decision 13).

## Context

### Files this plan touches

- `services/api/alembic/versions/0003_pacts.py` — modify (constants, grant/revoke in `upgrade()`, docstring)
- `services/api/tests/db/test_migration_admin.py` — modify (docstring, `PACT_TABLES`, head pins, table loops, `STRIPPED` param)
- `services/api/cotraining/app/pact/commands.py` — modify (F-m1: `sign()` activation block, lines 318-323; one import)
- `services/api/tests/app/test_pact_commands.py` — modify (F-m1 tests after line 235)
- `services/api/tests/db/test_pact_events.py` — modify (F-m2 race test)
- `docs/DEPLOY.md` — modify, decision references only (lines 35 and 49)
- `docs/DECISIONS.md` — modify (pact-api section: reference note and round-2 decisions; hosting section: qualifying edits only)
- `services/api/AGENTS.md` — modify (lines 22, 50, 89; see Open Decisions O1)
- `services/api/alembic/versions/0002_identity.py` — read-only reference (lines 132-160, the pattern to copy)
- `services/api/alembic/versions/0001_domain_events.py` — read-only reference
- `services/api/cotraining/domain/planning_rules.py` — read-only (`plan_lock_at`, lines 45-56)
- `services/api/cotraining/adapters/db/pacts.py`, `services/api/cotraining/adapters/db/uow.py` — read-only (`_LOCK_PACT` line 53, `SqlPactStore`, `SqlUnitOfWork.pacts` line 55); `pacts.py` is edited only transiently in the F-m2 negative control and restored
- `.rpi-tracking/changes/2026-12-26/wp2-pact-api-r2-changes.md` — the implementer's log (not a source file)

### Standards to follow

- Repo `CLAUDE.md` and `AGENTS.md` — commands, synthetic data, no secrets, AC-X12 stop list (no change to the four pact rules: F-m1 changes the handler's start date, not a rule; pact-api decision preamble says every transition still runs through `cotraining.domain.pact.decide`).
- `services/api/AGENTS.md` — layering (`app` may import `domain`; `commands.py:45-63` already imports `cotraining.domain.*`), clock/random guard and literal scan (`tools.scan`): no numeric literal for the week or the lock time; use `timedelta(weeks=1)` as line 322 does and `self._settings`.
- Frozen history (0003 docstring): the revision holds literals, never imports from `cotraining` or from 0001/0002.
- Git stores LF, the Windows tree is CRLF: `_strip` folds `\r\n` already (`test_migration_admin.py:169`).

### External dependencies

- PostgreSQL 16 in `infra/compose.yaml` (tests and `--full` smoke) via Docker; `uv` with Python 3.12; Node 22.13+; the Bicep CLI for `infra/verify.mjs`. No new dependency.

## Adjacent Code

- `0002_identity.py:132-160` — the same grant/revoke around its owner loop; unchanged (revisions 0001 and 0002 are out of bounds).
- `0001_domain_events.py:181-193, 227, 232` — grants the five roles to the admin with SET and INHERIT (wall 1); 0003 relies on it like 0002 (hosting decision 15); unchanged.
- `0003_pacts.py` `downgrade()` — drops the three tables; needs no grant (dropping is an owner right the admin holds through its membership in `ct_owner`); unchanged.
- `test_migration_admin.py:176-180` `test_a_strip_of_an_absent_line_is_refused` — strips from 0002; unchanged.
- `test_migration_admin.py:197-199` — the stripped-run asserts that nothing of 0001/0002 is left; true for a 0003 failure too (one transaction); comment widened to "0001 to 0003".
- `tests/db/test_pact_store.py:141` — races one code at store level; unchanged (F-m2 adds the two-code race at service level).
- `tests/app/test_pact_commands.py:219,228` — Monday and Wednesday activations; must keep `starts_on` 2026-12-28 and 2027-03-15 (characterisation).
- `infra/main.bicep:60, 411, 615` and pact-api code comments (`commands.py:6,264,391,427,513` and others) — unqualified "W4 decision N"; left as they are (infra forbidden, comments covered by the reference note), except the comment on the line F-m1 edits.

## Simplest Version Considered

The smallest change that meets the three required items: two constants and two `op.execute` lines in 0003, `"0002"` to `"0003"` twice plus the pact tables in the admin test, and "hosting" inserted into the two DEPLOY.md references. This plan adds: a permanent `STRIPPED` control for 0003 (so the negative control does not live only in a log), a reference note and a round-2 decision block in DECISIONS (the pact-api round-2 numbers would otherwise collide with hosting's "W4 round 2 decision 13 to 17" references in 0001, 0002 and the admin test), the two round-1 minors (the task asks for them if cheap and safe; both are a few lines with a test) and the AGENTS.md lines (one becomes false once 0003 grants too).

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per `CLAUDE.md` in the worktree: `uv sync --project services/api` and `npm ci`; start Docker if it is not running.
  - Why: task ("The worktree is fresh: install what CLAUDE.md says before running checks").
  - Success: both commands exit 0.
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Baseline the round-1 tree: run `uv run --directory services/api pytest tests/db/test_migration_admin.py tests/app/test_pact_commands.py tests/db/test_pact_events.py` and record the result in the changes log. Expected: the full-upgrade admin test fails (head is 0003, the test pins 0002, and 0003 has no grant), every other test passes.
  - Why: characterisation before change (research §Premise (c), (d)).
  - Success: the log records the counts and the failing test's message.
  - Validation: the pytest command above.

### [ ] Phase 1: Revision 0003 runs as the hosted admin

<!-- parallelizable: false -->

- [ ] Step 1.1: In `services/api/alembic/versions/0003_pacts.py`, after `_GRANTS` (ends line 104) and before `def upgrade()`, add `_SCHEMA_CREATE_GRANT` and `_SCHEMA_CREATE_REVOKE` copied byte for byte from `0002_identity.py:132-149`, with its two-line comment ("Temporary, for a non-superuser admin only ... Literals, not imported from 0001 (frozen history).") adjusted to "not imported from 0001 or 0002".
  - Why: user requirement 1; research §Selected Approach, Assumption A1.
  - Success: both constants exist; each `DO $$` block is identical to 0002's.
  - Validation: `uv run --directory services/api ruff check` and `ruff format --check`
- [ ] Step 1.2: In `upgrade()`, add `op.execute(_SCHEMA_CREATE_GRANT)` after the `_CREATE` loop and before `for table in TABLES:`, and `op.execute(_SCHEMA_CREATE_REVOKE)` after that loop and before the `_GRANTS` loop. The line `    op.execute(_SCHEMA_CREATE_GRANT)\n` must occur exactly once in the file.
  - Why: user requirement 1; pattern `0002_identity.py:155,159`.
  - Success: `upgrade()` order is create, grant, owner loop, revoke, grants; `grep -c "op.execute(_SCHEMA_CREATE_GRANT)" 0003_pacts.py` prints 1.
  - Validation: the grep above.
- [ ] Step 1.3: Extend the 0003 docstring with one paragraph: when `current_user` is not a superuser (the hosted admin), the upgrade grants `ct_owner` CREATE on `public` for its ownership changes and revokes it after, as revisions 0001 and 0002 do (W4 hosting round 2 decision 14); it relies on 0001 having given that admin SET and INHERIT on `ct_owner` (W4 hosting round 2 decision 15). Edited in place on 2026-12-26: applied nowhere hosted (W4 hosting round 2 decision 13).
  - Why: research §Implementation impact; Assumption A2.
  - Success: the docstring names the guard and its decisions, qualified by slice.
  - Validation: (manual verification) read the docstring.

### [ ] Phase 2: The admin test reaches head 0003

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/tests/db/test_migration_admin.py`, add `PACT_TABLES = ("pacts", "pact_members", "invites")` after `IDENTITY_TABLES` (line 43); replace `("0002",)` with `("0003",)` at lines 109 and 128; make both table loops (lines 113 and 132) iterate `("domain_events", *IDENTITY_TABLES, *PACT_TABLES)`.
  - Why: user requirement 2; research §Evidence (test file).
  - Success: the full-upgrade test pins head 0003 and checks owner and drop of all nine tables.
  - Validation: `uv run --directory services/api pytest tests/db/test_migration_admin.py -k full_upgrade`
- [ ] Step 2.2: Append to `STRIPPED` (after line 162) `pytest.param("0003_pacts.py", "    op.execute(_SCHEMA_CREATE_GRANT)\n", "permission denied for schema public", id="0003-without-schema-create")`.
  - Why: derived objective (permanent negative control); research §Selected Approach.
  - Success: `pytest --collect-only` lists four `test_upgrade_as_the_admin_fails_without_the_fix` cases and all pass.
  - Validation: `uv run --directory services/api pytest tests/db/test_migration_admin.py -v`
- [ ] Step 2.3: Update the module docstring (lines 5-6): "Revisions 0001, 0002 and 0003 grant both ..." for wall 2 (0001 alone grants wall 1), and qualify "(W4 round 2 decisions 13 and 14)" to "(W4 hosting round 2 decisions 13 and 14)"; widen the comment at line 197 to "nothing of 0001 to 0003 is left behind".
  - Why: user requirement 3 (this file is in the slice's ownership); docs truth.
  - Success: the docstring names three revisions and a qualified reference.
  - Validation: (manual verification) read lines 1-13.
- [ ] Step 2.4: Negative control (task). Stage `0003_pacts.py` first (`git -C <worktree> add services/api/alembic/versions/0003_pacts.py`) so `git checkout --` restores the round-2 version from the index, not round 1 from HEAD. Delete the line `    op.execute(_SCHEMA_CREATE_GRANT)` from the real file, confirm `grep -c` prints 0 (the edit took effect), run `pytest tests/db/test_migration_admin.py -k full_upgrade`, and expect a failure containing `permission denied for schema public`. Restore with `git -C <worktree> checkout -- services/api/alembic/versions/0003_pacts.py`, confirm `grep -c` prints 1 and `git diff -- <file>` is empty, rerun and expect a pass. Record both outputs in the changes log.
  - Why: user requirement 4.
  - Success: red with that message, then green; the file equals its staged version.
  - Validation: the commands above.

### [ ] Phase 3: Round-1 minors

<!-- parallelizable: false -->

- [ ] Step 3.1 (F-m1, test first): In `services/api/tests/app/test_pact_commands.py`, after `test_the_end_date_crosses_a_dst_change_in_the_pact_zone` (ends line 235), add `test_activation_after_the_sunday_lock_starts_a_week_later`: three cases with `world.clock.at` set before the users are created (as line 228 does), in the pact zone (CET): 2026-12-27 18:59 UTC (19:59 local, lock ahead) gives `starts_on == date(2026, 12, 28)`; 2026-12-27 19:00 UTC (exactly 20:00, lock at or after = passed, `decide_lock` `planning_rules.py:59`) gives `date(2027, 1, 4)`; 2026-12-27 19:01 UTC gives `date(2027, 1, 4)` and `ends_at == datetime(2027, 1, 31, 23, 0, tzinfo=UTC)` for 4 weeks. Use a parametrize or three short tests, whichever the file's style uses. Run it before Step 3.2 and record that the two later cases fail (`2026-12-28`).
  - Why: review F-m1 (RT3); research §Evidence F-m1.
  - Success: the new cases fail on the round-1 code with the old date.
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k sunday_lock`
- [ ] Step 3.2 (F-m1, fix): In `services/api/cotraining/app/pact/commands.py`, import `plan_lock_at` from `cotraining.domain.planning_rules` (alphabetical among the `cotraining.domain` imports, lines 45-63), and after line 322 add `while plan_lock_at(starts_on, zone, self._settings) <= now: starts_on += timedelta(weeks=1)`. Change the comment at lines 319-320 to: the pact starts the first local Monday whose plan lock is still ahead and ends `length_weeks` later at local midnight (W4 pact-api decision 8).
  - Why: review F-m1; pact-api decision 8 ("so the first plan lock ... is still ahead"); research §Alternatives C (code fix chosen).
  - Success: Step 3.1's cases pass; lines 219 and 228 tests still give 2026-12-28 and 2027-03-15.
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py` and `uv run --directory services/api python -m tools.scan`
- [ ] Step 3.3 (F-m2): In `services/api/tests/db/test_pact_events.py`, add `test_two_invites_raced_never_add_a_third_member(rig)`: users a, b, c via `rig.user()`; `rig.pacts.create(a, 1, None)`; two `issue_invite` codes; a second `PactService` built like `PactRig.__post_init__` (lines 33-39) whose `uow_factory` returns a test-local `SqlUnitOfWork` subclass whose `pacts` property returns a `SqlPactStore` subclass whose `members()` awaits `asyncio.sleep(0.05)` after the read (holding the pact row lock, the pattern of `test_pact_store.py:160`); `asyncio.gather(..., return_exceptions=True)` of `accept_invite(b, first)` and `accept_invite(c, second)`; assert exactly one `PactView` and one `InviteNotFound`, and `rig.pact_counts()["pact_members"]` grew by exactly one (two members on the pact). Types must pass mypy strict (subclasses, no `Any` proxy).
  - Why: review F-m2 (RT4); research §Evidence F-m2.
  - Success: the test passes.
  - Validation: `uv run --directory services/api pytest tests/db/test_pact_events.py -k raced`
- [ ] Step 3.4 (F-m2 negative control): delete ` FOR UPDATE` from `_LOCK_PACT` in `services/api/cotraining/adapters/db/pacts.py:53` (unstaged; confirm with `grep -c "FOR UPDATE" pacts.py` that the count dropped), run Step 3.3's test and expect a failure (both accepts succeed, three members); restore with `git -C <worktree> checkout -- services/api/cotraining/adapters/db/pacts.py`, confirm `git diff` is empty for that file, rerun green. Record both outputs. If the unlocked run passes (the race did not overlap), raise the sleep once to 0.2 s and repeat; if it still passes, drop the test and record F-m2 as left with that reason (research §Potential Next Research), never retry blindly.
  - Why: a race test that cannot fail is decoration (rpi-plan Falsifiable Verification).
  - Success: red without the lock, green with it; `pacts.py` unchanged at the end.
  - Validation: the commands above.

### [ ] Phase 4: Decision references and docs

<!-- parallelizable: false -->

- [ ] Step 4.1: In `docs/DEPLOY.md:35` change "(W4 decisions 10 and 14)" to "(W4 hosting decisions 10 and 14)" and at `:49` "(W4 decision 5)" to "(W4 hosting decision 5)". No other DEPLOY.md change.
  - Why: user requirement 3; RT2; research §Evidence (ambiguous references).
  - Success: `grep -n "W4 decision" docs/DEPLOY.md` prints nothing.
  - Validation: the grep above.
- [ ] Step 4.2: In `docs/DECISIONS.md`, under the pact-api heading (line 327) add one paragraph after the preamble (line 329): "References. The two W4 sections number their decisions from 1, and the hosting section's round 2 continues at 13. A reference says the slice: 'W4 hosting decision N' or 'W4 pact-api decision N' ('W4 hosting round 2 decision N'). Older unqualified references stay as written: in `infra/`, in revisions 0001 and 0002, in `services/api/tests/db/test_migration_admin.py` and wherever 'W4 round 2' appears they mean the hosting section; in the rest of `services/api` (code, comments, tests) they mean this section."
  - Why: user requirement 3; research §Open Decisions (convention note instead of editing infra and comments).
  - Success: the paragraph exists; no decision is renumbered.
  - Validation: (manual verification) read lines 327-335.
- [ ] Step 4.3: In the hosting section of `docs/DECISIONS.md` (lines 302-325), qualify only references to other W4 decisions that leave the section ambiguous (for example a "W4 decision N" or "decision N" that points into the pact-api section, or hosting decision 5's "later slices (pact)"); a self-reference inside the section ("decision 3", "decision 14") stays. Record in the changes log each edit made or "none needed" with the lines read.
  - Why: task ("plus the qualifying edits in the hosting section's references").
  - Success: every cross-section W4 reference in lines 302-325 names its slice; the hosting numbering and content are otherwise unchanged.
  - Validation: `grep -n "W4 decision" docs/DECISIONS.md` reviewed line by line in the log.
- [ ] Step 4.4: In the pact-api section, after decision 14 (line 344), add "**Round 2 (slice `wp2-pact-api-r2`, 2026-12-26).**" with a one-line preamble (taken unattended on the plan's recommendation; nothing deployed, no cloud call) and decisions numbered 15 onward: 15, revision 0003 gets the guarded grant and revoke (hosting union review RT1), edited in place under the same condition as W4 hosting round 2 decision 13, and `test_migration_admin.py` now runs to head 0003 with a fourth control; this replaces decision 14's "a hosted migration step for revision 0003": the existing `mode: migrate` runs it; 16, F-m1: `starts_on` is the first Monday whose plan lock is still ahead (makes decision 8 true; an activation at or after the Sunday lock starts a week later); 17, F-m2: the two-invite race test on the database and its control; 18, the reference convention (Step 4.2) and the references qualified. Use qualified references throughout. If Step 3.4 dropped F-m2, decision 17 records it as left with its reason instead.
  - Why: user requirements 3 and 5; the repo records each round's decisions (hosting round 2 pattern, line 319).
  - Success: the block exists; every W4 reference in it is qualified.
  - Validation: (manual verification) read the block.
- [ ] Step 4.5: In `services/api/AGENTS.md`: line 50, "both revisions grant `ct_owner` CREATE on `public`" becomes "revisions 0001, 0002 and 0003 grant ..."; lines 22 and 89, "W4 decisions 2 and 9", "W4 decisions 2 to 8", "W4 decision 9" become "W4 pact-api decisions ...". No other change. (Open Decision O1.)
  - Why: docs ship with the code; research §Open Decisions recommendation.
  - Success: `grep -n "W4 decision" services/api/AGENTS.md` prints nothing; line 50 names three revisions.
  - Validation: the grep above.

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run the focused suites: `uv run --directory services/api pytest tests/db/test_migration_admin.py tests/db/test_migration.py tests/db/test_grants.py tests/db/test_pact_events.py tests/db/test_pact_store.py tests/app/test_pact_commands.py tests/http/test_pact_membership.py`.
  - Success: all pass; `test_pact_membership.py` holds round 1's 404 enumerator control and it passes (task Verification).
- [ ] Step 5.2: Re-run round 1's 404 enumerator negative control as round 1's changes log (`.rpi-tracking/changes/2026-12-22/wp2-pact-api-changes.md`) describes it, restore with `git checkout --`, and record red then green.
  - Success: red without the membership dependency, green with it; the file unchanged at the end.
- [ ] Step 5.3: Stage this slice's files (the eight in "Files this plan touches" that are modified, plus the changes log), then run `node scripts/check.mjs --full` from the worktree root.
  - Commands: `git -C C:/dev/af-wt/wp2-pact-api-r2 add <files>`, `node scripts/check.mjs --full`
  - Success: exit 0 (secret scan, ruff, format, mypy, pytest, scan, contracts, mobile, compose smoke).
- [ ] Step 5.4: Fix minor issues inline (lint, formatting, obvious type errors) and rerun Step 5.3.
- [ ] Step 5.5: For anything beyond minor (a failure in a file outside this plan, a contract change in `packages/contracts`, a missing Bicep CLI or Docker that cannot be started): stop, record it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full migration upgrades to head 0003, reruns at head and downgrades to base as a non-superuser database owner — Command: `uv run --directory services/api pytest tests/db/test_migration_admin.py -k full_upgrade` — Traces to: user requirements 1, 2.
- Four stripped-revision controls fail with their wall's message — Command: `uv run --directory services/api pytest tests/db/test_migration_admin.py -k fails_without_the_fix -v` — Traces to: derived objective (permanent control).
- The negative control: without the 0003 grant line the full-upgrade test fails with `permission denied for schema public` — Command: Step 2.4 — Traces to: user requirement 4.
- Activation at or after the Sunday lock starts a week later; earlier activations keep their dates — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py` — Traces to: F-m1.
- Two invites raced on one pact add one member; without `FOR UPDATE` the test fails — Command: Steps 3.3 and 3.4 — Traces to: F-m2.
- No unqualified "W4 decision" in `docs/DEPLOY.md` or `services/api/AGENTS.md` — Command: `grep -n "W4 decision" docs/DEPLOY.md services/api/AGENTS.md` prints nothing — Traces to: user requirement 3.
- The repository check passes with the slice staged — Command: `node scripts/check.mjs --full` exits 0 — Traces to: task Verification.
- Round 1's 404 enumerator control still passes — Command: Step 5.2 — Traces to: task Verification.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The 0003 constants are byte-identical to 0002's `DO` blocks — How to verify: diff the two constant blocks by eye or with a small extract — Traces to: research Assumption A1.
- The DECISIONS reference note and round-2 block read correctly and renumber nothing — How to verify: read `docs/DECISIONS.md` lines 302-360 — Traces to: user requirement 3.
- The hosted behaviour is still unproven until David's first `mode: migrate` — How to verify: David runs DEPLOY.md's steps; no agent does (D6, hosting decision 10) — Traces to: research §External.

## Testing

Characterisation first: Step 0.2 records the round-1 tree's result (the full-upgrade admin test red at head 0003, the rest green), and Step 3.1's F-m1 cases are written and run red before the fix, while the Monday and Wednesday activation tests (`test_pact_commands.py:219,228`) stay as they are and must keep passing. Suites: `tests/db/test_migration_admin.py` (the full admin upgrade and four stripped controls), `tests/app/test_pact_commands.py` (fakes), `tests/db/test_pact_events.py` (real database as `ct_api`), and the repository chain `node scripts/check.mjs --full`. Negative controls: the 0003 grant removed from the real file (Step 2.4, restored from the index with `git checkout --` after staging), `FOR UPDATE` removed from `_LOCK_PACT` (Step 3.4), and round 1's 404 enumerator control (Step 5.2). Each control first confirms its edit changed the file (a count), then that the restore left no diff.

Why it was not caught: N/A - change; the gap was predicted by the hosting union review (RT1) before either slice landed, and the admin test is exactly what turns red on this landing.

## Falsifiable Verification

- Revision 0003 runs as a non-superuser CREATEROLE database owner. Fails when: `pytest tests/db/test_migration_admin.py -k full_upgrade` reports `permission denied for schema public` or `must be able to SET ROLE`, or `alembic_version` is not `[("0003",)]`.
- The grant is temporary. Fails when: the end-state assert `has_schema_privilege('ct_owner', 'public', 'CREATE')` returns `[(True,)]` after the upgrade.
- The 0003 grant line is what makes it pass. Fails when: the `0003-without-schema-create` case passes its `pytest.raises(DBAPIError)` without an error, or Step 2.4's stripped run is green.
- The superuser path is unchanged. Fails when: any of `tests/db/test_migration.py`, `test_grants.py` or the compose smoke in `check.mjs --full` goes red.
- A pact activated at or after its first plan lock starts a week later, and none earlier moves. Fails when: the 19:00 or 19:01 UTC case gives `date(2026, 12, 28)`, the 18:59 case gives `date(2027, 1, 4)`, or the tests at lines 219 and 228 change.
- The row lock, not luck, stops a third member. Fails when: Step 3.3's test shows three members or two successes, or Step 3.4's unlocked run passes.
- References in the owned docs are unambiguous. Fails when: `grep -n "W4 decision" docs/DEPLOY.md services/api/AGENTS.md` prints any line.

## Bug Class and Guard

N/A - change: no defect class is fixed; the recurrence mechanism is the admin test that runs every revision (see the verdict line).

## Risks

- The F-m1 change is a behaviour change for activations after the Sunday lock (the start moves one week later) — Mitigation: nothing reads `starts_on` before W6; pact-api decision 8 already states this intent; recorded as round-2 decision 16; David may choose the text correction instead (O2).
- The F-m2 race test is flaky or vacuous — Mitigation: Step 3.4's control proves it can fail; one sleep increase at most, else drop and record.
- `git checkout --` in Step 2.4 restores round 1's 0003 (no grant) if the file is not staged — Mitigation: stage first, then check `grep -c` and `git diff` after the restore (memory: verify the verification step).
- `check.mjs --full` needs Docker and the Bicep CLI; either missing fails for an environmental reason — Mitigation: Step 5.5 stops and records it rather than skipping a check.
- Port clash with another worktree's compose stack (4710-4714) — Mitigation: check that no other CoTraining compose stack is up before `--full`; one at a time.
- A different hosted admin running 0003 than ran 0001 would lack SET on `ct_owner` — Mitigation: recorded only (W4 hosting round 2 decision 15); no hosted case exists.

## Open Decisions (resolve before implementing)

- O1: Edit `services/api/AGENTS.md` (lines 22, 50, 89), which the task's ownership list does not name — Recommended: edit, docs only (research's default). Line 50 becomes false once 0003 grants ("both revisions"), lines 22 and 89 are round-1 references to the pact-api section, and the file is a round-1 file. Assumed unattended; the reviewer may move it out. Impact if deferred: one stale sentence and three ambiguous references in the package's agent rules.
- O2: F-m1 by code (start a week later) or by correcting decision 8's text — Recommended: code (research §Alternatives C); David may revert to the text correction. Impact if deferred: a Sunday-evening pact's first week cannot be planned in time, and W6 would special-case it.
- O3: Leave the unqualified references in `infra/main.bicep` and in pact-api code comments, covered by the DECISIONS reference note — Recommended: leave (infra is forbidden; comment-only edits widen the diff for no behaviour). Impact if deferred: none beyond the note.

## Out of Scope

- `infra/main.bicep` references (lines 60, 411, 615) — Reason: `infra/` is forbidden this round; covered by the reference note.
- Revisions 0001 and 0002, and `services/api/cotraining/domain/`, `apps/` — Reason: forbidden by the task.
- Unqualified "W4 decision N" in round-1 code comments other than the F-m1 line (`commands.py:6,264,391,427,513`, `model.py`, `ports.py`, `uow.py`, `composition.py`) — Reason: covered by the reference note (O3).
- The other round-1 NOTEs (tick wiring of `expire_pauses` and `complete_due`, the live-session probe stub and its placement, completed pacts in `GET /v1/pacts`, the invite path cap key, renew enrolling the partner, malformed JSON 422 before membership, `create` 404, left-member probe coverage, the lower-bound sign test, order-coupled database cases, the per-process limiter, `paused_until` as an empty string) — Reason: NOTE severity; the task asks only for the two minors; each stays recorded in `.rpi-tracking/findings/2026-12-22/wp2-pact-api.jsonl`.
- Any hosted migration, cloud call, remote, push or deploy — Reason: D6 bounds; David's steps in `docs/DEPLOY.md`.
- A shared helper module for the grant SQL — Reason: breaks frozen history and touches 0001/0002 (research §Alternatives A).
- Linux CI — Reason: no remote; `ci.yml` has not run (repo CLAUDE.md).
