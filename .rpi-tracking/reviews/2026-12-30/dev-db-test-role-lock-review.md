<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dev-db-test-role-lock | agent: review:dev-db-test-role-lock -->
# Review: dev-db-test-role-lock (serialise the DB tests' role-touching steps across checkouts)

**Related plan:** `.rpi-tracking/plans/2026-12-30/dev-db-test-role-lock-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/dev-db-test-role-lock-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/dev-db-test-role-lock-research.md`
**Reviewed at commit:** afb946814074870bee5b59776e41fc3a8d08a4f5 (slice staged, uncommitted; worktree C:/dev/af-wt/dev-db-test-role-lock of cotraining)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Repository: cotraining (external, registered for wf-wave). Rules and commands from the worktree's CLAUDE.md and services/api/AGENTS.md; the rpi-review and rpi-conventions skill texts read from the platform (rpi-review 1.0.8 1e94c1dec59a, rpi-conventions 1.1.13 67c025802547, both equal to SKILLS.lock.json). Ran unattended; assumptions are listed under Review team and in the notes below.

The five checks:

1. Plan coverage: every plan step (1.1 to 5.5) is marked `[x]` in the changes log's Plan step status, each with a matching file. No finding.
2. Research fidelity: the research commit equals the review commit (afb9468), so no citation drift. The implementation follows the Selected Approach: the lock session mirrors `_admin` (NullPool, AUTOCOMMIT, disposed in finally, support.py:127), the key is taken in ADMIN_DB, per step and never nested. Spot-checked: support.py `_admin` shape, conftest.py `_require_db` autouse skip, the four routed `command.*` call sites. The one deviation (lock_timeout through `set_config` with a bound value, support.py:137) is documented. No finding.
3. Convention compliance: `ruff check tests/db` passes (re-run here); mypy strict reported clean in the log. Docs ship with the code (services/api/AGENTS.md:53, docs/DECISIONS.md W12j). No secret: only the placeholder. One lead note on the changes log's encoding (RT21).
4. Validation evidence: `node scripts/check.mjs` exit 0 with the slice staged on reruns 3 and 5; the failed runs are logged with their causes (collisions with checkouts without the lock, one missing `npm ci`). Hand negative control recorded. The two manual criteria are pending, listed under Outstanding.
5. Scope discipline: 9 files, all under services/api/tests/db, services/api/AGENTS.md, docs/DECISIONS.md and .rpi-tracking. Nothing under apps/, scripts/spikes/, infra/, services/api/alembic/ or services/api/cotraining/; no dependency change. No finding.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT7, RT8):** The admin fixture reads the existing ct roles and grants ADMIN on them under one acquisition, but the body's upgrade takes the lock again later; another checkout can create or drop a ct role in that gap, so the admin can lack ADMIN on a role its upgrade must alter. A narrow residual the DECISIONS section does not name (item 4 names only the pg_stat_activity residual) — services/api/tests/db/test_migration_admin.py:88 — Confidence: 80/100
  - Why: check 5 and the test lens; confirmed by reading :88-106 against :124. It cannot be closed by holding the lock across the yield (that would nest), so the fix is one more residual sentence in DECISIONS item 4, or a fixture that grants after the upgrade's lock is taken.
  - Recommended action: document the residual in docs/DECISIONS.md W12j item 4 (fix now, in a later round of this slice or the next one that touches the file).
- **F-m2 (RT5):** `test_arole_lock_excludes_role_lock` checks exclusion with a fixed 0.3 s sleep while the thread connects; if the connect takes longer, the `not acquired` assertion passes without the thread ever having waited on the lock — services/api/tests/db/test_role_lock.py:132 — Confidence: 80/100
  - Why: test lens; confirmed by reading :125-135. The connect measured about 0.1 s, so the test is meaningful in practice, but it is not a proof. Waiting until pg_locks shows the second session waiting on the key would make it one.
  - Recommended action: wait on pg_locks (or a longer, bounded poll) before the assertion.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

The lead's fact-checks. RT1 and RT2 (lock-wait timeouts of 10 s and 60 s too short) are dismissed on measurement: the lock tests run here took 2.64 s for two serialised full upgrade and downgrade pairs, so one holder keeps the key about 0.65 s and a 10 s wait needs some fifteen holders queued ahead, far beyond the two or three other checkouts. RT3 (no skip when Postgres is down) is dismissed: conftest.py:48-51 has an autouse `_require_db` fixture that skips every tests/db test. RT6 (unlock error hides the body error) is dismissed: Python chains the body's exception as the context of the unlock error, so both appear in the traceback. RT12 (a join timeout leaks the database for good) is dismissed: the thread is not a daemon and keeps running, so its finally still drops the database. RT18 is dismissed: the plan's Open Decisions and DECISIONS item 5 both state why create_database and drop_database stay unchanged. RT15's citation (test_role_lock.py:571) is outside the 135-line file; the claim holds at :74 and is recorded there. RT9 is kept at NOTE: the nullcontext control is the one the plan specified and does show the probe can see an overlap. No member raised a BLOCK.

