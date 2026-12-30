<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: plan:wp9-report-blocker-profile -->
# Implementation Plan: wp9-report-blocker-profile (a blocked person reports the blocker's profile)

**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-blocker-profile-research.md`
**Date:** 2026-12-29
**Task kind:** change - STAGE-INPUT taskKind; it hardens the landed report rule (WP9 AC-9.1, follow-ups RT1, RT2, RT6 of wp9-report-block-admin r4)
Recurrence verdict: DOWN - report rules that read a block row in one direction only; the profile rule reads the block row both ways and app, HTTP and DB tests pin the reverse direction, so a regression fails the suite

Repository: the external repository C:/dev/cotraining, worktree C:/dev/af-wt/wp9-report-blocker-profile, branch run/wp9-report-blocker-profile, base b9c0a5e. Its rules are its CLAUDE.md, AGENTS.md and services/api/AGENTS.md; the verification command is `node scripts/check.mjs` (task, and the repository's CLAUDE.md). The Agent tool is not available in this stage, so the plan was written in this agent's own context.

Start gates (research `### Start Gates`): already shipped NO (related commits only), task kind change, premise CONFIRMED. None blocks.

## Overview

Let a member report the profile of a person who blocked them, by reading the `blocks` row in the reverse direction in `_profile_pact`, with app, HTTP and DB tests and corrected DECISIONS wording (decisions 19 and 20, a new W11b section).

## Objectives

### User Requirements

- "Fix the rule so a member may report the profile of anyone who blocked them (a block row in either direction between reporter and target)" — Source: task text
- "without disclosing to a stranger whether a user exists (an unrelated target still answers 404)" — Source: task text
- "keep erasure's rules (an erased or erasure-requested target behaves as the erasure section says)" — Source: task text
- "Add tests at the app and HTTP levels (both fakes and DB)" — Source: task text
- "correct decision 19's wording and, if needed, decision 20's 'never answers 404 after a second pass' (RT6)" — Source: task text
- "Record the slice in its own short DECISIONS section" — Source: task text
- "No migration is expected; if one seems needed, stop and say why" — Source: task text
- "The plan must list every file it writes, tests and tests/db included" — Source: task text
- Bounds D6: no camera, media, push or realtime I/O; synthetic data only; no secrets; no deploy, az, gh or eas call; no git remote; no edit of `apps/`, `alembic/versions/`, `scripts/spikes/`, `infra/` — Source: task text
- `node scripts/check.mjs` exits 0 with the slice staged — Source: task text (Verification)

### Derived Objectives

- Every existing report keeps the pact it files under today: the reverse lookup is the third path, after the shared-pact and forward-block paths — Derived from: research §Selected Approach (order)
- No `users` read in the report path, so a stranger and a non-existent id stay indistinguishable and erasure state stays unconsulted — Derived from: research §Evidence (Erasure bullet), assumptions 2 and 3
- The rule statements in the module docstring, the `file` docstring and `services/api/AGENTS.md` line 99 match the code (docs ship with the code, CLAUDE.md rule 7) — Derived from: research §Implementation impact

## Root Cause and Fix

Root cause (research Premise (a)-(e)): a block is stored once, as `(blocker_id, blocked_id)`, and ends the blocker's membership. `_profile_pact` (`services/api/cotraining/app/trust/commands.py:72-87`) admits a target only through a current shared membership (`find_membership`, `left_at IS NULL`, `adapters/db/pacts.py:84-87`) or `find_block(reporter, target)`, one direction. For a blocked reporter R and blocker T, T has left, and the row is `(T, R)`, so R gets 404. Fix: add `find_block(target_id, reporter_id)` as a third path returning `block.pact_id`. `find_block` already takes either argument order on the primary key `(blocker_id, blocked_id)`, in SQL (`adapters/db/trust.py:84-87`) and in the fake (`tests/fakes.py:716-717`), so no port, adapter, fake or schema change is needed.

## Context

### Files this plan touches

