<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-s2-ws-dep | agent: implement:wp4-s2-ws-dep -->
# Changes: wp4-s2-ws-dep (lock `websockets==15.0.1`, prove a real uvicorn upgrade)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-s2-ws-dep-plan.md`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended, wf-wave; nobody present to ask for pause-per-phase)

## Summary

The hosted api can now serve spike S-2's WebSocket. David's uncommitted lock change (`websockets==15.0.1` in `services/api/pyproject.toml` and `services/api/uv.lock`) is kept byte for byte and proven consistent offline. A new test module starts a real uvicorn in-process on `127.0.0.1`, port 0, and with the `websockets` client proves that the upgrade on `/spike/s2/ws` echoes a `synthetic-s2:` frame with `COTRAINING_SPIKE_S2=on`, and that the upgrade is refused with HTTP 403 when the flag is unset or `off`. `docs/spikes/S-2.md` (open question 5, precondition 5), `services/api/AGENTS.md` (Stack row, overview clause) and a new `docs/DECISIONS.md` section `## W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)` say that the dependency is now locked. Both negative controls fail as they should. Every `node scripts/check.mjs` step except pytest passes. The pytest failures come only from `tests/db`, and every one is the known concurrent-run `ct_owner` SQLSTATE XX000 error (see Validation).

The build and test commands came from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`, not from the platform.

## Changes

### Added

- `services/api/tests/http/test_spike_s2_uvicorn.py`: an async fixture `served` runs `uvicorn.Server` in-process (127.0.0.1, port 0, `ws` left at `auto`, `lifespan="off"`, every wait bounded at 10 s). `test_uvicorn_echoes_a_synthetic_frame_over_a_real_upgrade` (flag on) asserts `config.ws_protocol_class is not None` and that the echo of `synthetic-s2:ping` arrives. `test_uvicorn_refuses_the_upgrade_while_the_flag_is_not_on`, parametrised over unset and `off`, expects `InvalidStatus` with 403.
- `.rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-changes.md`: this log.

### Modified

- `services/api/pyproject.toml`, `services/api/uv.lock`: David's change, kept as given. Not edited by this stage, only staged. The hashes are unchanged: `8b4929e82ad634aa3187840e01d6dd2308986dd2`, `0ba43d6fd2c1879a3a8f6fd2144c0c95abdc925e`.
- `docs/spikes/S-2.md`: line 31 (open question 5) now reads "settled, locked by slice `wp4-s2-ws-dep`". Line 39 (precondition 5) is rewritten. The dependency is now locked by this slice and proven by the new test, the image for step 2 must contain the commit, and the "run `uv add`" instruction is gone. Precondition 4 and line 62 are untouched.
- `services/api/AGENTS.md`: the Stack row "Framework" now names `websockets` as uvicorn's WebSocket library (since W9, `wp4-s2-ws-dep`). The overview's `/spike/s2/ws` sentence gains one clause naming the lock and the test.
- `docs/DECISIONS.md`: new section `## W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)` with five decisions, inserted directly before `## David's decisions`.

### Removed

- None.

### Image growth

