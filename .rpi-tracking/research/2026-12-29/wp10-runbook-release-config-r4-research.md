<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: research:wp10-runbook-release-config-r4 -->
# Research: wp10-runbook-release-config, re-review round 4 (confirm on new main 15ae3bd)

**Commit:** 15ae3bd6383f59107d149eea39f456f2dcec6299
**Branch:** run/wp10-runbook-release-config-r4
**Repo:** cotraining (external repository C:/dev/cotraining; worktree C:/dev/af-wt/wp10-runbook-release-config-r4)
**Date:** 2026-12-29

Round 3 of this slice read Complete at 94c4633 but its wave was not landed, because of the erasure slice (union review of wave wf-wave-wp9-report-block-admin-r3, F-C1 and F-M1). Main has since gained 15ae3bd. This round confirms the slice still holds on the new main, changes nothing unless an integration defect appears, and records round 4 in one line of the slice's DECISIONS section. Docs and config only. Rules come from the worktree's CLAUDE.md and AGENTS.md; the rpi skills and lock were read in the platform checkout (rpi-research 1.1.0 | e8878b30dd5a, rpi-conventions 1.1.13 | 67c025802547).

## Scope and Success Criteria

- Scope: in, whether rounds 1 to 3 (STORE-METADATA, RUNBOOK, RELEASE-ANDROID, RELEASE-IOS, eas.json submit profile and test, DECISIONS W10 section, AGENTS/CLAUDE lines) still apply on 15ae3bd, and what the sibling wp9-report-block-admin-r4 and the later erasure round mean for them. Out: any edit to `services/`, `apps/` code or `scripts/spikes/`; the erasure integration round's own edits (union F-m1, F-m2); the two round-3 Minors.
- Assumptions: the sibling wp9-report-block-admin-r4 (worktree C:/dev/af-wt/wp9-report-block-admin-r4 at 15ae3bd) lands beside this slice, as the task says; round 3's claims about it, verified against its r3 tree, carry over unchanged; no sibling code change was staged when round 3 was checked beyond what that review read (not re-read in this round, see Open Decisions).
- Success criteria for this research:
  - the planner can begin without re-investigating what main gained or whether it touches this slice;
  - the verification state of `node scripts/check.mjs` here is stated with its cause.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` could not run (it resolved a stale r3 worktree path and exited 128), so the search was done by hand in the worktree: `git log --all -i -F --grep` and `-S` for `RELEASE-ANDROID`, `STORE-METADATA` and `wp10-runbook-release-config`; `git branch -a --list "*wp10-runbook*"`; `git worktree list`. The only commit hit is 0996608 (a W9c union review log of another slice that mentions the slug), unrelated. The branches `run/wp10-runbook-release-config`, `-r2`, `-r3`, `-r4` are this slice's own rounds, none merged: main 15ae3bd has no `docs/RELEASE-ANDROID.md`, `docs/RUNBOOK.md` or `docs/STORE-METADATA.md` (they are staged adds here, `git status`).
- Task kind: change - STAGE-INPUT taskKind; the task confirms an existing, staged slice.
- Premise: CONFIRMED - the premise is that main moved by one docs-only change that does not touch the slice. `git diff --stat 94c4633 15ae3bd` lists one file: `docs/spikes/S-2.md`, 1 insertion and 1 deletion (commit 15ae3bd, precondition 3 names Storage Queue Data Contributor). `git diff --cached --name-only` outside `.rpi-tracking/` lists CLAUDE.md, apps/mobile/AGENTS.md, apps/mobile/eas-submit.test.ts, apps/mobile/eas.json, docs/DECISIONS.md, docs/RELEASE-ANDROID.md, docs/RELEASE-IOS.md, docs/RUNBOOK.md, docs/STORE-METADATA.md: no overlap with `docs/spikes/S-2.md`. The worktree HEAD is 15ae3bd, so the slice is staged on the new main with no rebase.

## Research Questions

- Does 15ae3bd change any file or statement the slice depends on? Answer: no (below).
- Do the slice's references to spike S-2 stay true? Answer: yes.
- Does the union review's open work (F-C1, F-M1, F-m1, F-m2) need anything from this slice now? Answer: no; it is the erasure integration round's.
- What is the state of `node scripts/check.mjs` on this tree? Answer: see Evidence; not exit 0 here for two reasons that are not the slice's.

## Selected Approach

Confirm and record only: no edit to any slice file; the implement stage adds one line for round 4 to the slice's `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)` section as decision 9 (it follows decision 8, the round-3 entry).

**Rationale:** The only change on main since the reviewed base is a one-line edit of `docs/spikes/S-2.md`, a file the slice does not stage. The slice cites S-2 in two places only, as a spike that has not run and as the cold-start open item, and both stay true. The union review found wp10 and wp9-report-block-admin a clean pair and left only two later edits for the erasure round.

**Pattern reference:** the round entries in `docs/DECISIONS.md:783-794` (items 6 to 8 are one paragraph each, naming the round, its cause and its branch).

**Implementation impact (preview, not a plan):**

- `docs/DECISIONS.md`: one line added as item 9 of the W10 section, after the round-3 item 8 at the end of that section (before `## David's decisions`). Suggested content: round 4 (branch `run/wp10-runbook-release-config-r4`, cut from main 15ae3bd) re-confirmed rounds 1 to 3 on the new main; main's only change, `docs/spikes/S-2.md`, does not touch this slice; no file changed; the erasure integration round later updates the STORE-METADATA deletion lines (union F-m1) and the RUNBOOK open items on the hosted erasure login (union F-m2); item 8's assumption that wp9-report-block-admin lands with this slice still holds only if it does.
- Nothing else.

