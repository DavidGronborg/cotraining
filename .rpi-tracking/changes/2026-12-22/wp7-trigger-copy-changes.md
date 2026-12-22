<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: implement:wp7-trigger-copy -->
# Changes: wp7-trigger-copy (push copy catalogue and rotation function)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp7-trigger-copy-plan.md`
**Implementation date:** 2026-12-22
**Cadence:** run-to-handoff (unattended, wf-wave; no pause-per-phase requested)

Repo: external repository cotraining, worktree `C:/dev/af-wt/wp7-trigger-copy`, branch `run/wp7-trigger-copy`, base `2064fd1`. Commands come from the repo's `CLAUDE.md`. The rpi skills and `SKILLS.lock.json` were read in the platform checkout; the provenance line names the skill text read there (v1.0.4, `fc18a1a671ed`, equal to the lock). The `Agent` tool is not available to this role; all work ran in this context. `fabrik-data` was not run: the slice changes no schema.

## Summary

Added a pure domain module `cotraining.domain.push_copy` holding the da/en push copy catalogue for the 20 triggers of the Brief's Notifications table as amended by SPEC section 6A: per trigger one action from a closed 13-action table and three variants per language, each naming the partner once by `{partner}` and ending with the action's label. `variant(trigger, lang, index)` rotates deterministically from an injected index (no clock, no random; AC-X4) and `render(...)` fills in the partner's first name. Nine tests (eleven cases) cover completeness, the placeholder, the one action, placeholder parity across languages, the 120-character cap, the UX-SPEC 11 copy rules and rotation. A `W15 early (slice wp7-trigger-copy, 2026-12-22)` section in `docs/DECISIONS.md` records placement, the trigger split, the labels, the D8 result (no manual check-in trigger named, none added) and the negative control. Nothing sends a push (D6).

Rework round 2 (review `.rpi-tracking/reviews/2026-12-22/wp7-trigger-copy-review.md`, Needs Rework, F-M1 plus F-m1 to F-m3): the two Danish variants that built a genitive on the placeholder (`{partner}s`, a misspelling for names such as Thomas or Lars) are reworded; `render` now puts the name on one line (control characters to spaces, whitespace collapsed, trimmed); the inner label and variant mappings are read-only; the render tests run over synthetic names ending in s, x or z, padded or with control characters, and a 12-character name. The name's length bound stays with W16 and is recorded in DECISIONS item 6, because a bound is a rule and `settings.py` is outside this slice. The suite is now 14 tests (32 cases); the chain is green.

## Changes

### Added

- `services/api/cotraining/domain/push_copy.py` — `Lang`, `Trigger` (20), `Action` (13), `ACTION_LABELS`, `TriggerCopy`, `CATALOGUE` (120 strings), `variant`, `render`.
- `services/api/tests/domain/test_push_copy.py` — completeness, partner placeholder, one action, action labels, placeholder parity, length cap, copy rules, rotation and render tests.

### Modified

- `services/api/cotraining/domain/push_copy.py` (round 2) — two Danish variants reworded (`partner_due` index 1, `slot_overdue` index 1); inner `ACTION_LABELS` dicts wrapped in `MappingProxyType`; `TriggerCopy.__post_init__` wraps `variants`; `render` normalises the name through a private `_one_line` (`unicodedata`, standard library).
- `services/api/tests/domain/test_push_copy.py` (round 2) — `S_NAMES`; `test_render_substitutes_the_partner` parametrised over six synthetic names and every template; new `test_danish_copy_never_builds_a_genitive_on_the_name`, `test_render_puts_the_name_on_one_line`, `test_render_collapses_inner_whitespace_and_control_characters`, `test_render_refuses_an_empty_name`, `test_catalogue_is_read_only_inside`.
- `docs/DECISIONS.md` (round 2) — items 5 and 6 extended (name normalisation, no genitive, length bound with W16); item 11 records the round.
- `docs/DECISIONS.md` — new section `## W15 early (slice wp7-trigger-copy, 2026-12-22)` (ten decisions) inserted before `## David's decisions`.

### Removed

- None.

## Validation

### Phase 0: Install

- `uv sync --project services/api` — pass
- `npm ci` — pass (audit notice only)
- `git status --short` — pass: only the untracked `.rpi-tracking/` plan and research; no tracked file or lockfile changed.

### Phase 1: Tests first

- `uv run --directory services/api pytest tests/domain/test_push_copy.py` — fail, as expected (red run): `ModuleNotFoundError: No module named 'cotraining.domain.push_copy'`, collection error.

