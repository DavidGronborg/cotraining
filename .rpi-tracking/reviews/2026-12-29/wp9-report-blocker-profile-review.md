<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: review:wp9-report-blocker-profile -->
# Review: wp9-report-blocker-profile (a blocked person reports the blocker's profile)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-report-blocker-profile-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-report-blocker-profile-changes.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-blocker-profile-research.md`
**Reviewed at commit:** b9c0a5e60484d0ceade6eefb4e7b8382ed2c795d (base, with the slice staged and uncommitted in worktree C:/dev/af-wt/wp9-report-blocker-profile)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

The fix is three lines in `_profile_pact` (`services/api/cotraining/app/trust/commands.py:91-93`): a third path, `find_block(target_id, reporter_id)`, after the shared-pact and forward-block paths. It adds no `users` read, so a stranger, an unknown id and a member who left without a block still get the same 404. Erasure state is still not read. App, HTTP and DB tests cover the new path and its negative controls. Decisions 14, 19 and 20 are corrected, and a W11b section records the slice with two VERIFY items for David. There is no migration and no forbidden path is touched. The four minor findings are test gaps: a reachable behaviour that is documented but not pinned by a test. None of them blocks landing.

Repository: the external repository C:/dev/cotraining (worktree of branch run/wp9-report-blocker-profile). Its rules are its CLAUDE.md, AGENTS.md and services/api/AGENTS.md. The rpi skills were read in the platform checkout. Platform rpi-conventions header: v1.1.13 | 67c025802547 (the preloaded copy carries the same header). The rpi-review header v1.0.8 | 1e94c1dec59a matches SKILLS.lock.json.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- (none)

### Major

- (none)

### Minor

- **F-m1 (RT8):** No test files a report on an erased or erasure-requested blocker — `docs/DECISIONS.md:897` — Confidence: 85/100
  - Why: test lens, re-verified by the lead. W11b decision 3 says the blocked person can still report an erased blocker. That follows from two facts already pinned: the block row survives erasure unchanged (`tests/db/test_erasure_store.py:418-427`), and the report path reads no erasure column (the grep check in the changes log). No test files the report end to end. The lead downgraded this from REQUEST_CHANGES: the task's erasure requirement is met because the change reads no erasure state. The missing test is a guard, not a broken rule.
  - Recommended action: add one DB test in a follow-up or rework round. Erase the blocker through `ErasureTick`, then file the blocked person's profile report and expect 202.
- **F-m2 (RT5):** The corrected decision 20 (a duplicate that loses twice answers 404) has no test — `services/api/cotraining/app/trust/commands.py:217` — Confidence: 80/100
  - Why: zero-context reviewer, re-verified by the lead. The two-loss branch existed before this slice. The slice now documents it in decision 20 and in the docstring. The only race test, `tests/app/test_trust_commands.py:380-396`, loses one insert.
  - Recommended action: add a fake test where the insert loses twice, expecting `ReportTargetNotFound`.
- **F-m3 (RT9):** The DB twin does not check an unknown id or a member who left without a block — `services/api/tests/db/test_trust_events.py:172` — Confidence: 80/100
  - Why: test lens, re-verified by the lead. Only the fakes check those 404 cases. The SQL for the swapped `find_block` call is exercised only on the stranger cases.
  - Recommended action: add the two cases to the DB test.
- **F-m4 (RT10):** The HTTP 404 test leaves out the member who left without a block — `services/api/tests/http/test_report_routes.py:97` — Confidence: 80/100
  - Why: test lens, re-verified by the lead. Decision 19 names this case as getting the stranger's 404. Only `tests/app/test_trust_commands.py:201` checks it.
  - Recommended action: add a leave-then-report case with `NOT_FOUND_BODY`.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

The lead's verification:

