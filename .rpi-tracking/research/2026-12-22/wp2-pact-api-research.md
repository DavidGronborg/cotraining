<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: research:wp2-pact-api -->
# Research: wp2-pact-api (the pact API, W4)

**Commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563
**Branch:** run/wp2-pact-api
**Repo:** cotraining (worktree `wp2-pact-api`, a worktree of C:/dev/cotraining)
**Date:** 2026-12-22

CoTraining BUILD wave W4, slice `wp2-pact-api` (pipeline `cotraining`; decisions cotraining-D6, cotraining-D8; WAVE-PLAN change 9). The slice adds the pact API on top of the landed event store (W2), the pure pact domain (W2/W3) and the identity API (W3, round 3 branch): create a pact, invite by code, accept the invite, sign the terms, pause (request and consent), leave, renew and read; the route enumerators for 404 (AC-X7) and 401 (AC-X8); a regenerated contract. No push, no outbox (W5), no planning (W6). Loaded skill text: rpi-research v1.1.0 e8878b30dd5a and rpi-conventions v1.1.13 67c025802547 (re-read 2026-12-26); both equal `SKILLS.lock.json`. The repo has CLAUDE.md and AGENTS.md; its commands were taken from them.

## Scope and Success Criteria

- Scope in: a pact projection (`pacts`, `pact_members`, `invites`) in a new alembic revision 0003 with grants; a `PactStore` port on the unit of work; `cotraining.app.pact` command handlers over the landed domain `decide`; `cotraining.http.pacts` and `cotraining.http.invites` routers; one membership dependency; the pact settings block; the 404 and 401 enumerators; fakes and tests; the regenerated contract; `services/api/AGENTS.md`; a `W4 decisions (slice wp2-pact-api, 2026-12-22)` section in `docs/DECISIONS.md`.
- Scope out: `services/api/cotraining/domain/`, `apps/`, `infra/` (not edited); push and outbox (W5); the `/i/{code}` web page (W5); planning, pact weeks and planned sessions (W6); realtime; the tick job's pact steps unless David asks (Open Decision 6); `PATCH /pacts/{id}/terms` (Open Decision 4).
- Assumptions (nobody can be asked; each is repeated under Open Decisions where it is David's):
  1. The slice runs on the identity round-3 branch, so `current_user`, `Container`, `IdentityService`, `SqlUnitOfWork`, `Uuid7Ids` and `tests/http/conftest.py` are as read below.
  2. Pact state is a projection written in the command's own transaction (the W3 decision 1 pattern); `domain_events` stays the append-only record, one event per command (AC-X2).
  3. Routes are unversioned in BRIEF (`/pacts`) and `/v1`-prefixed in code (`/v1/me`), so every route here is under `/v1`.
  4. `node scripts/check.mjs --full` needs Docker, the compose project `cotraining` not already running, and free ports 4710-4714; other W4 worktrees exist beside this one, so the run may have to wait (a finding for the plan, not a blocker).
- Success criteria for this research:
  - The planner can begin without re-investigating the ports, the grants matrix, the migration conventions, the enumerator seam or the domain's event vocabulary.
  - The selected approach is supported by cited evidence, and the points where the domain's one-event rule meets the renew and invite-accept commands are decided with a reason.

### Start Gates

- Already shipped: NO - re-run on 2026-12-23 from the platform: `node scripts/already-shipped.mjs --slug wp2-pact-api --repo C:/dev/af-wt/wp2-pact-api --term wp2-pact-api --term pact_members --term invites --term /pacts` exited 1 with 90 hits (7 pickaxe, 13 HEAD files, 70 worktree files), every one dispositioned as unrelated or related, none the same change: the pickaxe commits (4464c7a, 5e3d779, 968aae7 wp1-identity-api; 8dbd90d wp9-policy-drafts; 56f09d4 wp0-web-static; 250e2cf, fb5aad7 domain slices) and the tracking files hold the word `invites` only in the identity slice's `PUBLIC` list entry (a placeholder that expects this slice), the policy drafts' text and the web placeholder; the worktree hits for `wp2-pact-api` are sibling W4 slices naming this one as downstream (wp1-identity-hosting plan:324, research:15; wp1-mobile-signin-profile, wp1-identity-api-r3 research). `git branch -a` has only this slice's `run/wp2-pact-api`; no commit, branch or worktree adds `pact_members`, `/v1/pacts` or a `PactService`. An earlier pass of this run exited 2 on a prunable worktree and searched by hand with the same result.
- Task kind: change - STAGE-INPUT `taskKind` is `change`; the slice adds to the existing API and domain.
- Premise: CONFIRMED - each claim the task rests on, at commit e4b5a90: (1) the pure pact domain exists with `decide` and commands Sign, RequestPause, ConsentPause, Resume, Complete, Leave, Renew (`domain/pact.py:52-71,420`); (2) the event writer is `run_command` and refuses a handler that writes none or two events (`app/events.py:79-110`); (3) the identity API's `current_user` dependency and `Container` exist (`http/deps.py:38-50`, `composition.py:43-48`); (4) settings, contracts and the AC-X8 enumerator exist (`settings.py:121-141`, `tests/test_openapi_auth.py:64-95`); (5) no pact table, port, handler or route exists (greps above; `alembic/versions` holds only 0001 and 0002; `adapters/db/grants.py:63-116` has no pact table). The task's claim that the identity API is available on this branch is confirmed by `git log` (`e4b5a90 wp1-identity-api: round 2`).

## Research Questions

1. Where do pact rows live, and how does a command read and write them in its one transaction?
2. How do the domain's commands map to HTTP routes and `NewEvent`s, given the one-event rule (AC-X2) and that the domain has no Create, no invite and no new-pact-on-renew?
3. How is the 404-for-non-member guard built so one enumerator catches a missing check on any route (AC-X7), and how does it sit with the 401 enumerator (AC-X8)?
4. How does an invite work: code form, storage, expiry, single use, the public preview's three fields, a third person?
5. What does the migration, grants matrix, settings block and fake set have to change, and what do the guards (`test_grants`, `test_settings`, `tools/scan.py`, `test_alembic_revisions`) demand?
6. What does the contract generation and the verification (`check.mjs --full`) need?

## Selected Approach

**A pact projection in revision 0003, a `PactStore` port on the unit of work (`uow.pacts`), command handlers in `cotraining.app.pact` that load rows, call the landed `decide`, write rows and return the one event, and two routers behind one membership dependency; the 404 and 401 enumerators read the OpenAPI schema.**

**Rationale:** The identity slice already fixed every seam this work needs: a projection port forwarded by `run_command`'s handler view so rows and the one event commit together (`app/events.py:52-53`, `app/ports.py` `UnitOfWork.identity`, W3 decision 1), SQL adapters over the unit of work's connection (`adapters/db/uow.py:48-50`), a grants matrix compared with the database (`adapters/db/grants.py:3-9`), and an OpenAPI-driven enumerator for 401 (`tests/test_openapi_auth.py:64-95`). Mirroring them costs the least review and keeps AC-X2 provable twice, on fakes and on the database. Using `decide` for every transition that has a domain command keeps the rules in one tested place (AC-2.3, 2.4, 2.5 are already encoded: target range `domain/pact.py:253`, own-request refusal `:307`, live-session refusal `:310`, pause end `:311`, one renew `:366`).

**Pattern reference:** `cotraining/app/identity/commands.py:1-12,90-140` (service class over ports, `run_command`, a refusal raised inside the handler rolls back with no event); `cotraining/adapters/db/identity.py` (text statements on one connection); `cotraining/http/me.py:20-31` (router with `current_user` as a router dependency and documented 401 and 503); `tests/test_openapi_auth.py` (enumerator and its negative control).

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0003_pacts.py` (new; literals only, `down_revision = "0002"`): tables `pacts`, `pact_members`, `invites`; owner `ct_owner`; REVOKE from PUBLIC; grants as literals; `downgrade` drops them in reverse order.
- `services/api/cotraining/adapters/db/grants.py`: entries for the three tables (a table without an entry fails `tests/db/test_grants.py`).
- `services/api/cotraining/app/ports.py`: `PactRecord`, `PactMemberRecord`, `InviteRecord`, `PactStore` Protocol, `UnitOfWork.pacts`; `app/events.py` `_HandlerView.pacts`.
- `services/api/cotraining/adapters/db/pacts.py` (new `SqlPactStore`), `uow.py` (`pacts` property).
- `services/api/cotraining/app/pact/` (new: `commands.py` `PactService`, `model.py` outcomes and errors).
- `services/api/cotraining/http/pacts.py`, `http/invites.py` (new), `http/deps.py` (`PactMember` dependency), `http/__init__.py` (include routers), `composition.py` (`Container.pacts`, wiring).
- `services/api/cotraining/settings.py`: the pact block; `tests/test_settings.py`: the new keys and the key count.
- `services/api/tests/`: `tests/fakes.py` (an in-memory `PactStore` and `FakeUnitOfWork.pacts`), `tests/app/test_pact_commands.py`, `tests/http/test_pact_routes.py`, `tests/http/test_pact_membership.py` (enumerator), `tests/test_openapi_auth.py` (the public entry's reason; the invite routes), `tests/db/test_pact_*.py` (migration, store, events, grants), `tests/http/conftest.py` and `tests/app/identity_support.py` (the container now carries `pacts`).
- `packages/contracts/openapi.json` and `src/schema.d.ts`: regenerated, not edited by hand.
- `services/api/AGENTS.md`, `docs/DECISIONS.md` (`W4 decisions (slice wp2-pact-api, 2026-12-22)`).

### The decisions the approach rests on (each with its evidence)

1. **Routes (all under `/v1`).** Pact: `POST /pacts` (create), `GET /pacts` (own, current memberships), `GET /pacts/{pact_id}`, `POST /pacts/{pact_id}/sign`, `POST /pacts/{pact_id}/pause` (request), `POST /pacts/{pact_id}/pause/respond` (consent), `POST /pacts/{pact_id}/pause/resume` (early resume; the domain has `Resume` with a member, `domain/pact.py:322`), `POST /pacts/{pact_id}/leave`, `POST /pacts/{pact_id}/renew`, `POST /pacts/{pact_id}/invites`. Invites: `GET /invites/{code}` (public preview), `POST /invites/{code}/accept`. BRIEF names all but `sign` and `pause/resume` (BRIEF.md:269-272); `sign` is needed because the domain's `Sign` carries the per-member weekly target (`domain/pact.py:94`) and AC-2.3 makes the signature, not the join, activate the pact; the task text says "accept the invite and the terms" as two acts.
2. **One event per command, with the domain's event kinds as the event types.** Transition commands emit the domain event's `kind` (`pact_signed`, `pact_activated`, `pause_requested`, `pact_paused`, `pact_resumed`, `pact_completed`, `pact_ended`, `pact_renewed`; `domain/pact.py:62-71`). The commands the domain does not model get handler-level types: `pact_created`, `invite_issued`, `invite_accepted`. Payloads carry ids and field names, never the forfeit text, a name or a code (`app/events.py:27-33`, `docs/DECISIONS.md` W3 decision 6; AGENTS.md "Payloads carry ids, never names or free text").
3. **Renew is one command, one event, two aggregates.** `decide(..., Renew)` marks the old pact renewed and emits `PactRenewed` (`domain/pact.py:359`, whose docstring says the next period "is a new pact with the same members", `:9-12`). The handler inserts the new `pacts` row and its `pact_members` rows in the same transaction and puts `new_pact_id` in the `pact_renewed` payload, so replay can derive the new pact from the one event and AC-X2 holds (`app/events.py:79-110` refuses a second event). The new pact starts `pending`.
4. **Invite accept is one event.** `invite_accepted {pact_id, invite_id, user_id}` marks the invite used with `UPDATE ... WHERE accepted_by IS NULL` (the race-safe single-use pattern of `consume_magic_link`, `app/ports.py` `consume_magic_link` docstring, `adapters/db/identity.py` `_MARK_USED`) and inserts the second `pact_members` row; the unique `(pact_id, user_id)` index and a row lock on the pact (`SELECT ... FOR UPDATE`) keep a pact at two members under concurrency.
5. **Membership guard = an unrevoked membership row, one dependency.** `PactMember = Annotated[UUID, Depends(require_member)]`-style dependency resolves `{pact_id}` after `current_user`; no row (pact missing, user not a member, or the user has left: `left_at IS NOT NULL`) is 404 with the same body, so existence is never revealed. Because FastAPI runs dependencies before validating the body, a request with `json={}` still gets 404 from a non-member; the existing 401 enumerator already depends on the same ordering (`tests/test_openapi_auth.py:84` sends `json={}` and expects 401).
6. **Refusal to status mapping.** `NOT_A_MEMBER` cannot reach a handler (the guard answered 404 first); `ILLEGAL_TRANSITION`, `TERMINAL_STATE`, `ALREADY_SIGNED`, `NO_PAUSE_REQUEST`, `OWN_PAUSE_REQUEST`, `LIVE_SESSION`, `ALREADY_RENEWED`, `NEVER_ACTIVATED`, `TOO_EARLY` give 409 with the reason string as the stable code; `TARGET_OUT_OF_RANGE` is caught earlier by the request model's range check so it is 422 (and still tested through `decide` on the fakes). `RefusalReason` says "the HTTP layer maps these to status codes later" (`domain/state_machine.py:25`).
7. **Pause.** `pause` (request) and `pause/respond` (consent) map to `RequestPause` and `ConsentPause`; there is no reason field in any request or response model, and a test walks the OpenAPI schema for the words `reason`, `note`, `message`, `comment` on the pause routes (AC-2.4). `ConsentPause.live_session` is supplied by the caller (`domain/pact.py:109`); no session table exists before W6/W8, so the handler passes `False` through a `LiveSessionProbe` port whose only implementation says no, which W6 replaces (Open Decision 5). The auto-end after `pause_max_days` is `Resume(member_id=None)` (`domain/pact.py:322`); the command exists and is tested, the tick wiring is Open Decision 6.
8. **Leave never needs consent and has no reason** (THREAT-MODEL T3: "Pause needs consent but leave never does. No reason field anywhere", THREAT-MODEL.md:46). It sets `left_at`, so the leaver's guard fails at once (T5, THREAT-MODEL.md:48).
9. **Invite.** The code is `secrets.token_urlsafe(invite_code_bytes)` (high entropy, T10, THREAT-MODEL.md:58), stored only as a SHA-256 hash like refresh tokens and magic links (`app/identity/secrets_util.py` `hash_token`, `new_opaque_token`; W3 decision 4), returned once in the create response. It expires after `invite_days`. The preview and accept answer 404 with one body for an unknown, expired, used or own-pact code (AC-2.2 "a third person cannot accept" is the used and own-code cases: the second user's accept consumes it and everyone after gets 404). The preview returns exactly three fields: inviter display name, reliability, proposed terms (AC-2.2, BRIEF.md:313). Reliability is `reliability(events, user_id, as_of, settings)` over the inviter's facts (`domain/reliability.py:39-57`); with no sessions yet it is `reliability_scale` (100, `:55-56`), so the field is the constant until W6 has facts; the plan must not read `domain_events` for it in this slice (the role `ct_api` may only `SELECT (seq)`, `adapters/db/grants.py:44-51`). Public preview and accept are rate limited per client address with the existing `SlidingWindowLimiter` (`app/identity/rate_limit.py`; client key as `http/auth.py:192-195`), because T10 asks for it.
10. **A pact needs both members before anyone may sign: the handler refuses `sign` while the pact has fewer than two `pact_members` (409 `awaiting_partner`).** The domain activates the pact when `len(signed_by) == len(state.member_ids)` (`domain/pact.py:258`), and `member_ids` is whatever the handler loads. With only the creator joined, the creator's own signature would make `signed_by` equal `member_ids` and activate a one-member pact (AC-2.3 says both members must have signed). The refusal is the handler's, since the domain cannot know the invite is outstanding; a test proves it on the fakes and on the database, and `PactState.member_ids` is always built from the two rows, in `joined_at` order (`weekly_targets` is in signing order, `domain/pact.py:74-84`). The same rule makes the second member's accept the one place the pact gets its second row (decision 4).
11. **The pact's timezone, start and end are fixed at the right moment and stored.** `pacts.timezone` is the creator's `users.timezone` at creation (BRIEF `pacts` columns `timezone`, `length_weeks`, `starts_on`, `forfeit_text`, `paused_until`, BRIEF.md:237; AC-X5), validated already by the identity slice's `Timezone` type. The domain's `Sign` does not set `ends_at`: it records `activated_at` only (`domain/pact.py:258-272`), and `PactState.ends_at` is "set by the caller" (`:74-84`), so the activation handler computes it with the landed pure helpers (`zone_time.week_start_date`, `zone_time.local_to_utc`, `domain/zone_time.py:40,61`) as the instant the local week that is `length_weeks` after `starts_on` begins, stores both, and passes `ends_at` into `PactState` when it loads. `starts_on` is the first Monday strictly after the local activation date, so the first plan-lock (Sunday 20:00, `settings.plan_lock`) is still ahead of it (Open Decision 10). The `Complete` command then refuses before `ends_at` (`domain/pact.py:337-345`, `_complete`: `TOO_EARLY`).

## Evidence

### Codebase

- `services/api/cotraining/domain/pact.py:52-71,74-84` - command and event kinds; `PactState` (`pact_id`, `status`, `member_ids`, `signed_by`, `weekly_targets`, `ends_at`, `pause_requested_by`, `paused_until`, `renewed_at`, `activated_at`).
- `domain/pact.py:9-12,359-370` - Renew leaves the old pact terminal and "the next period is a new pact"; `ALREADY_RENEWED` and `NEVER_ACTIVATED` refusals; `ends_at` is "set by the caller (no settings key yet)" (`:74-84`, the `PactState` docstring).
- `domain/pact.py:380-420` - the rule table: ENDED and COMPLETED allow `Renew`; PENDING and ACTIVE allow `Leave`; `decide` at the end.
- `domain/state_machine.py:24-44` - `RefusalReason`; `:47-64` `Transitioned`, `Refused`.
- `app/events.py:27-33,79-110` - `NewEvent(type, pact_id, actor_id, payload)`; `run_command`; refuses 0 or 2 events, a handler that commits.
- `app/ports.py` `UnitOfWork` (identity only); `app/events.py:40-53` - handler view forwards `identity` only (both gain `pacts`).
- `adapters/db/uow.py:46-50` - `SqlUnitOfWork.identity` builds a store on the open connection.
- `adapters/db/grants.py:57-116,3-9` - `GRANTS`, `_api(update=..., delete=...)`, `_readonly(...)`; the head matrix is compared with the database by `tests/db/test_grants.py` and a table without an entry fails.
- `alembic/versions/0002_identity.py:1-18,100-121,126-135` - revision style: literals only, `ALTER TABLE ... OWNER TO ct_owner`, `REVOKE ALL ... FROM PUBLIC`, grants, a downgrade that drops in reverse order; `tests/test_alembic_revisions.py:20-33` fails a revision that imports `cotraining`.
- `http/deps.py:22-60` - `current_user` answers 401 before the container is built; `ContainerDep`, `CurrentUser`.
- `http/me.py:20-31` - router with `dependencies=[Depends(current_user)]` and documented 401/503 responses; `http/__init__.py:45-62` - `create_app` includes routers.
- `composition.py:43-48` and `build_container` - `Container(identity, access_tokens, provider_configured)`; `build_container`; adding a field breaks `tests/http/conftest.py:20-26` and every `Container(...)` call, so those test files change.
- `tests/test_openapi_auth.py:35,57-61,64-95,98-106,113-120` - the FUTURE entry for `GET /v1/invites/{code}`, `_concrete` (UUID 1 for every path parameter), `operations`, `unguarded`, the public-list rot test, the negative control.
- `tests/fakes.py:192-250` - `FakeUnitOfWork` snapshots and restores the identity store on rollback; the pact store needs the same.
- `settings.py:121-141` - the identity block pattern with a decision reference per key; `tests/test_settings.py` holds `EXPECTED` and the key count (the plan must read its tail before editing; only the head was read here).
- `AGENTS.md (services/api):82` - the literal scan fails on any int or float literal under `cotraining/` equal to a settings default, outside `settings.py`; 4, 2, 6, 1, 14, 24, 50 and 100 are already defaults, so no such literal may appear in the new code (`pause_max_days` 14, `weekly_target_range` 1 to 6, `snaps_per_session_min` 2 and others).
- `services/api/cotraining/domain/reliability.py:39-57` - empty facts give `reliability_scale`.
- `domain/pact.py:243-272` - `_sign` activates when every id in `member_ids` has signed and sets `activated_at` but not `ends_at`; with one id in `member_ids` the first signature activates (read at e4b5a90). `domain/zone_time.py:40-75` - `local_to_utc`, `week_start_date`, `week_start`, `week_end`, `next_day_start`: the helpers for `starts_on` and `ends_at`. `settings.py` has no pact length, invite or forfeit key (grep of `pact`, `invite`, `length` at the recorded commit).
- `delivery/cotraining/SPEC.md:110-111,135-139` (platform) - AC-X7, AC-X8, AC-2.1 to AC-2.5; `BRIEF.md:239,269-272,313` - `invites` columns, the endpoint names, the invite page fields; `define/BACKLOG.md:37-47` - E2-1 to E2-6; `THREAT-MODEL.md:46,48,58` - T3, T5, T10; `build/WAVE-PLAN.md:28,74` - change 9 and the slice row.
- Environment: no `services/api/.venv` and no `node_modules` in the worktree (`ls` today), so `uv sync --project services/api` and `npm ci` come first (CLAUDE.md). `docker ps` works on this machine, so `--full` can start the compose postgres; two other W4 worktrees may run it too.

### External

- None. No web source was needed; every claim is from the repository and the platform delivery record.

### Conventions Observed

- Projection write in the command's transaction through a port on the unit of work - `app/ports.py:51-56`, `app/events.py:52-53`, `adapters/db/uow.py:48-50`.
- A refusal is an exception raised inside the handler, which rolls back and writes no event - `app/identity/commands.py:1-12`.
- One revision per slice, literals only, expand then contract - `0002_identity.py:11-18`, AGENTS.md "Migrations".
- Ids from `IdSource` (UUIDv7), time from the injected `Clock`, never the wall clock in `app/` - `app/identity/commands.py:99-118`.
- Every request string uses a type from `cotraining.http.fields` with a `max_length` - AGENTS.md "Request caps"; `http/fields.py`; extra fields forbidden (`ConfigDict(extra="forbid")`, `http/me.py:44-46`).
- A new route either depends on `current_user` or is added to the public list with its reason - AGENTS.md boundaries; `tests/test_openapi_auth.py:28-37`.
- Two proofs per command that writes an event, one on the fakes and one on the database as `ct_api` with a row count and zero for every refusal - AGENTS.md "One event per identity command"; the pact commands add rows to both.
- Test values built at test time, no 8-plus character literal assigned to a name containing `token`, `secret` or `password` - AGENTS.md "Identity tests"; invite codes in tests come from the service or `secrets`.
- Synthetic data: `user-synthetic-a`, `pact-demo-1`, `example.test` - CLAUDE.md "Rules".

## Alternatives Evaluated

### Alternative A: Event-sourced reads (rebuild `PactState` by folding `domain_events`)

- Summary: store nothing but events; each handler folds the pact's events into a `PactState`.
- Pros: one source of truth; no projection drift.
- Cons: `ct_api` holds `SELECT (seq)` only on `domain_events` (`adapters/db/grants.py:44-51`), so the API cannot read payloads without widening the grant; the new-pact-on-renew and invite state have no domain event for most fields; `GET /pacts` would fold per request.
- Rejected because: the grant matrix is a W2 decision (the event table is write-only for the API) and widening it is outside this slice; W3 chose projection rows for the same reason (`docs/DECISIONS.md` W3 decision 1).

### Alternative B: Two events for renew (`pact_renewed` then `pact_created`)

- Summary: the domain emits `PactRenewed`; a second event creates the new pact.
- Pros: each event matches one domain fact.
- Cons: breaks "exactly one event per command" (`app/events.py:79-110` raises `EventCountError`), so it would need two commands and two round trips, leaving a window where the old pact is renewed and no next pact exists.
- Rejected because: AC-X2 and `run_command` forbid it; carrying `new_pact_id` in the one payload keeps replay sound.

### Alternative C: Membership checked inside each handler

- Summary: each command checks membership itself and raises `NotFound`.
- Pros: no extra dependency.
- Cons: body validation can answer 422 before the handler runs, so a non-member could learn a route's schema and existence by status; one forgotten check is silent. The AC-X7 enumerator would have to rely on the handler.
- Rejected because: the dependency runs before body validation (the 401 enumerator already depends on it), is one place to review, and is what E2-6 asks for: "one dependency enforces membership" (`define/BACKLOG.md:47`).

### Alternative D: Accept the invite and sign in one request

- Summary: `POST /invites/{code}/accept` carries the weekly target and signs.
- Pros: fewer round trips.
- Cons: the domain needs two commands (join is not a domain command, `Sign` is); one event per command forbids both in one call; AC-2.3 needs the consent screen between join and signature.
- Rejected because: one command, one event, and the signing screen is a separate step in the spec.

## Open Decisions for the User

Taken unattended on the recommendation; David may override any of them (log them in DECISIONS as the plan states).

1. **Renew creates a `pending` pact that both members sign again** (recommended; terms pre-filled with the same length and forfeit, targets proposed from the old signatures). The alternative, an `active` pact with carried-over signatures, skips the consent text of AC-2.3 and AC-9.5 for a new period. This is not a change to the four pact rules.
2. **Renew of an `ended` pact is refused by the handler (409 `partner_left`) while the domain allows it** (`domain/pact.py:416`), because an ended pact ends only by leave, so "the same members" would be one person. Only a `completed` pact renews. Recommendation: refuse. The alternative is a one-member pending pact that re-invites; that is a product choice.
3. **A leaver gets 404 on the pact at once** (the guard needs an unrevoked membership; T5). `GET /pacts` lists current memberships only. The alternative, letting a leaver read the ended pact, widens what the guard means and is not in the spec.
4. **No `PATCH /pacts/{id}/terms` in this slice.** Length and forfeit are set at create; each member's target is set at signing. The BRIEF lists the route (BRIEF.md:270) but the task and AC-2.1 to AC-2.5 do not require it, and the domain has no terms-change command. Add it as its own slice if wanted.
5. **`live_session` is `False` until W6/W8**: no session exists, so AC-2.4's "a live session cannot be paused" is proven on the domain (a fake probe returns true) and on the handler through the port, and wired for real when sessions land. Recommendation: define the port now, with a `NoLiveSession` default in composition.
6. **Auto-resume of an expired pause and auto-complete at `ends_at`: commands only, no tick wiring.** `PactService.expire_pauses(now)` and `complete_due(now)` exist and are tested, so the tick job can call them; `jobs/tick.py` stays the idle heartbeat in this slice because the task says no planning and the tick's plan steps are W6. Alternative: wire a tick step now (touches `jobs/tick.py` and its tests). AC-2.4's "ends automatically" is then met by the command and not yet by a running job; say so in the changes log.
7. **Pact length bounds and the invite lifetime are new rules, so they go in settings**: `pact_length_weeks_default` (4, BRIEF.md:40), `pact_length_weeks_range` (1 to 12 is a proposal, not in the spec), `invite_days` (7 proposed), `invite_code_bytes` (16 proposed), `forfeit_text_max_chars` (200 proposed), `invite_requests_per_client` and `invite_request_window_minutes` (reusing the magic-link figures, 10 and 60, as proposals). None is in the spec; the plan states them as proposals in DECISIONS for David to change.
8. **Forfeit text is free text on the pact row**, which BRIEF's data model already lists (`pacts.forfeit_text`, BRIEF.md:233). It is not a new category of personal data (AC-X12 stop list), so no stop; the payload never carries it, and the preview returns it only to the code holder as part of "proposed terms".
9. **One pact at a time per user is not enforced** (no spec rule; SPEC and BRIEF say nothing). Recommendation: do not invent one; record it in DECISIONS and leave `GET /pacts` a list. AC-8.5 ("no pact means invite only") is a client concern.
10. **Start and end of a pact (decision 11 above).** `starts_on` = the first Monday after the local activation date; `ends_at` = `starts_on + length_weeks` at 00:00 in the pact's timezone. Alternatives: start the current week at once (no plan-lock window for week 1), or start the Monday on or after activation (a Monday activation then gives no time to plan). Recommendation: the first Monday strictly after activation. Who creates the first `pact_weeks` row is W6's (planning), so this slice stores the dates and creates no week. A pact that never activates has `starts_on` null.

## Potential Next Research

- The tick steps for expired pauses and due completion - Reason: AC-2.4 "ends automatically" needs a running job; W6 owns the tick's plan steps. Reference: `jobs/tick.py`, `domain/pact.py:322`.
- Reliability on the invite preview from real facts - Reason: today it is a constant 100 because no sessions exist. Reference: `domain/reliability.py:39-57`; needs a read model for `ct_api` or a projection once W6 lands.
- A shared rate-limit store for the invite routes - Reason: the limiter is per process, as W3 decision 8 already noted. Reference: `app/identity/rate_limit.py`.
- Concurrent `--full` runs across W4 worktrees - Reason: the compose project name and ports are shared; a wave-level serialisation of `--full` may be needed. Reference: `scripts/check.mjs` header (refuses to start when project `cotraining` is running).
- Handoff note for the plan, verification: negative control as the task states: drop the membership dependency from one route, run the enumerator (it must fail naming that route), restore with `git checkout --`; run `npm run generate -w @cotraining/contracts` after the last route or model change and again after the last review fix.
