<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-live-channel-r3 | agent: implement:wp4-live-channel-r3 -->
# Changes: wp4-live-channel-r3 (integration round 3 of the live channel, no-code re-review)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-r3-plan.md`
**Implementation date:** 2026-12-31 (run date from STAGE-INPUT; executed 2027-01-01)
**Cadence:** run-to-handoff (unattended, `/wf-wave` run wf-wave-wp4-live-channel-r3)

Ran unattended; no Agent tool, all work in this agent's context. Skill headers loaded: rpi-implement v1.0.4 `fc18a1a671ed`, rpi-conventions v1.1.13 `67c025802547` (the platform copy and the preloaded copy carry the same header), both equal to the platform's `SKILLS.lock.json`. fabrik-data did not apply: no schema change. Rules read from the worktree's CLAUDE.md (check command `node scripts/check.mjs`), AGENTS.md and services/api/AGENTS.md.

## Summary

Round 3 changes no live-channel code. It corrects DECISIONS item 17 (carried Minor F-m1), moves the allowlist clause to item 18, adds the one-line item 19 that records round 3, and puts back main's one-line `used` map in the scan test's negative control (carried Minor F-m2). The four conflict resolutions and the collision answer were checked again and hold. With the slice staged, `node scripts/check.mjs` exits 0: all 18 steps ok (--fast), pytest 2601 passed and 354 skipped, jest 130 suites with 2017 tests. This passed on the second attempt. The first ran out of disk (C: full, `ENOSPC` in `contracts`); space came back by itself before the rerun. `--full`, which also runs tests/db, could not start because the Docker daemon is not running, so the database tests skipped.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r3-changes.md`: this log.

### Modified

- `docs/DECISIONS.md`: item 17 (`17. **Round 1**`) keeps only round 1's own work and names `services/api/tests/app/test_live_hub.py` as the home of the interleaving and restart tests (F-m1). Item 18 gains the clause about the dropped allowlist entry. New item 19, `**Round 3**`, is the one-line round record.
- `scripts/secret-scan.test.mjs`: the test "on its own repository a stale allowlist entry fails the scan end to end" uses main's one-line `used` map again. The dead `quoted` helper and its comment are gone (F-m2). Against HEAD the file's diff is now one hunk, the `ACCESS_TOKEN_ENV` test.

Both files are staged (index only, no commit). The rest of round 2's staged tree is untouched.

### Removed

- None.

## Validation

### Phase 1: DECISIONS record

- `grep "^17\. \*\*Round 1" docs/DECISIONS.md | grep -c "secret-scan.test.mjs"`: 0. pass
- the same line piped to `grep -c "test_live_hub.py"`: 1. pass
- `grep -c "narrower entry" docs/DECISIONS.md`: 1. pass
- `grep -n "^19\. \*\*Round 3\|^## W14e decisions\|^## David's decisions"`: 1225 / 1247 / 1249, so item 19 sits inside W14e. pass

### Phase 2: Scan test helper

- `node --test scripts/secret-scan.test.mjs`: 13 tests, 13 pass, 0 fail, 0 skipped. pass
- `git diff HEAD -- scripts/secret-scan.test.mjs`: one hunk, 16 insertions (the ACCESS_TOKEN_ENV test only). pass

### Phase 3: Resolution and collision re-confirmation

- Resolution (1): `grep -n "^## W15b decisions\|^## W14e decisions" docs/DECISIONS.md` gives lines 1196 and 1225. Both sections are present. holds
- Resolution (2): `sed -n 5p services/api/AGENTS.md` starts with the moment-job-era intro ("The Python package `cotraining`: ... four entrypoints (`api`, `tick`, `moment`, `media`) ...") and contains "Since W14e (`wp4-live-channel`, E4-6, cotraining-D12) it serves the live channel `/v1/live`, a WebSocket outside the OpenAPI schema ...". holds
- Resolution (3): `sed -n 9,16p services/api/cotraining/app/ports.py` gives `from collections.abc import Callable, Mapping, Sequence` and `from dataclasses import dataclass, field`. holds
- Resolution (4): `services/api/tests/test_settings.py:190` has `assert len(names) == 126`. Its comment's last two lines are `# + 5 push keys (W14c), + 1 email sender key (W14d), + 10 moment-job keys (W15b, W15f)` and `# + 7 live channel keys (W14e)`. holds
- Collision, pg_notify: `grep -rn "LIVE_CHANNEL *=\|pg_notify\|\.notify(" services/api/cotraining` finds only uow.py (the generic `_NOTIFY`, :50, :157), events.py:14 (docstring), live/signals.py:16, :35 (`LIVE_CHANNEL = "ct_live"`), :186 (`uow.notify(LIVE_CHANNEL, ...)`) and live/__init__.py:5. Nothing is under `app/moment`. `MAPPED_TYPES` (signals.py:66) holds session status kinds, the pact endings, `user_blocked` and `user_erasure_requested`. The moment job's kinds `MOMENT_TRIGGERED` and `MOMENT_MISSED` (moment/service.py:79-80) are not in it. no collision
- Collision, outbox: `grep -rn "outbox" services/api/cotraining/app/live .../adapters/db/listen.py` matches only `protocol.py:122-226` `self._outbox`. That is the per-connection `asyncio.Queue` of frames, not the database outbox table. The moment job's database outbox use (`OutboxDrainer`, `enqueue_push`, moment/service.py:57) is untouched by the live code. no collision
- Collision, tick: `entrypoints.py:17-21` gives `ROLES = ("api", "tick", "moment", "media")`, and `JOB_MODULES` maps only tick, moment and media. The live hub is served by `api` only. no collision

