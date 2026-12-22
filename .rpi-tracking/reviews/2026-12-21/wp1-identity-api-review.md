<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: review:wp1-identity-api -->
# Review: wp1-identity-api (CoTraining W3, the identity API)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp1-identity-api-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp1-identity-api-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp1-identity-api-research.md`
**Reviewed at commit:** 4440ada24763377be1ebf872aafde8188deaa174 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp1-identity-api, branch run/wp1-identity-api; round 2 reads the tree after rework 2)
**Review date:** 2026-12-21 (round 2 run on 2026-12-22)

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 13

Round 2. Rework 2 closed all four round-1 majors and every cheap minor; I verified each against the code (see Re-review 2). One new major stands, found by second opinion B and confirmed by running it: the timezone validator lets `PermissionError` escape for a directory-like key such as `America` or `Etc`, so `PATCH /v1/me` and the sign-up routes answer 500 instead of 422. The task says PATCH accepts only a valid IANA timezone; a 500 on bad input is a defect, and the fix is one `except` clause and one test in the slice's own `fields.py`. The default is fix now, so the slice goes back to Implement for that and the cheap new minors.

Unattended run: nobody could be asked. Skill text read from the platform (rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.11 e98bc35f780e, both equal to SKILLS.lock.json; the preloaded rpi-conventions copy carries the same header). I did the five checks in my own context; this role has no Agent tool.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

- **F-M5 (RT55):** a directory-like timezone key answers 500 instead of 422 — `services/api/cotraining/http/fields.py:23` — Confidence: 100/100
  - Why: check #4 and #5 (the task's "PATCH accepts only a valid IANA timezone"). `_iana_timezone` catches `ZoneInfoNotFoundError` and `ValueError` only. `ZoneInfo("America")` and `ZoneInfo("Etc")` raise `PermissionError` on this runtime (Python 3.12.15, tzdata wheel; `IsADirectoryError` on Linux is an `OSError` too). Pydantic re-raises anything that is not a `ValueError` or `AssertionError`, so the request fails as a server error. Reproduced: a FastAPI app with a body field typed `Timezone` answers 500 for `America` and 422 for `Nope/Zone`. `Timezone` is used by `PATCH /v1/me` (`me.py:45`) and the three sign-up bodies (`auth.py`), so every one of them 500s on that input. No test covers it.
  - Recommended action: in `/rpi-implement`, catch `OSError` beside the two existing types (or validate against `zoneinfo.available_timezones()`), and add a regression case for `America` and `Etc` at the field and at the `PATCH /v1/me` route (422).

### Minor

Every confirmed SUGGEST row of the Review team section that is still open, as one work list. Fix the cheap ones in the rework round. RT5, RT7, RT33, RT36 and RT37 are carried from round 1, where rework 2 recorded them in W3 decision 19 as deferred or as David's options; they stay open, not fixed.

- **F-m18 (RT39):** `LazyContainer` builds without a lock while `get_container` and `current_user` run in the threadpool; concurrent first requests can each build a graph and leak an engine — `services/api/cotraining/composition.py:90` — Confidence: 85/100
- **F-m19 (RT40):** `id_token`, the magic-link `token`, `refresh_token` and `passphrase` are plain `str` with no `max_length`, unlike the other request strings — `services/api/cotraining/http/auth.py:55` — Confidence: 90/100
- **F-m20 (RT41):** the per-address limit keys on the target address alone, so anyone can silently spend a real user's 3 links per hour (the round-1 note RT11, raised again as a suggestion) — `services/api/cotraining/app/identity/commands.py:233` — Confidence: 85/100
- **F-m21 (RT45):** the lockout test loops exactly `dev_signin_failures_per_window` times and never shows the right phrase still works after limit minus one failures, so a smaller wired limit passes — `services/api/tests/app/test_identity_commands.py:436` — Confidence: 90/100
- **F-m22 (RT46):** no test pins that `build_container` passes `refresh_jwks=jwks.refresh`; removing it disables the unknown-kid refresh with every test green — `services/api/cotraining/composition.py:65` — Confidence: 90/100
- **F-m23 (RT47):** `HttpsJwks` (its call and `refresh`) has no test; a patched `PyJWKClient` can prove the refresh flag and per-provider caching with no network — `services/api/cotraining/adapters/auth/providers.py:64` — Confidence: 85/100
- **F-m24 (RT52):** the nonce client contract (Apple gets the SHA-256 hex, the API the raw nonce; Google the raw value) is not stated in W3 decisions or `services/api/AGENTS.md`, so a mobile slice can mismatch it — `services/api/cotraining/adapters/auth/providers.py:88` — Confidence: 85/100
- **F-m25 (RT53):** logout with a token of an already revoked family raises `_NoChange` before `delete_device`, so the named device keeps its push token (round-1 note RT12, raised again) — `services/api/cotraining/app/identity/commands.py:373` — Confidence: 90/100
- **F-m13 (RT5):** carried; a moved push token leaves no trace for the previous owner — deferred in W3 decision 19 — `services/api/cotraining/adapters/db/identity.py:100` — Confidence: 80/100
- **F-m14 (RT7):** carried; option for David, no grace window on refresh reuse — `services/api/cotraining/app/identity/commands.py:320` — Confidence: 85/100
- **F-m10 (RT33):** carried; the link commits before the sender runs — recorded for the real sender's slice, W3 decision 19 — `services/api/cotraining/app/identity/commands.py:233` — Confidence: 85/100
- **F-m15 (RT36):** carried; necessity option, `display_name` on PATCH /me — David decides — `services/api/cotraining/http/me.py:38` — Confidence: 90/100
- **F-m16 (RT37):** carried; necessity option, the verify-only previous signing key — David decides — `services/api/cotraining/adapters/auth/jwt_tokens.py:41` — Confidence: 90/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), checked on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always), ran. security dropped (no critical path). team.lensFiles was empty because the test lens globs match no pytest file in this external repo (RT50); the member read the slice's test files under services/api/tests itself, as in round 1. I also covered security in the five checks.
Findings log: written