- `services/api/cotraining/app/trust/commands.py` — modify: `_profile_pact` (third path and docstring), module docstring lines 1-7, `ReportService.file` docstring lines 152-157 (decision 20 wording, RT6)
- `services/api/tests/app/test_trust_commands.py` — modify: add app-level tests on the fakes; reword the comment at lines 124-125
- `services/api/tests/http/test_report_routes.py` — modify: add HTTP tests on the fakes
- `services/api/tests/db/test_trust_events.py` — modify: add the DB twin test
- `docs/DECISIONS.md` — modify: decision 19 (line 808) and decision 20 (line 809) wording; add section "W11b decisions (slice wp9-report-blocker-profile, 2026-12-29)" after the W10 erasure section (line 832 onward), before "## David's decisions" (line 891)
- `services/api/AGENTS.md` — modify: line 99 Trust paragraph (the profile rule)
- `.rpi-tracking/plans/2026-12-29/wp9-report-blocker-profile-plan.md` — add: this plan
- `.rpi-tracking/changes/2026-12-29/wp9-report-blocker-profile-changes.md` — add, by the Implement phase
- `.rpi-tracking/reviews/2026-12-29/wp9-report-blocker-profile-review.md` (and its seal) — add, by the Review phase
- `services/api/cotraining/adapters/db/trust.py`, `services/api/cotraining/app/ports.py`, `services/api/tests/fakes.py`, `services/api/tests/app/trust_support.py`, `services/api/tests/db/test_trust_store.py`, `services/api/alembic/versions/0009_reports_blocks.py` — read-only references, not edited

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` of the cotraining repository — the API's commands (uv, pytest, ruff, mypy strict, `python -m tools.scan`), the Trust paragraph, synthetic data only
- Convention: one 404 for every unreachable target, and a refusal writes nothing, checked with `world.everything()` / `rig.table_counts()` (`tests/app/test_trust_commands.py:41-45, 84-107`)
- Convention: a decision correction edits the decision text and names the new slice section; an unattended default is marked "VERIFY (David)" with its alternative (`docs/DECISIONS.md:783-785`, erasure item 17)

### External dependencies

- Compose Postgres for the DB tests: `docker compose -f infra/compose.yaml up -d --wait postgres` (services/api/AGENTS.md Commands); localhost only. SQLSTATE XX000 on `ct_owner` means another session's concurrent DB run: wait, rerun, and note it in the changes log.

## Adjacent Code

- `commands.py:90-98` `_blocked_from_pact` and `commands.py:122-125` (session path) — read the same `blocks` row; not changed: the blocked person is a current member of the ended pacts, so `pact.member(reporter_id)` already admits them to the blocker's sessions (research §Other sites).
- `commands.py:206-210` (`file`, the bounded second pass) — not changed in code; only the docstring is reworded so it no longer claims "never answers 404" (RT6).
- `adapters/db/trust.py:79-87, 223-238` (`blocked_between`, `find_block`) and `tests/fakes.py:713-717` — not changed: `find_block` with swapped arguments is the reverse lookup; `blocked_between` returns no pact id (research Alternative C).
- `tests/db/test_trust_store.py:94-96` — pins `find_block(OTHER, USER) is None` for a row `(USER, OTHER)`; unchanged and still true (the reverse call is a different key, not a symmetric read).
- `adapters/db/pacts.py:84-87, 97-100` (`_MEMBERSHIP`, `_PACTS_FOR`, current-only) — not changed: widening them is research Alternative B, rejected.

## Simplest Version Considered

The smallest change is three lines in `_profile_pact` (the reverse `find_block`) plus one app test. This plan adds the HTTP and DB tests (the task requires them), negative controls (a leaver without a block, a stranger, an unknown id, a third member) so the 404 surface is pinned, and the wording fixes in docstrings, AGENTS.md and DECISIONS so the stated rule matches the code.

## Implementation Checklist

### [ ] Phase 1: The rule

<!-- parallelizable: false -->

- [ ] Step 1.1: In `_profile_pact` at `services/api/cotraining/app/trust/commands.py:72-87`, after the existing `block = await uow.trust.find_block(reporter_id, target_id)` path and before `raise ReportTargetNotFound`, add `reverse = await uow.trust.find_block(target_id, reporter_id)`; if not None, return `reverse.pact_id`. Keep the self-report check and the order of the first two paths unchanged. Do not read `users` or any erasure column.
  - Why: research §Selected Approach; user requirement (block row in either direction; stranger still 404)
  - Success: the function has three paths in that order and no new port call beyond `find_block`
  - Validation: `uv run --directory services/api mypy` and `uv run --directory services/api ruff check`
- [ ] Step 1.2: Rewrite the `_profile_pact` docstring to name the third path: the pact of the block the target placed on the reporter (W11b decision 1); a block row in either direction is the evidence the two were partners; without one, a stranger, an unknown id and a leaver answer the same 404.
  - Why: research §Implementation impact; Conventions Observed (docstrings restate the rule)
  - Success: docstring states the three paths and the 404 rule
  - Validation: `uv run --directory services/api ruff format --check`
- [ ] Step 1.3: In the module docstring (`commands.py:3-7`), change "or a person the reporter blocked (block then report, review F-M2)" to "or a person the reporter blocked or who blocked the reporter (a `blocks` row in either direction: review F-M2, W11b decision 1)".
  - Why: research §Implementation impact
  - Success: the module docstring names both directions
  - Validation: (manual verification) read the docstring
- [ ] Step 1.4: In the `ReportService.file` docstring (`commands.py:152-157`), replace "so a duplicate never answers 404 (W10 decision 20)" with wording that says the second pass is the last, and a duplicate that loses again to a report that closed again answers 404 (`ReportTargetNotFound`) (W10 decision 20, corrected in W11b decision 2). No code change in `file`.
  - Why: user requirement (RT6); research §Selected Approach (decision 20 proposal)
  - Success: no "never answers 404" claim left in `commands.py`
  - Validation: `grep -n "never answers 404" services/api/cotraining/app/trust/commands.py` prints nothing

### [ ] Phase 2: Tests on the fakes (app and HTTP)

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `test_the_blocked_person_reports_the_blockers_profile` to `services/api/tests/app/test_trust_commands.py` after `test_block_then_report_files_on_the_pact_the_block_ended` (line 131): `pair = await _pair(world)`; `await world.pacts.block(pair.a, pair.pact_id)`; `receipt = await world.reports.file(pair.b, PROFILE, pair.a, ReportReason.HARASSMENT)`; assert the stored row's `(reporter_id, target_kind, target_id, pact_id) == (pair.b, "profile", pair.a, pair.pact_id)`, `world.events[-1].type == "report_filed"` and the queue holds the receipt id.
  - Why: user requirement (fix the rule; app-level test); research Premise (e)
  - Success: the test passes with Step 1.1 and fails (ReportTargetNotFound) without it
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -q`
- [ ] Step 2.2: Add `test_a_blocked_person_gains_no_path_to_anyone_else` to the same file: after `pair.a` blocks, a stranger `z` reporting `pair.a` or `pair.b`, `pair.b` reporting `z`, and `pair.b` reporting an unknown `uuid.uuid4()` each go through `_refused(..., ReportTargetNotFound)` (one 404, nothing written).
  - Why: user requirement (an unrelated target still answers 404, no disclosure to a stranger)
  - Success: every case raises `ReportTargetNotFound` and `world.everything()` is unchanged
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -q`
- [ ] Step 2.3: Add `test_both_directions_blocked_each_reports_the_other` to the same file: `pair.a` blocks through `world.pacts.block(pair.a, pair.pact_id)`; the pact has then stopped running, so `PactService.block` would refuse `pair.b`'s block on it (`cotraining/app/pact/commands.py:428`), and the second row is written directly with `await world.trust_store.insert_block(BlockRecord(blocker_id=pair.b, blocked_id=pair.a, pact_id=pair.pact_id, created_at=world.clock.now()))` (the fake's `insert_block`, `tests/fakes.py:704-711`; take `BlockRecord`'s fields and import path from `cotraining/app/ports.py`, and the clock attribute from `tests/app/trust_support.py`). Assert both `pair.a` on `pair.b` and `pair.b` on `pair.a` file, each under `pair.pact_id`.
  - Why: research §Implementation impact (both directions blocked); Derived objective (order kept)
  - Success: both reports file under `pair.pact_id`
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -q`
- [ ] Step 2.4: Add `test_a_member_who_left_without_a_block_is_not_reportable` to the same file as the negative control: `pair.a` leaves the pact by the ordinary leave command the fakes provide (`world.pacts.leave` or its equivalent in `tests/app/planning_support.py`); `pair.b` reporting `pair.a` and `pair.a` reporting `pair.b` both go through `_refused(..., ReportTargetNotFound)`.
  - Why: research Alternative B rejected; decision 19 ("a member who left without blocking gets the same 404")
  - Success: both raise `ReportTargetNotFound`, nothing written
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -q`
- [ ] Step 2.5: Reword the comment at `tests/app/test_trust_commands.py:124-125` ("The block is one direction: it gives the blocked person no new path to a stranger ...") to "A block gives neither person a path to a stranger, and a stranger none to either of them", since the blocked person now has a path to the blocker.
  - Why: research Premise; the comment would otherwise contradict the new rule
  - Success: no comment claims the block is one-directional for reports
  - Validation: (manual verification) read lines 122-131
- [ ] Step 2.6: Add `test_the_blocked_person_reports_the_blocker_round_trip` to `services/api/tests/http/test_report_routes.py` after `test_block_then_report_round_trip` (line 75): `POST /v1/pacts/{pact_id}/block` as `pair.a` answers 204; `POST /v1/reports` as `pair.b` on `pair.a`'s profile, reason `unsafe`, answers 202 with body `{"id"}`; `(view,) = asyncio.run(tworld.admin.queue())` has that id and `view.pact_id == pair.pact_id`.
  - Why: user requirement (HTTP-level test)
  - Success: 204 then 202, the queue holds one report under the pact
  - Validation: `uv run --directory services/api pytest tests/http/test_report_routes.py -q`
- [ ] Step 2.7: Add `test_after_a_block_an_unrelated_target_answers_the_shared_404` to the same file: after `pair.a` blocks, `POST /v1/reports` as `pair.b` on a stranger's profile (a user built with `tworld.user`) and on `uuid.uuid4()`, and as the stranger on `pair.a`'s profile, each answer 404 with `NOT_FOUND_BODY`, and the queue stays empty.
  - Why: user requirement (no disclosure to a stranger)
  - Success: three 404 responses with the identical body; empty queue
  - Validation: `uv run --directory services/api pytest tests/http/test_report_routes.py -q`

### [ ] Phase 3: The DB twin

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `test_the_blocked_person_reports_the_blocker_on_the_db` to `services/api/tests/db/test_trust_events.py` after `test_each_report_and_admin_command_writes_exactly_one_event` (line 170): `a, b, pact_id, _, _ = await _locked_pair(rig)`; block by `a` the way `test_block_ends_the_pact_and_the_live_session_in_one_event` does (`rig.pacts.block(a, pact_id)`); `before = await rig.table_counts()`; `receipt = await rig.reports.file(b, ReportTargetKind.PROFILE, a, ReportReason.HARASSMENT)`; assert `domain_events` and `reports` grew by one, `notification_outbox` unchanged, `rig.last_event()` is `report_filed` with ids only (`_ids_only`), and the queue view has `receipt.id` and `pact_id`. Then a stranger (`await rig.user()`) reporting `a`, and `b` reporting the stranger, each raise `ReportTargetNotFound` and leave `rig.table_counts()` unchanged.
  - Why: user requirement (DB-level test); research §Implementation impact
  - Success: passes against the compose Postgres; fails with 404 without Step 1.1
  - Validation: `docker compose -f infra/compose.yaml up -d --wait postgres`, then `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_trust_events.py -q` (a SQLSTATE XX000 on `ct_owner` is a concurrent run: wait, rerun, note it). Import `ReportTargetNotFound` from where the file's existing imports take trust errors (`TrustConflict` already comes from that module)

### [ ] Phase 4: Docs

<!-- parallelizable: false -->

- [ ] Step 4.1: In `docs/DECISIONS.md` decision 19 (line 808), replace the last sentence with: "The blocked person is still a current member of the ended pacts: for a session they report through the ordinary path (`pact.member`); for the blocker's profile they report through the blocker's `blocks` row on them (corrected in W11b decision 1)."
  - Why: user requirement (correct decision 19); research §Selected Approach (reworded text)
  - Success: decision 19 no longer claims the ordinary path covers the profile
  - Validation: (manual verification) read decision 19
- [ ] Step 4.2: In decision 20 (line 809), replace "so a duplicate never answers 404" with: "and that second pass is the last: a duplicate that loses again to a report that closed again answers 404 (`ReportTargetNotFound`; corrected in W11b decision 2)".
  - Why: user requirement (RT6)
  - Success: `grep -n "never answers 404" docs/DECISIONS.md` prints nothing
  - Validation: that grep
- [ ] Step 4.3: Add section `## W11b decisions (slice wp9-report-blocker-profile, 2026-12-29)` after the W10 erasure section and before `## David's decisions`, short, numbered:
  1. **The blocked person reports the blocker's profile** (review RT1, RT2). A `blocks` row in either direction between reporter and target admits a profile report; it files under the block's `pact_id`. Order: shared current pact, the reporter's own block, the target's block on the reporter. No `users` read: a stranger and an unknown id answer the same 404; a member who left without a block still gets 404. No migration (PK `(blocker_id, blocked_id)` serves the reverse lookup). **VERIFY (David):** the 202 versus 404 answer tells a former partner they were blocked rather than left (decision 5 keeps the block silent otherwise). Alternative: admit any former member of a shared pact (left rows), which removes the difference but makes a leaver reportable.
  2. **Decision 20 corrected** (review RT6): the second pass is the last, and a duplicate that loses twice to reports that closed answers 404; a different answer would be a code change, not made here.
  3. **Erasure unchanged. VERIFY (David).** The report path reads no erasure state: an erased or erasure-requested blocker stays reportable by the blocked person through the pseudonymised `blocks` row, as V1 of the erasure section keeps "block then report" for the blocker; an erasure-requested reporter is already refused by `current_user`. Alternative: refuse a target whose erasure completed, which needs a `users` read and makes existence observable.
  - Why: user requirement (own short DECISIONS section); research §Open Decisions
  - Success: the section exists with the three items and two VERIFY marks
  - Validation: `grep -n "W11b decisions (slice wp9-report-blocker-profile" docs/DECISIONS.md` prints one line
