<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: implement:wp1-identity-api-r2 -->
# Changes: wp1-identity-api-r2 (CoTraining W3, round 2 of the identity API)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp1-identity-api-r2-plan.md`
**Implementation date:** 2026-12-22
**Cadence:** run-to-handoff (unattended, `/wf-wave`; STAGE-INPUT autonomy `pause` reads as the gate after this stage, not as pause-per-phase)

Repo: external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-identity-api-r2`, branch `run/wp1-identity-api-r2`, base 5e3d779. Commands come from the repo's `CLAUDE.md`. Skill text read in the platform: `rpi-implement` v1.0.4 fc18a1a671ed and `rpi-conventions` v1.1.11 e98bc35f780e, both equal to `SKILLS.lock.json`. No Agent tool: every step ran in this context. Nothing was committed; the slice's files are staged.

## Summary

Round 2 closes the round-1 review's open work for the identity API. The one open major, F-M5, is fixed: a timezone key naming a tzdata directory (`America`, `Etc`) raised `PermissionError` out of `ZoneInfo` and answered 500. The validator now also catches `OSError`, with tests at the field, on `PATCH /v1/me` and on a sign-up body. The task's majors 1 to 4 were already fixed in round 1 (research §The five majors). Round 2 verified them, added the requested test that two clients behind a trusted proxy get separate budgets, and recorded the two negative controls the task asks for (rate-limit key, timezone 422). The cheap minors F-m18 to F-m25 and RT54 are fixed, each with a test that ran red first: lazy-container lock, credential caps (a new settings key, so the count is now 67), limiter order, dev lockout threshold, `refresh_jwks` wiring, `HttpsJwks` tests, the nonce contract doc, and device removal on logout of a revoked family. The dev sign-in guard and David's steps for enabling it for TestFlight testing are written in `services/api/AGENTS.md` and `docs/DEPLOY.md`, with no secret value. `docs/DECISIONS.md` records David's answers to item 19, the round-2 fixes (item 20) and every finding left open with its reason (item 21). `node scripts/check.mjs --full` exits 0 with the slice staged: 1277 pytest passed, 0 skipped, so the database tests ran.

**Rework round (after `.rpi-tracking/reviews/2026-12-22/wp1-identity-api-r2-review.md`).** F-M1: the timezone validator accepted `posixrules` on Linux (the CI runner and the API image), where the host's zoneinfo holds it, so the new test would have gone red in CI. A key must now also be in the pinned `tzdata` package's zone list, which refuses `posixrules`, `localtime`, `posix/...` and `right/...` on every host and keeps the package's legacy names. F-m1: logout of a revoked family removes the named device only while the presented token is unexpired. F-m2: the link replaces a `token` already in the base URL. RT9 (offered in the review's follow-up): `HttpsJwks` fills its client cache under a lock. F-m3 is kept as it is, with the reason in DECISIONS item 21. Each fix has a test that ran red first; the Linux red and green for F-M1 ran in the `cotraining:dev` image. `node scripts/check.mjs --full` exits 0 again: 1284 pytest passed, 0 skipped.

## Changes

### Added

- `services/api/tests/http/test_fields.py`: the timezone validator refuses directory keys, path tricks, NUL, non-ASCII, `zone.tab`, `posixrules`, empty and padded keys with a `ValidationError`, and accepts `UTC`, `Etc/UTC`, `Europe/Copenhagen` and `America/New_York` (F-M5)

### Modified

- `services/api/cotraining/http/fields.py`: `_iana_timezone` also catches `OSError` (F-M5); new `Credential` type capped at `credential_field_max_chars` (F-m19)
- `services/api/cotraining/http/auth.py`: `id_token`, the magic-link `token`, both `refresh_token`s and `passphrase` use `Credential` (F-m19)
- `services/api/cotraining/settings.py`: new key `credential_field_max_chars = 8192` (W3 decision 20)
- `services/api/cotraining/composition.py`: `LazyContainer` builds under a `threading.Lock`, double-checked; a failed build still retries (F-m18)
- `services/api/cotraining/app/identity/commands.py`: `request_magic_link` checks both budgets with `exhausted` before spending either with `allow` (F-m20, the cheap half); the link is built by `_with_token` with `urllib.parse` (RT54); `logout` with a token whose family is already revoked still removes the named device of the token's own user and writes `device_removed` (F-m25)
- `services/api/tests/http/test_me_routes.py`: `America` and `Etc` added to `test_patch_me_refuses`
- `services/api/tests/http/test_auth_routes.py`: a directory timezone in a magic-link sign-up body is 422 with no event; two forwarded clients have separate budgets (task major 2); every over-cap credential field is 422 with no event on all six credential routes; a credential at the cap reaches the command (401)
- `services/api/tests/app/identity_support.py`: `World.link_base` (default `LINK_BASE`), so a test can use a base URL with a query
- `services/api/tests/app/test_identity_commands.py`: a request refused for its address spends no client budget; logout of a revoked family removes the named device (and a second logout writes nothing); it cannot remove another user's device; a base URL with a query gives a well-formed link that verifies; dev sign-in still works one failure below the limit (F-m21)
- `services/api/tests/db/test_identity_events.py`: event-table row "logout of a revoked family" → exactly one `device_removed` on the database as `ct_api`
- `services/api/tests/test_composition.py`: two threads' first calls build the graph once; a failed build is retried; the production verifier's `refresh_jwks` is the `refresh` of the same `HttpsJwks` it fetches with (F-m22)
- `services/api/tests/auth/test_providers.py`: `HttpsJwks` with `jwt.PyJWKClient` replaced by a recording fake: one client per provider, cached; `refresh` re-fetches with `refresh=True` through the cached client (F-m23)
- `services/api/tests/test_settings.py`: `credential_field_max_chars` in `EXPECTED`; count 67 (39 spec + 14 game + 13 identity + `job_heartbeat_seconds`)
- `packages/contracts/openapi.json`: regenerated; `maxLength: 8192` on the five credential fields. `src/schema.d.ts` is unchanged by the generator (TypeScript carries no length)
- `services/api/AGENTS.md`: dev sign-in guard; David's TestFlight enabling, referring to `docs/DEPLOY.md`; nonce contract (F-m24); request caps
- `docs/DEPLOY.md`: new section "The identity API's variables and the dev sign-in": the hosted identity variables and David's steps to enable and disable the dev sign-in, with no value
- `docs/DECISIONS.md`: slice `wp1-identity-api` section only: item 19 records David's answers (F-m14, F-m15, F-m16 are no longer options); new items 20 (round 2) and 21 (left, with the reason)

- Rework 2: `services/api/cotraining/http/fields.py` (`_iana_zones`, the pinned tzdata list, F-M1), `services/api/tests/http/test_fields.py` (four host-only keys refused, `US/Eastern` accepted), `services/api/cotraining/app/identity/commands.py` (`logout` expiry bound, F-m1; `_with_token` replaces `token`, F-m2), `services/api/cotraining/adapters/auth/providers.py` (`HttpsJwks` lock, RT9), `services/api/tests/app/test_identity_commands.py` (two tests), `services/api/tests/auth/test_providers.py` (concurrent first fetch test), `services/api/AGENTS.md` (the timezone rule), `docs/DECISIONS.md` (items 20 and 21)

### Removed

- none

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api`: pass (44 packages checked)
- `npm ci`: pass
- `uv run --directory services/api pytest`: **1137 passed, 100 skipped** (baseline before any edit; the database tests skipped because compose Postgres was down)