## Evidence

### Codebase

- `git rev-parse HEAD` in the worktree: 15ae3bd6383f59107d149eea39f456f2dcec6299; branch `run/wp10-runbook-release-config-r4`.
- `git diff --stat 94c4633 15ae3bd`: `docs/spikes/S-2.md | 2 +-`, the whole delta from round 3's base to now.
- `docs/RUNBOOK.md:55` and `:85` - the only S-2 references: "spike S-2 has not run, `docs/spikes/S-2.md`" and the open item "The cold-start time after idle (spike S-2)". 15ae3bd records a first hosted S-2 run that stopped in trial 1 on a queue-role gap, so S-2 still has no cold-start figure and both lines stay true.
- `docs/DECISIONS.md:783` starts the slice's W10 section; items 1 to 8 are present, item 8 is round 3; `## David's decisions` follows. There is no item 9.
- `docs/RUNBOOK.md:74` (report queue, decisions 4, 8, 10, 11 of wp9-report-block-admin) and `:86` (hosted `COTRAINING_ADMIN_SUBJECTS` open item) are as round 3 left them; round 3's review fact-checked each against the sibling r3 tree (`.rpi-tracking/reviews/2026-12-29/wp10-runbook-release-config-r3-review.md:54`).
- Sibling worktree `C:/dev/af-wt/wp9-report-block-admin-r4` is at 15ae3bd (`git worktree list`), so it is also cut from the new main. Its staged content was not re-read in this research (see Open Decisions).
- Union review (`C:/dev/af-wt/w10c-union/.rpi-tracking/reviews/2026-12-29/wf-wave-wp9-report-block-admin-r3-union-review.md`): lines 68 say wp10 against wp9-report-block-admin holds; F-m1 (`:51-53`, STORE-METADATA lines 155 and 182, "`DELETE /me` not landed") and F-m2 (`:54-56`, RUNBOOK open items miss the hosted erasure login) are assigned to the erasure integration round; F-C1 and F-M1 are the erasure slice's merge defect. None asks a change of this slice.
- Round 3 review (`.../reviews/2026-12-29/wp10-runbook-release-config-r3-review.md`): Complete, 0 critical, 0 major, 2 minor (F-m1 STORE-METADATA:184 hosted admin allow-list not named in the UGC VERIFY row; F-m2 STORE-METADATA:7 Status list omits reporting and blocking), both flagged "a later docs round or the next touch". The task says change nothing unless an integration defect; neither is one.

### Verification state (`node scripts/check.mjs`, run in the worktree with the slice staged)

- Run 1 (compose Postgres on 127.0.0.1:4711 up): secret scan, scripts test, infra verify, uv sync, ruff, mypy ok; `pytest FAIL`: 5 failed, 1836 passed, 25 errors, all in `services/api/tests/db/`, e.g. `test_trigger.py` errors "setting the password of role ct_owner failed (SQLSTATE XX000)". The same file run in the main checkout C:/dev/cotraining (clean tree, HEAD 15ae3bd) errors the same way, so the cause is the shared compose Postgres state, not this slice (docs and config only). Round 3 ran with Docker down, so these tests were skipped there.
- Run 2 (`COTRAINING_TEST_DB_PORT=4799`, so the DB tests skip, matching round 3's condition): every step ok through pytest (1 step: `contracts` FAIL, "openapi-typescript is not installed: run `npm ci` at the repository root"). The worktree has no `node_modules`, so `contracts` and any later Node step cannot run here. An attempt to junction the main checkout's `node_modules` was refused by the permission layer and not retried.
- Net: `check.mjs` is not exit 0 in this worktree today, for environmental reasons only (a shared compose Postgres in a bad role state; no `npm ci`). The slice's own test, `apps/mobile/eas-submit.test.ts`, is a Node test that needs those modules and so was not run in this round; round 3 recorded it passing at 94c4633 and neither it nor `eas.json` changed.

### Conventions Observed

- One `## W10 decisions` section per slice, numbered items, each rework round a single item naming its branch and cause - `docs/DECISIONS.md:783-794`.
- Three slices each insert their own W10 section at the same line 782; the union keeps every block byte for byte (union review RT6, `:85`).

