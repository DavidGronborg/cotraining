<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: review:dom-state-machines-r3 -->
# Review: dom-state-machines-r3 (CoTraining W2, round 3 of the five pure state machines)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-state-machines-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/dom-state-machines-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/dom-state-machines-r3-research.md`
**Reviewed at commit:** 3e5b96e41148fa3df530999991fecadf2b5bc4cf (the slice is staged on top, uncommitted)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4 (RT3 with RT9, RT11 with RT14, RT8, RT15)

Every open item of round 3 is closed with tests: F-M4 (verify deadline, exact complement of AutoApprove), the Retry bound, F-m8 to F-m13, and the naive-datetime guard through `zone_time.require_aware`. The round-1 majors are untouched. `node scripts/check.mjs` exits 0 on my re-run. The four minors are integration notes for later slices (store and scheduler) and two test gaps. None of them blocks the merge.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT3, RT9):** `fire_at` is typed `SecretInstant` but nothing checks the type at runtime. A store that rehydrates a state with a raw datetime gets `AttributeError` at `reveal()` inside `_trigger`, not a typed `ValueError`. DECISIONS item 11 says a store reads the value through `reveal()`, but it does not say who wraps moment_draw's datetimes. Evidence: `services/api/cotraining/domain/snap_moment.py:119` and `:205`. Confidence: 90/100.
  - Why: second opinion A and the zero-context reviewer, verified against the code. `_require_aware_state` checks only `datetime` fields (`state_machine.py:102`), and `moment_draw.py` returns plain datetimes. Mypy strict catches the typed path, and no caller exists yet, so the lead graded this SUGGEST, not REQUEST_CHANGES.
  - Recommended action: in the store or scheduler slice, add a `__post_init__` isinstance check or one DECISIONS sentence naming the wrapper.
- **F-m2 (RT11, RT14):** Renew now depends on `activated_at`, and nothing documents how a projection or store folds it from `PactActivated.at`. A state rebuilt without the field refuses a legitimate renewal with `never_activated`. Evidence: `services/api/cotraining/domain/pact.py:363`. Confidence: 85/100.
  - Why: second opinions A and B, verified. DECISIONS item 5 says the last signature records `activated_at`, but it gives no fold rule for persistence.
  - Recommended action: the persistence slice states the fold rule, or the next round adds it to item 5.
- **F-m3 (RT8):** No test runs a full fail, retry, fail, retry cycle to the limit. Every retry-limit test sets `retry_count` by hand. Evidence: `services/api/tests/domain/test_media_asset.py:146`. Confidence: 85/100.
  - Why: test lens, verified. The tests at lines 134-168 build their states with `replace(..., retry_count=...)`. `_processing_failed` keeps the count through `replace`, but no test asserts that.
- **F-m4 (RT15):** No test pins that, after a re-proof, the verify deadline runs from the second submission's `ended_at`. Evidence: `services/api/tests/domain/test_planned_session.py:349`. Confidence: 85/100.
  - Why: test lens, verified. The code is right: `_reproof` clears `ended_at` and `_end` sets it again (`planned_session.py:316-333`). The deadline tests use only the first submission.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, implementer opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

The lead checked every member claim against the code at the staged tree. No member raised a BLOCK. Several member citations used line numbers from diff hunks, and the lead moved those to the real line, for example `media_asset.py:101` to `:184`, `pact.py:207` to `:363` and `snap_moment.py:386` to `:66`. The lead graded RT9 down from REQUEST_CHANGES to SUGGEST, for the reason given under F-m1. Two second-opinion claims failed their fact-check and are dismissed:

- Row 12 (RT12): `_verify_deadline`'s fallback when `ended_at` is None makes Approve and Dispute always in time and AutoApprove always too early. It is the reverse of what RT12 says. RT4 states it correctly.
- Row 17 (RT17): a negative `retry_limit` refuses every retry, because `retry_count` 0 is at least -1. It does not allow unbounded retries. RT6 already covers the round-trip part of the claim.

