<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-live-channel-r3 | agent: review:wp4-live-channel-r3 -->
# Review: wp4-live-channel-r3 (integration round 3 of the live channel, no-code re-review)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-r3-research.md`
**Reviewed at commit:** ac2c9df531e35a07ecc7fb55dcb70baf454ef7c5 on branch run/wp4-live-channel-r3, with the slice staged in the index and nothing committed
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Round 3 is a no-code integration round. The four conflict resolutions hold, and the live channel and the moment job share no pg_notify channel, no outbox table and no tick role. The two carried round 2 Minors are fixed. I re-ran `node scripts/check.mjs` with the slice staged, and it exited 0: all 18 steps ok (--fast), pytest 2601 passed and 354 skipped, jest 130 suites and 2017 tests. `--full` could not run because the Docker daemon is down. So tests/db did not run on this tree. The one Minor is a wording ambiguity in DECISIONS item 19 and does not block the merge.

Ran unattended as the review lead in `/wf-wave`, with no Agent tool, in this agent's context. Skill headers loaded: rpi-review v1.0.8 `1e94c1dec59a` and rpi-conventions v1.1.13 `67c025802547`. The platform copy and the preloaded copy carry the same header, and both equal the platform's `SKILLS.lock.json`. Rules read: the worktree's CLAUDE.md (verification command `node scripts/check.mjs`), AGENTS.md and services/api/AGENTS.md.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** DECISIONS item 19 calls round 3 "no-code" and then ends "F-m1 and F-m2 fixed", without naming which review's F-m1 and F-m2. Items 17 and 18 use the same IDs for round 1's review findings. Evidence: `docs/DECISIONS.md:1247`. Confidence: 85/100
  - Why: check 3, convention (docs ship accurate with the code). Item 17 (`docs/DECISIONS.md:1245`) closes with "(F-m1, F-m2)" for round 1's review (the hub interleaving and listener restart tests). Item 18 (`:1246`) says "F-m1, F-m2, F-m3 ... confirmed". Item 19's "F-m1 and F-m2 fixed" means round 2's review (the item 17 wording and the dead `quoted` helper), but a reader cannot tell that. F-m2's fix also touched a test file, `scripts/secret-scan.test.mjs`, which sits oddly beside "no-code". Production code is in fact unchanged.
  - Recommended action: at the next touch of the W14e section, reword the last clause of item 19. One option is "round 2 review F-m1 (item 17 wording) and F-m2 (the scan test's dead helper) fixed; no live-channel code changed". This is a docs-only edit, and docs are left out of the seal's fingerprint.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 8, pinned always), ran; security dropped (score 0, no critical path). Pick total 48, budget 2, small true, fallback false. The test lens found nothing.
Findings log: written

No member raised a BLOCK. I fact-checked each second-opinion claim against the tree: RT4 and RT10 are dismissed and listed here, and every other claim holds.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1247 | Item 19 says no-code round yet ends F-m1 and F-m2 fixed, without naming the review round; items 17 and 18 use the same ids for round 1 findings
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:124 | allowedBy matches a value entry as a substring of the finding; pre-existing on main, not changed by this slice, low risk given the long quoted entry
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1246 | Item 18 records the dropped round 1 allowlist entry once, matching the single entry in secret-scan.mjs and the new test
- RT4 | NOTE | dismissed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1247 | Item 19 makes no claim that the check was green; the lead re-ran the check anyway and it exited 0
- RT5 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .rpi-tracking/changes/2026-12-31/wp4-live-channel-r3-changes.md:13 | tests/db did not run in round 3 because the Docker daemon is down; round 2 ran them, and round 3 touched no SQL or Python
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/service.py:36 | The moment job waits on a moment.ack the live channel does not publish; no collision, a future-slice edge
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:1247 | No outbox use and no tick role for the live channel holds: the only pg_notify is UnitOfWork.notify, and the live code has no database outbox use
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/signals.py:35 | ct_live is the one pg_notify channel; no moment type is in MAPPED_TYPES, so a moment fire publishes nothing
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:1247 | The round 3 line holds by construction: the code diff from main is round 2 code unchanged, only DECISIONS and the scan test moved
- RT10 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.test.mjs:125 | Names no defect: the literal-match filter with its length assertion is the intended guard, so there is nothing to change

