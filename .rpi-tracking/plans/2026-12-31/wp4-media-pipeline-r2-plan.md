<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-media-pipeline-r2 | agent: plan:wp4-media-pipeline-r2 -->
# Implementation Plan: wp4-media-pipeline-r2 (integration round 2 of the media pipeline on main 9d8cb16)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-media-pipeline-r2-research.md`
**Date:** 2026-12-31
**Task kind:** change - an integration round of a reviewed slice: keep the conflict resolutions, fix the two carried Minors, record the round
Recurrence verdict: DOWN - comments stating a false premise about erasure are corrected at all four sites and the unpinned re-wake arm gains a test that fails its mutation, so the class "untested branch or false comment carried across rounds" goes down by a pinning test and a corrected record

Unattended run (af-planner inside wf-wave): no human was asked. Every assumption is logged under Open Decisions. The Agent tool is not available to this role, so the read-only checks were done in this context. Repo rules come from the worktree's `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`; the verification command is `node scripts/check.mjs` (worktree `CLAUDE.md:38`).

## Overview

Keep round 1's staged tree and its five hand-made conflict resolutions as they are, correct the false "completion erases again" premise (F-m1) at its four sites and record its residual, add one test for the media job's capped re-wake with a released snap (F-m2), and record round 2 as one line, item 21, in DECISIONS W14a.

## Objectives

### User Requirements

- "Check these resolutions first." (docs/DECISIONS.md, services/api/AGENTS.md, composition.py, test_composition.py, test_settings.py = 119, secret-scan.mjs ACCESS_TOKEN_ENV single entry) — Source: task. Research confirmed each (research §Evidence, Codebase); Phase 1 re-confirms them mechanically before any edit.
- "Round 1's review is carried at .rpi-tracking/reviews/2026-12-31/wp4-media-pipeline-r1-review-carried.md; fix its Minors if cheap." — Source: task.
- "Record round 2 in one line in the slice's DECISIONS section." — Source: task.
- "Do not edit apps/ or scripts/spikes/. No new dependency. Migration 0016 stays as round 1 wrote it, on 0015. Cost: never raise an existing SKU, replica count, retention or size; apiMinReplicas stays 0." — Source: task, Bounds.
- "node scripts/check.mjs exits 0 with the slice staged." with up to 12 retries for `tests/db` XX000 on `ct_owner`, a deadlock, or a jest timeout under load, each retry noted — Source: task, Verification and Parallel.

### Derived Objectives

- Correct the false premise in comments only; no behaviour change in the erasure path — Derived from: research §Selected Approach, Alternative A rejected.
- Pin `jobs/media.py:87-88` (`else: rewake = backoff if waiting else 0`) with `waiting > 0` and prove the pin with a negative control — Derived from: review F-m2 (RT42).

## Root Cause and Fix

N/A - change task: an integration round, no defect to root-cause. The two Minors are a wrong comment and a missing test, fixed in Phase 2.

## Context

### Files this plan touches

- `services/api/cotraining/app/erasure/commands.py` — modify: comments only, module docstring `:21-23`, `request_erasure` docstring `:86-89`, inline comment `:139`
- `services/api/tests/app/test_erasure_commands.py` — modify: comment only, `:125`
- `services/api/tests/test_media_job.py` — modify: add one test after `test_a_run_capped_by_the_batch_rewakes_at_once` (`:223-232`)
- `docs/DECISIONS.md` — modify: append the F-m1 residual to W14a item 20 (`:1221`) and add item 21 after it, before `## David's decisions` (`:1223`)
- `services/api/cotraining/jobs/media.py` — read-only reference (`:66-88`); temporarily mutated in the negative control, then restored
- `services/api/cotraining/adapters/db/erasure.py` — read-only reference (`:139-141`, completion only marks rows)
- `services/api/cotraining/composition.py`, `services/api/tests/test_composition.py`, `services/api/tests/test_settings.py`, `services/api/AGENTS.md`, `scripts/secret-scan.mjs`, `services/api/alembic/versions/0016_snaps.py` — read-only: the resolution checks of Phase 1
- `.rpi-tracking/reviews/2026-12-31/wp4-media-pipeline-r1-review-carried.md` — read-only: the Minors
- `.rpi-tracking/changes/2026-12-31/wp4-media-pipeline-r2-changes.md` — add (Implement's log, not this plan's edit)

### Standards to follow

