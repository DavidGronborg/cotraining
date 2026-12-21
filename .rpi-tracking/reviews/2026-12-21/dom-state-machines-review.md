<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: review:dom-state-machines -->
# Review: dom-state-machines (CoTraining W2, five pure state machines)

**Related plan:** .rpi-tracking/plans/2026-12-21/dom-state-machines-plan.md
**Changes log:** .rpi-tracking/changes/2026-12-21/dom-state-machines-changes.md
**Research:** .rpi-tracking/research/2026-12-21/dom-state-machines-research.md
**Reviewed at commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4 (uncommitted slice tree on run/dom-state-machines, worktree C:/dev/af-wt/dom-state-machines of C:/dev/cotraining), round 2
**Review date:** 2026-12-21

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 6

Round 2. The rework fixed all three round-1 Majors (day-end bound on Start and the re-proof, Renew once and by a member, failed media expiry) and every actionable round-1 Minor; each fix was verified at its line and has a test, and `node scripts/check.mjs` exits 0 on re-run (649 pytest). One new Major remains, of the same kind as round 1's F-M1 but on another command: Approve and Dispute are not bounded by the verify timeout, so after `verify_timeout_hours` a Dispute still races AutoApprove (F-M4). The fix is one guard and its tests in one module.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

None.

### Major

- **F-M1 (RT1):** fixed in rework 2 — services/api/cotraining/domain/planned_session.py:294 and :306 refuse `window_closed` at or after `day_ends_at`; tests `test_start_at_the_day_end_is_refused`, `test_reproof_at_the_day_end_is_refused`, `test_a_late_start_cannot_beat_mark_missed`.
- **F-M2 (RT2):** fixed in rework 2 — services/api/cotraining/domain/pact.py:347 takes `member_id`, records `renewed_at` and refuses a repeat `already_renewed`.
- **F-M3 (RT3, with RT16):** fixed in rework 2 — services/api/cotraining/domain/media_asset.py:226 allows failed + Expire after `media_retention_days`, `too_early` before.
- **F-M4 (RT25):** Approve and Dispute are not bounded by the verify timeout, so a late Dispute races AutoApprove — services/api/cotraining/domain/planned_session.py:367 (and `_approve` at :343) — Confidence: 85/100
  - Why: check 2 and the zero-context reviewer, verified at the lines. `_auto_approve` (:354) becomes legal at `ended_at + verify_timeout_hours` (AC-5.3: after that time a submitted session "is approved automatically", and the slow verifier's reliability drops). `_dispute` and `_approve` check only the actor and the reason, never `cmd.at`, so after the timeout both submitted + Dispute and submitted + AutoApprove are legal and the outcome depends on which command the caller applies first. A late Dispute usually lands after the day has ended, so the re-proof is refused `window_closed` and ExpireDispute makes the session missed: the tick job's timing decides the owner's streak. A late Approve escapes the reliability drop AC-5.3 names. This is the race rework 2 closed for Start against MarkMissed (DECISIONS item 10); neither the plan nor DECISIONS addresses the verify deadline.
  - Recommended action: in the rework round, refuse submitted + Dispute and submitted + Approve at or after `ended_at + verify_timeout_hours` with `window_closed`, add a refusal test for each and a test that a late Dispute cannot beat AutoApprove, and record the rule in DECISIONS item 10 (noting Q9 is still open and lives in the verdict policy). If David prefers the partner to keep the right until AutoApprove actually runs, record that instead; either way the choice must be written down.

### Minor

- **F-m8 (RT28):** Renew is allowed on a pact that ended from pending, before every member signed, so a pact that never ran emits PactRenewed — services/api/cotraining/domain/pact.py:402 — Confidence: 80/100. Refuse it (an `activated_at` or similar) or record in DECISIONS item 5 that it is deliberate.
- **F-m9 (RT33):** The pinned table pins Allow or the refusal reason, not an Allow's target status — services/api/tests/domain/test_state_machine_tables.py:148 — Confidence: 85/100. Per-machine tests cover targets; pinning them in the table closes the gap in one place.
- **F-m10 (RT34):** The seeded walk checks only that a refused state is unchanged, not that a Deny pair's reason is the declared one — services/api/tests/domain/test_state_machine_tables.py:186 — Confidence: 80/100.
- **F-m11 (RT38):** The last signer emits only PactActivated (which carries member_id and weekly_target), no PactSigned — services/api/cotraining/domain/pact.py:250 — Confidence: 80/100. Document that a projection folds both kinds.
- **F-m12 (RT41):** `fire_at` is hidden from repr only; `dataclasses.asdict` of the state still carries it — services/api/cotraining/domain/snap_moment.py:71 — Confidence: 80/100. A docstring line that the state is never serialised to a client (ADR-01) is enough here.
- **F-m13 (RT43):** necessity option: pact_week threads an unused Settings through decide and both apply functions — services/api/cotraining/domain/pact_week.py:109 — Confidence: 80/100. An option, not a verdict; keeping the uniform signature is defensible.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). team.lensFiles was empty for this external repository; the test lens reviewed the slice's test files anyway.
Findings log: written

