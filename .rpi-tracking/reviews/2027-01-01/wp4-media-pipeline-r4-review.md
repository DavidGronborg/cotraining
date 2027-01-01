<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r4 | agent: review:wp4-media-pipeline-r4 -->
# Review: wp4-media-pipeline round 4 (round 3's open review findings)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-media-pipeline-r4-plan.md`
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-media-pipeline-r4-changes.md`
**Research:** `.rpi-tracking/research/2027-01-01/wp4-media-pipeline-r4-research.md`
**Reviewed at commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (the slice staged on top, in worktree C:/dev/af-wt/wp4-media-pipeline-r4 of C:/dev/cotraining)
**Review date:** 2027-01-01

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Round 3's open findings are closed. F-M3 (RT30), F-m4 (RT31) and F-m5 (RT46) are fixed, and I verified each one against the code and by a re-run. Round 3's fixes for F-M1, F-M2 and F-m1 to F-m3 are still present, and their tests pass. No new finding reaches the report threshold.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

### Round 3 findings verified this round

- **F-M3 (RT30): fixed.** `test_an_earlier_moments_pair_does_not_count_for_the_next_one` (`services/api/tests/db/test_capture_probe.py:182-188`) puts the pair at `first_at + 1s` and `first_at + 2s`. It asserts that the gap between the moments is wider than `SPAN`, then asserts that the second moment is not captured and the first one is. The pair is below `second_at + SPAN`, so the upper bound at `captures.py:36` admits it for the second moment. Only `uploaded_at >= fire_at` (`captures.py:35`) rejects it. Control A in the changes log (the bound deleted) failed this case and `test_a_front_before_fire_at_is_not_captured`, and the file was restored and matched by hash `e97734fe…`. I re-ran the file on a throwaway Postgres: 17 passed.
- **F-m4 (RT31): fixed.** The combined test became three cases (`test_capture_probe.py:119-140`). The span-end case keeps the front inside and moves only the back to `fire_at + SPAN`. The start case keeps the back inside and moves only the front to `fire_at - 1s`. The positive case puts the front at `fire_at` and the back at `fire_at + SPAN - 1s`. Control B (`<` made `<=`) failed the span-end case.
- **F-m5 (RT46): fixed.** `MediaRun.run_once -> MediaReport` is at `services/api/cotraining/app/snaps/warm.py:52`, and `_run` reads `report.errors` and `report.retried` at `:122-125`. `grep -cE "_count|getattr" warm.py` prints 0, and mypy strict passes. The two fakes are retyped: `test_warm_media.py:41`, and `HeldRun` in `test_moment_service.py` (a documented deviation).
- **F-M1: present.** `process` starts the run with `asyncio.ensure_future` and returns at once (`warm.py:88-92`). `settle(until)` waits on the injected clock and abandons the run at `until` (`:94-114`). `test_a_held_warm_run_neither_delays_the_window_nor_outlives_the_pass` (`test_moment_service.py:1053`) pins the window give-up, the probe time, the missed record and the pass deadline.
- **F-M2: present.** `_run` re-wakes after the lease when `errors` is set and after the backoff when `retried` is set (`warm.py:122-125`). `_abandon` re-wakes after the lease (`:114`). The unit tests are in `test_warm_media.py`, and they pass.
- **F-m1: present.** `credential(environ)` reads `AZURE_CLIENT_ID` from the injected mapping (`services/api/cotraining/adapters/azure/config.py:46-51`).
- **F-m2: present.** The same MomentService-level held-run test as F-M1.
- **F-m3: present.** `(SnapStatus.EXPIRED, False)` is at `test_capture_probe.py:159`, and the `[expired-False]` case passed in my re-run.

### The five checks

1. **Plan coverage.** Every plan step (1.1 to 5.3) has an `[x]` row in the changes log's `## Plan step status`, plus one added step, 2.3. Each row matches a changed file or a recorded run.
2. **Research fidelity.** The research commit is bf2f5fb, and HEAD is bf2f5fb. The slice is staged, not committed, so no citation has drifted. I spot-checked these citations and each one resolves: `captures.py:35-36` (the two bounds), `warm.py:52` (the Protocol), `config.py:46` (`credential`) and `test_moment_service.py:1053` (the held-run test). The implementation follows the selected approach: tests and one type change, with no SQL change.
3. **Convention compliance.** ruff check passes, ruff format passes (390 files already formatted), and mypy strict passes (373 source files). The DECISIONS line is one line, item 23, in the W14a section (`docs/DECISIONS.md:1279`).
4. **Validation evidence.** The changes log records `node scripts/check.mjs` exit 0 with the slice staged (18 steps). The first run failed only because `npm ci` had not been run in the worktree. The log also records `tests/db` at 390 passed on a throwaway Postgres, and `test_settings.py` with the count at 136. I re-ran part of this myself (see Validation Re-run).
5. **Scope discipline.** Nothing changed under `apps/` or `scripts/spikes/` (the staged diff from bf2f5fb is empty there). Migration 0016 still has `down_revision = "0015"`. The SQL, settings, infra and dependencies are untouched this round. The one file outside the plan, `test_moment_service.py`, is a documented deviation.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, the implementer tier is opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

No member raised a BLOCK. I fact-checked every second-opinion claim against the code before counting it. The test lens's `team.lensFiles` was empty, and the member reviewed the test and source files in `team.files` instead, which covers the pinned lens. The zero-context SUGGEST on the abandon-during-re-wake race is real by reading, and I lowered it to NOTE: the result is at most one extra media execution that finds nothing, and it needs a rare timing (confidence 55).

