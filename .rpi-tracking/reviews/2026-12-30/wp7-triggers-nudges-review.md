<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: review:wp7-triggers-nudges -->
# Review: wp7-triggers-nudges (full trigger table, quiet-hours wiring, nudges and call-outs, outbox only)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp7-triggers-nudges-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp7-triggers-nudges-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 plus the staged slice (47 paths, uncommitted, nothing unstaged), worktree C:/dev/af-wt/wp7-triggers-nudges of C:/dev/cotraining
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 8

Round 2. Both round-1 majors are fixed and verified. The tick no longer enqueues a `hold` reminder that quiet hours would release at or after its catch-up bound (F-M1, RT1, fixed). `node scripts/check.mjs` exited 0 with the slice staged: the implementer recorded it, and this review ran it again and got exit 0, all 18 steps ok, pytest 2289 passed (F-M2, RT2, fixed). F-m1, F-m4 and F-m6 are also fixed. The open minors are options and named follow-ups. None of them stops the merge.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

- None.

### Major

- None open. F-M1 (RT1) and F-M2 (RT2) are fixed: see Re-review 2.

### Minor

- **F-m2 (RT4):** `partner_nudges` has no retention rule — `services/api/alembic/versions/0013_partner_nudges.py:47` — Confidence: 80/100 — not built in round 2. It is a named follow-up in DECISIONS W12a item 16 and needs a retention period from David (VERIFY).
- **F-m3 (RT5, also RT36):** Received nudges and call-outs are not in the data export — `services/api/cotraining/app/erasure/model.py:138` — Confidence: 80/100 — a named follow-up in DECISIONS item 16, following the precedent for `reports` and `blocks`. VERIFY (David).
- **F-m5 (RT7, also RT30 and RT32):** The `TriggerRule` fields `opt_out_allowed`, and also `recipient` and `timing`, have no production reader — `services/api/cotraining/domain/notify.py:96` — Confidence: 95/100 — a necessity option. They are kept on purpose for the opt-out follow-up (DECISIONS item 16).
- **F-m7 (RT19):** The tick does not read the table's recipients — `services/api/cotraining/domain/notify.py:95` — Confidence: 90/100 — the steps hard-code who receives each push (`_SESSION_STEPS`), so `POLICY.recipient` can drift from behaviour while the table test still passes.
- **F-m8 (RT20):** The in-file negative control is tautological — `services/api/tests/app/test_notify_policy_table.py:97` — Confidence: 95/100 — it builds its own partial dict and checks a set difference on it, so it passes whatever `POLICY` holds. The real proof is the patch control recorded in the changes log (one `POLICY` row removed made the test fail).
- **F-m9 (RT26):** The concurrent-nudge test has no recorded negative control — `services/api/tests/db/test_notify_events.py:265` — Confidence: 85/100 — nothing shows that it fails with `lock_pact` removed.
- **F-m10 (RT29, also RT10 and RT22):** `week_closed` scans every week of every active pact on each beat — `services/api/cotraining/app/notify/tick.py:437` — Confidence: 90/100 — fine at beta scale; narrow the read to weeks closed recently.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer: opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran on round 2. STAGE-INPUT gave it an empty lensFiles list, so it reviewed the slice's test files in team.files. The lead checked the round-2 tests as well: the F-M1 fake test, its database twin and three domain tests, the day_ending tests, and the concurrent-nudge test. The negative controls for F-M1 and F-m1 are recorded, with matching hashes after restore. Dropped: security (score 0, no critical path).
Findings log: written

