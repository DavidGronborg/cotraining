<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-live-channel-r2 | agent: implement:wp4-live-channel-r2 -->
# Changes: wp4-live-channel-r2 (rework round 2 of the live channel)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-r2-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended in `/wf-wave`; STAGE-INPUT `autonomy` pause applies to the workflow's gates, not to plan phases)

Ran unattended in `/wf-wave` in the worktree `C:/dev/af-wt/wp4-live-channel-r2` (repo cotraining, branch `run/wp4-live-channel-r2`, HEAD 9d8cb16). The worktree's `CLAUDE.md` gives the commands (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`); both installs ran. No Agent tool: all work ran in this agent's context. No production code changed.

## Summary

Round 2 fixes the carried review's open items with docs and tests only. The services/api AGENTS.md D6 line now starts from main's line, states that cotraining-D12 lifts the build lock on all WP4 I/O (camera, upload, media processing, the moment job, push delivery and the live channel), and keeps main's push-switch sentence and the S-2 echo note (F-M2 / RT16). The secret-scan test's allowed arm now uses the real `ACCESS_TOKEN_ENV` constant line and proves both directions: allowed with main's entry, found without it, while the four value-assignment shapes are still found (F-M1 / F-m4 / RT20). The subscribe/access-signal interleaving test no longer polls `asyncio.Lock._waiters`: it swaps in a lock subclass whose public `acquire` sets a contention event (F-m5 / RT17). DECISIONS item 17 now describes the kept allowlist entry, and item 18 records round 2 in one line.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r2-changes.md`: this log.

### Modified

- `services/api/AGENTS.md`: the `- D6:` bullet. It is main's line with "is no base for `/v1/live`" changed to "shares no code with `/v1/live`", and the D12 sentence widened to all six WP4 I/O items, the hosted dev environment, David's devices and THREAT-MODEL 5A. The push sender sentence (`COTRAINING_PUSH_SENDER`, off by default, no Expo SDK) is kept.
- `scripts/secret-scan.test.mjs`: test renamed to `the Expo access-token entry allows the quoted constant line, never a value assigned to the variable`. The allowed arm is the `ACCESS_TOKEN_ENV` constant line (built by concatenation). It is asserted `[]` with `ALLOWLIST` and one `generic-assignment` finding with main's entry filtered out, and the filter must remove exactly one entry. The four assignment shapes are unchanged.
- `services/api/tests/app/test_live_hub.py`: new `_ContendedLock(asyncio.Lock)` (its `acquire` sets `contended` when the lock is already held), installed as `world.live_hub._serial` through `monkeypatch` before `connect`. `test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow` clears the event once the subscribe holds the lock and waits on it with `asyncio.wait_for(..., WAIT_SECONDS)` in place of the 200-step `_waiters` poll. `from typing import Literal` is added for the override's return type.
- `docs/DECISIONS.md`, W14e section: item 17 now states the D6 line carries D12's full scope and that the round-1 allowlist entry was dropped at the rebase in favour of wp1-signin-live's narrower `ACCESS_TOKEN_ENV = "..."` line entry. New item 18 is the one-line round-2 record.

### Removed

- None.

## Validation

### Characterisation (before any edit, staged round-1 tree)

- `node --test scripts/secret-scan.test.mjs`: pass (13 / 0).
- `uv run --project services/api pytest services/api/tests/app/test_live_hub.py -q`: pass (58 passed).

### Phase 1: Docs

- D6 check: `grep -c "^- D6" services/api/AGENTS.md` gives 1. The line contains `camera`, `upload`, `media`, `moment job`, `push`, `live channel`, `COTRAINING_PUSH_SENDER`, `shares no code with` and `/spike/s2/ws` (all present). `git diff --stat -- services/api/AGENTS.md` before staging showed 1 insertion and 1 deletion.
- `grep -n "^18\. \*\*Round 2\|^## David's decisions" docs/DECISIONS.md`: item 18 at line 1217, above `## David's decisions` at 1219. Item 17 no longer says the scan "gains" an entry.

### Phase 2: Tests