Round 2. The round-1 rows RT1 to RT38 keep their reviewer, lens, citation and summary; only their status changed: 22 are `fixed`, verified against the rework-2 code (listed under Re-review 2), and the rest stay `confirmed` (notes, and suggestions rework 2 recorded rather than changed). No member raised a BLOCK in round 2. I fact-checked every second-opinion claim: RT55 holds and I reproduced it; RT56 is dismissed because W3 decision 8 already records the per-process limit and the two-replica effect (`docs/DECISIONS.md:189`, round 2, review F-m5), which is the only change the claim asks for. RT50 names a platform file outside this repository, so its row carries no citation.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/alembic/versions/0002_identity.py:117 | ct_readonly gets SELECT on auth_identities.subject, which holds the lower-cased email for the email provider, contradicting the rule that readonly never reads email addresses
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/auth/providers.py:95 | Sync JWKS fetch runs inside the async sign-in path with no threadpool; a cold or slow fetch stalls the event loop for every request
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/http/auth.py:171 | Per-client magic-link limit keys on the socket peer address; behind the ingress every caller shares one key, so 10 links per hour service-wide, silently 202
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:162 | Two concurrent first sign-ins for one provider subject: the second hits the unique provider-subject constraint and surfaces as a 500
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/identity.py:100 | Registering a push token another user holds silently moves it; the previous owner gets no event or trace of the move
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/auth/providers.py:95 | An unknown kid answers 401 with no key-set refresh, and a fetch failure also reads as 401 rather than 503
- RT7 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:320 | Strict reuse detection: a client retry after a lost response revokes the whole family; a grace window is an option the task does not ask for
- RT8 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/http/auth.py:81 | Token responses carry no Cache-Control no-store or Pragma no-cache header
- RT9 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:53 | While the signing key is unset, the lazy container builds a new engine per request before failing on the key
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0002_identity.py:107 | ct_api gets UPDATE on users.email, but no command writes email yet
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:208 | A third party can spend an address quota of 3 per hour and deny that person magic-link sign-in; the per-client hit counts even when the address check refuses
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:347 | Logout with a device id on an already revoked family changes nothing and leaves the named device registered
- RT13 | NOTE | confirmed | - | af-reviewer | zero-context | - | No cleanup of expired magic link or refresh token rows exists; both tables grow until a job prunes them
- RT14 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/app/test_identity_commands.py:117 | Magic-link expiry is tested only at the boundary; no test shows a link still works just before it, so a too-short lifetime passes every test (AC-1.3)
- RT15 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_identity_migration.py:145 | Constraint cases accept any IntegrityError with no positive control that the base inserts succeed, so a broken baseline insert passes vacuously
- RT16 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/app/identity/commands.py:320 | The lost-race branch of refresh is never exercised at service level; only the store-level conditional update is tested
- RT17 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/test_openapi_auth.py:102 | The unconfigured module-app check tolerates 503 for both probes, though the comment allows it only for the garbage-token probe
- RT18 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_openapi_auth.py:42 | AC-X8 enumeration reads only the OpenAPI schema; a route hidden from the schema would escape both checks
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/test_openapi_auth.py:112 | The public-list test asserts the invites route does not exist yet, so WP2 must edit this test when it adds the route
- RT20 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/identity/commands.py:193 | Apple and Google sign-ups do not store the provider email on the user; a documented deviation, W3 decision 7
- RT21 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/http/auth.py:104 | The magic-link and logout routes are public with the token as credential, and health is on the public list though the task did not name it
- RT22 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/auth.py:171 | Per-client limit keys on the peer address; uvicorn trusts forwarded headers only from 127.0.0.1, so behind the ingress the 10 per hour budget is global
- RT23 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/identity/rate_limit.py:3 | Limiter state is in-process while the infra allows two replicas, so the real limit doubles; record it as a handoff item
- RT24 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/providers.py:50 | The verifier is sync and the key-set client does a blocking HTTPS fetch, called from the async sign-in; first sign-ins and cache refreshes stall the loop
- RT25 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/providers.py:111 | A key-set fetch failure is mapped to invalid provider token, so a provider outage answers 401 instead of 503
- RT26 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/identity/commands.py:147 | First sign-in is find-then-insert; a concurrent duplicate hits the unique index and surfaces as an unhandled 500
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/providers.py:55 | Assumes the Apple nonce claim is the SHA-256 hex of the raw nonce and Google returns it as sent; confirm on the first TestFlight sign-in
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:194 | Hosted infra has none of the identity variables yet; the handoff is recorded, so identity routes answer 503 hosted until David wires them
- RT29 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/auth.py:171 | Magic-link limit keys on the peer address and nothing reads a forwarded header; behind the ingress every caller shares one key
- RT30 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/auth.py:136 | Apple sign-in can return 503 but its OpenAPI responses omit it; only Google declares it
- RT31 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/me.py:98 | The me routes document no 401 and no route documents the container 503, so the generated client lacks reachable statuses
- RT32 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:161 | Concurrent first sign-ins with one provider subject: the loser surfaces as an unhandled IntegrityError, a 500
- RT33 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:233 | The magic link commits before the sender runs; a sender failure gives a 500 and leaves a live unsent link
- RT34 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/auth/dev_signin.py:52 | The dev sign-in passphrase check has no rate limit or lockout; with the hosted flag set it can be guessed over the network
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/auth/jwt_tokens.py:66 | Access tokens stay valid until expiry after logout or family revocation, at most 15 minutes; worth one line in the docs
- RT36 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/me.py:38 | necessity: the task asks PATCH me to accept timezone and locale; display_name was not asked for and is an option to drop
- RT37 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/auth/jwt_tokens.py:41 | necessity: the verify-only previous signing key goes beyond keys from configuration; an option to defer
- RT38 | SUGGEST | fixed | - | af-reviewer | lead | services/api/alembic/versions/0002_identity.py:116 | The changes log Data section says users.display_name is excluded from ct_readonly, but revision 0002 grants it; correct the record
- RT39 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:90 | LazyContainer has no lock while its dependencies run in the threadpool, so concurrent first requests can each build a container and leak a spare engine and limiters
- RT40 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/auth.py:110 | The id_token, magic-link token, refresh_token and passphrase request fields carry no max_length, unlike the other request strings
- RT41 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:233 | The per-address magic-link limit keys on the target address only, so a third party can silently use up a real user's links for the window
- RT42 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0002_identity.py:73 | magic_links keeps the address of every request, including people who never sign up, with no expiry or cleanup until the erasure work
- RT43 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:431 | register_device has no per-user cap on distinct push tokens, and each re-registration writes a device_registered event
- RT44 | NOTE | confirmed | - | af-reviewer | zero-context | - | The database-backed tests skipped in the member's local run because compose Postgres was down; the lead's re-run skipped them too
- RT45 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_identity_commands.py:436 | The dev sign-in lockout test does not pin the threshold; a limiter wired to a smaller limit still passes it
- RT46 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/composition.py:65 | No test asserts that composition wires refresh_jwks into the production verifier; dropping it silently disables the unknown-kid refresh
- RT47 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/adapters/auth/providers.py:64 | HttpsJwks call and refresh are untested; a patched key-set client could prove the refresh flag and per-provider caching with no network
- RT48 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_identity_events.py:348 | The concurrent first sign-in database test also passes when the two calls do not interleave; the fake-store stale-read tests are the deterministic cover
- RT49 | NOTE | confirmed | - | af-reviewer | test | - | Rework 2 records a red run only for the AC-X8 control; the new tests for the round-1 majors have no recorded negative control
- RT50 | NOTE | confirmed | - | af-reviewer | test | - | Platform tooling, outside this slice: the pinned test lens globs in the wf-wave workflow match no pytest file, so lensFiles is empty for Python repos
- RT51 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/db/test_identity_events.py:338 | The positive near-expiry magic-link case from round 1 is present on the database tests
- RT52 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/providers.py:88 | The Apple nonce check assumes the app sends Apple the SHA-256 hex and the server the raw nonce; neither DECISIONS nor AGENTS.md states that client contract
- RT53 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/identity/commands.py:373 | Logout with a token whose family is already revoked is a no-op, so the named device stays registered with its push token
- RT54 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/identity/commands.py:259 | The link is the base URL plus a token query; a configured base URL that already has a query string would give a malformed link
- RT55 | REQUEST_CHANGES | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/fields.py:19 | The timezone validator lets PermissionError escape for a directory-like key such as America, so PATCH me and sign-up answer 500 instead of 422
- RT56 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:96 | The in-process limiters should be recorded as a known limit in the W3 decisions
- RT57 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:274 | Dev sign-in and magic link for one address share the email identity and land on the same user; consistent with the synthetic allow-list
- RT58 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0002_identity.py:107 | necessity: the ct_readonly column grants on the identity tables have no reader in this slice and could wait for WP7 or WP9

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- `cryptography==51.0.1` and `pyjwt==2.15.1` pins: I did not check them against an advisory feed — `services/api/pyproject.toml` — Confidence: 55/100 — no dependency audit ran in this review

