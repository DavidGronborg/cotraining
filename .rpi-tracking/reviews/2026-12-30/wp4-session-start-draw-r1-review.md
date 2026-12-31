<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-session-start-draw-r1 | agent: review:wp4-session-start-draw-r1 -->
# Review: wp4-session-start-draw round 1 (integration onto main 5ce5a26, RT2)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4-session-start-draw-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp4-session-start-draw-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp4-session-start-draw-r1-research.md`
**Reviewed at commit:** 5ce5a26dc94384ed052992ccd30e3bb71207c0ad (worktree C:/dev/af-wt/wp4-session-start-draw-r1, slice staged on top, not committed)
**Review date:** 2026-12-30

## Overall Status

🚫 Blocked

- Critical: 1 (the binding verification never exited 0; environment, not the code)
- Major: 0
- Minor: 1

The code, the migration, the tests and the record meet every requirement of the task. The one thing that does not hold is the task's verification gate: `node scripts/check.mjs` must exit 0 with the slice staged, and it has not, in the implementer's 8 retries or in this review's 3 further runs. Every failure in all 11 runs is in `services/api/tests/db/` and belongs to the concurrent-run class the task names (`SQLSTATE XX000` on `ct_owner`, a duplicate `pg_authid_rolname_index` key for `ct_owner`, `deadlock detected`). Other workflows' runs were seen on the shared compose Postgres between this review's runs (a fresh `ct_test_*` database from another client, opened 14 s after this review's second run ended). Rework in `/rpi-implement` cannot fix this, so the status is Blocked rather than Needs Rework. A person decides: run the check once in a quiet window (recommended), or accept the per-step evidence. No seal was written.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- **F-C1 (RT1, RT7):** The binding verification `node scripts/check.mjs` did not exit 0 with the slice staged — `.rpi-tracking/changes/2026-12-30/wp4-session-start-draw-r1-changes.md:76`, `:153` — Confidence: 100/100
  - Why: check #4 (Validation evidence). The task names this command as its verification, and the changes log records `[?]` for Step 5.1 with the blocker documented. I re-ran it three times (Validation Re-run below): exit 1 each time, pytest failing only in `tests/db/`, each failure XX000, a duplicate `ct_owner` role or a deadlock. Every step before pytest passed in all three runs. The blocker is documented, so this is not a silent skip, but a final validation that has not passed is critical by the severity table.
  - Recommended action: no code change. Run `node scripts/check.mjs` in the worktree once while no other run uses `cotraining-postgres-1` (no `ct_test_*` database for the whole run, for example after the sibling W12 rounds finish), then review again so the seal binds a passing tree. Alternatively, David accepts the per-step evidence.

### Major

- (none)

### Minor

- **F-m1 (RT8):** No characterisation test pins that a drawn session's later product events (submitted, missed, disputed, verified, rescue) still record `manual` through `_record`'s default — `services/api/cotraining/app/checkin/commands.py:327` — Confidence: 80/100
  - Why: check #2 and the test lens. DECISIONS W12a decision 12 leaves this behaviour as a VERIFY for David, and nothing fails if it drifts silently. It is documented and out of scope as a behaviour change (plan Out of Scope), so it is Minor.
  - Recommended action: on the next round, add one test that ends a drawn session and asserts `session_submitted` carries `manual`, so the follow-up that changes it has to change the test too.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) picked and ran; security dropped (no critical path)
Findings log: written