RT10 is dismissed because what it asks for already exists: DECISIONS item 13 and the module docstring state that the scheduler logs an early fire itself.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/snap_moment.py:205 | An early Trigger now returns illegal_transition, so the scheduler must log an early fire itself, as DECISIONS item 13 records
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/snap_moment.py:66 | SecretInstant equality and hash compare the real instant, so the docstring claim that reveal is the one way to read it overstates the guarantee
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/snap_moment.py:205 | Nothing enforces fire_at as a SecretInstant at runtime: a state rehydrated with a raw datetime fails with AttributeError in the Trigger rule, not a typed ValueError
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planned_session.py:350 | A submitted state without ended_at never reaches its verify deadline; unreachable through End, which always sets ended_at
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/pact.py:363 | Renew needs activated_at, so a projection that does not fold PactActivated into it refuses a legitimate renewal as never_activated
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/media_asset.py:184 | retry_limit is not validated, and MediaRetried carries no count, so a projection must count MediaRetried events to rebuild retry_count
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/snap_moment.py:207 | An early Trigger refusal matches a real illegal pair, so an early-firing scheduler bug shows only in the scheduler log, a contract on a later slice
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/domain/test_media_asset.py:146 | The retry-limit tests set retry_count by hand; no test runs a full fail, retry, fail cycle up to the limit
- RT15 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/domain/test_planned_session.py:349 | No test pins that the verify deadline after a re-proof runs from the second submission ended_at
- RT16 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_state_machine_tables.py:191 | The pinned Allow target check has no negative control of its own; control 1 removed a refusal, not a target
- RT9 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/snap_moment.py:119 | fire_at is now a SecretInstant; DECISIONS does not name who wraps moment_draw output, and no test covers that hand-off; graded down from REQUEST_CHANGES by the lead
- RT10 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/snap_moment.py:205 | Asks to document that the scheduler cannot tell early from illegal; DECISIONS item 13 and the module docstring already say the scheduler logs an early fire
- RT11 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/pact.py:363 | Renew relies on activated_at; the store must fold it from PactActivated, and DECISIONS gives no fold rule
- RT12 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/planned_session.py:350 | Claimed the ended_at fallback always refuses Approve; the code gives the reverse, Approve in time and AutoApprove too early, as RT4 says
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/snap_moment.py:77 | SecretInstant blocks copy, deepcopy and pickle, so any store or event serialiser must call reveal explicitly
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/media_asset.py:253 | media_asset decide gains a required keyword retry_limit; no caller exists outside the tests, and the future media job must pass it
- RT14 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/pact.py:87 | activated_at defaults to None; a persistence slice that rebuilds a pact without folding PactActivated refuses Renew
- RT17 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/media_asset.py:184 | Claimed a negative retry_limit allows unbounded retries; it refuses every retry, and the round-trip part is already RT6
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/snap_moment.py:205 | A successful Trigger still reveals that fire_at has passed, which is acceptable only while Trigger stays server-only under ADR-01
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/snap_moment.py:66 | necessity: SecretInstant is heavier than a repr-hidden field, but only the wrapper stops asdict, which the task asks for; kept as an option

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: listed for the record, not filed as findings. Anything below 50 is left out.

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- The Retry bound is a keyword parameter, `retry_limit` on `decide`, not a `Settings` key. `settings.py` is outside this slice's ownership. Rationale: research Assumptions, DECISIONS item 4. A settings slice adds `media_retry_max`.
- F-m11 is documented, not implemented as a second event. A second event would break the one-event rule (AC-X2). Rationale: research Alternative I, DECISIONS item 5.
- `test_every_pinned_transition_names_a_status` was added. Pact samples carry `activated_at` for every non-pending status. `SecretInstant` also redacts `str` and refuses `copy`. Rationale: changes log, Additional or Deviating Changes.

## Outstanding (not findings)

- Manual check: the table test computes no expectation from `RULES`. The lead read `test_pair` and `test_seeded_random_walk` (`test_state_machine_tables.py:179-237`), and both take their expectations from `PINNED` only. `machine.rules` appears only in the completeness, the pinned-match and the terminal tests.
- Manual check: only the slice's DECISIONS section and owned files changed. `git status --short` lists exactly the 15 owned files plus `.rpi-tracking/`. The DECISIONS hunk sits at lines 140-158, inside the W2 decisions section (heading at line 136).

## Validation Re-run (if performed)

- `uv run --directory services/api pytest tests/domain`: pass, 645 passed and 6 skipped.
- `node scripts/check.mjs` with the slice staged: pass, exit 0, "all 14 steps ok (--fast)".
- Research commit and HEAD are the same commit (3e5b96e), so the research citations cannot have drifted. The lead spot-checked `_reproof`, `_end` and `decide_by_table`'s Deny detail string (`state_machine.py:143`), which the early-Trigger refusal copies exactly.
- The two negative controls the task names were not re-run here. The changes log records both with sha256 before and after the restore (Steps 7.2 and 7.3).

## Follow-Up Work

### Deferred from scope (planned)

- A settings key `media_retry_max` and its value: source is DECISIONS item 4.
- `moment_draw.py` folds its own `_require_aware` into `zone_time`: source is DECISIONS item 15 and dom-moment-draw item 10.

### Discovered during review (new)

- Persistence slice: the fold rules for `activated_at` (from `PactActivated`) and `retry_count` (by counting `MediaRetried`), and wrapping `fire_at` in `SecretInstant` on rehydration. Reason: RT3, RT5, RT6, RT9, RT11 and RT14. Severity: minor.
- Scheduler slice: log an early Trigger itself, because the refusal reason no longer tells early from illegal. Reason: RT1 and RT7. Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
