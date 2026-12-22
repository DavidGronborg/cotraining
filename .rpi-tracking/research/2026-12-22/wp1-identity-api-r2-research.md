<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: research:wp1-identity-api-r2 -->
# Research: wp1-identity-api-r2 (CoTraining W3, round 2 of the identity API)

**Commit:** 5e3d779ce5d879d28023f0c1b5a603adef55f1dd
**Branch:** run/wp1-identity-api-r2
**Repo:** cotraining (external repository C:/dev/cotraining; worktree C:/dev/af-wt/wp1-identity-api-r2)
**Date:** 2026-12-22

Round 2 of slice `wp1-identity-api` (pipeline `cotraining`, decisions D6 and D8). The worktree is `main` (2064fd1) plus the committed round-1 work, which already contains the round-1 "rework 2" (the review log's own round 2). The task lists five majors and the cheap minors F-m1 to F-m25 as open. This research reads the tree against the review log `.rpi-tracking/reviews/2026-12-21/wp1-identity-api-review.md` and says which of them are still open, so the plan fixes what is open and only proves, with a negative control, what already holds.

Repo rules: the repo has `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`; commands come from `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs --full`). The skill text was read in the platform; `rpi-research` v1.1.0 e8878b30dd5a, equal to `SKILLS.lock.json`; the preloaded `rpi-conventions` is v1.1.11 e98bc35f780e, equal to the lock. Nobody could be asked, so every choice below is recorded, not asked.

## Scope and Success Criteria

- Scope in: the five majors as the task states them (each checked against the tree); F-M5 (timezone 500); the open minors F-m18 to F-m25; the carried F-m10, F-m13 to F-m16 with David's answers; the unnumbered review rows RT10, RT11, RT13, RT42, RT43, RT54, RT57, RT58 (disposition only); the dev sign-in guard and enabling note in `services/api/AGENTS.md` and `docs/DEPLOY.md`; the DECISIONS section and `test_settings.py` read-through; negative controls for the rate-limit key and the timezone 422.
- Scope out: `services/api/cotraining/domain/`, `apps/`, `tests/domain/`, the platform repository, any cloud call, any remote, any real email or provider call (D6).
- Assumptions:
  - The task's "majors (1) to (4)" were copied from the round-1 review; the tree already holds all four (Evidence, "The five majors"). They are not rebuilt. Round 2 adds only what the review's own round 2 says is missing: a negative control for each (RT49), and one extra assertion where the task's wording is stricter than the existing test (below).
  - "F-m1 to F-m25": F-m1 to F-m12 were fixed or recorded in rework 2 (review "Re-review 2", `docs/DECISIONS.md:250`, item 19); the open ones are F-m18 to F-m25 and the carried F-m10, F-m13 to F-m16. F-m17 does not exist in the log.
  - David's answers to decision 19 are binding: keep `display_name` on `PATCH /v1/me`; keep the verify-only previous signing key; strict refresh-reuse revocation stays.
  - Editing `0002_identity.py` in place is allowed (not applied anywhere, per the task) and, for this round, is not needed: major 1 is already done in place in round 1 (`DECISIONS.md:249`, item 11 says so). The record stays; round 2 adds nothing to it unless the plan touches the grants.
