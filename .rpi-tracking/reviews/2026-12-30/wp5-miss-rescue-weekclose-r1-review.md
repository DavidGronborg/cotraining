<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-miss-rescue-weekclose-r1 | agent: review:wp5-miss-rescue-weekclose-r1 -->
# Review: wp5-miss-rescue-weekclose, re-review round 1 (land-ready on main a961e6a)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp5-miss-rescue-weekclose-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp5-miss-rescue-weekclose-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp5-miss-rescue-weekclose-r1-research.md`
**Reviewed at commit:** a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7 (the slice staged in the index; worktree equals index)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The staged round-0 slice integrates with main a961e6a (W12b: admin metrics, the Analytics port, the recap screen). This round changed text, comments and one test assertion only; no code path, no analytics event, no migration value. Repo rules: the worktree's `CLAUDE.md` and `services/api/AGENTS.md`; the rpi skills were read in the platform repository.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Five checks:

1. Plan coverage: every step 1.1 to 3.5 is `[x]` in the changes log's `## Plan step status`, each with a matching file or recorded validation output.
2. Research fidelity: research commit and review commit are both a961e6a, so no drift. Citations spot-checked and holding: `services/api/cotraining/app/analytics.py:38-46` (closed `AnalyticsEvent`, six manual-loop names, none for completion or tick isolation); `services/api/alembic/versions/0012_pact_completion_grants.py:28-29` (`revision "0012"`, `down_revision "0010"`); `services/api/tests/db/support.py:41` (`HEAD_REVISION = "0012"`); the versions directory holds no 0011; `git diff a961e6a -- services/api/cotraining/app/analytics.py` is empty. The selected approach (text-and-comment pass, no event) is what was built.
3. Conventions: ruff check and format pass; DECISIONS edits stay inside the W12a section and follow the numbered-decision and named-follow-up convention.
4. Validation: the changes log records `node scripts/check.mjs` exit 0 ("all 18 steps ok") on retry 1 after a jest transform-cache EPERM in `apps/mobile` (no `apps/` file staged); the retry and the pre-run `ct_test_*` waits are logged. Re-run here: see Validation Re-run.
5. Scope: the staged file list has no path under `apps/`, `scripts/spikes/` or `infra/`; the plan's three deviations are documented and wording-only.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

No member raised a BLOCK. Every second-opinion claim was fact-checked against the code and holds. Two zero-context SUGGESTs are dismissed: each gap it names is covered by a test outside the six files that reviewer was given.

- RT1 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/tests/db/test_pact_completion_migration.py:36 | The full-column claim is guarded elsewhere: tests/db/test_grants.py compares the GRANTS matrix, which lists every pacts and pact_members column for ct_jobs, with the database
- RT2 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/alembic/versions/0012_pact_completion_grants.py:34 | Covered: tests/db/test_checkin_events.py runs complete_ended as ct_jobs on a real database, both the completion and the locked-week refusal
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_rescue_tick.py:299 | The beat helper runs check-in steps only; the tick wiring of completion after close_weeks is tested in tests/test_tick.py
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:616 | A database outage mid-loop gives one failure entry per due pact; harmless, class names only
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:131 | A pact whose week never turns terminal stays active with no failure counted; documented in DECISIONS W12a decisions 3 and 7
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0012_pact_completion_grants.py:29 | An unlanded branch adding a 0011 on 0010 would give two heads; a merge-order check, 0011 is unused by the task
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:132 | An unknown week status string would be counted as a failure each beat; a database constraint closes the status set
- RT8 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_pact_completion_migration.py:50 | The head test compares with the shared HEAD_REVISION, so it passes after 0013 lands; the privilege tests carry the proof
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:964 | Analytics correctly deferred: the closed catalogue names no completion or tick event; follow-up analytics-tick-transitions named
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/pact/commands.py:124 | A pact with a week stuck in planning never completes; recorded as a named follow-up
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/pact/commands.py:586 | A weeks_open refusal is caught in the due helper and returns False, so it is not counted as a failure; the RT5 round-0 assertion proves it
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/analytics.py:38 | The closed catalogue holds only the six manual-loop events, so emitting none is right
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0012_pact_completion_grants.py:27 | Grants match the pact update columns and the lock and member reads; the downgrade revokes only its own grants
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:963 | RT1 of the W12a union review is recorded only as a known interaction owned by wp7-triggers-nudges
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:94 | Tick-made misses record no session_missed analytics event; deferred as analytics-tick-transitions and documented
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:133 | A week whose lock is refused never turns terminal, so its pact is re-listed every beat; documented follow-up
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0012_pact_completion_grants.py:36 | The hosted apply of 0012 is the A10 migration step for David; until then a hosted beat logs failures with the error class

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The second opinion A citation `commands.py:586` points a few lines above the catch, which sits at `services/api/cotraining/app/pact/commands.py:589`; the claim itself holds — Confidence: 60/100 — a citation offset, not a defect.

## Documented Deviations (not findings)

- The RT5 comment sits on its own line above the assertion — Rationale: the trailing form exceeded ruff's line length 100 (changes log §Additional or Deviating Changes).
- DECISIONS W12a decision 3 wording ends the sentence before "The planning, check-in and completion steps share ..." — Rationale: readability, wording only.
- Steps 2.6 before 2.1 — Rationale: the plan requires the negative control on the index copy of `commands.py`.

## Outstanding (not findings)

- DECISIONS W12a decision 8 (RT1 known interaction, analytics follow-up) — manual criterion pending David's reading; the review read it and it says what the task asked.
- The hosted apply of 0012 is David's A10 migration step; nothing in this slice applies it.
- On a client repository the merge itself is an A10 action David accepts.

## Validation Re-run (if performed)

- `git diff --quiet` in the worktree (worktree equals index) — pass
- `uv run ruff check .` (services/api) — pass, "All checks passed!"
- `uv run ruff format --check .` (services/api) — pass, 286 files already formatted
- `uv run pytest tests/app/test_checkin_tick.py tests/app/test_rescue_tick.py tests/app/test_pact_commands.py tests/test_tick.py -q` — pass, 107 tests
- The full `node scripts/check.mjs` was not re-run here (about 8 minutes against the shared compose Postgres); the changes log's exit 0 on retry 1 stands as the evidence.

## Follow-Up Work

### Deferred from scope (planned)

- `analytics-tick-transitions`: product events for pact completion and the tick's machine transitions — Source: plan §Out of Scope, DECISIONS W12a decision 8
- RT1 of the W12a union review, the final week's `week_closed` reminder — Source: task; owned by `wp7-triggers-nudges`
- A terminal path for a week whose lock is refused, and `wp5-pause-freeze` — Source: DECISIONS W12a decisions 3, 5 and 7

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
