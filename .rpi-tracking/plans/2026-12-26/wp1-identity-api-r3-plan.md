<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: plan:wp1-identity-api-r3 -->
# Implementation Plan: wp1-identity-api round 3 (RT18, RT19)

**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-api-r3-research.md`
**Date:** 2026-12-26
**Task kind:** change - STAGE-INPUT `taskKind` is `change`; round 3 adds tests for two guards rounds 1 and 2 already shipped
Recurrence verdict: DOWN - the class "a guard with no test that can fail on the verification host" goes down because each guard gets a host-independent test (temporary TZPATH, monkeypatched loader) whose negative control is recorded red

Start gates (research `### Start Gates`): already shipped NO, premise CONFIRMED, task kind change. Nothing blocks.

Assumptions (unattended, nobody to ask):

- The `OSError` catch is kept and tested, not removed (research §Selected Approach, Alternative A rejected): a listed zone whose host TZif file is unreadable still reaches it, and the review allowed either option.
- F-m4 is left, recorded in DECISIONS item 22: `commands.py` lies outside this round's file ownership (research Alternative C).
- The Linux pass of the new tests is argued from their design (temporary TZPATH, monkeypatch, `tmp_path`), not run: there is no Linux pytest here (the API image has no pytest). The changes log says "Linux not run here".
- "This slice's files staged" for `check.mjs --full` means `git -C <worktree> add` of the three owned files only; no commit (the main session owns commits).

## Overview

Give the timezone validator's two guards in `services/api/cotraining/http/fields.py` (the zone-list check and the `OSError` catch) tests that fail on any host without them, update the stale catch comment, and record round 3 as DECISIONS item 22.

## Objectives

### User Requirements

- "RT18: ... Either give it a test that can fail (for example a key the zone list accepts whose ZoneInfo load raises OSError, by monkeypatching the loader) or remove the catch if it is unreachable and say why; then run the timezone-422 negative control again against the guards now in effect and record it." — Source: STAGE-INPUT `task`
- "RT19: the tzdata zone-list guard has no test that can fail on the verification host (Windows): add a test with a temporary TZPATH (or the equivalent zoneinfo reset) holding a posixrules TZif file, so the test fails on any host without the guard; also make sure services/api/tests/http/test_fields.py passes on Linux" — Source: STAGE-INPUT `task`
- "The minor F-m4 (keep the base URL's other query pairs byte for byte) only if cheap." — Source: STAGE-INPUT `task`
- "Keep everything else from rounds 1 and 2. In docs/DECISIONS.md, decision 20's paragraph on the kept options ... keep that wording." — Source: STAGE-INPUT `task`
- "`node scripts/check.mjs --full` exits 0 with this slice's files staged; negative controls for both majors (remove the guard or the catch, see the test fail, restore with git checkout --)." — Source: STAGE-INPUT `task`

### Derived Objectives

- The catch comment at `fields.py:38-39` no longer names `America`/`Etc` as its cause (the list guard refuses them first). — Derived from: research §Selected Approach, RT18 bullet 3
- The TZPATH test asserts its own precondition (`ZoneInfo("posixrules")` loads from the temp path) so it proves it can fail. — Derived from: research §Selected Approach, RT19
- The TZPATH reset and the `ZoneInfo` cache are restored after the test, so no other test sees the temp path. — Derived from: research §Implementation impact

## Root Cause and Fix

N/A - change: round 3 adds tests for guards that already work; no defect is fixed.

## Context

### Files this plan touches