- [ ] Step 4.4: In `services/api/AGENTS.md` line 99, change "the person the reporter blocked (`TrustStore.find_block`, W10 decision 14)" to "the person the reporter blocked or who blocked the reporter (`TrustStore.find_block` in either order, W10 decision 14, W11b decision 1)", and "a duplicate that lost to a report closed in between is filed in a second and last pass" stays (it is true).
  - Why: research §Implementation impact; docs ship with the code
  - Success: line 99 names both directions
  - Validation: (manual verification) read line 99

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run the API checks: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api python -m tools.scan`, `uv run --directory services/api pytest`
- [ ] Step 5.2: Run the DB tests required: with the compose Postgres up, `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q` (XX000 on `ct_owner`: wait, rerun, note it)
- [ ] Step 5.3: Negative control: comment out the reverse-`find_block` lines of Step 1.1 in `commands.py`, run `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/http/test_report_routes.py -q`, and confirm Steps 2.1, 2.3 and 2.6 fail (ReportTargetNotFound / 404); then uncomment them and confirm with `git -C C:/dev/af-wt/wp9-report-blocker-profile diff -- services/api/cotraining/app/trust/commands.py` that the intended change is back. Never stash or reset (the main session owns git state). Record both runs in the changes log
- [ ] Step 5.4: Stage the slice (`git -C C:/dev/af-wt/wp9-report-blocker-profile add` of the files listed above) and run `node scripts/check.mjs` from the worktree root; it exits 0
- [ ] Step 5.5: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 5.6: For anything beyond minor (for example a migration seems needed, or the fakes cannot build a case): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The blocked person's profile report on the blocker files under the pact — Command: `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/http/test_report_routes.py -q` — Traces to: user requirement (fix the rule)
- The DB twin passes — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_trust_events.py -q` — Traces to: user requirement (DB test)
- No migration added — Command: `git -C C:/dev/af-wt/wp9-report-blocker-profile status --short services/api/alembic/versions` prints nothing — Traces to: user requirement (no migration)
- No forbidden path changed — Command: `git -C C:/dev/af-wt/wp9-report-blocker-profile status --short apps services/api/alembic/versions scripts/spikes infra` prints nothing — Traces to: D6 bounds
- Decision 20's overclaim is gone — Command: `grep -rn "never answers 404" docs/DECISIONS.md services/api/cotraining` prints nothing — Traces to: RT6
- The report path reads no erasure state — Command: `grep -rn "erasure_requested_at\|erased_at" services/api/cotraining/app/trust/` prints nothing — Traces to: user requirement (erasure rules kept)
- Full verification — Command: `node scripts/check.mjs` exits 0 with the slice staged — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Decision 19, 20, the W11b section, the module docstring and AGENTS.md line 99 state the same rule — How to verify: read the five texts side by side — Traces to: user requirement (correct the wording)
- David accepts the two VERIFY defaults (block disclosure by 202 versus 404; erased blocker stays reportable) — How to verify: David reads W11b decisions 1 and 3 — Traces to: research §Open Decisions

