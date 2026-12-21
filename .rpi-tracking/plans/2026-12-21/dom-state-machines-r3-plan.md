<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: plan:dom-state-machines-r3 -->
# Implementation Plan: dom-state-machines-r3 (CoTraining W2, round 3 of the five pure state machines)

**Research:** `.rpi-tracking/research/2026-12-21/dom-state-machines-r3-research.md`
**Date:** 2026-12-21
**Task kind:** change - round 3 closes the open review findings of a slice whose code exists (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "a machine's own table or timer race passing its own tests" goes down because the table test pins target statuses and refusal reasons written by hand, independent of `RULES`, and the verify deadline is partitioned by exact-complement boundary tests

All paths below are relative to the worktree `C:/dev/af-wt/dom-state-machines-r3` (repository `cotraining`), under `services/api/` unless they start with `docs/` or `.rpi-tracking/`. Start gates: research `### Start Gates` records Already shipped NO, Premise CONFIRMED, task kind change; none blocks. The round-2 start gate was answered by David's session (option 1), so the three round-1 majors stay as they are, with their tests.

## Overview

Close the review's open findings on the five domain state machines: bound Approve and Dispute by the verify timeout (F-M4), bound Retry on a failed media asset, refuse Renew on a never-activated pact, harden the exhaustive table test, keep `fire_at` out of generic serialisation, drop the unused `Settings` from `pact_week`, and reuse `zone_time.require_aware`.

## Objectives

### User Requirements

- F-M4 (major, RT25): Approve and Dispute on a submitted session are refused `window_closed` at `cmd.at >= ended_at + verify_timeout_hours`, so a late Dispute cannot race AutoApprove (AC-5.3); boundary tests on both sides, and both command orders agree. — Source: task, review F-M4
- The Retry bound on a failed media asset, as a settings parameter, if round 1 did not already bound it (it did not: research §Evidence Open "Retry"). — Source: task
- F-m8 (RT28): Renew refused on a pact that ended from `pending` before every member signed. — Source: task, review F-m8
- F-m9, F-m10 (RT33, RT34): the table test pins each Allow's target status and checks each Deny's declared reason, with expected values independent of the module's `RULES`. — Source: task, review F-m9, F-m10
- F-m11 (RT38): the last signer emits `PactSigned` too, or this is documented for projections. — Source: task, review F-m11
- F-m12 (RT41): `fire_at` excluded from generic serialisation of the state, and the `too_early` refusal revealing nothing about it (ADR-01). — Source: task, review F-m12
- F-m13 (RT43): the unused `Settings` parameter in `pact_week` removed. — Source: task, review F-m13
- Other minors still open per research: Rescue's accepted reasons, naive datetimes on state, Resume with no member when `paused_until` is None. Research §Evidence "Already fixed": all three are done; keep them and their tests. Where `zone_time.require_aware` fits the naive-datetime guard, use it. — Source: task, research §Evidence
- Record decisions under the existing `W2 decisions (slice dom-state-machines, 2026-12-21)` heading (`docs/DECISIONS.md:136`). — Source: task
- Verification: `node scripts/check.mjs` exits 0 with this slice's files staged; the exhaustive table test passes with independent expectations; negative controls (remove one declared refusal; make a late Dispute legal again) each make a test fail; both restored. — Source: task

### Derived Objectives

- Keep the three round-1 fixes (Start and re-proof day-end bound, Renew once and by a member, failed to expired) and their tests byte-for-byte in behaviour. — Derived from: David's gate answer (option 1), research §Evidence "Already fixed"
- The retry bound is a keyword parameter on `media_asset.decide` with a state counter (the `reproof_limit` pattern), because `settings.py` has no media-retry key and is out of ownership. — Derived from: research §Selected Approach, Alternative C/D
- F-m11 is documented, not a second event: a second event breaks AC-X2 and `test_pair`'s one-event invariant. — Derived from: research Alternative I
- `require_aware` stays importable from `cotraining.domain.state_machine` as an explicit re-export, because mypy runs `strict = true` (`pyproject.toml:38`, so `no_implicit_reexport`) and `tests/domain/test_state_machine.py:23` imports it from there. — Derived from: research §Selected Approach "naive-state guard", planner check of `pyproject.toml`

## Root Cause and Fix

N/A - change: round-3 rework of review findings on new code; no production defect with a root cause.

## Context

### Files this plan touches

- `services/api/cotraining/domain/state_machine.py` — modify: two new `RefusalReason` members; local `require_aware` replaced by an explicit re-export of `zone_time.require_aware`
- `services/api/cotraining/domain/planned_session.py` — modify: `_verify_deadline`, guards in `_approve`, `_dispute`, `_auto_approve`
- `services/api/cotraining/domain/media_asset.py` — modify: `retry_count`, `_Context`, `retry_limit` keyword, `_retry` guard, docstring
- `services/api/cotraining/domain/pact.py` — modify: `activated_at`, `_sign` sets it, `_renew` guard, docstring note on `PactActivated`
- `services/api/cotraining/domain/snap_moment.py` — modify: `SecretInstant`, `fire_at` type, `_trigger` refusal, docstrings
- `services/api/cotraining/domain/pact_week.py` — modify: drop `settings` from `decide` and the apply functions' use of it
- `services/api/tests/domain/machine_samples.py` — modify: samples for `retry_count`/`retry_limit`, `activated_at`, `SecretInstant`, `pact_week.decide` shape
- `services/api/tests/domain/test_state_machine_tables.py` — modify: `PINNED` Allow targets, `test_pair` and walk expectations from `PINNED`
- `services/api/tests/domain/test_planned_session.py` — modify: verify-deadline boundary and order tests
- `services/api/tests/domain/test_media_asset.py` — modify: retry-bound tests, `decide` calls gain `retry_limit`
- `services/api/tests/domain/test_pact.py` — modify: never-activated Renew test, `activated_at` set by the last signer
- `services/api/tests/domain/test_snap_moment.py` — modify: `SecretInstant` tests, Trigger refusal tests
- `services/api/tests/domain/test_pact_week.py` — modify: `decide` calls without `settings`
- `services/api/tests/domain/test_state_machine.py` — modify only if needed: `require_aware` import keeps working; add one assertion that it is `zone_time.require_aware`
- `docs/DECISIONS.md` — modify: only the `W2 decisions (slice dom-state-machines, 2026-12-21)` section
- `services/api/cotraining/domain/zone_time.py` — read-only reference (`require_aware`, lines 28-31)
- `services/api/cotraining/domain/moment_draw.py` — read-only reference: confirmed by `grep` that it neither constructs `SnapMomentState` nor reads `.fire_at` (only a docstring mention, line 3)
- `services/api/cotraining/settings.py` — read-only reference (`verify_timeout_hours`, line 58)
- `services/api/tools/scan_allowlist.py` — read-only reference (literal scan allows 0, 1, -1)

No snapshot, golden directory, generated fixture or lockfile is rewritten by this plan's verification.

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` (cotraining repo) — pure domain: no I/O, clock or random; numbers from `Settings` or a keyword parameter, never a literal in `cotraining/` (literal scan, AC-X1); `node scripts/check.mjs` is the slice's verification.
- `docs/DECISIONS.md` — decisions go under this slice's existing heading only.
- Conventions (research §Conventions Observed): keyword parameter plus private `_Context` (`planned_session.py:501-514`); a refusal is a returned `Refused` with a `RefusalReason`; `window_closed` at `>= deadline` and `too_early` at `< deadline` are exact complements; caller-supplied facts live on the state; samples synthetic only.
- Bounds (D6): pure and synthetic only; no secrets; no cloud; no git remote. Never commit; staging for the secret scan only.

### External dependencies

- None new. Toolchain from `CLAUDE.md`: Python 3.12 via `uv`, Node 22.13+ with npm. The worktree is fresh: `uv sync --project services/api` and `npm ci` before checks.

## Adjacent Code

- `planned_session.py:290-317` (`_start`, `_reproof`) — the round-1 day-end bound; same deadline pattern, does not change.
- `planned_session.py:386-414` (`_expire_dispute`, `_mark_missed`, `_rescue`) — other timer commands of the same machine; already exact complements, do not change.
- `snap_moment.py:165-195` (`_capture`, `_capture_failed`, `_mark_not_reached`) — research's timer-pair sweep found no race needing a change; unchanged.
- `pact.py:287-334` (pause, resume, complete) — pause past `ends_at` is Potential Next Research, not this round; unchanged.
- `moment_draw.py` — draws `fire_at` instants as plain `datetime`; out of ownership, unchanged. Its local `_require_aware` stays (dom-moment-draw DECISIONS item 10 assigns the fold to a follow-up slice).
- `state_machine.py:104-111` (`_require_aware_state`) — checks only `datetime` fields; a `SecretInstant` is not a `datetime`, so its own constructor must refuse a naive value (Step 4.1).

## Simplest Version Considered

The smallest change: one `window_closed` guard in `_approve` and `_dispute`, docstring lines for F-m11 and F-m12, and leaving the table test, Retry and `pact_week` as they are. That would close F-M4 only; the task lists each minor and the Retry bound as required, asks that `fire_at` be excluded from generic serialisation (a docstring does not exclude it), and asks for independent table expectations. This plan adds one guard or field per finding, each copying a pattern already in the tree, and adds no new abstraction beyond `SecretInstant` and the shared `_verify_deadline` helper (so the three verify-timeout commands cannot drift apart).

## Implementation Checklist

### [ ] Phase 0: Setup

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain in the fresh worktree: `uv sync --project services/api` and `npm ci` at the repo root
  - Why: task ("The worktree is fresh"), `CLAUDE.md` Commands
  - Success: both exit 0
  - Validation: `uv run --directory services/api pytest -q tests/domain` passes (baseline before any edit; record the count)

### [ ] Phase 1: Core (`state_machine.py`)

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `RETRY_LIMIT_REACHED = "retry_limit_reached"` and `NEVER_ACTIVATED = "never_activated"` to `RefusalReason` at `cotraining/domain/state_machine.py:22-40` (after `ALREADY_RENEWED`)
  - Why: research §Selected Approach (Retry, F-m8); convention "a new reason is an enum member"
  - Success: both members exist; mypy passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.2: Replace the local `require_aware` at `state_machine.py:98-101` with `from cotraining.domain.zone_time import require_aware as require_aware` (explicit re-export: mypy strict) in the import block; `_require_aware_state` and `decide_by_table` keep calling it
  - Why: task ("Where zone_time.require_aware on main fits ... use it"); research Alternative J (same signature and message, no import cycle)
  - Success: `tests/domain/test_state_machine.py::test_require_aware` passes unchanged; add `assert state_machine.require_aware is zone_time.require_aware` to that test
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_state_machine.py` and `uv run --directory services/api mypy`

### [ ] Phase 2: F-M4 verify deadline (`planned_session.py`)

<!-- parallelizable: false -->

- [ ] Step 2.1: Add private `_verify_deadline(state, at, settings) -> datetime` returning `(state.ended_at if state.ended_at is not None else at) + timedelta(hours=settings.verify_timeout_hours)` near `_verifier_refusal` (`planned_session.py:336`); make `_auto_approve` (`:354-364`) refuse `too_early` at `cmd.at < _verify_deadline(...)` (behaviour unchanged)
  - Why: research §Selected Approach F-M4, Alternative A
  - Success: existing AutoApprove tests pass unchanged
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_planned_session.py`
- [ ] Step 2.2: In `_approve` (`:343-351`) refuse `RefusalReason.WINDOW_CLOSED` ("the verify timeout has run out") at `cmd.at >= _verify_deadline(...)`, after the `_verifier_refusal` check
  - Why: task F-M4; AC-5.3
  - Success: a partner's Approve at the deadline is `Refused(window_closed)` with the state unchanged and no event
  - Validation: Step 2.4 tests
- [ ] Step 2.3: In `_dispute` (`:367-383`) add the same `window_closed` guard after the `_verifier_refusal` check and before the reason check, so a late non-partner still gets its own reason
  - Why: task F-M4; research §Selected Approach
  - Success: a partner's Dispute at the deadline is `Refused(window_closed)`, state unchanged
  - Validation: Step 2.4 tests
- [ ] Step 2.4: Add tests to `tests/domain/test_planned_session.py`, expected instants written as `ENDED + timedelta(hours=SETTINGS.verify_timeout_hours)` from the test's own constants: (a) Approve one second before the deadline verifies with `by=partner`; (b) Approve at the deadline refused `window_closed`; (c) Dispute one second before the deadline disputes; (d) Dispute at the deadline refused `window_closed`, `result.state is state`; (e) AutoApprove one second before refused `too_early`, at the deadline verifies `by=None`; (f) order Dispute-then-AutoApprove at the deadline: Dispute refused, AutoApprove verifies; (g) order AutoApprove-then-Dispute at the deadline: AutoApprove verifies, Dispute on `verified` refused `terminal_state`; both orders end `verified` with `by=None`; (h) a late Dispute by the owner still refused `owner_cannot_verify`
  - Why: task ("boundary tests on both sides, and both command orders agree")
  - Success: all pass; the round-1 tests (`test_a_late_start_cannot_beat_mark_missed` at `:331`, Rescue at `:339`) still pass
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_planned_session.py`

### [ ] Phase 3: Retry bound (`media_asset.py`)

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `retry_count: int = 0` to `MediaAssetState` (`media_asset.py:62-66`); add a private frozen `_Context(settings: Settings, retry_limit: int)`; change `decide` (`:235-237`) to `decide(state, command, settings, *, retry_limit: int)` passing `_Context`; change every apply function's third parameter to `ctx: _Context` and read `ctx.settings` where settings were used; the `MediaRule` type alias uses `_Context`
  - Why: research §Selected Approach Retry, Alternative C; pattern `planned_session.py:501-514`
  - Success: mypy passes; no literal added in `cotraining/` (the limit is a parameter)
  - Validation: `uv run --directory services/api mypy` and `uv run --directory services/api python -m tools.scan`
- [ ] Step 3.2: In `_retry` (`:173-178`) refuse `RefusalReason.RETRY_LIMIT_REACHED` ("no retry is left") at `state.retry_count >= ctx.retry_limit`, else transition with `retry_count=state.retry_count + 1`; update the module docstring (`:6-8`) to say the machine bounds Retry by the caller's `retry_limit` and `failed + Expire` stays legal at the limit
  - Why: task (Retry bound); AC-4.3 (a failed job ends in a visible state)
  - Success: Retry at the limit refused, state unchanged
  - Validation: Step 3.3 tests
- [ ] Step 3.3: In `tests/domain/test_media_asset.py` pass `retry_limit=` to every `decide` call (a test-local constant, e.g. `RETRY_LIMIT = 2`); add tests: limit 0 refuses the first Retry; below the limit retries and increments `retry_count`; at the limit refused `retry_limit_reached` with `result.state is state`; `failed + Expire` at the limit and past retention still expires
  - Why: research §Selected Approach Retry (test list)
  - Success: all pass
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_media_asset.py`

### [ ] Phase 4: Pact, snap moment, pact week

<!-- parallelizable: false -->

- [ ] Step 4.1: In `cotraining/domain/snap_moment.py` add `SecretInstant`: a small final class with a slot holding an aware `datetime` (constructor calls `require_aware(value, "fire_at")`, so a naive value raises `ValueError`), `reveal() -> datetime`, `__repr__`/`__str__` returning a redacted text with no digits of the instant, value `__eq__` and `__hash__`, and `__deepcopy__`, `__copy__` and `__reduce__` raising `TypeError("fire_at is secret (ADR-01)")`; change `SnapMomentState.fire_at` (`:71`) to `SecretInstant` (keep `field(repr=False)`)
  - Why: task F-m12; research §Selected Approach, Alternative F; ADR-01 (`design/TECH-SPEC.md:66-68`)
  - Success: `dataclasses.asdict(state)` and `pickle.dumps(state)` raise `TypeError`; `dataclasses.replace(state, status=...)` still works; `repr(state)` and `str(state.fire_at)` hold no part of the instant
  - Validation: Step 4.3 tests
- [ ] Step 4.2: In `_trigger` (`snap_moment.py:154-162`) compare `cmd.at < state.fire_at.reveal()` and return `Refused(state, RefusalReason.ILLEGAL_TRANSITION, f"{state.status} does not accept {cmd.kind}")`, the same detail the core gives a declared Deny (`state_machine.py:145`); update the `Trigger` docstring (`:76-79`) and module docstring (`:7-9`) to say the refusal is indistinguishable from an illegal pair and `fire_at` is a `SecretInstant`
  - Why: task F-m12 ("too_early refusal revealing nothing"); research Alternative G
  - Success: a Trigger before `fire_at` is refused `illegal_transition` with the detail `"scheduled does not accept trigger"`, the core's Deny format
  - Validation: Step 4.3 tests
- [ ] Step 4.3: In `tests/domain/test_snap_moment.py` wrap `FIRE_AT` in `SecretInstant` where states are built (`:43`); change `test_trigger_before_fire_at_is_refused` (`:109`) to expect `illegal_transition` with detail `"scheduled does not accept trigger"` written literally; add tests: `asdict` raises `TypeError`; `pickle.dumps` raises `TypeError`; `repr(state)` and `str(state.fire_at)` contain neither `"fire_at"`'s ISO text nor its year; naive datetime refused by `SecretInstant`; equal instants compare equal; `replace` keeps `fire_at`
  - Why: task F-m12
  - Success: all pass; `test_fire_at_stays_out_of_repr` (`:121`) still passes
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_snap_moment.py`
- [ ] Step 4.4: In `cotraining/domain/pact.py` add `activated_at: datetime | None = None` to `PactState` (`:68-80`, after `renewed_at`); `_sign` (`:250`) sets `activated_at=cmd.at` on the activating signature; `_renew` (`:347-356`) refuses `RefusalReason.NEVER_ACTIVATED` ("the pact never became active") when `activated_at is None`, after the member check and before the `already_renewed` check
  - Why: task F-m8; research Alternative E
  - Success: a pact ended from `pending` through `Leave` refuses Renew `never_activated`; an activated, completed pact still renews once
  - Validation: Step 4.6 tests
- [ ] Step 4.5: In the `pact.py` module docstring and the `PactActivated` class docstring, state that `PactActivated` is the last signer's signature: it carries that member's `member_id` and `weekly_target`, so a projection folds `PactSigned` and `PactActivated` alike (no second event, AC-X2)
  - Why: task F-m11 ("or this is documented for projections"); research Alternative I
  - Success: docstrings say it; `test_pair` still sees one event
  - Validation: `uv run --directory services/api ruff check`
- [ ] Step 4.6: In `tests/domain/test_pact.py` add: the last signer's transition sets `activated_at == cmd.at` and the event carries its `member_id` and `weekly_target`; `pending` + one Sign + `Leave` gives `ended` with `activated_at is None`, then `Renew` by a member refused `never_activated`, `result.state is state`; existing Renew tests (`:168,177,189`) build states with `activated_at` set and still pass
  - Why: task F-m8, F-m11
  - Success: all pass
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_pact.py`
- [ ] Step 4.7: In `cotraining/domain/pact_week.py` change `decide` (`:154-158`) to `decide(state, command)` passing `None` as the context; `_lock` and `_close` (`:109,119`) take `_context: object` as the third parameter; the rule type alias uses `object`; remove the `Settings` import if now unused; docstring drops the "settings is unused" sentence
  - Why: task F-m13; research Alternative H
  - Success: mypy and ruff pass; `test_pact_week.py` calls `decide(state, command)`
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_pact_week.py` and `uv run --directory services/api mypy`

### [ ] Phase 5: Samples and the exhaustive table test

<!-- parallelizable: false -->

- [ ] Step 5.1: In `tests/domain/machine_samples.py`: `pact_week` lambda (`:132`) calls `pact_week.decide(s, c)`; `_media_state` (`:256`) sets `retry_count=0` and the media lambda (`:290`) passes `retry_limit=RETRY_LIMIT` (a sample constant, e.g. 2); snap samples (`:208-234`) build `fire_at=SecretInstant(fire_at)` and read `state.fire_at.reveal()` where a datetime is needed (`:228,230,232,234`); pact samples for `completed` and `ended` carry `activated_at` (synthetic instant)
  - Why: research §Selected Approach (samples stay legal)
  - Success: every sample state constructs; `test_table_is_complete` passes
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_state_machine_tables.py -k complete`
- [ ] Step 5.2: In `tests/domain/test_state_machine_tables.py` `PINNED` (`:42-126`) write every Allow cell as `"A:<target status>"`, the status the sample command must reach from the sample state, written by hand from SPEC 6A and DECISIONS (for example pact `completed`/`ended` + `renew` stays `A:completed`/`A:ended`; planned session `submitted` + `approve` is `A:verified`); update the comment above `PINNED` (`:37-40`) to say so; `test_rules_match_the_pinned_table` compares only the cell's kind (`"A"` prefix) against `_cell`
  - Why: task F-m9 ("pins each Allow's target status ... independent of RULES")
  - Success: no expected value in the file is computed from `machine.rules`
  - Validation: `uv run --directory services/api pytest -q tests/domain/test_state_machine_tables.py`
- [ ] Step 5.3: Rewrite `test_pair` (`:142-155`) to take its expectation from `PINNED`: a Deny cell expects `Refused` with `result.reason.value` equal to the cell's reason (via `_CELL`), `result.state is state`, no event; an Allow cell expects `Transitioned` with `result.state.status.value` equal to the pinned target, one event at `command.at`, aware. It no longer reads `machine.rules`
  - Why: task F-m9, F-m10
  - Success: 160 pair cases pass
  - Validation: same command as Step 5.2
- [ ] Step 5.4: In `test_seeded_random_walk` (`:171-195`) look the pair up in `PINNED` instead of `machine.rules`: a Deny cell asserts `Refused` with the pinned reason and `result.state is state`; an Allow cell may refuse on a guard (state unchanged) or transition with one event
  - Why: task F-m10
  - Success: 100 walk cases pass
  - Validation: same command as Step 5.2

### [ ] Phase 6: Decisions

<!-- parallelizable: false -->

- [ ] Step 6.1: In `docs/DECISIONS.md`, inside `## W2 decisions (slice dom-state-machines, 2026-12-21)` only (`:136-152`): amend item 4 (Retry bounded by `decide(..., *, retry_limit)` and `retry_count` on the state, `retry_limit_reached`; a settings slice adds `media_retry_max`, David or that slice picks the number; `failed + Expire` legal at the limit); item 5 (Renew refused `never_activated` when `activated_at` is None; `PactActivated` is the last signer's signature, projections fold it with `PactSigned`); item 10 (verify deadline: Approve and Dispute refused `window_closed` at `ended_at + verify_timeout_hours`, AutoApprove `too_early` before it, so the two orders agree, AC-5.3; Q9 stays the verdict policy's); items 11 and 13 (`fire_at` is a `SecretInstant`: no repr, no `asdict`, no pickle; Trigger before `fire_at` refused `illegal_transition` with a Deny's detail, so the refusal reveals nothing; the scheduler's log must name an early fire); add item 14 (`pact_week.decide(state, command)` takes no settings: a shape change for `dom-week-close-streak-verdict`); item 15 (`state_machine.require_aware` is `zone_time.require_aware`, re-exported); item 16 (the table test pins Allow targets and Deny reasons by hand and no longer reads `RULES` for expectations, review F-m9, F-m10)
  - Why: task ("Record decisions under the existing heading")
  - Success: no other section of `DECISIONS.md` changes
  - Validation: `git -C C:/dev/af-wt/dom-state-machines-r3 diff --stat -- docs/DECISIONS.md` and a diff read confirming only lines inside this section changed

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation with this slice's files staged (`git -C C:/dev/af-wt/dom-state-machines-r3 add services/api docs/DECISIONS.md`; never commit)
  - Commands: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest`, `uv run --directory services/api python -m tools.scan`, then `node scripts/check.mjs` (exit 0)
- [ ] Step 7.2: Negative control 1 (declared refusal): record `sha256sum` of `cotraining/domain/pact.py`; delete the `(PENDING, REQUEST_PAUSE)` Deny entry from `pact.RULES`; confirm the sha changed (the patch applied); run `uv run --directory services/api pytest -q tests/domain/test_state_machine_tables.py` and record that `test_table_is_complete[pact]`, `test_rules_match_the_pinned_table[pact]` and `test_pair[pact-pending-request_pause]` fail; restore the entry and confirm the sha equals the recorded one
  - Why: task negative control "remove one declared refusal and show the table test fails"
- [ ] Step 7.3: Negative control 2 (late Dispute): record `sha256sum` of `cotraining/domain/planned_session.py`; remove the `window_closed` guard from `_dispute`; confirm the sha changed; run `uv run --directory services/api pytest -q tests/domain/test_planned_session.py` and record that the late-Dispute tests (Step 2.4 d, f) fail; restore and confirm the sha
  - Why: task negative control "make a late Dispute legal again and show a test fails"
- [ ] Step 7.4: Re-run `node scripts/check.mjs` after both restores; record exit 0 and the pytest count in the changes log, with the shape change of `media_asset.decide` and `pact_week.decide` named for later callers
- [ ] Step 7.5: Fix minor issues inline (lint, format, obvious type errors)
- [ ] Step 7.6: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full repo check passes with the slice staged — Command: `node scripts/check.mjs` (exit 0) — Traces to: task Verification
- The exhaustive table test passes with expectations from `PINNED` only — Command: `uv run --directory services/api pytest -q tests/domain/test_state_machine_tables.py` — Traces to: F-m9, F-m10
- Verify-deadline boundaries and both orders — Command: `uv run --directory services/api pytest -q tests/domain/test_planned_session.py` — Traces to: F-M4
- Retry bound, never-activated Renew, `SecretInstant`, `pact_week.decide` shape — Command: `uv run --directory services/api pytest -q tests/domain` — Traces to: Retry, F-m8, F-m12, F-m13
- No literal or clock/random added in `cotraining/` — Command: `uv run --directory services/api python -m tools.scan` — Traces to: services/api/AGENTS.md literal scan
- Negative controls fail as expected and restore byte-identically — Command: Steps 7.2 and 7.3 (sha256 before, after edit, after restore) — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- `test_state_machine_tables.py` computes no expected value from a module's `RULES` — How to verify: read `test_pair` and the walk; `machine.rules` appears only in `test_table_is_complete`, `test_rules_match_the_pinned_table` (as the actual side) and `test_terminal_statuses_refuse_everything` — Traces to: F-m9
- Only this slice's DECISIONS section changed and no file outside ownership changed — How to verify: `git -C C:/dev/af-wt/dom-state-machines-r3 status --short` lists only the files in "Files this plan touches" plus `.rpi-tracking/` — Traces to: task File ownership

## Testing

Characterisation first: Step 0.1 records the baseline `tests/domain` pass count before any edit; the round-1 tests for the Start/re-proof day-end bound, Renew once and by a member, failed to expired, Rescue's reasons, naive state, and Resume with no `paused_until` stay unchanged and must keep passing. New unit tests per finding (Steps 2.4, 3.3, 4.3, 4.6); the exhaustive table test and seeded walk take their expectations from the hand-written `PINNED`; the full suite runs through `node scripts/check.mjs`. Negative controls: Steps 7.2 and 7.3, each with a sha256 check that the control's patch applied and that the restore is byte-identical.

Why it was not caught: N/A - change; the findings come from the round-2 review of this slice's own new code

## Falsifiable Verification

- Approve and Dispute are refused at the verify deadline and allowed one second before. Fails when: a Step 2.4 test reports `Transitioned` at `ended + verify_timeout_hours` or `Refused` one second before
- Both command orders at the deadline end `verified` with `by=None`. Fails when: Dispute-then-AutoApprove ends `disputed`, or the two orders' final states differ
- Retry stops at the caller's limit. Fails when: `failed + Retry` with `retry_count == retry_limit` returns `Transitioned`
- A pact that never activated cannot renew. Fails when: `Renew` on a pact ended from `pending` returns `Transitioned` or a reason other than `never_activated`
- `fire_at` leaves no trace through generic serialisation. Fails when: `dataclasses.asdict(state)` or `pickle.dumps(state)` returns without `TypeError`, or `repr(state)` contains the instant's year
- The early-Trigger refusal is indistinguishable from an illegal pair. Fails when: its reason is not `illegal_transition` or its detail differs from `"scheduled does not accept trigger"`
- The table test is independent of `RULES`. Fails when: negative control 1 (removing a declared refusal) leaves `tests/domain/test_state_machine_tables.py` green
- The late-Dispute guard is tested. Fails when: negative control 2 (guard removed) leaves `tests/domain/test_planned_session.py` green
- The slice passes the repo check. Fails when: `node scripts/check.mjs` exits non-zero

## Bug Class and Guard

N/A - change: round-3 rework of review findings, not a bug fix; the table-test hardening in Phase 5 is the guard the review asked for.

## Risks

- `SecretInstant` breaks a deep copy somewhere in the test chain (pytest, ruff, the scan) — Mitigation: `dataclasses.replace` does not copy; Step 4.3 tests `replace`; if a tool deep-copies states, record it and fall back to the docstring route with Review (Step 7.6), never weaken ADR-01 silently.
- Pinned Allow targets depend on the sample inputs (for example pact `pending` + `sign` may stay `pending` or activate) — Mitigation: the comment above `PINNED` says targets are for the sample command; per-machine tests cover the other branches.
- `pact_week.decide` and `media_asset.decide` signature changes affect later slices (`dom-week-close-streak-verdict`, the media job) — Mitigation: DECISIONS items 4 and 14 and the changes log name the new shapes; no caller outside tests exists today (`grep` finds only `tests/domain`).
- The early-Trigger `illegal_transition` hides a scheduler timing bug — Mitigation: DECISIONS item 13 says the job logs an early fire; the refusal is server-only.
- Re-export of `require_aware` fails mypy strict — Mitigation: `import ... as require_aware` form (explicit re-export), checked by mypy in Step 1.2.
- A `zone_time` message change later alters the state-check message — Mitigation: low; `zone_time.py` is another slice's; `test_state_machine.py` asserts on the shared function.

## Open Decisions (resolve before implementing)

Taken unattended on the research's recommendations; David may override any at the plan gate. None blocks implementation.

- Retry limit value for callers — Recommended: no value in this slice; tests use a synthetic limit and DECISIONS item 4 records that a settings slice adds `media_retry_max`. Impact if deferred: the media job must pass a limit; no production caller exists yet.
- Late Dispute allowed until AutoApprove actually runs (research Alternative B) — Recommended: no; AC-5.3 sets the instant. Impact if deferred: the race the review called major stays.
- `fire_at` as a `SecretInstant` on the state against moving it to the `Trigger` command (Alternative F) — Recommended: wrapper, the smaller contract change for `dom-moment-draw` and persistence. Impact if deferred: none for this slice.
- Trigger before `fire_at` reads `illegal_transition` — Recommended: accept; it is the only refusal that reveals nothing. Impact if deferred: `too_early` stays a leak path if a refusal ever reaches a client.

## Out of Scope

- `zone_time.py`, `planning_rules.py`, `moment_draw.py` (including folding its `_require_aware`), `domain/__init__.py`, `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/`, anything outside `services/api` except this slice's DECISIONS section — Reason: task file ownership
- A `media_retry_max` settings key — Reason: `settings.py` is out of ownership; a settings slice adds it
- Pause past `ends_at`, `CaptureFailed` after the window, Q9 (auto-approval with missed snaps) — Reason: research Potential Next Research; no review finding of this round names them
- Re-working the three round-1 majors and the already-fixed minors — Reason: David's gate answer (option 1); they stay with their tests
- A second event from the activating Sign — Reason: breaks AC-X2 and DECISIONS item 1 (research Alternative I); documented instead
- Committing, pushing or merging — Reason: the main session owns commits; the repository has no remote