### Phase 4: Project-wide validation

- `git diff --name-only` before staging: `docs/DECISIONS.md` and `scripts/secret-scan.test.mjs` only. pass
- `git diff --cached --check`: empty. pass
- `git diff --cached --name-only HEAD -- apps infra scripts/spikes`: empty. pass
- `node scripts/check.mjs --full`: **refused to start.** Output, verbatim: `check: postgres up FAIL (267 ms)` / `check: 1 step(s) failed`. `docker ps` reports: "failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine ... Den angivne fil blev ikke fundet." The Docker daemon is not running. I did not start Docker Desktop.
- `node scripts/check.mjs` (`--fast`, the plan's fallback): **exit 1 on the environment.** These steps passed: secret scan (1586 files, 0 findings), scripts test (127/127), infra verify self-test, infra verify, uv sync, ruff check ("All checks passed!"), ruff format (364 files), mypy (348 files, no issues), pytest (**2601 passed, 354 skipped** in 116.92s; the skips are the tests/db suite with no postgres on 4711), scan (clean). Then `contracts` failed: `Error: ENOSPC: no space left on device, write` from openapi-typescript writing `C:\Users\astma\AppData\Local\Temp\cotraining-contracts-...\src\schema.d.ts`. The steps after it (mobile lint, typecheck and test; web lint, typecheck, test and build) did not run. `df -B1M /c`: 952931 MB used, **0 available**. This is not one of the task's retry causes (tests/db XX000, a deadlock, a jest timeout), so I made no retry: a rerun cannot pass until space is freed.
- Attempt 2, `node scripts/check.mjs` (`--fast`), run after `df` showed 611 MB free (I freed nothing; another process released it): **exit 0**, `check: all 18 steps ok (--fast)`. pytest: 2601 passed, 354 skipped in 150.80s. contracts ok, mobile lint, typecheck and test ok (Test Suites: 130 passed, Tests: 2017 passed), web lint, typecheck, test and build ok. No tests/db, deadlock or jest retry was needed. **pass**
- tests/db: not run on this tree. `--full` needs Docker, whose daemon is down, so the 354 database tests skipped under `--fast` (they fail rather than skip only with `COTRAINING_REQUIRE_DB=1`, i.e. `--full`). Round 3 touched no SQL, migration or Python file.

### Manual verification (pending human)

- Items 17 and 18 now credit each round with its own work. How to verify: read W14e items 17-19 against review F-m1 and the r1 and r2 changes logs. Status: **pending human verification**
- The collision answer holds for the hosted single-database setup. How to verify: the review lead reads signals.py `MAPPED_TYPES` and moment/service.py and confirms that no resource is shared. Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | docs/DECISIONS.md item 17 reworded |
| Step 1.2 | `[x]` | docs/DECISIONS.md item 18 carries the allowlist clause |
| Step 1.3 | `[x]` | docs/DECISIONS.md item 19 added (line 1247) |
| Step 2.1 | `[x]` | scripts/secret-scan.test.mjs: main's `used` line restored |
| Step 3.1 | `[x]` | four resolutions hold (Validation, Phase 3) |
| Step 3.2 | `[x]` | no collision on channel, outbox or tick (Validation, Phase 3) |
| Step 4.1 | `[x]` | both files staged; `--check` empty |
| Step 4.2 | `[x]` | `--full` refused (Docker down, recorded); `--fast` exit 0 on attempt 2 after an ENOSPC on attempt 1 |
| Step 4.3 | `[x]` | no minor fix was needed |
| Step 4.4 | `[x]` | no code failure; nothing handed back |

## Additional or Deviating Changes

- None to source. One note: the plan's Step 3.2 expected no `outbox` hit under app/live. There is one, `protocol.py`'s `self._outbox`, which is a per-connection in-memory frame queue and not the database outbox. So the collision answer stands and the plan was not wrong.
  - Reason: the grep term is broader than the concept it checks.
  - Trace: Step 3.2.
- STATUS.json: not written. The worktree is the CoTraining repository, which has no `delivery/<slug>/` directory, and the stage's dashboard feed is the emitted event.
  - Trace: out-of-band.

## Blockers

None. One environment note for the review lead: `--full` (tests/db against the compose postgres) could not run because the Docker daemon is not running, and I did not start it. If the database tests must run on this tree, start Docker Desktop and run `node scripts/check.mjs --full` in `C:/dev/af-wt/wp4-live-channel-r3`. Drive C: also hit 0 MB free once during this stage (188 GB free afterwards). A low-disk condition on the machine can fail any check with `ENOSPC`.

## Release Summary

Two files changed in round 3 (`docs/DECISIONS.md`, `scripts/secret-scan.test.mjs`), both staged, plus this log. No live-channel or moment-job code changed, no migration, no new dependency, and nothing under apps/, infra/ or scripts/spikes/. Nothing to deploy. `node scripts/check.mjs` exits 0 with the slice staged; `--full` has not run on this tree (Docker down).