## Testing

Characterisation first: the existing trust tests (`tests/app/test_trust_commands.py`, `tests/http/test_report_routes.py`, `tests/db/test_trust_events.py`, `tests/db/test_trust_store.py`) run green before Step 1.1 and stay green after: they pin the forward path, the session path, the duplicate handling and the one 404. New tests: Steps 2.1-2.4, 2.6, 2.7 on the fakes and 3.1 on the DB. Negative controls: a leaver without a block (2.4), strangers and unknown ids (2.2, 2.7, 3.1), and the reverted-fix run (5.3) showing the new positive tests fail without the change.

Why it was not caught: N/A - change; the parent slice's tests covered only the blocker reporting the blocked, and its review named the reverse as RT1

## Falsifiable Verification

- The blocked person can report the blocker's profile. Fails when: `test_the_blocked_person_reports_the_blockers_profile` or its HTTP or DB twin fails with `ReportTargetNotFound` or a 404
- A stranger learns nothing. Fails when: any case in Step 2.2, 2.7 or 3.1 answers 202, a body other than `NOT_FOUND_BODY`, or changes `world.everything()` / `rig.table_counts()`
- A leaver without a block stays unreportable. Fails when: Step 2.4's test does not raise `ReportTargetNotFound`
- The new tests test the fix. Fails when: in Step 5.3, with Step 1.1 commented out, Steps 2.1 and 2.6 still pass
- Existing reports file under the same pact as before. Fails when: `test_block_then_report_files_on_the_pact_the_block_ended` or `test_a_profile_report_on_the_partner_lands_in_the_queue` fails
- No schema change. Fails when: `git status` shows a file under `services/api/alembic/versions`

