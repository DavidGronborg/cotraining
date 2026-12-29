<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: review:wp9-report-block-admin-r2 -->
# Review: wp9-report-block-admin-r2 (rework round 2 of wp9-report-block-admin)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-report-block-admin-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp9-report-block-admin-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp9-report-block-admin-r2-research.md`
**Reviewed at commit:** 09966081dc4bbc1d09c171593acfd3a3f0854799 (worktree C:/dev/af-wt/wp9-report-block-admin-r2, branch run/wp9-report-block-admin-r2, the slice staged and uncommitted)
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

All four Majors of the task are met and verified against the code: renew checks blocked_between over the current members before any write (pact/commands.py:512-518), the block ends every pending, active or paused pact the pair shares (pact/commands.py:449-464), the member store's subscriber clears the admin token on every step out of signed-in (apps/mobile/lib/auth/session.ts:330-336), and block then report resolves for the blocker on both the profile and session paths (trust/commands.py:72-125). The named Minors are fixed with tests and recorded in DECISIONS W10 as rework round 2 (decisions 17 to 20). The lock-order argument of decision 17 holds on reading: a Start locks its week and then reads the pact unlocked (checkin/commands.py:261-273), while the block locks pacts in id order and then the ended pacts' locked weeks (planning.py:78-81) before reading live sessions. The repository check passed again in this review (exit 0, 18 steps). Three Minors remain; none blocks the gate.

Skill provenance: rpi-review 1.0.8 1e94c1dec59a and rpi-conventions 1.1.13 67c025802547, read from the platform (C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/); both headers equal SKILLS.lock.json. The project and the preloaded rpi-conventions copies carry the same header.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** The blocked person cannot report the blocker's profile, though DECISIONS 19 says they report through the ordinary path — services/api/cotraining/app/trust/commands.py:81-87 — Confidence: 90/100
  - Why: zero-context reviewer, confirmed by the lead. After A blocks B, B is still a current member of the ended pact, but _profile_pact needs the target to be a current member (find_membership filters left_at IS NULL, adapters/db/pacts.py:84-87) and find_block looks only for B's own block row on A. So B's profile report on A answers 404 unless the two still share a completed pact. On mobile the partner row reads present members only (features/pact/queries.ts:80), so B sees no Report either. The end-to-end behaviour is consistent; the record is not: decision 19's last sentence holds for sessions, not for the profile. The task's item 4 names the blocker's path ("block then report"), which works. The lead files this at Minor; the second-opinion B NOTE (RT17) reads the same asymmetry.
  - Recommended action: correct decision 19 to say the blocked person cannot report the blocker's profile, and name it as a choice for David (a member blocked first, or a partner who left, can escape a profile report). Fix in the next pass or take it at the gate.
- **F-m2 (RT2):** Two releases of one hold through two reports on the same target can both pass — services/api/cotraining/adapters/db/trust.py:110-112 — Confidence: 80/100
  - Why: zero-context reviewer, confirmed. release_hold locks the report row, not the hold; active_hold reads without FOR UPDATE and the UPDATE has no released_at IS NULL guard. Two reports on one target share the hold, so two concurrent releases each write a legal_hold_released event and the second overwrites released_at and released_by. One admin today, so rare.
  - Recommended action: add AND released_at IS NULL with a row-count check (answer no_hold on zero), or lock the hold row.
- **F-m3 (RT9):** A screen-test title claims the row says so for a gone report, but the test asserts only that the row vanished — apps/mobile/features/admin/AdminReportsScreen.test.tsx:215 — Confidence: 95/100
  - Why: test lens, confirmed. The separate case at line 239 covers the command-error line.
  - Recommended action: rename the title to what it pins.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, not the implementer's tier; implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 209.5, pinned always) ran; security dropped (score 0, reason: no critical path). The lead read the admin, hold and block paths for security and found nothing beyond the rows below.
Findings log: written