- No member raised a BLOCK.
- The test lens's one REQUEST_CHANGES (RT8) is confirmed and downgraded to SUGGEST. The erasure requirement holds by construction: the erasure model keeps the block row as a pseudonym (`services/api/cotraining/app/erasure/model.py:123-124`), `tests/db/test_erasure_store.py` pins that the row is unchanged after completion, and nothing under `app/trust/` reads an erasure column. Only the end-to-end test is missing.
- The zero-context reviewer's two SUGGEST findings on the 202-versus-404 difference (RT3, RT4) are confirmed and downgraded to NOTE. The difference comes from the rule the task asks for ("a block row in either direction"), and W11b decision 1 already records it as VERIFY for David with its alternative. It is a product decision for David, not a defect to fix in this slice.
- Second opinion A was fact-checked and holds. `find_block` is one-directional by design (`services/api/cotraining/app/ports.py:964-965`). The SQL looks the row up by key (`services/api/cotraining/adapters/db/trust.py:84-87`, `226-238`). The fake has the same signature (`services/api/tests/fakes.py:716-717`). `services/api/cotraining/adapters/db/erasure.py` never mentions `blocks` or `reports`.
- Second opinion B was fact-checked and holds. `reports.pact_id` is a plain column. The forward path already files under a pact the block ended (`test_block_then_report_files_on_the_pact_the_block_ended`), and the admin queue lists such a report in both the HTTP and the DB tests.
- Fidelity's citation `docs/DECISIONS.md:896` for decision 1's VERIFY is one line off: decision 1 is line 895. The claim holds.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:896 | Decision 1 VERIFY is a real trade-off: 202 versus 404 tells a former partner whether they were blocked or left. Flagged for David, not a defect.
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/trust/commands.py:88 | Blocks are pair-level, so the reverse block row names the route pact; the report files under the block pact_id, as the forward path already does.
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:91 | The blocked person gets 202 on the blocker profile but 404 after a plain leave, so a block is observable; the task asks for this rule and decision 1 holds it as VERIFY for David.
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:91 | Each probe of the 202 versus 404 difference files a real report and event in the admin queue under the ended pact; worth weighing with the VERIFY alternatives.
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:217 | The corrected decision 20 (a duplicate that loses twice answers 404) is documented but no test pins it; the race test covers one lost insert only.
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:896 | A valid reporter whose duplicate loses twice to reports that closed gets the unknown-target 404; accepted as a documented limit.
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_trust_commands.py:167 | The both-directions test seeds the second block row directly, a state the block command cannot reach after the pact ended; it tests lookup order only and has no DB twin.
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | docs/DECISIONS.md:897 | No test files a report on an erased or erasure-requested blocker, though decision 3 says one stays reportable; downgraded by the lead, the rule holds by construction.
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_trust_events.py:172 | The DB test checks the stranger 404s but not an unknown id or a member who left without a block; only the fakes check those cases.
- RT10 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/http/test_report_routes.py:97 | The HTTP 404 test covers a stranger and an unknown id after a block but not a member who left without a block, the case decision 19 names.
- RT11 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/trust/commands.py:91 | No test sets blocks in the two directions on different pacts, so nothing checks which pact the report files under when both rows exist.
- RT12 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_trust_commands.py:167 | The both-directions case writes the second block straight to the fake store; the DB level has no matching case.
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:891 | The 202 versus 404 difference between a block and a plain leave is flagged VERIFY for David in W11b decision 1; a documented trade-off.
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:91 | A blocked person gets 202 where a leaver without a block gets 404; decision 1 records this as VERIFY for David.
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:92 | The report files under the blocker block pact_id though the reporter is no longer a current member; the lead checked the admin queue lists it in the HTTP and DB tests.

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. (Confidence < 50 is left out.)

- Both blocks on different pacts: report pact choice untested — `services/api/cotraining/app/trust/commands.py:91` — Confidence: 55/100 — the case can only arise through two separate pacts and two blocks, and the forward-first order is documented in decision 1 (RT11).

## Documented Deviations (not findings)

- Decision 14 gets a pointer to W11b decision 1. Rationale: the code is no longer one-directional, and docs ship with the code (changes log, step 4.5 added).
- Step 2.2 gets an extra case, the blocker reporting a stranger. Rationale: it completes the reworded comment's claim.
- The baseline of the step 3.1 DB test is taken after the stranger signs up. Rationale: the sign-up writes its own event. The refusals themselves are still checked for writing nothing.
- The plan expected step 2.3 to fail in the negative control. It cannot: each reporter is admitted by their own block. Steps 2.1, 2.6 and 3.1 do fail without the fix, which is what the Falsifiable Verification requires.
- `npm ci` was run in the worktree, as CLAUDE.md's install step says. It writes only the untracked `node_modules`.

## Outstanding (not findings)

- David should read decisions 19 and 20, the W11b section, the `commands.py` docstrings and the Trust paragraph of `services/api/AGENTS.md` side by side to confirm they state one rule. This is pending human verification. The lead read all five, and they agree.
- David accepts or overrides the two VERIFY defaults: W11b decision 1 (a block becomes observable through 202 versus 404) and W11b decision 3 (an erased or erasure-requested blocker stays reportable). Pending human verification.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/http/test_report_routes.py -q`: pass (32 passed)
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_trust_events.py -q`: pass (5 passed, against the compose Postgres on localhost; no SQLSTATE XX000)
- `node scripts/check.mjs`: not re-run by the lead. The changes log records run 3 passing with exit 0 (all 18 steps ok) with the slice staged. Runs 1 and 2 failed for reasons it records: `node_modules` was missing, and a mobile timeout under load that passed when its suite ran alone.

The five checks:

- Plan coverage: every plan step is `[x]` in the log's status table, and each has a matching file.
- Research fidelity: research commit b9c0a5e equals HEAD. The citations `commands.py:72-87`, `trust.py:84-87` and `fakes.py:716-717` still resolve. The selected approach is followed, and the alternative of widening membership was rejected as planned.
- Conventions: ruff, format and mypy pass inside check.mjs. One 404 is used, and refusals are shown to write nothing, as the convention requires.
- Validation: passed.
- Scope: no change to `apps/`, `alembic/versions/`, `scripts/spikes/` or `infra/`. No port, adapter, fake or contract change.

## Follow-Up Work

### Deferred from scope (planned)

- Mobile UI for the blocked person's report. Source: plan, Out of Scope (`apps/` is outside the bounds).
- Widening membership lookups to members who left (Alternative B). Source: plan, Out of Scope. David decides.

### Discovered during review (new)

- Tests F-m1 to F-m4: an end-to-end report on an erased blocker, the duplicate that loses twice, and the leaver and unknown-id cases at the DB and HTTP levels. Reason: documented behaviour with no test. Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
