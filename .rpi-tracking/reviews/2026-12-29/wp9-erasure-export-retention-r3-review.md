<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: review:wp9-erasure-export-retention-r3 -->
# Review: wp9-erasure-export-retention-r3 (rework round 3)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-erasure-export-retention-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-erasure-export-retention-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-erasure-export-retention-r3-research.md`
**Reviewed at commit:** 94c463362d05d55a3d019372e365e1318696575c, with rounds 1 to 3 staged on top
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Every finding of the round-2 review (F-M3, F-m8 to F-m11) is fixed, and every earlier fix still holds. One minor test gap remains (F-m12), and it does not block. Run notes (unattended): this is a worktree of the external repository `C:/dev/cotraining`, so the commands came from its `CLAUDE.md`. I read the skill texts in the platform: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.13 67c025802547. The project copy and the preloaded copy carry the same header, and both equal `SKILLS.lock.json`. There was no Agent tool, so I ran the five checks in this context.

## Findings

Reported findings carry confidence 80 or more. Observations at 50 to 79 are in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m12 (RT13):** Rotation among failed export rows by their last attempt is claimed but not tested — `services/api/tests/app/test_retention_tick.py:304`, `services/api/tests/db/test_retention_store.py:229` — Confidence: 85/100. Both tests mark rows at a single instant (`FixedClock(NOW)`, or one marked row), so an `ORDER BY delete_attempted_at DESC NULLS FIRST` would pass them. The property the task asked for does hold and is tested by N4 and N4sql: stuck rows go behind untried ones and cannot fill the batch for good. What no test pins is the order among stuck rows, which DECISIONS item 16 and the `retention.py:55-57` comment describe. A follow-up: a test with two marks at different times.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Fact-checks and corrections. No member raised a BLOCK. I checked every second-opinion claim against the code:

- **Corrected citations.** Several citations pointed past the end of their files, so each row now cites the line its claim rests on:
  - zero-context `adapters/db/erasure.py:468` is now `:80` (`_OPEN_PACTS`), and `:499` is now `:113` (the `jsonb_path_exists` scrub);
  - second opinion B `app/retention/tick.py:308` is now `:156`, and `app/erasure/commands.py:1` is now `:117`;
  - second opinion B `adapters/db/retention.py:67` is now `:61` (the `ORDER BY`).
- **One claim dismissed: RT20.** Second opinion B said that a concurrent call whose re-read finds no open request answers 500. The re-raise path exists (`commands.py:116-117`), but it cannot be reached:
  - `_OPEN_REQUEST` reads every status except `done` (`adapters/db/erasure.py:43-46`);
  - a request completes only after `erasure_settle_seconds` (60 s, `settings.py:176`, applied by `ErasureTick.complete_due`);
  - the winning insert committed milliseconds before the loser's re-read, so the request is still open when the loser reads it.