- `services/api/tests/http/test_fields.py` — modify: two new tests and one fixture
- `services/api/cotraining/http/fields.py` — modify: the comment at lines 38-39 only
- `docs/DECISIONS.md` — modify: append item 22 after item 21 in section "W3 decisions (slice wp1-identity-api, 2026-12-21)" (line 281 is item 20; item 21 follows it, then `## David's decisions`); items 1-21 unchanged
- `services/api/tests/http/test_auth_routes.py` — read-only: the HTTP timezone-422 cases (around line 151) the negative control reruns
- `services/api/cotraining/app/identity/commands.py` — read-only: `_with_token` at lines 65-73 (F-m4, left)
- `.rpi-tracking/changes/2026-12-26/wp1-identity-api-r3-changes.md` — add (the implementer's log, with the negative-control output)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` of the worktree — install, lint, format, strict mypy, test commands; synthetic data only
- `docs/DECISIONS.md` slice convention — numbered items per slice section; "left, with the reason" items (19, 21); round items name the slice and date (item 20)
- Negative controls restore with `git checkout -- <file>` (task)

### External dependencies

- `tzdata==2026.6` (`services/api/pyproject.toml:12`) — the TZif bytes for the temp file come from it (`importlib.resources.files("tzdata.zoneinfo.Europe").joinpath("Copenhagen")`)
- stdlib `zoneinfo` (`reset_tzpath`, `TZPATH`, `ZoneInfo.clear_cache`) — Python 3.12; behaviour verified by the research probe on this host
- pytest `monkeypatch`, `tmp_path` — already in the dev tools

## Adjacent Code

- `services/api/cotraining/http/fields.py:20-29` `_iana_zones()` — reads the pinned package's `zones` list, `@cache`d; it does not read TZPATH, so a temp TZPATH does not change it. Unchanged.
- `services/api/cotraining/http/fields.py:32-41` `_iana_timezone` — the code under test; unchanged apart from the comment. The test patches `cotraining.http.fields.ZoneInfo` (the name the module imported at line 9), never `zoneinfo.ZoneInfo`.
- `services/api/tests/http/test_fields.py:17-48` — the existing refused/accepted lists stay as they are; their module comment at lines 12-16 says directory keys "made" ZoneInfo raise (past tense), which stays true and is kept.
- `services/api/tests/http/test_auth_routes.py` (around line 151) — HTTP 422 cases for `America`/`Etc`; unchanged, rerun in the negative control.
- `services/api/cotraining/app/identity/commands.py:65-73` `_with_token` — F-m4; not changed (outside ownership).

## Simplest Version Considered

The smallest change meeting RT18 and RT19: two tests in `test_fields.py` (one with a temporary TZPATH, one patching the loader to raise). This plan adds only what the task also asks: the stale comment fix (one line, otherwise the code misstates why the catch exists), a restore fixture (without it the temp TZPATH leaks into later tests), parametrising the loader test over `PermissionError` and `IsADirectoryError` (the two `OSError` subclasses a real host raises), and DECISIONS item 22 (the slice's record).

## Implementation Checklist

### [ ] Phase 1: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 1.1: Install in the fresh worktree with `uv sync --project services/api` and `npm ci` (worktree `CLAUDE.md:36-37`; `node_modules` is absent)
  - Why: STAGE-INPUT task ("install what CLAUDE.md says before running checks")
  - Success: both commands exit 0
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 1.2: Confirm the DECISIONS join and the baseline: zero conflict markers, items 1-21 in order, item 20 ends with "Defaults set by the main session, not David's decision"; `test_fields.py` passes
  - Why: STAGE-INPUT task (check the rebase join; keep decision 20's wording); research §Scope Assumptions
  - Success: `grep -c '<<<<<<<\|>>>>>>>' docs/DECISIONS.md` prints 0; pytest green
  - Validation: `uv run --directory services/api pytest tests/http/test_fields.py`

### [ ] Phase 2: Tests

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/tests/http/test_fields.py`, add a fixture `host_tzpath(tmp_path)` that saves `zoneinfo.TZPATH`, writes the Copenhagen TZif bytes from `importlib.resources.files("tzdata.zoneinfo.Europe").joinpath("Copenhagen").read_bytes()` to `tmp_path / "posixrules"`, `tmp_path / "localtime"` and `tmp_path / "posix" / "Europe" / "Copenhagen"`, calls `zoneinfo.reset_tzpath(to=[str(tmp_path)])` and `ZoneInfo.clear_cache()`, yields, then in teardown calls `zoneinfo.reset_tzpath(to=list(saved))` and `ZoneInfo.clear_cache()`
  - Why: research §Selected Approach RT19; Derived Objective (restore)
  - Success: the fixture exists, typed for strict mypy (`Iterator[Path]`)
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: Add `test_a_host_only_tzif_file_is_refused_when_zoneinfo_would_load_it`, parametrised over `"posixrules"`, `"localtime"`, `"posix/Europe/Copenhagen"`, using `host_tzpath`: first assert `ZoneInfo(key)` loads (precondition), then `pytest.raises(ValidationError)` on `_TIMEZONE.validate_python(key)`
  - Why: STAGE-INPUT RT19; research §Selected Approach (probe: loads, not in list)
  - Success: the test passes on Windows; it fails when `value not in _iana_zones()` is removed (Step 3.1)
  - Validation: `uv run --directory services/api pytest tests/http/test_fields.py -k host_only`
- [ ] Step 2.3: Add `test_an_oserror_from_the_zone_loader_is_a_validation_error`, parametrised over `PermissionError` and `IsADirectoryError`, with `monkeypatch.setattr("cotraining.http.fields.ZoneInfo", <function raising the error>)` and the listed key `"Europe/Copenhagen"`, expecting `ValidationError`
  - Why: STAGE-INPUT RT18 (option 1); research §Selected Approach RT18
  - Success: the test passes; it fails with a raw `PermissionError` / `IsADirectoryError` when `OSError` is removed from the except tuple (Step 3.2)
  - Validation: `uv run --directory services/api pytest tests/http/test_fields.py -k oserror`
### [ ] Phase 3: Negative controls

<!-- parallelizable: false -->

- [ ] Step 3.1: RT19 control: delete ` or value not in _iana_zones()` from `fields.py:33`, run `test_fields.py`, record the failing `host_only` cases (and which `_REFUSED` cases fail or pass on Windows), restore with `git checkout -- services/api/cotraining/http/fields.py` (the comment edit comes after the controls, Step 4.1, so the restore loses nothing)
  - Why: STAGE-INPUT verification (negative control for both majors)
  - Success: all three `host_only` cases fail without the guard, pass after restore
  - Validation: `uv run --directory services/api pytest tests/http/test_fields.py`
- [ ] Step 3.2: RT18 control, the timezone-422 control rerun: remove `OSError` from the except tuple at `fields.py:37`, run `tests/http/test_fields.py` and the timezone cases of `tests/http/test_auth_routes.py`, record which fail (expected: both `oserror` cases fail; the `America`/`Etc` unit and HTTP cases stay green because the list guard refuses them first), restore the same way
  - Why: STAGE-INPUT RT18 ("run the timezone-422 negative control again against the guards now in effect and record it")
  - Success: the changes log holds the pytest output of both runs and the restore
  - Validation: `uv run --directory services/api pytest tests/http/test_fields.py tests/http/test_auth_routes.py -k "timezone or oserror or host_only or zone"`

### [ ] Phase 4: Comment and decision record

<!-- parallelizable: false -->

- [ ] Step 4.1: Replace the comment at `services/api/cotraining/http/fields.py:38-39` with one saying the catch covers a listed key whose TZif file cannot be read (`ZoneInfo` searches the host TZPATH first: permission or I/O error), which Pydantic would let escape as a 500 (review F-M5, round-3 RT18); no code change
  - Why: research §Selected Approach RT18 bullet 3; Derived Objective
  - Success: `git diff services/api/cotraining/http/fields.py` shows only comment lines
  - Validation: `git -C C:/dev/af-wt/wp1-identity-api-r3 diff -- services/api/cotraining/http/fields.py`

- [ ] Step 4.2: Append item 22 to `docs/DECISIONS.md` after item 21 in section "W3 decisions (slice wp1-identity-api, 2026-12-21)": "Round 3 (slice `wp1-identity-api-r3`, 2026-12-26)" — RT19's temp-TZPATH test, RT18's catch kept with its monkeypatch test and why (a listed zone with an unreadable host file), the negative-control results, F-m4 left (outside the round's file ownership; the default base has no query), "Linux not run here"; items 1-21 byte-identical
  - Why: STAGE-INPUT task (this slice's DECISIONS section; keep decision 20's wording); research §Implementation impact
  - Success: `git diff docs/DECISIONS.md` shows only added lines after item 21
  - Validation: `git -C C:/dev/af-wt/wp1-identity-api-r3 diff -- docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Stage the slice's files and run the full check
  - Commands: `git -C C:/dev/af-wt/wp1-identity-api-r3 add services/api/cotraining/http/fields.py services/api/tests/http/test_fields.py docs/DECISIONS.md`, then `node scripts/check.mjs --full` (from the worktree root); also `uv run --directory services/api ruff check`, `ruff format --check`, `mypy` if the full check fails early
- [ ] Step 5.2: Fix minor issues inline (ruff format, lint, mypy types in the new tests)
- [ ] Step 5.3: For anything beyond minor (a failure outside the owned files, compose smoke red for a reason unrelated to this round): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The new tests pass — Command: `uv run --directory services/api pytest tests/http/test_fields.py` — Traces to: RT18, RT19
- The RT19 test fails without the zone-list guard — Command: Step 3.1 (edit, pytest, `git checkout --`) — Traces to: RT19
- The RT18 test fails without the `OSError` catch — Command: Step 3.2 — Traces to: RT18
- The full check is green with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: STAGE-INPUT verification
- Items 1-21 of DECISIONS unchanged — Command: `git -C C:/dev/af-wt/wp1-identity-api-r3 diff -U0 -- docs/DECISIONS.md` shows no `-` line — Traces to: task (keep decision 20's wording)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- `test_fields.py` passes on Linux — How to verify: run `pytest tests/http/test_fields.py` on ubuntu-latest (CI) or a Linux host with pytest; not available in this session — Traces to: RT19 ("passes on Linux")

## Testing

No characterisation change: rounds 1 and 2's tests stay as they are and must stay green (Step 1.2 baseline). The new tests are the change: the temp-TZPATH test reproduces the Linux condition (a non-IANA TZif file that `ZoneInfo` loads) on any host, and the monkeypatch test reaches the `OSError` branch with a listed key. Suites: `pytest` through `check.mjs --full`. Negative controls: Steps 3.1 and 3.2, each red without the guard and green after `git checkout --`.

Why it was not caught: N/A - change; round 2's review found the gap (RT18, RT19), which this round closes.

## Falsifiable Verification

- Without the zone-list clause, a `posixrules` key on a temp TZPATH is accepted. Fails when: Step 3.1's run with the clause removed shows the `host_only` cases passing (then the test does not test the guard).
- The precondition holds: `ZoneInfo("posixrules")` loads from the temp TZPATH on Windows. Fails when: the precondition assert raises `ZoneInfoNotFoundError` (the test would then pass for the wrong reason, and stops on the assert instead).
- Without `OSError` in the except tuple, a loader error escapes. Fails when: Step 3.2 shows the `oserror` cases passing with `OSError` removed.
- The fixture leaves no trace. Fails when: `test_a_zone_is_accepted` or any later test fails only when run after the `host_only` tests (`pytest tests/http/test_fields.py -p no:randomly` order, then the whole suite in `check.mjs`).
- The round changes no other behaviour. Fails when: `git diff --stat` lists a file outside the three owned files and the changes log, or `fields.py`'s diff holds a non-comment line.

## Bug Class and Guard

N/A - change: no defect is fixed; the round adds tests to existing guards (the review's RT18/RT19 are test gaps, recorded in the findings log).

## Risks

- `git checkout -- fields.py` in Phase 3 would revert an earlier comment edit. — Mitigation: the comment edit (Step 4.1) comes after the controls (Phase 3).
- The temp TZPATH leaks into later tests (module-global state). — Mitigation: the fixture's teardown restores `TZPATH` and clears the cache; a failing assertion inside the test still runs fixture teardown.
- `IsADirectoryError` vs `PermissionError` differ by host. — Mitigation: the monkeypatch raises both explicitly, so the test does not depend on the host.
- mypy strict on the raising stub. — Mitigation: type it `def _raise(key: str) -> NoReturn`, or a class with `__init__(self, key: str) -> None` raising.
- `check.mjs --full` needs Docker for the compose smoke. — Mitigation: if Docker is down, record it and hand back; never mark the step `[x]` without the exit 0.

## Open Decisions (resolve before implementing)

- RT18: keep the catch with a monkeypatch test, or remove it — Recommended: keep and test (research Alternative A rejected: reachable for a listed zone with an unreadable host file). Impact if deferred: none; taken as the default and recorded in DECISIONS item 22, David may override.
- F-m4 — Recommended: leave it, recorded in item 22 (outside the round's file ownership, no effect on the default base). Impact if deferred: a configured base URL with other query pairs is re-encoded; David can ask for a small slice on `commands.py`.

## Out of Scope

- F-m4 (`_with_token` in `commands.py`) — Reason: outside this round's file ownership (task); the default base has no query.
- `services/api/cotraining/domain/`, `apps/` — Reason: forbidden by the task's file ownership.
- Any change to rounds 1-2 code or to DECISIONS items 1-21 — Reason: task ("keep everything else from rounds 1 and 2").
- A Linux pytest run — Reason: no Linux host with pytest here; CI ubuntu-latest runs it on David's side.
- Commit, push, CI or any cloud call — Reason: D6 bounds; the main session owns commits.
