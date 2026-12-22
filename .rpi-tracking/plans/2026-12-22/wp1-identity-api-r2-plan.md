<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: plan:wp1-identity-api-r2 -->
# Implementation Plan: wp1-identity-api-r2 (CoTraining W3, round 2 of the identity API)

**Research:** `.rpi-tracking/research/2026-12-22/wp1-identity-api-r2-research.md`
**Date:** 2026-12-22
**Task kind:** change - STAGE-INPUT `taskKind`; round 2 of a reviewed slice, fixing the review log's open findings
Recurrence verdict: DOWN - request-validation 500s and unpinned wiring drop because widened exception catch, field caps and negative-controlled tests pin each fix

Repo: external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-identity-api-r2`, branch `run/wp1-identity-api-r2`, research commit 5e3d779. Commands come from the repo's `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs --full`), never the platform's. The skill text was read in the platform: `rpi-plan` v1.1.0 9902e1db174e; `rpi-conventions` v1.1.11 e98bc35f780e. Nobody could be asked; every choice below is recorded as an assumption or an Open Decision taken on its recommendation. This plan was written in one context (no Agent tool).

## Overview

Close the round-1 review's open findings for the identity API (F-M5 timezone 500, minors F-m18 to F-m25, RT54), prove the four already-fixed majors with recorded negative controls and one extra separate-budget test, and document the dev sign-in guard, its TestFlight enabling steps, the nonce contract and David's answers to decision 19.

## Objectives

### User Requirements

- "(1) ct_readonly must not read auth_identities.subject where it holds an email address" — Source: task; already holds at `services/api/alembic/versions/0002_identity.py:116-118` (research §The five majors 1). Kept true, re-proven by the existing 42501 test in `check.mjs --full`.
- "(2) the per-client magic-link rate limit must key on the real client behind the Container Apps ingress ... with a test that two clients behind the proxy get separate budgets" — Source: task; mechanism holds (`entrypoints.py:23-44`, `auth.py:192`); this plan adds an explicit two-client budget test and the negative control (research §The five majors 2).
- "(3) the provider JWKS fetch must not block the event loop ... with a test" — Source: task; holds (`commands.py:205-209`, `tests/app/test_identity_commands.py:395-430`); `HttpsJwks` itself gets tests (F-m23).
- "(4) a test that a magic link still verifies just before magic_link_minutes ends" — Source: task; holds (`tests/app/test_identity_commands.py:327`, `tests/db/test_identity_events.py:338`).
- "(5) F-M5: the timezone validator must answer 422, not 500, for directory-like keys such as America or Etc, with tests" — Source: task; open (research §The five majors 5).
- "fix the minors F-m1 to F-m25 that are cheap and safe, and record each one you leave with its reason" — Source: task; open set is F-m18 to F-m25 plus carried F-m10, F-m13 to F-m16 (research §Assumptions).
- "keep display_name in PATCH /v1/me and keep the verify-only previous signing key; strict refresh-reuse revocation stays" — Source: task (David's answers to decision 19).
- "Keep the configuration-gated dev sign-in (off by default) and its attempt limit; make sure its guard and how David enables it for TestFlight testing are written in services/api/AGENTS.md and docs/DEPLOY.md, without any secret value" — Source: task.
- "check both read correctly" (`docs/DECISIONS.md` merge, `test_settings.py` count 66) — Source: task; both read correctly (research §The merged files).
- "`node scripts/check.mjs --full` exits 0 with this slice's files staged; negative controls for the rate-limit key and the timezone 422" — Source: task.

### Derived Objectives

- Record a red run for each new test (RT49): lock, caps, logout device, dev lockout at limit minus one, limiter order, link builder — Derived from: research §Verification and negative controls.
- Count-check moves 66 → 67 with one new settings key `credential_field_max_chars` (AC-X1 literal scan) — Derived from: research §F-m19, Alternative E.
- Regenerate the contract after the request-model caps change — Derived from: research §Conventions Observed.

## Root Cause and Fix

N/A - change: round-2 rework of a reviewed slice; F-M5's cause is stated under Testing and in research §The five majors 5 (`ZoneInfo` raises `PermissionError`/`IsADirectoryError`, an `OSError`, which Pydantic does not turn into a 422).

## Context

### Files this plan touches

- `services/api/cotraining/http/fields.py` — modify: catch `OSError` in `_iana_timezone`
- `services/api/cotraining/composition.py` — modify: lock in `LazyContainer.__call__`
- `services/api/cotraining/settings.py` — modify: add `credential_field_max_chars`
- `services/api/cotraining/http/auth.py` — modify: `max_length` on `id_token`, `token`, `refresh_token` (two models), `passphrase`
- `services/api/cotraining/app/identity/commands.py` — modify: limiter check order (F-m20 half), link query building (RT54), logout of a revoked family removes the device (F-m25)
- `services/api/tests/http/test_fields.py` — add: field-level timezone cases
- `services/api/tests/http/test_me_routes.py` — modify: `America`, `Etc` refused with 422; `Etc/UTC` accepted
- `services/api/tests/http/test_auth_routes.py` — modify: sign-up body with `America` is 422; two-client separate-budget test; over-cap credential fields are 422
- `services/api/tests/test_composition.py` — modify: lock test (threads, slow build); `refresh_jwks` wiring test
- `services/api/tests/test_settings.py` — modify: `EXPECTED` entry, count 67, comment
- `services/api/tests/app/test_identity_commands.py` — modify: limiter order test, link-with-query test, logout-of-revoked-family test, lockout at limit minus one
- `services/api/tests/app/identity_support.py` — modify only if needed: a link base URL parameter on `World` (default `LINK_BASE`, line 75)
- `services/api/tests/db/test_identity_events.py` — modify: event-table row for logout of a revoked family with a device
- `services/api/tests/auth/test_providers.py` — modify: `HttpsJwks` tests with `PyJWKClient` patched
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated (`npm run generate -w @cotraining/contracts`)
- `services/api/AGENTS.md` — modify: dev sign-in guard and TestFlight enabling, nonce contract, credential cap
- `docs/DEPLOY.md` — modify: identity variables and dev sign-in enabling note (no value)
- `docs/DECISIONS.md` — modify: this slice's W3 section only (item 19 updated with David's answers; new items 20 and 21)
- Read-only: `services/api/alembic/versions/0002_identity.py`, `services/api/cotraining/entrypoints.py`, `services/api/cotraining/adapters/auth/providers.py`, `services/api/cotraining/adapters/auth/dev_signin.py`, `services/api/cotraining/app/identity/rate_limit.py`, `services/api/cotraining/http/deps.py`, `services/api/cotraining/http/me.py`, `.rpi-tracking/reviews/2026-12-21/wp1-identity-api-review.md`

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` (repo) — commands, file ownership, conventions
- AC-X1 literal scan (`tools/scan.py`): no int literal under `cotraining/` equal to a settings default; numbers live in `settings.py`
- Secret scan `generic-assignment`: never assign a long string literal to a name containing `token`, `secret`, `password`; build over-cap values at test time (`"x" * (cap + 1)`)
- One event per command, proven on fakes and on the database
- Contract regenerated and committed on a request-model change
- Synthetic data only (`@example.test`, `192.0.2.0/24`); no network, no real provider, no cloud call (D6)