- **One SUGGEST recorded as a NOTE: RT16.** Second opinion B's SUGGEST on the unlocked renewal read is the same claim that fidelity, the zero-context reviewer, the test lens and second opinion A each filed as a NOTE. It is real: `pact/commands.py:411-414` reads the user row with no lock. It is also benign. The pending pact it can leave no longer blocks completion (`_OPEN_PACTS`), the partner can leave it, and DECISIONS item 16 names a pending pact left holding the pseudonym, with a notifier as the follow-up.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/pact/commands.py:411 | Renew reads each member user row without a lock, so a request committing just after can leave one pending pact; pending no longer blocks completion, so it is benign
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/db/retention.py:54 | Failed export rows are reordered, never skipped, so a permanently stuck file is retried every beat once fresh rows run out; the bounded behaviour the plan chose
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/erasure/tick.py:116 | If the guarded bookkeeping write fails too, the request keeps its old checked_at and may sort first next beat; the beat goes on but that request does not rotate
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:412 | A partner renewal landing between the requester leave and the request commit can still create a pending pact with the requester; same as RT1
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/erasure.py:80 | A signature given in flight before the request commits can let the partner activate a pending pact later; an active pact then blocks completion, the safe side
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_erasure_coverage.py:230 | The citext probe skips when the test role cannot create the extension; on the compose image it ran with 0 skipped
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/erasure.py:113 | necessity: the event scrub runs jsonb_path_exists over every domain_events row per completion, a full scan that grows with the log; acceptable now
- RT8 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_erasure_coverage.py:230 | The citext negative control can pass unexercised on a Postgres without the extension; consider failing instead of skipping; same as RT6
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/pact/commands.py:413 | The renewal racing an erasure request is untested and lands in the named follow-up state; same as RT1
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_erasure_commands.py:108 | The concurrent-request test patches the fake open_request; the SQL side is covered by the store mapping test only, with no two-connection test
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/erasure.py:197 | The unique-violation mapping reuses the private identity helper, as pacts.py does; consistent, and it ties the adapters to one another
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0010_erasure_export_retention.py:159 | Revision 0010 is edited in place, safe only while unmerged; the ct_jobs column grant matches the grants.py JOBS map
- RT13 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_retention_tick.py:304 | Rotation of failed export rows by last attempt is claimed but untested; every mark is at one instant, so a descending order would pass every test
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/retention/tick.py:156 | mark_delete_failed shares the step transaction with remove and commit, so a failed remove rolls the marks back for that beat only
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/retention.py:61 | Rows a legal hold keeps back stay unmarked and sit at the front, costing pages up to retention_max_pages; bounded by the paging
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:412 | The unlocked renewal read can leave a pending pact holding the erasing member; it does not block, item 16 names it, no test covers the race; same as RT1
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:817 | Item 15 Tests bullet still says a pending pact blocks; item 16 states that it supersedes it, but a reader who stops at item 15 is misled
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0010_erasure_export_retention.py:58 | down_revision 0008 beside sibling 0009 gives two heads until the second slice to land re-points it; a named integration step
- RT19 | NOTE | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:5 | The Overview merge keeps main 87bda29 text in full with the slice Since W10 sentence appended; no conflict marker in AGENTS.md or DECISIONS.md
- RT20 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/commands.py:117 | The re-raise when the re-read finds no open request is unreachable: the open request cannot complete inside the 60 s settle delay

## Lower-confidence notes (below report threshold)

- The renewal read takes no lock — `services/api/cotraining/app/pact/commands.py:411` — Confidence: 70/100. The race window is narrow and, after the open_pacts change, harmless. A `FOR SHARE` on the user rows would close it, if David wants it closed (RT1, RT4, RT9, RT16).
- The citext probe skips on a Postgres without the extension — `services/api/tests/db/test_erasure_coverage.py:230` — Confidence: 60/100. CI on the compose image runs it, and both the implementer's run and my rerun skipped 0. A different database in CI would silently weaken N6 iii and iv (RT6, RT8).

## Documented Deviations (not findings)

The rationale for each is in the changes log, under "Additional or Deviating Changes":

- `renew` also refuses when a member's user row is missing. Rationale: that member cannot sign either; refusing writes nothing, and the FK makes the case unreachable.
- Step 2.3 builds the pending membership through `world.joined` instead of hand-built records. Rationale: the same state, reached through the service path.
- Negative control N4sql was added for the SQL `ORDER BY`. Rationale: N2 already had an SQL half, and N4 covered only the tick's call.
- N4 fails at the marker assertion, before the rotation assertion. Rationale: with no mark the order cannot change.
- Extra docstrings now state the active-or-paused rule (the `ErasureService` module docstring and `ErasureTick._complete`). Rationale: they were stale after F-M3.
- Docker Desktop and the compose Postgres were started locally. Rationale: the plan's DB validation needs them.

## Outstanding (not findings)

The changes log lists four manual criteria as pending human verification:

- Each negative control failed before its restore. I read the table but did not rerun the controls.
- DECISIONS items 14 and 16 read true against the code. I checked item 16 against `_OPEN_PACTS` and `renew`, and they agree. David still owns the reading.
- Every file the round wrote is in the plan's list. `git status` shows no change under `apps/`, `scripts/spikes/`, `infra/` or `packages/contracts/` from this round.
- Refusing the renewal, rather than skipping the member, is what David wants. This is the plan's Open Decision 1, and it was taken unattended. DECISIONS item 16 says David may override it.

## Validation Re-run (if performed)

All commands ran from `services/api` against the compose Postgres on 4711. No SQLSTATE XX000 occurred.

