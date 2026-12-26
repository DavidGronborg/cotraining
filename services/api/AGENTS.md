# Agent instructions: services/api

## Overview

The Python package `cotraining`: the FastAPI app and the jobs share it, and one image runs it with four entrypoints (`api`, `tick`, `moment`, `media`). It serves `GET /health` (since W0) and the identity API (W3, `wp1-identity-api`: `/v1/auth/*` sign-in with Apple, Google, magic link and the guarded dev sign-in; `/v1/me` and `/v1/me/devices` behind a bearer token) and the pact API (W4, `wp2-pact-api`: `/v1/pacts` create, list, read, invite, sign, pause request, consent and resume, leave and renew behind a bearer token and the membership check; `/v1/invites/{code}`, a public preview and a signed-in accept), holds every config key in `cotraining.settings`, and keeps its pure domain rules in the package `cotraining.domain`, whose modules include `cotraining.domain.moment_draw` (W2: the AC-4.6 moment draw and the AC-4.7 capture window) and `cotraining.domain.quiet_hours` (W5: AC-7.3). It holds the transactional notification outbox (W5, `wp7-outbox-pushsender`: E7-1, `cotraining.app.outbox`), which no trigger fills yet; its jobs are still idle heartbeat loops, the tick's outbox drain step staying off until a push sender exists (D6).

## Stack

| Concern | Choice |
| --- | --- |
| Runtime | Python 3.12 (`.python-version`), managed by `uv`; `uv.lock` committed |
| Framework | FastAPI, Pydantic v2, uvicorn |
| Database | PostgreSQL 16 + SQLAlchemy 2 async (asyncpg) and Alembic (`alembic.ini`, `alembic/versions/`) |
| Tooling | ruff (lint and format), mypy `--strict`, pytest |
| Container | `services/worker/Dockerfile` (one image, four entrypoints) |

## Boundaries

Module boundaries (ARCHITECTURE 2.2):