### External dependencies

- Python 3.12 `zoneinfo` + `tzdata` wheel — behaviour observed locally 2026-12-22 (research §External)
- PyJWT 2.15.1 `PyJWKClient` — patched in tests, no network
- uvicorn `ProxyHeadersMiddleware` — already used by the proxy tests
- Compose Postgres on ports 4710-4714 for `check.mjs --full`

## Adjacent Code

- `services/api/cotraining/http/me.py:45` — uses `Timezone`; fixed by the shared validator, no edit.
- `services/api/cotraining/http/deps.py:28-47` — `get_container`/`current_user` run in the threadpool, the reason for the lock; no edit.
- `services/api/cotraining/app/identity/rate_limit.py` — `exhausted()` already exists (records nothing); used by the new order, no edit.
- `services/api/cotraining/adapters/auth/providers.py:44-70,88-93` — `HttpsJwks` and `_expected_nonce` gain tests and docs only; no code edit.
- `services/api/cotraining/adapters/auth/dev_signin.py:15-39` — the guard being documented; no edit (David: keep it, off by default).
- `services/api/cotraining/entrypoints.py:23-44` and `alembic/versions/0002_identity.py:116-118` — majors 2 and 1, already correct; no edit (research Alternative A rejected).
- `services/api/cotraining/http/fields.py:41-49` — `ShortText`/`EmailAddress` caps pattern the new credential cap mirrors.