- RT1 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | services/api/tests/db/test_role_lock.py:117 | A 10 s join for the next role_lock holder may flake when other checkouts queue on the key; measured hold is about 0.65 s per migration call
- RT2 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | services/api/tests/db/test_role_lock.py:30 | JOIN_S of 60 s for the overlap probe may be exceeded by a queue of other checkouts; measured hold times make that implausible
- RT3 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | services/api/tests/db/test_role_lock.py:65 | New DB tests may not skip when Postgres is down; conftest autouse fixture skips every tests/db test
- RT4 | REQUEST_CHANGES | dismissed | - | af-reviewer | test | services/api/tests/db/test_role_lock.py:117 | Release and exclusion tests join after 10 s and may flake under queued checkouts; measured hold is about 0.65 s per call
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_role_lock.py:132 | The exclusion check relies on a 0.3 s sleep while the thread connects; a slow connect makes the not-acquired assertion pass vacuously
- RT6 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/tests/db/support.py:171 | An unlock error may hide the body error; Python chains the body exception as context so both are shown
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_migration_admin.py:88 | Admin fixture reads roles and grants ADMIN under one lock, the upgrade takes another; a ct role changed in the gap is an undocumented residual
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_migration_admin.py:88 | Same gap between the fixture grant and the body upgrade; DECISIONS item 4 names only the pg_stat_activity residual
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_role_lock.py:71 | The nullcontext control opens no session, so it shows the probe sees overlap but not under the real lock timing
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_role_lock.py:74 | The concurrent-migrations test has no automated negative control; the probe test carries the proof of serialisation
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_role_lock.py:74 | Two migrations in one process are ordered by the lock, so this test shows both succeed in turn; the only lockless check was by hand
- RT12 | NOTE | dismissed | - | af-reviewer | test | services/api/tests/db/test_role_lock.py:94 | A join timeout may leak the ct_test database; the non-daemon thread keeps running and its finally drops it
- RT13 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/support.py:52 | No test shows lock_timeout turns an accidental nested lock into SQLSTATE 55P03 instead of a hang
- RT14 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/support.py:127 | Each waiter holds one extra admin-database connection before Alembic opens its own; low impact locally
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/test_role_lock.py:74 | The concurrent-migration test can still fail while a checkout without the lock runs; DECISIONS item 8 records it
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/support.py:217 | downgrade_reporting_kept calls asyncio.run inside role_lock, so it works only from a thread with no running loop, as documented
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/support.py:228 | drop_database runs outside the lock; another checkout dropping a database between the kept read and the downgrade is a narrow residual
- RT18 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/tests/db/support.py:222 | create and drop database outside the lock should be stated as judged unnecessary; plan and DECISIONS item 5 already state it
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/db/support.py:137 | lock_timeout set at session level applies to advisory-lock waits, so a stuck holder errors after 600 s
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/db/support.py:162 | necessity: role_lock and arole_lock duplicate little logic; the async twin is needed for bodies already on the loop
- RT21 | NOTE | confirmed | - | af-reviewer | lead | .rpi-tracking/changes/2026-12-30/dev-db-test-role-lock-changes.md:60 | The changes log is not valid UTF-8 in its Phase 5 list; a legacy-encoded dash shows as a replacement character
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/db/support.py:218 | downgrade_reporting_kept is a second direct command.downgrade call site inside its own lock; correct, since nesting would self-wait

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Residual race on DROP DATABASE between the kept read and the downgrade — services/api/tests/db/support.py:228 — Confidence: 60/100 — narrow window, clears with the pg_shdepend read; not seen in any run
- Changes log encoding — .rpi-tracking/changes/2026-12-30/dev-db-test-role-lock-changes.md:60 — Confidence: 70/100 — tracking text only; no reader known to fail on it
- No test of the 55P03 path for an accidental nesting — services/api/tests/db/support.py:52 — Confidence: 55/100 — the rule is documented; a test would need a short timeout variant

## Documented Deviations (not findings)

- lock_timeout set with `set_config('lock_timeout', :value, false)` and a bound constant instead of a literal SET — Rationale: one source for the value, no f-string SQL (changes log, Additional or Deviating Changes)
- `_max_overlap` collects thread exceptions and the barrier waits with a timeout — Rationale: an exception in a thread would otherwise be lost
- `test_arole_lock_excludes_role_lock` joins through asyncio.to_thread — Rationale: never block the event loop

## Outstanding (not findings)

- Two checkouts running `pytest tests/db` at the same time both go green, once the other worktrees carry this slice — from changes log, Manual verification (pending human)
- A single run is not noticeably slower than main at a quiet moment (expected about +0.1 s per migration call) — from changes log, Manual verification (pending human)

## Validation Re-run (if performed)

- `uv run --directory services/api ruff check tests/db` — pass
- `uv run --directory services/api pytest tests/db/test_role_lock.py -rs -q --durations=5` — pass, 5 passed; slowest 2.64 s (the two serialised full migrations)
- `node scripts/check.mjs` — not re-run here (eight minutes on the shared server while other checkouts run without the lock); the changes log's reruns 3 and 5 are the evidence

## Follow-Up Work

### Deferred from scope (planned)

- check.mjs holding one lock for a whole pytest run — Source: plan, Out of Scope
- Scrub of leaked ct_test databases and probe roles after killed runs — Source: research, Potential Next Research

### Discovered during review (new)

- Name the admin-fixture residual in DECISIONS item 4 and make the exclusion test wait on pg_locks (F-m1, F-m2) — Reason: minor findings of this review, Severity: minor
- Rebase the other CoTraining worktrees onto this slice once it lands, so their DB runs take the lock — Reason: the lock only orders holders that take it, Severity: minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