- `cotraining.domain`: pure functions and dataclasses (`quiet_hours.release_at`: when a push due in the recipient's quiet hours may go, W5). No I/O, no clock, no random, no framework import. Time and randomness arrive as arguments from an injected `Clock` and `RandomSource`; numbers arrive in a `Settings` argument.
- `cotraining.app`: command handlers and the ports (`Clock`, `RandomSource`, `IdentityStore`, `ProviderTokenVerifier`, `EmailSender`, `IdSource`, `AccessTokenIssuer`, `DevSignInGate`, `OutboxStore`, `OutboxDrainUnit`, `PushSender`, later `BlobStore`, `Scheduler`, ...). `PushSender` is a port only: the recording fake is in `tests/fakes.py`, and no adapter exists before the WP4 gate (W5 decision 7). `cotraining.app.outbox` holds `enqueue_push`, `OutboxDrainer` and the retry rule (see "Outbox" below). `cotraining.app.identity` holds the identity commands; a handler reaches projection rows only through `uow.identity`, in the command's transaction (W3 decision 1). `cotraining.app.pact` holds the pact commands and reads (`PactService`): they load rows through `uow.pacts`, call the landed `cotraining.domain.pact.decide` for every transition it models and write the rows it implies; `LiveSessionProbe` answers whether a pact has a live session, and its only implementation, `NoLiveSession`, says no until sessions exist (W4 pact-api decisions 2 and 9).
- `cotraining.http`: FastAPI routers and the OpenAPI schema. `GET /health` is unversioned; product routes go under `/v1`. `create_app(container_provider)` builds the app; the module-level `app` builds the production graph lazily, so it imports with no configuration. Every route outside the public list in `tests/test_openapi_auth.py` depends on `cotraining.http.deps.current_user` (AC-X8): a new route either does too or is added to that list with its reason. Every `{pact_id}` route also depends on `cotraining.http.deps.require_member`, the one membership check (AC-X7, E2-6): 404 with one body for a missing pact and for a caller who is not, or no longer, a member, before the body is read. `tests/http/test_pact_membership.py` enumerates those routes from the schema and fails a route without the dependency; a new pact route adds it.
- `cotraining.jobs.tick|moment|media`: thin job shells. They may read the wall clock; the domain may not. `tick.run_tick` runs the outbox drain loop when it is given an `OutboxDrainer`; `main` passes `composition.build_outbox_drainer(None)`, which is `None`, so the tick stays the idle heartbeat (W5 decision 7).
- `cotraining.settings`: the one home of numeric rules (AC-X1).
- `cotraining.composition`: the production object graph (`build_container`, `LazyContainer`), built on the first request that needs it; a missing `COTRAINING_DATABASE_URL` or `COTRAINING_JWT_SIGNING_KEY` answers 503. It must never wire a seeded random source (T7, `tests/test_composition.py`).
- `cotraining.adapters.auth`: the access-token service (HS256 JWT), the Apple and Google ID-token verifier (`PyJWKClient`, injected key-set fetch), the logging email sender (the only `EmailSender` so far: it logs the link id, never the address, link or token), UUIDv7 ids, the dev sign-in policy, and `config` (the environment variables below).
- `cotraining.adapters.db`: the engine, `SqlUnitOfWork` (with `identity`, `pacts` and `outbox`, the `SqlIdentityStore`, `SqlPactStore` and `SqlOutboxStore` on its connection), `SqlOutboxDrainUnit` (the drain's own transaction, as `ct_jobs`), the `ct_*` role names (`roles.py`) and the grant matrix (`grants.py`). SQLAlchemy is imported only under `cotraining.adapters`; `cotraining.app` imports none. Later adapters (`azure.*`) live under `cotraining.adapters` too.
- Every state change runs through `cotraining.app.events.run_command`: one command writes exactly one `domain_events` row in its transaction (AC-X2). The one exception is the outbox drain's delivery bookkeeping (`sent_at`, `attempts`, `send_after`, `last_error`, `given_up_at`), which is not domain state and writes no event (W5 decision 5).
- D6: no camera, upload, queue consumption, push or WebSocket code before C1 to C4 close. The outbox and the `PushSender` port are not push I/O; an `ExpoPushSender`, an Expo SDK dependency or any HTTP client is.

## Commands

Run from the repository root:

```bash
uv sync --project services/api                                  # install (Python 3.12 + dev tools)
uv run --directory services/api pytest                          # tests
uv run --directory services/api ruff check                      # lint
uv run --directory services/api ruff format --check             # format
uv run --directory services/api mypy                            # types (strict)
uv run --directory services/api python -m tools.scan            # clock/random guard + literal scan
uv run --directory services/api python -m cotraining.entrypoints api   # serve on $PORT (default 8000)
uv run --directory services/api alembic upgrade head            # migrate (needs the variables below)
uv run --directory services/api alembic downgrade base          # reverse every revision
uv run --directory services/api pytest tests/db -rs             # database tests: need the compose postgres
docker compose -f infra/compose.yaml up -d --wait postgres      # start only postgres (127.0.0.1:4711)
```

Migrations read `COTRAINING_DATABASE_URL` (`postgresql+asyncpg://...`: the superuser locally; hosted, an admin login with `CREATEROLE`, never `ct_owner`, which cannot create roles; as a non-superuser that admin gets SET and INHERIT on the roles from revision 0001, and revisions 0001 to 0004 grant `ct_owner` CREATE on `public` only for their ownership changes, PostgreSQL 16, proven by `tests/db/test_migration_admin.py`) and one password per role: `COTRAINING_DB_PASSWORD_CT_OWNER`, `_CT_API`, `_CT_JOBS`, `_CT_ERASURE`, `_CT_READONLY`. Locally every one is the placeholder `dev-only-not-a-secret`; set them in the shell, never in a file. Offline `--sql` generation is refused. The database tests create and drop their own `ct_test_<hex>` databases, set the role variables to the placeholder when unset, and skip with the reason when Postgres is down, unless `COTRAINING_REQUIRE_DB=1` (set by `check.mjs --full`), which makes them fail instead.

The identity API reads these variables (`cotraining.adapters.auth.config`); none has a value in any file. Secrets are marked; hosted they come from Key Vault through a Container Apps `secretRef`, locally from a shell variable, never a file:

| Variable | Meaning |
| --- | --- |
| `COTRAINING_JWT_SIGNING_KEY` | **secret**, required: HS256 access-token key, at least `signing_key_min_bytes` bytes; unset means 503 |
| `COTRAINING_JWT_SIGNING_KEY_PREVIOUS` | **secret**, optional: the previous key during a rotation, verify only |
| `COTRAINING_JWT_ISSUER` | default `cotraining-api` |
| `COTRAINING_APPLE_AUDIENCES` | comma-separated client ids; default the bundle id `dk.dsgit.cotraining` |
| `COTRAINING_GOOGLE_AUDIENCES` | comma-separated client ids; no default: unset means Google sign-in answers 503 |
| `COTRAINING_MAGIC_LINK_BASE_URL` | default `cotraining://auth/magic-link` |
| `COTRAINING_ENVIRONMENT` | `local` or anything else; unset reads as hosted |
| `COTRAINING_DEV_SIGNIN` | `on` to enable the D8 dev sign-in (every guard must hold, W3 decision 9) |
| `COTRAINING_DEV_SIGNIN_PASSPHRASE` | **secret**: at least `dev_signin_passphrase_min_chars` characters |
| `COTRAINING_DEV_SIGNIN_EMAILS` | comma-separated allow-list; every address must end in `@example.test` |
| `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED` | `yes` to allow it outside `local`; David's decision alone |
| `COTRAINING_FORWARDED_ALLOW_IPS` | the proxy hops whose `X-Forwarded-For` uvicorn believes (comma-separated addresses or networks); unset means loopback only. Hosted: the ingress hop's addresses, or the per-client magic-link limit keys on the ingress (W3 decision 8) |

**Dev sign-in (D8, W3 decision 9): the guard.** `POST /v1/auth/dev` is off by default and answers 404 unless every one of these holds (`cotraining.adapters.auth.dev_signin.DevSignInPolicy`): `COTRAINING_DEV_SIGNIN=on`; `COTRAINING_DEV_SIGNIN_PASSPHRASE` set and at least `dev_signin_passphrase_min_chars` long; `COTRAINING_DEV_SIGNIN_EMAILS` non-empty with every address ending `@example.test`; and either `COTRAINING_ENVIRONMENT=local` or `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes` (unset `COTRAINING_ENVIRONMENT` reads as hosted). A wrong passphrase or an unlisted address answers 401; after `dev_signin_failures_per_window` such failures in `magic_link_request_window_minutes`, counted per process, every attempt answers 401 until the window frees, the right passphrase included. It still requires the 16+ confirmation, issues ordinary tokens, never an admin claim, and signs the tester in as an allow-listed synthetic account, never as a real person. Do not loosen a guard, raise the limit or add a bypass: a change here is a change to D8 and is David's.

**Enabling it for TestFlight testing is David's act, never an agent's.** He creates the passphrase in Key Vault with `scripts/hosting-secrets.ps1 -DevPassphrase` and sets the four template parameters `devSignin`, `devSigninEmails` (synthetic `@example.test` addresses only), `devSigninAllowHosted` and `devSigninPassphraseSecretName` in `infra/main.dev.bicepparam`; the template then maps the variables, the passphrase through a `secretRef`. Setting `devSignin` back to `off` and deploying turns it off. The steps are in `docs/DEPLOY.md` ("The dev sign-in for TestFlight testing"). No passphrase is written in any file, test or commit; tests build theirs with `secrets`. The mobile app has no dev sign-in screen yet (a later `apps/mobile` slice), so today only a direct API call can use it.

**Nonce contract (review F-m24).** For Apple and Google sign-in the app generates a random raw nonce. It hands Apple the SHA-256 hex of that nonce and Google the raw nonce, then sends the raw nonce to `POST /v1/auth/apple` or `/v1/auth/google` with the ID token. The verifier hashes it for Apple before comparing and compares it as sent for Google (`cotraining.adapters.auth.providers._expected_nonce`).

**Request caps.** Every request string has a `max_length` (`cotraining.http.fields`): short text, addresses, device fields and timezones at `device_field_max_chars`; credentials (`id_token`, the magic-link `token`, `refresh_token`, the dev `passphrase`) at `credential_field_max_chars`, because a provider ID token is a JWT of a few KB (W3 decision 20). A new request string uses one of these types. A timezone must be in the pinned `tzdata` package's zone list as well as load in `ZoneInfo`: a Linux host's zoneinfo loads non-zones such as `posixrules` and `localtime`, so loading alone answers differently per host (W3 decision 20).

`node scripts/check.mjs` runs all of these in order.

## Conventions

- **Test first** for domain logic: write the test, run it red, then the code. Tests use `tests/fakes.py` (`FixedClock`, `SeededRandom`); never the wall clock in a domain test.
- **The scan.** `tools/scan.py` fails on a clock or random read under `cotraining/domain/` (and `services/api/domain/` should it exist) and on any int or float literal under `cotraining/` (outside `settings.py`) equal to a settings default. To allow a number that is not a rule, add one entry to `ALLOWED_SITES` in `tools/scan_allowlist.py` with its reason; there are no inline waivers, and a stale entry fails a test. A rule belongs in `cotraining.settings`.
- After changing a route or a response model, run `npm run generate -w @cotraining/contracts` and commit the regenerated contract.
- Fixtures use synthetic names only (`user-synthetic-a`, `pact-demo-1`).
- **Migrations** are expand-contract and reversible: every revision has a working `downgrade`, tested by `tests/db/test_migration.py`. A revision is frozen history: it imports nothing from `cotraining` (guarded by `tests/test_alembic_revisions.py`) and writes its role names and grants as literals. A new table, or any grant change, declares the head's grants in `cotraining/adapters/db/grants.py` and grants them in a new revision in the same slice, or `tests/db/test_grants.py` fails.
- **Identity tests build every key and token at test time** (`secrets`, `cryptography`, `tests/auth/keys.py`): never a key, PEM block or JWT-shaped literal, and never a string literal of 8 or more characters assigned to a name containing `token`, `secret` or `password` (the secret scan's `generic-assignment` rule); build such values from a call or a constant with a neutral name. The provider verifier takes an injected key-set fetch, so no test opens a socket.
- **A port call that may block on the network runs off the event loop** (`asyncio.to_thread`), as `IdentityService.sign_in_with_provider` does with the provider verifier (W3 decision 17); a test proves the call runs on another thread.
- **One event per command** is proven twice: on the fakes (`tests/app/test_identity_commands.py`, `tests/app/test_pact_commands.py`) and on the database as `ct_api` (`tests/db/test_identity_events.py`, `tests/db/test_pact_events.py`, a row count per command and zero for every refusal). A new command adds a row to both.
- **Pact commands** (W4 pact-api decisions 2 to 8): one `run_command` per command; the domain event's kind is the event type (`pact_signed`, `pact_activated`, `pause_requested`, `pact_paused`, `pact_resumed`, `pact_completed`, `pact_ended`, `pact_renewed`), and the three commands the domain does not model are `pact_created`, `invite_issued` and `invite_accepted`. A refusal raises `PactConflict(code)` (409, the code as `detail`), `PactNotFound` or `InviteNotFound` (404) inside the handler. Payloads never carry the forfeit text, a display name or an invite code. An invite code is opaque (`opaque_token_bytes`) and stored only as SHA-256, like refresh tokens; accepting it is single use (`UPDATE ... WHERE accepted_by IS NULL`) under a row lock on the pact. `expire_pauses` and `complete_due` exist as commands; the tick job does not call them yet (W4 pact-api decision 9).
- **Outbox** (W5 decisions 1 to 7, 12 and 13). A push is enqueued only through `cotraining.app.outbox.enqueue_push`, inside a `run_command` handler, so it goes through `uow.outbox` on the command's transaction and rolls back with it; never write `notification_outbox` any other way. Its `dedupe_key` is `<trigger>:<entity_id>:<recipient_id>` (UNIQUE, `ON CONFLICT DO NOTHING`): one cause, one message per recipient. The body comes from `cotraining.domain.push_copy.render`; the payload holds the text (`body`), the recipient's zone (`tz`) and the quiet policy (`quiet`). Quiet hours are applied at enqueue in the recipient's time zone (`send_after`) and again by the drain: a row claimed inside the window is held to its end with no send, and a retry's backoff that ends inside it waits for its end. A pass that raises after its claim counts a `drain_error` attempt against that row in a fresh unit, so one bad row never blocks the queue. The drain is at least once; `last_error` holds only `no_device`, `unregistered`, `retryable`, `sender_error`, `retry_limit`, `malformed` or `drain_error`, never an exception's text, a token or a body, and a `PushMessage` repr names neither. A new trigger that enqueues adds a fake test (`tests/app/test_outbox.py`) and a database twin as `ct_api` (`tests/db/test_outbox_store.py`).
- **`domain_events` is append-only.** A trigger refuses UPDATE, DELETE and TRUNCATE for every role; only `ct_erasure` may rewrite `actor_id` and remove or null payload values (ADR-05). Payloads carry ids, never names or free text.