### Phase 2: The catalogue module

- `uv run --directory services/api pytest tests/domain/test_push_copy.py` — pass (11 passed)
- `uv run --directory services/api python -m tools.scan` — pass (`scan: clean`)

### Phase 3: Decisions record

- `grep -n "^## " docs/DECISIONS.md` — pass: the heading appears once, at line 228, before `## David's decisions` (243).

### Phase 4: Project-wide validation

- `uv run --directory services/api ruff check` — fail once (E501, the test module docstring at 101 characters), shortened, then pass.
- `uv run --directory services/api ruff format --check` — pass (no reformat needed)
- `uv run --directory services/api mypy` — pass (84 source files)
- `git add services/api/cotraining/domain/push_copy.py services/api/tests/domain/test_push_copy.py docs/DECISIONS.md` (staged, not committed), then `node scripts/check.mjs` — pass, exit 0: `check: all 18 steps ok (--fast)` (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest 997 passed / 59 skipped (database tests, no compose Postgres), scan, contracts, mobile lint, mobile typecheck, mobile test 206 passed, web lint, web typecheck, web test, web build).
- Negative control: removed the third English variant of `Trigger.week_closed` in the working tree (index kept the good copy); `uv run --directory services/api pytest tests/domain/test_push_copy.py -k three_variants` — fail as required: `AssertionError: ('week_closed', 'en')`, `assert 2 == 3`, 1 failed. Second signal: `mypy` failed on `push_copy.py:349` (`tuple[str, str]` where `tuple[str, str, str]` expected). Restored with `git checkout -- services/api/cotraining/domain/push_copy.py`; the same pytest command — pass (1 passed); `git diff --stat` empty (working tree equals index).
- `git status --short` — pass: `M docs/DECISIONS.md`, `A services/api/cotraining/domain/push_copy.py`, `A services/api/tests/domain/test_push_copy.py`, plus untracked `.rpi-tracking/`.

### Rework round 2: validation

- `uv run --directory services/api pytest tests/domain/test_push_copy.py -q` — first run: collection error (a test literal lost its backslashes in a shell heredoc and held a real NUL byte); the block was rewritten from a file, then pass (32 cases).
- `uv run --directory services/api mypy` — fail once (two unused `type: ignore[index]` comments in the read-only test), removed, then pass (84 source files).
- `uv run --directory services/api ruff check` — pass; `ruff format --check` — pass (87 files); `python -m tools.scan` — pass (`scan: clean`).
- The two source files staged with `git add` before the controls, so `git checkout --` restores the round-2 text, not round 1's.
- Negative control (F-M1): `partner_due` da index 1 put back to `"Det er tid til {partner}s pas. Giv et skub."`; `pytest ... -k genitive` — fail as required (`assert '{partner}s' not in 'Det er tid ...Giv et skub.'`). Restored with `git checkout -- services/api/cotraining/domain/push_copy.py`.
- Negative control (completeness, repeated): the third English variant of `week_closed` removed; `pytest ... -k three_variants` — fail as required (`AssertionError: ('week_closed', 'en')`). Restored with `git checkout --`; the full file — pass (32 cases); `git diff --stat` empty.
- `git add` of the three slice files, then `node scripts/check.mjs` — pass: `check: all 18 steps ok (--fast)`.

### Manual verification (pending human)

- The Danish copy reads as native Danish and the tone is warm and never shaming — How to verify: David reads the 60 Danish variants in `services/api/cotraining/domain/push_copy.py` — Status: **pending human verification**
- Copy for "Both" recipients (`plan_locked`, `session_missed`, `week_closed`) reads right for either partner — How to verify: read those nine variants per language as each partner — Status: **pending human verification**
- The 120-character cap holds on a real lock screen — How to verify: the AC-7.5 device test in `wp7-device-delivery` — Status: **pending human verification**

