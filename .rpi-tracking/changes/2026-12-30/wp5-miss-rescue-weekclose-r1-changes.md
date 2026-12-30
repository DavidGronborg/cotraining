<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp5-miss-rescue-weekclose-r1 | agent: implement:wp5-miss-rescue-weekclose-r1 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp5-miss-rescue-weekclose-r1 | agent: implement:wp5-miss-rescue-weekclose-r1 -->
# Changes: wp5-miss-rescue-weekclose, re-review round 1 (land-ready on main a961e6a)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp5-miss-rescue-weekclose-r1-plan.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp5-miss-rescue-weekclose-r1-research.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended, wf-wave W12d)
**Worktree:** `C:/dev/af-wt/wp5-miss-rescue-weekclose-r1`, branch `run/wp5-miss-rescue-weekclose-r1`, base main a961e6a. Repo rules: the worktree's `CLAUDE.md` and `services/api/AGENTS.md`; verification `node scripts/check.mjs` (its "Commands").

## Summary

The round-0 slice (staged) was confirmed on main a961e6a and made land-ready with a text-and-comment pass and one strengthened assertion; no code path and no analytics event was added. The stale "0011 and 0013 to 0016 reserved, the landing order re-points it" text in the 0012 docstring, DECISIONS W12a decision 4 and the migration test's comment now states the landed order (0012 on 0010, 0011 unused, `HEAD_REVISION` 0012). DECISIONS W12a gains the lock-refusal gap in decision 3 (F-m4/F-m5), its follow-up in decision 7, and a new decision 8 "Known interactions" recording RT1 (owned by `wp7-triggers-nudges`) and the analytics choice: the closed `AnalyticsEvent` catalogue names no event for pact completion or the tick's isolation, so none is emitted; named follow-up `analytics-tick-transitions`. Round-0 Minors F-m1 (decision citation), F-m3 (test comments) and RT5 (`failures` empty on a `weeks_open` refusal) are fixed; F-m2's negative control was run (red under mutation, green restored). No Major was found. The worktree's `node_modules` junction was replaced by a real `npm ci --offline` install so the web build can run.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-30/wp5-miss-rescue-weekclose-r1-changes.md` — this log.

### Modified

- `services/api/alembic/versions/0012_pact_completion_grants.py` — docstring lines 19-20 only: the landed order (0010 parent, 0011 unused, lands first of W12a). `revision`/`down_revision` values unchanged ("0012"/"0010").
- `services/api/tests/db/test_pact_completion_migration.py` — comment above `BEFORE = "0010"` (RT19); value unchanged.
- `docs/DECISIONS.md` — W12a section only: decision 3 adds the `plan_incomplete`/`plan_mismatch` lock-refusal gap; decision 4 states the landed migration order and `HEAD_REVISION`; decision 7 adds the follow-up "a terminal path for a week whose lock is refused"; new decision 8 **Known interactions** (RT1, analytics).
- `services/api/cotraining/app/pact/commands.py` — section comment: `expire_pauses` not wired cites W12a decision 5, not 3 (F-m1). Comment only.
- `services/api/tests/app/test_rescue_tick.py` — comments on the `beat` line and the `complete_ended()` line say what each asserts (F-m3). No assertion changed.
- `services/api/tests/app/test_checkin_tick.py` — RT5: `complete_ended()` bound to `report`; asserts `(report.done, report.failures) == (0, ())` with the comment on its own line (ruff E501/format).

### Removed

- None. (The git-ignored `node_modules` junction in the worktree was unlinked with `cmd //c rmdir`, never `rm -rf`, and replaced by a real install; not tracked, not staged.)

## Validation

### Phase 1: Stale migration-order text

- `grep -n "re-point\|reserved\|down_revision" services/api/alembic/versions/0012_pact_completion_grants.py` — pass: only line 19 (new text) and line 29 `down_revision ... = "0010"`.
- `grep -n "re-point\|BEFORE" services/api/tests/db/test_pact_completion_migration.py` — pass: `BEFORE = "0010"` (line 33) and its use; no re-point text.
- `grep -n "HEAD_REVISION" services/api/tests/db/support.py` — pass: line 41 `HEAD_REVISION = "0012"`. Comment on line 40 ("the next revision edits this one line") checked, correct, unchanged (Step 1.4).
- `grep -n "reserved by parallel\|re-points it" docs/DECISIONS.md` — pass: no line in the W12a section (lines 944+); hits only at 457 and 843, older sections, untouched.

