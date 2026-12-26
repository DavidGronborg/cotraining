<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: plan:wp2-pact-api -->
# Implementation Plan: wp2-pact-api (the pact API, W4)

**Research:** `.rpi-tracking/research/2026-12-22/wp2-pact-api-research.md` (in the worktree `C:/dev/af-wt/wp2-pact-api`; the platform copy named in STAGE-INPUT does not exist, the worktree copy is the input)
**Date:** 2026-12-22
**Task kind:** change - STAGE-INPUT `taskKind` and the research start-gate record agree; the slice adds the pact API to the existing API and domain
Recurrence verdict: DOWN - the class "a pact route that leaks a pact to a non-member or answers without a token" goes down because the OpenAPI-driven 404 enumerator fails every new `{pact_id}` route that skips the one membership dependency, beside the existing 401 enumerator

Paths below are relative to the worktree root `C:/dev/af-wt/wp2-pact-api` (a worktree of `C:/dev/cotraining`, branch `run/wp2-pact-api`, commit `e4b5a90`). Commands come from the repo's `CLAUDE.md` and `services/api/AGENTS.md`, never the platform's. Loaded skill text: rpi-plan v1.1.0 `9902e1db174e` and rpi-conventions v1.1.13 `67c025802547`, both equal to the platform's `SKILLS.lock.json`.

## Overview

Add the pact API (create, invite by code, accept, sign, pause request/consent/resume, leave, renew, read) as `cotraining.app.pact` handlers over the W2 event store and the landed pure pact domain, behind one membership dependency, with a 404 enumerator (AC-X7), the updated 401 enumerator (AC-X8), revision 0003 and a regenerated contract.

## Objectives

### User Requirements

- "the pact API: create a pact, invite by code, accept the invite and the terms, pause, leave, renew, and read the pact, as handlers over the event store (W2) using the landed pure domain (state machines, time rules, week close) where they apply" — Source: STAGE-INPUT `task`
- "the route enumerators so every pact route answers 404 for a pact the caller is not in and 401 without a token (AC-X7, AC-X8)" — Source: STAGE-INPUT `task`
- "Invites carry a code only (the web /i/{code} page is W5)" — Source: STAGE-INPUT `task`
- "Generate the contracts (packages/contracts) per CLAUDE.md. No push, no outbox (W5), no planning (W6)." — Source: STAGE-INPUT `task`
- "Bounds (D6): synthetic only (example.test names), no secrets, no cloud call, no git remote, no push or realtime." — Source: STAGE-INPUT `task`
- "Verification: `node scripts/check.mjs --full` exits 0 with this slice's files staged; negative controls: drop the membership check on one route and see the 404 enumerator fail; restore with git checkout --." — Source: STAGE-INPUT `task`
- AC-2.1 to AC-2.5, AC-X7, AC-X8 — Source: platform `delivery/cotraining/SPEC.md:110-111,135-139` (read 2026-12-26)

### Derived Objectives

- One `domain_events` row per command, proven on the fakes and on the database as `ct_api` (AC-X2) — Derived from: research §Conventions Observed; `services/api/AGENTS.md` "One event per identity command"
- Pact rows are a projection written in the command's transaction through `uow.pacts` — Derived from: research §Selected Approach, W3 decision 1
- The public invite preview returns exactly inviter display name, reliability, proposed terms — Derived from: AC-2.2, research decision 9
- No new numeric literal under `cotraining/` collides with a settings default (AC-X1 scan) — Derived from: research §Evidence (AGENTS.md:82) and the collision check in §Context below
- File ownership respected: nothing under `services/api/cotraining/domain/`, `services/api/tests/domain/`, `services/api/tests/http/test_fields.py`, `apps/`, `infra/`, `tools/` — Derived from: STAGE-INPUT `task` "File ownership"

## Root Cause and Fix

N/A - change: new routes and handlers, no defect is being fixed.

## Context

### Files this plan touches

Add:

- `services/api/alembic/versions/0003_pacts.py` — add: tables `pacts`, `pact_members`, `invites`; owner, REVOKE, grants as literals; reverse downgrade
- `services/api/cotraining/adapters/db/pacts.py` — add: `SqlPactStore`
- `services/api/cotraining/app/pact/__init__.py` — add
- `services/api/cotraining/app/pact/model.py` — add: outcomes (`PactView`, `InvitePreview`, `IssuedInvite`) and errors (`PactNotFound`, `InviteNotFound`, `PactConflict(code)`)
- `services/api/cotraining/app/pact/commands.py` — add: `PactService`, `LiveSessionProbe` default `NoLiveSession`
- `services/api/cotraining/http/pacts.py` — add: `/v1/pacts` router
- `services/api/cotraining/http/invites.py` — add: `/v1/invites` router
- `services/api/tests/app/pact_support.py` — add: a `PactWorld` on the fakes sharing `World`'s clock, ids and events
- `services/api/tests/app/test_pact_commands.py` — add
- `services/api/tests/http/test_pact_routes.py` — add
- `services/api/tests/http/test_pact_membership.py` — add: the AC-X7 enumerator and its in-suite negative control
- `services/api/tests/db/test_pact_migration.py`, `tests/db/test_pact_store.py`, `tests/db/test_pact_events.py` — add

