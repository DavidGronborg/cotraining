<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: research:wp1-identity-api-r3 -->
# Research: wp1-identity-api round 3 (RT18, RT19, F-m4)

**Commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563
**Branch:** run/wp1-identity-api-r3
**Repo:** cotraining (worktree C:/dev/af-wt/wp1-identity-api-r3)
**Date:** 2026-12-26

Round 3 of the identity API slice fixes only what the round-2 review left open: two majors in the timezone validator's tests (RT18: the `OSError` catch has no test that can fail; RT19: the tzdata zone-list guard has no test that can fail on Windows) and, if cheap, minor F-m4. No code is written in this phase. Toolchain is from the repo's CLAUDE.md (`uv`, `node scripts/check.mjs --full`); the worktree venv exists at `services/api/.venv` (Python 3.12 per `.python-version`).

## Scope and Success Criteria

- Scope in: `services/api/cotraining/http/fields.py`, `services/api/tests/http/test_fields.py`, this slice's section of `docs/DECISIONS.md` (new item 22 after item 21, `docs/DECISIONS.md` section "W3 decisions (slice wp1-identity-api)", lines 258-282). Out: `cotraining/domain/`, `apps/`, and every other file (including `commands.py`, see F-m4 below).
- Assumptions:
  - The rebase join of `docs/DECISIONS.md` reads correctly: zero conflict markers (`grep -c '<<<<<<<\|>>>>>>>'` = 0), items 1-21 in order, then `## David's decisions`.
  - Decision 20's kept-options wording is already the corrected one: "Defaults set by the main session, not David's decision (2026-12-22 ...; the round-2 task called them his answers in error)" (DECISIONS.md, item 20, end of the paragraph). It stays untouched.
  - Provenance note: the raw sha256 of the platform's rpi-research SKILL.md differs from the lock's (CRLF fold); I took the header hash `e8878b30dd5a`, which equals the lock's first 12 hex characters and version 1.1.0.
