<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: research:wp9-report-block-admin-r4 -->
# Research: wp9-report-block-admin round 4 (confirm on the new main 15ae3bd)

**Commit:** 15ae3bd6383f59107d149eea39f456f2dcec6299 (worktree C:/dev/af-wt/wp9-report-block-admin-r4; rounds 1 to 3 staged, nothing committed)
**Branch:** run/wp9-report-block-admin-r4
**Repo:** cotraining
**Date:** 2026-12-29

Round 3's wave was not landed: its union review (`C:/dev/af-wt/w10c-union/.rpi-tracking/reviews/2026-12-29/wf-wave-wp9-report-block-admin-r3-union-review.md`) found the erasure slice cannot merge beside this one (F-C1, F-M1). It also found this slice and wp10 form a clean pair and that this slice does not depend on erasure, so this slice lands first. Round 4 confirms the slice on main 15ae3bd (94c4633 plus a one-line `docs/spikes/S-2.md` fix) and changes nothing unless it is an integration defect. This research finds none. The plan is one DECISIONS line.

## Scope and Success Criteria

- Scope: confirm the staged slice on 15ae3bd; record round 4 in the slice's W10 DECISIONS section in one line. Out: the `ct_erasure` and `ct_jobs` grants on the 0009 tables, and the erasure handling of `reports.reporter_id`, `reports.target_id`, `blocks.blocker_id`, `blocks.blocked_id` and the `legal_holds` columns; erasure's integration round settles them. No camera, media, push or realtime I/O, no real users, no secrets, no deploy/az/gh/eas call, no git remote, nothing under `scripts/spikes/` or `infra/`.
- Assumptions: the staged slice is round 3's, byte for byte (the `since.dirty` list in STAGE-INPUT names the same files); main moved only by `docs/spikes/S-2.md` (`git diff --stat 94c4633 15ae3bd`: 1 file, 1 insertion, 1 deletion), which the slice does not touch.
- Success criteria for this research:
  - The planner can write the round 4 DECISIONS line without re-investigating.
  - `node scripts/check.mjs` exits 0 with the slice staged (proved below).

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --slug wp9-report-block-admin --term report_block --term 0009_reports_blocks --term wp9-report-block-admin --repo <worktree>` exited 1 with 51 hits. Dispositioned: the `run/wp9-report-block-admin`, `-r2` and `-r3` "merged into HEAD" hits are branches whose tips (313dd99, 0996608, 94c4633) are union-review-log commits already on main, not the slice's code; the slice is staged and uncommitted, so no branch carries it. Main holds no `0009_reports_blocks` (`git -C C:/dev/cotraining ls-tree -r HEAD --name-only | grep -c 0009_reports_blocks` printed 0, and `git ls-tree -r 15ae3bd` in this worktree printed 0). The pickaxe, head-file and worktree-file hits are review logs, research and plans of this slice and its siblings (wp10 r4, erasure r3, union worktrees), which are related, not the same change landed.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the task rests on four claims. (1) The slice is Complete in round 3: `.rpi-tracking/reviews/2026-12-29/wp9-report-block-admin-r3-review.md` reads "Overall Status: Complete", 0 critical, 0 major, 1 minor. (2) Main differs from the round 3 base only by the S-2 runbook line (diff stat above). (3) Erasure cannot merge beside this slice: union review F-C1 and F-M1 (`wf-wave-wp9-report-block-admin-r3-union-review.md:31-47`). (4) This slice does not depend on erasure: its migration is `0009` with `down_revision = "0008"` (`services/api/alembic/versions/0009_reports_blocks.py:43-44`), 0008 is `down_revision = "0007"` (`0008_game_projections.py:48-49`), and `alembic/versions` ends at 0009 here, a single head.

## Research Questions

- Does the staged slice still hold on 15ae3bd? Yes: `node scripts/check.mjs` exits 0 (below).
- Is there an integration defect? No: main's only change is outside every file the slice touches, and the migration chain is one head.
- What does round 4 record, and what does it leave to erasure? One DECISIONS line (see Selected Approach); the grants and column handling are named, not added.

## Selected Approach

Confirm and record only: add one paragraph after the round 3 line (`docs/DECISIONS.md:815`) in the slice's `## W10 decisions (slice wp9-report-block-admin, 2026-12-28)` section, before `## David's decisions` (`:817`).

**Rationale:** The slice has no integration defect on 15ae3bd (the check run below), so the task's "change nothing unless it is an integration defect" leaves the record as the only edit. The union review sends the `ct_erasure` and `ct_jobs` grants and the erasure handling of 0009's user keys to erasure's integration round (`...union-review.md:39, 47`), and 0009's own docstring says the erasure logins get nothing by design (`0009_reports_blocks.py:24-25`), so adding grants here would widen 0009 against its decision 12 and pre-empt erasure's decisions.

**Pattern reference:** the round 3 line at `docs/DECISIONS.md:815`, one paragraph beginning "Round 3 (re-review after the apply onto main ...)".

**Implementation impact (preview, not a plan):**