Modify:

- `services/api/cotraining/app/ports.py` — `PactRecord`, `PactMemberRecord`, `InviteRecord`, `PactStore` Protocol, `UnitOfWork.pacts`
- `services/api/cotraining/app/events.py` — `_HandlerView.pacts` (forward only)
- `services/api/cotraining/adapters/db/uow.py` — `SqlUnitOfWork.pacts`
- `services/api/cotraining/adapters/db/grants.py` — entries for the three tables
- `services/api/cotraining/http/deps.py` — `require_member` and `PactMember`
- `services/api/cotraining/http/__init__.py` — include both routers
- `services/api/cotraining/composition.py` — `Container.pacts`, wiring in `build_container`
- `services/api/cotraining/settings.py` — the pact block
- `services/api/tests/test_settings.py` — new keys in `EXPECTED`, key count 67 to 73
- `services/api/tests/fakes.py` — `InMemoryPactStore`, `FakeUnitOfWork(pacts=...)` snapshot/restore
- `services/api/tests/http/conftest.py` — `container_for` passes `pacts`
- `services/api/tests/app/identity_support.py` — only if `World` must expose the shared `FakeUnitOfWork` factory to `PactWorld` (no behaviour change)
- `services/api/tests/test_openapi_auth.py` — `GET /v1/invites/{code}` loses its FUTURE mark and gets its reason
- `services/api/tests/test_composition.py`, `tests/db/test_migration.py`, `tests/db/test_grants.py`, `tests/db/test_uow.py` — only where they name the head revision or the `Container` fields
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated by `npm run generate -w @cotraining/contracts`, never by hand
- `services/api/AGENTS.md` — pact module, membership dependency, two-proof rule extended to pact commands
- `docs/DECISIONS.md` — new section `## W4 decisions (slice wp2-pact-api, 2026-12-22)` placed after the W3 identity section, before `## David's decisions`

Read-only reference:

- `services/api/cotraining/domain/pact.py` (`decide`, commands, `PactState`, `PactEventKind`), `domain/state_machine.py` (`RefusalReason`), `domain/zone_time.py` (`week_start_date`, `local_to_utc`), `domain/reliability.py`
- `services/api/cotraining/app/identity/commands.py`, `app/identity/secrets_util.py` (`hash_token`, `new_opaque_token`), `app/identity/rate_limit.py` (`SlidingWindowLimiter`), `adapters/db/identity.py`, `http/me.py`, `http/auth.py:192-195` (client key), `http/fields.py`
- `services/api/tools/scan.py`, `tools/scan_allowlist.py` (not edited: outside the slice's ownership)

### Standards to follow

- `CLAUDE.md` (repo) — Rules: no secrets, synthetic data, D6 bounds, AC-X12 stop list
- `AGENTS.md` (repo root) — AI-RISK prohibitions
- `services/api/AGENTS.md` — boundaries (`app` imports no SQLAlchemy; every state change through `run_command`; payloads carry ids only), request caps, the scan, migrations, identity-test value rules, two proofs per command
- `docs/DECISIONS.md` W3 decisions 1, 4, 6, 8 — projection in the transaction, hashed opaque tokens, payload content, per-process rate limit

### External dependencies

- None new. FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, `openapi-typescript` 7.13.0 already pinned (`uv.lock`, `package-lock.json`).

### Literal-scan constraint (checked 2026-12-26)

`tools/scan.py` fails any int literal under `cotraining/` equal to a settings default. Existing literals `_VERSION = 7` (`adapters/auth/ids.py:17`) and `KID_HEX_CHARS = 16` (`adapters/auth/jwt_tokens.py:23`) mean a new default of 7 or 16 would fail the scan, and `tools/scan_allowlist.py` is outside this slice's ownership. So the research's proposals `invite_days = 7` and `invite_code_bytes = 16` change: see Open Decisions 7.

## Adjacent Code

- `services/api/cotraining/app/events.py:40-110` — `_HandlerView` and `run_command` read the same unit of work; `_HandlerView` gains a forwarding `pacts` property, `run_command` itself does not change.
- `services/api/cotraining/app/identity/commands.py:419-425` (`get_profile`) — the read pattern (`async with self._uow_factory() as uow`) without `run_command`; pact reads and the membership lookup mirror it, unchanged.
- `services/api/cotraining/adapters/db/identity.py` — the `_MARK_USED` single-use statement is mirrored for invites; the identity store is not changed (the preview reads the inviter through `uow.identity.get_user`).
- `services/api/tests/test_openapi_auth.py` — the 401 enumerator walks every operation; the pact routes join it automatically through `current_user`. Only the `PUBLIC` entry for `GET /v1/invites/{code}` changes.
- `services/api/cotraining/jobs/tick.py` — would call `expire_pauses` and `complete_due`; not changed (Open Decision 6).
- `services/api/cotraining/domain/pact.py` — read only; its `ends_at` is supplied by the handler.

## Simplest Version Considered

The smallest version is a pact table with a JSON blob of `PactState` and routes that check membership in each handler. It fails AC-X7's "one dependency" (E2-6), lets body validation answer 422 to non-members, and makes `GET /pacts` and the invite single-use rule hard to enforce in SQL. This plan adds three normalised tables (for the `(pact_id, user_id)` unique index and the race-safe single-use invite update), one membership dependency, and settings keys for the new numbers, because each is a guard an AC names.

## Implementation Checklist

### [ ] Phase 0: Setup

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain in the fresh worktree: `uv sync --project services/api` and `npm ci` from the worktree root
  - Why: research §Evidence "Environment" (no `.venv`, no `node_modules`); repo `CLAUDE.md` Commands
  - Success: both exit 0; `uv run --directory services/api pytest -q` passes on the untouched tree (baseline, database tests may skip)
  - Validation: `uv run --directory services/api pytest -q`

### [ ] Phase 1: Settings, ports and fakes

<!-- parallelizable: false -->

- [ ] Step 1.1: Add the pact block to `services/api/cotraining/settings.py` after the identity block, each key with a `W4 decision N` comment: `pact_length_weeks_default: int = 4` (BRIEF:40, AC-2.3), `pact_length_weeks_range: IntRange = IntRange(min=1, max=12)`, `invite_days: int = 14`, `forfeit_text_max_chars: int = 200`, `invite_requests_per_client: int = 10`, `invite_request_window_minutes: int = 60`. The invite code length reuses `opaque_token_bytes` (no new key).
  - Why: research Open Decision 7; §Context "Literal-scan constraint"
  - Success: `Settings()` has the six keys with these defaults
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 1.2: Add the six keys to `EXPECTED` in `services/api/tests/test_settings.py` and change the count to 73 with the comment `+ 6 pact keys`
  - Why: research §Evidence `settings.py:121-141`; task "with the test_settings.py key count"
  - Success: `test_exactly_the_expected_keys` passes
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q`
- [ ] Step 1.3: In `services/api/cotraining/app/ports.py` add a `# --- Pact (W4, wp2-pact-api)` section: frozen dataclasses `PactRecord` (`id`, `status`, `created_by`, `created_at`, `timezone`, `length_weeks`, `forfeit_text`, `starts_on`, `ends_at`, `activated_at`, `pause_requested_by`, `paused_until`, `renewed_at`, `renewed_from`), `PactMemberRecord` (`pact_id`, `user_id`, `joined_at`, `signed_at`, `weekly_target`, `left_at`), `InviteRecord` (`id`, `pact_id`, `code_hash`, `issued_by`, `issued_at`, `expires_at`, `accepted_by`, `accepted_at`), and a `PactStore` Protocol: `insert_pact`, `get_pact`, `lock_pact` (row lock), `update_pact`, `insert_member`, `members` (in `joined_at` order, left included), `find_membership` (unrevoked only), `update_member`, `list_pacts_for` (current memberships), `insert_invite`, `find_invite` (by hash), `mark_invite_accepted` (returns `bool`, `WHERE accepted_by IS NULL`). Add `UnitOfWork.pacts`.
  - Why: research §Selected Approach and decisions 4, 5, 11; `app/ports.py:37-60`
  - Success: mypy strict passes on `cotraining/app`
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.4: Add the forwarding property `pacts` to `_HandlerView` in `services/api/cotraining/app/events.py`
  - Why: research §Evidence `app/events.py:40-53`
  - Success: a handler under `run_command` reaches `uow.pacts`; `tests/app/test_events.py` still passes
  - Validation: `uv run --directory services/api pytest tests/app/test_events.py -q`
- [ ] Step 1.5: Add `InMemoryPactStore` (with `snapshot`/`restore`, a `ConstraintViolation` on a duplicate `(pact_id, user_id)`) to `services/api/tests/fakes.py`, and give `FakeUnitOfWork` an optional `pacts` argument whose writes are undone on rollback like `identity`
  - Why: research §Evidence `tests/fakes.py:192-250`
  - Success: a rollback after a pact write leaves the store unchanged (covered in Step 3.1)
  - Validation: `uv run --directory services/api mypy`

### [ ] Phase 2: The pact service

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `services/api/cotraining/app/pact/model.py`: `PactNotFound`, `InviteNotFound`, `PactConflict(code: str)` (code is a `RefusalReason` value or one of the handler codes `awaiting_partner`, `partner_left`, `pact_full`), `PactView`, `MemberView`, `IssuedInvite(code, expires_at)`, `InvitePreview(inviter_display_name, reliability, terms)`, `ProposedTerms(length_weeks, forfeit_text)`
  - Why: research decisions 6, 9
  - Success: imports cleanly; no SQLAlchemy import under `cotraining/app`
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: Add `services/api/cotraining/app/pact/commands.py` with `PactService(uow_factory, clock, ids, settings, live_sessions: LiveSessionProbe)` and `NoLiveSession` (always `False`). Each public command makes one `run_command` call and returns one `NewEvent` with `pact_id` set and an ids-only payload:
  - `create(user_id, length_weeks, forfeit_text)` → insert pact `pending` (timezone = creator's `users.timezone` via `uow.identity.get_user`), insert creator member; event `pact_created {length_weeks}`
  - `issue_invite(user_id, pact_id)` → refuses `pact_full` when two members, `illegal_transition` unless `pending`; code = `new_opaque_token(settings.opaque_token_bytes)`, stored as `hash_token`; `expires_at = now + invite_days`; event `invite_issued {invite_id}`; returns the code once
  - `preview_invite(code)` (read, no event) → `InviteNotFound` when unknown, expired, accepted or pact not `pending`; else inviter display name, `reliability(...)` over no facts (= `reliability_scale`), terms
  - `accept_invite(user_id, code)` → `lock_pact`; `InviteNotFound` for unknown/expired/used/own pact/pact not pending/pact already two members; `mark_invite_accepted` false → `InviteNotFound`; insert member; event `invite_accepted {invite_id, user_id}`
  - `sign(user_id, pact_id, weekly_target)` → `awaiting_partner` below two members; else `decide(state, Sign(...))`; on `PactActivated` compute `starts_on` = `week_start_date(now, tz) + timedelta(weeks=1)` and `ends_at` = `local_to_utc(starts_on + timedelta(weeks=length_weeks), time.min, tz)`, store both and `activated_at`; event type = the domain event kind
  - `request_pause`, `consent_pause` (passes `live_sessions.is_live(pact_id)`), `resume`, `leave` (sets `left_at`), `renew` (refuses `partner_left` on an `ended` pact; on `PactRenewed` inserts a new `pending` pact with `renewed_from`, same length, forfeit, timezone, both members unsigned; payload carries `new_pact_id`), and `expire_pauses(now)` / `complete_due(now)` (one `run_command` per pact, `Resume(member_id=None)` / `Complete`)
  - reads: `get(user_id, pact_id)`, `list_for(user_id)`, `is_member(user_id, pact_id)`
  - `PactState` is built from the rows: `member_ids` in `joined_at` order, `signed_by` and `weekly_targets` from signed rows (signing order), `ends_at` from the row
  - Why: research §Selected Approach, decisions 1-4, 7-11, Open Decisions 1, 2, 5, 6, 10
  - Success: `mypy` strict passes; no literal other than 0, 1, -1
  - Validation: `uv run --directory services/api mypy` and `uv run --directory services/api python -m tools.scan`

### [ ] Phase 3: Tests on the fakes

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/tests/app/pact_support.py` (`PactWorld`: a `World` plus `InMemoryPactStore`, `PactService` on the same `FakeUnitOfWork` factory, clock, ids and event list; helpers to sign up `user-synthetic-a`/`-b`/`-c` at `@example.test`) and `services/api/tests/app/test_pact_commands.py`: one test per command asserting exactly one event of the expected type and payload keys (no forfeit text, name or code in any payload), and zero events with rows unchanged for every refusal (each `RefusalReason` the routes can hit, plus `awaiting_partner`, `partner_left`, `pact_full`, expired, used, own and third-person invite); creator-only sign refused; activation sets `starts_on` to the next Monday and `ends_at` in the pact's timezone (one DST-crossing case); renew writes one event and a new pending pact; `expire_pauses` and `complete_due`; a probe returning `True` refuses `consent_pause` with `live_session`
  - Why: AC-2.1 to AC-2.5, AC-X2; `services/api/AGENTS.md` two proofs
  - Success: tests fail before Step 2.2 exists (import error) and pass after
  - Validation: `uv run --directory services/api pytest tests/app -q`

### [ ] Phase 4: HTTP layer

<!-- parallelizable: false -->

- [ ] Step 4.1: Add to `services/api/cotraining/http/deps.py` `async def require_member(pact_id: UUID, user_id: CurrentUser, container: ContainerDep) -> UUID` answering 404 `{"detail": "not found"}` when `container.pacts.is_member` is false, and `PactMember = Annotated[UUID, Depends(require_member)]`
  - Why: research decision 5, E2-6 "one dependency enforces membership"
  - Success: `current_user` still runs first (401 before 404)
  - Validation: Step 5.2's enumerator
- [ ] Step 4.2: Add `services/api/cotraining/http/pacts.py`: router `prefix="/v1/pacts"`, `dependencies=[Depends(current_user)]`, documented 401/404/409/503. Routes: `POST ""` (201), `GET ""`, and under `/{pact_id}` with `dependencies=[Depends(require_member)]` on every route: `GET`, `POST /invites` (201), `POST /sign`, `POST /pause`, `POST /pause/respond`, `POST /pause/resume`, `POST /leave`, `POST /renew` (201). Request models `extra="forbid"`; `length_weeks` bounded by `pact_length_weeks_range`, `weekly_target` by `weekly_target_range` (422), forfeit `Annotated[str, Field(max_length=DEFAULTS.forfeit_text_max_chars)]`; no field named `reason`, `note`, `message` or `comment` on any pause model. `PactNotFound` → 404, `PactConflict` → 409 `{"detail": code}`.
  - Why: research decisions 1, 6, 7; AC-2.3, AC-2.4
  - Success: routes appear in `app.openapi()` with `bearerAuth`
  - Validation: `uv run --directory services/api pytest tests/test_openapi_auth.py -q`
- [ ] Step 4.3: Add `services/api/cotraining/http/invites.py`: `GET /v1/invites/{code}` public (no `current_user`), rate limited per client key with a `SlidingWindowLimiter(invite_requests_per_client, invite_request_window_minutes)` (429), returns exactly the three fields; `POST /v1/invites/{code}/accept` with `current_user`. Unknown, expired, used, own or full → the same 404 body. `code` path parameter bounded by `max_length=DEFAULTS.device_field_max_chars`.
  - Why: research decision 9; AC-2.2; THREAT-MODEL T10
  - Success: the preview response model has exactly three properties in the schema
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 4.4: Wire: `services/api/cotraining/http/__init__.py` includes both routers; `services/api/cotraining/composition.py` adds `Container.pacts: PactService`, built in `build_container` on the same engine, clock and `Uuid7Ids` with `NoLiveSession()`; `services/api/cotraining/adapters/db/uow.py` adds `pacts` returning `SqlPactStore(self._connection)`; `services/api/tests/http/conftest.py` `container_for` passes the world's `PactService` (and `World` gains it through `PactWorld`, or `container_for` accepts a `PactWorld`)
  - Why: research §Evidence `composition.py:43-48`, `tests/http/conftest.py:20-26`
  - Success: `tests/test_composition.py` passes, including "never wires a seeded source"
  - Validation: `uv run --directory services/api pytest tests/test_composition.py tests/http -q`

### [ ] Phase 5: Route tests and enumerators

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/tests/http/test_pact_routes.py`: AC-2.1 end to end (A creates, issues invite, B previews, B accepts, both sign, `GET` shows `active`); preview body has exactly the three keys; C cannot accept after B (404); expired invite (advance the clock past `invite_days`) 404; A accepting own invite 404; target 0 and 7 → 422, differing targets allowed; default length 4; pause by A, consent by A → 409 `own_pause_request`, consent by B → paused; leave → leaver gets 404 on `GET`, partner sees `ended`; renew on completed → 201 with a new pending pact; renew on ended → 409 `partner_left`; the OpenAPI walk for `reason|note|message|comment` under `/v1/pacts/{pact_id}/pause*`
  - Why: AC-2.1 to AC-2.5; research decisions 7-10
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/http/test_pact_routes.py -q`
- [ ] Step 5.2: Add `services/api/tests/http/test_pact_membership.py`: `pact_scoped(app)` returns every operation whose path contains `{pact_id}` (via `operations` from `tests/test_openapi_auth.py`); a test parametrised over it (ids from the schema at collection, so a new route is a new test) where A owns a real pact and B, signed in, calls it with `json={}` and gets 404 with the same body as for a random `{pact_id}`; a guard test that the list is not empty and covers the nine member routes; an in-suite negative control that adds `/v1/pacts/{pact_id}/probe` with `current_user` but without `require_member` and asserts the helper reports it
  - Why: AC-X7 "one test per route, enumerated from the OpenAPI schema"; research decision 5
  - Success: passes; the negative control proves the helper flags a missing guard
  - Validation: `uv run --directory services/api pytest tests/http/test_pact_membership.py -q`
- [ ] Step 5.3: In `services/api/tests/test_openapi_auth.py`, replace `FUTURE` on `("GET", "/v1/invites/{code}")` with `"invite preview: the code is the credential (AC-2.2, AC-X8)"`; keep the `FUTURE` constant only if another entry uses it, else remove it and the branch in `test_public_list_does_not_rot`
  - Why: research §Evidence `tests/test_openapi_auth.py:35`; AC-X8 public list
  - Success: the AC-X8 tests pass with `POST /v1/invites/{code}/accept` secured
  - Validation: `uv run --directory services/api pytest tests/test_openapi_auth.py -q`

### [ ] Phase 6: Database

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `services/api/alembic/versions/0003_pacts.py` (`revision = "0003"`, `down_revision = "0002"`, literals only): `pacts` (uuid pk, `status` text with a CHECK over the five values, `created_by` uuid FK `users`, `created_at`, `timezone` text, `length_weeks` int, `forfeit_text` text, `starts_on` date null, `ends_at`/`activated_at`/`paused_until`/`renewed_at` timestamptz null, `pause_requested_by` uuid null, `renewed_from` uuid null FK `pacts` unique); `pact_members` (`pact_id` FK, `user_id` FK, `joined_at`, `signed_at` null, `weekly_target` int null, `left_at` null, pk `(pact_id, user_id)`, index on `user_id`); `invites` (uuid pk, `pact_id` FK, `code_hash` bytea unique, `issued_by` FK, `issued_at`, `expires_at`, `accepted_by` null, `accepted_at` null); `OWNER TO ct_owner`, `REVOKE ALL ... FROM PUBLIC`, grants to `ct_api` (SELECT, INSERT; UPDATE on the mutable columns only; no DELETE) and `ct_readonly` (SELECT on every column but `forfeit_text` and `code_hash`); downgrade drops `invites`, `pact_members`, `pacts`
  - Why: research §Selected Approach, `0002_identity.py` pattern; AGENTS.md "Migrations"
  - Success: `tests/test_alembic_revisions.py` passes (no `cotraining` import)
  - Validation: `uv run --directory services/api pytest tests/test_alembic_revisions.py -q`
- [ ] Step 6.2: Add the same matrix to `GRANTS` in `services/api/cotraining/adapters/db/grants.py` using `_api(update=...)` and `_readonly(...)`
  - Why: research §Evidence `grants.py:3-9`
  - Success: `tests/db/test_grants.py` passes against the database
  - Validation: Step 6.4
- [ ] Step 6.3: Add `services/api/cotraining/adapters/db/pacts.py` `SqlPactStore` (text statements on the unit's connection, `SELECT ... FOR UPDATE` in `lock_pact`, `UPDATE invites ... WHERE id = :id AND accepted_by IS NULL` in `mark_invite_accepted`)
  - Why: research decisions 4, `adapters/db/identity.py` pattern
  - Success: mypy passes; SQLAlchemy imported only under `cotraining/adapters`
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 6.4: Add `tests/db/test_pact_migration.py` (upgrade to 0003 and downgrade to 0002 leave no pact table), `tests/db/test_pact_store.py` (round trip, duplicate member refused, single-use accept under two concurrent connections: one `True`, one `False`), `tests/db/test_pact_events.py` (as `ct_api`: one `domain_events` row per command, zero for each refusal, mirroring `tests/db/test_identity_events.py`); adjust `tests/db/test_migration.py` / `test_uow.py` only where they pin the head revision. Start postgres with `docker compose -f infra/compose.yaml up -d --wait postgres` only if the compose project `cotraining` is not running (another W4 worktree may own it: then wait, do not stop it)
  - Why: AGENTS.md two proofs; research assumption 4
  - Success: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q` passes
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -rs`

### [ ] Phase 7: Contract and docs

<!-- parallelizable: false -->

- [ ] Step 7.1: Run `npm run generate -w @cotraining/contracts` after the last route or model change; `packages/contracts/openapi.json` and `src/schema.d.ts` change, nothing else under `packages/contracts`
  - Why: task "Generate the contracts"; AC-X6
  - Success: `npm run check -w @cotraining/contracts` exits 0
  - Validation: `npm run check -w @cotraining/contracts`
- [ ] Step 7.2: Update `services/api/AGENTS.md`: Overview names the pact API; Boundaries adds `cotraining.app.pact` and `uow.pacts`, and "every `{pact_id}` route depends on `cotraining.http.deps.require_member`, enumerated by `tests/http/test_pact_membership.py` (AC-X7)"; the two-proof convention names `tests/app/test_pact_commands.py` and `tests/db/test_pact_events.py`; the invite code is hashed like refresh tokens
  - Why: CLAUDE.md non-negotiable 7 (docs ship with code); task ownership
  - Success: the text names every new module and test
  - Validation: (manual verification)
- [ ] Step 7.3: Add `## W4 decisions (slice wp2-pact-api, 2026-12-22)` to `docs/DECISIONS.md` before `## David's decisions`: numbered decisions for the routes, one event per command and the event types, renew as one event with `new_pact_id`, invite single use and hashing, the membership dependency, refusal-to-status mapping, `awaiting_partner`, start and end dates, each settings key with "proposal, David may change", and each Open Decision below with its recommendation marked as taken unattended
  - Why: task ownership; research Open Decisions
  - Success: every settings comment's `W4 decision N` resolves to a numbered item
  - Validation: (manual verification)

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation from the worktree root with the slice's files staged (`git -C C:/dev/af-wt/wp2-pact-api add -A services/api packages/contracts docs/DECISIONS.md`; staging only, no commit)
  - Commands: `node scripts/check.mjs --full` (needs Docker; refuses while another worktree's compose project `cotraining` runs: wait and rerun, never stop someone else's stack)
  - Success: exits 0
- [ ] Step 8.2: Negative control: delete `dependencies=[Depends(require_member)]` from the `POST /{pact_id}/leave` route in `services/api/cotraining/http/pacts.py`, run `uv run --directory services/api pytest tests/http/test_pact_membership.py -q`, see the leave case fail, then `git -C C:/dev/af-wt/wp2-pact-api checkout -- services/api/cotraining/http/pacts.py` (if the file is only staged, `git restore --worktree` from the index) and confirm the test passes again and `git diff` shows no change to that file beyond the staged version
  - Success: one failure naming `POST /v1/pacts/{pact_id}/leave` while removed; green after restore
- [ ] Step 8.3: Fix minor issues inline (ruff, format, mypy, scan)
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Full verification green with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: task "Verification"
- AC-X7 enumerator passes and covers every `{pact_id}` route — Command: `uv run --directory services/api pytest tests/http/test_pact_membership.py -q` — Traces to: AC-X7
- AC-X8 enumerator passes with the invite preview public and accept secured — Command: `uv run --directory services/api pytest tests/test_openapi_auth.py -q` — Traces to: AC-X8
- One event per pact command, fakes and database — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py -q` and `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_pact_events.py -q` — Traces to: AC-X2
- AC-2.1 to AC-2.5 route behaviour — Command: `uv run --directory services/api pytest tests/http/test_pact_routes.py -q` — Traces to: AC-2.1 to AC-2.5
- Contract fresh — Command: `npm run check -w @cotraining/contracts` — Traces to: task, AC-X6
- No settings literal outside settings — Command: `uv run --directory services/api python -m tools.scan` — Traces to: AC-X1
- Negative control fails then recovers — Command: Step 8.2 — Traces to: task "negative controls"

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- No file outside the ownership list changed — How to verify: `git -C C:/dev/af-wt/wp2-pact-api status --short` lists nothing under `services/api/cotraining/domain/`, `services/api/tests/domain/`, `services/api/tests/http/test_fields.py`, `apps/`, `infra/`, `tools/` — Traces to: task "File ownership"
- DECISIONS section states every taken-unattended choice as a proposal — How to verify: read the new section against Open Decisions below — Traces to: research Open Decisions
- No payload carries forfeit text, a display name or an invite code — How to verify: read `app/pact/commands.py` payload builders (also asserted in Step 3.1) — Traces to: AGENTS.md "Payloads carry ids"

## Testing

Characterisation first: Step 0.1 runs the existing suite green on the untouched tree, and the existing 401 enumerator, settings, grants, migration and composition tests are the characterisation of behaviour to preserve (identity routes unchanged, `GET /health` public, head grants matrix equal to the database). New tests: fakes (`tests/app/test_pact_commands.py`), HTTP (`tests/http/test_pact_routes.py`, `test_pact_membership.py`), database (`tests/db/test_pact_*.py`). Negative controls: the in-suite probe route in `test_pact_membership.py` (Step 5.2) and the manual removal of one membership dependency (Step 8.2). All values synthetic (`user-synthetic-a@example.test`), invite codes from the service, never literals assigned to `*token*`/`*secret*` names.

Why it was not caught: N/A - change, no defect.

## Falsifiable Verification

- Every `{pact_id}` route answers 404 to a signed-in non-member. Fails when: `pytest tests/http/test_pact_membership.py` reports a case with status other than 404, or the negative control in Step 8.2 still passes with the dependency removed
- Every non-public pact or invite route answers 401 without a token. Fails when: `unguarded(fake_app)` in `tests/test_openapi_auth.py` returns a non-empty list
- Each pact command writes exactly one `domain_events` row and each refusal writes none. Fails when: `tests/db/test_pact_events.py` sees a row count other than 1 (or 0 for a refusal), or `run_command` raises `EventCountError`
- A pact activates only after both members sign. Fails when: the creator-only sign test gets 200 or the pact status reads `active` with one signed member
- An invite is single use, expires and is refused to a third person. Fails when: the concurrent accept test returns `True` twice, or C's accept or the expired accept returns anything but 404
- The invite preview exposes exactly three fields. Fails when: the response keys differ from `{inviter_display_name, reliability, terms}` or the schema shows another property
- No pause model carries a reason field. Fails when: the OpenAPI walk finds `reason`, `note`, `message` or `comment` under a pause route
- The contract matches the code. Fails when: `npm run check -w @cotraining/contracts` reports a stale client

## Bug Class and Guard

N/A - change: no defect class is being fixed; the AC-X7 enumerator is a new guard required by the spec, not a repeat-threshold guard.

## Risks

- Another W4 worktree owns the compose project `cotraining` when `--full` runs — Mitigation: `check.mjs` refuses rather than collides; wait and rerun; never `down -v` someone else's stack
- `test_settings.py`'s count or another test pins the `Container` field list or head revision — Mitigation: Steps 1.2, 4.4, 6.4 update exactly those pins; run the full pytest before `--full`
- A new settings default collides with an existing literal — Mitigation: the chosen defaults introduce only 12 as a new number (no `12` literal under `cotraining/` today); the scan runs in Steps 1.1 and 2.2
- Membership dependency and handler disagree under a concurrent leave — Mitigation: the handler re-loads the membership under `lock_pact` and raises `PactNotFound` (404) when it is gone
- `forfeit_text` is free text in a projection row, outside `ct_readonly`'s grant; erasure of it is ADR-05's later slice — Mitigation: not in payloads; named in DECISIONS and Out of Scope
- The per-process invite rate limiter resets on restart and is not shared across replicas — Mitigation: same accepted limitation as W3 decision 8; recorded

## Open Decisions (resolve before implementing)

Each taken unattended on the recommendation (nobody present); each is written into the DECISIONS section for David to override.

- Renew creates a `pending` pact both members sign again — Recommended: yes (research OD 1). Impact if deferred: none; changing later alters one handler
- Renew of an `ended` pact — Recommended: refuse 409 `partner_left` (research OD 2). Impact if deferred: a one-member pending pact path would be needed
- A leaver gets 404 at once; `GET /pacts` lists current memberships — Recommended: yes (research OD 3, THREAT-MODEL T5). Impact if deferred: none
- No `PATCH /pacts/{id}/terms` — Recommended: leave for its own slice (research OD 4). Impact if deferred: the BRIEF route is missing until then
- `live_session` via a `LiveSessionProbe` port with `NoLiveSession` — Recommended: yes (research OD 5). Impact if deferred: W6/W8 wire the real probe
- Auto-resume and auto-complete as commands only, no tick wiring — Recommended: yes (research OD 6). Impact if deferred: AC-2.4's "ends automatically" is met by a command, not yet by a running job; the changes log says so
- Settings proposals — Recommended: `pact_length_weeks_default` 4, `pact_length_weeks_range` 1 to 12, `invite_days` 14 (research proposed 7; 7 collides with `_VERSION = 7` in `adapters/auth/ids.py` and the allowlist is outside this slice), invite code from `opaque_token_bytes` (32; research proposed 16, which collides with `KID_HEX_CHARS = 16`), `forfeit_text_max_chars` 200, `invite_requests_per_client` 10, `invite_request_window_minutes` 60. Impact if deferred: David changes a default; a value of 7 or 16 needs an allowlist entry in `tools/scan_allowlist.py` in a slice that owns `tools/`
- Forfeit text stored on the pact row, never in a payload — Recommended: yes (research OD 8; BRIEF data model). Impact if deferred: none; not a new personal-data category
- One pact at a time per user not enforced — Recommended: do not invent a rule (research OD 9). Impact if deferred: none
- `starts_on` = first Monday strictly after the local activation date; `ends_at` = 00:00 local `length_weeks` later — Recommended: yes (research OD 10). Impact if deferred: W6 planning reads these columns

## Out of Scope

- Anything under `services/api/cotraining/domain/`, `services/api/tests/domain/`, `services/api/tests/http/test_fields.py`, `apps/`, `infra/`, `tools/` — Reason: task file ownership
- The `/i/{code}` web page and the signing screen's consent text — Reason: W5 and `apps/` (AC-2.3's screen text is a client concern)
- Push, outbox, realtime — Reason: W5 and D6 bounds
- Planning, `pact_weeks`, planned sessions, streak effects of leave and pause — Reason: W6
- Tick job wiring of `expire_pauses` and `complete_due` — Reason: Open Decision 6; `jobs/tick.py` stays the idle heartbeat
- `PATCH /pacts/{id}/terms` — Reason: Open Decision 4
- Reliability from real facts on the preview — Reason: no sessions before W6; `ct_api` cannot read event payloads
- Erasure of `forfeit_text` and pact rows — Reason: ADR-05's erasure slice
- Commit, push, merge, any cloud call — Reason: the main session owns commits; the repository has no remote; D6