## Bug Class and Guard

N/A - change: the task kind is change (STAGE-INPUT taskKind); the new tests pin the reverse direction as the regression guard

## Risks

- Disclosure: a former partner learns from 202 versus 404 that they were blocked — Mitigation: recorded as VERIFY (David) in W11b decision 1 with Alternative B named; a stranger still learns nothing
- The fakes may not let both sides block (Step 2.3) — Mitigation: the step says how to fall back and to note a dropped step in the changes log
- Shared compose Postgres across sessions (XX000 on `ct_owner`) — Mitigation: wait and rerun, note it in the changes log
- A future change to `find_block` making it symmetric would silently file a reverse report under the forward path — Mitigation: `tests/db/test_trust_store.py:94-96` already pins the one-directional read

## Open Decisions (resolve before implementing)

- Disclosure of a block to the blocked person by 202 versus 404 — Recommended: accept and record as VERIFY (David) in W11b decision 1 (the task defines the rule as a block row in either direction; a stranger learns nothing; D6 means no real users). Impact if deferred: none for the build; David may later choose Alternative B
- An erased or erasure-requested blocker stays reportable by the blocked person — Recommended: keep it (symmetric with erasure V1; no `users` read), recorded as VERIFY (David) in W11b decision 3. Impact if deferred: none for the build
- Decision 20 after two lost passes — Recommended: correct the wording only (Step 4.2); a different answer is a code change not made here. Impact if deferred: none

## Out of Scope

- Session reports — Reason: already admit the blocked person via `pact.member` (decision 19, research §Other sites)
- Widening membership lookups to left members (Alternative B) — Reason: changes decisions 3 and 19; David's call
- Mobile UI for the blocked person's report — Reason: `apps/` is outside this slice's bounds (research §Potential Next Research)
- Unblock and its effect on the rule; rate limiting `POST /v1/reports` — Reason: named follow-ups in DECISIONS
- Any migration, port, adapter or fake change — Reason: `find_block` already serves either order; the task forbids `alembic/versions/`