Lead verification. The two BLOCK-class claims (RT1 from fidelity, RT7 from the test lens) are the same fact: confirmed at the changes log's lines 76 and 153, and again by this review's three runs. The zero-context SUGGEST RT4 is dismissed: the state it calls unguarded is W12a decision 6 (a re-proof draws nothing and keeps the first moments), and `tests/app/test_snap_moment_draw.py:180` (`test_a_re_proof_draws_nothing_and_keeps_the_first_moments`) asserts exactly that the moments stay and the mode is manual; the moment job that would read the rows does not exist yet (D6). RT5 is dismissed for the same test. Every second-opinion claim was fact-checked against the code: 0015's `down_revision` is "0012" (0015_snap_moments.py:48) and 0012 revises 0010; `HEAD_REVISION = "0015"` (tests/db/support.py:41); the Start handler returns the written mode and records `EventProperties(mode=mode, reproof=reproof)` (commands.py:430-435); `EventProperties` carries only mode and reproof; the snap_moments grants (ct_api INSERT, ct_jobs SELECT, ct_readonly all but fire_at) match the migration; composition wires `random=SystemRandom()` (composition.py:171) and all six `CheckInService(` constructions pass `random`; `planned_minutes` is an integer, neither a user key nor free text, so the erasure coverage guard (tests/db/test_erasure_coverage.py:99) does not require it in the map. A few member citations are one to three lines off their statement (grants.py:559, test_snap_moments_migration.py:170, 0015_snap_moments.py:46); the claims hold at the neighbouring lines. No claim was dismissed for failing its fact-check.

- RT1 | REQUEST_CHANGES | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp4-session-start-draw-r1-changes.md:76 | Required verification check.mjs exit 0 was not achieved in 8 retries under shared-Postgres contention; one quiet clean run is still owed before landing
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/checkin/commands.py:113 | Later events of a drawn session still record mode manual; the documented follow-up of decision 12, not a defect of this slice
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0015_snap_moments.py:48 | Parallel rounds 0013 and 0014 also revise 0012, so the union has three heads until the later lander re-points, as the task specified
- RT4 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:378 | A re-proof of a drawn session keeps planned_minutes and the first moments; dismissed, decision 6 records it and test_snap_moment_draw.py:180 tests it
- RT5 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/tests/app/test_checkin_analytics.py:110 | The re-proof analytics test checks only the event; dismissed, the kept moments and mode are asserted in test_snap_moment_draw.py:180
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:409 | Only the Start event carries camera; later product events of a drawn session record manual, a named follow-up in the docs
- RT7 | BLOCK | confirmed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-30/wp4-session-start-draw-r1-changes.md:153 | The binding verification check.mjs never exited 0 in 8 retries nor in 3 review runs, all tests/db contention; the task gate is unmet until one quiet run exits 0
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/checkin/commands.py:327 | No test pins that later events of a drawn session still record manual via the record default, the behaviour decision 12 leaves for David to verify
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_checkin_analytics.py:90 | The RT2 test asserts camera, the exact key set and the absence of every drawn instant; its negative control is recorded in the changes log
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_snap_moments_migration.py:170 | The downgrade test targets 0012 and asserts a 0012 grant on pacts.status survives; its negative control with the parent at 0010 is recorded
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0015_snap_moments.py:48 | 0015 revises 0012, 0012 sits on 0010, HEAD_REVISION is 0015 and the downgrade test targets 0012
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/commands.py:431 | RT2 fixed: the Start event takes the mode the Start wrote; EventProperties carries only mode and reproof, and a re-proof records manual
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/app/test_checkin_analytics.py:85 | New tests cover a camera Start with no moment instant in any form and a re-proof of a drawn session recording manual
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/grants.py:559 | The snap_moments and planned_minutes grants match the 0015 migration, and the 0012 pacts grants are unchanged
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:171 | CheckInService gained a required random argument; production passes SystemRandom and every test construction passes one
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/model.py:81 | planned_minutes is an integer outside the erasure map; the coverage guard requires only user-key and free-text columns, so this holds
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/app/test_checkin_analytics.py:104 | The check that the word moment is absent from the sink calls is a brittle proxy; the per-instant and fire_at checks carry the guarantee
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0015_snap_moments.py:46 | down_revision 0012 is correct; the later lander of 0013, 0014 and 0015 re-points and moves HEAD_REVISION, a landing-order matter
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:405 | A drawn Start writes camera and planned_minutes; the mode CHECK, the column grants and the store update agree across layers

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The grants docstring de-duplication may read as an integration edit at seal time — `services/api/cotraining/adapters/db/grants.py:52` — Confidence: 60/100 — the slice's line "``reports`` or ``blocks`` (round 4). The snap moments" became "The snap moments"; the changes log already expects a re-review for it (Manual verification), and this round's review is that re-review.