## Rework 2

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `push_copy.py`, `test_push_copy.py`, `docs/DECISIONS.md` | `partner_due` da 1 is now "Det er tid til, at {partner} træner. Giv et skub."; `slot_overdue` da 1 is "{partner} er forsinket til passet. Kald op."; a test refuses `{partner}s` and `{partner}'` in Danish and renders every Danish variant with Thomas, Lars, Max and Inez. The English `{partner}'s` stays: English writes "Thomas's" |
| F-m1 (RT2) | `push_copy.py`, `test_push_copy.py`, `docs/DECISIONS.md` | `render` maps every Unicode control or format character (category C) to a space and collapses whitespace; no truncation: the bound is recorded in DECISIONS item 6 as W16's (a rule belongs in `settings.py`, outside this slice) |
| F-m2 (RT3) | `push_copy.py`, `test_push_copy.py` | inner mappings read-only; a test asserts the types and that assignment raises `TypeError` |
| F-m3 (RT4) | `test_push_copy.py` | render tests parametrised over six synthetic names (short, 12 characters, ending in s, x or z) across every template, plus padded and control-character names and empty-after-normalising names |
| F-m4, F-m5 (RT10, RT11) | — | the same defect as F-M1; closed by its fix |
| RT7, RT8 (deferred, contract-change) | — | not this round's work: W16's recipient and payload contract |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci`; no tracked file changed |
| Step 1.1 | `[x]` | `tests/domain/test_push_copy.py` created; red run recorded |
| Step 1.2 | `[x]` | `test_every_trigger_has_three_variants_in_both_languages` |
| Step 1.3 | `[x]` | `test_every_variant_names_the_partner_once` |
| Step 1.4 | `[x]` | `test_every_variant_carries_its_one_action` |
| Step 1.5 | `[x]` | `test_placeholders_match_between_languages` |
| Step 1.6 | `[x]` | `test_rendered_length_fits_lock_screen` |
| Step 1.7 | `[x]` | `test_copy_rules` |
| Step 1.8 | `[x]` | `test_rotation_is_deterministic`, `test_render_substitutes_the_partner` (both parametrised over da, en) |
| Step 1.8a (added) | `[x]` | `test_every_action_has_a_label_in_both_languages`; see Additional or Deviating Changes |
| Step 2.1 | `[x]` | `push_copy.py`: docstring, `Lang`, `Trigger` (20, recipients in comments) |
| Step 2.2 | `[x]` | `Action` (13) and `ACTION_LABELS` with the plan's labels |
| Step 2.3 | `[x]` | `TriggerCopy` and `CATALOGUE` with the plan's action mapping; 120 strings |
| Step 2.4 | `[x]` | `variant`, `render`, `__all__`; scan clean |
| Step 3.1 | `[x]` | `docs/DECISIONS.md` section, ten decisions |
| Step 4.1 | `[x]` | ruff, format, mypy, pytest, scan green (one E501 fixed) |
| Step 4.2 | `[x]` | three files staged; `node scripts/check.mjs` exit 0 |
| Step 4.3 | `[x]` | negative control red then green; tree equals index |
| Step 4.4 | `[x]` | only minor fix: E501 in the test docstring |
| Rework 2: F-M1, F-m1, F-m2, F-m3 (added) | `[x]` | see `## Rework 2` |

## Additional or Deviating Changes

- Added `test_every_action_has_a_label_in_both_languages` (`set(ACTION_LABELS) == set(Action)`, both languages, non-empty).
  - Reason: the plan's Step 2.2 says this is "asserted in Step 1.4's test through use", but use covers only actions some trigger declares; an explicit test closes that gap at no cost.
  - Trace: Step 2.2 / Step 1.4.
- `render` strips surrounding whitespace from the name before substituting, and the render test checks that a padded name renders like the bare one.
  - Reason: Step 2.4 refuses a whitespace-only name and substitutes `name.strip()`; the test pins that behaviour.
  - Trace: Step 2.4 / Step 1.8.
- The module holds a `PARTNER = "{partner}"` constant used by `render`.
  - Reason: one spelling of the placeholder inside the module; not exported.
  - Trace: Step 2.4.
- Nothing else. No variant uses "On my way" (6A replaced it with Start session). `services/api/AGENTS.md` was not edited (plan Open Decision 6: recommended no; DECISIONS item 1 carries the record).

## Blockers

None.

## Release Summary

Three files (unchanged by round 2): one new module (`services/api/cotraining/domain/push_copy.py`), one new test module (`services/api/tests/domain/test_push_copy.py`), one docs section (`docs/DECISIONS.md`). Staged in the worktree, not committed (the main session owns commits). No migration, no settings key, no dependency change, no route or contract change, no I/O: nothing sends a push and nothing imports the module yet; W16 `wp7-triggers-nudges` will call `render` from its outbox. Operator notes: the Danish copy awaits David's native read (DECISIONS item 8); the 120-character cap is provisional until the AC-7.5 device test. Landing this slice in the cotraining repository is a merge in a client-style repository with no remote; per CLAUDE.md (cotraining) merging is David's.