Lead fact-checks, round 1: both REQUEST_CHANGES rows of the zero-context reviewer hold at their cited lines (RT1, RT2). The two second-opinion claims that RequestPause silently overwrites a pending request (RT22, RT23) are dismissed: DECISIONS item 8 records the replacement as decided, and a consent by the first requester is then consent to the partner's request, which is the rule. Second-opinion citations pact.py:262 (Resume) and snap_moment.py:131 pointed a few lines off; the claims hold at pact.py:307 and snap_moment.py:153, which the rows cite. No member raised a BLOCK.

Lead fact-checks, round 2: every round-1 row marked fixed was verified at its line in the reworked tree (see Re-review 2). RT25 holds: `_dispute` and `_approve` carry no time check while `_auto_approve` does. RT26 is dismissed: a processing asset reaches expired through ProcessingFailed then Expire (media_asset.py:214, :226), and the blob lifecycle rule deletes bytes at 90 days whatever the row says (ARCHITECTURE:300). RT27 is dismissed: a retried asset past its retention becomes ready with an `expires_at` already in the past (media_asset.py:156), so Expire is legal at once and retention is not bypassed. RT39 is dismissed: DECISIONS item 3 already records that the caller sets `ends_at`. RT40 is dismissed for the same reason as RT22 and RT23 (DECISIONS item 8). RT29, RT30 and RT31 restate RT19, RT8 and RT10. No member raised a BLOCK.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/planned_session.py:286 | Start and re-proof are accepted after day_ends_at, so a late Start beats MarkMissed and the session goes live, against AC-5.5 and AC-4.15
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/pact.py:340 | Renew on a terminal pact succeeds every time and emits a new PactRenewed with no state change, so a retried Renew can create duplicate pacts
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | lead | services/api/cotraining/domain/media_asset.py:225 | A failed media asset can never expire, so uploaded snap bytes escape the retention rule that applies to all assets
- RT4 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/media_asset.py:221 | The failed status and Retry extend SPEC 6A; they come from ARCHITECTURE and DECISIONS item 4
- RT5 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:101 | Decision 7 reads paused to completed as illegal; a documented interpretation David may want to confirm
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/planned_session.py:396 | Rescue accepts any missed session whatever its reason, including a twice-disputed one; undocumented and untested
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/state_machine.py:120 | Only the command time is checked for awareness; a naive state datetime raises TypeError in a guard
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/pact.py:245 | Activation compares a set size with a tuple size, so duplicate member ids would block activation; empty member lists are accepted
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/pact.py:272 | A same-member repeated RequestPause succeeds again and emits another PauseRequested
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/snap_moment.py:70 | fire_at is hidden from repr only; equality and generic serialisation still include it
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planned_session.py:366 | With a re-proof limit of zero the first dispute is labelled disputed_again, and the limit is not validated
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/domain/test_state_machine_tables.py:54 | The random walk would not catch an Allow that wrongly refuses; per-machine tests cover each Allow
- RT13 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/domain/test_pact.py:303 | Declared-refusal tests take expected reasons from the module RULES, so a wrong reason on an unpinned pair passes
- RT14 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_planned_session.py:356 | A swap of one Allow and one Deny is caught only by the per-transition tests
- RT15 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_state_machine_tables.py:100 | The random walk asserts only that more than one status was visited, not reachability of each status
- RT16 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/media_asset.py:225 | Expire is allowed only from ready, so a failed or stale pending asset never reaches expired
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/planned_session.py:316 | End with no started_at falls back to the command time and silently yields missed below minimum
- RT18 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/pact.py:307 | Resume with no member passes when paused_until is None; reachable only with an inconsistent state
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/pact.py:361 | Active plus Sign is refused already_signed even for a non-member, an imprecise reason for the later HTTP mapping
- RT20 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/tests/domain/test_state_machine_tables.py:48 | The table test uses each machine RULES as its oracle, so a changed entry passes unless a per-machine test pins it
- RT21 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/snap_moment.py:153 | A too_early refusal on Trigger reveals whether the secret fire_at has passed if it reaches a client
- RT22 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/pact.py:233 | A second RequestPause overwrites the pending requester; dismissed, DECISIONS item 8 records this as decided
- RT23 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/pact.py:262 | A second RequestPause silently replaces the first; dismissed, DECISIONS item 8 records this as decided
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/pact_week.py:158 | necessity: the unused settings parameter on the week decide exists only to keep the five signatures alike
- RT25 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planned_session.py:367 | Dispute and Approve have no verify-timeout bound, so after the timeout a Dispute races AutoApprove and the outcome depends on command order, against AC-5.3
- RT26 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | services/api/cotraining/domain/media_asset.py:216 | Processing plus Expire is illegal; dismissed, a stuck asset reaches expired through ProcessingFailed and the blob lifecycle deletes bytes at 90 days
- RT27 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/domain/media_asset.py:173 | Retry has no retention check; dismissed, a retried asset becomes ready with a past expiry and Expire is legal at once
- RT28 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/pact.py:402 | Renew is allowed on a pact that ended from pending before every member signed, so a pact that never ran emits PactRenewed
- RT29 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/pact.py:375 | Active plus Sign by a non-member is refused already_signed, not not_a_member; restates RT19
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/pact.py:250 | Activation compares a set size with a tuple size and member ids are never validated; restates RT8
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/snap_moment.py:71 | fire_at stays in generic serialisation of the state; restates RT10
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/planned_session.py:408 | Guards fall back to the command time when a state timestamp is None, hiding a bad hand-built state instead of raising
- RT33 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/domain/test_state_machine_tables.py:148 | The pair test and pinned table do not pin an Allow target status; only per-machine tests catch a wrong target
- RT34 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/domain/test_state_machine_tables.py:186 | The seeded walk checks a refused state is unchanged but not that a Deny pair gives its declared reason
- RT35 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/domain/pact_week.py:119 | Close from locked has no time guard and no test states that an early Close is accepted
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/planned_session.py:374 | A dispute with the re-proof used up goes straight to missed; the caller must pass the limit consistently
- RT37 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/snap_moment.py:167 | Capture with window_ends_at None falls back to the command time; defensive only, unreachable through Trigger
- RT38 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/pact.py:250 | The last signer emits only PactActivated, so a projection folding PactSigned alone misses that signer
- RT39 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/pact.py:327 | Complete is refused forever when ends_at is None; dismissed, DECISIONS item 3 already records that the caller sets ends_at
- RT40 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/pact.py:277 | A repeated RequestPause replaces the requester; dismissed, DECISIONS item 8 records this as decided
- RT41 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/snap_moment.py:71 | fire_at is hidden only from repr, so a generic serialiser of the state would carry the secret instant
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/media_asset.py:210 | Pending and processing assets have no direct expiry; a retention sweep must handle them outside the machine
- RT43 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/pact_week.py:109 | necessity: Settings is threaded through the week decide and apply functions but never used
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/snap_moment.py:43 | necessity: the TERMINAL sets are read only by the test samples, not by production code

