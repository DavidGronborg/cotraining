<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: plan:wp7-trigger-copy -->
# Implementation Plan: wp7-trigger-copy (push copy catalogue and rotation function)

**Research:** `.rpi-tracking/research/2026-12-22/wp7-trigger-copy-research.md`
**Date:** 2026-12-22
**Task kind:** change - STAGE-INPUT `taskKind`; new code implementing the copy half of AC-7.2 in a specified feature area
Recurrence verdict: DOWN - push copy that drifts from the copy rules (a trigger missing a language or a variant, a push without the partner or with two actions, mismatched placeholders) goes down because completeness and copy-rule tests in `node scripts/check.mjs` fail every later edit that breaks them

Repo: the external repository cotraining, worktree `C:/dev/af-wt/wp7-trigger-copy`, branch `run/wp7-trigger-copy`, research commit `2064fd1`. Every path below is relative to that worktree. Commands come from the repo's `CLAUDE.md` "Commands". Run unattended: every open decision below is resolved on its recommendation and logged; David may override any of them at the plan gate.

## Overview

Add a pure domain module `services/api/cotraining/domain/push_copy.py` holding a da/en push copy catalogue (three variants for each of 20 triggers, each with the `{partner}` placeholder and exactly one action label) and a deterministic rotation function, with tests and a DECISIONS section.

## Objectives

### User Requirements

- "for every trigger in the Brief's Notifications table as amended in section 6A, three rotated variants in Danish and in English, each naming the partner by a placeholder and carrying exactly one action" — Source: task; SPEC AC-7.2 (SPEC.md:198), BRIEF.md:335, 359.
- "a pure rotation function (deterministic from an injected index or seed, never the clock or random directly, AC-X4)" — Source: task.
- "tests: every trigger has exactly three variants in both languages, every variant has the partner placeholder and one action, placeholders match between languages, lengths fit iOS notification limits" — Source: task.
- "Place the catalogue where the architecture says server-sent push copy lives ... record the choice" — Source: task; research §Selected Approach.
- "Include the D8 manual check-in triggers if section 6A or the plan names any ...; if none are named, record that and add none" — Source: task; research §Evidence (none named).
- "a new `W15 early (slice wp7-trigger-copy, 2026-12-22)` section in docs/DECISIONS.md" — Source: task (file ownership).
- "`node scripts/check.mjs` exits 0 with this slice's files staged; negative control: remove one variant and show the completeness test fails, then restore" — Source: task (Verification).
- Bounds: synthetic only; no push sending, no PushSender, no secrets, no cloud, no git remote; no edit to `settings.py`, landed domain modules, `apps/` or identity code — Source: task (D6, file ownership).

### Derived Objectives

- Copy obeys UX-SPEC section 11: sentence case, no banned words, no emoji, no "capture", "media" or "content", no number constants, no chat body or URL — Derived from: research §Evidence (UX-SPEC.md:213-221, PATTERNS.md:94).
- The module contains no integer literal that equals a settings default (LIT001) and no clock or random import (scan) — Derived from: research §Evidence "Literal scan trap", scan.py:30-31.
- The trigger name `notify` stays free for `wp7-triggers-nudges` (W16) — Derived from: research §Selected Approach.

## Root Cause and Fix

N/A - change, not a bug: no defect is being fixed; the catalogue does not exist yet.

## Context

### Files this plan touches

