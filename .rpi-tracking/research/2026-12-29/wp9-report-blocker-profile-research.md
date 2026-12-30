<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: research:wp9-report-blocker-profile -->
# Research: wp9-report-blocker-profile (a blocked person reports the blocker's profile)

**Commit:** b9c0a5e60484d0ceade6eefb4e7b8382ed2c795d
**Branch:** run/wp9-report-blocker-profile
**Repo:** cotraining (worktree C:/dev/af-wt/wp9-report-blocker-profile; an external repository, so the platform's `scripts/` are not used; the checks below ran from the platform with `--root <worktree>`)
**Date:** 2026-12-29

Round-4 review of wp9-report-block-admin (landed c1e5998) confirmed, as notes RT1 and RT2, that a person blocked by a partner cannot report that partner's profile: `POST /v1/reports` answers 404. RT6 notes that decision 20 overclaims. This slice fixes the rule, corrects decisions 19 and 20, and records itself in its own DECISIONS section (WP9 AC-9.1, cotraining-D9, D6 holds). The task named CLAUDE.md, AGENTS.md and services/api/AGENTS.md: services/api/AGENTS.md was read (its Trust paragraph, line 99, restates the rule and needs a wording edit); the verification command is `node scripts/check.mjs` (task).

## Scope and Success Criteria

- Scope in: `_profile_pact` in `services/api/cotraining/app/trust/commands.py`; tests at app (fakes), HTTP (fakes) and DB levels; DECISIONS (a short own section, wording fixes to decisions 19 and 20); the module docstring and `services/api/AGENTS.md` line 99 where they state the rule. Scope out: session reports (already covered, decision 19), `apps/`, `alembic/versions/`, `scripts/spikes/`, `infra/`, any port change, any migration, unblock, mobile UI for a blocked person.
- Assumptions: (1) the rule is the task's: a block row in either direction between reporter and target makes the target reportable; (2) the reporter must still be a member-by-block evidence only through the block row, nothing else is read about the target (no `users` lookup), so a stranger and a non-existent id stay indistinguishable; (3) erasure state is not consulted by the report path today and stays unconsulted (see Evidence); (4) no migration is needed (see Evidence).
- Success criteria for this research:
  - The planner can write the code change and every test file without re-investigating.
  - The defect's root cause is cited at the recorded commit.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-report-blocker-profile --term report-blocker --term blocker-profile --term "blocked person" --repo <worktree>` exited 1 with 65 hits: one commit (c1e5998) and four pickaxe commits (c1e5998, d13173a, 6059f15, c1bedd2) and tracking files, all for the term "blocked person". Disposition: related, not the same change. They are the parent slice wp9-report-block-admin, the erasure slice, and the review logs that name RT1 and RT2 as a deferred note (`.rpi-tracking/reviews/2026-12-29/wp9-report-block-admin-r4-review.md` lines 60, 61, 99). The other two terms ("report-blocker", "blocker-profile") and the slug returned no hit and no branch of this name exists. No code of this fix exists on `main`.
- Task kind: change - STAGE-INPUT taskKind (the task text calls it a defect, but it hardens an existing feature; the root cause is traced in the Premise line anyway).
- Premise: CONFIRMED - (a) The profile path accepts a partner only through a current membership or the reporter's own block row: `services/api/cotraining/app/trust/commands.py:81-86`. (b) The membership lookup filters `left_at IS NULL`: `services/api/cotraining/adapters/db/pacts.py:84-87` (`_MEMBERSHIP`), and the fake does the same: `services/api/tests/fakes.py:284-288`. `_PACTS_FOR` also filters it: `pacts.py:97-100`, `fakes.py:296-302`. (c) A block sets the blocker's `left_at`: DECISIONS `docs/DECISIONS.md:800` (decision 5, `PactService.block`, "sets the blocker's `left_at`") and decision 17 (`:806`). (d) `find_block` reads one direction only, blocker then blocked: `adapters/db/trust.py:84-87`, `fakes.py:716-717`, pinned by `tests/db/test_trust_store.py:94-96`. (e) So for reporter R (blocked) and target T (blocker), `list_pacts_for(R)` returns the pact (R's membership is current), `find_membership(pact, T)` is None (T left), `find_block(R, T)` is None (the row is `(T, R)`), and `_profile_pact` raises `ReportTargetNotFound`. Existing tests cover only the blocker reporting the blocked (`tests/app/test_trust_commands.py:110-131`, `tests/http/test_report_routes.py:62-75`); none covers the reverse. Decision 19's last sentence ("The blocked person is still a current member of the ended pacts and reports through the ordinary path", `docs/DECISIONS.md:808`) is true for sessions (`_session_pact`, `commands.py:122`: `pact.member(reporter_id)`) and false for the blocker's profile. I did not run the DB tests (the compose Postgres may be shared); the chain above rests on the cited SQL and fake.

## Research Questions

- Where exactly does the profile report path reject the blocked person, and does any other path share the defect? (answered: Premise, Evidence)
- Which rule admits the blocked person without disclosing whether a stranger exists? (Selected Approach)
- Which pact id does the report file under, and does the schema allow it? (Evidence: Codebase, 0009 bullet)
- What does the erasure section say about reports, blocks and erased or erasure-requested users, and does the new rule interact? (Evidence: Codebase, Erasure bullet)
- Is a migration or port change needed? (No; Evidence)
- Which tests exist to mirror at app, HTTP and DB levels, and which files must the plan list? (Evidence: Codebase, Tests bullet; Selected Approach)
- What wording of decisions 19 and 20 is true? (Selected Approach)

## Selected Approach

Extend the profile resolution with the reverse block row: after the two existing paths, return the pact of the block the target placed on the reporter.

Concretely, in `_profile_pact` keep the order (1) current partner through a shared pact, (2) the reporter's own block on the target, then add (3) `uow.trust.find_block(target_id, reporter_id)` (the target blocked the reporter), returning `block.pact_id`; otherwise `ReportTargetNotFound`. No new port method: `find_block(blocker, blocked)` already takes either order, on the primary key `pk_blocks (blocker_id, blocked_id)` (`alembic/versions/0009_reports_blocks.py:89`). Do not use `blocked_between`: it returns a bool and no pact id, and `reports.pact_id` should name the pact the block ended, as for the forward direction (decision 14).

**Rationale:** The defect is that a block is stored once, as `(blocker, blocked)`, and the report rule reads it in one direction (`trust.py:84-87`). The block row is the existing evidence that the two were partners (`blocks.pact_id NOT NULL REFERENCES pacts`, `0009:84-88`), so reading it in both directions needs no schema or port change and reveals nothing for an unrelated id: with no row either way, or no membership, the answer is the unchanged 404 (AC-X7), identical for a stranger and an unknown id because no `users` row is read. The order keeps the ordinary and forward paths first, so every existing report files under the same pact as today. A reverse hit files under the block's pact, which exists (FK) and is a pact the reporter belongs to or belonged to.

**Pattern reference:** `commands.py:81-86` (the forward block path, F-M2, decision 14) and `_blocked_from_pact`, `commands.py:90-98` (decision 19: a block row stands in for a lost current membership); tests mirror `tests/app/test_trust_commands.py:110-131`, `tests/http/test_report_routes.py:62-75` and `tests/db/test_trust_events.py:124-170`.

**Implementation impact (preview, not a plan):** every file the plan must list, since the task requires it:

- `services/api/cotraining/app/trust/commands.py` - `_profile_pact` and its docstring; the module docstring (lines 3-7: "a person the reporter blocked ..."), and the `file` docstring's decision 20 claim (lines 154-157, "so a duplicate never answers 404") reworded to match RT6.
- `services/api/tests/app/test_trust_commands.py` - app-level tests on the fakes: the blocked person reports the blocker's profile and it files under the block's pact with the reporter, target and one `report_filed` event; a stranger and an unknown id still answer one 404 and write nothing (extend `test_unreachable_targets_answer_one_not_found` or add a test); both directions blocked; a member who left without a block gets the 404 (negative control); the legal-hold and erasure-pseudonym case if the plan adds it.
- `services/api/tests/http/test_report_routes.py` - HTTP on the fakes: `POST /v1/pacts/{id}/block` by A, then `POST /v1/reports` by B on A's profile answers 202 with the pact id in the queue; the shared 404 body for a stranger and an unrelated id; a blocked person's report on a third member still 404.
- `services/api/tests/db/test_trust_events.py` - the DB twin: block by A, B files the profile report, exactly one `report_filed` event, `reports.pact_id` equal the block's pact, a stranger refused with no row and no event (`rig.table_counts()` unchanged).
- `docs/DECISIONS.md` - a new short section "W11b decisions (slice wp9-report-blocker-profile, 2026-12-29)"; correct decision 19's last sentence and decision 20's "never answers 404" in place, with a pointer to the new section (the reviewer's RT2, RT6); the new section also carries the disclosure note below.
- `services/api/AGENTS.md` - line 99 Trust paragraph: "the person the reporter blocked" gains "or who blocked the reporter" and the new decision number.
- `.rpi-tracking/` plan, changes, review files of this slice (the plan lists them).
- Not edited: `tests/fakes.py` (its `find_block` already takes either order, `fakes.py:716-717`), `cotraining/adapters/db/trust.py`, `cotraining/app/ports.py`, `tests/db/test_trust_store.py` (it already pins `find_block(OTHER, USER) is None`; the plan may add one line that the reverse call finds a row, optional), `apps/`, `alembic/versions/`, `infra/`.

Reworded decision text proposal (for the plan): decision 19: "The blocked person is still a current member of the ended pacts: for a session they report through the ordinary path (`pact.member`); for the blocker's profile they report through the blocker's `blocks` row on them (W11b decision 1)." Decision 20: "a duplicate that loses the insert race files or answers the open report's receipt; the second pass is the last, and a duplicate that still loses to a report that closed again answers 404 (`ReportTargetNotFound`, `commands.py:210`)".

## Evidence

### Codebase

- `services/api/cotraining/app/trust/commands.py:72-87` - `_profile_pact`: self-report 404; for each pact of `list_pacts_for(reporter)` a current `find_membership(pact.id, target)`; then `find_block(reporter, target)`; else 404.
- `commands.py:90-98` - `_blocked_from_pact` (session path): reporter's own block on the owner plus a member row (current or left) of the reporter.
- `commands.py:122-125` - session path accepts `pact.member(reporter_id)`, so the blocked person already reports the blocker's checked-in sessions (the premise of decision 19's last sentence).
- `commands.py:160-165, 206-210` - `file`: profile branch calls `_profile_pact`; the duplicate handling; line 210 raises `ReportTargetNotFound` after two lost passes (RT6).
- `services/api/cotraining/adapters/db/pacts.py:84-87, 97-100` and `tests/fakes.py:284-288, 296-302` - membership and pact lists are current-only.
- `adapters/db/trust.py:79-87, 223-238` and `fakes.py:713-717` - `blocked_between` (either order, bool) and `find_block` (one order, a record with `pact_id`). `app/ports.py:960-967` documents both.
- `services/api/alembic/versions/0009_reports_blocks.py:48-93` (schema, via grep): `reports.pact_id uuid NULL REFERENCES pacts`; `blocks (blocker_id, blocked_id, pact_id NOT NULL REFERENCES pacts, created_at)`, PK `(blocker_id, blocked_id)`, `ix_blocks_blocked` on `blocked_id`. A reverse lookup uses the PK. No migration is needed, and `ct_api` already reads `blocks` (decision 12), the role that runs the command.
- `docs/DECISIONS.md:800` (decision 14), `:808` (19), `:809` (20), `:806` (17: the block is pair-level, one `blocks` row naming the route pact, so the reverse row's `pact_id` is the route pact, which the blocked person still belongs to).
- Erasure: `docs/DECISIONS.md` W10 erasure section, item 17: reports, blocks and holds keep ids as pseudonyms (`KEEP_PSEUDONYM`), the completion writes nothing to those tables, "V1, a block outlives an erasure ... 'block then report' still reads it" (the forward direction; the same rows serve the reverse), V3 "the reporter is not held" and the report path never reads `users.erasure_requested_at` or `erased_at` (grep: no hit in `cotraining/app/trust/`). `ports.py:126` holds the `erasure_requested_at` column. A requester's own token is refused by `current_user` (services/api/AGENTS.md Boundaries, W10 rework round 2, F-M1), so an erasure-requested reporter cannot file. Consequence: an erased or erasure-requested blocker stays reportable by the blocked person exactly as an erased blocked person is reportable by the blocker today. The report keeps the target pseudonym and a hold applies by `subject_id`. I propose to keep this symmetry and not add a `users` read, which would also make existence observable.
- Tests to mirror: `tests/app/trust_support.py:14-36` (`TrustWorld`, `everything()` for "a refusal writes nothing"); `tests/app/test_trust_commands.py:84-131`; `tests/http/test_report_routes.py:46-75, 110-122`; `tests/db/test_trust_events.py:124-170` and `:172-200` (block on the DB rig, `rig.pacts.block`, `table_counts`, `last_event`).
- Verification: `node scripts/check.mjs` (task). DB tests need the compose Postgres: `docker compose -f infra/compose.yaml up -d --wait postgres` (services/api/AGENTS.md Commands). The task notes that SQLSTATE XX000 on `ct_owner` is a concurrent run: wait and rerun.

### External

- None. No external source was consulted.

### Conventions Observed

- One 404 for every unreachable target, a refusal writes nothing, tested with `world.everything()` (`test_trust_commands.py:41-45, 84-107`).
- A decision correction lives in the decision text and in a new slice section that names it, with the unattended default marked "David may override" (`docs/DECISIONS.md:783-785`, item 17 of the erasure section).
- Module docstrings of the trust service restate the rule and decision numbers (`commands.py:1-14`); AGENTS.md line 99 restates it again.

### Other sites of the same construct (searched by shape: every use of `find_block`, `find_membership`, `list_pacts_for`, `blocked_between`, `left_at IS NULL` in `cotraining/`)

- `services/api/cotraining/app/trust/commands.py:81-86` - has the defect: the profile path (this slice's fix).
- `commands.py:90-98, 122-125` (`_blocked_from_pact`, the session path) - does not: the blocked person is a current member of the session's pact, so `pact.member` admits them; a block in the reverse direction is not needed there.

## Alternatives Evaluated

### Alternative A: read the reverse block row in `_profile_pact` (selected)

- Summary: add `find_block(target, reporter)` as a third path.
- Pros: three lines, no port or schema change, same 404 for strangers, the block's pact id is the right report pact, both fakes and SQL already support it.
- Cons: the 202 versus 404 answer tells a former partner that they were blocked rather than left (see Open Decisions).
- Rejected because: not rejected.

### Alternative B: a membership lookup that includes left members

- Summary: let the reporter report anyone who is or was a member of a pact the reporter currently belongs to (`members(pact_id)` returns left rows too, `pacts.py:236-238`).
- Pros: no oracle between a block and a leave; no block row needed.
- Cons: widens the rule beyond the task: a person who left an ordinary pact becomes reportable by the partner; it is not evidence of a block, and it changes the semantics decision 3 and 19 fixed ("a member who left without blocking gets the same 404").
- Rejected because: the task defines the rule as "a block row in either direction"; the widening is David's call and is listed as an open decision.

### Alternative C: `blocked_between(reporter, target)` plus a membership-history lookup for the pact id

- Summary: use the bool port and find the pact by scanning `members(pact)` for pacts of the reporter.
- Pros: one boolean check.
- Cons: the pact to file under is then guessed (the reporter may share several pacts, decision 17); the block row already names it.
- Rejected because: `find_block` returns the pact id the block ended, without a scan (`ports.py:965`, `trust.py:233-238`).

## Open Decisions for the User

- Disclosure of a block to the blocked person - a block is silent (decision 5: the partner is never told). With the selected rule a former partner learns, by 202 versus 404, that they were blocked and did not simply lose a partner by a leave. Options: (a) accept and record it (recommended: the task fixes the rule, the blocked person already sees the pact has ended, the answer discloses nothing to a stranger, and D6 means no real users); (b) Alternative B, which removes the difference but lets a leaver be reported. The plan records (a) in the new DECISIONS section as "VERIFY (David)", with (b) named as the alternative.
- Erasure of the blocker - an erased or erasure-requested blocker stays reportable by the blocked person, symmetric to V1 (above). Options: (a) keep it (recommended: reports are kept as pseudonyms, and a hold applies by id); (b) refuse a target whose erasure completed, which needs a `users` read and makes existence observable. Record (a) as VERIFY.
- Decision 20's wording - recommended reword (above); the alternative the review named, a different answer after two lost passes, is a code change this slice does not make.

## Potential Next Research

- Mobile: whether a blocked person's app can reach the blocker's profile Report after the pact ended - Reason: `apps/` is out of this slice's bounds, and the pact profile keeps the ended pact only for the blocker (decision 14, `PactProfileScreen.test.tsx:408`). Reference: DECISIONS decision 13, 14.
- Unblock and its effect on the report rule - Reason: named out of scope by decision 7 follow-ups. Reference: `docs/DECISIONS.md` follow-ups list after decision 20.
- Rate limit on `POST /v1/reports` as an existence oracle - Reason: already a named follow-up. Reference: `docs/DECISIONS.md` follow-ups list.
