<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: review:wp1-identity-api-r3 -->
# Review: wp1-identity-api round 3 (RT18, RT19)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-identity-api-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp1-identity-api-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-api-r3-research.md`
**Reviewed at commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563 plus the staged slice files
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0 (one REQUEST_CHANGES deferred, access-blocked: the Linux run, RT1)
- Minor: 1 (an option, no action required)

Both round-2 majors are closed. RT19: a temporary-TZPATH test fails on Windows without the zone-list guard. RT18: the `OSError` catch is kept with a reason, and a monkeypatched-loader test fails without it. I re-ran both negative controls in the worktree and they went red as recorded, then restored with `git checkout --` (blob hash of `fields.py` back to 9ea3f652 each time). The only open item is the Linux run of `test_fields.py`, which nobody can do in this session; CI ubuntu-latest is its first run.

Repository rules read: the worktree's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `docs/DECISIONS.md` (verification commands from the worktree's CLAUDE.md, never the platform's).

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

None.

### Major

- **F-M1 (RT1, deferred: access-blocked):** `test_fields.py` was not run on Linux, which the task asks to make sure of — `.rpi-tracking/changes/2026-12-26/wp1-identity-api-r3-changes.md:67` — Confidence: 90/100
  - Why: check 4 and the test lens. The changes log records it honestly as pending human verification and argues it from design. I checked that argument against the code: the fixture builds TZPATH only from `tmp_path` (absolute) and the TZif bytes from the pinned `tzdata` package (`services/api/tests/http/test_fields.py:66-72`), restores the saved tuple (`:77`, valid on Linux where TZPATH is the system paths), and the loader test patches the module's `ZoneInfo` (`:99`). Nothing host-specific remains, so I expect a Linux pass, but that is a belief, not a run.
  - Deferral: access-blocked. The session has no Linux pytest (the API image ships none) and the bounds forbid a cloud call, so the fix is a run on CI ubuntu-latest, which a push triggers: an A10 action that is David's.
  - Recommended action: before landing, or on the first CI run after the push, confirm `tests/http/test_fields.py` green on ubuntu-latest.

### Minor

- **F-m1 (RT14, option):** the loader test runs the same except path twice (`PermissionError`, `IsADirectoryError`) — `services/api/tests/http/test_fields.py:91` — Confidence: 85/100. Necessity option from second opinion B: one `OSError` case would give the same negative-control strength. The two cases name the two real errors the round-2 record cites (decision 20), so keeping them is defensible; no rework needed.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always); security dropped (no critical path)
Findings log: written

The test lens member got an empty `team.lensFiles` and reviewed the diff's code and test files anyway; I accept that, since the test lens is pinned. No member raised a BLOCK. I fact-checked each second-opinion claim against the code: every one holds. Three citations pointed two to five lines off their code (A's `:75` and `:81`, B's `:76`); the rows below carry the lines the claims are about (`:77`, `:86`, `:77`). The fidelity requirements I re-checked: item 22 sits at `docs/DECISIONS.md:283`, items 1 to 21 are untouched (`git diff -U0` adds one line, removes none), and the "Defaults set by the main session, not David's decision" wording sits in item 19 (`docs/DECISIONS.md:280`), which the task calls decision 20; the changes log records that numbering deviation, and the wording is kept either way.

- RT1 | REQUEST_CHANGES | deferred | access-blocked | af-reviewer | test | .rpi-tracking/changes/2026-12-26/wp1-identity-api-r3-changes.md:67 | The task asks that test_fields.py pass on Linux; it was argued from design, not run, because no Linux pytest exists in this session; CI ubuntu-latest is its first run
- RT2 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_fields.py:99 | The RT18 test reaches the catch only through a stub loader; it proves the conversion to 422, not that a real host raises, which the task allows
- RT3 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_fields.py:72 | The fixture resets process-wide TZPATH and restores it in finally; safe under serial pytest and xdist, would need care under a threaded runner
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/http/test_fields.py:17 | The comment above the refused keys still tells the directory-key OSError story in the past tense; those cases no longer reach the catch, the zone list refuses them first
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/http/test_fields.py:71 | The fixture changes process-wide zoneinfo state and puts it back in finally; nothing in the repo runs tests in threads
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:283 | Item 22 says Linux was not run and CI ubuntu-latest runs the new tests first; consistent with the changes log
- RT7 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/http/test_fields.py:58 | Linux was not run for the new tests; the fixture uses no host path, so CI ubuntu-latest should confirm it
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:283 | F-m4 left open because its file is outside this round's ownership, which the task's only-if-cheap wording allows
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/http/test_fields.py:77 | The restore with the saved tuple is a valid empty list on Windows and the system paths on Linux; tmp_path is absolute as reset_tzpath requires
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/http/test_fields.py:86 | The precondition assert shows the host-only keys load from the temporary path, so the guard test fails without the guard
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/fields.py:37 | The OSError catch is covered by the monkeypatched loader test and the reworded comment matches its real reachability
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/http/test_fields.py:77 | The fixture clears the ZoneInfo cache on both sides, so no cached zone from the temporary path leaks into later tests
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/fields.py:37 | The catch is reachable only for an unreadable host TZif file; the loader test makes it falsifiable, so keeping it is justified
- RT14 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/http/test_fields.py:91 | necessity: the two OSError subclasses exercise one code path twice; a single case would give the same negative-control strength

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, for the record only.

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- The defaults wording the task places in decision 20 sits in item 19 — Rationale: the task's numbering is off by one; the wording is kept byte for byte (changes log, Additional or Deviating Changes).
- `_HOST_ONLY` is a module constant shared by the fixture and the test — Rationale: one list, so the fixture writes exactly the keys the test checks.
- A malformed heredoc during the append — Rationale: a tooling slip with no effect on the tree; `git status` shows only the three slice files staged.

## Outstanding (not findings)

- The Linux run of `services/api/tests/http/test_fields.py` (RT1), pending on CI ubuntu-latest — from changes log, Manual verification (pending human).
- F-m4 (round-2 RT23): `_with_token` in `services/api/cotraining/app/identity/commands.py` still re-encodes the base URL's other query pairs; left by the task's only-if-cheap wording and the file ownership, recorded in item 22.

## Validation Re-run (if performed)

Run in `C:/dev/af-wt/wp1-identity-api-r3/services/api` on Windows:

- `uv run pytest tests/http/test_fields.py -p no:randomly` — pass (25)
- `uv run pytest tests/http/` twice, random order — pass both times
- `uv run ruff check`, `ruff format --check`, `mypy` on `fields.py` and `test_fields.py` — pass
- RT19 negative control: removed ` or value not in _iana_zones()` from `fields.py:33` — the three host-only cases failed; restored with `git checkout --`, blob 9ea3f652 again
- RT18 negative control: removed `OSError` from the except tuple at `fields.py:37`, ran `test_fields.py` and `test_auth_routes.py` — only the two loader cases failed; the America and Etc unit and HTTP 422 cases stayed green; restored with `git checkout --`, blob 9ea3f652 again
- `node scripts/check.mjs --full` — not re-run here (it binds the compose ports other worktrees of this wave may hold); the changes log records exit 0, all 20 steps, 1321 API tests

## Follow-Up Work

### Deferred from scope (planned)

- F-m4 `_with_token` query splicing — Source: research, Potential Next Research; a small slice owning `commands.py` and its test.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
