<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r4 | agent: research:wp2-event-store-roles-r4 -->
# Research: wp2-event-store-roles round 4 (verify and review)

**Commit:** 7ebde7053db083d8bff9c9ca6b710964238501bf
**Branch:** run/wp2-event-store-roles-r4
**Repo:** cotraining (worktree C:/dev/af-wt/wp2-event-store-roles-r4)
**Date:** 2026-12-21

Round 4 of the W2 slice `wp2-event-store-roles` is a verify-and-review round. Round 3 was blocked because two lines to reword sat in a prior round's research artefact; the main session reworded them and committed it as round 3 (7ebde70). This research confirms the three checks the task names on the rebased tree (dom-state-machines landed on main beside this slice). Nothing failed, so nothing needs fixing. No constant is quoted here: the revision-0001 prefix is described, never written out.

## Scope and Success Criteria

- Scope in: `node scripts/secret-scan.mjs` on the tracked tree; `node scripts/check.mjs --full`; `docs/DECISIONS.md` order and readability for every W2 section; `services/api/AGENTS.md` readability. Out: `services/api/cotraining/domain/`, any source change, any cloud call or git remote.
- Assumptions: (1) worktree HEAD 7ebde70 is the round-3 commit and is the state this round verifies; (2) `npm ci` and `uv sync` were run in this worktree before the checks (they were); (3) Docker was available locally for the compose smoke of `--full`.
- Success criteria for this research:
  - the planner can see that all checks pass today, with commands and results below, so the round needs no source edit;
  - the only remaining action is to commit this round's artefacts with the scan still at 0 findings.

### Start Gates

- Already shipped: NO - the platform's `scripts/already-shipped.mjs` exited 0 but reported that its git grep in the stale worktree directory `C:/dev/af-wt/wp2-event-store-roles-r3` failed (exit 128, not a repository), so its result is not trusted. The same search by hand in the r4 worktree: `git branch -a --list "*wp2-event-store-roles*"` lists only the slice's own branches r1 to r4; `git log --all --grep=wp2-event-store-roles` hits only this slice's round commits (676b455, beb05f6, 7ebde70 and their counterparts on the other round branches); `git -C C:/dev/cotraining log main` shows no wp2-event-store-roles commit on main. Disposition: same slice, earlier rounds, not merged to main; this round continues it by design.
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - (a) round 3 is committed: `git log -1` is 7ebde70 "wp2-event-store-roles: round 3"; (b) the allowlist entry stays per decision 16: docs/DECISIONS.md:176; (c) dom-state-machines is on this tree: DECISIONS.md:136 holds its section and `git log` shows 93d895a below the slice rounds; (d) main is an ancestor of HEAD (`git merge-base --is-ancestor main HEAD` true).

## Research Questions

1. Does `node scripts/secret-scan.mjs` report 0 findings on the tracked tree?
2. Does `node scripts/check.mjs --full` exit 0 on this rebased tree?
3. Does docs/DECISIONS.md read correctly and in order for every W2 section after the rebase joined both sides?
4. Does services/api/AGENTS.md still read correctly?

## Selected Approach

No source change: commit this round's artefacts only.

**Rationale:** All four questions answer yes with the evidence below, and the task says to fix only what fails. Round 3's change (the two reworded lines) is already committed and the scan is clean, so there is nothing to patch.

**Pattern reference:** `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r3-changes.md` (option b) and docs/DECISIONS.md:175-176 (decisions 15 and 16).

**Implementation impact (preview, not a plan):**

- `.rpi-tracking/` artefacts of round 4 only (research, plan, changes, review).
- Run the scan again with those artefacts staged, since each must describe the prefix constant and never quote it.

## Evidence

### Codebase

- Scan: `node scripts/secret-scan.mjs` printed `secret-scan: 259 files, 0 findings`, exit 0, with the worktree clean (`git status --short` empty). Five oversized PNGs under design/art are skipped by design (over 2097152 bytes).
- Full check: `node scripts/check.mjs --full` exit 0, last line `check: all 16 steps ok (--full)`; ruff `All checks passed!`; pytest `845 passed in 22.53s`; mobile `Test Suites: 10 passed, 10 total`; compose smoke: six containers healthy, `GET http://127.0.0.1:4710/health -> 200 {"status":"ok"}`, then down with the volume removed (`compose smoke ok (22451 ms)`). `--full` sets `COTRAINING_REQUIRE_DB=1` (services/api/AGENTS.md, Commands paragraph on migrations), so no database test skipped silently.
- docs/DECISIONS.md (194 lines): no conflict markers (grep found none). Section order by heading line: ADRs :5, W0 :17, W1a mobile shell :32, W1a infra :54, W1b :80, W2 dom-time-rules :94, W2 dom-moment-draw :108, W2 wp8-tokens-contrast :123, W2 dom-state-machines :136, W2 wp2-event-store-roles :157, David's decisions :178, Spec inconsistencies :184. Each W2 section numbers its decisions from 1 without gap or repeat: time-rules 1-9, moment-draw 1-10, tokens 1-8, state-machines 1-16, event-store 1-16 (lines :98-106, :112-121, :127-134, :140-155, :161-176). The state-machines section (landed on main) and this slice's section do not interleave.
- services/api/AGENTS.md (60 lines): the Overview names `cotraining.domain.moment_draw` and the idle jobs (:3); Boundaries list `cotraining.adapters.db` with roles and grants and the `run_command` rule; Commands include `alembic upgrade head`, `pytest tests/db -rs` and the role password variables; Conventions carry the migration freeze rule and the append-only `domain_events` rule. It contradicts nothing in CLAUDE.md's Commands table.
- Round-3 state: decision 16 at DECISIONS.md:176 records F-m1 and F-m2 as decided: the placeholder allowlist entry in scripts/secret-scan.mjs stays, without a `rules` list.

### External

- None needed.

### Conventions Observed

- Decisions numbered per section, one line each, with the round and review finding id in parentheses where a later round changed it - DECISIONS.md:136-176.
- Artefacts name the prefix constant's identifier and never its value - DECISIONS.md:175.
- Repo verification is `node scripts/check.mjs`; `--full` adds the compose smoke - CLAUDE.md Commands.

## Alternatives Evaluated

### Alternative A: Edit docs or AGENTS.md for style

- Summary: reflow wording in DECISIONS.md or services/api/AGENTS.md while verifying.
- Pros: none the task asks for.
- Cons: widens the diff past what failed; DECISIONS.md also holds other slices' sections.
- Rejected because: the task says fix only what fails, and nothing failed (Evidence, Codebase).

### Alternative B: Drop the allowlist entry now

- Summary: remove the scan allowlist entry, the better end state decision 16 names.
- Pros: a smaller allowlist.
- Cons: the stale-entry test in scripts/secret-scan.test.mjs quotes every value entry; that file is not this slice's.
- Rejected because: decision 16 (DECISIONS.md:176) and the task both decide that the entry stays.

## Open Decisions for the User

- None blocking. For information: the platform's `scripts/already-shipped.mjs` fails its search on a stale directory `C:/dev/af-wt/wp2-event-store-roles-r3` (not a repository) yet exits 0; the by-hand search above covers it. Recommendation: remove the stale directory when worktrees are next tidied; it is outside this slice.
- Dropping the allowlist entry (decision 16) stays for a later slice that owns `scripts/secret-scan.test.mjs`.

## Potential Next Research

- Drop the placeholder allowlist entry - Reason: the better end state, blocked only by a test file this slice does not own. Reference: docs/DECISIONS.md:176.
