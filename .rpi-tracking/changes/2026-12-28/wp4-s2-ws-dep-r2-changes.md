<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-s2-ws-dep-r2 | agent: implement:wp4-s2-ws-dep-r2 -->
# Changes: wp4-s2-ws-dep re-review round 2 (confirm the rebase integration)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-s2-ws-dep-r2-plan.md`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended, wf-wave)

## Summary

The rebase of slice `wp4-s2-ws-dep` onto main (600ee3f, 503c803) was read again and holds, so there was no integration defect to fix. Precondition 4 in `docs/spikes/S-2.md` is main's 600ee3f text: the staged diff has no hunk at line 38, and `git diff 600ee3f HEAD -- docs/spikes/S-2.md` is empty. Precondition 5 and open question 5 are this slice's text and agree with each other. In `docs/DECISIONS.md`, the slice's section is a pure addition after main's two W9 sections (wp4-spike-s2-minors, wp6-pact-profile-streak), both whole, and before `## David's decisions`. The staged tree has 4 deletions in all, each a line the slice deliberately replaced. The only edit this round is item 6 of the slice's DECISIONS section, which records round 2 in one line. The uvicorn loopback test passes (3 passed), and `node scripts/check.mjs --keep-going` exits 0 with all 18 steps green and the slice staged.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-r2-changes.md`: this log.

### Modified

- `docs/DECISIONS.md`: item 6 appended to "W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)", one line recording round 2. Staged (`git add`), so the file's staged diff against HEAD is now `11 0`.

### Removed

- None.

## Validation

### Phase 1: Re-confirm the integration

- `git diff --cached docs/spikes/S-2.md docs/DECISIONS.md`: pass. S-2.md has two hunks, open question 5 (line 31) and precondition 5 (line 39), and none at line 38. DECISIONS has one 10-line pure addition, at 768-777, after the wp6-pact-profile-streak section and before `## David's decisions` (`grep -n "^## "`: 751 minors, 762 pact-profile, 768 ws-dep, 778 David's decisions).
- `git diff --stat 600ee3f HEAD -- docs/spikes/S-2.md`: empty, so HEAD's precondition 4 is 600ee3f's text.
- `git diff --cached --numstat`: pass. 4 deletions in all: S-2.md 2/2 and services/api/AGENTS.md 2/2. pyproject +1, uv.lock +22, test +92 and DECISIONS +10 have no deletions.

### Phase 2: Record round 2

- `git diff --cached --numstat -- docs services`: DECISIONS `11 0`, and the rest unchanged from round 1. `git diff --quiet docs/DECISIONS.md`: pass (nothing unstaged).
- `git diff --cached --name-only -- apps packages infra scripts/spikes`: empty.

### Phase 3: Project-wide validation

- `uv run --offline pytest tests/http/test_spike_s2_uvicorn.py -v` (from `services/api`): pass, `3 passed in 1.02s`.
- `npm ci --offline` at the worktree root: pass, exit 0 from the local cache with no registry call. `node_modules/.bin/openapi-typescript` is present, and `package-lock.json` is unchanged. This fixed the research's `contracts` environment gap.
- `node scripts/check.mjs`, run 1: exit 1. Every step was ok up to `mobile test`, which FAILed with 1 of 1362 tests: `components/PactBand.test.tsx:46`, "Exceeded timeout of 5000 ms". This was the first jest run on the fresh install, with a cold transform cache. The test is under apps/, which this slice does not touch.
- `node scripts/check.mjs`, run 2: exit 1 on `pytest`: 1866 passed, then 2 teardown errors in `tests/db/test_trigger.py` and `tests/db/test_uow.py`: `DependentObjectsStillExistError: role "ct_owner" cannot be dropped ... 24 objects in database ct_test_<other>`. The local Postgres is shared, and the cluster-wide role was in use by another database at the same moment.
- `node scripts/check.mjs`, run 3: exit 1 on `pytest`: 6 failed and 20 errors, all in `tests/db/`, all role or catalog collisions (`UniqueViolationError`, `DependentObjectsStillExistError`, "already exists") of the same shared-cluster kind. No non-DB test failed.
- `node scripts/check.mjs --keep-going`, run 4: **pass, exit 0**, `check: all 18 steps ok (--fast)`. pytest had 1866 passed, mobile test 1362 of 1362, and the contracts, mobile and web lint, typecheck, web test and web build steps were all ok.

### Manual verification (pending human)

- The plan's only manual item (rerun check.mjs with root `node_modules` if it could not reach exit 0 offline) is moot: the offline install worked, and run 4 exited 0 here. The main session's usual check before landing still applies. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | Staged hunks are exactly the ones research cites; no hunk at S-2.md:38 |
| Step 1.2 | `[x]` | 4 deletions, each deliberate |
| Step 2.1 | `[x]` | `docs/DECISIONS.md` item 6 |
| Step 2.2 | `[x]` | Staged; nothing unstaged |
| Step 3.1 | `[x]` | 3 passed |
| Step 3.2 | `[x]` | `npm ci --offline` exit 0, lock unchanged |
| Step 3.3 | `[x]` | Exit 0 on run 4 (see Validation for runs 1 to 3) |
| Step 3.4 | `[x]` | No wording or numbering fix needed |
| Step 3.5 | `[x]` | No slice test failure and no integration defect; the failures in runs 1 to 3 are environmental (see Additional or Deviating Changes) |

## Additional or Deviating Changes

- check.mjs was run four times, not once. The last run used `--keep-going`, a flag the script already supports.
  - Reason: runs 1 to 3 failed on causes outside the slice: a cold-cache jest timeout in apps/mobile, then DB role collisions on the shared local Postgres. The likely cause of the collisions is a parallel wave's DB tests running at the same moment (cotraining's one-DB-test-run-at-a-time rule). I did not confirm that: listing processes was refused by the permission classifier, so I did not inspect them. Run 4 was green on every step, on the same staged tree.
  - Trace: Step 3.3.
- `node_modules/` (gitignored) was installed in the worktree by `npm ci --offline`. No tracked file changed.
  - Trace: Step 3.2.

## Blockers

None.

## Release Summary

One tracked file changed this round: `docs/DECISIONS.md`, +1 line, staged. The slice is otherwise round 1 as staged: `websockets==15.0.1` in `services/api/pyproject.toml` and `uv.lock`, the loopback test, `services/api/AGENTS.md`, S-2.md precondition 5 and open question 5, and the slice's DECISIONS section. Nothing was deployed and no remote or network call was made. The gitignored `node_modules/` now exists in this worktree. Note for landing: if the main session's check.mjs fails only in `tests/db/` with role or duplicate-key errors, check whether another DB test run is active and rerun alone.