- Worktree `CLAUDE.md` and `AGENTS.md` — install (`uv sync --project services/api`, `npm ci`) and the one verification entry point `node scripts/check.mjs`.
- `services/api/AGENTS.md` — test layout and the ports/adapters rules for `services/api`.
- DECISIONS rework-round records — the shape of W14a items 19 and 20 (`docs/DECISIONS.md:1219-1221`); a round record names its findings by id (research §Conventions Observed).
- Synthetic data only in tests (`OSError("synthetic storage outage")` as in `test_media_job.py:188`).

### External dependencies

- None added. Python 3.12 via `uv` and the locked `services/api/uv.lock`; Node workspaces via `npm ci`. Bicep CLI is needed by `infra/verify.mjs` inside `check.mjs` (worktree `CLAUDE.md:59`).

## Adjacent Code

- `services/api/cotraining/adapters/db/erasure.py:139-141` — the completion step that the comments misdescribe; it marks snap rows `erased` and clears blob names. Does not change: closing the residual there is Alternative A, an Open Decision for David.
- `services/api/cotraining/jobs/media.py:76-82` — the `claimed == 0` arm that sets `rewake = backoff` inside the loop; already pinned by `test_a_budget_ending_inside_the_backoff_rewakes_after_the_backoff` (`test_media_job.py:184-215`). Does not change.
- `services/api/tests/test_media_job.py:218-232` — `_capped` and the capped test with no released snap (`rewake = 0`). Reused, not changed.
- `services/api/tests/app/test_erasure_commands.py:121-133` — the raising second erase test; its assertions stay, only its comment is corrected.

## Simplest Version Considered

The smallest change meeting the task is: no code change at all (the resolutions hold), one DECISIONS line. This plan adds the two Minor fixes because the task asks for them when cheap and both are: four comment edits, one DECISIONS sentence, and one ~15-line test against code that already behaves as the review expects. It does not take Alternative A (a new `BlobEraser` wiring in the tick), which is new destructive-path behaviour and David's call.

## Implementation Checklist

### [ ] Phase 1: Re-confirm the merge resolutions and install

<!-- parallelizable: false -->

- [ ] Step 1.1: Install per worktree `CLAUDE.md:36-37`: `uv sync --project services/api` then `npm ci`, from the worktree root.
  - Why: task "install what CLAUDE.md says".
  - Success: both exit 0; `git -C <worktree> status --short services/api/uv.lock package-lock.json` shows no unstaged change.
  - Validation: the two commands' exit codes, then the status command.
- [ ] Step 1.2: Re-run the resolution checks and record each output in the changes log: `git grep -nE "^(<<<<<<<|=======|>>>>>>>)"` (no output); `grep -c ACCESS_TOKEN_ENV scripts/secret-scan.mjs` (1); `grep -n "len(names) == 119" services/api/tests/test_settings.py` (one hit); `grep -n "cotraining.adapters.auth\|cotraining.adapters.azure" services/api/AGENTS.md` (both lines); `grep -n "down_revision" services/api/alembic/versions/0016_snaps.py` (`"0015"`); `git diff --cached --stat -- services/api/alembic/versions/0016_snaps.py` matches round 1 (no unstaged diff: `git diff -- services/api/alembic` empty); and `uv run --project services/api --frozen pytest services/api/tests/test_composition.py services/api/tests/test_settings.py -q` passes, with the six named composition tests collected (`-q --collect-only` lists `test_the_logging_sender_is_the_default`, `test_acs_with_its_companions_gives_the_acs_sender`, `test_a_misconfigured_sender_makes_the_graph_unavailable`, `test_without_storage_no_media_is_wired`, `test_with_storage_the_azure_adapters_are_wired_without_connecting`, `test_the_media_job_needs_a_database_too`).
  - Why: task "Check these resolutions first"; research §Evidence.
  - Success: every check gives the stated output. Any other output: stop, do not repair by guess, record it and hand back (rpi-implement "plan is wrong → stop").
  - Validation: the commands listed.

### [ ] Phase 2: Fix the carried Minors

<!-- parallelizable: false -->