## Re-review 2

Round 2 reviewed the reworked tree (changes log section Rework 2). Each round-1 finding was re-checked at its line:

- F-M1: `_start` and `_reproof` refuse `window_closed` when `cmd.at >= state.day_ends_at` (planned_session.py:294, :306); DECISIONS item 10 records it.
- F-M2: `_renew` refuses a non-member and a second Renew (pact.py:347-356); DECISIONS item 5 records it.
- F-M3: `(FAILED, EXPIRE)` is `Allow(_expire)` (media_asset.py:226); tests at test_media_asset.py:105, :112.
- F-m1 to F-m6: Rescue per reason tested (test_planned_session.py:339); the core checks every state datetime (state_machine.py:101-108); `PINNED` and `test_rules_match_the_pinned_table` (test_state_machine_tables.py:42, :118); Trigger documented server-only (snap_moment.py:8, :78); Resume with no `paused_until` refused (pact.py:313).

New in round 2: F-M4 (RT25), and six Minors (RT28, RT33, RT34, RT38, RT41, RT43).

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

Round 1 causes: three Majors, all guard-level gaps between a transition and a spec rule: Start and the re-proof were not bounded by the day end (AC-5.5, AC-4.15), Renew was repeatable, and a failed asset could not expire (SPEC 6A, F7). Round 2 cause: one Major, Dispute and Approve not bounded by the verify timeout (AC-5.3). The causes are not the same defect: every round-1 cause is fixed and verified. They are the same kind: a command that a timer command (MarkMissed, ExpireDispute, AutoApprove) should close off stays legal after the deadline, so two legal commands race. Round 1 fixed the instance it was shown and did not sweep the other timer pairs. A rework round should check every Allow that competes with a timer command for the same deadline, not just the one cited: in planned_session that is submitted + Approve and submitted + Dispute against AutoApprove; snap_moment and media_asset carry no such pair that I found.

