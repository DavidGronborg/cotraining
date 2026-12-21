<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: research:dom-state-machines-r2 -->
# Research: dom-state-machines-r2 (CoTraining W2, round 2 of the five pure state machines)

**Commit:** dc05044500b079794a81dbb52bd5da509f59371c
**Branch:** run/dom-state-machines-r2
**Repo:** cotraining (worktree C:/dev/af-wt/dom-state-machines-r2 of C:/dev/cotraining)
**Date:** 2026-12-21

Round 2 of slice `dom-state-machines`. The worktree is `main` plus the committed round-1 work (`dc05044`), which already contains the reworked tree that the review log calls "round 2" (its `## Re-review 2`). The review at `.rpi-tracking/reviews/2026-12-21/dom-state-machines-review.md` ends `Needs Rework` with one open Major (F-M4 / RT25) and six open Minors (F-m8 to F-m13, RT28, RT33, RT34, RT38, RT41, RT43). The task text lists a different set of majors: three of its four are already fixed at this commit. This research verifies each claim against the code, sorts the work into open and already done, and designs the open work. Research writes no code.

## Scope and Success Criteria

- Scope in: the five machine modules and `state_machine.py` under `services/api/cotraining/domain/`, their tests under `services/api/tests/domain/` (including the helper `machine_samples.py`), and the `W2 decisions (slice dom-state-machines, 2026-12-21)` section of `docs/DECISIONS.md` (the one doc this slice has edited). Out: `domain/__init__.py`, `snap_window.py`, `moment_draw.py`, `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs`, anything outside `services/api` other than that DECISIONS section (task "File ownership").
- Assumptions:
  - The task's list of majors was computed from the round-1 review and was not refreshed. Where the code at `dc05044` already fixes a listed item, the work is to keep its tests and to say so, not to redo it.
  - "The bound as a settings parameter" for Retry means a keyword parameter on `decide`, the pattern `planned_session.decide(..., *, reproof_limit)` already uses, because `settings.py` is out of ownership (DECISIONS item 2, `planned_session.py:501-514`).
  - Baseline: the review records `node scripts/check.mjs` exit 0 with 649 pytest on this tree (review, `## Validation Re-run`). This research did not install or run anything, because the worktree is fresh and research writes only its artefact.
- Success criteria for this research:
  - The planner can start without re-reading the five modules: each open finding has its fix site, its test sites and its refusal reason.
  - The already-fixed items are cited at their lines, so the plan keeps them and adds no duplicate work.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dom-state-machines-r2 --repo C:/dev/af-wt/dom-state-machines-r2 --term verify_timeout --term already_renewed --term retry_limit` exited 1 with 34 hits, all dispositioned. `already_renewed` (2 pickaxe commits, 2 tracking logs) and `verify_timeout` hits are round 1 of this same slice (`dc05044`, `2fab5ec`), the base of this round, and the older research/plan files of sibling slices: related, not the same change. The sibling worktrees `dom-time-rules*`, `dom-moment-draw*`, `wp2-*` and `wp8-*` hold only the old `wp0-skeleton` research. The term `retry_limit` has no hit anywhere. `diff -rq` of `services/api` between `C:/dev/af-wt/dom-state-machines` and this worktree is empty, so the older worktree holds no unmerged round-2 work. The open items (verify-timeout bound, retry bound, `activated_at`, the fire_at wrapper) exist in no branch or worktree.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: REFUTED - three of the four majors the task rests on do not hold at `dc05044`. (1) "Start and the re-proof Start are accepted after day_ends_at": refused `window_closed` at `planned_session.py:294-295` (Start) and `:306-307` (re-proof), with `test_a_late_start_cannot_beat_mark_missed` at `test_planned_session.py:331`. (2) "Renew on a completed or ended pact succeeds every time ... carries no actor": `Renew` carries `member_id` (`pact.py:135-138`), `_renew` refuses a non-member and a second Renew with `already_renewed` (`pact.py:347-356`), tests at `test_pact.py:168,177,189`. (3) "A failed media asset can never reach expired": `(FAILED, EXPIRE)` is `Allow(apply=_expire)` at `media_asset.py:226`. Confirmed as stated: the fourth major (Dispute and Approve have no verify-timeout bound, `planned_session.py:343-351` and `:367-383` read no `cmd.at`, while `_auto_approve` at `:359` does); every minor in the task (see Evidence for each). The Retry-bound part of the third major is not in the code (`media_asset.py:173-178` has no guard), so it stands.

**Blocked:** Three of the four majors in the task are already fixed at `dc05044` (Start and re-proof day-end bound, Renew once and by a member, failed-to-expired); do you confirm that round 2 covers only what is still open (F-M4 verify-timeout bound, the Retry bound, F-m8 to F-m13 and the task's other minors) and keeps the three fixes and their tests as they are? Reading the review's own `## Re-review 2` settles it; the recommendation is yes.

