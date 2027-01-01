<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r2 | agent: research:wp4-media-pipeline-r2 -->
# Research: wp4-media-pipeline-r2 (integration round 2 of the media pipeline onto main 9d8cb16)

**Commit:** 9d8cb16d86e63f5e49c59c197b3bf423848cb837
**Branch:** run/wp4-media-pipeline-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-media-pipeline-r2)
**Date:** 2026-12-31

Round 1 of wp4-media-pipeline (WP4, E4-1 to E4-3, AC-4.1 to AC-4.4; cotraining-D12) reviewed Complete (0 Critical, 0 Major). Its rebase onto main conflicted with wp1-signin-live (511252c) and wp4-mobile-start-live (0c4407e), so round 1's whole work is staged here with the conflicts resolved by hand. This research checks those resolutions, lists the carried Minors to fix, and sets the round's approach. Repo rules: CLAUDE.md and AGENTS.md exist in the worktree (read via the task); the verification command is `node scripts/check.mjs`. No code is written in this phase.

## Scope and Success Criteria

- Scope: verify the five named resolutions; fix round 1's two Minors (F-m1, F-m2) if cheap; record round 2 in one line in the slice's DECISIONS section (W14a, item 21). Out: `apps/`, `scripts/spikes/`, new dependencies, migration 0016's content, any SKU, replica count, retention or size (`apiMinReplicas` stays 0), deploy, az, gh, eas, git remotes.
- Assumptions: the staged index is round 1's tree as the task says; the parallel slices wp4-live-channel-r1 and wp4-moment-job-r1 share the test database, so a `tests/db` XX000 or deadlock is retried up to 12 times with each retry noted.
- Success criteria for this research:
  - the planner needs no re-check of the merge resolutions: each is confirmed below with a citation
  - the Minor fixes are located by file and line
  - the verification command and its retry rule are stated

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-media-pipeline-r2 --repo <worktree> --term wp4-media-pipeline --term AzureQueueWakeup --term 0016_snaps` exited 1 with 63 hits. Dispositions: the four pickaxe hits (9d8cb16, 0c4407e, e3202f6, 2e4b732) and every head-file and worktree-file hit are other slices' plans, research and union-review logs that name "wp4-media-pipeline" in prose: unrelated. The sibling worktrees (w15-wp4-live-channel-r1, w15-wp4-moment-job-r1, w15-wp4-media-pipeline-r2-union) are the parallel wave's own slices and this slice's union worktree: related, not the same change. `git log main -S"AzureQueueWakeup"` in C:/dev/cotraining finds nothing, and `adapters/azure/queue.py` is absent on main, so round 1's code is not on main. The only branch with the change is this run's `run/wp4-media-pipeline-r2`.
- Task kind: change - an integration round (rework) of an existing, reviewed slice; STAGE-INPUT `taskKind` is `change`.
- Premise: CONFIRMED - each claim about the resolved tree checked below under Evidence: no conflict markers remain; `composition.py` imports the union; `test_composition.py` has both sections; `test_settings.py` counts 119; `secret-scan.mjs` has one `ACCESS_TOKEN_ENV` entry; `services/api/AGENTS.md` keeps both lines; migration 0016 sits on 0015.

## Research Questions

- Q1: Do the five named resolutions hold, and is anything else left conflicted?
- Q2: What does the carried review ask for, and what does each fix cost?
- Q3: Where is round 2 recorded, and what is the verification and retry procedure?

## Selected Approach

Keep round 1's tree as staged; change only the carried Minors F-m1 and F-m2 and add one DECISIONS line (item 21).

**Rationale:** The resolutions all hold (Evidence, Q1), so no merge repair is needed. F-m1 is a comment and documentation correction, with an optional wiring change that would add scope and is left to David. F-m2 is one new test against code that already behaves as the review expects.

**Pattern reference:** `services/api/tests/test_media_job.py:184-215` (the budget-inside-backoff test) is the shape for the F-m2 test; DECISIONS W14a items 19 and 20 (`docs/DECISIONS.md`, under `## W14a decisions`, lines 1196-1221) are the shape for the one-line round record.

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/app/erasure/commands.py:20-23`, `:86-89`, `:139`: correct the three comments that say the completion step erases blobs again (it only marks snap rows `erased` and clears blob names, `adapters/db/erasure.py:139-141` per the review).
- `docs/DECISIONS.md` W14a item 19 or 20: record the F-m1 residual (a rendition that raced the first erase outlives a failed second erase until the 90-day `proofs` rule, `infra/main.bicep:260-265`), next to item 19's accepted residual; add item 21, round 2, in one line.
- `services/api/tests/test_media_job.py`: add a capped run (`_capped`, `:215`) with one snap released for retry, asserting `world.wakeup.delays` ends in the backoff. `jobs/media.py:87-88` (`else: rewake = backoff if waiting else 0`) is the arm under test.
- No change to code behaviour, settings count, migration, infra or scripts.

## Evidence

### Codebase

- Conflict markers: `git grep -nE "^(<<<<<<<|=======|>>>>>>>)"` over the worktree returned nothing at 9d8cb16 with the slice staged (read-only command run 2026-12-31).
- `services/api/cotraining/composition.py:1-60` imports `AzureBlobEraser, AzureBlobStore, blob_service`, `AzureQueueWakeup`, `NoBlobsYet`, `SqlAssetRetention, SqlMediaClaims` (media) beside `AcsEmailSender, parse_connection_string, urllib_transport`, `LoggingEmailSender` (sign-in) and, under `TYPE_CHECKING`, `ExpoPushSender` (push, line 90 of the file). The task's port list (AssetRetention, BlobEraser, Clock, CrashReporter, EmailSender, ExportSink, LegalHold, MediaWakeup, PushSender) comes from the `cotraining.app.ports` import block (starts at line 71); I read the block start, not every name, and the passing tests below exercise each wiring.
- `services/api/tests/test_composition.py:17-33` has the sign-in imports (`AcsEmailSender`, `LoggingEmailSender`) and the media imports (`AzureBlobEraser`, `AzureQueueWakeup`, `NoBlobsYet`, `SqlAssetRetention`, `SnapService`, `MediaProcessor`). Sign-in's tests are whole at `:244-325` (`test_the_logging_sender_is_the_default`, `test_acs_with_its_companions_gives_the_acs_sender`, `test_a_misconfigured_sender_makes_the_graph_unavailable`); the storage section is whole at `:331-361` (`test_without_storage_no_media_is_wired`, `test_with_storage_the_azure_adapters_are_wired_without_connecting`, `test_the_media_job_needs_a_database_too`). `uv run --frozen pytest tests/test_composition.py tests/test_settings.py -q` passed (all dots, 100%).
- `services/api/tests/test_settings.py:177` asserts `len(names) == 119`; the comment at `:171-175` sums 103 + 5 push + 1 email + 10 media.
- `scripts/secret-scan.mjs:91-97`: one entry with `match: 'ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"'` and one merged `reason` naming W14c and W15e; `grep -c ACCESS_TOKEN_ENV` returns 1, so no duplicate.
- `services/api/AGENTS.md:30` keeps sign-in's `cotraining.adapters.auth` line with two `EmailSender`s; `:31` keeps the media `cotraining.adapters.azure` line.
- `services/api/alembic/versions/0016_snaps.py:47-48`: `revision = "0016"`, `down_revision = "0015"`; `0015_snap_moments.py:47-48` has `down_revision = "0014"`. 0016 is the head on 0015.
- `docs/DECISIONS.md` has both sections: W15a (slice wp4-mobile-start-live, line 1155), W14d (wp1-signin-live, line 1175), W14c and W14b, and W14a (wp4-media-pipeline, line 1196, items 1-20). Items 19 and 20 are the earlier rework rounds; round 2 is item 21.
- Main HEAD is 9d8cb16 (`git log main`), equal to this worktree's HEAD, so no further drift since the cut.
- F-m1 comments: `services/api/cotraining/app/erasure/commands.py:23` ("the completion step erases the blobs again"), `:89` ("completion step erases again"), `:139` ("completion erases again"). Review citation: completion only marks rows (`adapters/db/erasure.py:139-141`); DECISIONS W14a item 12 says the same.
- F-m2: `services/api/cotraining/jobs/media.py:87-88` is the `else` arm of the claim loop; `tests/test_media_job.py:223-232` caps with no released snap (`delays == [0, 0, 0]`, so `rewake = 0` only); `:184-215` shows the harness for a released snap (`_Time`, `slow_claim`, `world.blobs.fail["download"]`).

### External

- None. No external documentation is relied on.

### Conventions Observed

- A resolved conflict keeps both sides whole and notes the round in DECISIONS - `docs/DECISIONS.md:1173` (W15a item 15), `:1194` (W14d item 16).
- Reviews' Minors carried into the next round are fixed with a test and a one-line record - DECISIONS W14a item 20 (line ~1218).
- A source-text or settings count is recorded in the test's comment - `tests/test_settings.py:171-176`.

## Alternatives Evaluated

### Alternative A: Close F-m1 by erasing again in the completion step

- Summary: give `ErasureTick` a `BlobEraser` and erase the user's prefix before marking rows `erased`.
- Pros: closes the raced-rendition residual for good.
- Cons: a wiring change to the tick and its composition; new behaviour in a destructive path the review rated Minor.
- Rejected because: the review calls it an option only if David wants it closed; the residual is bounded by the 90-day `proofs` rule (`infra/main.bicep:260-265`) and matches item 19's accepted class. It becomes an Open Decision.

### Alternative B: Make a raising second erase propagate

- Summary: let the error fail `DELETE /v1/me`.
- Pros: no silent residual in the request.
- Cons: per the review, after the request commits `current_user` refuses the user, so a retry never reaches a third erase; the residual is the same.
- Rejected because: it does not remove the residual and changes the answered status for no gain.

### Alternative C: Leave the Minors for a later round

- Summary: ship round 1 as it is.
- Pros: smallest diff.
- Cons: the F-m1 comments state a false premise, and the plan's carried review asks for the fix when cheap; both fixes are small.
- Rejected because: the task says to fix the Minors if cheap, and they are.

## Open Decisions for the User

- Close the F-m1 residual in code (Alternative A)? Recommendation: no for now; correct the comments and record the residual in DECISIONS, and revisit if David wants the proofs-rule window shorter. Pending David.
- The best-effort second erase (RT55, plan Open Decision 1 option 2, taken unattended): keep or change? Recommendation: keep. Pending David (carried from round 1).
- Whether to set `queueLengthStrategy: visibleonly` on the media job's KEDA scale rule (RT48): deferred to the first hosted check (DECISIONS item 18). Recommendation: do not change infra in this round; the task bars raising any cost setting and this is unverifiable offline.

## Potential Next Research

- Tick re-wake of `uploaded` and stale `processing` rows - Reason: named follow-up. Reference: DECISIONS W14a item 17.
- Client handling of 409 `upload_expired` in `apps/mobile` - Reason: outside this slice (`apps/` is barred). Reference: round 1 review, Deferred from scope.
- Platform: `wf-wave.js` test-lens globs match no `test_*.py` file (RT50) - Reason: the lens ran with an empty file list. Reference: round 1 review RT50, `.claude/workflows/wf-wave.js:913`.

## Verification notes for the plan

- `node scripts/check.mjs` must exit 0 with the slice staged. Run it from the worktree. If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or by a jest timeout under load, wait and rerun, up to 12 times, and record each retry in the changes log.
- Do not edit `apps/` or `scripts/spikes/`; add no dependency; leave migration 0016 as written.