### Phase 1: F-M5 timezone 422

- Red before the fix: `uv run pytest tests/http -k "fields or patch_me_refuses or directory_timezone or zone"`: **6 failed, 23 passed**, each `PermissionError: [Errno 13] Permission denied: '...\tzdata\zoneinfo\America'` (and `...\Etc`) escaping: field `[America]`, `[Etc]`; `test_patch_me_refuses[body1]`, `[body2]`; `test_a_directory_timezone_in_a_sign_up_body_is_422[America]`, `[Etc]`
- After the fix: `uv run pytest tests/http`: 53 passed. Every other hostile key (`America/`, `../etc`, `a/b/c`, `Nope/Zone`, NUL, `zone.tab`, `posixrules`, non-ASCII, empty, padded) was already a validation error, so `OSError` closes the observed class and the `available_timezones()` fallback was not needed
- **Negative control (task), timezone 422:** removed `OSError` from the `except` clause by edit (`grep` showed `except (ZoneInfoNotFoundError, ValueError):`), ran `uv run pytest tests/http`: **6 failed, 47 passed** (the same six, `PermissionError`); restored by edit (`grep` shows `OSError` back), re-ran: 53 passed

### Phase 2: Rate-limit key and limiter order

- `uv run pytest tests/http/test_auth_routes.py -k "forwarded or untrusted or budgets"`: 4 passed (new `test_two_forwarded_clients_have_separate_budgets` green on the round-1 code)
- **Negative control (task), rate-limit key:** set `client_key = "constant"` in `cotraining/http/auth.py` (`git diff --stat`: 1 line), ran the same command: **2 failed, 2 passed**: `test_the_client_limit_keys_on_the_forwarded_caller_behind_a_trusted_hop` and `test_two_forwarded_clients_have_separate_budgets` red. Restored with `git checkout -- services/api/cotraining/http/auth.py` (the file had no other edit yet; `git status --short` empty), re-ran: 4 passed
- Limiter order (F-m20 half), red before the fix: `uv run pytest tests/app/test_identity_commands.py`: `test_a_request_refused_for_its_address_spends_no_client_budget` **FAILED** (with the link-query and logout tests, below: 3 failed, 27 passed). Green after the fix