- [ ] Step 2.1: F-m1, module docstring at `services/api/cotraining/app/erasure/commands.py:21-23`: replace "and the completion step erases the blobs again." with wording that states what is true: the completion step only marks the user's snap rows `erased` and clears their blob names (W14a item 12), so a rendition that raced the first erase outlives a failed second erase until the 90-day `proofs` lifecycle rule; accepted residual, W14a item 20.
  - Why: review F-m1 (RT40); research §Implementation impact.
  - Success: the docstring no longer claims a later erase; it names the residual.
  - Validation: `grep -n "erases again\|erases the blobs again" services/api/cotraining/app/erasure/commands.py` returns nothing.
- [ ] Step 2.2: F-m1, `request_erasure` docstring at `commands.py:86-89`: replace "since the request is committed and the completion step erases again" with "since the request is committed and a retry would only reach the open request; the residual is W14a item 20's".
  - Why: review F-m1 (RT40; option 1 leaves the same residual).
  - Success: docstring states no later erase.
  - Validation: same grep as 2.1.
- [ ] Step 2.3: F-m1, inline comment at `commands.py:139`: change `# best-effort: the request is committed; completion erases again` to `# best-effort: the request is committed; no later step erases (W14a item 20)`, keeping the line within ruff's line length.
  - Why: review RT40 cites `:139`.
  - Success: comment corrected; `ruff check` and `ruff format --check` pass on the file.
  - Validation: `uv run --project services/api --frozen ruff check services/api/cotraining/app/erasure/commands.py` and `... ruff format --check ...`.
- [ ] Step 2.4: F-m1, test comment at `services/api/tests/app/test_erasure_commands.py:125`: change `# F-m8: the request is committed; the completion step erases again.` to `# F-m8: the request is committed and answered; no later erase follows (F-m1, W14a item 20).` No assertion changes.
  - Why: review RT41 (the test cannot prove a later erase because none happens); this fourth site was found by this plan's grep, beyond the review's three.
  - Success: `grep -rn "erases again" services/api --include=*.py` returns nothing.
  - Validation: that grep.