The image grows by one wheel: `websockets` 15.0.1 cp312 manylinux, about 0.18 MB (the lock lists 175 to 183 KB per wheel). This is a pure addition; no other package in the lock changes (`uv lock --check` resolves 46 packages, the same set as David's lock).

## Validation

### Phase 1: Environment and lock

- `git diff --stat -- services/api`: pass (`pyproject.toml | 1 +`, `uv.lock | 22 +`, nothing else).
- `git hash-object services/api/pyproject.toml services/api/uv.lock`: pass. The hashes are `8b4929e8…`, `0ba43d6f…`, equal to STAGE-INPUT `since.dirty`, both before and after every step (rechecked after Phase 1 and after negative control B).
- `uv sync --project services/api --frozen --offline`: pass (`Checked 45 packages in 13ms`).
- `uv lock --check --project services/api --offline`: pass, exit 0 (`Resolved 46 packages in 29ms`).
- Import check: pass. It prints `15.0.1 0.58.0 <class 'uvicorn.protocols.websockets.websockets_sansio_impl.WebSocketsSansIOProtocol'>`.

### Phase 2: Loopback upgrade test

- `uv run --directory services/api --frozen pytest tests/http/test_spike_s2_uvicorn.py -v`: pass (`3 passed in 1.03s`).
- `pytest tests/http/test_spike_s2.py tests/http/test_spike_s2_uvicorn.py -q`: pass (all dots; the existing TestClient suite is unchanged and green).
- `ruff check`: pass after one fix (E501 on the assertion message; the string was split and `ruff format` then laid it out). `ruff format --check`: pass. `mypy` (strict, includes tests): pass (`no issues found in 203 source files`). No `noqa` and no `type: ignore` were added.

### Phase 3: Docs and decisions

- `git diff -U0 -- docs/spikes/S-2.md`: pass. Only lines 31 and 39 change.
- `git diff -U0 -- services/api/AGENTS.md`: pass. Only lines 5 and 12 change.
- `git diff -U0 -- docs/DECISIONS.md`: pass. One inserted block (`@@ -750,0 +751,10 @@`).
- The three files are LF in the index and on disk, and the edit kept them LF.

### Phase 4: Project-wide validation

- Staged: `services/api/pyproject.toml`, `services/api/uv.lock`, `services/api/tests/http/test_spike_s2_uvicorn.py`, `services/api/AGENTS.md`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` (staging only, no commit).
- `node scripts/check.mjs`, run 1: exit 1. Secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format and mypy all passed. pytest gave `4 failed, 1833 passed, 29 errors`, and all 33 failures and errors are in `tests/db` with `setting the password of role ct_owner failed (SQLSTATE XX000)`. That is the concurrent run the task names, from another slice using the same compose Postgres.
- `node scripts/check.mjs`, run 2: exit 1, the same picture: `8 failed, 1837 passed, 23 errors`. Every failure and error is in `tests/db` (a grep for failures or errors outside `tests/db` found 0), and every one carries the `ct_owner` SQLSTATE XX000 text. In the three assertion failures it appears as the unexpected message. Every other step passed.
- `pytest tests/db` alone, between runs: errors again with the same `ct_owner` XX000, so the other run was still active.
- `node scripts/check.mjs`, run 3: exit 1. The log holds two pytest passes (`4 failed, 1834 passed, 26 errors` and `25 failed, 1741 passed, 101 errors`); no second invocation was made from this stage, so another writer appended to it or the harness reran it, which is unexplained and recorded. Every failure and error in both passes is in `tests/db` (0 outside it). The causes are the `ct_owner` SQLSTATE XX000 error plus `duplicate key value violates unique constraint "pg_authid_rolname_index"` and `role "ct_owner" cannot be dropped because some objects depend on it`: concurrent role create/drop on the shared Postgres.
- `node scripts/check.mjs`, run 4: exit 1, `23 failed, 1792 passed, 52 errors`, all in `tests/db` (0 outside), the same contention. Every step before pytest passed.
- `uv run --directory services/api --frozen pytest --ignore=tests/db -q`: pass, exit 0 (everything outside the shared database is green, the new module included). `python -m tools.scan`: pass (`scan: clean`).
- `check.mjs` stops after the failing pytest step, so its later steps were run directly. They first needed `npm ci`: the worktree had no `node_modules`, and CLAUDE.md's install step is `npm ci`. `npm ci --offline` from the npm cache added 1430 packages; no network was used, and `node_modules` is gitignored. Then: `npm run check -w @cotraining/contracts` passed (`committed client is current and type-checks`). `npm run lint -w @cotraining/mobile` and `npm run typecheck -w @cotraining/mobile` passed. `npm test -w @cotraining/mobile` failed once (`1 failed, 1359 passed`) and then passed `1360 passed` three times in a row: a flake, and this slice touches no mobile code.
- `node scripts/check.mjs`, run 5 (with `node_modules` present): exit 1, `10 failed, 1824 passed, 36 errors`, all in `tests/db` (0 outside), 185 `SQLSTATE XX000` lines. Every step before pytest passed.
- The new test module touches no database.

### Negative controls

- **A, server side, client intact.** uvicorn's `AutoWebSocketsProtocol` is forced to `None` in a one-off process, which is what a missing library leaves; no file is edited. Command: `uv run --directory services/api --frozen python -c "import sys, pytest, uvicorn.protocols.websockets.auto as a; a.AutoWebSocketsProtocol = None; sys.exit(pytest.main(['-q', 'tests/http/test_spike_s2_uvicorn.py']))"`. Result: exit 1, as expected. The flag-on test fails on `AssertionError: uvicorn found no WebSocket library: websockets must be in services/api/uv.lock (wp4-s2-ws-dep)`. Both refusal tests also fail (`assert 404 == 403`): without a library uvicorn answers the upgrade request as plain HTTP, so the route is never reached.
- **B, the task's form.** `uv pip uninstall --python services/api/.venv websockets` removed `websockets==15.0.1`. `uv run --directory services/api --no-sync pytest tests/http/test_spike_s2_uvicorn.py -q` then exited 2 (expected non-zero) with `ModuleNotFoundError: No module named 'websockets'` at collection. `uv sync --project services/api --frozen --offline` restored it (`+ websockets==15.0.1`), the module then ran with exit 0, and both lock hashes were unchanged.

### Manual verification (pending human)

- The hosted `ws` rows of S-2 no longer read `open-failed` for want of a library. How to verify: David's networked S-2 run (runbook steps 2-7) after this slice lands and an image is built from it. Status: **pending human verification**.
- The docs read true. How to verify: read S-2.md lines 31 and 39, the AGENTS.md Stack row and overview clause, and the new DECISIONS section against the diff. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | diff is David's two files only; hashes equal STAGE-INPUT |
| Step 1.2 | `[x]` | `uv sync --frozen --offline`, `uv lock --check --offline` exit 0 |
| Step 1.3 | `[x]` | `15.0.1 0.58.0 WebSocketsSansIOProtocol` |
| Step 2.1 | `[x]` | `tests/http/test_spike_s2_uvicorn.py` fixture `served` |
| Step 2.2 | `[x]` | flag-on echo test |
| Step 2.3 | `[x]` | flag unset / `off` → 403 test |
| Step 2.4 | `[x]` | ruff, format, mypy clean (one E501 fixed) |
| Step 3.1 | `[x]` | S-2.md precondition 5 |
| Step 3.2 | `[x]` | S-2.md open question 5 |
| Step 3.3 | `[x]` | services/api/AGENTS.md Stack row and overview clause |
| Step 3.4 | `[x]` | DECISIONS W9 section, five items |
| Step 4.1 | `[?]` | blocked by the environment, not the slice: five `check.mjs` runs red only in `tests/db` on the concurrent-run `ct_owner` contention (see Blockers); everything else green |
| Step 4.2 | `[x]` | negative control A fails as expected |
| Step 4.3 | `[x]` | negative control B fails while uninstalled, passes after restore |
| Step 4.4 | `[x]` | E501 fixed inline; nothing else minor |
| Step 4.5 | `[x]` | nothing beyond minor: uvicorn API as researched, refusal is 403, no hang |
| Step 4.6 | `[x]` | this log |

## Additional or Deviating Changes

- `ruff format` laid out the assertion-message constant after the E501 fix.
  - Reason: the repo's formatter decides the layout.
  - Trace: Step 2.4.
- The negative-control A run shows that without a library the refusal tests also fail (404, not 403). This is a stronger result than the plan expected; no code changed because of it.
  - Trace: Step 4.2.

- `npm ci --offline` was run in the worktree. The plan assumed the Node workspaces were installed, and they were not.
  - Reason: `check.mjs`'s contracts and mobile steps need `node_modules`; CLAUDE.md names `npm ci` as the install step. It was offline, from the cache, and wrote only the gitignored `node_modules`.
  - Trace: Step 4.1.

## Blockers

- **`node scripts/check.mjs` never exited 0 here (Step 4.1).** The `tests/db` suite failed in all five runs (about 20:30 to 21:04 UTC, 2026-12-28) with `setting the password of role ct_owner failed (SQLSTATE XX000)` and the related role create/drop races. That is the concurrent run against the shared compose Postgres that the task names. Every failure and error was in `tests/db`, and no failure outside it appeared in any run. Every other `check.mjs` step passed, and the steps after pytest pass when run directly. This slice adds no database code: its only test runs uvicorn on loopback and touches no database. A process listing to confirm the other run was refused by this session's permission classifier, so the competing run is inferred from the error text, not observed. Options: (a) rerun `node scripts/check.mjs` in this worktree once the other W9 slices' runs have finished (the slice is staged as is); (b) accept the green non-db evidence above for review and have the integrator's land chain be the binding run. Recommended: (a) before landing. The reviewer or integrator reruns it when the database is free; no code change is expected.

## Release Summary

Six files: one test added, three docs changed, and David's two lock files carried as given. Release note: the api image gains the `websockets` 15.0.1 wheel (about 0.18 MB). With it, uvicorn answers WebSocket upgrades, and the only WebSocket route is the flag-gated spike echo `/spike/s2/ws`, which still refuses unless `COTRAINING_SPIKE_S2=on`, and the infra flag defaults off. No schema, migration, setting or infra change. Nothing was deployed or called (cotraining-D6). The plan notes a rebase risk onto main 600ee3f: that commit adds a W9 section before `## David's decisions` and edits S-2.md precondition 4, next to this slice's lines. Keep both sides.
