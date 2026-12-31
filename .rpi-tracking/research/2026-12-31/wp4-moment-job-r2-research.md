<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-moment-job-r2 | agent: research:wp4-moment-job-r2 -->
# Research: wp4-moment-job-r2 (integration round 2 of the moment job, E4-5; W15j)

**Commit:** 9d8cb16d86e63f5e49c59c197b3bf423848cb837 (round 1's whole work staged on top, not committed)
**Branch:** run/wp4-moment-job-r2
**Repo:** cotraining (worktree `C:/dev/af-wt/wp4-moment-job-r2`)
**Date:** 2026-12-31

Round 1 of the moment job (W15f) reviewed Complete, but its rebase onto main conflicted with `wp1-signin-live` (511252c) and `wp4-mobile-start-live` (0c4407e). Round 1's work is staged here with the conflicts resolved by hand. This research checks those resolutions, checks that main's Start `consent_version` change leaves the moment draw working, and lists round 1's carried Minors worth fixing cheaply. Skill texts loaded: rpi-research 1.1.0 | e8878b30dd5a (platform copy), rpi-conventions 1.1.13 | 67c025802547 (the file header equals the preloaded copy). Both match the headers I read; I did not diff them against SKILLS.lock.json.

## Scope and Success Criteria

- Scope in: the five hand resolutions named in the task; the Start route's `consent_version` change against the moment tests and the draw; round 1's Minors RT28, RT29, RT31, RT32, RT36 (F-m1 to F-m4); one DECISIONS line for round 2. Out: `apps/`, migrations, dependencies, infra beyond the moment job, any deploy or remote call.
- Assumptions: (1) `consent_version` is a token the server records and never judges (AGENTS.md Pact commands line, W15a decision 3), so any synthetic token such as `"s1-1"` is valid in tests (as `tests/app/test_checkin_commands.py:108`). (2) The settings count 119 stays right only until the parallel media-pipeline-r2 and live-channel-r2 slices land; whichever lands later re-counts. (3) tests/db need a database that this stage does not start; their edit is checked by reading, then by check.mjs in the implement stage.
- Success criteria for this research:
  - the planner can begin without re-checking the conflict resolutions;
  - the one real break of the integration (two test calls to `start`) is named with its fix.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-moment-job-r2 --repo C:/dev/af-wt/wp4-moment-job-r2 --term moment_late_catchup_seconds --term MomentPass --term wp4-moment-job` exited 1 with 33 hits. Dispositioned: 2 pickaxe hits are main's commits 9d8cb16 and 0c4407e, which only name `wp4-moment-job` in text (related, unrelated change); 3 head-file hits are tracking notes of wp4-mobile-start-live-r1 and wp1-signin-live-r1 that mention the slice (related); 28 worktree-file hits are the same notes copied into sibling worktrees (live-channel-r2, media-pipeline-r2, and the wave's union worktrees) and this slice's own round-1 files. No commit on main carries `MomentPass`, `moment_late_catchup_seconds` or the moment job; `git log main` ends at 9d8cb16 with no moment-job commit. Round 1 is this slice's own unlanded work, not a second copy.
- Task kind: change - STAGE-INPUT `taskKind` is `change`.
- Premise: CONFIRMED - the resolutions hold (Evidence, Codebase 1 to 5). One premise, "main's `consent_version` change does not break the moment draw at Start", is true of production code (no production code path of the moment job calls `CheckInService.start`) and false of two tests, which call a camera Start with no consent: `services/api/tests/app/test_moment_service.py:181` and `services/api/tests/db/test_moment_job_store.py:54`. Run today: `uv run pytest tests --ignore=tests/db` reports setup ERRORs in `tests/app/test_moment_service.py` with `PlanningConflict: consent_required` (`cotraining/app/checkin/commands.py:365`). This is the work of the round, not a block: the cause and the fix are known.

## Research Questions

- Q1. Does each hand resolution hold (DECISIONS, AGENTS.md, test_composition.py, test_settings.py, secret-scan.mjs)?
- Q2. Does main's Start `consent_version` change break the moment draw or the moment tests?
- Q3. Which of round 1's Minors are cheap to fix now?
- Q4. Where does the round-2 DECISIONS line go?

## Selected Approach

Keep round 1's tree as staged; make one test-only fix for the consent break; fix the four Minors that are small and local; add one round-2 line; then run `node scripts/check.mjs`.

**Rationale:** the staged resolutions are correct by reading and by `ruff check` and `ruff format --check` (both pass today, 349 files). The only failure the integration caused is the missing consent on a camera Start in two test helpers. The Minors are cheap and each has a cited location.

**Pattern reference:** `services/api/tests/app/test_checkin_commands.py:108` passes `consent_version="s1-1", consent_locale="da"` to `start`; `services/api/cotraining/app/checkin/commands.py:421-423` is the rule the tests now meet.

**Implementation impact (preview, not a plan):**

- `services/api/tests/app/test_moment_service.py:181` and `services/api/tests/db/test_moment_job_store.py:54`: add `consent_version="s1-1", consent_locale="da"` to the camera Start. Tests only; no `apps/` or production code.
- Minor fixes, each with its test:
  - RT36 / F-m4: `services/api/cotraining/adapters/db/moment_jobs.py:34-40` add `s.ended_at IS NULL` to the any-due read the tick uses only. `_DUE` selects `s.ended_at` and the pass skips an ended session on purpose (test `test_an_ended_session_gets_no_push_and_no_event`), so do not touch `_DUE`. Give `_ANY` its own WHERE or an `AND s.ended_at IS NULL` suffix, and add a case to `tests/db/test_moment_job_store.py`.
  - RT28 / F-m1: `services/api/cotraining/jobs/moment.py:51` correct the stale `except` comment; making the exit non-zero when every read failed is optional (see Open Decisions).
  - RT29 / F-m2: `services/api/cotraining/app/moment/service.py:216` give up at the window's end rather than the deadline only when that is cheap; otherwise leave and note. See Open Decisions.
  - RT31, RT32 / F-m3: one parametrised test each in `tests/app/test_moment_service.py` (failing relay `due_moments` read at the pass's end; failing `give_up` on the foreground ack and at window close).
- `docs/DECISIONS.md`: one round-2 line under "### Rework round 1 (W15f, wp4-moment-job-r1)" in the "W15b decisions (slice wp4-moment-job, 2026-12-31)" section, `docs/DECISIONS.md:1196-1219`.

## Evidence

### Codebase

1. DECISIONS keeps both sections. `grep -n "^## " docs/DECISIONS.md` shows "## W15a decisions (slice wp4-mobile-start-live, 2026-12-31)" at 1155, "## W14d decisions (slice wp1-signin-live, 2026-12-31)" at 1175 and "## W15b decisions (slice wp4-moment-job, 2026-12-31)" at 1196, then "## David's decisions" at 1221. No conflict marker anywhere in the tree (`grep -rnE '^(<<<<<<<|=======|>>>>>>>)'` over the worktree, excluding node_modules and .git, printed nothing).
2. `services/api/AGENTS.md:109` is main's Pact commands line, which ends with "Since W15a (`wp4-mobile-start-live`, AC-2.3, THREAT-MODEL T8) `POST /v1/pacts/{pact_id}/sign` requires `consent_version`". Round 1's lines are present: Outbox at :110 (with `expires_at`, `foreground_acked`, `window_closed`), Triggers at :111 (`snap_now` `immediate` since W15b) and Moment job at :112.
3. `services/api/tests/test_composition.py:1-27` has one import block: the sign-in imports (`AcsEmailSender`, `LoggingEmailSender`, `HttpsJwks`, `secrets`) and the rest, with no duplicate. Sign-in's sender tests sit at :237-303, then the moment builder tests at :305 and :314 (`build_moment_pass`, `build_moment_wake`). `ruff check .` and `ruff format --check` pass, which also rules out duplicate definitions (F811) and unused imports.
4. `services/api/tests/test_settings.py:181` asserts `len(names) == 119`. Run today: `len(dataclasses.fields(Settings)) == 119`, and `uv run pytest tests/test_settings.py` passes (131 tests). The comment at :175-179 lists the groups and ends with the 10 moment-job keys; I did not re-add its sum.
5. `scripts/secret-scan.mjs:93` is the only `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"` entry, with main's reason text (:95-96, "allowlisted in W15e (wp1-signin-live-r1)"). Round 1's duplicate is gone.
6. `services/api/cotraining/app/checkin/commands.py:421-423` a camera Start sets `consent = (consent_version is not None)`; `decide_now` refuses a Start without it (`consent_required`, raised at :365) before the draw at :433. The draw (`self._draw`, :433) and `uow.snap_moments.insert_moments` (:441) are unchanged by main's consent change. The moment job reads `snap_moments` only through `cotraining/adapters/db/moment_jobs.py` as `ct_jobs`.
7. `services/api/tests/app/test_moment_service.py:181` `await world.checkin.start(pair.a, session.id, planned)`, and `services/api/tests/db/test_moment_job_store.py:54` `await rig.checkin.start(a, session.id, PLANNED)`: both camera Starts with no consent. `grep -rn "\.start("` in `tests/db` shows the other callers pass no `planned_minutes`, so they are manual Starts and unaffected.
8. `services/api/cotraining/adapters/db/moment_jobs.py:34-40` `_FROM_DUE` has no `ended_at` term, and `_DUE` selects `s.ended_at` at :43. `services/api/cotraining/jobs/moment.py:50-52` `except Exception as exc:  # the read failed ...` returns 1; `MomentPass.run_once` now catches read failures, so the branch is reached by fakes only (round 1 review F-m1). `services/api/cotraining/app/moment/service.py:216` `closes = fired.window_ends_at if deadline is None else min(fired.window_ends_at, deadline)` (F-m2).
9. `.rpi-tracking/reviews/2026-12-31/wp4-moment-job-r1-review-carried.md`: Complete, 0 Critical, 0 Major, Minors F-m1 to F-m4 (RT28, RT29, RT31, RT32, RT36). Its seals (`...-review.seal.json`, `...-union-review.seal.json`) are staged and cover round 1's tree; main changed files round 1 changed (DECISIONS, AGENTS.md, test_composition, test_settings, secret-scan), so the integrator's rebase will read those as `rebased` or `integration-edit` and this round is reviewed anew.
10. Run today in the worktree: `uv run ruff check .` all checks passed; `uv run ruff format --check` 349 files formatted. `uv run pytest tests --ignore=tests/db -q` shows ERROR at setup for the moment-service tests, named by `PlanningConflict: consent_required`. Counts of passed and failed were not read from the tail, because the output ended in the error list.

### External

- None. No URL consulted.

### Conventions Observed

- A camera Start in a test passes `consent_version` and `consent_locale` together (`http/checkin.py:82-83` rejects one without the other): `tests/app/test_checkin_commands.py:108`.
- A source-text test folds `\r\n` first (project note in CLAUDE.md of the platform); no source-text test is touched here.
- DECISIONS rework rounds go as a "### Rework round N" heading and one short paragraph per round under the slice's section: `docs/DECISIONS.md:1215-1219`.

## Alternatives Evaluated

### Alternative A: Redo round 1 from main with the sign-in and start-live changes

- Summary: discard the staged work and re-apply round 1's diff onto main.
- Pros: no hand resolution to check.
- Cons: throws away reviewed work; the same five files would conflict again.
- Rejected because: the resolutions are verified above and the one break is two test lines.

### Alternative B: Make the moment tests bypass consent in a helper

- Summary: a world helper that starts a camera session with a default consent.
- Pros: one place to change.
- Cons: a new helper for two call sites; the explicit arguments mirror `test_checkin_commands.py:108`.
- Rejected because: two calls do not justify a helper.

### Alternative C: Defer all Minors to follow-up

- Summary: fix only the consent break.
- Pros: smallest diff.
- Cons: the task asks for the cheap Minors; RT36 and the guard tests are each small.
- Rejected because: the task says "fix its Minors if cheap".

## Open Decisions for the User

None blocking. Recommendations for the planner, decided unattended:

- RT28: correct the stale comment and leave the exit code. A pass whose every read fails already names the class in its report line; changing the exit code changes the job's retry behaviour (`replicaRetryLimit`) and needs David's view. Recommendation: comment only.
- RT29: leave as a Minor with a DECISIONS note unless the change is under five lines with a test; the payload `expires_at` already stops a send after the window. Recommendation: skip and note.

## Potential Next Research

- The count in `test_settings.py` after media-pipeline-r2 and live-channel-r2 land (whichever lands later re-counts) - Reason: both add settings keys. Reference: STAGE-INPUT Parallel note.
- Hosted relay and linger handoff, S-2 step 5b - Reason: UNVERIFIED, David's. Reference: `docs/spikes/S-2.md:53`.
- RT15 (JSONB round trip of `expires_at` in a tests/db case) and RT18 (log once when the relay is off) - Reason: round 1 notes, not Minors. Reference: the carried review's Follow-Up Work.
