<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: implement:dom-state-machines-r3 -->
# Changes: dom-state-machines-r3 (CoTraining W2, round 3 of the five pure state machines)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-state-machines-r3-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended, wf-wave)

## Summary

Round 3 closes the open findings of `.rpi-tracking/reviews/2026-12-21/dom-state-machines-review.md` on the five domain machines, following the plan (research Alternative A for F-M4). The partner's Approve and Dispute on a submitted session are refused `window_closed` at `ended_at + verify_timeout_hours`, the exact complement of AutoApprove's `too_early`, through one helper `_verify_deadline` (F-M4, AC-5.3). A failed media asset's Retry is bounded by a caller-supplied `retry_limit` and a `retry_count` on the state (`retry_limit_reached`). A pact that ended from `pending` cannot renew (`activated_at`, `never_activated`, F-m8); `PactActivated` is documented as the last signer's signature (F-m11). `fire_at` is a `SecretInstant` that `repr`, `asdict`, `copy` and `pickle` cannot expose, and an early Trigger is refused exactly like an illegal pair (F-m12, ADR-01). `pact_week.decide` lost its unused `settings` (F-m13). `state_machine.require_aware` is now `zone_time.require_aware`, re-exported. The exhaustive table test pins every Allow's target status and every Deny's reason by hand and reads no expectation from `RULES` (F-m9, F-m10). The three round-1 majors and the already-fixed minors (Rescue reasons, naive state, Resume with no `paused_until`) are unchanged with their tests, per David's option-1 answer.

## Changes

### Added

- none (no new file)

### Modified

- `services/api/cotraining/domain/state_machine.py` — `RefusalReason.RETRY_LIMIT_REACHED`, `NEVER_ACTIVATED`; local `require_aware` replaced by `from cotraining.domain.zone_time import require_aware as require_aware`
- `services/api/cotraining/domain/planned_session.py` — `_verify_deadline`; `window_closed` guard in `_approve` and `_dispute` (after the verifier check); `_auto_approve` uses the helper; module docstring
- `services/api/cotraining/domain/media_asset.py` — `retry_count` on the state; private `_Context(settings, retry_limit)`; `decide(..., *, retry_limit)`; `_retry` guard; module docstring
- `services/api/cotraining/domain/pact.py` — `activated_at` on the state, set by the activating Sign; `_renew` refuses `never_activated`; module and `PactActivated` docstrings (F-m11)
- `services/api/cotraining/domain/snap_moment.py` — `SecretInstant` (redacted repr/str, `copy`/`deepcopy`/`pickle` raise `TypeError`, value equality, aware-only); `fire_at: SecretInstant`; early Trigger refused `illegal_transition` with the declared-Deny detail; docstrings
- `services/api/cotraining/domain/pact_week.py` — `decide(state, command)`; apply functions take `_context: object`; `Settings` import removed
- `services/api/tests/domain/machine_samples.py` — `RETRY_LIMIT`, `retry_count=0`, `activated_at` on non-pending pact samples, `SecretInstant` for `fire_at`, new `decide` shapes
- `services/api/tests/domain/test_state_machine_tables.py` — `PINNED` Allow cells as `A:<status>`; `_pinned`, `_kind`, `_expected_reason`; new `test_every_pinned_transition_names_a_status`; `test_pair` and `test_seeded_random_walk` take expectations from `PINNED` only
- `services/api/tests/domain/test_planned_session.py` — nine verify-deadline tests (both sides for Approve, Dispute and AutoApprove, both orders, owner after the deadline)
- `services/api/tests/domain/test_media_asset.py` — `RETRY_LIMIT`; every `decide` call passes `retry_limit`; five retry-bound tests
- `services/api/tests/domain/test_pact.py` — `active()` carries `activated_at`; tests for the last signature, never-activated Renew, activated-then-ended Renew
- `services/api/tests/domain/test_snap_moment.py` — `SecretInstant` in the sample; early Trigger expects `illegal_transition`; tests for redacted text, `asdict`, `pickle`, `copy`, naive refusal, value equality, `replace`
- `services/api/tests/domain/test_pact_week.py` — `decide(state, command)`, `Settings` import removed
- `services/api/tests/domain/test_state_machine.py` — asserts `require_aware is zone_time.require_aware`
- `docs/DECISIONS.md` — only `## W2 decisions (slice dom-state-machines, 2026-12-21)`: items 4, 5, 10, 11, 13 amended; items 14, 15, 16 added