## Documented Deviations (not findings)

- The Start handler returns `((reproof, mode), event)` instead of a 3-tuple — Rationale: `run_command` takes `(result, event)` (changes log §Additional or Deviating Changes).
- `mode` is set in each branch rather than read back from `updated.check_in_mode` — Rationale: that field is `str | None`, which mypy refuses (same section).
- `npm ci` at the worktree root — Rationale: the contracts generator and check.mjs need the locked install; no dependency added, lockfile unchanged (same section).
- The 0012-grant assertion uses `has_column_privilege('ct_jobs', 'pacts', 'status', 'UPDATE')` — Rationale: 0012 grants column-level UPDATE on pacts (same section).

## Outstanding (not findings)

- Step 5.1: `node scripts/check.mjs` exit 0 with the slice staged — blocked by shared-Postgres contention (changes log §Blockers); see F-C1.
- Manual: the keep-both resolutions changed no line of either side except the de-duplicated grants clause — pending human verification (changes log §Manual verification). I compared each resolved hunk in this review's diff from 5ce5a26: main's lines are intact in all six files.
- Manual: David reads W12a wp4-session-start-draw decisions 10 and 12 in `docs/DECISIONS.md` — pending human verification.

## Validation Re-run (if performed)

Each run was started only when `cotraining-postgres-1` held no `ct_test_*` database. Logs are in this session's scratchpad (`wp4r1-review/`).

- `node scripts/check.mjs` (run 1, 12:35-12:43Z) — fail: every step up to mypy ok; pytest 28 failed, 2125 passed, 111 errors, all in `tests/db/`, 595 XX000 and 95 duplicate `ct_owner` role lines. A fresh `ct_test_*` database from another client was open 14 s after run 2 ended.
- `node scripts/check.mjs` (run 2, 12:44-12:52Z) — fail: pytest 41 failed, 2087 passed, 137 errors, all in `tests/db/`, 865 XX000 lines.
- `node scripts/check.mjs` (run 3, 12:53-13:01Z, after 60 s with no test database) — fail: pytest 25 failed, 2180 passed, 62 errors, all in `tests/db/`, 405 XX000, 10 duplicate-role and 5 deadlock lines.
- `uv run --frozen pytest -q` over six of the failing DB files alone (three attempts) — the first printed no failure marker, but its summary line was not captured, so I do not count it; the other two hit XX000 again within seconds.
- Marker grep `git grep -n -e '^<<<<<<<' -e '^>>>>>>>' -- services docs packages` — exit 1, no conflict marker.

## Follow-Up Work

### Deferred from scope (planned)

- Carrying a drawn session's mode into its later product events — Source: plan §Out of Scope (Open Decision 1, option a), DECISIONS decision 12.
- Re-pointing 0013 or 0014, whichever lands after this slice — Source: plan §Out of Scope.

### Discovered during review (new)

- The API's DB tests cannot run reliably while several workflows share one compose Postgres: every test database creates the cluster-wide role `ct_owner` (`alembic/versions/0001_domain_events.py:149`), so concurrent runs collide. Eleven runs of this slice's verification failed only on that. A fixture-level lock or a per-run Postgres would make the verification gate decidable — Reason: it blocks every concurrent W12 round's gate, Severity: Major (tooling, outside this slice).

## Iteration Path

- 🚫 Blocked → escalate to user with the blockers list from the changes log: run `node scripts/check.mjs` once on a quiet `cotraining-postgres-1` (or accept the per-step evidence), then review again so the seal binds a verified tree.