## Documented Deviations (not findings)

From the changes log, `## Additional or Deviating Changes`:

- Phases 3 and 4 ran in sequence, not in parallel — Rationale: the role agent has no Agent tool. The relayed "build it in parallel" request is served by the wave.
- `IdentityStore` gained `family_has_live_token`; `mark_refresh_used` returns a bool; `insert_identity` takes the id first — Rationale: race-safe rotation, and ids come from `IdSource`.
- New ports `ProviderNotConfigured`, `AccessTokenIssuer`, `DevSignInGate`; `dev_gate` is injected through the constructor — Rationale: `cotraining.app` imports no adapter.
- `SettableClock` and `tests/app/identity_support.py`; `cotraining/http/fields.py` — Rationale: shared test wiring and shared field rules.
- Refusals raise inside the handler; no-change requests raise a private `_NoChange` — Rationale: one transaction per request.
- Nonce required for both providers — Rationale: THREAT-MODEL T10.
- Provider email not stored on users — Rationale: W3 decision 7.
- `extra="forbid"` on every request model; the device response omits the push token.
- AC-X8 check (b) also runs on the unconfigured module app.
- Constraint tests use bound parameters; two `# noqa: S105` on names, not values.
- STATUS.json not written — Rationale: the worktree has no `delivery/`, and the task forbids editing the platform.
- Rework 2: settings key `dev_signin_failures_per_window` (5) at the end of the identity block, ports `IdentityTaken` and `ProviderUnavailable` — Rationale: F-m7 needs a configured limit; F-m3 and F-m4 need the app layer to tell a lost race and an outage from a bad token.
- Rework 2: the three sign-in commands may run `run_command` twice on `IdentityTaken` — Rationale: F-m3; the first transaction rolled back with no event, so AC-X2 holds per transaction (W3 decision 16).

