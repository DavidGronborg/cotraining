<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: implement:wp2-pact-api -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: implement:wp2-pact-api -->
# Changes: wp2-pact-api (the pact API, W4)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp2-pact-api-plan.md` (in the worktree `C:/dev/af-wt/wp2-pact-api`)
**Context:** `.rpi-tracking/research/2026-12-22/wp2-pact-api-research.md` (the worktree copy; the platform path STAGE-INPUT names does not exist, as the plan says)
**Implementation date:** 2026-12-22 (the run's date; work done 2026-12-26)
**Cadence:** run-to-handoff (unattended, wf-wave stage `implement`)

Paths are relative to the worktree root `C:/dev/af-wt/wp2-pact-api`, a worktree of the external repository `C:/dev/cotraining` on branch `run/wp2-pact-api` at `e4b5a90`. Commands came from the repository's `CLAUDE.md` and `services/api/AGENTS.md`. Skill text loaded: rpi-implement v1.0.4 `fc18a1a671ed`, rpi-conventions v1.1.13 `67c025802547` (the project copy and the preloaded copy carry the same header), fabrik-data v1.0.1 `960379dedae6` (run because the change adds a schema revision); each equals the platform's `SKILLS.lock.json`. The Agent tool was not available, so nothing was delegated. Nothing was committed or pushed; the slice's files are staged in the worktree only. No platform file was edited.

## Summary

The pact API now runs over the W2 event store and the landed pure domain. `cotraining.app.pact.PactService` handles create, invite by code, public invite preview, accept, sign, pause request, consent and early resume, leave, renew, the due transitions (`expire_pauses`, `complete_due`) and the reads. Each command makes one `run_command` call and writes one `domain_events` row. Every transition the domain models goes through `cotraining.domain.pact.decide`. On activation the handler sets the start and end dates with the landed `zone_time` helpers, in the pact's own timezone.

The HTTP side is two routers, `/v1/pacts` and `/v1/invites`. Every `{pact_id}` route sits behind the one membership dependency, `require_member`, which answers 404 before the body is read. A new OpenAPI-driven enumerator (AC-X7) checks each route two ways: by behaviour, and structurally for the dependency itself. The 401 enumerator (AC-X8) now covers the new routes, and the invite preview moved from the "future" mark to the public list.

Data: revision 0003 adds `pacts`, `pact_members` and `invites`, expand only, with a grant matrix and a working downgrade. Contracts were regenerated. `services/api/AGENTS.md` and a new `W4 decisions (slice wp2-pact-api, 2026-12-22)` section in `docs/DECISIONS.md` record every choice taken unattended.

Verification: `node scripts/check.mjs --full` exits 0 with the slice staged, and the negative control on the leave route behaves as planned.

## Changes

### Added

- `services/api/alembic/versions/0003_pacts.py` — revision 0003: the tables `pacts`, `pact_members` and `invites`, with CHECKs, unique keys and indexes; owner `ct_owner`; REVOKE from PUBLIC; grants written as literals; a downgrade that drops the three tables in reverse order
- `services/api/cotraining/adapters/db/pacts.py` — `SqlPactStore`: text statements on the unit's connection; `FOR UPDATE` in `lock_pact`; single-use `UPDATE ... WHERE accepted_by IS NULL` in `mark_invite_accepted`; a unique violation on a member becomes `PactMemberTaken`
- `services/api/cotraining/app/pact/__init__.py` — package
- `services/api/cotraining/app/pact/model.py` — the views (`PactView`, `MemberView`, `IssuedInvite`, `InvitePreview`, `ProposedTerms`), the refusals (`PactNotFound`, `InviteNotFound`, `InviteRateLimited`, `PactConflict(code)`) and `PactHandlerCode`
- `services/api/cotraining/app/pact/commands.py` — `PactService` and `NoLiveSession`
- `services/api/cotraining/http/pacts.py` — the `/v1/pacts` router: 10 operations, 8 of them under `{pact_id}`, each depending on `require_member`
- `services/api/cotraining/http/invites.py` — the `/v1/invites` router: the public `GET /{code}` preview (exactly three fields, 429 when rate limited) and `POST /{code}/accept` (bearer token)
- `services/api/tests/app/pact_support.py` — `PactWorld`, a `World` subclass with the pact store, a fake live-session probe and the service
- `services/api/tests/app/test_pact_commands.py` — 26 tests on the fakes: one event per command, nothing written on every refusal, payload contents, DST end date, renew, due transitions
- `services/api/tests/http/test_pact_routes.py` — 13 route tests covering AC-2.1 to AC-2.5, plus the OpenAPI walk for reason-like fields on the pause routes
- `services/api/tests/http/test_pact_membership.py` — the AC-X7 enumerator (one case per `{pact_id}` operation in the schema), a coverage guard, a member positive control and the in-suite negative control
- `services/api/tests/db/test_pact_migration.py` — upgrade, downgrade to 0002, every constraint (each with a positive control), and `ct_readonly` refused on `forfeit_text` and `code_hash`
- `services/api/tests/db/test_pact_store.py` — round trip, duplicate member, and single-use accept under two concurrent connections
- `services/api/tests/db/test_pact_events.py` — AC-X2 as `ct_api`: one row for each of 11 commands, zero for every refusal

### Modified

- `services/api/cotraining/settings.py` — the pact block, 7 keys (see Additional or Deviating Changes 1)
- `services/api/tests/test_settings.py` — 7 keys in `EXPECTED`; key count 67 to 74
- `services/api/cotraining/app/ports.py` — `PactRecord`, `PactMemberRecord`, `InviteRecord`, `PactMemberTaken`, the `PactStore` Protocol (with `due_pacts`), `LiveSessionProbe`, and `UnitOfWork.pacts`
- `services/api/cotraining/app/events.py` — `_HandlerView.pacts` forwards the store; docstring reflowed
- `services/api/cotraining/adapters/db/uow.py` — `SqlUnitOfWork.pacts`
- `services/api/cotraining/adapters/db/grants.py` — matrix entries for the three tables; docstring
- `services/api/cotraining/http/deps.py` — `require_member`, `PactMember`, `NOT_FOUND`; docstring
- `services/api/cotraining/http/__init__.py` — includes both routers; docstring
- `services/api/cotraining/composition.py` — `Container.pacts`; `build_container` wires `PactService` with `NoLiveSession()` on the same engine, clock and `Uuid7Ids`
- `services/api/tests/fakes.py` — `InMemoryPactStore` (with snapshot and restore), `PactTables`, `FakeLiveSessions`; `FakeUnitOfWork(pacts=...)` rolls back pact writes the same way it rolls back identity writes
- `services/api/tests/http/conftest.py` — `container_for` passes `pacts`: the `PactWorld`'s service, or one built on a plain `World`'s fakes
- `services/api/tests/test_openapi_auth.py` — `GET /v1/invites/{code}` is public with its reason; the `FUTURE` constant and its branch are removed (no other entry used them)
- `services/api/tests/db/test_migration.py` — head pin 0002 to 0003; the round trip also checks the pact tables
- `services/api/tests/db/test_identity_migration.py` — head pin after a full upgrade, 0002 to 0003
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated with `npm run generate -w @cotraining/contracts`, not edited by hand
- `services/api/AGENTS.md` — Overview, Boundaries (`cotraining.app.pact`, `uow.pacts`, `LiveSessionProbe`, `require_member` and its enumerator, `SqlPactStore`), and Conventions (two proofs per command now name the pact tests; the pact command rules)
- `docs/DECISIONS.md` — new section `## W4 decisions (slice wp2-pact-api, 2026-12-22)` with 14 numbered decisions, placed after the W3 identity section and before `## David's decisions`

### Removed

- None.

## Validation

### Phase 0: Setup

- `uv sync --project services/api` and `npm ci` — pass (exit 0; npm printed deprecation warnings only)
- `uv run --directory services/api pytest` on the untouched tree — pass (1215 passed, 101 skipped: the database tests, with Postgres down)

### Phase 1: Settings, ports and fakes

- `uv run --directory services/api python -m tools.scan` — pass (`scan: clean`)
- `uv run --directory services/api pytest tests/test_settings.py` — pass (as part of the full runs below)
- `uv run --directory services/api mypy` — pass once Phase 6.3 gave `SqlUnitOfWork.pacts` (see Additional or Deviating Changes 6)

### Phase 2: The pact service

- `uv run --directory services/api mypy` — pass (`no issues found in 136 source files` at the end)
- `uv run --directory services/api python -m tools.scan` — pass; the only literals in `cotraining/app/pact/` are 0 and 1 (allowed), and the number of members comes from `pact_members`

### Phase 3: Tests on the fakes

- `uv run --directory services/api pytest tests/app/test_pact_commands.py` — pass (26 passed)

### Phase 4: HTTP layer

- `uv run --directory services/api pytest tests/test_openapi_auth.py tests/http tests/test_composition.py tests/test_openapi.py` — pass (82 passed). Before Step 5.3 the one expected failure was `test_public_list_does_not_rot` reporting `('GET', '/v1/invites/{code}') exists now: drop its future mark`.

### Phase 5: Route tests and enumerators

- `uv run --directory services/api pytest tests/http/test_pact_routes.py` — pass (13 passed)
- `uv run --directory services/api pytest tests/http/test_pact_membership.py` — pass (11 passed: 8 route cases, the coverage guard, the member control, the negative control)
- `uv run --directory services/api pytest tests/test_openapi_auth.py` — pass

### Phase 6: Database

- `docker compose -f infra/compose.yaml up -d --wait postgres` — started by this run after `docker compose -f infra/compose.yaml ps --quiet` showed no running `cotraining` project; localhost only (127.0.0.1:4711); taken down again with `docker compose -f infra/compose.yaml down -v` before `--full`, so `--full` owned its own stack
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -rs` — first run: 1 failed, 129 passed. The `complete` case of `test_pact_events.py` counted 4 events, not 1, because the module-scoped database still held the earlier cases' active pacts with the same `ends_at`. That was a test-isolation fault, not a code fault: a `_flush_due` helper now completes the earlier pacts before the `complete` and `renew` cases. After the fix: 130 passed. `test_grants.py` passes, so the declared matrix equals the database.

### Phase 7: Contract and docs

- `npm run generate -w @cotraining/contracts` — pass; only `packages/contracts/openapi.json` and `src/schema.d.ts` changed
- `npm run check -w @cotraining/contracts` — pass (`committed client is current and type-checks`)

### Phase 8: Project-wide validation

- Staged with `git -C C:/dev/af-wt/wp2-pact-api add -A services/api packages/contracts docs/DECISIONS.md` (staging only, no commit)
- `node scripts/check.mjs --full` — **pass, exit 0**: `check: all 20 steps ok (--full)`. Steps: postgres up, secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1403 passed with `COTRAINING_REQUIRE_DB=1`, nothing skipped), scan, contracts, mobile lint, mobile typecheck, mobile test (206 passed), web lint, web typecheck, web test, web build, compose smoke (`GET http://127.0.0.1:4710/health -> 200 {"status":"ok"}`, then `down -v`). Afterwards no `cotraining` container was left running.
- Negative control (Step 8.2): removed `dependencies=[Depends(require_member)],` from the `POST /{pact_id}/leave` route in `services/api/cotraining/http/pacts.py`, then ran `uv run --directory services/api pytest tests/http/test_pact_membership.py`. Result, as expected: `FAILED test_route_answers_404_to_a_non_member[POST /v1/pacts/{pact_id}/leave]` with `('POST', '/v1/pacts/{pact_id}/leave') not in [('POST', '/v1/pacts/{pact_id}/leave')]`, and the in-suite control failed too, because it saw the leave route beside the probe. Restored with `git -C C:/dev/af-wt/wp2-pact-api checkout -- services/api/cotraining/http/pacts.py`, which restores from the index because the file is staged. Afterwards: 11 passed, and `git diff -- services/api/cotraining/http/pacts.py` is empty.
- Ownership: `git diff --cached --name-only` lists 32 files and none under `services/api/cotraining/domain/`, `services/api/tests/domain/`, `services/api/tests/http/test_fields.py`, `apps/`, `infra/` or `tools/`.

### Manual verification (pending human)

- No file outside the ownership list changed — How to verify: `git -C C:/dev/af-wt/wp2-pact-api status --short` (the automated grep above found none) — Status: **pending human verification**
- The DECISIONS section states every choice taken unattended as a proposal — How to verify: read `docs/DECISIONS.md` `## W4 decisions (slice wp2-pact-api, 2026-12-22)` against the plan's Open Decisions (all ten are in decisions 3, 4, 8 to 11 and 13) — Status: **pending human verification**
- No payload carries forfeit text, a display name or an invite code — How to verify: read the `_event(...)` calls in `services/api/cotraining/app/pact/commands.py` (also asserted by `test_no_payload_carries_forfeit_text_a_name_or_a_code`) — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci`; baseline 1215 passed / 101 skipped |
| Step 1.1 | `[x]` | `settings.py` pact block: 6 planned keys plus `pact_members` (deviation 1) |
| Step 1.2 | `[x]` | `test_settings.py`: count 74 |
| Step 1.3 | `[x]` | `app/ports.py`; plus `due_pacts`, `PactMemberTaken` and `LiveSessionProbe` (deviation 2) |
| Step 1.4 | `[x]` | `app/events.py` `_HandlerView.pacts` |
| Step 1.5 | `[x]` | `tests/fakes.py` `InMemoryPactStore`, `FakeUnitOfWork(pacts=...)`; the duplicate member raises the port's `PactMemberTaken` |
| Step 2.1 | `[x]` | `app/pact/model.py` |
| Step 2.2 | `[x]` | `app/pact/commands.py` (deviations 2, 3) |
| Step 3.1 | `[x]` | `tests/app/pact_support.py`, `tests/app/test_pact_commands.py` |
| Step 4.1 | `[x]` | `http/deps.py` `require_member`, `PactMember` |
| Step 4.2 | `[x]` | `http/pacts.py`; leave answers 204 (deviation 8) |
| Step 4.3 | `[x]` | `http/invites.py`; the limiter lives in the service (deviation 3) |
| Step 4.4 | `[x]` | `http/__init__.py`, `composition.py`, `adapters/db/uow.py`, `tests/http/conftest.py`; `identity_support.py` unchanged (deviation 7) |
| Step 5.1 | `[x]` | `tests/http/test_pact_routes.py` |
| Step 5.2 | `[x]` | `tests/http/test_pact_membership.py`, with a structural check added (deviation 4); 8 member routes, not nine (deviation 5) |
| Step 5.3 | `[x]` | `tests/test_openapi_auth.py`: `FUTURE` removed |
| Step 6.1 | `[x]` | `alembic/versions/0003_pacts.py` |
| Step 6.2 | `[x]` | `adapters/db/grants.py` |
| Step 6.3 | `[x]` | `adapters/db/pacts.py`; written before Phase 3 (deviation 6) |
| Step 6.4 | `[x]` | `tests/db/test_pact_migration.py`, `test_pact_store.py`, `test_pact_events.py`; head pins in `test_migration.py` and `test_identity_migration.py` |
| Step 7.1 | `[x]` | contracts regenerated and checked |
| Step 7.2 | `[x]` | `services/api/AGENTS.md` |
| Step 7.3 | `[x]` | `docs/DECISIONS.md` W4 section, decisions 1 to 14 |
| Step 8.1 | `[x]` | `--full` exit 0 with the slice staged |
| Step 8.2 | `[x]` | the negative control failed while removed and is green after restore |
| Step 8.3 | `[x]` | minor fixes inline: line lengths, ruff format, mypy in the tests, expired access tokens in two route tests, the module-shared database in `test_pact_events.py` |
| Step 8.4 | `[x]` | nothing beyond minor; no blocker |

## Additional or Deviating Changes

1. **A seventh settings key, `pact_members = 2`.**
   - Reason: the handlers compare member counts with "two". The literal `2` is already a settings default (`snaps_per_session_min`, the streak milestones), so `tools/scan.py` refuses it in code, and `tools/scan_allowlist.py` is outside this slice's ownership. The key count is therefore 74, not the plan's 73.
   - Trace: Step 1.1, Step 2.2. Recorded as W4 decision 11.
2. **The `PactStore` port gains `due_pacts(at)`; `expire_pauses()` and `complete_due()` take no `now` argument.**
   - Reason: the plan's method list had no query to find due pacts. The service reads time from the injected clock, as every other command does, instead of from a parameter. `PactMemberTaken` (the port-level duplicate-member error) and the `LiveSessionProbe` Protocol also live in `ports.py`, beside the other ports, rather than in `app/pact/commands.py`.
   - Trace: Step 1.3, Step 2.2.
3. **The invite preview's rate limiter lives in `PactService.preview_invite(code, client_key)`, not in the route.**
   - Reason: this mirrors `IdentityService.request_magic_link` on the same `SlidingWindowLimiter`, so the limit is tested on the fakes too. The route maps the new `InviteRateLimited` to 429. Also added: `PactHandlerCode` (the handler codes as an enum) and `length_out_of_range`, a service-level guard behind the request model's 422.
   - Trace: Step 4.3, Step 2.1.
4. **The AC-X7 enumerator checks structure as well as behaviour.**
   - Reason: the service re-checks membership under the pact's row lock (plan Risks), so a route that dropped `require_member` would still answer 404 for most routes, and a status-only test would miss the missing guard the task's negative control removes. Each case therefore also asserts that the route depends on `require_member`. FastAPI 0.168.3 wraps included routers in an internal object, so the test walks routes through the public `original_router` attribute without importing a private type.
   - Trace: Step 5.2, Step 8.2.
5. **Eight member routes, not "nine".**
   - Reason: Step 5.2 says "the nine member routes", but Step 4.2's own list under `/{pact_id}` has eight: GET, invites, sign, pause, pause/respond, pause/resume, leave, renew. The guard pins those eight.
   - Trace: Step 5.2.
6. **Order only: Steps 6.1 to 6.3 were written before Phase 3.**
   - Reason: `mypy` over the tests needs `SqlUnitOfWork` to satisfy the widened `UnitOfWork` Protocol. No content changed because of the order.
   - Trace: Phases 3 and 6.
7. **`tests/app/identity_support.py` is unchanged.**
   - Reason: `PactWorld` subclasses `World` and overrides `uow()`. `container_for` builds a `PactService` on a plain `World`'s fakes, so the identity tests and the AC-X8 enumerator need no change.
   - Trace: Step 4.4.
8. **`POST /v1/pacts/{pact_id}/leave` answers 204 with no body.**
   - Reason: the leaver loses access at once, so there is no pact to return to them.
   - Trace: Step 4.2.
9. **`pact_paused` carries `paused_until` (an ISO instant) beside the ids.**
   - Reason: replay can derive the pause end without settings. It is not personal data.
   - Trace: Step 2.2. Recorded as W4 decision 2.
10. **The database event test reuses `Rig` from `tests/db/test_identity_events.py` and adds `_flush_due`.**
    - Reason: the module-scoped database is shared between cases (see Validation, Phase 6).
    - Trace: Step 6.4.
11. **This run started and stopped the local compose Postgres itself for the database tests before `--full`.**
    - Reason: the plan's Step 6.4 allows it when no `cotraining` project is running, and none was. The stack was localhost only, and it was taken down with `down -v`, which removed its own volume, so `--full` could own a fresh stack.
    - Trace: Step 6.4.
12. **fabrik-data deliverables outside this repository** (the ERD in the platform's `delivery/cotraining/design/ARCHITECTURE.md`, a `MIGRATION-PLAN.md`) were not written, because the task forbids editing the platform. The data facts are in revision 0003's docstring and W4 decision 12. The migration is expand only on three new, empty tables: no backfill, no reconciliation of existing rows, and its reversal is the tested `downgrade` to 0002. No migration window is needed. Personal data in the new tables: `pacts.forfeit_text` (free text a member wrote) is kept from `ct_readonly`, and erasure follows in ADR-05's slice.
    - Trace: out-of-band (fabrik-data).

## Blockers

None.

## Release Summary

- **Files:** 32 staged in the worktree: 14 added, 18 modified. Nothing committed, pushed or merged; the main session owns the commit, and on this client repository the land is David's.
- **Schema:** revision 0003 (`pacts`, `pact_members`, `invites`), expand only, reversible by `alembic downgrade 0002`. A hosted migration step for 0003 is a handoff item for David (W4 decision 14). Never auto-applied.
- **API:** new routes under `/v1/pacts` and `/v1/invites`; contract regenerated. The invite preview is public and rate limited per process; a shared limiter store, or one replica, must exist before that limit is relied on.
- **Not wired yet:** `expire_pauses` and `complete_due` are commands only, and the tick job does not call them (W6). The live-session probe is `NoLiveSession` until sessions exist (W6, W8).
- **Settings proposals for David:** `pact_members` 2, `pact_length_weeks_default` 4, `pact_length_weeks_range` 1 to 12, `invite_days` 14, `forfeit_text_max_chars` 200, `invite_requests_per_client` 10, `invite_request_window_minutes` 60.