### Removed

- `require_aware`'s own body in `state_machine.py` — replaced by the re-export of `zone_time.require_aware` (same signature and message)

## Validation

### Phase 0: Setup

- `uv sync --project services/api` — pass; `npm ci` — pass (left `package-lock.json` unchanged)
- Baseline `uv run --directory services/api pytest tests/domain` — 615 passed, 6 skipped (before any edit)

### Phases 1-6

- `uv run --directory services/api pytest -q tests/domain/test_state_machine.py` — 10 passed
- `uv run --directory services/api pytest -q tests/domain/test_planned_session.py` — 112 passed
- `uv run --directory services/api pytest -q tests/domain/test_media_asset.py` — 35 passed
- `uv run --directory services/api pytest -q tests/domain/test_snap_moment.py` — 34 passed
- `uv run --directory services/api pytest -q tests/domain/test_pact.py` — 61 passed
- `uv run --directory services/api pytest -q tests/domain/test_pact_week.py` — 12 passed
- `uv run --directory services/api pytest -q tests/domain/test_state_machine_tables.py` — 282 passed
- `uv run --directory services/api mypy` — pass (48 source files); `ruff check` — pass; `ruff format --check` — pass; `python -m tools.scan` — clean
- `git diff --stat -- docs/DECISIONS.md` — 8 insertions, 5 deletions, all hunks at lines 143-155, inside this slice's section

### Phase 7: Project-wide validation (slice staged with `git add services/api docs/DECISIONS.md`; nothing committed)

- `node scripts/check.mjs` — pass, exit 0, "all 14 steps ok (--fast)"; pytest 771 passed, 6 skipped; mobile 170 passed
- Negative control 1 (declared refusal): `pact.py` sha256 `1fb82777…b984`; deleted `(_S.PENDING, _K.REQUEST_PAUSE): _ILLEGAL`; sha changed to `65d9d70b…2df`; `test_state_machine_tables.py` failed `test_table_is_complete[pact]`, `test_rules_match_the_pinned_table[pact]`, `test_pair[pact-pending-request_pause]` and the pact walks; restored with `git checkout --` from the index, sha back to `1fb82777…b984`, 282 passed
- Negative control 2 (late Dispute): `planned_session.py` sha256 `bf20d38f…1fb0`; removed the `window_closed` guard from `_dispute`; sha changed to `8a6c3392…bfb4`; `test_planned_session.py` failed `test_dispute_at_the_verify_deadline_is_refused`, `test_late_dispute_then_auto_approve_verifies`, `test_both_orders_at_the_verify_deadline_agree` (3 failed, 109 passed); restored, sha back to `bf20d38f…1fb0`, 112 passed
- `node scripts/check.mjs` after both restores — pass, exit 0, all 14 steps ok; pytest 771 passed, 6 skipped

Shape changes for later callers (no caller outside `tests/domain` today): `media_asset.decide(state, command, settings, *, retry_limit)`; `pact_week.decide(state, command)`; `SnapMomentState.fire_at` is a `SecretInstant` (read with `reveal()`); `PactState.activated_at`; `MediaAssetState.retry_count`.

### Manual verification (pending human)