## Alternatives Evaluated

### Alternative A: also fix round 3's two Minors (STORE-METADATA:7 and :184)

- Summary: add "reporting and blocking" to the Status list and the unwired admin allow-list to the UGC VERIFY row.
- Pros: closes both findings.
- Cons: widens the diff past "change nothing"; the erasure round will edit STORE-METADATA lines 155 and 182 and RUNBOOK open items shortly, and extra edits to the same file add rebase conflicts for the seals.
- Rejected because: the task limits changes to an integration defect, and round 3's review itself deferred both to the next touch.

### Alternative B: rewrite the open-items lines now for the erasure round (union F-m1, F-m2)

- Summary: update the deletion rows and the RUNBOOK erasure login item in this slice.
- Pros: the docs would be right the moment the erasure slice lands.
- Cons: the erasure slice is not on main; the lines would claim code that does not exist, the same defect round 2 had against wp9-report-block-admin.
- Rejected because: the task says the erasure integration round updates them with its code.

## Open Decisions for the User

- The check cannot reach exit 0 in this worktree (Postgres role state and missing `node_modules`) - Recommendation: before landing, David or the lander runs `node scripts/check.mjs` once after `npm ci`, with the compose Postgres in a clean state (one DB-test run at a time), and the lander confirms main's red on `tests/db/test_trigger.py` is the same; otherwise accept round 3's pass, since no checked file changed.
- Whether wp9-report-block-admin-r4 changed any statement the docs make (decision numbers 4, 8, 10, 11; the 24-hour target; the 404 on an unset allow-list) - Recommendation: the review of this round compares the staged sibling tree at C:/dev/af-wt/wp9-report-block-admin-r4 with `docs/RUNBOOK.md:74-75` and `docs/STORE-METADATA.md:122, 134, 145, 161, 184-185`, read only; this research did not.

## Potential Next Research

- The erasure integration round (union F-C1, F-M1, F-m1, F-m2) - Reason: it edits STORE-METADATA deletion rows and the RUNBOOK open items. Reference: union review above.
- The two round-3 Minors (STORE-METADATA:7 and :184) - Reason: wording gaps, fold into that round's touch of the file. Reference: round 3 review `:37-42`.