Round 2 keeps rows RT1 to RT18 as they were and changes only their status. RT1, RT2, RT3, RT6 and RT8 are fixed, each checked against the round-2 code or by a rerun. Rows RT19 to RT38 are this round's member findings. The lead fact-checked each one against the code, and none was dismissed. Several repeat earlier rows and say so. The second opinions raised no BLOCK, and neither did any other member.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/notify.py:178 | A hold reminder due inside quiet hours is released at 07:00 past its catch-up bound, so a 05:30 slot_starting for a 06:00 slot goes out after the slot
- RT2 | REQUEST_CHANGES | fixed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-changes.md:226 | check.mjs never exited 0 with the slice staged; five runs failed only on the shared-Postgres concurrent-run signature
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/notify.py:201 | day_ending is due at 20:00 whatever the slot time, so a session planned at 20:30 or later gets the push before its slot starts
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0013_partner_nudges.py:47 | partner_nudges has no retention rule, so who-nudged-whom rows are kept forever though the limits need only today and the session
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/model.py:138 | partner_nudges is not in the data export; received nudges and call-outs are not exported, as for reports and blocks
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/service.py:121 | The nudge limit relies on the pact row lock, but no database test sends two nudges at once to prove it
- RT7 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/notify.py:96 | necessity: TriggerRule.opt_out_allowed is read only by a test; no production code consumes it yet
- RT8 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/notify.py:261 | necessity: call_out_allowed has no production caller; the service uses call_out_refusal
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:221 | An unexpected exception from one reminder aborts the rest of that step for the beat; only whole steps are isolated
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:421 | week_closed scans every historical week of each active pact each beat, and a final week of an ended pact gets no summary push
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/nudges.py:82 | The 409 description of the nudge route omits not_a_partner, which the service raises for a pact with no other member
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/service.py:133 | A call-out on a missed, submitted or disputed session answers call_out_not_unlocked, which reads as not yet rather than no longer
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-changes.md:186 | Step 7.1 is marked open: no full check.mjs exit 0 was recorded; same cause as RT2
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0013_partner_nudges.py:78 | Grants follow 0008 and 0009 and match the grants.py matrix and the erasure map entry
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/outbox.py:274 | The silent flag reaches PushMessage only on the drain path, where no real PushSender is wired
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/ports.py:411 | Copy rotation reads count_kind and retention prunes delivered rows, so the variant can repeat; rotation only, never a limit
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0013_partner_nudges.py:36 | ct_jobs and ct_erasure get no grant on partner_nudges, so erasure only pseudonymises the user keys, as documented
- RT18 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-changes.md:79 | The baseline check failed on a mobile jest timeout in a file the slice does not touch; pre-existing and recorded
- RT19 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/notify.py:95 | No production code reads TriggerRule recipient or timing; the tick hard-codes recipients, so the table can drift from behaviour while its test passes
- RT20 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_notify_policy_table.py:97 | The in-file negative control asserts a set difference on its own partial dict, so it passes whatever POLICY holds
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_notify_policy_table.py:108 | The producer-test check proves only that the named test function exists, not that it asserts the trigger timing and recipient
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:437 | week_closed reads every week of every active pact on each beat; same as RT10
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:436 | week_closed runs only for active pacts, so the final week of an ended pact gets no push; same as RT10, unreachable while the tick completes no pact
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0013_partner_nudges.py:39 | down_revision is 0010 while siblings hold 0011 and 0012; the landing order re-points it, as the task and the file say
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/service.py:107 | Copy rotation index reads count_kind outside any lock over pruned rows, so variants can repeat; same as RT16
- RT26 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_notify_events.py:265 | The concurrent-nudge test has no recorded negative control showing it fails with the pact row lock removed
- RT27 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_nudge_migration.py:126 | The downgrade target is the literal 0010; deriving it from the revision module would keep the test local after the landing re-point
- RT28 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_notify_events.py:136 | The past-bound database twin covers slot_starting and partner_due only; rescue_expiring relies on the shared enqueue guard
- RT29 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/notify/tick.py:437 | week_closed loads every week of every active pact on each beat; narrow the read to recently closed weeks; same as RT10
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/notify.py:98 | opt_out_allowed is declared per trigger but read by no production code; same as RT7, kept for the opt-out follow-up
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/outbox.py:274 | The silent flag reaches only the stub sender; wp7-push-client must map it to a no-sound push; same as RT15
- RT32 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/notify.py:107 | necessity: opt_out_allowed and the Recipient and Timing fields have no production reader; keep for the opt-out slice or drop; same as RT7 and RT19
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/notify.py:296 | necessity: may_send_snap_now is defined and tested but called by nothing, which the task allows for the unwired snap triggers
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/outbox.py:46 | Copy rotation reads count_kind over rows retention prunes, so the variant can repeat; same as RT16
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/notify/tick.py:116 | _attempt swallows only the planning refusals; another exception aborts the step and the candidate repeats each beat; same as RT9
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:106 | The data export reads no partner_nudges rows; sent nudges appear only as events; same as RT5
- RT37 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-changes.md:166 | Manual criteria on schedule numbers and follow-up owners are pending human verification and are not self-certified
- RT38 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-changes.md:257 | The round-2 deviations are documented in the changes log, so they are not unmet requirements

## Re-review 2

Round 2 of the stage reviewed the tree after the rework of the round-1 log. The tree had 47 paths staged and nothing unstaged.