## Outstanding (not findings)

- The AC-X8 negative control went red, then green, and the file was restored, in both rounds — the changes log holds the output, and the in-suite control `test_enumeration_flags_an_unauthenticated_route` passes in my re-run. Pending human verification of the manual run.
- No outbound I/O in tests and no real mail provider — pending human verification.
- David's acceptance of the D8 dev sign-in design (W3 decision 9), including whether `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED` is ever set.
- `COTRAINING_FORWARDED_ALLOW_IPS` hosted, a shared rate-limit store or one replica, the `secretRef` wiring and the hosted 0002 migration (W3 decisions 8 and 13). All David's.
- TestFlight sign-in with David's Apple ID after that wiring.

## Validation Re-run (if performed)

- Round 2: `uv run --frozen pytest -p no:cacheprovider` in `services/api` — exit 0, with 44 skipped (the database tests: compose Postgres was down). As in round 1, I did not start compose Postgres or run `node scripts/check.mjs --full`, to avoid colliding with a sibling worktree's compose project (W2 decision 10). The database tests and the `--full` exit 0 with 1037 passed rest on the changes log, Rework 2 validation.
- Round 2: reproduction of RT55 with a scratch script outside the worktree — `_iana_timezone("America")` and `("Etc")` raise `PermissionError`; through a FastAPI body typed `Timezone`, `America` answers 500 and `Nope/Zone` 422.
- `git -C C:/dev/af-wt/wp1-identity-api rev-parse HEAD` — 4440ada, equal to the research commit, so there is no citation drift.
- `git status` — every slice file is staged; the only untracked files are this log and the findings log. No path under `cotraining/domain/`, `tests/domain/` or `apps/` is touched.
- Round 1: `uv run --directory services/api pytest` — 915 passed, 95 skipped. A conformance rerun on `services/api/tests/test_settings.py` found the file was the implementer's staged Step 1.3 edit, unchanged by the review.