### Phase 2: Round-0 Minors and known interactions

- F-m2 negative control (Step 2.6), run with the worktree copy of `commands.py` equal to the index (`git diff --quiet` held): the `except Exception as exc: failures.append(...)` body in `complete_ended` replaced by `raise`; `uv run pytest tests/app/test_pact_commands.py -q -k complete_ended_skips_a_failing_pact` — **red** as intended: `FAILED tests/app/test_pact_commands.py::test_complete_ended_skips_a_failing_pact_and_counts_it` (`RuntimeError: synthetic fault`). Restored with `git checkout -- services/api/cotraining/app/pact/commands.py`; `git diff --quiet` held ("restored"); rerun green. Only then Step 2.1 applied; the worktree diff of the file is that one comment line.
- `git diff -- services/api/cotraining/app/pact/commands.py` — pass: one comment line, decision 3 → 5.
- `uv run ruff check .` — first run: E501 on the RT5 line (115 > 100); fixed by moving the comment to its own line; rerun "All checks passed!".
- `uv run ruff format --check .` — pass: 286 files already formatted.
- `uv run pytest tests/app/test_checkin_tick.py tests/app/test_rescue_tick.py tests/app/test_pact_commands.py -q` — pass (exit 0); `tests/app/test_checkin_tick.py` alone again after the reflow — pass.
- `grep -n "plan_mismatch" docs/DECISIONS.md` — pass: line 957, W12a decision 3. The codes exist in `app/planning/tick.py:250, :257` (`PlanningCode.PLAN_INCOMPLETE`/`PLAN_MISMATCH`).
- `grep -n "Known interactions" docs/DECISIONS.md` — pass: line 962, W12a decision 8.

### Phase 3: Project-wide validation

- Step 3.1: `cmd //c rmdir node_modules` (junction to `C:\dev\cotraining\node_modules` unlinked), then `npm ci --offline --no-audit --no-fund` — pass: "added 1430 packages in 2m", from the cache, no network fallback needed. `git status --short | grep -c node_modules` — 0.
- Before the check: one `ct_test_*` database (`ct_test_ecdfaad9...`) existed in `cotraining-postgres-1`, a concurrent run; waited (polled every 10 s, clear after 17 polls, about 3 min) until none remained, then started. This is a pre-run wait, not a retry.
- Step 3.2: `node scripts/check.mjs` with the slice and this round's edits staged — **pass, exit 0** on retry 1: "check: all 18 steps ok (--fast)" (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest 448 s, scan, contracts, mobile lint, mobile typecheck, mobile test, web lint, web typecheck, web test, web build).
  - Run 1 (exit 1): the first 13 steps ok (pytest 475 s), then mobile test failed one suite only: `features/pact/routes.test.tsx` "Test suite failed to run", `jest: failed to read cache file ... EPERM: operation not permitted` in the shared `%TEMP%\jest\jest-transform-cache-*` (1418 tests passed, 0 failed). A Windows file lock on jest's shared transform cache, i.e. a concurrent jest run; the slice stages no `apps/` file. Rerun alone, `npx jest features/pact/routes.test.tsx` in `apps/mobile`: 28 passed.
  - Retry 1 (of the allowed 8): waited again until no `ct_test_*` database remained (27 polls of 10 s), reran the whole check: exit 0 as above. No DB concurrency error (XX000, lock, `ct_test_*` collision) occurred in either run; the known PactBand timeout did not recur.
- Step 3.3 integration with W12b:
  - `git diff --cached --name-only | grep -cE "^(apps|scripts/spikes|infra)/"` — 0.
  - `grep -n "recorder\|Analytics" services/api/cotraining/app/checkin/tick.py services/api/cotraining/jobs/tick.py` — no output (rc 1).
  - `ls services/api/alembic/versions | grep ^001` — `0010_erasure_export_retention.py`, `0012_pact_completion_grants.py`; no 0011.
  - `git diff a961e6a -- services/api/cotraining/app/analytics.py | wc -l` — 0.
  - `grep -rn "re-point\|reserved by parallel"` on the 0012 migration and its test — no output.