- `docs/DECISIONS.md`: one paragraph, round 4. Content: re-review after the cut from main 15ae3bd; the integration holds and no code changed; the wave of round 3 was not landed because the union review found the erasure slice cannot merge beside this one, which this slice does not depend on, so this slice lands first; erasure's integration round settles the `ct_erasure` and `ct_jobs` grants on the 0009 tables and the erasure handling of `reports.reporter_id`, `reports.target_id`, `blocks.blocker_id`, `blocks.blocked_id` and the `legal_holds` columns (`subject_id`, `placed_by`, `released_by`), and this slice adds none of them. Say "this round changed no code" rather than "no code", per round 3's RT2.
- No other file. Do not edit `scripts/spikes/` or `infra/`.

## Evidence

### Codebase

- `git diff --stat 94c4633 15ae3bd` - only `docs/spikes/S-2.md` (1 line) changed on main; the slice does not touch it (`git diff --cached --name-only 15ae3bd` lists 114 paths, none `docs/spikes/`; checked by the diff stat above and the `since.dirty` list).
- `services/api/alembic/versions/0009_reports_blocks.py:43-44` - `revision "0009"`, `down_revision "0008"`; `0008_game_projections.py:48-49` - `"0008"` from `"0007"`.
- `services/api/alembic/versions/0009_reports_blocks.py:24-25` - `ct_jobs` and `ct_erasure` get nothing on the three tables; the erasure of reports belongs to wp9-erasure-export-retention.
- `docs/DECISIONS.md:783` - the slice's W10 section heading; `:815` - the round 3 line; `:817` - `## David's decisions`.
- Verification, run today in the worktree (cotraining main's compose postgres on 4711 up, `COTRAINING_REQUIRE_DB=1`): `uv sync --project services/api` and `npm ci` done first.
  - Run 1: `node scripts/check.mjs` exit 1 at pytest, "5 failed, 1940 passed, 27 errors", every error SQLSTATE XX000 "setting the password of role ct_owner failed". That is the concurrent-run signature the task names (another session's DB tests on the same Postgres, probably the wp10 round 4 or erasure worktree). Not a slice defect.
  - Run 2: pytest "1969 passed in 253.12s", no XX000. Mobile test failed 1 of 1427: `components/PactBand.test.tsx` StreakChip "Exceeded timeout of 5000 ms" under load. The file is not in the slice (`git status --short apps/mobile/components` empty) and `npx jest components/PactBand.test.tsx` alone passed 42/42.
  - Run 3: `node scripts/check.mjs` exit 0, "all 18 steps ok (--fast)", pytest "1969 passed in 239.73s", mobile "1427 passed, 1427 total".
  - The union review noted round 3's check ran with Docker down and skipped 227 DB tests ("Outstanding"); this round's runs required the DB (`COTRAINING_REQUIRE_DB=1`) and pytest passed with 1969 tests, so that owed run is done here.

### External

- None.

### Conventions Observed

- One round, one paragraph at the end of the slice's W10 section, naming what was re-checked and what changed - `docs/DECISIONS.md:622` (a W9 round 3 line) and `:815`.
- A deferred cross-slice item is named in the slice's follow-ups and not built here - `docs/DECISIONS.md` follow-ups paragraph of the W10 section (retention and erasure of reports, blocks and holds go to wp9-erasure-export-retention).

## Alternatives Evaluated

### Alternative A: add the `ct_erasure` and `ct_jobs` grants and column classification here

- Summary: extend 0009 or add 0010 with SELECT grants for the erasure and jobs logins and handle the user keys in the erasure map.
- Pros: the erasure slice would find the holds readable.
- Cons: a schema change in a slice whose review is sealed; 0010 is erasure's revision number; erasure handling needs decisions (delete, pseudonymise or keep while held) the union review assigned to erasure's integration round (`...union-review.md:45, 47`).
- Rejected because: the task says do not add those grants here, and the union review places them in erasure's round.

### Alternative B: also reword decision 20 (round 3 review RT1 minor)

- Summary: fix "never answers 404" to say a third concurrent loss answers 404 (`docs/DECISIONS.md:809` against `app/trust/commands.py:205-208`).
- Pros: removes an open Minor.
- Cons: the task says change nothing unless it is an integration defect; this is round 2 text, not an integration defect.
- Rejected because: out of scope this round; it stays carried for David.

## Open Decisions for the User

- Landing is an A10 action on the client pipeline: the merge into cotraining main is David's to accept, after the seal verify and rebase steps (rpi-conventions, "Merging a reviewed slice").
- Carried, not decided here: decision 20's overclaim (round 3 RT1), device checks of screens 23 and 25 and the copy awaiting David's and counsel's read, and the admin-token revocation follow-up (round 3 RT4).
- Recommendation: land this slice before erasure; give erasure an integration round that re-points 0010 to 0009 and settles the grants and the column handling named above.

## Potential Next Research

- Erasure's integration round (cut from main after this slice lands) - Reason: F-C1 and F-M1 of the union review: two alembic heads, the legal-hold seam test, the coverage guard, the `ct_erasure` and `ct_jobs` grants and the handling of 0009's user keys. Reference: `C:/dev/af-wt/w10c-union/.rpi-tracking/reviews/2026-12-29/wf-wave-wp9-report-block-admin-r3-union-review.md:31-47`.
- A load-sensitive first test in `apps/mobile/components/PactBand.test.tsx` (5000 ms timeout once under a full check) - Reason: a flake, not the slice's; first case seen today. Reference: run 2 above.