## Lower-confidence notes (below report threshold)

Confidence 50–79 is listed here for the record and not filed as findings. Confidence below 50 is left out.

- tests/db did not run on the rebased tree: `scripts/check.mjs` (`--full` refused, Docker down) — Confidence: 60/100. Round 2 ran the database suite, including `tests/db/test_live_notify.py`. Main ac2c9df adds the moment job, which has no migration (W15b decision 4). Round 3 changed no SQL or Python. A database-level interaction of the two slices is therefore unlikely, but this tree has not proven it.

## Documented Deviations (not findings)

- The plan's Step 3.2 grep for `outbox` under app/live matches `protocol.py`'s `self._outbox`, which is a per-connection in-memory frame queue and not the database outbox. Rationale: the grep term is broader than the concept it checks (changes log, Additional or Deviating Changes). I confirmed it: the moment job's outbox use is `enqueue_push` and `OutboxDrainer` in moment/service.py, and the live code never calls either.
- `--full` fell back to `--fast` because the Docker daemon is not running. The plan allowed this fallback (Step 4.2, Risks).

## Outstanding (not findings)

- `node scripts/check.mjs --full` (tests/db against the compose postgres) has not run on this tree. Before landing, start Docker Desktop and run it in `C:/dev/af-wt/wp4-live-channel-r3`. It is optional, because the task's verification (`node scripts/check.mjs` exits 0 with the slice staged) is met.
- Manual criterion, pending human: items 17 to 19 credit each round with its own work. The lead's reading: item 17 now holds only round 1's work and names `test_live_hub.py`, and item 18 holds the allowlist clause once. Item 19's ID wording is F-m1 above.
- Manual criterion, pending human: the collision answer for the hosted single-database setup. The lead's reading: signals.py `MAPPED_TYPES` (:66) has no moment kind, and moment/service.py issues no notify. It is left to David to certify.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (default `--fast`, slice staged, run by the lead on 2027-01-01): pass. Exit 0, "check: all 18 steps ok (--fast)". Secret scan ok, scripts test ok, infra verify ok, ruff "All checks passed!", mypy ok, pytest "2601 passed, 354 skipped in 132.57s", contracts ok, mobile lint, typecheck and test ok ("Test Suites: 130 passed", "Tests: 2017 passed"), web lint, typecheck, test and build ok. No retry was needed.
- `docker ps`: fail. The Docker daemon is not running, so `--full` was not attempted by the lead.
- Resolution checks (read-only):
  - `docs/DECISIONS.md:1196` `## W15b decisions` and `:1225` `## W14e decisions`: both present. pass
  - The word diff of `services/api/AGENTS.md` line 5 against ac2c9df adds only the "Since W14e ... `/v1/live` ..." sentence to main's intro. pass
  - `ports.py:10-11`: `from collections.abc import Callable, Mapping, Sequence` and `from dataclasses import dataclass, field`. pass
  - `test_settings.py:188-190`: a two-line comment that ends in "+ 7 live channel keys (W14e)", and `assert len(names) == 126`. pass
- Collision grep: `pg_notify`, `LISTEN` and `.notify(` in services/api/cotraining appear only in adapters/db/listen.py, adapters/db/uow.py, app/events.py, app/live and ports.py. app/moment has none of them: its `notify` hits are the domain module `cotraining.domain.notify` (push policy), not pg_notify. pass

## Follow-Up Work

### Deferred from scope (planned)

- The hosted VERIFY items (the ingress idle timeout, B1ms `max_connections` with the listener, scale-out and min-0) — Source: plan Out of Scope; DECISIONS W14e item 16.
- A live frame for the moment fire or `moment.ack` — Source: research Potential Next Research; plan Out of Scope.

### Discovered during review (new)

- Reword the last clause of DECISIONS item 19 to name the review round — Reason: F-m1 above, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
