<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: review:wp1-identity-api-r2 -->
# Review: wp1-identity-api-r2 (CoTraining W3, round 2 of the identity API)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp1-identity-api-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp1-identity-api-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp1-identity-api-r2-research.md`
**Reviewed at commit:** 5e3d779ce5d879d28023f0c1b5a603adef55f1dd (worktree C:/dev/af-wt/wp1-identity-api-r2, repo C:/dev/cotraining, branch run/wp1-identity-api-r2, slice staged and uncommitted; re-review 2 read the tree after the rework)
**Review date:** 2026-12-22

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 2
- Minor: 4

Re-review 2 checked the rework against the first review's list. All of it is fixed: F-M1 (posixrules on Linux), F-m1 (logout expiry bound), F-m2 (one token in the link) and RT9 (the HttpsJwks lock). F-m3 was kept on purpose, with its reason in DECISIONS item 21. The F-M1 fix adds a second timezone guard, the pinned tzdata zone list, and that leaves the timezone tests unable to fail on the host where the slice is verified. Removing the zone-list check leaves every test green on Windows, which I checked. Removing the `OSError` catch also leaves every test green, because `America` and `Etc` are now refused before `ZoneInfo` runs. So the task's "timezone 422" negative control in the changes log no longer holds for this tree. Both fixes are small and touch only tests and the changes log. The slice goes back to `/rpi-implement`.

Skill text read in the platform (C:/dev/AgentFabrikken/AgentFabrikken): `rpi-review` v1.0.8 1e94c1dec59a and `rpi-conventions` v1.1.11 e98bc35f780e. Both match `SKILLS.lock.json`, and the preloaded `rpi-conventions` has the same header. There was no Agent tool, so all five checks ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below. The first review's findings and how each was resolved are under Re-review 2.

### Critical

None.

### Major

