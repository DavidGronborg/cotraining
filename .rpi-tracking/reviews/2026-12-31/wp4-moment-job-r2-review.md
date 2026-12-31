<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-moment-job-r2 | agent: review:wp4-moment-job-r2 -->
# Review: wp4-moment-job-r2 (integration round 2 of the moment job, E4-5; W15j)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-moment-job-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-moment-job-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-r2-research.md`
**Reviewed at commit:** 9d8cb16d86e63f5e49c59c197b3bf423848cb837 (round 1 and round 2 staged on top, uncommitted)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Skill texts loaded: rpi-review 1.0.8 | 1e94c1dec59a and rpi-conventions 1.1.13 | 67c025802547 (project copy and preloaded copy carry the same header), read in the platform checkout; both equal `SKILLS.lock.json`. Repository rules: `C:/dev/af-wt/wp4-moment-job-r2/CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`. No Agent tool is held; the five checks ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT7):** the in-memory `UnfiredMoments.any_due` still counts an ended session's moment, while its docstring says it answers as `SqlMomentJobStore`, which since RT36 does not — `services/api/tests/app/test_moment_service.py:503` — Confidence: 90/100
  - Why: check #2/#3 (fidelity of the fake to the adapter it stands for); raised by the test lens, verified by reading :487-504 against `moment_jobs.py:50-52`.
  - Recommended action: filter `session_ended_at is None` in the fake's `any_due`, or say in its docstring that it does not mirror RT36 (check `test_an_ended_session_moment_starts_exactly_one_execution`, which relies on the fake's ring).
- **F-m2 (RT8):** the `MomentJobStore.any_due` port docstring still says "whether `due_moments` would return any moment"; since RT36 the adapter ignores ended sessions — `services/api/cotraining/app/ports.py:878` — Confidence: 95/100
  - Why: check #3; the contract text no longer matches what `tests/db/test_moment_job_store.py:186` now pins.
  - Recommended action: one docstring line.
- **F-m3 (RT2):** `BreaksAfter` fails every due read once `tail` has fired, not only the relay's closing read, so the RT31 test cannot tell the relay read's guard from the loop re-read's guard — `services/api/tests/app/test_moment_service.py:968` — Confidence: 85/100
  - Why: check #4 (test precision); raised by the zero-context reviewer, echoed by the test lens (RT9) and fidelity (RT12). The changes log documents it as a deviation; the assertions (`relayed == 0`, no ring, class names only) still show the pass survives a failing relay read.
  - Recommended action: fail only reads whose window starts at or after the deadline, and assert one failure comes from the relay.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Fact-checks: every member's citation was opened. Corrected citations: zero-context's BreaksAfter line (916 to 968), its noqa line (362 to 153; the file has 199 lines), and the VirtualTime yield loop (70 to 73). No BLOCK was raised. The zero-context REQUEST_CHANGES (RT1) holds as an observation but is graded NOTE: the same shape is main's own tick job (`jobs/tick.py` main at 9d8cb16:306 wires outside its guard), it was in round 1's reviewed tree, and round 2 did not touch it. Second opinion B's necessity note (RT19) is dismissed: `moment_wake_lead_seconds` predates this slice (main 9d8cb16 `settings.py:104`), so it is not code this change added.