### Phase 3: Lazy container lock and refresh wiring

- Red before the lock: `uv run pytest tests/test_composition.py`: **1 failed, 7 passed**, `test_concurrent_first_calls_build_the_graph_once` (`assert calls == [1]` failed: two builds)
- After the lock: 8 passed (`test_unconfigured_graph_is_unavailable`, `test_no_engine_is_created_while_the_signing_key_is_unset` still green)
- F-m22 red: removed `refresh_jwks=jwks.refresh` by edit (`grep -c` 0), ran: **1 failed, 7 passed** (`test_the_verifier_refreshes_through_the_same_key_set_client`); restored by edit (`grep -c` 1), re-ran: 8 passed

### Phase 4: Credential caps

- Red before the cap: `uv run pytest tests/http/test_auth_routes.py tests/test_settings.py`: **9 failed, 91 passed**: the six `test_an_over_cap_credential_field_is_422[...]`, `test_a_credential_at_the_cap_reaches_the_command` (the type did not exist), `test_exactly_the_expected_keys`, `test_each_key_has_its_type_and_default[credential_field_max_chars]`
- After: `uv run pytest`: 1174 passed, 101 skipped (database down). `ruff check`, `ruff format`, `mypy`: pass. `python -m tools.scan`: clean (no literal 8192 under `cotraining/`)
- `npm run generate -w @cotraining/contracts`: wrote `openapi.json` (5 × `"maxLength": 8192`); `npm run check -w @cotraining/contracts`: "committed client is current and type-checks"

### Phase 5: Logout device, link building, dev lockout threshold

- Red before the fixes (fakes): `test_logout_of_a_revoked_family_still_removes_the_named_device` and `test_a_link_base_with_a_query_gives_a_well_formed_link` **FAILED** (with the limiter-order test: 3 failed, 27 passed). `test_logout_of_a_revoked_family_cannot_remove_another_users_device` was green before and after; it guards the fix's scope, not the defect
- After: `uv run pytest tests/app tests/http`: 98 passed
- Red on the database (F-m25): with compose Postgres up, removed the two-line device branch from `logout` by edit and ran `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_identity_events.py -k revoked`: **1 failed** (`test_each_command_writes_exactly_one_event[logout of a revoked family]`). Restored the fixed file from a scratch copy taken just before; `git diff --quiet` against the staged version confirmed it; the whole file: 16 passed. Postgres was then taken down with `docker compose -f infra/compose.yaml down -v`
- F-m21 red: wired the dev limiter with `settings.dev_signin_failures_per_window - 1` (line 112, checked by `sed -n`), ran `-k dev_sign_in`: **1 failed, 3 passed** (`test_dev_sign_in_still_works_one_failure_below_the_limit`); restored by edit, re-ran: 4 passed

### Phase 6: HttpsJwks tests

- `uv run pytest tests/auth/test_providers.py`: 26 passed
- Red: dropped `refresh=True` in `HttpsJwks.refresh` by edit, ran: **1 failed, 25 passed** (`test_the_production_refresh_refetches_through_the_cached_client`); restored with `git checkout -- services/api/cotraining/adapters/auth/providers.py` (a file this slice does not change; `git status --short` empty), re-ran: 26 passed. Repeated after the patch site moved from `providers.jwt` to `jwt` (the mypy fix below): the same red, then green