- RT1 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/warm.py:111 | An abandon that lands while the run posts its own re-wake leaves that thread post running and adds the lease re-wake, so two wake-ups; harmless, rare, untested
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/warm.py:114 | The abandon path always posts a lease-delayed wake-up, even when the cancelled run had claimed nothing; a cheap spurious wake the docstring does not state
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/warm.py:111 | Cancelling a run inside a database transaction relies on the async driver to roll back or invalidate the connection; no test cancels against a real connection
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_capture_probe.py:156 | A failed snap counts as captured, including one erasure marked missing upload; the domain rule, dismissed before as RT8 and RT25, could get a line in DECISIONS
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1253 | W14a items 1 and 17 still name wp4-moment-job as binding a snap to its moment, which item 22 superseded; a superseded-by note would keep the record consistent
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_moment_service.py:1061 | The pass-level held-run test wires no wake-up, so the re-wake after an abandon is proven only in the unit tests; the gap is named in a comment
- RT7 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_capture_probe.py:138 | No recorded negative control makes the lower bound strict; the fire_at-inclusive case would fail under it by reading, but only controls A and B ran
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/db/test_capture_probe.py:187 | The fidelity member did not run the probe tests; the lead re-ran the file on a throwaway Postgres, 17 passed, and the changes log records controls A and B
- RT9 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/jobs/media.py:76 | The media job sums fixed MediaReport fields by constant key; that is not the int-or-tuple duck typing F-m5 named, which lived in warm.py and is gone
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/snaps/warm.py:96 | A blocking storage call already in a worker thread outlives an abandoned run; documented in the module docstring and covered by the claim lease
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/db/test_capture_probe.py:181 | F-M3 holds: only the lower bound rejects the earlier pair for the later moment, and control A failed the case
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/db/test_capture_probe.py:124 | F-m4 holds: each boundary case moves one side only, and control B failed the span-end case
- RT13 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/tests/db/test_capture_probe.py:170 | necessity: dropping the next-moment test would lose the only cross-moment check of the upper bound; it is not redundant with the span-end case

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. (Below 50 is omitted.)

- Two wake-ups when an abandon lands during a re-wake post — `services/api/cotraining/app/snaps/warm.py:111` — Confidence: 55/100 — a real race by reading, but rare, and it costs at most one empty execution (RT1)
- A strict lower bound (`>` for `>=`) has no recorded negative control — `services/api/tests/db/test_capture_probe.py:135` — Confidence: 60/100 — by reading, the positive case fails under it, but no run shows that (RT7)

## Documented Deviations (not findings)

- `services/api/tests/app/test_moment_service.py`: `HeldRun.run_once` is annotated `-> MediaReport`. Rationale: mypy strict rejected the second fake against the typed Protocol (changes log §Additional or Deviating Changes, traced to Step 2.2).
- `npm ci` at the worktree root before the second `check.mjs` run. Rationale: CLAUDE.md's install step. It installs only gitignored `node_modules` (changes log §Additional or Deviating Changes).

## Outstanding (not findings)

- Manual: the negative controls, with their failing test names and restored hashes, are as the changes log records. This is pending human verification (changes log §Manual verification). The lead read them and re-ran the unmodified probe file. The lead did not repeat the controls, because this stage may write only the review paths.
- Manual: only the planned files changed, and nothing under `apps/` or `scripts/spikes/`. Pending human verification. The lead found the staged diff empty under those paths.
- Carried from earlier rounds, David's to decide: binding `snaps.moment_id` (RT38, a grants revision) and one queue token path (RT16, RT37, after S-2).

## Validation Re-run (if performed)

- `uv run --frozen pytest -q tests/app/test_warm_media.py tests/app/test_moment_service.py tests/test_composition.py tests/test_media_job.py` (in `services/api`): pass
- `uv run --frozen mypy`: pass, no issues in 373 source files
- `uv run --frozen ruff check .` and `ruff format --check .`: pass
- `grep -cE "_count|getattr" services/api/cotraining/app/snaps/warm.py`: 0
- `COTRAINING_TEST_DB_PORT=4794 COTRAINING_REQUIRE_DB=1 uv run --frozen pytest -rA tests/db/test_capture_probe.py` on a throwaway `postgres:16.16` at 127.0.0.1:4794, with synthetic data and the compose file's placeholder credential (the container is removed): 17 passed, 0 skipped
- `node scripts/check.mjs`: not re-run by the lead. The changes log records exit 0 with the slice staged, and wave W16b's mobile jest load runs in parallel.

## Follow-Up Work

### Deferred from scope (planned)

- Binding `snaps.moment_id` (RT38). Source: plan §Out of Scope, DECISIONS W14a item 22.
- One queue token path (RT16, RT37). Source: plan §Out of Scope.
- The `SnapService.complete` round trip to the probe (RT15), the outbox-row test (RT14) and a validator for span below min-gap (RT33). Source: plan §Out of Scope.

### Discovered during review (new)

- A "superseded by item 22" note on W14a items 1 and 17. Reason: RT5. Severity: NOTE.
- Make the abandon path skip its lease re-wake when the run's own re-wake is already posting, or say in the docstring that a spurious wake can happen. Reason: RT1 and RT2. Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
