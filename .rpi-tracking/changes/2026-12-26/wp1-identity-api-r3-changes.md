<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: implement:wp1-identity-api-r3 -->
# Changes: wp1-identity-api round 3 (RT18, RT19)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-identity-api-r3-plan.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended, wf-wave)

## Summary

Round 3 closes the two majors the round-2 review left open, and adds no production behaviour. RT19: a new test points `zoneinfo.reset_tzpath` at a temporary directory holding `posixrules`, `localtime` and `posix/Europe/Copenhagen` TZif files, asserts that `ZoneInfo` loads each one there, and expects the validator to refuse it. That test fails on any host, Windows included, when the zone-list guard is removed. RT18: the `OSError` catch is kept, because it is reachable (a listed key whose host TZif file cannot be read). A new test replaces `cotraining.http.fields.ZoneInfo` with a loader raising `PermissionError` or `IsADirectoryError`, and it fails without the catch. The catch's comment no longer names `America`/`Etc`, which the zone list now refuses first. DECISIONS item 22 records the round. F-m4 is left as it is.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-26/wp1-identity-api-r3-changes.md`: this log.

### Modified

- `services/api/tests/http/test_fields.py`: new imports (`zoneinfo`, `Iterator`, `resources`, `Path`). `_HOST_ONLY`, the fixture `host_tzpath` (temporary TZPATH with Copenhagen TZif bytes from the pinned `tzdata`, restored and cache-cleared in `finally`), `test_a_host_only_tzif_file_is_refused_when_zoneinfo_would_load_it` (3 cases, with a precondition assert that the key loads) and `test_an_oserror_from_the_zone_loader_is_a_validation_error` (2 cases, monkeypatched loader). The existing tests are unchanged.
- `services/api/cotraining/http/fields.py`: the comment on the `OSError` catch only, now 3 lines. It covers a listed key with an unreadable host file, and directory keys no longer reach it. No code line changed.
- `docs/DECISIONS.md`: item 22 appended after item 21 in "W3 decisions (slice wp1-identity-api, 2026-12-21)". `git diff -U0` shows one added line and no removed line, so items 1-21 are byte-identical.

### Removed

- none

## Validation

### Phase 1: Install and baseline

- `uv sync --project services/api`: pass (44 packages checked)
- `npm ci`: pass (npm audit notices only)
- `grep -c '<<<<<<<\|>>>>>>>\|^=======$' docs/DECISIONS.md`: pass, printed 0. The rebase join reads correctly: items 1-21 run in order. The "Defaults set by the main session, not David's decision" wording is in item 19, kept unchanged (see Additional or Deviating Changes).
- `uv run --directory services/api pytest tests/http/test_fields.py`: pass (20 passed)

### Phase 2: Tests

- `uv run ruff format`, `ruff check`, `mypy` (strict, 123 files): pass
- `uv run --directory services/api pytest tests/http/test_fields.py -p no:randomly`: pass (25 passed)

### Phase 3: Negative controls (Windows; restored with `git checkout --`)

- RT19: I deleted ` or value not in _iana_zones()` from `fields.py:33`, then ran `pytest tests/http/test_fields.py -p no:randomly -rf`. Result: **3 failed, 22 passed**, and the failures were:
  - `test_a_host_only_tzif_file_is_refused_when_zoneinfo_would_load_it[posixrules]`
  - `[localtime]`
  - `[posix/Europe/Copenhagen]`

  On Windows, every `_REFUSED` case stayed green without the clause. That is the host dependence RT19 named, and the new test removes it. After `git checkout -- services/api/cotraining/http/fields.py`, `git diff --stat` was empty and the file passed again (25 passed).
- RT18 (also the rerun of the timezone-422 control against the guards now in effect): I removed `OSError` from the except tuple, then ran `pytest tests/http/test_fields.py tests/http/test_auth_routes.py -rf`. Result: **2 failed, 51 passed**. The failures were `test_an_oserror_from_the_zone_loader_is_a_validation_error[PermissionError]` (`E PermissionError: Europe/Copenhagen`) and `[IsADirectoryError]` (`E IsADirectoryError: Europe/Copenhagen`). The `America`/`Etc` unit cases and `test_a_directory_timezone_in_a_sign_up_body_is_422[America|Etc]` (`test_auth_routes.py:68`) stayed green, because the zone list refuses those keys before `ZoneInfo` runs. So the 422 for directory keys now rests on the zone list, and the catch rests on the loader test. Restored with `git checkout --`, and `git status` showed `fields.py` clean.
- The comment edit (Step 4.1) was made after both controls, so neither restore lost it.