## Simplest Version Considered

The smallest version is the `OSError` clause in `fields.py` with two tests and the two negative controls. This plan adds the cheap minors the review's own round 2 names as the work list (F-m18 to F-m25, RT54), because the task asks for every cheap and safe minor, and the documentation the task requires (dev sign-in, nonce, David's answers). It does not rebuild majors 1 to 4 (research Alternative A).

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install dependencies in the fresh worktree: `uv sync --project services/api` then `npm ci` at the worktree root
  - Why: task ("The worktree is fresh: install what CLAUDE.md says"); research §Verification
  - Success: both exit 0
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Baseline the API tests before any edit and record the pass count in the changes log
  - Why: characterisation before behaviour changes (CLAUDE.md non-negotiable 2)
  - Success: suite green except the database tests if Postgres is not yet up (recorded)
  - Validation: `uv run --project services/api pytest services/api/tests -q`

### [ ] Phase 1: F-M5 timezone 422

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `services/api/tests/http/test_fields.py` with a parametrised test that `TypeAdapter(Timezone).validate_python(key)` raises `ValidationError` for `America`, `Etc`, `America/`, `../etc`, `a/b/c`, `Nope/Zone`, a NUL-containing key (built at test time), `zone.tab`, `posixrules`, a non-ASCII name; and accepts `UTC`, `Etc/UTC`, `Europe/Copenhagen`
  - Why: task (5); research §Alternative B (the hostile-key list settles whether `OSError` closes the class)
  - Success: run before Step 1.3, `America` and `Etc` fail with `PermissionError`/`IsADirectoryError` escaping (red recorded)
  - Validation: `uv run --project services/api pytest services/api/tests/http/test_fields.py -q`
- [ ] Step 1.2: Add `{"timezone": "America"}` and `{"timezone": "Etc"}` to the `test_patch_me_refuses` parametrisation in `services/api/tests/http/test_me_routes.py:46-56`, and in `services/api/tests/http/test_auth_routes.py` a test that a sign-up body (`MagicLinkVerify` through `/v1/auth/magic-link/verify`) with `timezone: "America"` answers 422 and writes no event
  - Why: task (5) "answer 422, not 500 ... with tests"; research §The five majors 5
  - Success: red (500) before Step 1.3, recorded
  - Validation: `uv run --project services/api pytest services/api/tests/http -q -k "patch_me_refuses or timezone"`
- [ ] Step 1.3: In `services/api/cotraining/http/fields.py:23` change the catch to `except (ZoneInfoNotFoundError, ValueError, OSError):`
  - Why: research §Selected Approach (F-M5)
  - Success: Steps 1.1 and 1.2 green. If any hostile key still escapes with another exception type, switch to the cached `frozenset(available_timezones())` fallback (research Alternative B) and record it in DECISIONS item 20
  - Validation: `uv run --project services/api pytest services/api/tests/http -q`
- [ ] Step 1.4: Negative control (task): revert only the `OSError` clause (edit the line back), run Steps 1.1-1.2 tests, record the red output (500 / escaping `PermissionError`), restore with the edit, re-run green. Do not use `git checkout --` here: the file is modified by Step 1.3 and not yet committed
  - Why: task "negative controls for ... the timezone 422"
  - Success: red then green recorded in the changes log
  - Validation: same command as Step 1.3

### [ ] Phase 2: Rate-limit key behind the proxy (major 2) and limiter order (F-m20 half)

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `test_two_forwarded_clients_have_separate_budgets` to `services/api/tests/http/test_auth_routes.py` after line 212, using `_link_requests`: client `192.0.2.1` sends `magic_link_requests_per_client + 1` requests (distinct synthetic addresses), then `192.0.2.2` sends one; assert links sent `== limit + 1` (A capped at the limit, B still served)
  - Why: task (2) "a test that two clients behind the proxy get separate budgets"; research §The five majors 2
  - Success: green on the current tree
  - Validation: `uv run --project services/api pytest services/api/tests/http/test_auth_routes.py -q -k "forwarded or untrusted or budgets"`