- `test_state_machine_tables.py` computes no expected value from a module's `RULES` — How to verify: read `test_pair` and `test_seeded_random_walk`; `machine.rules` appears only in `test_table_is_complete`, `test_rules_match_the_pinned_table` (as the actual side) and `test_terminal_statuses_refuse_everything` — Status: **pending human verification**
- Only this slice's DECISIONS section changed and no file outside ownership changed — How to verify: `git -C C:/dev/af-wt/dom-state-machines-r3 status --short` lists the 15 files above plus `.rpi-tracking/` — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | toolchain installed; baseline 615 passed, 6 skipped |
| Step 1.1 | `[x]` | `state_machine.py` two reasons |
| Step 1.2 | `[x]` | re-export; `test_state_machine.py` identity assertion |
| Step 2.1 | `[x]` | `_verify_deadline`; `_auto_approve` uses it |
| Step 2.2 | `[x]` | `_approve` guard |
| Step 2.3 | `[x]` | `_dispute` guard after the verifier check, before the reason check |
| Step 2.4 | `[x]` | nine tests (a-h plus Approve one second before) |
| Step 3.1 | `[x]` | `media_asset.py` `retry_count`, `_Context`, `retry_limit` |
| Step 3.2 | `[x]` | `_retry` guard; docstring |
| Step 3.3 | `[x]` | `test_media_asset.py` |
| Step 4.1 | `[x]` | `SecretInstant` |
| Step 4.2 | `[x]` | early Trigger `illegal_transition` |
| Step 4.3 | `[x]` | `test_snap_moment.py` |
| Step 4.4 | `[x]` | `pact.py` `activated_at`, `never_activated` |
| Step 4.5 | `[x]` | `pact.py` docstrings (F-m11) |
| Step 4.6 | `[x]` | `test_pact.py` |
| Step 4.7 | `[x]` | `pact_week.py`, `test_pact_week.py` |
| Step 5.1 | `[x]` | `machine_samples.py` |
| Step 5.2 | `[x]` | `PINNED` targets; comment |
| Step 5.3 | `[x]` | `test_pair` from `PINNED` |
| Step 5.4 | `[x]` | walk from `PINNED` |
| Step 6.1 | `[x]` | `docs/DECISIONS.md` items 4, 5, 10, 11, 13 amended; 14-16 added |
| Step 7.1 | `[x]` | `node scripts/check.mjs` exit 0 with the slice staged |
| Step 7.2 | `[x]` | negative control 1 failed as expected; restored byte-identically |
| Step 7.3 | `[x]` | negative control 2 failed as expected; restored byte-identically |
| Step 7.4 | `[x]` | re-run exit 0; shapes named above |
| Step 7.5 | `[x]` | ruff S105 on a constant named `_SECRET` (a message, not a secret): renamed `_NOT_SERIALISABLE`; one E501 docstring line rewrapped |
| Step 7.6 | `[x]` | nothing beyond minor |
| Step 5.5 (added) | `[x]` | `test_every_pinned_transition_names_a_status`; see Additional or Deviating Changes |

## Additional or Deviating Changes

- `test_every_pinned_transition_names_a_status` added to `test_state_machine_tables.py`
  - Reason: guards the pinned table itself, so a bare `"A"` or a misspelt target cannot slip in
  - Trace: Step 5.2
- `test_pair`'s Deny branch also asserts the `Refused` has no `events` attribute, and Step 2.4 has one extra test (Approve one second before the deadline) beside (a)-(h)
  - Reason: the plan's (a) named Approve before the deadline; written as its own test
  - Trace: Steps 2.4, 5.3
- Pact samples carry `activated_at` for every non-pending status (active, paused, completed, ended), not only completed and ended; `active()` in `test_pact.py` carries it too
  - Reason: an active pact always has an activation instant; keeps samples consistent with what `_sign` produces
  - Trace: Steps 4.6, 5.1
- `SecretInstant` also redacts `str` (and so f-strings) and refuses `copy.copy`
  - Reason: Step 4.1 lists `__copy__`; `str` redaction is in its success criterion
  - Trace: Step 4.1
- Negative control restores used `git checkout --` from the index (the slice was staged), confirmed by sha256
  - Trace: Steps 7.2, 7.3
- Research: the plan carried the research's decisions; I read the plan in full and relied on it for the research's conclusions rather than re-reading the research in full (rpi-implement: "Trust the plan")

## Blockers

None.

## Release Summary

15 files modified in `C:/dev/cotraining` (worktree `C:/dev/af-wt/dom-state-machines-r3`, branch `run/dom-state-machines-r3`): six domain modules, eight test files and the slice's DECISIONS section, all staged and none committed. Pure domain only: no I/O, no settings key, no dependency, no schema or migration, no cloud. Callers that arrive later must pass `retry_limit` to `media_asset.decide` (a settings slice adds `media_retry_max`), call `pact_week.decide(state, command)`, wrap `fire_at` in `SecretInstant` and persist it through `reveal()`, and log an early Trigger themselves, because the refusal no longer says `too_early`.