- **F-M1 (RT1), fixed.** `Window.sendable_at` (`services/api/cotraining/domain/notify.py:157-170`) runs `release_at` with the recipient's zone and the trigger's quiet policy. It refuses when the release lands at or after `late_after`. `NotifyTick._enqueue` checks it before writing anything (`services/api/cotraining/app/notify/tick.py:144-145`) and raises `not_due`, which `_attempt` swallows. `window` is a required keyword and mypy strict passes, so every caller supplies it. Tests: a fake test, a database twin (`services/api/tests/db/test_notify_events.py:136`) and domain tests at `services/api/tests/domain/test_notify.py:131-152`. A recorded negative control shows the fake test fails when the guard is removed. A window that opens in quiet hours but runs past 07:00 is still enqueued and held, which is the intended behaviour.
- **F-M2 (RT2), fixed.** The changes log records run 4 at exit 0. This review ran `node scripts/check.mjs` in the worktree again: exit 0, `check: all 18 steps ok (--fast)`, pytest 2289 passed, mobile 92 suites passed. The run left no new file in the tree.
- **F-m1 (RT3), fixed.** `day_ending_window` now falls due at the later of 20:00 and the slot start (`notify.py:218-227`). The record has no slot end, so the slot start is the documented substitute (changes log, Additional or Deviating Changes).
- **F-m4 (RT6), fixed.** `test_concurrent_nudges_never_pass_the_daily_limit_as_ct_api` (`test_notify_events.py:265`) sends one nudge more than the limit through `asyncio.gather`. Exactly the limit gets through, and one nudge is refused. It has no negative control, which is RT26.
- **F-m6 (RT8), fixed.** `call_out_allowed` is gone from the code. A grep finds no reference to it under `cotraining` or `tests`.
- **F-m2, F-m3, F-m5 (RT4, RT5, RT7)** still hold. DECISIONS W12a item 16 decides them as follow-ups or as kept on purpose, and the retention and export items go to David to VERIFY. They are minors and do not stop the merge.
- The five checks on round 2: every plan step and rework row is marked `[x]` in the log. The round-2 deviations are documented. No scope creep: no path outside the 47, and nothing in `apps/`, `infra/`, `scripts/spikes/` or any lockfile. Validation passed.

### Re-review 2 status

✅ Complete

## Lower-confidence notes (below report threshold)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- `app/events.py` gains `_HandlerView.nudges` — Rationale: a handler reaches the unit of work only through the view (changes log, Additional or Deviating Changes).
- `tests/db/test_checkin_events.py` outbox count 6 to 8 — Rationale: Start now enqueues `session_started`.
- `build_notify_tick` tests in `tests/test_tick.py` rather than `tests/test_composition.py` — Rationale: its siblings are tested there.
- `PERSONAL_DATA_MAP["partner_nudges"]` names `sender_id`, `recipient_id`, `kind` rather than `pact_id`, `session_id` — Rationale: the coverage guard's own rules.
- `call_out_refusal` replaces the planned boolean, and `call_out_allowed` was removed in round 2. `may_send_snap_now` takes no `moment_id` — Rationale: the 409 needs the code, and the dedupe key handles the moment.
- `NudgeService.nudge` takes the pact's row lock — Rationale: AC-7.4 under concurrency.
- `session_started` rotates via a `rotate` flag on `push` — Rationale: W7 producers keep variant 0.
- Call-out refuses a rescue row; `verification_pending` occasion carries the re-proof count — Rationale: a rescue has no slot; a re-proof needs its own pair.
- `quiet_hours.py` edited before its tests were written — Rationale: recorded for honesty against AGENTS.md.
- Round 2: `day_ending_window` is due at the slot start rather than the slot end — Rationale: `PlannedSessionRecord` has no slot end.
- Round 2: `NotifyTick._enqueue` takes a `window` keyword — Rationale: the bound check needs the caller's window.

## Outstanding (not findings)

- Manual: check the proposed numbers and policy rows against BRIEF:337-352 and SPEC:327-341 — pending David (changes log, Manual verification).
- Manual: check the follow-up owners named in DECISIONS items 3, 13, 14 and 15 against WAVE-PLAN — pending David.
- Manual: the VERIFY items 4, 11, 13 and 16 in DECISIONS — pending David. Item 16 asks for the `partner_nudges` retention period and the export scope.
- Landing: migration 0013's `down_revision` and `HEAD_REVISION` follow the W12a landing order. The settings count of 101 moves with the siblings. `test_nudge_migration.py`'s literal 0010 downgrade target (RT27) must follow the re-point.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (slice staged) — pass: exit 0, all 18 steps ok, pytest 2289 passed in 388 s.
- `uv run pytest -q tests/domain tests/app tests/test_tick.py tests/http tests/test_settings.py` — pass.
- `uv run ruff check cotraining tests` — pass; `uv run mypy cotraining tests` — pass (264 files).
- `uv run pytest -q tests/db/test_notify_events.py tests/db/test_nudge_store.py tests/db/test_nudge_migration.py` — pass (22).
- The research commit equals the review base (ea24027), so citations have not drifted.

## Follow-Up Work

### Deferred from scope (planned)

- `snap_now` and `partner_live_snap` producers (moment and media jobs after the WP4 gate) — Source: plan Out of Scope
- `chat_message`, `reaction` and the timeline row of a nudge (`wp4b-pair-chat-api`) — Source: plan Out of Scope
- Per-category opt-out store and screen; `wp7-push-client` (map `PushMessage.silent`); `wp7-device-delivery` (AC-7.5, the 120-character cap) — Source: plan Out of Scope

### Discovered during review (new)

- Rotation for the five producers already on main is still at variant 0 — Reason: plan Open Decision 9, Severity: Minor (named one-line follow-ups)
- A retention rule for `partner_nudges`, and the nudge and call-out rows in the data export — Reason: RT4 and RT5, DECISIONS item 16, Severity: Minor
- Have the tick read the table's recipients, or test them against the steps, and replace the tautological in-file negative control — Reason: RT19 and RT20, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