Fact-check. No member raised a BLOCK. The zero-context REQUEST_CHANGES (RT1) holds against the code and is filed at SUGGEST: the task's block-then-report item is the blocker's path, which works, and the gap is a wrong sentence in DECISIONS 19 plus a policy choice. RT3 is dismissed: EndForPact is unconditional from live (domain/planned_session.py:453-456) and the block reads live sessions only, so the refusal branch cannot fire. RT6 is dismissed: queue paging is a follow-up the task names and decision 10 records. RT7 is kept as a NOTE: the one-tap release is a design choice with an event trail, not a defect. RT12 is dismissed: a member row in a pact the two shared plus the reporter's block is exactly the rule decision 19 states. The remaining NOTE rows hold as written.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:81 | After A blocks B, the profile report of B on A answers 404, while DECISIONS 19 says the blocked person reports through the ordinary path
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/trust.py:110 | Two concurrent releases of one hold via two reports can both pass, writing two release events and overwriting released_at
- RT3 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:482 | A refused EndForPact would roll back the whole block; dismissed because EndForPact is unconditional from live
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:473 | A missing planning view for an ended pact leaves its live sessions live with no trace; likely unreachable
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:157 | The file docstring and decision 20 say a duplicate never answers 404, but two lost passes still raise the 404
- RT6 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/trust.py:56 | The admin queue reads every report without paging; dismissed as the named follow-up of the task and decision 10
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/admin/AdminReportsScreen.tsx:288 | Releasing a legal hold is one tap with no confirmation; a design choice with an event trail
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/admin/AdminReportsScreen.tsx:241 | The row effect that hands up a sign-out can no longer fire, since a command error never maps to signed-out
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/admin/AdminReportsScreen.test.tsx:215 | The gone-report test title says the row says so, but it asserts only that the row vanished and the token stays
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0009_reports_blocks.py:80 | Migration 0009 was edited in place; a dev database already at 0009 needs a downgrade and upgrade, as the changes log says
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/pact/commands.py:436 | Shared-pact membership is re-read under the id-ordered pact locks, which cover it
- RT12 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/trust/commands.py:93 | A reporter who left a pact and later blocked its owner may report that pact's sessions; dismissed as the rule decision 19 states
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/admin/AdminReportsScreen.tsx:133 | A command 404 from an expired admin token signs out one queue read later, as decision 13 records
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/pact/commands.py:445 | No lock-order cycle between Start and block on reading; only a database concurrency test would prove the race
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:487 | user_blocked is the only event for sessions a block ends; a future replay consumer must read ended_session_ids
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:302 | A pact_ended miss cannot be rescued only because require_open refuses an ended pact, not because of its reason
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:76 | Block then report works only for the blocker; keep the asymmetry in DECISIONS
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/admin.ts:109 | A lost claim signs out only through the queue re-read the command settle triggers; intended and tested
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:165 | necessity: the duplicate path's second pass covers a narrow race and could give way to a plain receipt-or-404

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- The Start-versus-block race is argued from lock order and pinned by a fake that records call order (test_a_block_locks_pacts_in_id_order_and_open_weeks_before_reading_live_sessions), not by a two-connection database test — services/api/cotraining/app/pact/commands.py:470 — Confidence: 60/100 — the reasoning holds on reading; no run proves the interleaving.

## Documented Deviations (not findings)

- Step 3.2 uses two active pacts with live sessions plus a paused, a pending and a completed pact, because a paused pact cannot hold a live session — Rationale: the plan's setup is unreachable through the commands (changes log, Additional or Deviating Changes).
- Step 3.2 sets P0 to completed by writing the fake's row — Rationale: one clock for the multi-pact setup; the renew test completes through complete_due.
- Step 5.4 is split into three screen cases — Rationale: useMutation exposes the error only after onSettled's queue re-read.
- tests/db/test_trust_events.py duplicate case moved to the same reason (Step 3.7a) — Rationale: amended decision 3; the full suite caught it.
- The _LIVE_OF comment in adapters/db/planning.py corrected — Rationale: ct_api may lock pact_weeks (revision 0005).
- ReportRow keeps its signed-out effect though it cannot fire (RT8) — Rationale: smallest change.

## Outstanding (not findings)

- The changes log's three manual checks (negative-control table, DECISIONS hunks inside W10 only, nothing under scripts/spikes/ or infra/ and no 0010) are pending human verification. The lead spot-checked them: the DECISIONS diff adds lines only inside W10, the staged paths include nothing under scripts/spikes/ or infra/, and no 0010 revision exists in the worktree.
- No negative control for the session.test.ts afterEach (F-m18 of the earlier review): reasoned in the changes log as test hygiene; accepted.
- Open for David: whether a member may hold more than one running pact (W5 decision 9); hold on a closed report (decision 20, allowed); the report path of a blocked person or a partner who left (F-m1).

## Validation Re-run (if performed)

- `node scripts/check.mjs` in C:/dev/af-wt/wp9-report-block-admin-r2 with the slice staged — pass, exit 0: all 18 steps ok (--fast); pytest 1966 passed; mobile 91 suites, 1425 tests passed; secret scan, ruff, ruff format, mypy, scan, contracts, mobile lint and typecheck, web steps and infra verify ok. No SQLSTATE XX000 in this run. The working tree was unchanged after the run.

## Follow-Up Work

### Deferred from scope (planned)

- Admin queue paging; getReport's caller; the Google admin path as device behaviour; erasure reading legal_hold through a port (wp9-erasure-export-retention-r2, migration 0010) — Source: task and plan Out of Scope; DECISIONS W10 follow-ups.

### Discovered during review (new)

- Decide and record whether a blocked person, or a partner who left, may report the other's profile — Reason: F-m1, a harasser who blocks first escapes a profile report, Severity: Minor.
- Guard the hold release with released_at IS NULL — Reason: F-m2, Severity: Minor.
- A two-connection database test of Start racing a block — Reason: the lock-order argument is unproven by a run, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
