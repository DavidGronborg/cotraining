<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-moment-job-r2 | agent: union-review:wp4-moment-job-r2 -->
# Review: union review of wave wf-wave-wp4-moment-job-r2 (one slice, wp4-moment-job-r2, W15j)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-moment-job-r2-plan.md` (in the slice worktree C:/dev/af-wt/wp4-moment-job-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-moment-job-r2-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-r2-research.md` (slice worktree)
**Reviewed at commit:** 9d8cb16d86e63f5e49c59c197b3bf423848cb837, the slice's research commit and main's tip, with round 1 and round 2 staged on top
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Skill texts loaded: rpi-review 1.0.8 | 1e94c1dec59a and rpi-conventions 1.1.13 | 67c025802547, both read in the platform checkout. Both match SKILLS.lock.json. The preloaded rpi-conventions copy carries the same header. The repository rules come from the slice worktree's CLAUDE.md and AGENTS.md, and the verification commands come from that CLAUDE.md. No Agent tool was available, so I ran the review in this context.

Scope: the wave holds one slice, so no two slices in this union change anything in common. The integration surface is the slice against main 9d8cb16. Round 1's work is staged on top of 9d8cb16, so the staged tree is the merged tree. I diffed it with `git -C C:/dev/af-wt/wp4-moment-job-r2 diff --cached 9d8cb16`: 43 files, 31 of them outside the tracking directory. The integration worktree holds none of the slice's changes. I also compared the slice with the two sibling r2 slices that are still open in other waves (see Follow-Up Work), because they will land into the same files.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** the UnfiredMoments fake's any_due still counts a moment whose session has ended. Its docstring says it answers the way SqlMomentJobStore does, and since RT36 the SQL adapter does not count such a moment — `services/api/tests/app/test_moment_service.py:503` — Confidence: 90/100
  - Why: check #2 and #3. I read the fake at :485-504 next to `_ANY` in `services/api/cotraining/adapters/db/moment_jobs.py:50-52`. The slice review's F-m1 (RT7) reported the same thing.
  - Recommended action: filter on session_ended_at in the fake, or narrow its docstring.
- **F-m2 (RT2):** the MomentJobStore.any_due port docstring still says it answers whether due_moments would return a moment. Since RT36 the adapter leaves out ended sessions — `services/api/cotraining/app/ports.py:878` — Confidence: 95/100
  - Why: check #3. I read the docstring at :877-879.
  - Recommended action: change the docstring line.
- **F-m3 (RT3):** once the tail moment has fired, BreaksAfter makes every due read fail, not only the relay's closing read. So the RT31 test cannot tell the relay read's guard apart from the guard on the loop's re-read — `services/api/tests/app/test_moment_service.py:968` — Confidence: 85/100
  - Why: check #4, test precision. I read :966-975. The changes log lists this as a deviation.
  - Recommended action: fail only the reads whose window starts at or after the deadline.

## Review team

Posture: union
Lenses: none (the union review covers every lens itself)
Findings log: written

The union review has no team members: these rows are my own, written as the lead. The slice's code review (`.rpi-tracking/reviews/2026-12-31/wp4-moment-job-r2-review.md` in the slice worktree) ran a full team and logged 20 rows. Here I re-check only what a union adds, plus the three Minors, which I verified against the code myself.

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/tests/app/test_moment_service.py:503 | The UnfiredMoments fake any_due still counts ended-session moments, unlike the SQL adapter after RT36, while its docstring says it answers as the adapter does
- RT2 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/cotraining/app/ports.py:878 | The any_due port docstring still says it matches due_moments; since RT36 the adapter ignores moments of ended sessions
- RT3 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/tests/app/test_moment_service.py:968 | BreaksAfter fails every due read after the tail moment fires, so the RT31 test cannot single out the relay read guard
- RT4 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/adapters/azure/queue.py:1 | The open sibling slice wp4-media-pipeline-r2 adds the same new file with different content, so whichever of the two lands second meets an add-add conflict
- RT5 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/test_settings.py:181 | Both open sibling r2 slices also change settings.py, ports.py, composition.py and the services api AGENTS.md; the later lander re-counts the settings and re-resolves
- RT6 | NOTE | confirmed | - | af-reviewer | lead | - | The wave input declares docs/decisions.md in lower case while the slice changes docs/DECISIONS.md; a case-sensitive comparison of declared and changed paths would miss it

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The two sibling queue adapters could share one module — `services/api/cotraining/adapters/azure/queue.py:93` — Confidence: 60/100 — this slice has AzureQueueWake (managed-identity token, Put Message only, API version 2021-08-06). wp4-media-pipeline-r2 has AzureQueueWakeup (Put, Get and Delete, API version 2023-11-03). The class names differ, so both can live in one file after a merge, but the module docstrings and constants will not merge as written. Which slice owns the module is a choice for the later integration round, not a defect here.

## Documented Deviations (not findings)

- RT31's fake makes every due read fail after the tail moment, and RT32's foreground-ack case logs two failed outbox calls. Both are in the changes log's Additional or Deviating Changes section and are graded under F-m3.

## Outstanding (not findings)

- Manual: whether the DECISIONS round-2 record reads as one record. The slice review read it at `docs/DECISIONS.md:1219-1223`. David may still read it.
- The settings count 119 holds against main 9d8cb16 only.
- The relay handoff on the hosted scaler stays UNVERIFIED until S-2 step 5b.

## Validation Re-run (if performed)

These ran in C:/dev/af-wt/wp4-moment-job-r2/services/api with the slice staged, using the commands from the slice's CLAUDE.md:

- `uv run ruff check .` — pass
- `uv run ruff format --check .` — pass (349 files)
- `uv run mypy .` — pass (348 source files)
- `uv run pytest tests --ignore=tests/db` — pass (2420 passed)
- I did not rerun `tests/db` or `node scripts/check.mjs`. They use the Postgres stack that the parallel slices share. The changes log's run 3 passed all 18 steps, and the slice review reran `tests/db/test_moment_job_store.py` (6 passed).
- `git diff --cached --name-only 9d8cb16` compared with the two open sibling worktrees: wp4-media-pipeline-r2 shares 13 non-tracking paths, and wp4-live-channel-r2 shares 7.

## Follow-Up Work

### Deferred from scope (planned)

- RT29, RT15 and RT18 from round 1 — Source: the slice plan's Open Decisions and Out of Scope sections.

### Discovered during review (new)

- When the second of wp4-moment-job-r2 and wp4-media-pipeline-r2 lands, it needs an integration round that merges `services/api/cotraining/adapters/azure/queue.py` and `__init__.py` (both added in both slices), `infra/main.bicep`, `infra/verify.mjs`, `docs/DEPLOY.md`, ports, composition, settings and the settings count — Reason: RT4 and RT5, Severity: NOTE.
- Make the wave input's declared paths match the case of the repository's paths — Reason: RT6, Severity: NOTE.
- F-m1 to F-m3 if a later round does not take them — Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