### Manual verification (pending human)

- DECISIONS W12a decision 8 states RT1 as a known interaction owned by `wp7-triggers-nudges` and the analytics choice as named follow-up `analytics-tick-transitions` — How to verify: read `docs/DECISIONS.md` W12a section, decision 8 — Status: **pending human verification**
- The hosted apply of 0012 remains David's A10 step — How to verify: decision 4 still ends "The hosted completion step runs only after David's migration step applies 0012" — Status: **pending human verification**

## Data (fabrik-data)

Revision 0012 is grants only (no table, column or constraint change), unchanged by this round. Reversal: its downgrade revokes exactly the grants it adds, so 0005's and 0006's grants survive (`tests/db/test_pact_completion_migration.py`, run in the check above). It was applied only to localhost test databases in the compose Postgres; never to a hosted or client database. No backfill, no `DELETE`/`UPDATE`, no constraint disabled. The hosted apply is David's migration step (A10); no maintenance window is needed for a grant.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `0012_pact_completion_grants.py` docstring |
| Step 1.2 | `[x]` | `docs/DECISIONS.md` W12a decision 4 |
| Step 1.3 | `[x]` | `test_pact_completion_migration.py` comment |
| Step 1.4 | `[x]` | `tests/db/support.py` checked, unchanged |
| Step 2.1 | `[x]` | `pact/commands.py` comment, decision 5 |
| Step 2.2 | `[x]` | `test_rescue_tick.py` comments |
| Step 2.3 | `[x]` | `test_checkin_tick.py` RT5 assertion (comment moved to its own line for E501) |
| Step 2.4 | `[x]` | `docs/DECISIONS.md` W12a decision 3 |
| Step 2.5 | `[x]` | `docs/DECISIONS.md` W12a decisions 7 and 8 |
| Step 2.6 | `[x]` | F-m2 control: red under mutation, green restored; run before Step 2.1 |
| Step 3.1 | `[x]` | junction unlinked; `npm ci --offline` |
| Step 3.2 | `[x]` | `node scripts/check.mjs` exit 0 on retry 1 (run 1: jest cache EPERM, environmental) |
| Step 3.3 | `[x]` | integration checks above |
| Step 3.4 | `[x]` | ruff E501 on the RT5 line fixed inline |
| Step 3.5 | `[x]` | no Major found; nothing to hand back |

## Additional or Deviating Changes

- RT5 comment placed on its own line above the assertion rather than trailing it.
  - Reason: the plan's trailing comment made the line 115 characters (ruff E501, line-length 100) and `ruff format` would have split the tuple over four lines.
  - Trace: Step 2.3.
- Decision 3's inserted text ends the sentence before "The planning, check-in and completion steps share the one database condition ..." (previously joined by ", and"), so the new clause reads cleanly. Wording only.
  - Trace: Step 2.4.
- Steps 1.2 and 2.6 were run out of the plan's listed order as the plan itself requires (2.6 before 2.1).
  - Trace: Step 2.6.

## Blockers

None.

## Release Summary

Seven tracked files changed this round on top of the staged round-0 slice (`docs/DECISIONS.md`, the 0012 migration's docstring, `pact/commands.py` comment, three test files, and this log); all staged with the slice. No behaviour change, no new dependency, no analytics event, no migration change: 0012 stays `down_revision` 0010 and `HEAD_REVISION` 0012. Known interactions for the integrator: RT1 (the final week's `week_closed` reminder after completion) is fixed by `wp7-triggers-nudges`, which lands after this slice; analytics of completion and tick transitions is follow-up `analytics-tick-transitions`. Operator notes: the hosted apply of 0012 is David's migration step (A10) before the hosted completion step changes anything; until then a hosted beat logs ` failures=` with the database error's class. The worktree now holds a real, git-ignored `node_modules` from `npm ci --offline`.
