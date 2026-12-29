<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: review:wp10-runbook-release-config-r4 -->
# Review: wp10-runbook-release-config, re-review round 4 (confirm on main 15ae3bd)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp10-runbook-release-config-r4-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp10-runbook-release-config-r4-changes.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp10-runbook-release-config-r4-research.md`
**Reviewed at commit:** 15ae3bd6383f59107d149eea39f456f2dcec6299 (worktree C:/dev/af-wt/wp10-runbook-release-config-r4, branch run/wp10-runbook-release-config-r4, rounds 1 to 3 staged, round 4 unstaged)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Round 4 does what the task asks. Main's only change since round 3's base 94c4633 is 15ae3bd, which edits `docs/spikes/S-2.md` alone (1+/1-); the slice does not stage that file, and no staged slice file overlaps it. The round's only edit is DECISIONS item 9, one line (`docs/DECISIONS.md:795`). No file under `services/`, `apps/` code or `scripts/spikes/` changed in this round. `node scripts/check.mjs` exits 0 with the slice staged, re-run by this review (DB tests skipped by port, as in round 3). The one Minor is a wording drift that 15ae3bd causes in the RUNBOOK; it does not block landing.

Rules were taken from the worktree's `CLAUDE.md` and AGENTS.md files (cotraining). The rpi-review skill (1.0.8 | 1e94c1dec59a) and rpi-conventions (1.1.13 | 67c025802547) were read in the platform checkout and equal the platform `SKILLS.lock.json`. No Agent tool was available; every check ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** The RUNBOOK says spike S-2 "has not run", and DECISIONS item 9 says the RUNBOOK's S-2 lines stay true; on main 15ae3bd, `docs/spikes/S-2.md` precondition 3 records a first hosted run on 2026-12-28 that stopped in trial 1 — `docs/RUNBOOK.md:55`, `docs/DECISIONS.md:795` — Confidence: 80/100
  - Why: check #2 (research fidelity, the commit moved). The research and the plan judged both S-2 lines true. Line 85 ("The cold-start time after idle (spike S-2)") stays true, and so does the point of line 55: nothing is measured. Only the words "has not run" are now inexact. The fidelity member raised it as a NOTE; verified against the 15ae3bd diff.
  - Recommended action: at the next touch of `docs/RUNBOOK.md` (the erasure integration round already edits its open items for union F-m2), write "is not measured: its first hosted run stopped in trial 1". Not an integration defect that stops this landing: no claim the operator acts on changes.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 0, pinned always), ran with an empty lensFiles list and no findings; security dropped (no critical path)
Findings log: written

The fidelity member marked the check.mjs requirement unmet only because its role cannot run commands; this review ran it (exit 0, below). Every second-opinion claim was fact-checked: 15ae3bd touches only `docs/spikes/S-2.md` (git diff --stat 94c4633 15ae3bd), item 9 states item 8's landing assumption, and the erasure follow-ups remain open. All held. No member raised a BLOCK.

- RT1 | SUGGEST | confirmed | - | af-crosscheck | fidelity | docs/RUNBOOK.md:55 | RUNBOOK says S-2 has not run, but main 15ae3bd records a first hosted run stopped in trial 1; nothing is measured, so only the wording drifts, and item 9 claims the S-2 lines stay true
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:795 | Item 9 says no other file changed without naming the comparison point, and its future-tense updates line can read as done; the meaning is round 4 versus round 3, wording only
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:794 | Item 8 and item 9 rest on wp9-report-block-admin landing in the same wave with no commit cited; the landing order is the wave lander's, and the union review checks the pair
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:787 | Item 1 lists the autoIncrement test check that rework round 2 added, mixing rounds in one item; reviewed in round 2, wording and history only
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:789 | Item 3 does not name which config error text points to RELEASE-IOS.md or which decisions cite its step numbers; wording only, from round 1
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:795 | Item 9 relies on wp9-report-block-admin landing beside this slice, as item 8 does; the condition is stated and the landing order is the wave lander's
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:795 | Item 9 matches commit 15ae3bd, which touches only docs/spikes/S-2.md; verified by this review with git diff --stat
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:794 | The STORE-METADATA deletion lines and the RUNBOOK erasure open items still await the erasure integration round (union F-m1, F-m2)

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Item 9's wording ("No other file changed"; "updates" in the present tense) — `docs/DECISIONS.md:795` — Confidence: 60/100 — read with the item's first sentence it means round 4 against round 3; RT2.
- Round 3's two Minors (STORE-METADATA Status list and UGC VERIFY row) — `docs/STORE-METADATA.md:7`, `:184` — Confidence: 60/100 — carried from round 3 unchanged, deferred to the next touch by the plan.

## Documented Deviations (not findings)

- `check.mjs` run directly with `COTRAINING_TEST_DB_PORT=4799` after `npm ci`, not first as a plain run — Rationale: research had recorded the plain run's `tests/db/` red (`ct_owner` password, SQLSTATE XX000) identically on main 15ae3bd, and the shared compose Postgres serves one DB-test run at a time (changes log §Additional or Deviating Changes).
- `check.mjs` run twice by Implement; run 1 failed once on a Jest 5 s timeout in `apps/mobile/components/PactBand.test.tsx`, outside the slice — Rationale: load, not an assertion; run 2 on the unchanged tree passed. This review's run passed too (1368/1368 mobile tests).

## Outstanding (not findings)

- `check.mjs` with the DB tests on, against a clean compose Postgres, once before landing — from changes log §Manual verification (pending human).
- The docs' statements about wp9-report-block-admin against the sibling r4 tree — this review spot-checked them read only: `C:/dev/af-wt/wp9-report-block-admin-r4` is at 15ae3bd, `report_review_hours: int = 24` (`services/api/cotraining/settings.py:167`) and admin sign-in answers 404 with `COTRAINING_ADMIN_SUBJECTS` unset (`services/api/cotraining/adapters/auth/config.py:117`), matching `docs/RUNBOOK.md:74`. The full pair check is the union review's.
- `PactBand.test.tsx` timeout: watch on main; a second case is a flake-fix slice.
- wp10's VERIFY (David) table in `docs/STORE-METADATA.md`, carried from rounds 1 to 3.

## Validation Re-run (if performed)

- `git -C C:/dev/af-wt/wp10-runbook-release-config-r4 rev-parse HEAD` — pass (15ae3bd6383f59107d149eea39f456f2dcec6299)
- `git diff --stat 94c4633 15ae3bd` — pass (`docs/spikes/S-2.md` only)
- `git status --short` and `git diff --stat` — pass (staged: the nine slice files and rounds 1 to 3 tracking files; unstaged: `docs/DECISIONS.md` one line; untracked: the r4 tracking files only)
- `COTRAINING_TEST_DB_PORT=4799 node scripts/check.mjs` — pass, exit 0, "check: all 18 steps ok (--fast)"; pytest 1658 passed, 208 skipped; mobile test 1368/1368; no file left changed by the run

## Follow-Up Work

### Deferred from scope (planned)

- Union F-m1 (STORE-METADATA deletion lines) and F-m2 (RUNBOOK hosted erasure login) — Source: plan §Out of Scope; the erasure integration round.
- Round 3's two Minors (`docs/STORE-METADATA.md:7`, `:184`) — Source: plan §Out of Scope.

### Discovered during review (new)

- F-m1: refresh the RUNBOOK's S-2 wording at its next touch — Reason: main 15ae3bd recorded a first hosted S-2 run, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