- `uv run pytest tests/app/test_pact_commands.py tests/app/test_erasure_commands.py tests/app/test_erasure_tick.py tests/app/test_retention_tick.py tests/db/test_erasure_store.py tests/db/test_retention_store.py tests/db/test_erasure_coverage.py tests/db/test_erasure_migration.py tests/db/test_grants.py -rs`: pass, 112 passed, 0 skipped (the citext probe ran)
- `uv run ruff check`: pass
- `uv run ruff format --check`: pass (245 files)
- `uv run mypy`: pass (234 source files)
- I did not rerun the full `node scripts/check.mjs`. The changes log records exit 0 on its rerun, after one first-run jest timeout in `apps/mobile`, which this round does not touch.

## Re-review 3

This is round 3 of the slice, reviewed in a new log. Round 2's log is `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-r2-review.md`. Its findings, all fixed this round:

- **F-M3 (RT23, RT24, RT39) fixed.**
  - `renew` refuses a member whose `erasure_requested_at` is set (`app/pact/commands.py:411-414`).
  - `_OPEN_PACTS` excludes `pending` (`adapters/db/erasure.py:80-85`), and so does the fake.
  - DECISIONS item 14's A2 sentence is corrected, and item 16 records the round.
  - The tests cover both orders, before and after the completion. Negative controls N1 and N2 failed with the fix removed.
- **F-m8 (RT27) fixed.** `insert_request` maps the unique violation to `ErasureRequestTaken` (`adapters/db/erasure.py:196-199`). `request_erasure` then answers the open request's id (`app/erasure/commands.py:111-117`). `run_command` re-raises after its rollback (`app/events.py:140-142`), so the port exception reaches the handler. Negative control N3.
- **F-m9 (RT35, RT34) fixed.** The fix adds the `delete_attempted_at` marker (0010), the `NULLS FIRST` order (`adapters/db/retention.py:58-63`), the mark of the failed rows (`app/retention/tick.py:152-156`) and the `ct_jobs` column grant, which matches `grants.py`. Negative controls N4 and N4sql. The residual test gap is F-m12.
- **F-m10 (RT38, RT37) fixed.** The bookkeeping write is guarded, and its class is counted (`app/erasure/tick.py:114-121`). Negative control N5.
- **F-m11 (RT32) fixed.** The text-array and citext probes are in place, and each one failed its own control (N6 i to iv).
- **Kept:** `legal_hold` is read through the port with `NoLegalHoldYet` wired, and the wiring over 0009 is named in DECISIONS item 16. The migration stays 0010 (`down_revision` 0008). No file under `apps/` or `scripts/spikes/` changed.

The five checks:

1. **Plan coverage.** Every step from 0.1 to 8.5 is `[x]` in the changes log's step table, with a matching file.
2. **Research fidelity.** The review commit equals the research commit (94c4633), so the citations have not drifted. I spot-checked `pact/commands.py` `renew`, `_OPEN_PACTS`, `insert_request` and the retention `_DUE` order. The implementation follows the selected fixes, and the `PactMemberTaken` pattern is mirrored.
3. **Convention compliance.** ruff, format and mypy are green. `services/api/AGENTS.md` and `docs/DECISIONS.md` ship with the code.
4. **Validation evidence.** The changes log records a green check on its rerun and six negative controls, each patch asserted by its sha256. My rerun of the round's suites is green.
5. **Scope discipline.** The round's 19 paths are all in the plan's file list, and there is no mobile UI.

### Re-review 3 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- The integrator's step from DECISIONS item 16. Whichever slice lands second, this one or `wp9-report-block-admin-r3` (0009):
  - wires the real `LegalHold` adapter;
  - classifies `reports.target_id` and `holds.subject_id` in `PERSONAL_DATA_MAP`;
  - re-points 0010's `down_revision` to 0009;
  - sets `HEAD_REVISION`.
  Source: plan, Out of Scope.
- A partner notifier for a pending pact left holding an erased pseudonym, and a deadline alarm for a blocked request. Source: DECISIONS item 16.

### Discovered during review (new)

- A test that pins the order among failed export rows (two marks at different times). Reason: F-m12. Severity: Minor.
- Item 15's "Tests (F-m6)" bullet could carry a "superseded by item 16" marker. Reason: RT17. Severity: Note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