- **F-M2 (RT18): the task's timezone-422 negative control is stale. Removing the `OSError` catch now leaves every test green.** Evidence: `services/api/cotraining/http/fields.py:33`, then `:37`. Confidence: 95/100.
  - Why (check #4, validation evidence; the task's verification names this control): `_iana_timezone` now refuses any key not in `_iana_zones()` before it calls `ZoneInfo`. `America` and `Etc` are not in that list (I probed it: 598 names, `"America" in zones` is False), so the `OSError` branch cannot be reached by any tested key. The control in the changes log (Phase 1, "removed `OSError` ... 6 failed") was run before Rework 2 and proves nothing about the current tree. The test lens raised this.
  - Recommended action (`/rpi-implement`): run the timezone-422 control again against the guards now in effect, and record the patch, the red result and the restore. For example, remove both the zone-list membership test and `OSError`, which gives a red `America`/`Etc` 500 on Windows. Alternatively drop the now-dead `OSError` catch and make the zone-list check the single guard that the control removes. Either way, say in the changes log which guard the control exercises.
- **F-M3 (RT19): the F-M1 zone-list guard has no test that can fail on the host where the slice is verified.** Evidence: `services/api/tests/http/test_fields.py:26` (and `:27` to `:29`), `services/api/cotraining/http/fields.py:33`. Confidence: 90/100.
  - Why (check #4; test lens, every criterion needs a negative control that can fail): I ran a scratch probe in the worktree venv with `_iana_zones` replaced by a set that contains every key. `America`, `Etc`, `posixrules`, `localtime`, `posix/Europe/Copenhagen`, `right/UTC` and `zone.tab` were all still refused on Windows. So deleting the guard keeps `check.mjs --full` green locally. Only a Linux host whose zoneinfo ships those files would catch it, and the Linux red/green in Rework 2 ran as a scratch script in `cotraining:dev`, not through pytest. The test's own comment says the answer must not depend on the host, but its power to fail does.
  - Recommended action (`/rpi-implement`): add a host-independent test. Point `zoneinfo` at a temp directory, for example with `zoneinfo.reset_tzpath(to=[tmp])` and `ZoneInfo.clear_cache()`, restored in a fixture. Put a valid TZif file named `posixrules` there, copied from the tzdata package's `UTC`. Then assert that the validator refuses `posixrules`. Record the red run with the zone-list check removed.

### Minor

- **F-m3 (RT15): the magic-link verify token shares the 8192-character credential cap (necessity option).** Evidence: `services/api/cotraining/http/auth.py:68`. Confidence: 80/100. No action: the implementer kept it, with the reason in DECISIONS item 21.
- **F-m4 (RT23): `_with_token` decodes and re-encodes the base URL's other query pairs.** Evidence: `services/api/cotraining/app/identity/commands.py:73`. Confidence: 85/100. A valueless flag gains `=`, and `%20` becomes `+`. This has no effect on the configured default base, which has no query. It is optional: keep it, or splice `token=` into the original query string.
- **F-m5 (RT29): necessity, the HttpsJwks lock guards a harmless double construction.** Evidence: `services/api/cotraining/adapters/auth/providers.py:60`. Confidence: 80/100. This is an option, not a verdict. The first review asked for the lock (RT9), so keeping it is the recommendation.
- **F-m6 (RT30): necessity, `_with_token` replaces a pre-existing token where a plain append would serve the default base.** Evidence: `services/api/cotraining/app/identity/commands.py:65`. Confidence: 80/100. This is an option. F-m2 asked for the replacement, so keep it.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran over the slice's changed tests and the code they guard, because team.lensFiles was empty (the lens globs are platform paths); security dropped (no critical path). As in the first review, the lead covered the security edges: the logout expiry bound (F-m1 fix), the HttpsJwks lock, and the dev sign-in docs, which hold no secret value.
Findings log: written

No member raised a BLOCK. Re-review 2 moved RT1, RT2, RT6, RT8 and RT9 to fixed after reading each fix and its test. The remaining earlier rows keep their status. I fact-checked each second-opinion claim this round: every claim holds (entrypoints.py:42, DEPLOY.md:37, infra/main.bicep:32, the tzdata pin in pyproject.toml:12, the logout branch), and none is dismissed. Several member citations named lines past the end of their file: fidelity's fields.py:333, test_fields.py:780 and the lens's test_providers.py:561 and test_identity_commands.py:482. Each row below carries the corrected line. The fidelity check's 67-key claim holds (test_settings.py:98).

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | lead | services/api/tests/http/test_fields.py:23 | posixrules is refused by the new test but loads on Linux, where system tzdata links it to America/New_York, so check.mjs --full goes red on the ubuntu CI runner
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:387 | logout with a token of a revoked family removes the named device with no bound on token expiry or family age, so a leaked old token keeps that power
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:65 | the link helper decodes and re-encodes an existing base query, so exact query bytes of a configured base may change; no effect on the default base
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/test_composition.py:137 | the concurrent-build test relies on a 50 ms sleep, so its power to fail without the lock is timing-dependent; it cannot fail spuriously with the lock
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/fields.py:46 | Credential sets min_length 1, so an empty credential now answers 422 instead of 401; visible in the regenerated contract
- RT6 | NOTE | fixed | - | af-reviewer | test | services/api/tests/http/test_fields.py:23 | posixrules in the refused list may fail on Linux CI; verified by the lead and raised as RT1
- RT7 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_composition.py:137 | the concurrent-build race is found by sleeping 50 ms, so the negative power is timing-dependent although its red run was recorded
- RT8 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/identity/commands.py:66 | the link helper appends a second token parameter when the configured base already carries one; replacing the key is safer
- RT9 | NOTE | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/providers.py:55 | HttpsJwks fills its client dict without a lock while verification runs in worker threads; harmless duplicate cache, and from round 1, not this diff
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/test_settings.py:98 | the 67-key count matches EXPECTED and DECISIONS item 20
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/http/test_auth_routes.py:236 | the separate-budgets test uses the trusted-hop wiring that matches the production entrypoint and asserts that client B is served
- RT12 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/fields.py:23 | claim that the OSError check holds in CI fails its fact-check: on Linux posixrules loads, see RT1
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:65 | the link helper keeps the base query and fragment and adds the token; covered by the base-with-query test
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:241 | no await sits between the budget check and record, so the pair is atomic on the event loop for the in-memory limiter
- RT15 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/auth.py:68 | necessity: the magic-link verify token shares the 8192 credential cap; a tighter cap is possible but the shared cap is simpler
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/identity/commands.py:243 | the limiter check-then-record order relies on no await between the steps, which holds and is commented
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:252 | item 21 records the leftovers F-m20 remainder, F-m10 and F-m13 with reasons, as the task asks
- RT18 | REQUEST_CHANGES | confirmed | - | af-reviewer | test | services/api/cotraining/http/fields.py:33 | the zone-list check now refuses America and Etc before ZoneInfo, so removing OSError leaves every test green; the recorded timezone 422 control predates the rework and must be re-run
- RT19 | REQUEST_CHANGES | confirmed | - | af-reviewer | test | services/api/tests/http/test_fields.py:26 | the zone-list guard has no test that fails on Windows, where ZoneInfo already refuses the host-only keys; a temp TZPATH holding a posixrules TZif would fail on any host
- RT20 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_fields.py:14 | the Linux red and green for the host-only keys ran as a scratch script outside the repo, so only a Linux CI image that ships those files exercises them through pytest
- RT21 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/auth/test_providers.py:217 | the recording JWK client keeps built and fetches as class-level lists that the slow subclass inherits without a reset, so records can leak between tests
- RT22 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_identity_commands.py:536 | the logout expiry bound is pinned only well past expiry; no case pins the boundary just before expires_at
- RT23 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:73 | the link helper rebuilds the base query with parse_qsl and urlencode, so other pairs are re-encoded rather than kept byte for byte; no effect on the default base
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/auth/test_providers.py:283 | the concurrent JWKS test relies on a 50 ms sleep, and an exception in a lambda thread target is swallowed, so the race may go unexercised while the test passes
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:398 | a token of a revoked family can still remove its own user's named device until the token expires; deliberate and bounded since the round-2 fix
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/entrypoints.py:42 | the per-client limit keys on the real caller only when uvicorn runs through entrypoints, and trust is loopback-only until the forwarded-allow variable is set as DEPLOY.md says
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/fields.py:30 | the zone list is read from the zones file of the pinned tzdata package; a later bump must keep that file
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DEPLOY.md:37 | the dev sign-in steps rely on keyVaultSecretNames and a manual secretRef mapping, since no env entry maps secrets yet; the doc says so
- RT29 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/auth/providers.py:60 | necessity: the lock around building the per-provider JWK client guards a harmless double construction; keep or drop
- RT30 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:65 | necessity: the link helper drops a pre-existing token pair and rebuilds the query where a plain append would serve the default base; keep as hardening
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/fields.py:21 | the accepted zone set comes from the tzdata package while ZoneInfo may read the host zoneinfo first; every accepted name loads in practice, but the two sources are separate
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:392 | a revoked-family logout deletes only the token owner's named device while the token is unexpired; deliberate and documented
- RT33 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/test_settings.py:95 | the task named 66 keys; the slice adds credential_field_max_chars, so 67 is right and DECISIONS item 20 says so
- RT34 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/http/fields.py:33 | the validator now also requires membership in the pinned tzdata zone list, beyond the 422 fix; recorded in DECISIONS item 20 with tzdata pinned

## Re-review 2

### Re-review 2 status

⚠️ Needs Rework

### First review findings rechecked

- F-M1 (RT1, RT6), fixed. `fields.py:33` now requires membership in `_iana_zones()`, which reads the pinned `tzdata==2026.6` package's `zones` file (`pyproject.toml:12`). `posixrules`, `localtime`, `posix/...` and `right/...` are not in it (probed), so the answer is the same on every host. The test is still in `test_fields.py:26` to `:29`. Its power to fail is F-M3 above.
- F-m1 (RT2), fixed. `commands.py:396` to `:400` require `now < row.expires_at` in the revoked-family branch. `test_an_expired_token_of_a_revoked_family_removes_no_device` (`test_identity_commands.py:520`) ran red first, according to the changes log.
- F-m2 (RT8), fixed. `commands.py:71` drops any `token` pair. `test_a_link_base_with_a_token_gets_exactly_one_token` (`:543`) asserts exactly one token, which verifies.
- F-m3 (RT15), kept by choice. DECISIONS item 21 gives the reason. It is a necessity option, so that is acceptable.
- RT9, fixed. `providers.py:58` to `:64` double-check under a `threading.Lock`, and `test_concurrent_first_fetches_build_one_client` (`test_providers.py:260`) covers it, with the same timing caveat as RT4 (RT24).

### Five checks this round

1. Plan coverage: every plan step and every Rework 2 row is `[x]` in the changes log, and each names its files. No finding.
2. Research fidelity: the rework keeps the research's approach. Explicit refusal is the option the first review recommended, and the changes log records it as a deviation. No finding.
3. Conventions: the rework stays inside the slice's file ownership (no `domain/`, `apps/` or `infra/` path), and the changes log reports ruff and mypy as passing. No finding.
4. Validation evidence: `check.mjs --full` exit 0 (1284 passed) is recorded. The timezone negative control does not cover the tree as it now stands (F-M2), and the new guard cannot fail locally (F-M3).
5. Scope: RT9's fix goes beyond the work list, but it is a documented deviation that the first review invited. No finding.

## Failure analysis

- Round 1 (first review of this run): the new timezone test refused `posixrules`, which loads on a Linux host. The test was green on Windows and would have been red in CI on ubuntu-latest (RT1).
- Round 2 (this review): the fix is correct and refuses the same keys on every host. But the slice is verified on Windows, where the new guard can be deleted without a red, and the redundant `OSError` catch has made the recorded timezone negative control stale (RT18, RT19).
- Same cause? Related, not identical. Both come from `zoneinfo` resolving keys from the host first, while the verification ran on one host only. Round 1 was a wrong expectation. Round 2 is missing evidence that the right behaviour is guarded. A test that pins the TZ search path removes the host from the picture and closes both.

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. (Confidence < 50 is omitted.)

- The concurrent first-build and first-fetch tests' negative power depends on timing (RT4, RT7, RT24). `test_composition.py:137`, `test_providers.py:283`. Confidence: 60/100. Each red run was recorded once. Only the future power to catch a regression is uncertain. Collecting thread exceptions in the JWKS test would tighten it.
- The logout expiry boundary is untested just before `expires_at` (RT22). `test_identity_commands.py:536`. Confidence: 55/100. The comparison is a plain `<`. An off-by-one there would give at most a one-instant difference.

## Documented Deviations (not findings)

- Step 5.5 is a separate dev-lockout test instead of a first part inside the existing test. Rationale: the existing test stays unchanged (changes log §Additional or Deviating Changes).
- Step 4.4 covers six routes, because Apple and Google share `id_token`. Rationale: the test is per route.
- Two extra guard tests (`test_a_failed_build_is_retried`, `..._cannot_remove_another_users_device`). Rationale: they pin the plan's stated constraints.
- `test_providers.py` patches `jwt.PyJWKClient` on the `jwt` module. Rationale: mypy strict. The red run was repeated afterwards.
- The F-m25 database red run was restored from a scratch copy, and `git diff --quiet` confirmed the restore.
- No `STATUS.json`. Rationale: the platform repository is off limits and the external worktree has no `delivery/`.
- Rework 2 fixes RT9 beyond the work list. Rationale: the first review's follow-up asked for it.
- The F-M1 Linux red and green ran a scratch script in `cotraining:dev`, not pytest. Rationale: the image has no pytest. This is also why F-M3 asks for a host-independent test.

## Outstanding (not findings)

- Manual criteria pending human verification (from the changes log): reading the negative controls (the timezone one must be re-run first, F-M2); the dev sign-in guard and TestFlight steps in `services/api/AGENTS.md` and `docs/DEPLOY.md`, which I read and found to hold no secret value, but which are David's to accept; and confirming that the DECISIONS diff touches only this slice's section, which I saw in the diff (items 19 to 21).

## Validation Re-run (if performed)

- `uv run pytest -q` over the seven changed test files that need no database (`test_fields`, `test_me_routes`, `test_auth_routes`, `test_identity_commands`, `test_providers`, `test_composition`, `test_settings`) on Windows: pass, 204 passed.
- A scratch probe (in the session scratchpad, not in the repo) with the worktree venv: `_iana_zones()` holds 598 names. `America`, `Etc`, `posixrules` and `localtime` are not in it, and `US/Eastern` and `Factory` are. With `_iana_zones` replaced by an accept-all set, every refused key from the test was still refused on Windows. This shows F-M3, and it shows that the OSError branch is unreachable for the tested keys (F-M2).
- From the first review, unchanged: in WSL Ubuntu and in `cotraining:dev`, `ZoneInfo("posixrules")` loads. That is why the guard matters on Linux.
- I did not re-run the full chain. The changes log records exit 0 with 1284 passed and the database tests run.

## Follow-Up Work

### Deferred from scope (planned)

- F-m20 remainder, F-m10, F-m13, RT10/RT58, RT13/RT42, RT43, RT57, the shared rate-limit store, the access-token lifetime after logout, and F-m3's shared cap. Source: DECISIONS item 21.

### Discovered during review (new)

- `Factory` is in the tzdata `zones` list and is therefore accepted as a timezone. It is a real tzdata zone with a meaningless "-00" offset. Reason: it surfaced in the zone-list probe. Severity: below Minor (not filed). Refuse it explicitly if the field should name a place.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp1-identity-api-r2` (it reads this review log as its work list: F-M2 and F-M3; the Minor items are options with no action required).