- [ ] Step 2.5: F-m2, add `test_a_run_capped_with_a_released_snap_rewakes_after_the_backoff` to `services/api/tests/test_media_job.py`, directly after `test_a_run_capped_by_the_batch_rewakes_at_once` (`:223-232`). Shape: `world = SnapWorld()`; `asyncio.run(_uploads(world, 1))`; `world.blobs.fail["download"] = OSError("synthetic storage outage")`; `job, settings = _capped(world)` (batch max 1); `backoff = settings.media_retry_backoff_seconds`; `lines: list[str] = []`; `assert media.run(job, settings, log=lines.append) == 0`; then assert the snap is `("uploaded", 1)` (status, attempts), `world.wakeup.delays == [0, backoff]` (the upload's own, then the run's delayed re-wake from the loop's `else` arm), `world.wakeup.waiting == 1`, and `lines == ["media: woken=1 claimed=1 ready=0 retried=1 failed=0 dropped=0 rewoken=1"]`. A one-line comment names F-m2 (RT42) and `jobs/media.py:87-88`. If the observed `delays` or run line differ, read `jobs/media.py:66-88` and the harness, and adjust only the expected literal that the code's documented behaviour fixes (backoff at the cap with `waiting > 0`); a `0` final delay means the arm is wrong: stop and hand back.
  - Why: review F-m2 (RT42); research §Pattern reference (`test_media_job.py:184-215`, `_capped` `:218`).
  - Success: the new test passes.
  - Validation: `uv run --project services/api --frozen pytest services/api/tests/test_media_job.py -q`.
- [ ] Step 2.6: Negative control for 2.5: edit `services/api/cotraining/jobs/media.py:88` to `rewake = 0`, run the new test alone and confirm it FAILS on the `delays` assertion; then restore the line by hand to `rewake = backoff if waiting else 0` and confirm `git -C <worktree> diff -- services/api/cotraining/jobs/media.py` prints nothing (the staged round 1 version is the reference; never use `git checkout --` on a staged file without checking that it restores from the index). Record the failing output and the empty diff in the changes log.
  - Why: rpi conventions "verify the verification step"; the review noted round 1's negative control mutated `:83`, not this arm.
  - Success: test red under the mutation, green after restore, empty unstaged diff on `media.py`.
  - Validation: `uv run --project services/api --frozen pytest services/api/tests/test_media_job.py -q -k released_snap_rewakes_after` (twice), then the `git diff` command.

### [ ] Phase 3: Record the round

<!-- parallelizable: false -->

- [ ] Step 3.1: In `docs/DECISIONS.md` W14a item 20 (`:1221`), append one sentence: the second erase's premise that completion erases again was wrong (round 2 review F-m1): completion only marks rows `erased` (item 12), so a rendition that raced the first erase and survives a raising second erase stays until the 90-day `proofs` rule, the same accepted class as item 19's residual; closing it (an erase in the completion step) is David's call.
  - Why: review F-m1 "record the residual in DECISIONS item 20, next to item 19's".
  - Success: item 20 names the residual and the proofs rule.
  - Validation: `grep -n "proofs" docs/DECISIONS.md` shows the new sentence in item 20's line.
- [ ] Step 3.2: Add item 21 as ONE line after item 20, with a blank line before it, matching items 19-20's form: `21. **Integration round 2 on main 9d8cb16** (slice wp4-media-pipeline-r2, 2026-12-31): round 1 rebased onto wp1-signin-live (511252c) and wp4-mobile-start-live (0c4407e) with both sides kept (DECISIONS sections, the two `services/api/AGENTS.md` adapter lines, the composition imports, both `test_composition.py` sections, 119 settings, one `ACCESS_TOKEN_ENV` allowlist entry); the second-erase comments are corrected (F-m1, item 20) and the capped re-wake with a released snap is tested (F-m2); no behaviour, migration, setting or infra change.`
  - Why: task "Record round 2 in one line in the slice's DECISIONS section"; research §Q3.
  - Success: exactly one new numbered line `21.` under `## W14a decisions`, before `## David's decisions`.
  - Validation: `grep -n "^21\. \*\*Integration round 2" docs/DECISIONS.md` returns one line, numbered between item 20 and the `## David's decisions` heading.

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Stage the slice (`git -C <worktree> add` the four edited files; Implement stages, it does not commit) and run `node scripts/check.mjs` from the worktree.
  - Commands: `node scripts/check.mjs`
  - Retry rule: if it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or by a jest timeout under load (the parallel slices wp4-live-channel-r1 and wp4-moment-job-r1 share the test database), wait and rerun, up to 12 times, and note each retry with its failing line in the changes log. Any other failure is not retried.
  - Success: exit 0.
- [ ] Step 4.2: Bounds check: `git -C <worktree> diff --cached --name-only 9d8cb16 -- apps scripts/spikes` is empty; `git -C <worktree> diff --cached 9d8cb16 -- services/api/pyproject.toml services/api/uv.lock` shows only round 1's change (no new dependency in this round: compare with `git diff --cached` before Phase 2, recorded in the log); `git -C <worktree> diff -- infra services/api/alembic` (unstaged) is empty.
  - Success: all empty or unchanged from round 1.
- [ ] Step 4.3: Fix minor issues inline (ruff format, a comment line too long).
- [ ] Step 4.4: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The merge resolutions hold — Command: the Step 1.2 commands — Traces to: task "Check these resolutions first"
- No source or test comment claims a later erase — Command: `grep -rn "erases again\|erases the blobs again" services/api --include=*.py` (empty) — Traces to: review F-m1
- The capped re-wake with a released snap is pinned — Command: `uv run --project services/api --frozen pytest services/api/tests/test_media_job.py -q` passes, and fails with `jobs/media.py:88` mutated to `rewake = 0` — Traces to: review F-m2
- Round 2 recorded in one line — Command: `grep -c "^21\. \*\*Integration round 2" docs/DECISIONS.md` = 1 — Traces to: task
- Whole-repo verification — Command: `node scripts/check.mjs` exits 0 with the slice staged — Traces to: task Verification
- Bounds hold — Command: Step 4.2 commands — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Whether the F-m1 residual is acceptable or should be closed in code (Alternative A) — How to verify: David reads DECISIONS W14a items 19-20 — Traces to: research §Open Decisions
- The hosted checks of item 18 (delegation SAS, KEDA wake, delayed Put Message) — How to verify: `docs/DEPLOY.md` "First hosted media check", David, on the hosted dev environment — Traces to: DECISIONS W14a item 18; not provable offline

## Testing

Characterisation: round 1's full suite is the characterisation of existing behaviour and runs unchanged inside `check.mjs`; this round changes no behaviour, so every existing test must pass as it did in round 1's review (53 targeted tests passed there). New test: one, for `jobs/media.py:87-88` with `waiting > 0`. Negative control: Step 2.6 mutates exactly that arm to `rewake = 0` and requires the new test to fail, then proves the restore with an empty `git diff`. Comment changes are checked by grep and by ruff. The resolutions are checked by the Step 1.2 commands and by `test_composition.py` / `test_settings.py`.

Why it was not caught: N/A - change task; the two Minors were caught by round 1's review and are fixed here.

## Falsifiable Verification

- The five conflict resolutions hold on the staged tree. Fails when: `git grep` prints a conflict marker, `grep -c ACCESS_TOKEN_ENV scripts/secret-scan.mjs` prints 2 or more, `test_settings.py` fails its 119 count, or one of the six named composition tests is missing from `--collect-only`.
- No comment in `services/api` claims the completion step erases blobs. Fails when: `grep -rn "erases again" services/api --include=*.py` prints a line.
- The loop's `else` arm re-wakes after the backoff when a snap was released. Fails when: the new test passes with `jobs/media.py:88` mutated to `rewake = 0`, or fails on the unmutated code.
- The negative control left no residue. Fails when: `git diff -- services/api/cotraining/jobs/media.py` prints anything after Step 2.6.
- Round 2 is one DECISIONS line. Fails when: `grep -c "^21\. " docs/DECISIONS.md` within the W14a section is not 1, or item 21 spans more than one line.
- The slice verifies. Fails when: `node scripts/check.mjs` exits non-zero after the allowed retries, or fails outside the retryable `tests/db`/jest-timeout cases.
- The bounds hold. Fails when: Step 4.2 lists a path under `apps/` or `scripts/spikes/`, a new dependency, or an unstaged change under `infra/` or `services/api/alembic/`.

## Bug Class and Guard

N/A - change task, not a bug fix; the F-m2 test is itself the pin for its branch, and no mechanical guard beyond it is warranted.

## Risks

- `tests/db` contention with the parallel slices reads as a real failure — Mitigation: the bounded retry rule of Step 4.1, each retry logged; non-matching failures are not retried.
- The negative control's restore silently differs from round 1's line — Mitigation: Step 2.6 requires an empty unstaged diff on `media.py`, since the slice is staged, not committed.
- The new test's expected literals differ from the code (harness detail) — Mitigation: Step 2.5 allows adjusting only literals the documented behaviour fixes and stops on a `0` final delay.
- `npm ci` or `uv sync` rewrites a lockfile — Mitigation: Step 1.1 checks for no unstaged lockfile change; a change stops the round (no new dependency allowed).
- Bicep CLI absent makes `infra/verify.mjs` fail inside `check.mjs` — Mitigation: not retried; recorded and handed back (no `az` call is allowed in this round, so it cannot be installed here).

## Open Decisions (resolve before implementing)

- Close the F-m1 residual in code (give the erasure completion a `BlobEraser`)? — Recommended: no in this round; correct the comments and record the residual (Phase 2-3). Impact if deferred: a rendition that raced the first erase and survived a raising second erase lives up to 90 days under the `proofs` rule; bounded, same class as item 19. Assumed unattended: no; David may override.
- Keep the best-effort second erase (F-m8, round 1's unattended default)? — Recommended: keep. Impact if deferred: none; carried from round 1, pending David.
- `queueLengthStrategy: visibleonly` on the media job's KEDA rule (RT48)? — Recommended: no infra change this round (task bars cost and infra drift; unverifiable offline); revisit at the first hosted check, item 18. Impact if deferred: KEDA may start an extra execution for invisible messages until then.
- Assumption: the staged index is round 1's tree as the task says, and the fourth false-premise site (`test_erasure_commands.py:125`) is in scope as part of F-m1. Recommended: treat as in scope (comment-only).

## Out of Scope

- Alternative A (erase in the completion step) — Reason: new behaviour in a destructive path; David's call.
- Changes to migration 0016 — Reason: task "stays as round 1 wrote it, on 0015".
- `apps/` (client handling of 409 `upload_expired`) and `scripts/spikes/` — Reason: task bounds.
- Any SKU, replica, retention, size, KEDA or other infra setting — Reason: task cost bounds; `apiMinReplicas` stays 0.
- Tick re-wake of lost `uploaded`/stale `processing` rows — Reason: named follow-up, DECISIONS W14a item 17.
- The platform's `wf-wave.js` test-lens glob issue (RT50) — Reason: platform repository, not this slice.
- Deploy, `az`, `gh`, `eas`, any git remote, commits — Reason: task bounds; the main session commits.