- [ ] Step 2.2: Negative control (task): set `client_key = "constant"` at `services/api/cotraining/http/auth.py:192`, run the Step 2.1 command, record that `test_two_forwarded_clients_have_separate_budgets` and `test_the_client_limit_keys_on_the_forwarded_caller_behind_a_trusted_hop` go red; restore with `git -C C:/dev/af-wt/wp1-identity-api-r2 checkout -- services/api/cotraining/http/auth.py` only if `auth.py` has no uncommitted edit yet (it gets Phase 4's edit later, so run this control before Phase 4), then re-run green
  - Why: task "negative controls for the rate-limit key"; RT49
  - Success: red then green recorded
  - Validation: same command as Step 2.1
- [ ] Step 2.3: In `services/api/cotraining/app/identity/commands.py:232`, replace the `or` chain with: return when `self._per_client.exhausted(client_key) or self._per_address.exhausted(address)`; otherwise call `self._per_client.allow(client_key)` and `self._per_address.allow(address)`. No `await` sits between check and record, so the event loop cannot interleave
  - Why: research §F-m20 and Alternative C (the cheap half: a refused request spends neither budget)
  - Success: a request refused for its address no longer spends the client budget
  - Validation: Step 2.4 test
- [ ] Step 2.4: Add a test in `services/api/tests/app/test_identity_commands.py`: exhaust one address's budget (`magic_link_requests_per_address` requests from client K1), then send `magic_link_requests_per_client` requests from client K2 for that exhausted address, then one request from K2 for a fresh address; assert the fresh address got its link. Record the red run against the old `or` chain (stash-free: run the test before Step 2.3)
  - Why: F-m20 half; RT49
  - Success: red before Step 2.3, green after
  - Validation: `uv run --project services/api pytest services/api/tests/app/test_identity_commands.py -q -k "refused_address"`

### [ ] Phase 3: Lazy container lock (F-m18) and refresh wiring (F-m22)

<!-- parallelizable: false -->

- [ ] Step 3.1: Add to `services/api/tests/test_composition.py` a test that two threads calling one `LazyContainer(build=slow_build)` at once (a `threading.Barrier` before the call, `slow_build` sleeps on a `threading.Event` and counts calls) get the same object and `build` ran once; record the red run first
  - Why: F-m18; research Alternative D
  - Success: red (two builds) before Step 3.2, green after
  - Validation: `uv run --project services/api pytest services/api/tests/test_composition.py -q`
- [ ] Step 3.2: In `services/api/cotraining/composition.py:83-96`, add `self._lock = threading.Lock()` and a double-checked build in `__call__` (check, take the lock, check again, build); a `ServiceUnavailable` from `build` still leaves `_container` `None` so it retries
  - Why: F-m18
  - Success: Step 3.1 green; `test_unconfigured_graph_is_unavailable` and `test_no_engine_is_created_while_the_signing_key_is_unset` still green
  - Validation: same as Step 3.1
- [ ] Step 3.3: Add to `services/api/tests/test_composition.py` a test that the container built by `build_container` (with the existing configured-graph monkeypatches, no socket) has a verifier whose `_refresh_jwks` is the bound `refresh` of the same `HttpsJwks` it fetches with; record a red run by temporarily deleting `refresh_jwks=jwks.refresh` at `composition.py:69`, then restore it by edit
  - Why: F-m22
  - Success: red without the argument, green with it
  - Validation: same as Step 3.1

### [ ] Phase 4: Credential field caps (F-m19)

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/cotraining/settings.py` after line 130 add `credential_field_max_chars: int = 8192  # W3 decision 20: ID token, opaque token and passphrase cap`; confirm no int literal `8192` exists under `services/api/cotraining/` (research: none today)
  - Why: F-m19; research Alternative E (a provider JWT is a few KB; 200 would refuse it)
  - Success: `tools/scan.py` passes
  - Validation: `uv run --project services/api python services/api/tools/scan.py` (or the scan step of `node scripts/check.mjs`)
- [ ] Step 4.2: In `services/api/tests/test_settings.py` add `"credential_field_max_chars": (int, 8192)` to `EXPECTED` and change line 96 to `== 67` with the comment `# 39 spec keys + 14 game keys + 13 identity keys + job_heartbeat_seconds`
  - Why: F-m19; task check of the count
  - Success: `test_exactly_the_expected_keys` green
  - Validation: `uv run --project services/api pytest services/api/tests/test_settings.py -q`
- [ ] Step 4.3: In `services/api/cotraining/http/auth.py` add `Credential = Annotated[str, Field(min_length=1, max_length=DEFAULTS.credential_field_max_chars)]` (or place it in `fields.py` beside `ShortText` if `DEFAULTS` is imported there; prefer `fields.py`) and use it for `ProviderSignIn.id_token`, `MagicLinkVerify.token`, `RefreshRequest.refresh_token`, `LogoutRequest.refresh_token`, `DevSignIn.passphrase`
  - Why: F-m19
  - Success: an over-cap value answers 422 before any command runs
  - Validation: Step 4.4
- [ ] Step 4.4: Add a parametrised test to `services/api/tests/http/test_auth_routes.py`: for each of the five routes, a body whose credential field is `"x" * (DEFAULTS.credential_field_max_chars + 1)` (built at test time, the variable not named with `token`) answers 422 and writes no event; record the red run before Step 4.3
  - Why: F-m19; RT49
  - Success: red before, green after
  - Validation: `uv run --project services/api pytest services/api/tests/http/test_auth_routes.py -q -k "cap"`
- [ ] Step 4.5: Regenerate the contract: `npm run generate -w @cotraining/contracts`; commit-ready `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` show `maxLength: 8192` on the five fields
  - Why: research §Conventions Observed (contract follows request models)
  - Success: `npm run check -w @cotraining/contracts` exits 0
  - Validation: `npm run check -w @cotraining/contracts`

### [ ] Phase 5: Logout device removal (F-m25), link building (RT54), dev lockout threshold (F-m21)

<!-- parallelizable: false -->

- [ ] Step 5.1: Add a test to `services/api/tests/app/test_identity_commands.py`: sign up, register a device, refresh twice with the same token (reuse revokes the family), then `logout(old_token, device.id)`; assert the device is gone from `list_devices` and the last event is `device_removed`. Add the same case to the event table in `services/api/tests/db/test_identity_events.py:221` as a row `("logout of a revoked family", _logout_revoked_with_device, "device_removed")`. Record the red runs
  - Why: F-m25; research §Conventions (one event per command, both tests)
  - Success: red before Step 5.2
  - Validation: `uv run --project services/api pytest services/api/tests/app/test_identity_commands.py -q -k logout`
- [ ] Step 5.2: In `services/api/cotraining/app/identity/commands.py:373-380` (`logout`): when `row is None`, raise `_NoChange`; when the family has no live token, then if `device_id` is not `None` and `await store.delete_device(row.user_id, device_id)` is true, return `None, _event("device_removed", row.user_id, device_id=str(device_id))`, otherwise raise `_NoChange`; the live-family path is unchanged. `delete_device` takes the owner from the token row, so no other user's device can be removed
  - Why: F-m25
  - Success: Step 5.1 green; `test_logout_revokes_the_family_and_removes_the_device` and `test_logout_is_204_and_idempotent` still green (a second logout without a device writes nothing)
  - Validation: `uv run --project services/api pytest services/api/tests/app services/api/tests/http -q`
- [ ] Step 5.3: Add a test to `services/api/tests/app/test_identity_commands.py` with a `World` whose link base URL is `cotraining://auth/magic-link?src=app` (synthetic) asserting the sent link has exactly one `?`, keeps `src=app` and carries `token=` as a query parameter that `urllib.parse.parse_qs` reads back; record the red run. If `World` cannot set the base URL, add the parameter to `tests/app/identity_support.py`'s `World` with the current default
  - Why: RT54 (cheap and safe)
  - Success: red before Step 5.4
  - Validation: `uv run --project services/api pytest services/api/tests/app/test_identity_commands.py -q -k link`
- [ ] Step 5.4: In `services/api/cotraining/app/identity/commands.py:258-260`, build the link with `urllib.parse` (split the base URL, append `("token", plain)` to its query with `urlencode`, re-join) in a small module-level helper `_with_token(base, plain)`
  - Why: RT54
  - Success: Step 5.3 green; the default-base magic-link tests unchanged
  - Validation: same as Step 5.3
- [ ] Step 5.5: In `services/api/tests/app/test_identity_commands.py:436-452` (`test_dev_sign_in_locks_after_repeated_failures`) add a first part: after `dev_signin_failures_per_window - 1` failures on a fresh `World`, the right phrase still signs in. Record the red run by temporarily wiring the limit as `dev_signin_failures_per_window - 1` where the command reads it (`commands.py:310-314`), then restore by edit
  - Why: F-m21
  - Success: red with the smaller wired limit, green with the real one
  - Validation: `uv run --project services/api pytest services/api/tests/app/test_identity_commands.py -q -k dev_sign_in`

### [ ] Phase 6: HttpsJwks tests (F-m23)

<!-- parallelizable: true -->

- [ ] Step 6.1: Add tests to `services/api/tests/auth/test_providers.py` that monkeypatch `jwt.PyJWKClient` in `cotraining.adapters.auth.providers` with a recording fake: calling `HttpsJwks()("apple")` twice builds one client with `JWKS_URLS["apple"]` and calls `get_jwk_set()` without `refresh`; `refresh("apple")` calls `get_jwk_set(refresh=True)`; `"google"` gets its own client. No network
  - Why: F-m23
  - Success: green; red recorded by temporarily dropping `refresh=True` in `providers.py:70`, restored by edit
  - Validation: `uv run --project services/api pytest services/api/tests/auth/test_providers.py -q`

### [ ] Phase 7: Documentation

<!-- parallelizable: true -->

- [ ] Step 7.1: In `services/api/AGENTS.md` after the variable table (line 69) add a "Dev sign-in (D8)" paragraph: off by default; every guard (`COTRAINING_DEV_SIGNIN=on`, passphrase of at least `dev_signin_passphrase_min_chars`, allow-list all `@example.test`, `COTRAINING_ENVIRONMENT=local` or `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`), 404 otherwise, 401 to everything after `dev_signin_failures_per_window` failures per window, never an admin claim, the tester signs in as a synthetic account; enabling it hosted is David's act only; the mobile app has no dev sign-in screen yet. Add a "Nonce contract" paragraph (F-m24): the app generates a raw nonce, sends its SHA-256 hex to Apple and the raw value to `POST /v1/auth/apple` and `/google` (Google gets the raw value), citing `providers.py:88-93`. Add `credential_field_max_chars` to the field-cap convention
  - Why: task (dev sign-in in AGENTS.md); F-m24
  - Success: paragraphs present, no value of any secret
  - Validation: `node scripts/secret-scan.mjs` (part of `check.mjs`)
- [ ] Step 7.2: In `docs/DEPLOY.md` add a section `## The identity API's variables and the dev sign-in` before `## Before you deploy, know that`: the hosted identity variables (`COTRAINING_JWT_SIGNING_KEY` from Key Vault, `COTRAINING_ENVIRONMENT`, `COTRAINING_FORWARDED_ALLOW_IPS` set to the ingress hop's addresses), and David's TestFlight enabling steps: create the passphrase secret in Key Vault himself, add its name to `keyVaultSecretNames`, set `COTRAINING_DEV_SIGNIN=on`, `COTRAINING_DEV_SIGNIN_EMAILS` (synthetic `@example.test`), `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`, redeploy; turn it off by unsetting `COTRAINING_DEV_SIGNIN`. State that `infra/main.bicep` sets none of these today (Container Apps configuration is a hand step) and that no agent performs it
  - Why: task (dev sign-in in DEPLOY.md); research §Codebase: dev sign-in
  - Success: section present, no secret value, no edit to `infra/`
  - Validation: `node scripts/secret-scan.mjs`
- [ ] Step 7.3: In `docs/DECISIONS.md`, slice `wp1-identity-api` section only: update item 19 to record David's answers (F-m15 keep `display_name`; F-m16 keep the verify-only previous key; F-m14 strict reuse revocation stays) so they stop being options; add item 20 "Round 2 (wp1-identity-api-r2, 2026-12-22)" listing the fixes (F-M5 `OSError` catch, F-m18 lock, F-m19 `credential_field_max_chars` 8192 and the count 67, F-m20 half, F-m21, F-m22, F-m23, F-m24 nonce contract, F-m25 `device_removed` on logout of a revoked family, RT54) and that majors 1 to 4 were verified, not rebuilt, with 0002 unchanged in this round (editing it in place stays allowed: not applied anywhere, item 11); add item 21 "Left, with the reason": F-m20 remainder (proof of ownership or CAPTCHA, a new control, David's), F-m10 (real sender's slice), F-m13 (a trace for the previous push-token owner, later slice), RT10/RT58 (grants without a reader, kept for WP7/WP9), RT13/RT42 (pruning job), RT43 (per-user device cap), RT57 (consistent with the synthetic allow-list), the shared rate-limit store (item 8)
  - Why: task ("record each one you leave with its reason"; "say so in DECISIONS"); research §Open Decisions
  - Success: items present; W3 sections of other slices untouched
  - Validation: `git -C C:/dev/af-wt/wp1-identity-api-r2 diff -- docs/DECISIONS.md` shows only this section changed

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Check that no sibling worktree's compose project holds ports 4710-4714 (`docker ps --format "{{.Names}} {{.Ports}}"`); if one does, wait rather than stop it
  - Why: research §Verification (fixed compose ports)
  - Success: ports free
  - Validation: `docker ps`
- [ ] Step 8.2: Stage only this slice's files (`git -C C:/dev/af-wt/wp1-identity-api-r2 add` the paths under Files this plan touches, plus `.rpi-tracking/`) and run project-wide validation
  - Commands: `node scripts/check.mjs --full` (from the worktree root)
  - Success: exit 0; the database tests ran (not skipped), including the 0002 `ct_readonly` 42501 test (major 1) and the near-expiry case (major 4)
- [ ] Step 8.3: Fix minor issues inline (ruff, format, mypy, obvious type errors) and re-run Step 8.2
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `America`, `Etc` and the hostile keys answer 422 at the field, `PATCH /v1/me` and the magic-link verify body — Command: `uv run --project services/api pytest services/api/tests/http -q` — Traces to: task (5)
- Two forwarded clients get separate budgets — Command: `uv run --project services/api pytest services/api/tests/http/test_auth_routes.py -q -k budgets` — Traces to: task (2)
- `LazyContainer` builds once under two threads; `refresh_jwks` is wired — Command: `uv run --project services/api pytest services/api/tests/test_composition.py -q` — Traces to: F-m18, F-m22
- Settings has 67 keys including `credential_field_max_chars` — Command: `uv run --project services/api pytest services/api/tests/test_settings.py -q` — Traces to: F-m19, task
- Contract is current — Command: `npm run check -w @cotraining/contracts` — Traces to: research §Conventions
- Logout of a revoked family removes the device with one `device_removed` event, on fakes and on the database — Command: `node scripts/check.mjs --full` — Traces to: F-m25
- Whole slice green with its files staged — Command: `node scripts/check.mjs --full` exits 0 — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The two task-named negative controls (rate-limit key, timezone 422) and the RT49 red runs are recorded in the changes log with their red output — How to verify: read the changes log's control section — Traces to: task, RT49
- `services/api/AGENTS.md` and `docs/DEPLOY.md` say how David enables the dev sign-in for TestFlight and hold no secret value — How to verify: read both sections — Traces to: task
- `docs/DECISIONS.md` changes only this slice's section and records every left finding with its reason — How to verify: read the diff — Traces to: task

## Testing

Characterisation first: Step 0.2 baselines the suite. Every behaviour change has a test written before the fix, run red, then green (RT49): timezone (Phase 1), limiter order (2.4), lock (3.1), refresh wiring (3.3), caps (4.4), logout device (5.1), link query (5.3), lockout threshold (5.5), `HttpsJwks` refresh flag (6.1). The two task-named negative controls break the production line, not the test: the client key becomes a constant (Step 2.2), the `OSError` clause is removed (Step 1.4). Suites: `services/api/tests` through `uv run pytest`, then `node scripts/check.mjs --full` (lint, types, scans, contract staleness, database tests with `COTRAINING_REQUIRE_DB=1`, smoke). No test calls a network, a provider or a real mailer.

Why it was not caught: N/A - change; round 1's validator tests used only unknown names (`Mars/Olympus`), never a key that names a tzdata directory

## Falsifiable Verification

- `PATCH /v1/me` with `{"timezone": "America"}` answers 422. Fails when: the response is 500 or 200, or the test run shows `PermissionError` / `IsADirectoryError` in a traceback
- Two clients behind a trusted hop have separate magic-link budgets. Fails when: with the client key forced to a constant the budget tests stay green (the control proves nothing), or with the real key the second client's link is not sent
- `LazyContainer` builds once under concurrent first calls. Fails when: the two-thread test counts two `build` calls
- A request refused for its address spends no client budget. Fails when: the fresh-address request in Step 2.4 gets no link
- Over-cap credential fields answer 422 and write nothing. Fails when: any of the five routes answers other than 422 or an event is appended
- Logout of a revoked family removes the named device of the token's own user. Fails when: the device is still listed, the event is not `device_removed`, or a second logout without a device writes an event
- A base URL with a query yields a well-formed link. Fails when: the link has two `?` or `parse_qs` cannot read `token`
- The settings inventory is 67 keys. Fails when: `test_exactly_the_expected_keys` reports another count
- The slice is green end to end. Fails when: `node scripts/check.mjs --full` exits non-zero or skips the database tests

## Bug Class and Guard

N/A - change: a rework round of a reviewed slice; each finding gets its own test and negative control rather than a new mechanical guard

## Risks

- A hostile timezone key escapes with an exception type other than `OSError`/`ValueError` — Mitigation: Step 1.1's list; fallback to the cached `available_timezones()` set (Step 1.3)
- The cap 8192 is too small for a real provider ID token — Mitigation: Apple and Google ID tokens are about 1 to 2 KB; 8192 gives four times the margin; the value is a setting David can change (Open Decision 3)
- Compose ports collide with a sibling worktree's project (`wp7-trigger-copy`, `wp8-shared-components`, `wp9-policy-drafts`) — Mitigation: Step 8.1 checks first and waits
- A negative control left in place — Mitigation: each control restores by edit and re-runs green before the next phase; Step 2.2 runs before any other `auth.py` edit so `git checkout --` is safe there (memory: verify the verification step)
- The changed logout writes `device_removed` where a reader might expect `user_signed_out` — Mitigation: the existing event type and payload of `remove_device` are reused; DECISIONS item 20 records it
- Seal `integration-edit` if main changes these files before landing — Mitigation: edits stay local to the cited functions; nothing in `domain/` or `apps/`

## Open Decisions (resolve before implementing)

- Majors 1 to 4 already hold while the task lists them as open — Recommended: verify and add the separate-budget test and negative controls, do not rebuild (taken; research Alternative A). Impact if deferred: none; rebuilding would duplicate reviewed code
- F-m20 remainder (a third party can still spend a person's address quota) — Recommended: fix only the counting order now, record the rest in DECISIONS item 21 for David (taken). Impact if deferred: a targeted denial of magic-link sign-in for one address, bounded to the window
- The credential cap value — Recommended: `credential_field_max_chars = 8192` (taken), one key for all five fields. Impact if deferred: none; David can change the default
- Logout of a revoked family's event type — Recommended: `device_removed` (existing type, existing payload), only when a device was actually removed (taken). Impact if deferred: none
- Dev sign-in on TestFlight needs a mobile screen and David's hosted configuration act — Recommended: document the API side and David's steps only (taken); the mobile screen is a later slice. Impact if deferred: TestFlight testers cannot use dev sign-in until both exist

## Out of Scope

- `services/api/cotraining/domain/`, `services/api/tests/domain/`, `apps/` — Reason: task file ownership
- Editing `alembic/versions/0002_identity.py` — Reason: major 1 already holds (research §The five majors 1); editing stays allowed but is not needed
- Proof of address ownership or CAPTCHA for magic-link requests — Reason: a new control, not cheap (F-m20 remainder; David's)
- A shared rate-limit store, pruning jobs, a per-user device cap, the real email sender — Reason: later slices (RT13, RT42, RT43, F-m10, decision 8)
- Setting any variable or secret in the hosted environment, any `infra/` change, any deploy — Reason: D6 bounds and A10; David's act
- The platform's test-lens globs (RT50) and `scripts/already-shipped.mjs`'s prunable-worktree failure — Reason: platform repository, which this task must not edit