## Research Questions

- Which of the task's named defects exist at `dc05044`, and which are already fixed?
- Where do Approve and Dispute need the verify-timeout bound, and what does it do to the existing samples and tests?
- How is Retry bounded without editing `settings.py`, and what state and refusal does that add?
- How is Renew refused on a pact that ended from `pending`?
- How can `fire_at` stay out of generic serialisation, and how does the Trigger refusal reveal nothing?
- What does a table test with independent expectations need beyond the current `PINNED` table?
- Which Allow commands compete with a timer command for one deadline (the review's "Failure analysis")?

## Selected Approach

None: blocked at a start gate

The design the planner should take once the block is answered yes is in `## Open Decisions for the User`, first entry, and its evidence in `## Evidence`. The alternatives are in `## Alternatives Evaluated`.

## Evidence

All citations are at commit `dc05044`, paths under `services/api/` unless they start with `docs/` or `.rpi-tracking/`.

### Codebase

Already fixed (keep, do not redo):

- `cotraining/domain/planned_session.py:294-295`, `:306-307` — Start and the re-proof refuse `window_closed` at or after `day_ends_at`. Tests: `test_start_at_the_day_end_is_refused`, `test_reproof_at_the_day_end_is_refused`, `test_a_late_start_cannot_beat_mark_missed` (`tests/domain/test_planned_session.py:331`).
- `cotraining/domain/pact.py:347-356` — Renew takes `member_id`, records `renewed_at` (`:80`), refuses `already_renewed` (`RefusalReason.ALREADY_RENEWED`, `state_machine.py:40`). Tests `test_pact.py:168,177,189`.
- `cotraining/domain/media_asset.py:226` — `failed + Expire` is allowed and uses the same `too_early` guard as `ready + Expire` (`:181-195`).
- `cotraining/domain/planned_session.py:404-414` and `test_planned_session.py:339` — Rescue accepts every missed reason, documented in DECISIONS item 10 (`docs/DECISIONS.md:107`).
- `cotraining/domain/state_machine.py:104-111`, `:133` — every datetime field of a dataclass state is checked aware; DECISIONS item 13 (`docs/DECISIONS.md:110`).
- `cotraining/domain/pact.py:312-314` — `Resume(member_id=None)` with `paused_until is None` is refused `too_early`.
- `tests/domain/test_state_machine_tables.py:42-126` — a hand-written `PINNED` table with `test_rules_match_the_pinned_table`.

Open, with the fix site:

- F-M4 / RT25 (Major). `planned_session.py:343-351` (`_approve`) and `:367-383` (`_dispute`) never read `cmd.at`. `_auto_approve` (`:354-364`) is legal at `cmd.at >= ended + timedelta(hours=settings.verify_timeout_hours)` (`:359`), with `ended = state.ended_at or cmd.at` (`:358`). `settings.py:58` holds `verify_timeout_hours: int = 24`. The rules are `RULES[(SUBMITTED, APPROVE|AUTO_APPROVE|DISPUTE)] = Allow` at `:456-458`. Today, after the timeout, Dispute and AutoApprove are both legal on a `submitted` session. A late Dispute is followed by `window_closed` on the re-proof (the day has ended, `:306`) and `ExpireDispute` (`:386-392`), so the tick job's order decides the owner's streak. Spec: AC-5.3 (`delivery/cotraining/SPEC.md:178`): after `verify_timeout_hours` from the end, a submitted session "is approved automatically"; Q9 (`SPEC.md:408`) stays open and lives in the verdict policy (`design/ARCHITECTURE.md:304`), so the guard is independent of Q9.
- The Retry bound (task, third major). `media_asset.py:173-178`: `_retry` has no guard; `MediaAssetState` (`:61-66`) has no retry counter; `decide` (`:235-237`) passes `Settings` as the context. DECISIONS item 4 (`docs/DECISIONS.md:101`) records "Media retry bound has no settings key ... `failed + Retry -> processing` is always legal; the bound belongs to the media job" and the module docstring says the same (`media_asset.py:6-8`). SPEC AC-4.3 (`SPEC.md:157`): "a failed job retries and ends in a visible state". The pattern for a bound with no settings key is the session's `reproof_limit`: a keyword parameter (`planned_session.py:501-514`), a private `_Context` (`:262-ff`, used at `:513`), and a state counter `reproof_count` (`:308`, `:316`).
- F-m8 / RT28. `pact.py:395,402`: `(COMPLETED|ENDED, RENEW) = Allow(apply=_renew)`. `_renew` (`:347-356`) does not ask whether the pact ever ran. A pact that left `pending` through `Leave` (`pact.py:373`, `_leave` at `:337-344`) is `ended` with `signed_by` short of `member_ids`, and Renew succeeds. `PactState` (`:68-80`) has no activation marker; `_sign` activates at `:250` by comparing `len(signed_by) == len(member_ids)` (review RT8, RT30: a set size against a tuple size).
- F-m9 / RT33. `test_state_machine_tables.py:104-126`: `PINNED` cells are `A`, `-`, `T` or a reason value, so an Allow's target status is never pinned in the table. `test_pair` (`:142-155`) reads `rule = machine.rules[(status, kind)]` (`:146`), the module's own table, as its oracle.
- F-m10 / RT34. The walk (`:171-195`) asserts `result.state is state` on a refusal (`:187`) and never the reason; `rule` is read from `machine.rules` (`:184`).
- F-m11 / RT38. `pact.py:250-263`: the last signer returns `PactActivated(member_id, weekly_target)` and no `PactSigned`. AC-X2 (`SPEC.md:105`): "every state change writes exactly one row to domain_events"; DECISIONS item 1 states one event per transition (`docs/DECISIONS.md:98`); `test_pair` asserts `len(result.events) == 1` (`test_state_machine_tables.py:153`). Emitting both events would break that invariant in the table test and the persistence contract.
- F-m12 / RT41 and RT21 reopened. `snap_moment.py:71`: `fire_at: datetime = field(repr=False)`; `dataclasses.asdict` walks `fields()` and ignores `repr`, so the instant is carried. `_trigger` (`:154-162`) refuses `TOO_EARLY` before `fire_at`, which tells a caller that the secret has not passed; the docstring (`:8-9`, `:78-79`) says the refusal "must never reach a client". ADR-01 (`design/TECH-SPEC.md:66-68`): `ct_api` writes `fire_at` but cannot `SELECT` it (`design/ARCHITECTURE.md:281-282`), so the leak is the point of the secret.
- F-m13 / RT43. `pact_week.py:109` (`_lock`), `:119` (`_close`) and `:154-158` (`decide`) thread `settings` and never read it; the docstring (`:157`) says it keeps the five signatures alike. `decide_by_table` takes any context (`state_machine.py:121-126`), so `pact_week` can pass `None`. `_lock` and `_close` are apply functions the table calls with three arguments (`Allow.apply`, `state_machine.py:63-68`), so their `settings` argument cannot be removed, only the `decide` parameter (see Alternatives).
- Test callers of changed signatures: `machine_samples.py:46-62` (pact state), `:140-204` (session state and command), `:207-253` (moment), `:256-288` (media state, command and `decide` lambda at `:283`); `test_media_asset.py`, `test_snap_moment.py:43,109,121-124`, `test_pact.py`, `test_planned_session.py`. No production code outside the domain package calls the five `decide` functions (`grep` of `services` and `apps` found only the domain modules and these tests).
- Sample timing for the F-M4 guard: the session's sample Approve and Dispute are at `ended_at` (`machine_samples.py:187-189`), well inside the bound, and AutoApprove is at `ended + verify_timeout_hours` (`:186`), so the sample commands stay legal and no sample changes for the bound.

The timer-pair sweep (the review's `## Failure analysis` and `Follow-Up Work`, an Allow that competes with a timer command for one deadline):

- `planned_session`: `due + Start` against `due + MarkMissed` — bounded (`:294`). `disputed + Start` against `disputed + ExpireDispute` — bounded (`:306`). `submitted + Approve|Dispute` against `submitted + AutoApprove` — open (F-M4). `missed + Rescue` is bounded by its own window (`:409`), and no timer command competes. `live + MarkMissed` is a declared refusal (`:451`).
- `snap_moment`: `triggered + Capture` is refused at `window_ends_at` (`:167-168`) and `ExpireWindow` is legal from it (`:186`), complementary and exact. `triggered + CaptureFailed` (`:175-179`) has no time check, so after the window it competes with `ExpireWindow`; both end `missed`, only `missed_reason` differs (`capture_failed` against `window_expired`). `scheduled + MarkNotReached` (`:191-195`) has no time check and competes with `Trigger` after `fire_at`; the first writer wins by AC-X3 (`SPEC.md:106`) and the session end is the legitimate cause. No change proposed.
- `media_asset`: `ready + Expire` and `failed + Expire` are the only expiry commands; `failed + Retry` after retention makes a `ready` asset with a past expiry (review RT27, dismissed). No competing pair beyond that.
- `pact`: `active + ConsentPause` and `active + RequestPause` have no deadline against `active + Complete` at `ends_at` (`pact.py:327-330`), so a pause can be granted past `ends_at`, and `paused + Complete` is refused (DECISIONS item 7). The pause resumes at `paused_until` and the pact then completes. Out of the review's findings; recorded under Potential Next Research.
- `pact_week`: `locked + Close` has no timer competitor (review RT35).

### External

- None. No external API or documentation was needed.

### Conventions Observed

- One keyword parameter plus a private `_Context` for a rule that has no settings key — `planned_session.py:501-514`, DECISIONS item 2.
- A refusal is a returned `Refused` with a `RefusalReason`, a new reason is a new enum member in `state_machine.py:22-40` and a row in the pinned table — `pact.py:231-232`, `state_machine.py:40`.
- A deadline-style bound refuses `window_closed` at `cmd.at >= deadline`, and a `*_too_early` guard refuses `too_early` at `cmd.at < deadline`, so the two are exact complements — `planned_session.py:294,359,390,399,409`.
- A caller-supplied fact lives on the state, not the settings — `due_at`, `day_ends_at` (`planned_session.py`), `ends_at`, `renewed_at` (`pact.py:77-80`).
- Test samples use synthetic ids and instants only and treat the five machines alike through `MachineCase` — `machine_samples.py:28-43`.
- Literal scan: any int or float literal equal to a settings default under `cotraining/` fails `tools/scan.py` (`services/api/AGENTS.md`, Conventions); `0` and `1` are allowed values (`tools/scan_allowlist.py:11-15`). A retry-limit test value must not be a literal in `cotraining/`; test files are outside the scan.

## Alternatives Evaluated

### Alternative A: verify-timeout bound as a shared helper (selected for F-M4 once unblocked)

- Summary: one private `_verify_deadline(state, at)` in `planned_session.py` returns `(state.ended_at or at) + timedelta(hours=settings.verify_timeout_hours)`; `_auto_approve` uses it as `at < deadline`, and `_approve` and `_dispute` refuse `window_closed` at `at >= deadline`. The three guards then partition time exactly.
- Pros: one definition of the instant; mirrors Start against MarkMissed; no new reason.
- Cons: touches `_auto_approve`, which is correct today.
- Rejected because: not rejected; this is the pick. The alternative of leaving Approve open (the partner keeps the right until AutoApprove actually runs, the review's second option) leaves the order-dependent outcome.

### Alternative B: leave Approve and Dispute open until AutoApprove runs

- Summary: record in DECISIONS item 10 that the partner keeps the right to decide until the tick job applies AutoApprove.
- Pros: no code change; a late human verdict still counts.
- Cons: AC-5.3 says the session "is approved automatically" after the timeout and the slow verifier's reliability drops (`SPEC.md:178`); the outcome would depend on the job's timing, which AC-X3's idempotence cannot make deterministic.
- Rejected because: the task names the race as a major to refuse.

### Alternative C: Retry bound by a counter on the state and a `retry_limit` keyword (selected)

- Summary: `MediaAssetState.retry_count: int = 0`; `_retry` refuses `retry_limit_reached` (a new `RefusalReason`) at `retry_count >= retry_limit` and otherwise increments; `decide(state, command, settings, *, retry_limit)` with a private `_Context(settings, retry_limit)`, as the session does.
- Pros: the exact pattern of `reproof_limit`; no settings edit; a failed asset past the limit can only expire (after retention).
- Cons: callers must pass the limit and persist `retry_count`; DECISIONS item 4 and the module docstring change.
- Rejected because: not rejected; this is the pick.

### Alternative D: Retry bound from `Settings`

- Summary: add `media_retry_max` to `settings.py` and read it as `settings.media_retry_max`.
- Pros: the project's rule (AC-X1) is that rules live in `settings.py`.
- Cons: the task forbids editing `settings.py` and `pyproject.toml`; a settings slice owns it (DECISIONS items 2 to 4 each say a later settings slice adds the key).
- Rejected because: out of file ownership; the parameter is the documented route and the later settings slice can default it.

### Alternative E: Renew refused by an `activated_at` field (selected) against a derived check

- Summary (selected): `PactState.activated_at: datetime | None = None`, set by the last signature; `_renew` refuses `never_activated` (a new `RefusalReason`) when it is `None`. Derived alternative: refuse when `frozenset(member_ids) - signed_by` is non-empty.
- Pros of the field: explicit, matches `renewed_at`; the derived check is vacuously true for an empty `member_ids` and depends on `Leave` not clearing `signed_by`.
- Cons of the field: one more persisted column and new sample-state values for `completed` and `ended`.
- Rejected because (derived): it is an inference the next change to `Leave` can break; the review itself suggests the field (RT28).

### Alternative F: `fire_at` hidden by a wrapper type (selected) against a docstring or a command field

- Summary (selected): `fire_at: SecretInstant` where `SecretInstant` is a small class in `snap_moment.py` holding an aware datetime, with `reveal()`, a redacting `repr` and `str`, value `__eq__` and `__hash__`, and `__deepcopy__` and `__reduce__` that raise `TypeError`. `dataclasses.asdict` deep-copies a non-dataclass leaf, so `asdict(state)` fails loudly instead of carrying the instant; `json.dumps` of it fails; `replace` still works. The constructor refuses a naive datetime, which keeps the core's naive-state check true for it.
- Pros: the exclusion holds for any generic serialiser, not only `repr`; the core needs no change.
- Cons: every `SnapMomentState(fire_at=...)` in tests wraps its value, and the Trigger sample reads `state.fire_at.reveal()`.
- Alternative (docstring only, the review's minimum): rejected, the task asks that `fire_at` is excluded from generic serialisation.
- Alternative (`fire_at` as a field of the `Trigger` command, none on the state): removes the secret and the `too_early` leak in one move, but changes the state shape that `dom-moment-draw` and the persistence slice build on, and the job already reads `fire_at` from the database (`design/TECH-SPEC.md:66`); rejected as the larger contract change. It stays an option if David prefers it.

### Alternative G: the Trigger refusal that reveals nothing

- Summary (selected): before `fire_at`, `_trigger` returns `ILLEGAL_TRANSITION` with the same detail string as a declared Deny (`f"{state.status} does not accept {cmd.kind}"`), so a caller cannot tell "too early" from "not allowed". Its tests change from `TOO_EARLY` to that reason and check the detail equals the Deny's.
- Pros: nothing to leak; the scheduler fires at `fire_at` and never needs the distinction.
- Cons: a scheduler fired early reads "illegal", not "early"; the moment job's logs must say so.
- Rejected alternative: keep `TOO_EARLY` and rely on "never reaches a client" (documentation only); rejected, the task asks for no reveal.

### Alternative H: `pact_week.decide` without `settings` (selected) against keeping it

- Summary (selected): drop the parameter from `pact_week.decide` and pass `None` as the context; `_lock` and `_close` keep the core's three-argument shape and ignore the third (`_context: object`).
- Pros: the unused parameter the review names is gone; mypy strict still holds (`Allow[S, C, X, E]` is generic in `X`).
- Cons: `decide` signatures differ between the five machines; callers of `pact_week.decide` (the tests, and later `dom-week-close-streak-verdict`) lose an argument.
- Rejected alternative: keep it for a uniform call shape; rejected, the task lists "the unused Settings parameter in pact_week removed". The shape change is named in the changes log's release summary.

### Alternative I: the last signer emits PactSigned too

- Summary: return two events from the activating Sign.
- Pros: a projection that folds `PactSigned` alone sees every signature.
- Cons: breaks AC-X2 one-event-per-transition (`SPEC.md:105`), the table test's `len(events) == 1` (`test_state_machine_tables.py:153`) and DECISIONS item 1.
- Rejected because: the task allows "or this is documented"; the documented route is selected: `PactActivated` already carries `member_id` and `weekly_target`, so a projection folds `PactSigned` and `PactActivated` alike (DECISIONS item 5 or a new item, and the pact module docstring).

## Open Decisions for the User

- **Scope of round 2 (the blocking question)** — three of the task's four majors are fixed at `dc05044` (see Start Gates). Options: (1) confirm that round 2 covers only what is open and keeps the three fixes; (2) re-do them. Recommendation: option 1. If confirmed, the design below applies as the Selected Approach; the plan reads this section.
  - F-M4: refuse `submitted + Approve` and `submitted + Dispute` with `window_closed` at `cmd.at >= ended_at + verify_timeout_hours` (Alternative A); tests: each refused at the boundary and allowed one second before, a late Dispute leaves the state unchanged and AutoApprove then verifies (`by=None`), a late Approve is refused, the two orders agree; DECISIONS item 10 gains the rule and says Q9 is still open and lives in the verdict policy.
  - Retry bound: Alternative C; new `RefusalReason.RETRY_LIMIT_REACHED`; `retry_count` increments on `_retry`; `failed + Expire` still works at the limit; tests: limit 0, below, at the limit, a failed asset at the limit still expires, `machine_samples._media_state` and the `decide` lambda pass a test limit; DECISIONS items 2 to 4 get the parameter named; the changes log tells callers to pass the limit and persist `retry_count`.
  - Renew: Alternative E; new `RefusalReason.NEVER_ACTIVATED`; `activated_at` set at the last signature; the sample `completed` and `ended` states carry it; a test builds an `ended` pact from `pending` with `Leave` and refuses Renew; DECISIONS item 5.
  - Rescue, naive state, Resume with no `paused_until`: already done and tested; keep.
  - Table tests: `PINNED` cells carry the target status for an Allow (`A:<status>` for the sample inputs), `test_pair` takes its expectation from `PINNED` and not from `machine.rules`, and the seeded walk checks a Deny pair's reason against `PINNED`. A new test that every `RefusalReason` that a `Deny` or a guard can return appears in a pinned or per-machine test.
  - Trigger and `fire_at`: Alternatives F and G; `test_fire_at_stays_out_of_repr` extends to `asdict` raising `TypeError`.
  - `pact_week`: Alternative H.
  - Last signer: Alternative I, documented in DECISIONS item 5 and the pact docstring.
  - Negative controls, as the task states: remove one declared refusal (change one `Deny` cell to an `Allow` or delete a `Deny`) and show `test_rules_match_the_pinned_table` and the pair test fail; make `_start` legal past `day_ends_at` again and show a test fails; restore both and compare hashes, as round 1 did.
- **Retry limit value for callers** — the value is not in this slice (no settings key). Recommendation: tests use a synthetic limit, and DECISIONS records that a settings slice adds `media_retry_max`. David or the settings slice picks the number.
- **Whether a late Dispute should instead be allowed up to AutoApprove's run time** (Alternative B) — recommendation: no; AC-5.3 sets the instant.

## Potential Next Research

- Pause past `ends_at` — Reason: `active + ConsentPause` has no deadline against `Complete` (`pact.py:287-307` against `:325-334`); a pact can be paused after its end date. Reference: the timer-pair sweep above; no review finding names it.
- `snap_moment` `CaptureFailed` after the window — Reason: it competes with `ExpireWindow` for the same instant and only the reason differs. Reference: `snap_moment.py:175-188`.
- Q9 (auto-approval with missed snaps) — Reason: the verdict policy decides it; F-M4's guard is independent. Reference: `SPEC.md:408`, `design/ARCHITECTURE.md:304`.
