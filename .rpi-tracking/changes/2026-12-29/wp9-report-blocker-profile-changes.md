<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: implement:wp9-report-blocker-profile -->
# Changes: wp9-report-blocker-profile (a blocked person reports the blocker's profile)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-report-blocker-profile-plan.md`
**Implementation date:** 2026-12-29 (the run's date; executed 2026-12-30)
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy `pause` gates between stages, not inside this one)

Repository: the external repository C:/dev/cotraining, worktree C:/dev/af-wt/wp9-report-blocker-profile, branch run/wp9-report-blocker-profile, base b9c0a5e. Commands from the worktree's CLAUDE.md and services/api/AGENTS.md. The Agent tool is not available in this stage, so every step ran in this agent's own context.

## Summary

A member blocked by their partner could not report the blocker's profile: `_profile_pact` admitted a target only through a current shared membership or the reporter's own `blocks` row, and the block had ended the blocker's membership. `_profile_pact` now has a third path, the target's `blocks` row on the reporter (`find_block(target_id, reporter_id)`), filed under that block's `pact_id`. No `users` read was added, so a stranger, an unknown id and a member who left without a block keep the same 404, and erasure state stays unconsulted. App, HTTP and DB tests pin the new path and its negative controls. Decision 19 and decision 20 (RT6) are corrected, decision 14 carries a pointer, the docstrings and `services/api/AGENTS.md` state the two-direction rule, and the slice has its own section, "W11b decisions (slice wp9-report-blocker-profile, 2026-12-29)", with two VERIFY items for David. No migration, port, adapter or fake change.

## Changes

### Added

- (none: every change edits an existing file)

### Modified