### Phase 7: Documentation

- `node scripts/secret-scan.mjs` ran inside `check.mjs --full`: ok. `docs/DECISIONS.md` diff: only the slice `wp1-identity-api` section changes (item 19's last sentence; items 20 and 21 added)

### Phase 8: Project-wide validation

- `docker ps`: nothing held ports 4710-4714 before either compose run
- Staged: every path under Changes, plus `.rpi-tracking/research/2026-12-22/` and `.rpi-tracking/plans/2026-12-22/` (and this log)
- `node scripts/check.mjs --full`, first run: **exit 1**, mypy only: `tests/auth/test_providers.py:231: Module "cotraining.adapters.auth.providers" does not explicitly export attribute "jwt"`. Fixed inline (Step 8.3): the test patches `jwt.PyJWKClient` on the `jwt` module, which `providers` reads at call time
- `node scripts/check.mjs --full`, second run: **exit 0**, `check: all 20 steps ok (--full)`: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, **pytest 1277 passed** (0 skipped: the database tests ran under `COTRAINING_REQUIRE_DB=1`, including the 0002 `ct_readonly` 42501 test for major 1 and the near-expiry case for major 4), scan, contracts, mobile lint, mobile typecheck, mobile test (206 passed), web lint, web typecheck, web test, web build, compose smoke (`GET /health -> 200`)

### Rework 2: review findings

- Red first, F-M1, Linux: `docker run --rm -v <worktree>/services/api:/w:ro ... --entrypoint python cotraining:dev <scratch>/tzcheck.py posixrules localtime posix/Europe/Copenhagen right/UTC ...` (a script outside the repo that runs `TypeAdapter(Timezone)` over its arguments): before the fix `ACCEPTED` for all four host-only keys; `America`, `Etc`, `zone.tab` `REFUSED`. On Windows those keys were already refused, which is how round 2 missed it
- Green, F-M1: the same command after the fix: the four keys `REFUSED`; `UTC`, `Etc/UTC`, `Europe/Copenhagen`, `America/New_York`, `US/Eastern` `ACCEPTED`. `uv run pytest -q tests/http/test_fields.py` passes on Windows
- Red first, F-m1 and F-m2: `uv run pytest -q tests/app/test_identity_commands.py -k "expired_token_of_a_revoked or exactly_one_token"`: 2 failed (`assert 2 == 1` tokens; the expired token removed the device). After the fix the file passes
- Red first, RT9: `uv run pytest -q tests/auth/test_providers.py -k concurrent`: 1 failed (two clients built). After the lock the file passes
- `ruff check`, `ruff format --check`, `mypy`: pass
- `docker ps`: nothing on ports 4710-4714
- `node scripts/check.mjs --full` with the slice staged: **exit 0**, `check: all 20 steps ok (--full)`, pytest **1284 passed** (0 skipped: the database tests ran), mobile 206 passed, compose smoke `GET /health -> 200`

### The merged files (task check)

- `docs/DECISIONS.md`: reads correctly. Both sides of the rebase are kept in wave order (W3 `dom-week-close-streak-verdict`, `dom-game-projections`, `wp0-web-static`, `wp1-identity-api`, then "David's decisions"), with no conflict markers
- `services/api/tests/test_settings.py`: the count of 66 was right for the rebased tree (39 + 14 + 12 + 1). This round adds one identity key, so it is now 67 with the comment updated

### Manual verification (pending human)

- The two task-named negative controls and the RT49 red runs are recorded above with their red output. How to verify: read Phases 1 to 6 of this section. Status: **pending human verification**
- `services/api/AGENTS.md` and `docs/DEPLOY.md` say how David enables the dev sign-in for TestFlight testing and hold no secret value. How to verify: read "Dev sign-in (D8, W3 decision 9): the guard" and the paragraph after it in `services/api/AGENTS.md`, and "The identity API's variables and the dev sign-in" in `docs/DEPLOY.md`. Status: **pending human verification**
- `docs/DECISIONS.md` changes only this slice's section and records every left finding with its reason. How to verify: `git -C C:/dev/af-wt/wp1-identity-api-r2 diff --cached -- docs/DECISIONS.md`. Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-22/wp1-identity-api-r2-review.md` (F-M1, F-m1 to F-m3, and RT9 from its follow-up) and `.rpi-tracking/findings/2026-12-22/wp1-identity-api-r2.jsonl`.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT6) | `services/api/cotraining/http/fields.py`, `services/api/tests/http/test_fields.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` | Explicit refusal chosen: a key must be in the pinned `tzdata` package's zone list (read once with `importlib.resources`, cached) and load in `ZoneInfo`. Refuses `posixrules`, `localtime`, `posix/`, `right/` on every host; `US/Eastern` accepted on every host. The test does not depend on the host. Recorded in DECISIONS item 20 |
| F-m1 (RT2) | `services/api/cotraining/app/identity/commands.py`, `services/api/tests/app/test_identity_commands.py`, `docs/DECISIONS.md` | The revoked-family branch of `logout` requires `now < row.expires_at` (which is capped by the family's age); test: an expired token of a revoked family removes nothing and writes nothing |
| F-m2 (RT8) | `services/api/cotraining/app/identity/commands.py`, `services/api/tests/app/test_identity_commands.py`, `docs/DECISIONS.md` | `_with_token` drops any `token` pair before appending; test: a base with `token=configured` gives a link with one token, which verifies |
| F-m3 (RT15) | `docs/DECISIONS.md` | Kept: the shared 8192 cap; reason in item 21 |
| RT9 (follow-up) | `services/api/cotraining/adapters/auth/providers.py`, `services/api/tests/auth/test_providers.py`, `docs/DECISIONS.md` | Double-checked `threading.Lock` around the client cache; test mirrors the `LazyContainer` concurrency test (same 50 ms timing caveat as RT4/RT7) |
| RT4, RT7 (NOTE) | none | The 50 ms sleep stays; the test cannot fail spuriously with the lock |

No path dirty at this round's start was reverted or deleted; the untracked review and findings logs are the reviewer's and stay as they are.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci` |
| Step 0.2 | `[x]` | baseline 1137 passed, 100 skipped |
| Step 1.1 | `[x]` | `tests/http/test_fields.py` (red recorded) |
| Step 1.2 | `[x]` | `test_me_routes.py`, `test_auth_routes.py` (red recorded) |
| Step 1.3 | `[x]` | `fields.py` catches `OSError` |
| Step 1.4 | `[x]` | timezone negative control recorded |
| Step 2.1 | `[x]` | `test_two_forwarded_clients_have_separate_budgets` |
| Step 2.2 | `[x]` | rate-limit key negative control recorded, before any `auth.py` edit |
| Step 2.3 | `[x]` | `commands.py` `request_magic_link`: check, then record |
| Step 2.4 | `[x]` | `test_a_request_refused_for_its_address_spends_no_client_budget` (red recorded) |
| Step 3.1 | `[x]` | two-thread test (red recorded) |
| Step 3.2 | `[x]` | `composition.py` lock |
| Step 3.3 | `[x]` | wiring test, red by removing the argument, restored |
| Step 4.1 | `[x]` | `settings.py` `credential_field_max_chars` |
| Step 4.2 | `[x]` | `test_settings.py` count 67 |
| Step 4.3 | `[x]` | `Credential` in `fields.py`, used in `auth.py` |
| Step 4.4 | `[x]` | cap tests on six routes (Apple and Google both use `id_token`; red recorded) |
| Step 4.5 | `[x]` | contract regenerated, check passes |
| Step 5.1 | `[x]` | fakes and database tests (both reds recorded) |
| Step 5.2 | `[x]` | `logout` removes the device of a revoked family |
| Step 5.3 | `[x]` | link-with-query test; `World.link_base` added |
| Step 5.4 | `[x]` | `_with_token` helper |
| Step 5.5 | `[x]` | separate test `test_dev_sign_in_still_works_one_failure_below_the_limit` (see Deviating) |
| Step 6.1 | `[x]` | `HttpsJwks` tests, red recorded |
| Step 7.1 | `[x]` | `services/api/AGENTS.md` |
| Step 7.2 | `[x]` | `docs/DEPLOY.md` |
| Step 7.3 | `[x]` | `docs/DECISIONS.md` items 19 to 21 |
| Step 8.1 | `[x]` | ports free |
| Step 8.2 | `[x]` | `check.mjs --full` exit 0 on the second run |
| Step 8.3 | `[x]` | mypy fix in `test_providers.py` |
| Step 8.4 | `[x]` | nothing beyond minor |
| Step 6.1b (added) | `[x]` | F-m23 control re-run after the patch-site change |
| Rework 2: F-M1 (added) | `[x]` | `fields.py`, `test_fields.py` (Linux red and green in `cotraining:dev`) |
| Rework 2: F-m1 (added) | `[x]` | `commands.py` `logout`, test red first |
| Rework 2: F-m2 (added) | `[x]` | `commands.py` `_with_token`, test red first |
| Rework 2: F-m3 (added) | `[x]` | kept, DECISIONS item 21 |
| Rework 2: RT9 (added) | `[x]` | `providers.py` lock, test red first |
| Rework 2: full check (added) | `[x]` | `check.mjs --full` exit 0, 1284 passed |

## Additional or Deviating Changes

- Step 5.5 adds a separate test instead of a first part inside `test_dev_sign_in_locks_after_repeated_failures`.
  - Reason: a fresh `World` per case keeps the existing lockout test unchanged and still catches a smaller wired limit (red recorded).
  - Trace: Step 5.5
- Step 4.4 covers six routes, not five: Apple and Google share `ProviderSignIn.id_token`, and both routes are tested.
  - Reason: the plan's list was of fields; the test is per route.
  - Trace: Step 4.4
- Added `test_a_failed_build_is_retried` and `test_logout_of_a_revoked_family_cannot_remove_another_users_device`.
  - Reason: they pin the plan's stated constraints (a failed build retries; `delete_device` takes the owner from the token row). Both were green before the fix and guard the fix's scope.
  - Trace: Steps 3.2 and 5.2
- `tests/auth/test_providers.py` patches `jwt.PyJWKClient` on the `jwt` module, not through `providers.jwt`.
  - Reason: mypy strict refuses `providers.jwt` (not explicitly exported). It is the same object, which `HttpsJwks._client` reads at call time; the red run was repeated after the change.
  - Trace: Step 6.1 and Step 8.3
- The F-m25 restore on the database red run used a scratch copy of the fixed file, not an edit.
  - Reason: the removed lines were multi-line. `git diff --quiet` against the staged version confirmed the restore was byte-identical.
  - Trace: Step 5.1
- No `delivery/<slug>/STATUS.json` was written.
  - Reason: the task forbids edits to the platform repository, and the external worktree has no `delivery/` directory.
  - Trace: out-of-band (agent procedure step 6)

- Rework 2 fixes RT9, a NOTE from round 1's code (`providers.py`), beside the review's work list.
  - Reason: the review's Follow-Up asks for it "alongside F-m1 if cheap"; it is four lines in this slice's file ownership, with a test.
  - Trace: Rework 2
- The F-M1 Linux red and green ran a scratch script in the `cotraining:dev` image (worktree mounted read-only), not pytest, because the image has no pytest and installing one would fetch from the network.
  - Reason: Windows resolves keys only from the `tzdata` package, so the host-only keys cannot fail there.
  - Trace: Rework 2, F-M1

## Blockers

None.

## Release Summary

- 18 files in the slice: 1 added, 17 modified (8 under `services/api/tests`, 5 under `services/api/cotraining`, the contract, `services/api/AGENTS.md`, `docs/DEPLOY.md`, `docs/DECISIONS.md`), plus the tracking artefacts. Nothing under `cotraining/domain/`, `tests/domain/`, `apps/` or `infra/` changed, and revision `0002_identity.py` is unchanged
- No database schema or migration change. The API contract changes only by adding `maxLength: 8192` to five credential request fields. Any real provider ID token, opaque token or passphrase is far shorter, so a well-behaved client sees no difference
- Behaviour changes a reader of the event log should know about: logout with a token of an already revoked family now writes `device_removed` when it removes the named device (W3 decision 20). A magic-link request refused for its address no longer spends the client's budget
- Operator notes: the hosted identity variables and the dev sign-in enabling steps are in `docs/DEPLOY.md`. All of them are David's acts, and `infra/main.bicep` sets none of them
- Rework 2: the timezone field now refuses `posixrules`, `localtime`, `posix/...` and `right/...` on every host (they loaded on Linux); no stored value is affected, since the identity tables are applied nowhere yet. Logout of a revoked family with an expired token now removes nothing. 19 files in the slice (round 2's 18 plus `services/api/cotraining/adapters/auth/providers.py`), plus the tracking artefacts
- Everything is staged in the worktree and nothing is committed. Landing is David's (no remote; A10)