- Success criteria:
  - The planner can write both tests without re-investigating how `zoneinfo` resolves keys (probed below).
  - The RT18 decision (test or remove) is made with evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp1-identity-api-r3 --term _iana_zones --term posixrules --repo <worktree>` exited 1 with 39 hits. Every hit is round 1/2 of this same slice (commits e4b5a90 and 0234aaf "wp1-identity-api: round 2", the r2 tracking files at HEAD, and the same files copied into sibling worktrees by rebases). Disposition: related (the guards this round tests), not the same change; no hit holds a test with a temp TZPATH or a monkeypatched `ZoneInfo` (checked in step below: `grep OSError` in `services/api/tests` shows only the providers test at `tests/auth/test_providers.py:187`, a different thing).
- Task kind: change - STAGE-INPUT `taskKind` is `change`.
- Premise: CONFIRMED - (1) the zone-list check runs before `ZoneInfo`: `services/api/cotraining/http/fields.py:33` (`value not in _iana_zones()` raises), `:36` (`ZoneInfo(value)` after it). (2) `America` and `Etc` are not in the list: review probe records 598 names without them (`.rpi-tracking/reviews/2026-12-22/wp1-identity-api-r2-review.md:147`), so `fields.py:38` `OSError` is unreachable for every key in `_REFUSED` (`tests/http/test_fields.py:17-33`). (3) No test touches TZPATH or patches `ZoneInfo`: the whole file is `test_fields.py:1-47`, two parametrized tests over fixed keys. (4) On this host `zoneinfo.TZPATH` is `()` (probe output today), so Windows resolves only from the `tzdata` package, which has no `posixrules`; the host-only keys cannot reach the guard's decision there (r2 changes log, line 210).

## Research Questions

- Q1. Can a test make `ZoneInfo` load a key the zone list does not hold, and does the load then succeed on this host? (RT19)
- Q2. Can the `OSError` branch be reached with a key the zone list accepts? Is it reachable in production? (RT18)
- Q3. Do both tests behave the same on Linux (CI ubuntu-latest, the API image on `python:3.12-slim-bookworm`)?
- Q4. Is F-m4 cheap and inside the file ownership?

## Selected Approach

Two new tests in `services/api/tests/http/test_fields.py`; keep the `OSError` catch; no production change; skip F-m4.

**Rationale:**
- RT19: with `zoneinfo.reset_tzpath(to=[tmp])` and a `posixrules` file holding real TZif bytes, `ZoneInfo("posixrules")` loads (probe printed `loaded: posixrules`) while `"posixrules" in _iana_zones()` is `False`. The validator must therefore still refuse the key, and only the zone-list guard does so: remove `fields.py:33`'s `value not in _iana_zones()` and the key is accepted, on any host. That is the host-independent test the review asked for (review F-M3 / RT19, `wp1-identity-api-r2-review.md:36`).
- RT18: the catch is reachable in production only if a key passes the zone list and then `ZoneInfo` raises `OSError` (a TZif file unreadable, permission or I/O error on a host zoneinfo file; `ZoneInfo` searches the host TZPATH first, so a listed zone such as `Europe/Copenhagen` can hit an unreadable host file). That is a real, rare failure that would otherwise answer 500, and the catch costs one line. Removing it would trade a defensive line for no gain; the task allows either. A test can fail without it: `monkeypatch.setattr("cotraining.http.fields.ZoneInfo", raising)` with a function that raises `PermissionError` (and a second case `IsADirectoryError`), validating `"Europe/Copenhagen"`, expecting `ValidationError`. Without the catch, the `OSError` escapes `TypeAdapter.validate_python` as a raw `PermissionError` and the test fails.
- The comment at `fields.py:38-39` names `America` and `Etc` as the cause, which is no longer true since the list guard (RT18). Update the comment to say what the catch now covers (a listed key whose file cannot be read). Fields.py is in the file ownership, so this is allowed; it is a comment change only.

**Pattern reference:** the existing parametrized tests at `services/api/tests/http/test_fields.py:36-46`; monkeypatch use for module-level collaborators is standard pytest and needs no new fixture module.

**Implementation impact (preview, not a plan):**

- `services/api/tests/http/test_fields.py`: add (a) `test_a_host_only_tzif_file_is_refused_when_zoneinfo_would_load_it` using `tmp_path`, `importlib.resources.files("tzdata.zoneinfo.Europe").joinpath("Copenhagen").read_bytes()` written as `tmp_path / "posixrules"`, `zoneinfo.reset_tzpath(to=[str(tmp_path)])`, `ZoneInfo.clear_cache()`, an assertion that `ZoneInfo("posixrules")` loads (the precondition that proves the test can fail), then `pytest.raises(ValidationError)`; a `try/finally` or fixture restoring `zoneinfo.reset_tzpath(to=list(original))` and `ZoneInfo.clear_cache()` (original `zoneinfo.TZPATH` is `()` here, `reset_tzpath(to=[])` is valid); also cover `localtime` and a `posix/Europe/Copenhagen` file in the same temp dir; (b) `test_an_oserror_from_the_zone_loader_is_a_validation_error` parametrized over `PermissionError`, `IsADirectoryError`, patching `cotraining.http.fields.ZoneInfo`.
- `services/api/cotraining/http/fields.py`: comment at lines 38-39 only.
- `docs/DECISIONS.md`: new item 22 (round 3), recording what changed, the decision to keep the catch, and the F-m4 default; no change to items 1-21.
- Negative controls to record in the changes log (both with `git checkout --` restore): (1) delete the `value not in _iana_zones()` clause, run `test_fields.py`, see the TZPATH test fail; (2) delete `OSError` from the except tuple, see the monkeypatch test fail; (3) re-run the timezone 422 control the task calls for: with `OSError` removed, the HTTP-level 422 tests (PATCH `/v1/me` and sign-up bodies, `tests/http/test_auth_routes.py` around line 151) are only red if one of them reaches the loader error, so the control should run the new unit test and the existing `America`/`Etc` HTTP cases together and record which fail. State honestly that `America`/`Etc` cases no longer fail without the catch (list guard refuses first); the new monkeypatch test is the one that carries the catch.

## Evidence

### Codebase

- `services/api/cotraining/http/fields.py:19-27` - `_iana_zones()` reads the pinned `tzdata` package's `zones` file via `importlib.resources`, `@cache`d.
- `services/api/cotraining/http/fields.py:30-40` - `_iana_timezone`: blank, surrounding-space or non-listed key raises `ValueError`; then `ZoneInfo(value)` with `except (ZoneInfoNotFoundError, ValueError, OSError)`.
- `services/api/tests/http/test_fields.py:17-33` - refused keys; `:36-46` - accepted keys. No TZPATH reset and no patching anywhere.
- `services/api/pyproject.toml:12` - `tzdata==2026.6` pinned; the production image is `python:3.12-slim-bookworm` (`services/worker/Dockerfile:10`), whose system zoneinfo (Debian tzdata) can hold `posixrules`-type files, which is why the guard exists (r2 F-M1).
- `services/api/cotraining/app/identity/commands.py:65-73` - `_with_token` uses `parse_qsl` then `urlencode`, which re-encodes the base URL's other query pairs (F-m4); the only caller is `commands.py:275`.

### External

- Probe run today with `services/api/.venv/Scripts/python.exe` (Python 3.12, win32), script in the temp dir, not in the repo: `reset_tzpath(to=[tmp])` with a `posixrules` file holding Copenhagen TZif bytes printed `loaded: posixrules`, `in list: False`, and `zoneinfo.TZPATH` before the reset was `()`. This confirms the test technique works on Windows and fails there without the guard. Python docs for `zoneinfo.reset_tzpath` and `ZoneInfo.clear_cache` describe both calls (stdlib; no URL fetched, behaviour verified by the probe above).
- Linux (Q3): the same technique is host-independent: the temp TZPATH replaces the search path, and `ZoneInfo.clear_cache()` clears the cache (`ZoneInfo(key)` caches by key). On Linux the key `posixrules` would also load from `/usr/share/zoneinfo`, so the precondition assert (loads) holds there too. The existing tests already pass on Linux per the r2 scratch run (`wp1-identity-api-r2-changes.md:106-107`, scratch script in `cotraining:dev`, since the image has no pytest). Not re-run on Linux here: no Linux host in this session, Docker use is part of `check.mjs --full` (compose smoke), which runs the Windows pytest. The new tests use no OS-specific path (tmp_path only, `str()` of it in TZPATH, which must be absolute: it is).

### Conventions Observed

- Negative controls restored with `git checkout --` (task; memory note on verifying verification): the changes log records red-first runs for each fix (`wp1-identity-api-r2-changes.md:106-107`).
- DECISIONS items are numbered per slice section and record "left as they are, with the reason" (items 19, 21); round items name the slice and date (item 20).
- Synthetic data only; the TZif bytes come from the pinned tzdata package, no real data.

## Alternatives Evaluated

### Alternative A: remove the `OSError` catch

- Summary: the catch is unreachable for `America`/`Etc` now, so delete it and its comment.
- Pros: smaller code; no test debt.
- Cons: a listed zone whose host file is unreadable (the host zoneinfo is searched first) would answer 500 instead of 422; I could not prove that case impossible.
- Rejected because: the catch is cheap and reachable in principle (Q2), and the monkeypatch test gives it a test that can fail, which is the review's first option.

### Alternative B: test the zone-list guard by patching `_iana_zones` to an empty set

- Summary: patch the list and assert refusal.
- Pros: trivial.
- Cons: it tests the patch, not the reason for the guard (a key `ZoneInfo` would load but IANA lacks); it does not fail if the guard is deleted and the check moves elsewhere.
- Rejected because: the temp-TZPATH test reproduces the real Linux condition on any host (probe), which is what RT19 asks for.

### Alternative C: do F-m4 (splice `token=` into the original query)

- Summary: replace `parse_qsl`/`urlencode` in `_with_token` by string splicing so other pairs stay byte for byte.
- Pros: closes a minor.
- Cons: `commands.py` is outside this round's file ownership (fields.py, test_fields.py, this slice's DECISIONS section); the change needs its own test in `tests/` files not listed; the review says the default base has no query, so there is no effect today (`wp1-identity-api-r2-review.md:43`).
- Rejected because: not cheap within the stated ownership; record it in DECISIONS item 22 as left, with that reason.

## Open Decisions for the User

- F-m4 left open - recommendation: leave it (outside the round's file ownership, no effect on the configured default base); David can ask for a separate small slice touching `commands.py` and its test.
- None blocking. The Linux pass of the new tests is argued from the technique, not run; the compose/CI Linux leg runs on David's side, so the changes log should say "Linux not run here".

## Potential Next Research

- A Linux pytest run of `tests/http/test_fields.py` - Reason: the API image has no pytest, so the Linux claim rests on a scratch script and the host-independent design. Reference: `wp1-identity-api-r2-review.md:138`.
- F-m4 `_with_token` query splicing - Reason: byte-for-byte base query. Reference: `services/api/cotraining/app/identity/commands.py:65-73`.