- `services/api/cotraining/app/trust/commands.py` — `_profile_pact`: third path `find_block(target_id, reporter_id)` returning `reverse.pact_id`, and a docstring naming the three paths and the 404 rule; module docstring names both block directions; `ReportService.file` docstring no longer says "never answers 404" (W11b decision 2)
- `services/api/tests/app/test_trust_commands.py` — four tests on the fakes: `test_the_blocked_person_reports_the_blockers_profile`, `test_a_blocked_person_gains_no_path_to_anyone_else`, `test_both_directions_blocked_each_reports_the_other`, `test_a_member_who_left_without_a_block_is_not_reportable`; the comment that called the block one-directional is reworded; `BlockRecord` imported
- `services/api/tests/http/test_report_routes.py` — `test_the_blocked_person_reports_the_blocker_round_trip` (204 then 202, queued under the pact) and `test_after_a_block_an_unrelated_target_answers_the_shared_404` (three 404s with `NOT_FOUND_BODY`, empty queue)
- `services/api/tests/db/test_trust_events.py` — `test_the_blocked_person_reports_the_blocker_on_the_db` (one event, one report, no outbox row, ids-only payload, the queue view's pact; a stranger on the blocker and the blocked person on the stranger raise `ReportTargetNotFound` and write nothing); `ReportTargetNotFound` imported
- `docs/DECISIONS.md` — decision 19's last sentence, decision 20's "never answers 404", a pointer in decision 14, and the new W11b section (three items) before "## David's decisions"
- `services/api/AGENTS.md` — the Trust paragraph names the person who blocked the reporter (`find_block` in either order, W11b decision 1)

### Removed

- (none)

## Validation

### Phase 1: The rule

- `uv run --directory services/api mypy` — pass (no issues in 251 source files)
- `uv run --directory services/api ruff check` — pass; `ruff format` on the four Python files — left unchanged
- `grep -n "never answers 404" services/api/cotraining/app/trust/commands.py` — no output (pass)

### Phase 2: Tests on the fakes

- `uv run --directory services/api pytest tests/app/test_trust_commands.py -q` — pass (20 passed)
- `uv run --directory services/api pytest tests/http/test_report_routes.py -q` — pass (12 passed)

### Phase 3: The DB twin

- `docker compose -f infra/compose.yaml up -d --wait postgres` — healthy (localhost:4711)
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_trust_events.py -q` — first run fail: the test's baseline was taken before `rig.user()` signed the stranger up, and that sign-up writes its own event (13 vs 12 `domain_events`). Fixed in the test by taking the baseline after the sign-up; rerun pass (5 passed). Not an implementation fault: see Additional or Deviating Changes.

### Phase 4: Docs

- `grep -rn "never answers 404" docs/DECISIONS.md services/api/cotraining` — no output (pass)
- `grep -n "W11b decisions (slice wp9-report-blocker-profile" docs/DECISIONS.md` — one line (891)
- `grep -rn "erasure_requested_at\|erased_at" services/api/cotraining/app/trust/` — no output (pass)

### Phase 5: Project-wide validation

- `node scripts/check.mjs` with the slice staged, run 1 — fail at `contracts`: "openapi-typescript is not installed: run `npm ci`". The worktree had no `node_modules`; ran `npm ci` as CLAUDE.md's install says (no tracked file changed).
- `node scripts/check.mjs`, run 2 — fail at `mobile test`: one timeout (`components/PactBand.test.tsx`, StreakChip `{"state":"building","weeks":3}`, "Exceeded timeout of 5000 ms") under load. `apps/` is untouched by this slice; the suite alone passed (42 passed), so this reads as a load flake.
- `node scripts/check.mjs`, run 3 — **pass, exit 0**: "check: all 18 steps ok (--fast)"; pytest 2135 passed, mobile 1433 passed.
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q` — pass (exit 0). No SQLSTATE XX000 on `ct_owner` was seen in any run.
- `git status --short apps services/api/alembic/versions scripts/spikes infra` — no output (no migration, no forbidden path)
- Negative control (Step 5.3): copied `commands.py` to the scratchpad, removed the three reverse-`find_block` lines, ran the app, HTTP and DB trust tests: `test_the_blocked_person_reports_the_blockers_profile`, `test_the_blocked_person_reports_the_blocker_round_trip` and `test_the_blocked_person_reports_the_blocker_on_the_db` FAILED; everything else passed. Restored by copying the file back; sha1 `8fed81fb…` identical before and after, and `git diff --stat` shows the intended 18+/10- change. No stash, no reset.

### Manual verification (pending human)

- Decision 19, decision 20, the W11b section, the `commands.py` docstrings and `services/api/AGENTS.md` state the same rule — How to verify: read the five texts side by side — Status: **pending human verification**
- David accepts the two VERIFY defaults (W11b decision 1: a former partner can tell from 202 versus 404 that they were blocked; W11b decision 3: an erased or erasure-requested blocker stays reportable) — How to verify: David reads W11b decisions 1 and 3 — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `commands.py` `_profile_pact`: third path, after the shared-pact and forward-block paths |
| Step 1.2 | `[x]` | `_profile_pact` docstring |
| Step 1.3 | `[x]` | module docstring |
| Step 1.4 | `[x]` | `ReportService.file` docstring; no code change in `file` |
| Step 2.1 | `[x]` | `tests/app/test_trust_commands.py` |
| Step 2.2 | `[x]` | same file; one extra case, the blocker on the stranger (see Deviating) |
| Step 2.3 | `[x]` | same file; the second row via `world.trust_store.insert_block(BlockRecord(...))` |
| Step 2.4 | `[x]` | same file; `world.pacts.leave` |
| Step 2.5 | `[x]` | comment reworded |
| Step 2.6 | `[x]` | `tests/http/test_report_routes.py` |
| Step 2.7 | `[x]` | same file; the stranger built with `tworld.user("z")` |
| Step 3.1 | `[x]` | `tests/db/test_trust_events.py`; baseline moved after the stranger's sign-up |
| Step 4.1 | `[x]` | decision 19 |
| Step 4.2 | `[x]` | decision 20 |
| Step 4.3 | `[x]` | W11b section, three items, two VERIFY marks |
| Step 4.4 | `[x]` | `services/api/AGENTS.md` Trust paragraph |
| Step 4.5 (added) | `[x]` | decision 14 pointer; see Additional or Deviating Changes |
| Step 5.1 | `[x]` | ruff, format, mypy, scan, pytest: all inside the passing `check.mjs` run 3 |
| Step 5.2 | `[x]` | `tests/db` with `COTRAINING_REQUIRE_DB=1`: exit 0 |
| Step 5.3 | `[x]` | negative control run and restored |
| Step 5.4 | `[x]` | the six slice files staged; `check.mjs` exit 0 |
| Step 5.5 | `[x]` | nothing minor to fix beyond the DB test baseline |
| Step 5.6 | `[x]` | nothing beyond minor; no migration needed |

## Additional or Deviating Changes

- `docs/DECISIONS.md` decision 14 gains "W11b decision 1 adds the other direction" after "one direction: the blocker's row".
  - Reason: decision 14 states the rule as one-directional, which the code no longer is (docs ship with the code). Historical text kept; only a pointer added.
  - Trace: Step 4.1 / 4.3 (added step 4.5)
- Step 2.2 has one extra case, `(pair.a, stranger)`: the blocker gains no path to a stranger either.
  - Reason: completes the "a block gives neither person a path to a stranger" claim of the reworded comment.
  - Trace: Step 2.2
- Step 3.1's DB test takes its unchanged-counts baseline after `rig.user()` creates the stranger, not before it.
  - Reason: the sign-up writes its own `domain_events` row; the plan's wording ("leave `rig.table_counts()` unchanged") holds for the refusals themselves.
  - Trace: Step 3.1
- The plan's Step 5.3 expected Step 2.3 (`test_both_directions_blocked_each_reports_the_other`) to fail without the fix. It does not, and cannot: with both block rows present each reporter is admitted by their own (forward) block. Steps 2.1, 2.6 and the DB twin 3.1 do fail without the fix, which is what the Falsifiable Verification section requires ("Steps 2.1 and 2.6 still pass" is its failure condition). Recorded for Review; no test changed for it.
  - Trace: Step 5.3
- `npm ci` was run in the worktree (CLAUDE.md install step) after check run 1 failed on a missing `openapi-typescript`; it writes only the untracked `node_modules`.
  - Trace: Step 5.4

## Blockers

None.

## Release Summary

Six files changed (one source file, three test files, two docs); no migration, no schema, port, adapter, fake, contract or mobile change, so `packages/contracts` needs no regeneration (the request and response shapes are unchanged). Behaviour change: `POST /v1/reports` on a profile now answers 202, not 404, when the target has a `blocks` row on the reporter; every other answer is unchanged. Staged for the main session: `docs/DECISIONS.md`, `services/api/AGENTS.md`, `services/api/cotraining/app/trust/commands.py`, `services/api/tests/app/test_trust_commands.py`, `services/api/tests/db/test_trust_events.py`, `services/api/tests/http/test_report_routes.py`. The `.rpi-tracking/` files (research, plan, this log) are left unstaged for the main session to commit with the slice. Open for David: W11b decisions 1 and 3 (VERIFY).