- Success criteria for this research:
  - the planner can begin without re-investigating which findings are open;
  - each fix has a cited site and a chosen approach;
  - the verification command and the two negative controls are named.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` was run from the platform with `--repo` on the worktree and exited 128: it enumerates `git worktree list`, which still lists the removed `C:/dev/af-wt/dom-game-projections` (marked prunable), so the tool could not run. I ran the documented manual search in the worktree instead: `git log --all --oneline -i -F --grep=wp1-identity-api` (hits 5e3d779 and 968aae7 = this slice's own round 1; 2064fd1 = the union review log of the same wave), `git log --all -S<t>` for `forwarded_allow_ips`, `_iana_timezone` and `PermissionError` (hits only 5e3d779, 968aae7 and, for PermissionError, W3 commits that touch unrelated files), `git branch -a --list "*identity*"` (`run/wp1-identity-api`, the round-1 branch this branch descends from; and this branch). No commit or branch holds a catch of `OSError` in the timezone validator, a logout that removes the device of a revoked family, a lock in `LazyContainer`, or a `max_length` on the token fields. Round 1 of the same slice is related, not the same change.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the premise that round 1 left defects open holds for F-M5 and F-m18 to F-m25: `fields.py:21-24` catches `ZoneInfoNotFoundError` and `ValueError` only, and I reproduced `PermissionError` for `America` and `Etc` today (below); `composition.py:83-92` has no lock; `auth.py:55-81` has no `max_length` on four fields; `commands.py:373` returns before `delete_device` for a revoked family. The task's wording that majors (1) to (4) are open does NOT hold: each is already fixed and tested at this commit (Evidence, "The five majors"). That part of the task is stale (it is the round-1 list); I read it as a requirement to keep true, not as a claim to block on, since blocking would stop a run whose open work is real and fully described by the review log. If David reads the task as "rebuild them", the Open Decisions section says what that would cost.

## Research Questions

1. Which of the five majors and the minors are open at this commit?
2. What is the smallest correct fix for the timezone 500 (F-M5), and does it close the class (other exception types from `ZoneInfo`)?
3. Does a test already show two clients behind the proxy get separate budgets, and what would a negative control break?
4. How do the open minors F-m18 to F-m25 get fixed within the file-ownership list and the AC-X1 literal scan?
5. Where do the dev sign-in guard and David's enabling steps get written, without a secret value?
6. Do `docs/DECISIONS.md` (merge of both sides) and `test_settings.py` (count 66) read correctly?

## Selected Approach

Fix what is open with local edits, prove what already holds with a recorded negative control, and document the dev sign-in.

**Rationale:** The tree holds every major except F-M5 (Evidence). The review log's own round 2 names F-M5 and F-m18 to F-m25 as the work list, so the smallest correct round is those, plus the two negative controls the task asks for, plus the documentation. Each fix is one function or one test file, inside the slice's file ownership.

**Pattern reference:** `services/api/cotraining/http/fields.py:19-24` (the validator to widen); `tests/http/test_auth_routes.py:185-217` (the proxy-header tests whose negative control is wanted); `tests/app/test_identity_commands.py:395-409` (the thread test); `cotraining/adapters/auth/dev_signin.py:15-39` (the guard to document).

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/http/fields.py`: catch `OSError` with the existing two types. Tests at the field and at `PATCH /v1/me` and one sign-up body for `America`, `Etc` (422), and a positive control for `UTC`, `Etc/UTC` and `Europe/Copenhagen`.
- `services/api/cotraining/composition.py`: a `threading.Lock` in `LazyContainer.__call__` (double-checked), plus a test with two threads and a slow `build`; plus a test that `build_container` wires `refresh_jwks` (F-m22).
- `services/api/cotraining/http/auth.py` and `cotraining/settings.py`: `max_length` on `id_token`, `token`, `refresh_token`, `passphrase`, from one new settings key (AC-X1); `tests/test_settings.py` count 66 becomes 67 and its comment follows; contract regenerated (`npm run generate -w @cotraining/contracts`).
- `services/api/cotraining/app/identity/commands.py`: logout of an already revoked family still removes the named device that belongs to the token's user (F-m25), with a table row in both event-count tests; the dev lockout test pins limit minus one (F-m21).
- `services/api/tests/auth/test_providers.py`: `HttpsJwks` call, `refresh`, per-provider caching with `PyJWKClient` patched (F-m23).
- `services/api/AGENTS.md`, `docs/DEPLOY.md`, `docs/DECISIONS.md` (this slice's section): nonce contract (F-m24), dev sign-in guard and David's enabling steps, David's answers to decision 19, the dispositions of the findings left open.

## Evidence

### The five majors (task wording against the tree)

1. **ct_readonly and `auth_identities.subject`: already done.** `services/api/alembic/versions/0002_identity.py:116-118` grants `ct_readonly` `SELECT (created_at, id, provider, user_id) ON auth_identities` only, with the comment at `:103-105` naming `subject`. `docs/DECISIONS.md:242` (item 11) records that 0002 was edited in place because it has not landed. The grant matrix is `cotraining/adapters/db/grants.py:13-14,69`, and the review confirms the 42501 test at `tests/db/test_identity_store.py:169`. Open work: none, except that a database test needs compose Postgres, which was down for the reviewer (RT44); check.mjs --full sets `COTRAINING_REQUIRE_DB=1`.
2. **Per-client limit behind the ingress: already done.** `cotraining/entrypoints.py:23-44` runs uvicorn with `proxy_headers=True` and `forwarded_allow_ips` from `COTRAINING_FORWARDED_ALLOW_IPS`, loopback only when unset (uvicorn's own `FORWARDED_ALLOW_IPS` is not read; `tests/test_entrypoints.py:44-72`). The route reads the address uvicorn resolved (`cotraining/http/auth.py:192`, `request.client.host`). `tests/http/test_auth_routes.py:199-217` has the three cases: two or more forwarded callers behind a trusted hop each get their own budget (`over` callers all get a link), one forwarded caller is still limited to `magic_link_requests_per_client`, and an untrusted hop cannot choose its key. The task's required test therefore exists. The gap: the first case sends `over = limit + 1` distinct callers and asserts only that all `over` links went out, which a limiter keyed on nothing at all would also pass if it were off; the negative control (below) shows the key itself is what the test pins. The review's RT49 says no round-1 negative control was recorded for the new tests.
3. **JWKS fetch off the event loop: already done.** `cotraining/app/identity/commands.py:205-209` calls the verifier through `asyncio.to_thread`. `tests/app/test_identity_commands.py:395-409` proves the call runs on another thread, and `:411-430` proves a slow provider does not stall another command. `HttpsJwks` stays synchronous; the thread is the caller's. Open: `HttpsJwks` itself has no test (F-m23).
4. **A magic link verifies just before `magic_link_minutes` ends: already done.** Review "Re-review 2": `tests/app/test_identity_commands.py:327` (lifetime minus one second) and the database case `tests/db/test_identity_events.py:338`. Open work: none.
5. **F-M5 (timezone 500): open, reproduced.** `cotraining/http/fields.py:21-24` catches `(ZoneInfoNotFoundError, ValueError)`. Run today in the worktree venv (Python 3.12, tzdata wheel): `ZoneInfo("America")` and `ZoneInfo("Etc")` raise `PermissionError`; `Nope/Zone` raises `ZoneInfoNotFoundError`; `../etc`, `America/`, `zone.tab`, `tzdata.zi`, `leapseconds` and a NUL-containing key raise `ValueError`; `posixrules` raises `ZoneInfoNotFoundError`; `UTC`, `Etc/UTC` pass. `PermissionError` is an `OSError`, and on Linux a directory key is `IsADirectoryError`, also an `OSError`. Pydantic lets a non-`ValueError` escape, so the request answers 500 (reproduced by the reviewer through FastAPI). `Timezone` is used by `PATCH /v1/me` (`me.py:45`) and the sign-up bodies (`auth.py:50-81`). Tests today: `tests/http/test_me_routes.py:49-51` cover `Mars/Olympus`, the empty string and a leading space; nothing covers a directory key.

### Codebase: the open minors

- **F-m18** `cotraining/composition.py:84-96`: `LazyContainer.__call__` tests `_container is None` and builds with no lock. `cotraining/http/deps.py:28-47` shows `get_container` and `current_user` are plain `def`, so FastAPI runs them in the threadpool and two first requests can both build and leak an engine.
- **F-m19** `cotraining/http/auth.py:55-81`: `ProviderSignIn.id_token`, `MagicLinkVerify.token`, `RefreshRequest.refresh_token`, `LogoutRequest.refresh_token`, `DevSignIn.passphrase` are bare `str`; every other request string is capped by `ShortText` or `EmailAddress` at `device_field_max_chars` (`fields.py:41-49`). A provider ID token is a JWT of a few KB and cannot use the 200-character cap, so a second key is needed. `cotraining/settings.py` holds `device_field_max_chars` (200); `tools/scan.py` fails any int literal under `cotraining/` equal to a settings default, so the new number lives in `settings.py` (AC-X1) and the test count in `tests/test_settings.py:96` moves from 66 to 67. Verified: today's key count is 66 (run: 66), `EXPECTED` lists 12 identity keys, so the comment "39 spec keys + 14 game keys + 12 identity keys + job_heartbeat_seconds" is arithmetically right (39+14+12+1) and the merge left it correct.
- **F-m20** `commands.py:230-233` (`request_magic_link`): `self._per_client.allow(...)` runs before `self._per_address.allow(...)` in one `or` chain, so a refused address still spends the client's budget; the per-address key is the target address alone. Fixing the second needs a CAPTCHA or a proof of ownership; neither is in the task.
- **F-m21** `tests/app/test_identity_commands.py:436-452`: loops exactly the limit, then checks the right phrase is refused; never checks limit minus one failures leaves the right phrase working.
- **F-m22** `composition.py:65-71`: `refresh_jwks=jwks.refresh` is passed to `JwksProviderVerifier`; no test inspects it (`tests/test_composition.py` is the place).
- **F-m23** `cotraining/adapters/auth/providers.py:44-70` (`HttpsJwks`: `_client`, `__call__`, `refresh`): no test; `tests/auth/test_providers.py:160-205` covers the verifier with injected fetches only.
- **F-m24** `providers.py:88-93` (`_expected_nonce`): Apple gets the SHA-256 hex in the token; the app sends the raw nonce to the API. Neither `docs/DECISIONS.md` (W3 section, lines 228-250) nor `services/api/AGENTS.md` states which value the client sends where.
- **F-m25** `commands.py:365-380` (`logout`): `if row is None or not await store.family_has_live_token(row.family_id): raise _NoChange` precedes `delete_device`, so a client that logs out twice, or after a reuse revoked the family, leaves the named device and its push token. `delete_device(user_id, device_id)` takes the owner from the token row, so it cannot remove another user's device.
- RT54 `commands.py:259`: the link is `f"{base}?token={plain}"`; a base URL with a query string gives a malformed link. Cheap: use `urllib.parse` to add the parameter. Default `cotraining://auth/magic-link` has none.
- RT43: `register_device` has no cap per user and writes an event on every re-registration (`commands.py:430-470`); RT13/RT42: no pruning job; RT10/RT58: grants without a reader. These are notes, not fixes (below).

### Codebase: dev sign-in (documentation task)

- `cotraining/adapters/auth/dev_signin.py:15-39`: available only when `COTRAINING_DEV_SIGNIN=on`, the passphrase is at least `dev_signin_passphrase_min_chars` (24) long, `COTRAINING_DEV_SIGNIN_EMAILS` is non-empty with every address ending `@example.test`, and the environment is `local` or `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`. Unset `COTRAINING_ENVIRONMENT` reads as hosted. It answers 404 otherwise. After `dev_signin_failures_per_window` (5) failures in 60 minutes it answers 401 to everything (`commands.py:310-314`). It never issues an admin claim.
- `services/api/AGENTS.md:56-69` lists the five variables; it does not say how David enables the route for TestFlight, nor that the allow-listed addresses are synthetic (`@example.test`), so the TestFlight tester signs in as a synthetic account and not as David's own account. `docs/DEPLOY.md` (read in full; headings `Hand steps, in order` and `Before you deploy, know that`) says nothing about the identity variables or the dev sign-in. `infra/main.bicep` and `main.dev.bicepparam` hold none of the variables (grep: no match for `DEV_SIGNIN` or `FORWARDED`), so enabling it is a Container Apps configuration act that is David's (A10: his own demo environment, still his decision) and needs a Key Vault secret for the passphrase; the note names the variables and the steps and holds no value. The mobile app has no dev sign-in screen (`apps/` is not this slice's), so the note says the route exists on the API and the client side is a later slice.

### Codebase: the merged files

- `docs/DECISIONS.md`: both sides kept; sections in order W0, W1a (two), W1b, W2 (five), W3 (`dom-week-close-streak-verdict` at :178, `dom-game-projections` :193, `wp0-web-static` :213, `wp1-identity-api` :228), then "David's decisions" :252. No conflict markers (`git grep "<<<<<<<"` over docs and services: none). The W3 wp1 section has 19 items; item 19 lists the options David has now answered.
- `services/api/tests/test_settings.py:96`: `== 66`, with the comment arithmetic checked above.

### External

None. All behaviour is read from the repository or run locally; `zoneinfo` behaviour was observed on this runtime, not from documentation (verified 2026-12-22).

### Conventions Observed

- One file per concern; tests mirror modules: `tests/http`, `tests/app`, `tests/auth`, `tests/db` (`services/api/tests/`).
- Numbers live in `cotraining/settings.py`; `tools/scan.py` rejects a literal equal to a default (`services/api/AGENTS.md`, Conventions).
- Identity tests build keys and tokens at test time and never assign a long string literal to a name with `token`, `secret` or `password` (secret scan rule `generic-assignment`; `services/api/AGENTS.md`).
- One event per command, proven on fakes and on the database (`tests/app/test_identity_commands.py`, `tests/db/test_identity_events.py`): a changed logout adds a row to both.
- A change to a route or response model needs `npm run generate -w @cotraining/contracts` and the regenerated contract committed (`services/api/AGENTS.md`).
- A port call that may block runs off the loop with `asyncio.to_thread` (`commands.py:206-208`).
- Decisions are numbered items in a dated `## W3 decisions (slice ...)` section; a left-open finding gets its reason there (item 19).

## Alternatives Evaluated

### Alternative A: rebuild majors 1 to 4 as the task is worded

- Summary: re-edit 0002, re-add a proxy-trust setting, re-wrap the JWKS call, re-add the near-expiry test.
- Pros: matches the task text literally.
- Cons: duplicates committed, tested work; risks a seal `integration-edit` on edited lines and a second grant change in a migration that may have been run by hand.
- Rejected because: `0002_identity.py:116-118`, `entrypoints.py:23-44`, `commands.py:206-208` and `test_identity_commands.py:327` already satisfy each statement, and the review's round 2 says so.

### Alternative B (F-M5): validate against `zoneinfo.available_timezones()`

- Summary: accept only names in that set.
- Pros: also refuses keys such as `posixrules`, and gives one clear rule.
- Cons: it scans the tzdata tree on every call (the set is not cached by the stdlib); `America` is absent from the set, but `ZoneInfo` and the set can disagree on platforms with no system tzdata.
- Rejected because: a one-clause catch of `OSError` closes the observed class (the listed bad keys all end in `ValueError`, `ZoneInfoNotFoundError` or `OSError`, run today) at no per-request cost. A cached `frozenset` is a fallback if the plan finds a key that still escapes; the plan runs the field against a short list of hostile keys (empty, NUL, `..`, `America`, `Etc`, `a/b/c`, a non-ASCII name) to settle that.

### Alternative C (F-m20): a stricter per-address limit or a proof of address ownership

- Summary: stop a third party spending a person's 3 links an hour.
- Pros: closes the denial.
- Cons: needs a CAPTCHA or a signed-in flow; not in the task, and a new category of control.
- Rejected because: it is not cheap or safe; recorded in decision 19 as left open with the reason (the existing `or`-chain order is changed so a refused address no longer spends the client budget, which is the cheap half).

### Alternative D (F-m18): create the container at application startup

- Summary: build in a lifespan hook.
- Pros: no lock.
- Cons: `GET /health`, the OpenAPI dump and the compose smoke must run with no configuration (`composition.py:1-9`, decision 10), so building eagerly would break them.
- Rejected because: a lock keeps the lazy contract.

### Alternative E (F-m19): one shared cap equal to `device_field_max_chars`

- Summary: reuse the 200-character key.
- Pros: no new settings key; no count change.
- Cons: a provider ID token is a JWT of a few KB; 200 would refuse every real token.
- Rejected because: it breaks sign-in. A second key, `credential_field_max_chars`, is the plan's name (a new name is the planner's call; it must not equal any other default under the scan).

## Open Decisions for the User

None blocking; each is taken on the recommendation, and David may override.

- Majors 1 to 4 already hold; the task lists them as open — Options: (a) verify and add negative controls only (recommended, taken); (b) rebuild. Recommendation (a): nothing to rebuild, and the review's round 2 agrees.
- F-m20 (a third party can spend a person's address quota) — Options: leave with the reason (recommended, taken; the counting order is fixed so a refused address no longer spends the client budget) or add proof of ownership (a new control; David's).
- F-m19's cap value and the new settings key — a number David has not set; the plan picks a cap that holds a real Apple or Google ID token with margin and states it; it counts as a settings key, not a change to a pact rule (AC-X12 not triggered).
- Dev sign-in for TestFlight needs the mobile client to offer it; this slice documents the API side only. A later mobile slice and David's hosted configuration act (the passphrase in Key Vault, `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`) are his; no agent sets them.
- F-m10, F-m13, F-m14 (David: strict stays), F-m15 and F-m16 (David: keep): recorded in decision 19 as answered or left, with reasons; F-m14, F-m15, F-m16 stop being options.

## Potential Next Research

- A shared rate-limit store (or one replica) before the magic-link limits are relied on — Reason: per-process limiter, two replicas allowed. Reference: `docs/DECISIONS.md:239` (item 8).
- A pruning job for expired `magic_links` and `refresh_tokens` rows and for addresses of people who never signed up — Reason: RT13, RT42. Reference: review "Follow-Up Work".
- The real email sender, with the sender-failure and outbox question — Reason: F-m10 (RT33). Reference: decision 19.
- Mobile dev sign-in screen and the nonce handling (raw to the API, SHA-256 hex to Apple) — Reason: F-m24 and the TestFlight need. Reference: `providers.py:88-93`.
- The platform's test lens globs match no pytest file (RT50) — Reason: a platform fix, outside this repo.

## Verification and negative controls (for the plan)

- Install first: `uv sync --project services/api` and `npm ci` (the worktree venv exists but the dependency check belongs to the plan's Step 0). Command: `node scripts/check.mjs --full` with the slice's files staged, exit 0. `COTRAINING_REQUIRE_DB=1` makes the database tests fail instead of skipping, so Postgres must be up; compose ports are fixed (4710-4714), so the run must not overlap a sibling worktree's compose project (W2 decision 10; sibling worktrees `wp7-trigger-copy`, `wp8-shared-components`, `wp9-policy-drafts` exist).
- Negative control, rate-limit key: change `cotraining/http/auth.py:192`'s client key to a constant, then run `tests/http/test_auth_routes.py -k "forwarded or untrusted"`; the "two clients behind the proxy get separate budgets" case must go red (the second distinct caller is refused). Restore with `git checkout --`, then re-run green. The existing case already asserts that `over` (limit plus one) distinct callers all get a link, which a constant key refuses at the limit plus one, so it should go red as written; the run confirms it, and the plan adds a separate-budget assertion only if it does not.
- Negative control, timezone: revert the `OSError` clause; the `America` and `Etc` cases (field, `PATCH /v1/me`, one sign-up body) must go red with a 500, then green with the clause back.
- Also record a red run for the `LazyContainer` lock (threads), the `max_length` caps, the logout device removal and the dev lockout threshold (limit minus one), as RT49 asks.