## Follow-Up Work

### Deferred from scope (planned)

- The real email sender and its sub-processor entry — Source: plan Out of Scope.
- Hosted wiring: `secretRef` for the signing key and the database URL, `COTRAINING_ENVIRONMENT`, `COTRAINING_FORWARDED_ALLOW_IPS`, audiences, and a hosted 0002 migration step — Source: plan Out of Scope; W3 decision 13.
- `GET /v1/invites/{code}` (WP2); erasure and export (WP9) — Source: plan Out of Scope.

### Discovered during review (new)

- A shared rate-limit store before a second API replica is relied on — Reason: RT23, recorded in W3 decision 8, Severity: minor.
- A pruning job for expired `magic_links` and `refresh_tokens` rows, and for addresses of people who never signed up — Reason: RT13, RT42, Severity: note.
- Platform: the wf-wave test lens globs match no pytest file, so the test lens gets an empty file list on Python external repos — Reason: RT50, Severity: note (a platform fix, not this slice's).

## Re-review 2

### Re-review 2 status

⚠️ Needs Rework

Verified fixes from rework 2, each read in the code:

- F-M1 (RT1): `0002_identity.py:118` grants `ct_readonly` only `created_at, id, provider, user_id` on `auth_identities`; `grants.py:73` matches; `tests/db/test_identity_store.py:169` adds the 42501 case for `subject`.
- F-M2 (RT3, RT22, RT29): `entrypoints.py:37-44` runs uvicorn with `proxy_headers=True` and `forwarded_allow_ips` from `COTRAINING_FORWARDED_ALLOW_IPS`, loopback only when unset; W3 decision 8 states the hosted behaviour until David sets it.
- F-M3 (RT2, RT24): `commands.py:206` calls the verifier through `asyncio.to_thread`.
- F-M4 (RT14): `test_identity_commands.py:327` verifies at the lifetime minus one second; the database test sits at `test_identity_events.py:338`.
- Minors: RT4/RT26/RT32 (`IdentityTaken` at `adapters/db/identity.py:216`, `:236`, retried at `commands.py:120`), RT6/RT25 (`HttpsJwks.refresh`, `ProviderUnavailable`, tests in `tests/auth/test_providers.py:160-205`), RT8 (`_pair` sets `NO_STORE_HEADERS`, `auth.py:101`), RT9 (key read before the engine, `composition.py:52-54`), RT15 (`_exec_rolled_back`, `test_identity_migration.py:42`, `:161`), RT16 (`test_identity_commands.py:342`), RT17 (probe labels, `test_openapi_auth.py:70-71`), RT23 (W3 decision 8), RT30/RT31 (router-level responses, `auth.py:38`, `me.py:24`), RT34 (lockout, `test_identity_commands.py:436`), RT38 (changes log Data section).

Still open: F-M5 (RT55) and the minors listed under Findings.

## Failure analysis

Round 1 cause: four majors — a privacy grant (`ct_readonly` on `auth_identities.subject`), the per-client limit keyed on the ingress hop, a blocking key-set fetch on the event loop, and a missing near-expiry test. Round 2 cause: one new major — the timezone validator's unhandled `PermissionError` (500 on `America`). The causes are not the same: every round-1 cause is fixed, and the round-2 cause is a defect round 1 did not report, in a file (`http/fields.py`) rework 2 did not touch. It is small and local; one more implement round should close it.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp1-identity-api` (it reads this review log as its work list: F-M5 first, then the cheap new minors F-m18 to F-m25).