- RT1 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/moment.py:59 | A failure while wiring the pass escapes the class-name-only guard as a full traceback; same shape as the tick job on main and round 1, follow-up for both jobs
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_moment_service.py:968 | BreaksAfter fails every due read after tail fires, so the RT31 test cannot single out the relay read guard; fail only the post-deadline read
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_moment_service.py:73 | VirtualTime yields a fixed 20 times before advancing the clock; deterministic, round 1 code, a deeper await chain could shift a trigger instant
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_moment_job_store.py:153 | The SLF001 noqa sits on the closing line and SLF is not a selected ruff rule, so it does nothing; harmless
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/moment_jobs.py:40 | A moment that falls out of the catch-up window before any execution starts is never read again and gets no missed record; worth a DECISIONS line or counter
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/moment.py:48 | With a database the heartbeat is written once per pass and not refreshed; fine while nothing hosted reads its age
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_moment_service.py:503 | The UnfiredMoments fake any_due still counts ended-session moments, unlike the SQL adapter after RT36, while its docstring says it mirrors the adapter
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/ports.py:878 | The any_due port docstring still says it matches due_moments; since RT36 the adapter ignores ended sessions
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_moment_service.py:1003 | The RT31 assertion is on the set of failure names, so it cannot tell the relay read failure from loop re-read failures
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_moment_service.py:945 | No negative control is recorded for the RT31 and RT32 tests, only for RT36; minor fixes, not acceptance criteria
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1223 | RT29 is left open with its reason stated in DECISIONS; the payload expiry already stops a send after the window
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/app/test_moment_service.py:968 | The BreaksAfter fake fails every due read after the last moment fires; the changes log documents the deviation
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:93 | One ACCESS_TOKEN_ENV allowlist entry with main's reason and no duplicate from round 1; grep count is 1
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/app/test_moment_service.py:181 | The moment rig camera Start passes consent version and locale, so the draw is not refused at Start
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/test_moment_job_store.py:54 | The DB store test Start passes consent version and locale, matching main's Start signature
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/test_composition.py:17 | Both sections' imports are present with no duplicate; ruff passes; sender tests and moment builder tests sit side by side
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/test_settings.py:181 | The settings count asserts 119; the later-landing parallel slice must re-count it
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/moment_jobs.py:42 | The snap-now dedupe key is rebuilt in SQL and would diverge silently if the outbox key gained an occasion; the fired-not-due-again DB test pins today's shape
- RT19 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/settings.py:105 | necessity: moment_wake_lead_seconds is kept only for old S-2 rows; dismissed, the setting predates this slice on main
- RT20 | NOTE | confirmed | - | af-reviewer | lead | - | The two check retries were a role race and a socket-buffer error in untouched DB tests, not the task's named XX000 or deadlock signatures; run 3 passed

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Wiring outside the job's guard (RT1) — `services/api/cotraining/jobs/moment.py:59` — Confidence: 70/100 — an engine or settings error raised in `build_moment_pass` would print a default traceback with its message; whether any such message can carry a credential was not checked, and the tick job on main has the same shape, so a fix belongs to both jobs.
- Flake retries outside the task's named signatures (RT20) — changes log Phase 4 — Confidence: 60/100 — run 1 (role race in `test_migration_admin.py`) and run 2 (`WinError 10055`, `zz_probe` column mismatch) were in files this slice does not touch and passed alone; I reran the slice's own tests (below), not the whole chain.
- DECISIONS naming — `docs/DECISIONS.md:1219-1221` — Confidence: 55/100 — the W15b section now holds both "Round 2 (review r1)" and "Integration round 2 (W15j)"; readable, but a reader may confuse the two.

## Documented Deviations (not findings)

- RT31's fake fails every due read after `tail` fires, not only the relay read — Rationale: the store cannot tell the relay read from a linger re-read; `relayed == 0` and no ring show the relay's guard caught it (from changes log §Additional or Deviating Changes). Graded as F-m3 for precision only.
- RT32's foreground-ack case logs two failed outbox calls, the window-only case one; the test asserts those counts (changes log §Additional or Deviating Changes).
- `npm ci` and `uv sync` were run per CLAUDE.md; no lockfile changed.

## Outstanding (not findings)

- Manual: the DECISIONS round-2 record reads as one record under the slice's section. I read `docs/DECISIONS.md:1219-1221`: one paragraph under "### Integration round 2 (W15j, wp4-moment-job-r2)" inside the W15b section, no other section touched. Confirmed by this review; David may still read it.
- The settings count 119 holds against main 9d8cb16 only; whichever of wp4-media-pipeline-r2 and wp4-live-channel-r2 lands later re-counts.
- The relay handoff on the hosted scaler stays UNVERIFIED until S-2 step 5b (round 1, unchanged).

## Validation Re-run (if performed)

The five checks: plan coverage (all 11 steps `[x]` in the log, each with its file), research fidelity (the selected approach and the `test_checkin_commands.py:108` consent pattern are followed; research commit equals review commit 9d8cb16; citations `commands.py:421-423`, `test_moment_service.py:181`, `test_moment_job_store.py:54`, `secret-scan.mjs:93`, `test_settings.py:181` resolve), conventions (ruff, synthetic consent tokens), validation (below and changes log run 3), scope (no `apps/`, migration, dependency or infra change in round 2).

- `cd services/api && uv run pytest tests/app/test_moment_service.py tests/app/test_moment_wake.py tests/test_moment_job.py tests/test_settings.py tests/test_composition.py tests/test_tick.py -q` — pass (248 passed)
- `cd services/api && uv run pytest tests/db/test_moment_job_store.py -q` — pass (6 passed, including the RT36 test)
- `cd services/api && uv run ruff check .` — pass; `uv run ruff format --check .` — pass (349 files)
- `grep -c ACCESS_TOKEN_ENV scripts/secret-scan.mjs` — 1
- `git grep -nE "^(<<<<<<<|=======|>>>>>>>)" -- . ":!**/node_modules/**"` — no output
- `git diff --cached --stat 9d8cb16 -- apps services/api/migrations` — no output
- `node scripts/check.mjs` — not rerun here (shared compose stack with parallel slices); the changes log's run 3 passed all 18 steps

## Follow-Up Work

### Deferred from scope (planned)

- RT29 (give up at window end rather than pass deadline) — Source: plan §Open Decisions; left with its reason in DECISIONS.
- RT15 and RT18 from round 1 — Source: plan §Out of Scope.

### Discovered during review (new)

- Wrap the job wiring (`build_moment_pass`, and the tick's builders) in the class-name-only guard — Reason: RT1, Severity: NOTE.
- Name the never-started-in-time loss of a moment in DECISIONS or count it — Reason: RT5, Severity: NOTE.
- F-m1 to F-m3 if not taken in a later round — Reason: test fake and port docstring drift after RT36, test precision, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