### Phase 4: Comment and decision record

- `git diff -- services/api/cotraining/http/fields.py`: comment lines only (2 removed, 3 added)
- `git diff -U0 -- docs/DECISIONS.md`: one `+` line (item 22), no `-` line

### Phase 5: Project-wide validation

- `git add services/api/cotraining/http/fields.py services/api/tests/http/test_fields.py docs/DECISIONS.md` (staged, not committed)
- `node scripts/check.mjs --full`: **pass, exit 0**, "all 20 steps ok (--full)". The run covered: secret scan, scripts test, infra verify and its self-test, uv sync, ruff check and format, mypy, pytest **1321 passed** (database tests against the compose postgres on 127.0.0.1), scan, contracts, mobile lint, typecheck and test (206 passed), web lint, typecheck, test and build, and compose smoke (`GET http://127.0.0.1:4710/health -> 200`, then down -v).
- Fixture leak check: the whole suite (1321) ran green with the TZPATH tests in it, so no later test saw the temporary path.

### Manual verification (pending human)

- `test_fields.py` passes on Linux. How to verify: run `uv run --directory services/api pytest tests/http/test_fields.py` on ubuntu-latest (CI) or a Linux host with pytest. Status: **pending human verification**. Linux was not run here: there is no Linux pytest in this session, and the API image has no pytest. The argument from design: the temporary TZPATH replaces the host search path, `tmp_path` is absolute, and the loader is monkeypatched. On Linux the precondition (`ZoneInfo(key)` loads) holds too, and every `_REFUSED` host-only key is refused by the zone list.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `uv sync`, `npm ci` |
| Step 1.2 | `[x]` | 0 conflict markers; baseline 20 passed; the decision wording is in item 19 (see deviations) |
| Step 2.1 | `[x]` | fixture `host_tzpath` in `test_fields.py` |
| Step 2.2 | `[x]` | 3 host-only cases with precondition |
| Step 2.3 | `[x]` | 2 loader `OSError` cases |
| Step 3.1 | `[x]` | 3 failed without the guard; restored |
| Step 3.2 | `[x]` | 2 failed without `OSError`; America/Etc HTTP 422 green; restored |
| Step 4.1 | `[x]` | comment only in `fields.py` |
| Step 4.2 | `[x]` | DECISIONS item 22 |
| Step 5.1 | `[x]` | staged; `check.mjs --full` exit 0 |
| Step 5.2 | `[x]` | nothing to fix (ruff, mypy clean on first run) |
| Step 5.3 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- The task and plan Step 1.2 place the "main session's defaults, not David's answers" wording in decision 20. In the file it is the bold sentence in **item 19** ("Defaults set by the main session, not David's decision (2026-12-22, ..."). Item 20 is the round-2 record. The wording is kept byte for byte wherever it sits, and item 22 uses the same phrasing for this round's defaults.
  - Reason: the numbering in the task is off by one. The content requirement is met either way.
  - Trace: Step 1.2, Step 4.2
- `_HOST_ONLY` sits as a module constant above the fixture and is shared by the fixture and the parametrised test. The plan named the three keys only inside Step 2.2.
  - Reason: one list, so the fixture writes exactly the keys the test checks.
  - Trace: Steps 2.1-2.2
- One shell command that appended the tests used a malformed heredoc. The append landed, but a trailing no-op `python -` waited on stdin and was moved to the background. It wrote nothing, and the imports were then added with Edit.
  - Reason: a tooling slip, recorded for completeness. It had no effect on the tree (`git status` showed only the intended file).
  - Trace: out-of-band

## Blockers

None.

## Release Summary

Three files changed: one test file, one comment in `fields.py`, and one DECISIONS item. Nothing changes at runtime: no migration, no settings key, no contract change, no schema change. F-m4 (`_with_token` re-encoding the base URL's other query pairs) is left, because `commands.py` is outside this round's file ownership and the default base has no query. It is recorded in item 22. The files are staged, not committed: the main session owns the commit. The Linux run of `test_fields.py` is pending on CI ubuntu-latest.
