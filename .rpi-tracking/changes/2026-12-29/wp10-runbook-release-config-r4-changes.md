<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: implement:wp10-runbook-release-config-r4 -->
# Changes: wp10-runbook-release-config, re-review round 4 (confirm on main 15ae3bd)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp10-runbook-release-config-r4-plan.md`
**Implementation date:** 2026-12-29
**Cadence:** run-to-handoff (unattended workflow stage; no pause requested)

Rules came from the worktree's `CLAUDE.md`; the rpi-implement skill (1.0.4 | fc18a1a671ed, equal to the platform `SKILLS.lock.json`) and rpi-conventions (1.1.13 | 67c025802547) were read in the platform checkout. No Agent tool was available; everything ran in this context.

## Summary

Round 4 confirms the staged slice (rounds 1 to 3) on the new main 15ae3bd with no integration defect: main's whole delta since round 3's base 94c4633 is `docs/spikes/S-2.md` (1+/1-), which the slice does not stage, and the slice's S-2 lines in `docs/RUNBOOK.md` stay true. The only edit is one line, item 9, in the slice's W10 section of `docs/DECISIONS.md`, recording the round. `node scripts/check.mjs` exits 0 with the slice staged (DB tests skipped, as in round 3).

## Changes

### Added

- `.rpi-tracking/changes/2026-12-29/wp10-runbook-release-config-r4-changes.md`: this log.

### Modified

- `docs/DECISIONS.md`: item 9 added after item 8 in `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)`, before `## David's decisions` (1 insertion, left unstaged on top of the staged rounds 1 to 3).

### Removed

- None.

## Validation

### Phase 1: Re-confirm the base and record round 4

- `git rev-parse HEAD`: pass (`15ae3bd6383f59107d149eea39f456f2dcec6299`).
- `git diff --stat 94c4633 15ae3bd`: pass (`docs/spikes/S-2.md | 2 +-`, the only file).
- `git diff --cached --name-only` outside `.rpi-tracking/`: pass (CLAUDE.md, apps/mobile/AGENTS.md, apps/mobile/eas-submit.test.ts, apps/mobile/eas.json, docs/DECISIONS.md, docs/RELEASE-ANDROID.md, docs/RELEASE-IOS.md, docs/RUNBOOK.md, docs/STORE-METADATA.md; not `docs/spikes/S-2.md`).
- `grep -c "^9\. \*\*Re-review round 4" docs/DECISIONS.md`: pass (1, at line 795, before `## David's decisions`).
- `git diff --stat` (unstaged): pass (`docs/DECISIONS.md | 1 +`, nothing else); nothing under `services/`, `apps/` or `scripts/spikes/` changed in this round.

### Phase 2: Project-wide validation

- `npm ci` at the worktree root: pass (installed `node_modules`, gitignored; `git status` shows no lockfile change).
- `COTRAINING_TEST_DB_PORT=4799 node scripts/check.mjs`, run 1: fail, 1 step: `mobile test`, `components/PactBand.test.tsx` "StreakChip draws {"state":"building","weeks":3}" exceeded Jest's 5000 ms timeout on its first render (1 failed, 1367 passed). Every other step ok, including pytest (1658 passed, 208 skipped), contracts, mobile lint and typecheck. The file is not in this slice, and the failure is a timeout under machine load, not an assertion.
- `COTRAINING_TEST_DB_PORT=4799 node scripts/check.mjs`, run 2 (unchanged tree): **pass, exit 0**, "check: all 18 steps ok (--fast)"; mobile test 86/86 suites, 1368/1368 tests, `apps/mobile/eas-submit.test.ts` among them.

### Manual verification (pending human)

- `check.mjs` with the DB tests on: the lander runs `node scripts/check.mjs` once on a clean compose Postgres before landing and compares any `services/api/tests/db/` red with main (research recorded an identical `ct_owner` password error, SQLSTATE XX000, on main 15ae3bd). How to verify: run the check with the compose stack clean, one DB-test run at a time. Status: **pending human verification**.
- The docs' statements about wp9-report-block-admin (its decisions 4, 8, 10, 11; the 24-hour target; the 404 on an unset allow-list) still match the sibling r4 tree. How to verify: the reviewer compares `C:/dev/af-wt/wp9-report-block-admin-r4` staged content with `docs/RUNBOOK.md:74-75` and `docs/STORE-METADATA.md:122, 134, 145, 161, 184-185`, read only. Status: **pending human verification**.
- `PactBand.test.tsx` timeout: once on run 1, gone on run 2. How to verify: watch for it on main; a second case is a flake-fix slice, not this one. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | HEAD 15ae3bd; main delta only `docs/spikes/S-2.md`; staged set the nine slice files |
| Step 1.2 | `[x]` | `docs/DECISIONS.md` item 9, the plan's text verbatim |
| Step 1.3 | `[x]` | unstaged diff is `docs/DECISIONS.md` only (plus this log) |
| Step 2.1 | `[x]` | exit 0 on run 2 (see Deviating Changes for the DB-port choice) |
| Step 2.2 | `[x]` | `npm ci` run up front, since research had already seen `contracts` fail without it |
| Step 2.3 | `[x]` | no plain DB-test run on the shared Postgres; research's matched red on main cited; check run with `COTRAINING_TEST_DB_PORT=4799` |
| Step 2.4 | `[x]` | no fix needed; item 9 unchanged after writing |

## Additional or Deviating Changes

- Step 2.1 was run directly with `COTRAINING_TEST_DB_PORT=4799` and `npm ci` before it, not first as a plain run.
  - Reason: research Run 1 already recorded the plain run's `tests/db/` red and its identical red on main; another DB-test run on the shared compose Postgres could collide with the sibling slice's run (one DB-test run at a time), and Step 2.3's own instruction is to cite it rather than rerun.
  - Trace: Steps 2.1 to 2.3.
- `check.mjs` was run twice; run 1's single red was a Jest 5 s timeout in `apps/mobile/components/PactBand.test.tsx`, outside the slice. Nothing was changed between the runs.
  - Reason: a timeout under load is not a defect of a docs-and-config slice; one retry, recorded.
  - Trace: Step 2.1.

## Blockers

None.

## Release Summary

One file changed in this round (`docs/DECISIONS.md`, one line); the slice as a whole stays the nine staged files of rounds 1 to 3. Docs and config only: no service, app code, migration or schema change; no deploy, az, gh, eas or store call; no git remote. The lander runs the check once with the DB tests on against a clean compose Postgres. The erasure integration round still owes the STORE-METADATA deletion lines (union F-m1) and the RUNBOOK hosted erasure login open item (union F-m2); round 3's two Minors (STORE-METADATA:7, :184) stay for the next touch.