## Lower-confidence notes (below report threshold)

- Renew carries no actor, so who may renew is undecided — services/api/cotraining/domain/pact.py:340 — Confidence: 60/100 — resolved in rework 2: Renew now takes member_id; kept for the record.
- DECISIONS.md may conflict textually with sibling W2 slices' sections at merge — docs/DECISIONS.md:94 — Confidence: 60/100 — named in the changes log; keep both sections.

## Documented Deviations (not findings)

- Allow.apply takes a third context argument and decide_by_table passes it — Rationale: the plan's two-argument shape cannot reach Settings or reproof_limit; the plan's Risks section names this mitigation.
- decide_by_table types rules as Mapping of Any — Rationale: Mapping is invariant in its key; no type ignore anywhere.
- expect() added to the core for command narrowing — Rationale: mypy strict and ruff S101.
- TERMINAL sets, event-kind enums and missed-reason enums exported per module; event names chosen where the plan named none — Rationale: one event per transition and the terminal test.
- Guards beyond the plan (End before start refused, Dispute by owner refused, repeated RequestPause replaces the requester) — recorded in DECISIONS items 8 and 10.
- Rework 2 additions (RefusalReason.ALREADY_RENEWED, PactState.renewed_at, Renew.member_id, state datetime check in the core) — recorded in DECISIONS items 5 and 13.
- STATUS.json not written — Rationale: the external repository has no delivery directory.

## Outstanding (not findings)

- The transition tables match SPEC 6A and BRIEF:252-259 — manual, pending David's reading (changes log, Manual verification).
- The public names suit dom-week-close-streak-verdict — manual, pending human verification.
- Q9 (auto-approval with missed snaps) is still David's; F-M4's guard is independent of it.

## Validation Re-run (if performed)

- `node scripts/check.mjs` in C:/dev/af-wt/dom-state-machines, round 2 — pass, exit 0, "check: all 14 steps ok (--fast)"; pytest 649 passed, scan clean, secret scan ok, mobile tests 79 passed.
- The negative controls were not re-run; the changes log records control 1 (removed refusal: 23 failed) and control 2 (changed reason: 1 failed, the pinned-table test), each restored with an equal sha256.

Plan coverage: every plan step 0.1 to 5.4 and the added Rework 2 row are marked [x] in the changes log with matching files. Research fidelity: research commit 50b18a6 equals the review commit, so no citation drift; the machines follow research's Selected Approach (table-driven, caller-supplied deadlines, settings by parameter). Conventions: the pure-domain rule holds (no clock, no random, no I/O; scan clean), no new dependency, settings.py untouched. Scope: only owned paths and docs/DECISIONS.md changed.

## Follow-Up Work

### Deferred from scope (planned)

- Settings keys for the re-proof limit, pact length and media retry bound — Source: DECISIONS items 2 to 4.
- Re-exports in domain/__init__.py — Source: DECISIONS item 12.

### Discovered during review (new)

- Sweep every Allow that competes with a timer command for one deadline (Failure analysis) — Reason: the same kind of race surfaced in both rounds, Severity: Major.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement dom-state-machines` (it reads this review log as its work list). F-M4 is one guard pair and its tests in planned_session.py plus DECISIONS item 10; the Minors F-m8 to F-m13 join the same round.