- `services/api/cotraining/domain/push_copy.py` — add (the catalogue, the action table, `variant`, `render`)
- `services/api/tests/domain/test_push_copy.py` — add (the tests)
- `docs/DECISIONS.md` — modify: insert one section before `## David's decisions` (line 228 at research commit)
- `services/api/cotraining/domain/moment_draw.py` — read-only reference (module docstring and style)
- `services/api/tests/domain/test_moment_draw.py` — read-only reference (test style)
- `services/api/tools/scan.py`, `services/api/tools/scan_allowlist.py` — read-only reference (what the scan forbids)
- `services/api/cotraining/settings.py` — read-only reference (int defaults the literal scan matches; not edited)
- `services/api/pyproject.toml` — read-only reference (ruff line length 100, mypy strict covers tests)
- Platform, read-only: `delivery/cotraining/BRIEF.md:333-359`, `SPEC.md:195-202, 325-341`, `design/UX-SPEC.md:213-221`, `PATTERNS.md:93-98`, `prototypes/duo/index.html:650-667` (Danish labels "Start passet", "Godkend", "Snap nu", "Giv ... et skub")

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` (repo) — domain is pure: no I/O, no clock, no random, no framework import; test first; synthetic data; LF endings.
- `docs/DECISIONS.md` W2/W3 section style — heading, "Taken unattended on the plan's recommendation; David may override any of them." line, numbered decisions, negative controls recorded.
- UX-SPEC section 11 copy rules (above).

### External dependencies

- None new. Python 3.12 (`enum.StrEnum`, `typing.Literal`, `dataclasses`, `re` in tests), pytest, ruff, mypy already in `services/api/pyproject.toml`. Install in the fresh worktree with `uv sync --project services/api` and `npm ci` (CLAUDE.md "Commands"). `infra/verify.mjs` inside `check.mjs` needs the Bicep CLI.

## Adjacent Code

- `services/api/cotraining/domain/__init__.py` — package marker; not changed (other domain modules are imported by full path, not re-exported).
- `services/api/tools/scan.py:30-52` — scans `cotraining/domain` for banned modules and names and every int literal equal to a settings default; not changed: the new module is written to pass it (no `random`, `time`, `datetime.now`; no int literal; rotation uses `len(...)`).
- `services/api/cotraining/settings.py:63,69-70` — `nudges_per_day = 3`, `snaps_per_session_min = 2`, `snaps_per_session_max = 3`; not changed; the reason the module never writes `3` or `2`.
- `services/api/cotraining/app/` ports (a future `PushSender`) and `adapters/push` — not touched (D6, task bound); the W16 slice `wp7-triggers-nudges` will call `render` from its outbox.

## Simplest Version Considered

The smallest version is a dict `{trigger: {lang: (v1, v2, v3)}}` and `variant = lambda t, l, i: CATALOGUE[t][l][i % len(...)]` with a completeness test. This plan adds: a closed `Action` table with one label per language and a per-trigger action, because "exactly one action" is untestable without it; `render` substituting the first name, because the placeholder contract must be fixed in one place before W16 uses it; and copy-rule tests (banned words, emoji, length, distinctness, placeholder parity), because the task asks for placeholder and length tests and UX-SPEC section 11 binds every user string.

## Implementation Checklist

### [ ] Phase 0: Install

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain in the fresh worktree: `uv sync --project services/api`, then `npm ci` at the repo root.
  - Why: research §Selected Approach "Verification" (neither `.venv` nor `node_modules` exists in the worktree); CLAUDE.md "Commands".
  - Success: both exit 0; `git status --short` shows no tracked file changed (lockfiles untouched).
  - Validation: `git status --short`

### [ ] Phase 1: Tests first

<!-- parallelizable: false -->

- [ ] Step 1.1: Create `services/api/tests/domain/test_push_copy.py` with a module docstring citing AC-7.2, AC-X4 and the slice, importing `Action`, `CATALOGUE`, `Lang`, `Trigger`, `ACTION_LABELS`, `variant`, `render` from `cotraining.domain.push_copy`, and these module constants (test file only; tests are outside `cotraining/`, so literals are not scanned): `EXPECTED_TRIGGERS` (the 20 trigger values listed in Step 2.1, written out by hand), `VARIANTS_PER_LANG = 3`, `LANGS = ("da", "en")`, `BODY_MAX_CHARS = 120`, `LONG_NAME = "Maximilianne"` (synthetic, 12 characters), `BANNED_WORDS` (Submit, Apply, Next, Proceed, Finish, Yes, OK, Try again, Dismiss, Click here, Something went wrong, seamless, unlock, streamline), `BANNED_EN_TERMS` (capture, media, content).
  - Why: user requirement (tests); research §Selected Approach "Tests"; conventions "test first" (repo AGENTS.md).
  - Success: file exists; `pytest` fails at import because the module does not exist yet (the red run, recorded in the changes log).
  - Validation: `uv run --directory services/api pytest tests/domain/test_push_copy.py`
- [ ] Step 1.2: In the same file add `test_every_trigger_has_three_variants_in_both_languages`: `set(CATALOGUE) == set(Trigger) == EXPECTED_TRIGGERS`, and for every trigger and every lang in `LANGS`, `len(CATALOGUE[t].variants[lang]) == VARIANTS_PER_LANG`. This is the completeness test the negative control targets.
  - Why: user requirement "every trigger has exactly three variants in both languages"; AC-7.2.
  - Success: the test exists and is parametrised or loops over every trigger and both languages.
- [ ] Step 1.3: Add `test_every_variant_names_the_partner_once`: each template contains the substring `{partner}` exactly once.
  - Why: user requirement "each naming the partner by a placeholder"; BRIEF.md:335.
  - Success: test exists.
- [ ] Step 1.4: Add `test_every_variant_carries_its_one_action`: for each trigger, `CATALOGUE[t].action` is one `Action`; each variant in `lang` ends with `ACTION_LABELS[action][lang] + "."` and contains that label exactly once (case-sensitive count).
  - Why: user requirement "carrying exactly one action"; UX-SPEC.md:213 (action keeps its name through the flow); research A2.
  - Success: test exists.
- [ ] Step 1.5: Add `test_placeholders_match_between_languages`: with `re.findall(r"\{[^{}]*\}", text)`, for each trigger and index i, the placeholder list of da variant i equals that of en variant i and equals `["{partner}"]`; also no stray `{` or `}` outside that token.
  - Why: user requirement "placeholders match between languages"; PATTERNS.md:94 (first name only, no chat body, no URL).
  - Success: test exists.
- [ ] Step 1.6: Add `test_rendered_length_fits_lock_screen`: for every template, `len(render(t, lang, i, LONG_NAME)) <= BODY_MAX_CHARS`; the docstring states 120 is this slice's conservative cap, not Apple's published limit (research A1).
  - Why: user requirement "lengths fit iOS notification limits"; research A1.
  - Success: test exists.
- [ ] Step 1.7: Add `test_copy_rules`: per variant, no `BANNED_WORDS` entry as a whole word case-insensitively (regex `\b...\b`), en variants contain no `BANNED_EN_TERMS` word, no digit (`re.search(r"\d", text) is None`), no `http`, no codepoint at or above U+1F000 and none in U+2600 to U+27BF (emoji), first character is an uppercase letter or `{` (sentence case start); and the three variants of a trigger in a language are pairwise different.
  - Why: derived objective (UX-SPEC.md:215-221: banned list, camera words, no emoji, no number constants; distinct rotation).
  - Success: test exists.
- [ ] Step 1.8: Add `test_rotation_is_deterministic`: for a sample trigger and both langs, `variant(t, lang, 0..2)` are three different strings equal to the catalogue entries in order; `variant(t, lang, 3) == variant(t, lang, 0)`; `variant(t, lang, -1) == variant(t, lang, 2)`; repeated calls with the same arguments return the same value. Add `test_render_substitutes_the_partner`: `render(t, lang, i, "Mette")` contains `"Mette"` and no `{partner}`; `render` with an empty name raises `ValueError`.
  - Why: user requirement "pure rotation function (deterministic from an injected index)"; AC-X4.
  - Success: tests exist; the whole file runs red only because the module is missing.
  - Validation: `uv run --directory services/api pytest tests/domain/test_push_copy.py` (expected red, recorded)

### [ ] Phase 2: The catalogue module

<!-- parallelizable: false -->

- [ ] Step 2.1: Create `services/api/cotraining/domain/push_copy.py`: module docstring naming AC-7.2, AC-X4, cotraining-D6 and D8 (no manual check-in trigger named), "no sending: W16 `wp7-triggers-nudges` owns recipients, timing and the outbox"; `from __future__ import annotations`; `Lang = Literal["da", "en"]`; `class Trigger(StrEnum)` with exactly these 20 members (value = name): `plan_not_set`, `plan_locked`, `slot_starting`, `partner_due`, `session_started`, `snap_now`, `partner_live_snap`, `session_finished`, `verification_pending`, `proof_approved`, `proof_disputed`, `slot_overdue`, `day_ending`, `session_missed`, `rescue_expiring`, `week_closed`, `nudge`, `call_out`, `chat_message`, `reaction`; a comment on each naming its recipient from the tables (Self, Both, Partner, Verifier, Owner, Recipient).
  - Why: research §Selected Approach "Trigger keys (20)" (BRIEF.md:339-352 amended by SPEC.md:332-341); Open Decision 1.
  - Success: module imports; no `random`, `time`, `secrets`, `datetime` import; no int literal.
- [ ] Step 2.2: In the same module add `class Action(StrEnum)` and `ACTION_LABELS: Mapping[Action, Mapping[Lang, str]]` (a `MappingProxyType` or plain dict typed as `Mapping`) with exactly these 13 actions and labels (en / da): `plan_week` Plan week / Planlæg ugen; `view_week` View week / Se ugen; `start_session` Start session / Start passet; `nudge` Nudge / Giv et skub; `react` React / Reagér; `snap_now` Snap now / Snap nu; `verify` Verify / Godkend; `view` View / Se svaret; `call_out` Call out / Kald op; `prove_it` Prove it / Vis det; `rescue` Rescue / Red passet; `week_recap` Week recap / Se ugen samlet; `open_chat` Open chat / Åbn chatten.
  - Why: BRIEF.md:337-352 action column, SPEC.md:334-338 (Start session, React, Snap, Verify); UX-SPEC.md:213 ("Snap now stays Snap now"); Danish from `prototypes/duo/index.html:650-667` where it exists ("Start passet", "Godkend", "Snap nu", "skub"); Open Decisions 3 and 4.
  - Success: `set(ACTION_LABELS) == set(Action)` and every action has both langs (asserted in Step 1.4's test through use).
- [ ] Step 2.3: In the same module add `@dataclass(frozen=True, slots=True) class TriggerCopy` with `action: Action` and `variants: Mapping[Lang, tuple[str, str, str]]`, and `CATALOGUE: Mapping[Trigger, TriggerCopy]` with one entry per trigger and this action mapping: plan_not_set→plan_week; plan_locked→view_week; slot_starting→start_session; partner_due→nudge; session_started→react; snap_now→snap_now; partner_live_snap→react; session_finished→verify; verification_pending→verify; proof_approved→view; proof_disputed→view; slot_overdue→call_out; day_ending→prove_it; session_missed→rescue; rescue_expiring→rescue; week_closed→week_recap; nudge, call_out, chat_message, reaction→open_chat. Write three Danish and three English variants per trigger, synthetic copy only: each names `{partner}` once, closes with the action label and a full stop, uses no digit, no banned word, no emoji, reads correctly for every recipient the table names (Both: neutral to who receives it), never shames ("Nobody's fault" tone), and stays at or under 120 characters with a 12-character name. Danish written in Danish, not translated word for word.
  - Why: user requirement (three rotated variants, da and en); research §Selected Approach "Entry"; UX-SPEC.md:213-221.
  - Success: Steps 1.2 to 1.7 pass.
  - Validation: `uv run --directory services/api pytest tests/domain/test_push_copy.py`
- [ ] Step 2.4: In the same module add `variant(trigger: Trigger, lang: Lang, index: int) -> str` returning `options[index % len(options)]` where `options = CATALOGUE[trigger].variants[lang]`, docstring: "the caller supplies the index (W16: a per-user, per-trigger send count); no clock, no random". Add `render(trigger: Trigger, lang: Lang, index: int, partner_first_name: str) -> str` that raises `ValueError` on an empty or whitespace-only name and returns `variant(...).replace("{partner}", name.strip())`; export via `__all__`.
  - Why: user requirement "pure rotation function"; AC-X4; PATTERNS.md:94 (first name only); research §Selected Approach "Rotation".
  - Success: Step 1.8 tests pass; `python -m tools.scan` reports nothing for the module.
  - Validation: `uv run --directory services/api pytest tests/domain/test_push_copy.py` and `uv run --directory services/api python -m tools.scan`

### [ ] Phase 3: Decisions record

<!-- parallelizable: false -->

- [ ] Step 3.1: In `docs/DECISIONS.md`, insert `## W15 early (slice wp7-trigger-copy, 2026-12-22)` directly before `## David's decisions`, opening with "Taken unattended on the plan's recommendation; David may override any of them. Nothing was pushed, sent or deployed (D6): no PushSender, no outbox, no secret, no cloud call." and numbered decisions: (1) placement in `cotraining.domain.push_copy`, pure data plus a modulo, scanned for clock and random (AC-X4); not `app/` or `adapters/push` and not the mobile i18n catalogues, because the server builds the text-only push (PATTERNS 11); the name `notify` left to W16; (2) 20 triggers, with "Proof approved or disputed" split in two and "Nudge, call-out, comment, reaction" split in four, comment replaced by chat message (SPEC 6A); (3) the closed action table and its labels, "Open timeline" written "Open chat" because the timeline is the chat thread (SPEC 6A), and "View partner's week" written "View week" because the partner is already named in the body; (4) D8: no manual check-in trigger is named in SPEC 6A or the WAVE-PLAN, so none was added; `session_finished` serves a manual check-in too; (5) `{partner}` is the one placeholder, replaced by the first name only; no number in copy; (6) body only, no title (the OS shows the app name); 120 characters with a 12-character name is this slice's cap, not Apple's published limit, to be checked by the AC-7.5 device test; (7) rotation takes an injected index, the caller owns the counter; (8) the Danish copy awaits David's native read (DESIGN-DIRECTION Assumption 7); (9) no new settings key, `settings.py` unchanged; (10) the negative control and its result.
  - Why: user requirement (DECISIONS section, record the placement choice and the D8 result); research §Open Decisions.
  - Success: the heading appears exactly once and sits before `## David's decisions`.
  - Validation: `grep -n "^## " docs/DECISIONS.md`

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Run the targeted checks: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest tests/domain/test_push_copy.py`, `uv run --directory services/api python -m tools.scan`. Fix formatting with `ruff format` on the two new files only.
  - Success: each exits 0.
- [ ] Step 4.2: Stage the slice's three files only (`git add services/api/cotraining/domain/push_copy.py services/api/tests/domain/test_push_copy.py docs/DECISIONS.md`; staging, never commit), then run `node scripts/check.mjs`.
  - Why: task Verification (the secret scan reads the staged diff).
  - Success: exit 0; the changes log records the step summary.
  - Validation: `node scripts/check.mjs`
- [ ] Step 4.3: Negative control: delete the third English variant of `Trigger.week_closed` in the working tree (the file stays staged, so the index keeps the good copy), run `uv run --directory services/api pytest tests/domain/test_push_copy.py -k three_variants` and record that it fails naming `week_closed`; restore with `git checkout -- services/api/cotraining/domain/push_copy.py`; rerun the same command and record that it passes; `git diff --stat` shows no unstaged change. Deleting the element from the `tuple[str, str, str]` also makes mypy fail; record that as a second signal, the pytest failure is the required one.
  - Why: task Verification (negative control); memory "git checkout -- is the restore".
  - Success: red with the variant removed, green after restore, working tree equals index.
- [ ] Step 4.4: Fix minor issues inline (lint, format, a copy string over the cap or with a banned word). For anything beyond minor (a scan rule the module cannot meet, a check step failing outside this slice's files): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The completeness, placeholder, action, length, copy-rule and rotation tests pass — Command: `uv run --directory services/api pytest tests/domain/test_push_copy.py` — Traces to: user requirements (tests), AC-7.2, AC-X4
- The domain scan finds no clock, random or settings-equal literal in the module — Command: `uv run --directory services/api python -m tools.scan` — Traces to: AC-X4, research "Literal scan trap"
- The whole repo check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- The negative control fails then passes after restore — Command: `uv run --directory services/api pytest tests/domain/test_push_copy.py -k three_variants` (twice, around the deletion and `git checkout --`) — Traces to: task Verification
- Only the three owned files changed — Command: `git status --short` (expects the three paths and `.rpi-tracking/` only) — Traces to: task file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The Danish copy reads as native Danish and the tone is warm and never shaming — How to verify: David reads the 60 Danish variants in `push_copy.py` — Traces to: UX-SPEC.md:218-219, DESIGN-DIRECTION Assumption 7
- Copy for "Both" recipients (plan_locked, session_missed, week_closed) reads right for either partner — How to verify: a reviewer reads those nine variants per language as each partner — Traces to: BRIEF.md:338-350
- The 120-character cap holds on a real lock screen — How to verify: the AC-7.5 device test in `wp7-device-delivery` — Traces to: research A1

## Testing

Test first: Phase 1 writes the tests and records the red run (import error) before the module exists; no existing behaviour changes, so no characterisation test is needed (the module is new and nothing imports it). Suite: pytest `tests/domain/test_push_copy.py` inside the full `node scripts/check.mjs` chain, plus the domain scan. Negative control: Step 4.3 removes one variant and shows the completeness test fails, then restores. Synthetic data only: the names `Mette` and `Maximilianne` are synthetic.

Why it was not caught: N/A - change: no defect existed; the catalogue is new.

## Falsifiable Verification

- Every one of the 20 triggers has exactly three variants in da and in en. Fails when: `pytest -k three_variants` reports a trigger with fewer or more than three variants, or a trigger missing from the catalogue or from `EXPECTED_TRIGGERS`.
- Every variant names the partner exactly once by `{partner}` and the placeholders match between languages. Fails when: `test_every_variant_names_the_partner_once` or `test_placeholders_match_between_languages` fails naming a trigger and index.
- Every variant carries exactly one action, its trigger's label, at the end. Fails when: `test_every_variant_carries_its_one_action` reports a variant not ending with the label or containing it twice.
- Rotation is deterministic from the injected index and reads no clock or random. Fails when: `test_rotation_is_deterministic` fails, or `python -m tools.scan` reports a finding in `cotraining/domain/push_copy.py`.
- Rendered bodies fit the cap and obey the copy rules. Fails when: `test_rendered_length_fits_lock_screen` or `test_copy_rules` fails naming a variant.
- The slice is green in the repo's own chain. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - change, not a bug fix; the tests added here are the guard for the copy rules going forward.

## Risks

- `infra/verify.mjs` in `check.mjs` needs the Bicep CLI; without it the check fails outside this slice — Mitigation: check `bicep --version` or `az bicep version` first; if missing, record it in the changes log and hand back rather than skip the step (installing tooling globally is not this slice's call).
- A literal `3` or `2` in the module trips LIT001 — Mitigation: rotation uses `len(options)`; the `tuple[str, str, str]` type carries the count; Step 2.4 runs the scan.
- Danish labels are the agent's, not a native speaker's — Mitigation: Open Decision 3, DECISIONS item 8, manual criterion.
- Ruff `E501` (100) on long Danish strings — Mitigation: split strings with implicit concatenation inside parentheses; `ruff format` does not split strings, so write them split.
- The `Both` triggers' copy may read wrongly for one partner — Mitigation: neutral wording rule in Step 2.3 and a manual criterion; recipient-specific copy can come with W16.
- A false positive in the banned-word test (for example "next" in "next week") — Mitigation: the rule is intentional (UX-SPEC banned list is case-insensitive in effect); rewrite the copy, not the test.

## Open Decisions (resolve before implementing)

- Trigger granularity: 20 keys or 14 (one per table row) — Recommended: 20 (approved and disputed split; nudge, call-out, chat message, reaction split; comment replaced by chat message per SPEC 6A). Impact if deferred: none; taken unattended and recorded in DECISIONS item 2.
- D8 manual check-in copy — Recommended: none added; none is named in SPEC 6A or WAVE-PLAN (research §Evidence); a distinct no-photo `session_finished` set can come with `wp7-triggers-nudges` or `wp5-manual-checkin-api`. Impact if deferred: none.
- Native read of the Danish copy — Recommended: ship as written, recorded as awaiting David's read (DECISIONS item 8), no gate. Impact if deferred: Danish wording may change in a later copy pass; the tests keep the shape.
- Action labels where the brief's label does not fit a push body: "Open timeline" as "Open chat" / "Åbn chatten", "View partner's week" as "View week" / "Se ugen", "Call-out" as "Call out" / "Kald op" — Recommended: these labels. Impact if deferred: a label change is a one-line edit in `ACTION_LABELS` plus the variants that end with it.
- Title or body only; the length cap — Recommended: body only, 120 characters rendered with a 12-character synthetic name, recorded as this slice's cap (research A1). Impact if deferred: the AC-7.5 device test may tighten it.
- `services/api/AGENTS.md` mention of the new module — Recommended: no; the task's file ownership lists only the module, its tests and DECISIONS.md, and DECISIONS carries the record. Impact if deferred: W16 adds it when the outbox uses the module.

## Out of Scope

- Sending, the outbox, `PushSender`, `ExpoPushSender`, dedupe keys — Reason: D6 bound and task; W16 `wp7-triggers-nudges`.
- Timing, recipients, quiet hours, opt-outs, nudge and call-out limits (AC-7.1, AC-7.3, AC-7.4) — Reason: W16 owns them (WAVE-PLAN.md:166-168).
- The rotation index source (a counter or a hash of the dedupe key) — Reason: the caller decides (research §Potential Next Research).
- Mobile and web i18n catalogues, `apps/` — Reason: task forbids editing `apps/`; the push text is server-built.
- `settings.py`, `tools/scan_allowlist.py`, landed domain modules, identity code — Reason: task file ownership.
- Verifying Apple's and Google's real text limits — Reason: AC-7.5 device test (`wp7-device-delivery`).
- Any git remote, push, commit or cloud call — Reason: D6 bound; the main session owns commits.