- `node --test scripts/secret-scan.test.mjs`: pass (13 / 0).
- Negative control 1: main's `ACCESS_TOKEN_ENV` entry was deleted from `scripts/secret-scan.mjs` in the working tree only (7 lines). The run gave 12 / 1, failing `not ok 3 - the Expo access-token entry allows the quoted constant line, never a value assigned to the variable` (suite `allowlist`). Restored with `git checkout -- scripts/secret-scan.mjs`, and `git diff --quiet HEAD -- scripts/secret-scan.mjs` exits 0.
- `uv run --project services/api pytest services/api/tests/app/test_live_hub.py -q -k "block_queued or listener_restarts or gap"`: pass (7 passed).
- Negative control 2: `async with self._serial:` in `LiveHub.subscribe` (hub.py:194) was replaced by `if True:` in the working tree only. `-k block_queued` then fails with `TimeoutError` on the contention wait. Restored from the index with `git restore --worktree services/api/cotraining/app/live/hub.py`, and `git diff --quiet -- services/api/cotraining/app/live/hub.py` exits 0. The staged copy is intact (287 insertions vs HEAD, round 1's file).
- `grep -rn --include=*.py _waiters services/api/tests`: nothing (a stale `__pycache__` `.pyc` matched a plain grep; it is untracked build output).
- `ruff check`, `ruff format --check`, `mypy` on `tests/app/test_live_hub.py`: pass after the fix below.

### Phase 3: Project-wide validation (slice staged)

- `uv sync --project services/api` (implicitly via the first `uv run`, which created `.venv`, 45 packages): pass. `npm ci`: exit 0 (deprecation warnings only).
- `node scripts/check.mjs` run 1: exit 1, **mypy** only: `tests/app/test_live_hub.py:369: Return type "Coroutine[Any, Any, bool]" of "acquire" incompatible with ... "Literal[True]"`. Fixed inline (Step 3.4: `-> Literal[True]`); not a retry under the load rule.
- `node scripts/check.mjs` run 2: exit 1, pytest only: 2872 passed, 1 error. The error was at the setup of `tests/http/test_stats_routes.py::test_the_ledger_and_the_creditors_settle`, `OSError: [WinError 10055]` (the system ran out of socket buffer space under the parallel slices' load). That file is not this slice's. Rerun alone it passed (4 passed).
- `node scripts/check.mjs` run 3: exit 1, pytest only: 1 failed, 2872 passed. `tests/db/test_migration.py::test_downgrade_drops_the_roles_nothing_else_uses` saw the cluster-wide roles (`ct_owner`, `ct_api`, `ct_jobs`, `ct_erasure`, `ct_readonly`) still present, because the parallel slices' databases on the shared Postgres use them. This is the task's tests/db retry rule: retry 1 of 12.
- `node scripts/check.mjs` retry 1 (21:47 UTC, after a 60 s wait): **exit 0**, `check: all 18 steps ok (--fast)`. Pytest 2873 passed, mobile 2017 passed. Secret scan, scripts test, infra verify, ruff, mypy, scan, contracts, mobile lint/typecheck/test and web lint/typecheck/test/build were all ok.
- Scope: `git diff --cached --stat HEAD` against round 1's staged set adds changes only in `services/api/AGENTS.md`, `scripts/secret-scan.test.mjs`, `services/api/tests/app/test_live_hub.py`, `docs/DECISIONS.md` and this log. There is no change to `scripts/secret-scan.mjs`, `hub.py`, `apps/`, `infra/`, `scripts/spikes/`, lockfiles or migrations.

### Manual verification (pending human)

- The D6 line matches D12's scope. How to verify: read `services/api/AGENTS.md` `- D6:` against `delivery/cotraining/decisions/2026-12-31-2.md:8` in the platform repo. Status: **pending human verification**.
- The landed D6 line agrees with the parallel slices' wording (wp4-media-pipeline-r2, wp4-moment-job-r1). How to verify: the union review compares the line after they land. Status: **pending human verification**.

## Rework 2

Work list: the carried review `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-r1-review-carried.md` and the task's open findings (STAGE-INPUT `reviewPath` is null; the task names the carried review).

| Finding | Files changed | Note |
|---|---|---|
| F-M2 / union RT16 (Major) | `services/api/AGENTS.md` | D6 states D12 lifts the build lock for all WP4 I/O (six items). Main's push-switch sentence and the S-2 echo note are kept. |
| F-M1 (RT1/RT2) + F-m4 / union RT20 | `scripts/secret-scan.test.mjs` | The allowed arm is the `ACCESS_TOKEN_ENV` line, proven allowed with main's entry and found without it (negative control 1). A synthetic value assigned to the variable is still found in four shapes. `scripts/secret-scan.mjs` is unchanged (main's entry kept). |
| F-m5 / union RT17 | `services/api/tests/app/test_live_hub.py` | Contention event on a lock subclass replaces the `_waiters` poll (negative control 2). |
| F-m1 (RT4) | (confirmed, same test as RT17) | The interleaving test still pauses the subscribe in its access read with the block's signal queued and passes. |
| F-m2 (RT5) | none (confirmed) | `test_the_listener_restarts_for_a_connection_after_the_last_one_left` passes (in the `-k` run and the check's pytest). |
| F-m3 (RT13) | none (confirmed) | DECISIONS item 11 already notes the gap re-check's cost under the serial lock. |
| Fail-closed gap re-check | none (confirmed) | `hub.py` has no change from this round. The gap tests (block and erasure lost in a gap, raising re-check closes 1013) pass. |
| DECISIONS item 17 / round-2 line | `docs/DECISIONS.md` | Item 17 corrected to the kept entry, item 18 added. |

Paths dirty at start that I did not write (round 1's staged work, the r2 plan and research) were left as they were. None looked stray.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `services/api/AGENTS.md` D6 bullet |
| Step 1.2 | `[x]` | `docs/DECISIONS.md` item 17 |
| Step 1.3 | `[x]` | `docs/DECISIONS.md` item 18 |
| Step 2.1 | `[x]` | `scripts/secret-scan.test.mjs`; negative control 1 |
| Step 2.2 | `[x]` | `services/api/tests/app/test_live_hub.py`; negative control 2 |
| Step 3.1 | `[x]` | `node scripts/check.mjs` (see Phase 3) |
| Step 3.2 | `[x]` | gap tests pass; `git diff -- services/api/cotraining/app/live/hub.py` empty |
| Step 3.3 | `[x]` | this log |
| Step 3.4 | `[x]` | mypy override type fixed inline (`Literal[True]`) |

## Additional or Deviating Changes

- `_ContendedLock.acquire` returns `Literal[True]`, not `bool` as the plan wrote, and the test module imports `typing.Literal`.
  - Reason: mypy strict rejects narrowing the override's return type away from typeshed's `Literal[True]`.
  - Trace: Step 2.2 / Step 3.4.
- The tracking text names the token variable and the constant line, and never writes a value assigned to it (plan §Standards).
  - Reason: repo rule, "tracking text describes a secret-shaped literal, never reproduces it".
  - Trace: Step 3.3.

## Blockers

None.

## Release Summary

Four files changed, plus this log: one docs line, one DECISIONS line corrected and one added, and two tests. There is no production-code change, no migration, no dependency and no edit under `apps/`, `infra/` or `scripts/spikes/`. Nothing to deploy. The union review should compare the D6 line with the parallel WP4 slices' wording when they land.
