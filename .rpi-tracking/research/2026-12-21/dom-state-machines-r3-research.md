<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: research:dom-state-machines-r3 -->
# Research: dom-state-machines-r3 (CoTraining W2, round 3 of the five pure state machines)

**Commit:** 3e5b96e41148fa3df530999991fecadf2b5bc4cf
**Branch:** run/dom-state-machines-r3
**Repo:** cotraining (worktree C:/dev/af-wt/dom-state-machines-r3 of C:/dev/cotraining)
**Date:** 2026-12-21

Round 3 of slice `dom-state-machines`. Round 2 stopped at a start gate (three of the task's four majors were already fixed) and wrote only research (`dom-state-machines-r2-research.md`, committed as `3e5b96e`). David's session has answered the gate: option 1, round 3 covers only what is still open, and the three round-1 fixes (Start and re-proof day-end bound, Renew once and by a member, failed to expired) stay as they are with their tests. This research re-verifies the round-2 evidence at this commit, adopts the round-2 design (its Alternative A for F-M4), and adds one change: `zone_time.require_aware` on main. Research writes no code and installed nothing; the worktree is fresh.

## Scope and Success Criteria

- Scope in: the five machine modules and `state_machine.py` under `services/api/cotraining/domain/`, their tests and `machine_samples.py` under `services/api/tests/domain/`, and the `W2 decisions (slice dom-state-machines, 2026-12-21)` section of `docs/DECISIONS.md` (`docs/DECISIONS.md:136`). Out: `zone_time.py`, `planning_rules.py`, `moment_draw.py`, `domain/__init__.py`, `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/`, anything outside `services/api` (task "File ownership").
- Open work (David's answer): F-M4 (RT25), the Retry bound, F-m8 to F-m13 (RT28, RT33, RT34, RT38, RT41, RT43), and the task's other minors where still open.
- Assumptions:
  - The five machine modules and `state_machine.py` are byte-identical between `dc05044` (the round-2 research commit) and this HEAD: `git diff dc05044 HEAD --stat -- services/api` lists only `zone_time.py`, `planning_rules.py`, `moment_draw.py`, `snap_window.py` (deleted), `AGENTS.md` and their tests. So every round-2 `file:line` citation holds here unchanged.
  - "The bound as a settings parameter" for Retry means a keyword parameter on `decide` (the `reproof_limit` pattern), because `settings.py` has no media-retry key (`grep` of `cotraining/settings.py` finds only `verify_timeout_hours`, line 58) and is out of ownership.
  - Baseline from the review: `node scripts/check.mjs` exit 0 with 649 pytest on this tree (review, `## Validation Re-run`). Not re-run here.
- Success criteria for this research:
  - The planner starts without re-reading the five modules: each open item has its fix site, test sites and refusal reason.
  - Already-fixed items are cited so the plan keeps them and adds no duplicate work.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dom-state-machines-r3 --repo C:/dev/af-wt/dom-state-machines-r3 --term retry_limit --term never_activated --term SecretInstant` exited 0 with 12 hits: 6 pickaxe (commits `3e5b96e` and `6f0f9af`), 3 head-file and 3 worktree-file, all on `.rpi-tracking/research/2026-12-21/dom-state-machines-r2-research.md`, the round-2 research that proposes these names and writes no code. Related, not the same change. `grep -rn "retry_limit\|never_activated\|SecretInstant\|activated_at" services/api` finds nothing, and the verify-timeout guard is absent (below). No branch holds the change.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - each open claim holds at this commit. F-M4: `_approve` (`planned_session.py:343-351`) and `_dispute` (`:367-383`) never read `cmd.at`, `_auto_approve` does (`:359`), and `RULES[(SUBMITTED, APPROVE|AUTO_APPROVE|DISPUTE)]` are all Allow (`:456-458`). Retry: `_retry` (`media_asset.py:173-178`) has no guard and `MediaAssetState` has no counter. Renew: no activation marker (`grep activated_at` empty). The three fixed majors hold with their tests at the cited lines (Evidence, "Already fixed"). The round-2 start gate block is answered by David's session (option 1).

## Research Questions

- Where do Approve and Dispute need the verify-timeout bound, and what does it do to the samples and tests?
- How is Retry bounded without editing `settings.py`?
- How is Renew refused on a pact that ended from `pending`?
- How does `fire_at` stay out of generic serialisation and the Trigger refusal reveal nothing (ADR-01)?
- What does a table test with expectations independent of the modules' `RULES` need?
- Does `zone_time.require_aware` fit the naive-datetime guard?
- Which other Allow commands race a timer command for one deadline?

## Selected Approach

Adopt the round-2 design, one guard or field per finding, in the file that owns the rule.

**Rationale:** The code is unchanged since the round-2 research, which verified every site; David has confirmed the scope. The F-M4 fix is the round-2 Alternative A, a single deadline helper that makes Approve, Dispute and AutoApprove partition time exactly, as Start and MarkMissed already do (`planned_session.py:294`, `:359`). Every other item copies a pattern already in the tree (`reproof_limit` and `reproof_count` for the retry bound, `renewed_at` for `activated_at`).

**Pattern reference:** `planned_session.py:294-295` (a deadline refusal `window_closed` at `cmd.at >= deadline`); `planned_session.py:501-514` with `:308,316` (keyword parameter, private `_Context`, state counter); `pact.py:77-80,347-356` (`renewed_at`, a refusal reason per rule).

**Implementation impact (preview, not a plan):**

- `planned_session.py` — F-M4: private `_verify_deadline(state, at, settings)` returning `(state.ended_at or at) + timedelta(hours=settings.verify_timeout_hours)`; `_auto_approve` uses `at < deadline` for `too_early`; `_approve` and `_dispute` refuse `window_closed` at `at >= deadline`, after the verifier check and before the reason check (Dispute) so a late non-partner still gets its own reason. Tests: each refused at exactly the deadline and allowed one second before; a late Dispute leaves the state unchanged and AutoApprove then verifies with `by=None`; a late Approve refused; both command orders agree (Dispute-then-AutoApprove and AutoApprove-then-Dispute give verified and a terminal refusal). Samples stay legal: sample Approve and Dispute are at `ended_at` and AutoApprove at `ended + verify_timeout_hours` (`machine_samples.py:186-189`).
- `media_asset.py`, `state_machine.py` — Retry bound: `MediaAssetState.retry_count: int = 0`; `decide(state, command, settings, *, retry_limit)` with a private `_Context(settings, retry_limit)`; `_retry` refuses new `RefusalReason.RETRY_LIMIT_REACHED` at `retry_count >= retry_limit`, else increments. `failed + Expire` stays legal at the limit. Tests: limit 0, below, at the limit, expire at the limit; `machine_samples._media_state` and its `decide` lambda (`:256-288`) pass a synthetic limit. The limit value must not be a literal in `cotraining/` equal to a settings default (literal scan, `tools/scan_allowlist.py:11-15` allows 0, 1, -1 only); tests are outside the scan.
- `pact.py` — F-m8: `PactState.activated_at: datetime | None = None`, set by the last signature in `_sign` (`:250`); `_renew` (`:347-356`) refuses new `RefusalReason.NEVER_ACTIVATED` when it is `None`. Sample `completed` and `ended` states carry it; a test builds an `ended` pact from `pending` through `Leave` and refuses Renew.
- `pact.py` — F-m11: no second event. AC-X2 (`delivery/cotraining/SPEC.md:105`) and DECISIONS item 1 give one event per transition, and `test_pair` asserts `len(result.events) == 1` (`test_state_machine_tables.py:153`). Document in DECISIONS item 5 and the module docstring that `PactActivated` carries the last signer's `member_id` and `weekly_target`, so a projection folds `PactSigned` and `PactActivated` alike. The task allows "or this is documented".
- `snap_moment.py` — F-m12 and RT21: `fire_at: SecretInstant`, a small class holding an aware datetime with `reveal()`, a redacting `repr` and `str`, value `__eq__` and `__hash__`, `__deepcopy__` and `__reduce__` raising `TypeError` (so `dataclasses.asdict` and `json.dumps` fail loudly; `replace` still works); the constructor refuses a naive datetime so the core's state check stays true. `moment_draw.py` mentions `fire_at` but is out of ownership: the planner must confirm by `grep` that it neither constructs `SnapMomentState` nor reads `.fire_at` as a datetime (the file list from `grep -l` is `moment_draw.py`, `snap_moment.py`, `machine_samples.py`, `test_snap_moment.py`; the line-level check was not done here). `_trigger` before `fire_at` returns `ILLEGAL_TRANSITION` with the same detail string as a declared Deny (`f"{state.status} does not accept {cmd.kind}"`), so the refusal reveals nothing; its tests change from `TOO_EARLY` to that reason and assert the detail equals the Deny's.
- `pact_week.py` — F-m13: drop `settings` from `decide` (`:154-158`), pass `None` as the context; `_lock` and `_close` keep the core's three-argument shape (`Allow.apply`, `state_machine.py:63-68`) with `_context: object`. Callers: tests and the later `dom-week-close-streak-verdict`; name the shape change in the changes log.
- `state_machine.py` — naive-state guard: replace the local `require_aware` (`:98-101`, identical message) with `from cotraining.domain.zone_time import require_aware`. It fits: same signature `(value, name)`, same `ValueError("<name> must be timezone-aware")` (`zone_time.py:28-31`), and `zone_time.py` imports only `cotraining.settings` (`:21-23`), so no cycle. The name stays importable from `state_machine`, which `test_state_machine.py:23,145-148` uses.
- `tests/domain/test_state_machine_tables.py` — F-m9, F-m10 (RT33, RT34): `PINNED` (`:42-126`) cells for an Allow carry the target status (`A:<status>` for the sample inputs); `test_pair` (`:142-155`) takes its expectation from `PINNED`, not from `machine.rules` (`:146`); the seeded walk (`:171-195`) checks a Deny pair's reason against `PINNED` (it asserts only `result.state is state` at `:187`). The expected statuses and reasons are written by hand from SPEC 6A, not computed from `RULES`.
- `docs/DECISIONS.md:136` section — add the new items and amend items 2 to 5 and 10 (verify-timeout rule, Q9 still open and in the verdict policy; retry parameter and `retry_count` to persist; `activated_at`; `PactActivated` fold note; `fire_at` wrapper and the Trigger refusal; `pact_week.decide` shape; `require_aware` reuse; a later settings slice adds `media_retry_max`).
- Negative controls (task): (1) change one `Deny` cell or delete one declared refusal, show `test_rules_match_the_pinned_table` and the pair test fail; (2) make `_dispute` legal past the deadline again (remove the new guard), show the late-Dispute tests fail; restore both and compare sha256, as round 1 did.

## Evidence

All citations are at commit `3e5b96e`, paths under `services/api/` unless they start with `docs/`, `.rpi-tracking/` or `delivery/` (platform).

### Codebase

Already fixed, keep with their tests (verified unchanged: no machine module differs from `dc05044`):

- `cotraining/domain/planned_session.py:294-295`, `:306-307` — Start and re-proof refuse `window_closed` at or after `day_ends_at`; tests `test_a_late_start_cannot_beat_mark_missed` (`tests/domain/test_planned_session.py:331`).
- `cotraining/domain/pact.py:347-356` — Renew by a member, once (`renewed_at`, `already_renewed`); tests `test_pact.py:168,177,189`.
- `cotraining/domain/media_asset.py:226` — `failed + Expire` allowed.
- Rescue accepts every missed reason: `planned_session.py:404-414`, test `test_planned_session.py:339`, DECISIONS item 10. Naive state rejected: `state_machine.py:104-111,133`, item 13. `Resume(member_id=None)` with no `paused_until` refused `too_early`: `pact.py:312-314`. So those three minors in the task are done and only need to stay.

Open:

- F-M4: `planned_session.py:343-351` (`_approve`) and `:367-383` (`_dispute`) read no `cmd.at`; `_auto_approve` `:354-364` is legal at `cmd.at >= ended + verify_timeout_hours` (`:359`); `settings.py:58` default 24. A late Dispute then meets `window_closed` on the re-proof (`:306`) and `ExpireDispute` (`:386-392`), so the tick job's order decides the owner's streak. AC-5.3 (`delivery/cotraining/SPEC.md:178`): after `verify_timeout_hours` from the end a submitted session "is approved automatically", the slow verifier's reliability drops. Q9 (auto-approval with missed snaps, `SPEC.md:408`) is open and lives in the verdict policy (`design/ARCHITECTURE.md:304`); the guard is independent of it.
- Retry: `media_asset.py:173-178` no guard; DECISIONS item 4 (`docs/DECISIONS.md`, W2 dom-state-machines section) and the module docstring (`media_asset.py:6-8`) say the bound belongs to the media job. AC-4.3 (`SPEC.md:157`): a failed job retries and ends in a visible state.
- F-m8: `pact.py:395,402` `(COMPLETED|ENDED, RENEW) = Allow(apply=_renew)`; `Leave` from pending (`:337-344`, rule `:373`) ends the pact with `signed_by` short of `member_ids`; `PactState` (`:68-80`) has no activation marker.
- F-m11: `pact.py:250-263` the last signer returns `PactActivated` only.
- F-m12: `snap_moment.py:71` `field(repr=False)`; `dataclasses.asdict` ignores `repr` and carries it. `_trigger` `:154-162` refuses `TOO_EARLY` before `fire_at`; ADR-01 (`design/TECH-SPEC.md:66-68`, `design/ARCHITECTURE.md:281-282`): `ct_api` cannot `SELECT` `fire_at`.
- F-m13: `pact_week.py:109,119,154-158` thread `settings` unused.
- F-m9, F-m10: `test_state_machine_tables.py:104-126`, `:142-155`, `:171-195` as above.

Timer-pair sweep (review "Failure analysis"): `planned_session` Start and re-proof are bounded; Approve and Dispute against AutoApprove is F-M4 (open); `snap_moment` `triggered + Capture` is refused at `window_ends_at` (`:167-168`) and `ExpireWindow` is legal from it (`:186`), exact complements; `triggered + CaptureFailed` (`:175-179`) and `scheduled + MarkNotReached` (`:191-195`) have no time check and compete with `ExpireWindow` and `Trigger`, but both orders end `missed` (only `missed_reason` differs) or the first writer wins by AC-X3 (`SPEC.md:106`): no change proposed. `media_asset` has no competing pair. `pact` pause past `ends_at` is not a review finding (Potential Next Research).

### External

- None. No external API or documentation was needed.

### Conventions Observed

- Keyword parameter plus private `_Context` for a rule with no settings key — `planned_session.py:501-514`.
- A refusal is a returned `Refused` with a `RefusalReason`; a new reason is an enum member in `state_machine.py:22-40` and a row in the pinned table — `pact.py:231-232`.
- `window_closed` at `cmd.at >= deadline` and `too_early` at `cmd.at < deadline` are exact complements — `planned_session.py:294,359,390,399,409`.
- A caller-supplied fact lives on the state — `due_at`, `day_ends_at`, `ends_at`, `renewed_at` (`pact.py:77-80`).
- Samples use synthetic ids and instants only, five machines treated alike through `MachineCase` — `machine_samples.py:28-43`.
- Literal scan binds `cotraining/` (`services/api/AGENTS.md` Conventions; `tools/scan_allowlist.py:11-15`).
- DECISIONS item 9 of the dom-time-rules section (`docs/DECISIONS.md`, W2 dom-time-rules) says `zone_time.require_aware` is a public copy and that folding is for the owning slices: the reuse above follows it.

## Alternatives Evaluated

### Alternative A: shared `_verify_deadline` helper (selected, F-M4)

- Summary: one private function defines the instant; `_auto_approve`, `_approve` and `_dispute` partition time at it.
- Pros: one definition; mirrors Start against MarkMissed; no new reason (`window_closed`, `too_early`).
- Cons: touches `_auto_approve`, correct today.
- Rejected because: not rejected; this is the pick, as David's session directed.

### Alternative B: leave Approve and Dispute open until AutoApprove runs

- Summary: record in DECISIONS item 10 that the partner keeps the right until the tick job applies AutoApprove.
- Pros: no code; a late human verdict counts.
- Cons: AC-5.3 sets the instant (`SPEC.md:178`); the outcome would depend on job timing.
- Rejected because: the task names the race as a major to refuse.

### Alternative C: retry counter on the state plus a `retry_limit` keyword (selected)

- Summary: as in Selected Approach.
- Pros: the `reproof_limit` pattern; no settings edit; a failed asset at the limit can only expire.
- Cons: callers pass the limit and persist `retry_count`.
- Rejected because: not rejected.

### Alternative D: retry bound from `Settings`

- Summary: add `media_retry_max` to `settings.py`.
- Pros: AC-X1 says rules live in settings.
- Cons: `settings.py` is out of ownership.
- Rejected because: file ownership; a later settings slice adds the key and defaults the parameter.

### Alternative E: `activated_at` (selected) against a derived check

- Summary: a persisted marker; derived alternative is `frozenset(member_ids) - signed_by` non-empty.
- Rejected (derived) because: vacuously true for empty `member_ids` and depends on `Leave` not clearing `signed_by`; the review itself suggests a field (RT28).

### Alternative F: `fire_at` wrapper type (selected) against a docstring or a command field

- Selected: `SecretInstant` as in Selected Approach.
- Rejected, docstring only (the review's minimum): the task asks for exclusion from generic serialisation.
- Rejected, `fire_at` as a field of the `Trigger` command with none on the state: removes the secret and the leak at once but changes the state shape that `dom-moment-draw` and the persistence slice build on, and the job reads `fire_at` from the database (`design/TECH-SPEC.md:66`). Stays an option for David.

### Alternative G: Trigger refusal that reveals nothing (selected)

- Selected: `ILLEGAL_TRANSITION` with a Deny's detail string before `fire_at`.
- Rejected, keep `TOO_EARLY` and rely on "never reaches a client": the task asks for no reveal. Con of the pick: the scheduler reads "illegal" for a too-early fire; the job's logs must say so.

### Alternative H: drop `settings` from `pact_week.decide` (selected) against keeping it

- Selected: as in Selected Approach. Rejected, keep for a uniform shape: the task lists the parameter's removal; the shape change goes in the changes log.

### Alternative I: the last signer emits PactSigned too

- Summary: two events from the activating Sign.
- Rejected because: breaks AC-X2 (`SPEC.md:105`), `test_pair`'s `len(events) == 1` (`test_state_machine_tables.py:153`) and DECISIONS item 1; the documented route is selected.

### Alternative J: keep the local `require_aware` in `state_machine.py`

- Rejected because: the task says to use `zone_time.require_aware` where it fits, and it does (identical contract, no import cycle). Risk: if `zone_time.py` ever changes the message, the state-check test message would change; low, and `zone_time.py` is out of this slice's ownership.

## Open Decisions for the User

Taken unattended on the recommendation; David may override any.

- Retry limit value for callers — the value is not in this slice (no settings key). Recommendation: tests use a synthetic limit; DECISIONS records that a settings slice adds `media_retry_max`; David or that slice picks the number.
- Late Dispute allowed until AutoApprove actually runs (Alternative B) — recommendation: no; AC-5.3 sets the instant.
- `fire_at` as a wrapper type (Alternative F) against moving it to the Trigger command — recommendation: wrapper, the smaller contract change.
- Trigger before `fire_at` reads `illegal_transition` — recommendation: accept; it is the only way the refusal can reveal nothing.

## Potential Next Research

- Pause past `ends_at` — Reason: `active + ConsentPause` has no deadline against `Complete` (`pact.py:287-307` against `:325-334`); no review finding names it. Reference: timer-pair sweep above.
- `snap_moment` `CaptureFailed` after the window — Reason: competes with `ExpireWindow` for the same instant, only the reason differs. Reference: `snap_moment.py:175-188`.
- Q9 (auto-approval with missed snaps) — Reason: the verdict policy decides; F-M4's guard is independent. Reference: `delivery/cotraining/SPEC.md:408`, `design/ARCHITECTURE.md:304`.
- A settings slice for `media_retry_max`, the re-proof limit and pact length — Reason: DECISIONS items 2 to 4 each defer them.
