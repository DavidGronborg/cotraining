<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: research:wp7-trigger-copy -->
# Research: wp7-trigger-copy (notification copy catalogue and rotation function)

**Commit:** 2064fd1348042c1a2cae59488b99a10dad612adf
**Branch:** run/wp7-trigger-copy
**Repo:** cotraining (external repository C:/dev/cotraining, worktree C:/dev/af-wt/wp7-trigger-copy)
**Date:** 2026-12-22

Slice `wp7-trigger-copy` (WAVE-PLAN W15, run early because it depends on nothing) adds the push copy catalogue: three rotated variants per trigger, in Danish and English, each naming the partner by a placeholder and carrying one action, plus a pure rotation function and tests (SPEC AC-7.2, E7-2). No sending, no outbox, no PushSender (D6). Platform paths below are under `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`. The repo has a CLAUDE.md, so build and check commands are taken from it (`node scripts/check.mjs`).

## Scope and Success Criteria

- Scope in: a pure module holding the catalogue and `variant` rotation, its tests, a `W15 early (slice wp7-trigger-copy, 2026-12-22)` section in `docs/DECISIONS.md`. Out: outbox, sender, schedule or quiet hours (`wp7-triggers-nudges`, W16), mobile i18n catalogues, `settings.py`, landed domain modules, `apps/`, identity code.
- Assumptions:
  - A1. The numbers 4096 bytes (APNs payload) and about 178 characters (lock-screen body) are from memory and not verified today; the plan should use a conservative named test constant (suggest body at most 120 characters, title at most 40) and record it as a choice, not as Apple's limit.
  - A2. "Exactly one action" is checkable only if each trigger declares its action; this research proposes a closed action table (see Selected Approach).
  - A3. Danish copy needs a native read (UX-SPEC.md:218 says so; DESIGN-DIRECTION Assumption 7 is open). The plan records that as an open item, not a blocker.
- Success criteria for this research:
  - the planner can start without re-investigating the trigger list, placement, placeholders or the literal-scan trap;
  - the approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` exited 2 (it hit a stale prunable worktree `C:/dev/af-wt/dom-game-projections`, not a git repository), so I ran the by-hand search the skill gives for a checkout without it, in the cotraining worktree: `git log --all -i -F --grep` and `-S` for `trigger-copy`, `trigger_copy`, `push_copy`, `notify` (only unrelated hits: `db12f7c` and `6c47a13`, "dom-time-rules: round 1", which mention notify in passing, plus nothing in code); `git branch -a --list "*trigger-copy*"` shows only this branch; `git worktree list` shows no other trigger-copy worktree; `git grep -i -l variants/notification -- services` finds only two test files that use the words for other things.
- Task kind: change - STAGE-INPUT `taskKind`; the catalogue is new code but it implements AC-7.2 for an existing, specified feature area, and the task asks me to confirm facts about the Brief's table.
- Premise: CONFIRMED - the task rests on four claims. (1) The Brief's Notifications table exists and section 6A amends it: BRIEF.md:333-357 lists 14 rows; SPEC.md:330-341 amends rows (Slot starting action Start session; Session started replaces On my way; Snap now and Partner live snap added; Session finished replaces Proof submitted). (2) Every notification names the partner and carries exactly one action: BRIEF.md:335, SPEC.md:198, UX-SPEC.md:220. (3) Three rotated variants per trigger in da and en: SPEC.md:198, BRIEF.md:359, PATTERNS.md:97. (4) No catalogue or rotation code exists yet: `git grep` above finds none, and `ls services/api/cotraining/domain` (17 modules at this commit) has no notify or copy module.

## Research Questions

1. Which triggers need copy (the full list, with recipient and action)?
2. Does section 6A or the plan name D8 manual check-in triggers?
3. Where does server-sent push copy live, and does the pure-domain rule fit?
4. How is the rotation made deterministic and scan-clean?
5. What do the tests assert, and which repo guards can trip the new code?
6. What copy rules bind the wording?

## Selected Approach

One pure module `services/api/cotraining/domain/push_copy.py` (not `app/`, not `adapters/`), holding frozen dataclasses and a catalogue constant keyed by trigger, with `variant(trigger, lang, index)` for rotation; tests in `services/api/tests/domain/test_push_copy.py`.

**Rationale:** The catalogue is static data plus a modulo; it does no I/O, reads no clock, draws no random and imports no framework, so it meets the domain rule (services/api/AGENTS.md "Boundaries"; ARCHITECTURE.md:79 lists quiet hours among the domain's pure rules, and PATTERNS.md:96-97 puts `domain.notify.schedule` in the domain with copy "from the da/en catalogues" in the next line). The mobile `lib/i18n` catalogues (ARCHITECTURE.md:71) are client-side; a push is text-only built by the server (PATTERNS.md:94, "payloads are text only"), so server-side copy is needed and the mobile catalogues cannot serve it. Placing it in the domain also lets `tools/scan.py` guard it against clock and random use for free (scan.py DOMAIN_ROOTS). No `domain.notify` module exists yet, so this slice does not name its file `notify.py`, to leave that name to `wp7-triggers-nudges`.

**Pattern reference:** `services/api/cotraining/domain/moment_draw.py:1-50` (module docstring naming AC and decisions, `from __future__ import annotations`, a local `Protocol` instead of importing `app`, `Settings` typed arguments); tests in `services/api/tests/domain/test_moment_draw.py:1-30` (docstring, synthetic data, no wall clock).

**Implementation impact (preview, not a plan):**

- new `services/api/cotraining/domain/push_copy.py`
- new `services/api/tests/domain/test_push_copy.py`
- `docs/DECISIONS.md`: new section `W15 early (slice wp7-trigger-copy, 2026-12-22)` after the W3 sections and before `David's decisions` (line 228); numbered items in the style of the W2 sections (DECISIONS.md:94-122).
- no change to `settings.py`, `tools/scan_allowlist.py`, `apps/`, existing domain modules, or `docs/` other than DECISIONS.md. A short mention in `services/api/AGENTS.md` is allowed by "docs ship with the code" but is outside the file ownership the task lists: leave it to the plan to decide, recommended no (the task's ownership list wins).

Shape proposed for the plan:

- Trigger keys (20), one per distinct message, from BRIEF.md:339-352 as amended by SPEC.md:332-341: `plan_not_set`, `plan_locked`, `slot_starting`, `partner_due`, `session_started`, `snap_now`, `partner_live_snap`, `session_finished`, `verification_pending`, `proof_approved`, `proof_disputed`, `slot_overdue`, `day_ending`, `session_missed`, `rescue_expiring`, `week_closed`, `nudge`, `call_out`, `chat_message`, `reaction`. Derivation: the 14 table rows, with "Proof approved or disputed" split in two (one variant set cannot read right for both outcomes), "Nudge, call-out, comment, reaction" split in four, and `comment` replaced by `chat_message` (SPEC.md:327 "comments is replaced by messages", 341 "A chat message pushes like ..."). Splits are an open decision below.
- Entry: `trigger`, `action` (a closed enum), `variants: {da: (v1, v2, v3), en: (v1, v2, v3)}`; each variant is one string with exactly one `{partner}` placeholder and exactly one action phrase. Using `len(variants)` rather than a literal 3 in the module: see Evidence, literal scan.
- Rotation: `variant(trigger, lang, index: int) -> str` returns `variants[index % len(variants)]`, a pure function of the injected integer; the caller (a later slice) supplies the index, for example a per-user, per-trigger send count. A second helper that derives an index from a string key is only needed if the caller has no counter; if added it must use `hashlib` (Python's `hash()` is salted per process) and is out of the minimum. Rendering: `render(text, partner_name)` replacing `{partner}`, with the first name only (PATTERNS.md:94).
- Tests (AC-7.2, AC-X4):
  - every trigger key in a hand-listed expected set (the test lists the 20 keys itself, so deleting a trigger also fails) has exactly three variants per language;
  - every variant contains `{partner}` exactly once and the trigger's action phrase exactly once and no other action phrase from the action table;
  - the set of placeholders of variant i in da equals that of variant i in en, and equals `{partner}` only (numbers are not constants in copy, UX-SPEC.md:221, so no `{minutes}`; the wording avoids numbers);
  - length cap per variant (A1);
  - the three variants of a trigger differ from one another in each language;
  - rotation: indexes 0,1,2 give distinct variants, index 3 wraps to index 0, negative index wraps, same inputs give same output;
  - copy rules (UX-SPEC.md:215-221): none of the banned words (Submit, Apply, Next, Proceed, Finish, Yes, OK, Try again, Dismiss, Click here, "Something went wrong", seamless, unlock, streamline), no emoji, no `capture`, `media`, `content` in en copy, sentence case start;
  - privacy: no placeholder other than `{partner}`, so no chat body, no URL (PATTERNS.md:94, UX-SPEC.md:220).
- Negative control (from the task): delete one variant from one trigger, show the completeness test fails, restore with `git checkout --`.
- Verification: `node scripts/check.mjs` with the slice files staged (CLAUDE.md "Commands"; the secret scan reads the staged diff). Install first in the fresh worktree: `uv sync --project services/api` and `npm ci` (neither `services/api/.venv` nor `node_modules` exists in the worktree today).

## Evidence

### Codebase

- BRIEF.md:333-357 (platform) — the 14-row Notifications table; rules at 354-359: quiet hours, dedupe, opt-outs, "Notification copy lives in the i18n catalogue, three variants per trigger, rotated."
- SPEC.md:330-341 — 6A amendments: Slot starting (action Start session), Session started (Partner, React), Snap now (Self, background, Snap), Partner live snap (Partner, React), Session finished (Partner, Verify); other rows "as in the brief"; chat messages push like nudges.
- SPEC.md:195-202 — AC-7.2 ("each push names the partner and carries exactly one action; copy has three rotated variants per trigger in Danish and English"); AC-7.3 sets which cannot be switched off, which is timing and is not this slice.
- D8 check-in triggers: SPEC.md has no "check-in" or "manual" in its notification text (grep on SPEC.md for check-in/manual returns only line 228, an unrelated "no manual database fix"); WAVE-PLAN.md:27 item 8 says the manual path has "No camera, media, push or realtime I/O"; `decisions/2026-12-21-1.md:8` names no push. Result: no D8 manual check-in trigger is named in 6A or the plan, so none is added. The existing `session_finished` ("Verify") already serves the partner when a manual check-in is submitted; whether it should read differently for a no-photo session is an open decision.
- PATTERNS.md:93-98 (section 11) — outbox dedupe key; "Payloads are text only: the partner's first name at most, no chat body, no snap, no URL"; quiet hours as `domain.notify.schedule`; copy from `da`/`en` catalogues, three rotated variants.
- UX-SPEC.md:213-221 (section 11 Copy guidelines) — sentence case; action names stay fixed across key, push and confirmation ("Start session", "Snap now"); canonical and banned lists; no emoji; "Danish is written natively" with a native read open; "Partner named in every push and one action each"; numbers never constants in copy.
- design/ARCHITECTURE.md:79-83 (platform) — domain vs app vs `adapters.push` split; `PushSender` is an app port and `ExpoPushSender` an adapter, so neither is touched here.
- `services/api/AGENTS.md` (worktree) "Boundaries" — domain: pure, no I/O, no clock, no random, no framework; D6: no push code before C1 to C4 close. A copy table is not push code (nothing sends), consistent with the task's bound; the plan states this in DECISIONS.
- `services/api/tools/scan.py:30-31,41-52` — domain roots `cotraining/domain` and `domain`; banned modules `random`, `secrets`, `time`; `LITERAL_EXEMPT` only `settings.py`.
- Literal scan trap: `services/api/cotraining/settings.py:63,69-70` — `nudges_per_day = 3`, `snaps_per_session_min = 2`, `snaps_per_session_max = 3`. `scan.py` code LIT001 fails any int equal to a settings default under `cotraining/` outside settings.py; `tools/scan_allowlist.py` allows only 0, 1, -1 and one openapi site. A literal `3` or `2` in the new module (for example `index % 3`, or a length check) fails the chain. Use `len(...)`. Tests are outside `cotraining/`, so a `3` in the test is not scanned; `ruff` and `mypy` do cover tests (`pyproject.toml:32-46`, mypy `files` includes tests).
- `services/api/pyproject.toml:32-41` — ruff line length 100, rules E F W I B UP S; `S101` ignored in tests; Danish letters in string literals are fine for these rules.
- `docs/DECISIONS.md:94-122,178-191` — the section pattern to mirror: heading `## W2 decisions (slice <slug>, <date>)`, a line "Taken unattended on the plan's recommendation; David may override any of them. Nothing was pushed or deployed ...", then numbered decisions, negative controls recorded. The requested heading is `W15 early (slice wp7-trigger-copy, 2026-12-22)`. D8 text at DECISIONS.md:189 and 197.
- `delivery/cotraining/build/WAVE-PLAN.md:166-168` — `wp7-trigger-copy`, W15, "Three rotated variants per trigger, da/en", Depends on none, Parallel-safe yes; `wp7-triggers-nudges` (W16) owns the full trigger table, quiet hours wiring, nudges and call-outs, so this slice must not compute schedule, rate limits or recipients.
- `git grep` and `git log --all` — no prior copy or rotation code (see Start Gates).

### External

- None used. The APNs and lock-screen limits are not claimed as facts (A1).

### Conventions Observed

- Pure domain module with an AC-citing docstring and `from __future__ import annotations` — `domain/moment_draw.py:1-20`.
- Local Protocol or plain types rather than importing `cotraining.app` — `domain/moment_draw.py:20-25`, DECISIONS.md:119 (decision 6).
- Test first, synthetic data, tests under `tests/domain/` — `AGENTS.md` (repo) Conventions; `tests/domain/test_moment_draw.py:1-5`. The implementer records the red run in the changes log.
- Negative controls recorded in DECISIONS — DECISIONS.md:191.
- LF line endings (`.gitattributes`).

## Alternatives Evaluated

### Alternative A: catalogue under `cotraining/app/` or `cotraining/adapters/push/`

- Summary: treat copy as a push concern next to `PushSender`.
- Pros: keeps `domain` to rules only.
- Cons: `adapters.push` is the Expo adapter (ARCHITECTURE.md:83) and `app` holds handlers and ports (:79); neither is a home for static data; they lose the AC-X4 scan.
- Rejected because: the module is pure and PATTERNS.md:96-97 already keeps notify logic and copy in the domain's reach.

### Alternative B: JSON or YAML catalogue files read at import

- Summary: `copy/da.json`, `copy/en.json`.
- Pros: translators edit data not code.
- Cons: file I/O at import (domain purity), no mypy typing, a new loader and packaging path in the single image, and a native-read reviewer is one person who can read Python.
- Rejected because: breaks "no I/O" in the domain and adds a build concern for no gain.

### Alternative C: reuse the mobile i18n catalogues

- Summary: one catalogue in `packages/` shared by app and server.
- Pros: one source of strings.
- Cons: the mobile catalogues do not exist yet (`apps/mobile` only has the W1a shell), the task forbids editing `apps/`, and the push is sent when the app is not running, so the server needs the text.
- Rejected because: out of file ownership, and no shared-package exists.

### Alternative D: one trigger key per Brief table row (14 keys, not 20)

- Summary: follow the table literally.
- Pros: fewer keys, a literal match to AC-7.2's "every trigger in Brief: Notifications".
- Cons: a "Proof approved or disputed" variant set must read right for both outcomes and a four-way row ("Nudge, call-out, comment, reaction") cannot name the partner's act honestly in three variants.
- Rejected because: weaker copy; but this is the planner's and David's call (open decision 1) since either satisfies the completeness test.

## Open Decisions for the User

- Trigger granularity — options: 20 keys (recommended: approved and disputed split, nudge, call-out, chat message and reaction split) or 14 keys (one per table row). Recommendation: 20; record it in DECISIONS.
- D8 manual check-in copy — none is named in SPEC 6A or the plan, so none is added (task rule). Option for later: a distinct `session_finished` set for a no-photo session. Recommendation: none now; revisit in `wp7-triggers-nudges` or `wp5-manual-checkin-api`.
- Native read of the Danish copy — UX-SPEC.md:218 and DESIGN-DIRECTION Assumption 7 leave it open. Recommendation: ship the Danish as written, mark it in DECISIONS as awaiting David's read; no gate.
- Length cap — A1. Recommendation: 40 characters title (if titles are added; recommend body-only in this slice) and 120 characters body, named constants in the test file, recorded as a choice. Whether a title exists at all (the table has only a body-level action) is left to the plan; recommended: body only, the app name is the OS title.
- Placement of the `{partner}` token — placeholder syntax `{partner}` (recommended; matches i18next-style `{{partner}}` in spirit but single braces keep Python `str.replace` simple). The plan may choose, but the tests must match.

## Potential Next Research

- Index source for rotation (per-user per-trigger counter vs a hash of the dedupe key) — Reason: the caller is the outbox in `wp7-triggers-nudges`, which decides. Reference: PATTERNS.md:95 dedupe key `<trigger>:<entity_id>`, SPEC.md:197.
- Apple and Android push text limits and truncation — Reason: A1 is unverified; AC-7.5's device test (`wp7-device-delivery`, WAVE-PLAN.md:150) records what the platforms show. Reference: SPEC.md:201.
- Retiring `{partner}` for first name only versus display name — Reason: PATTERNS.md:94 says "first name at most"; the user model owns what a first name is. Reference: PATTERNS.md:94.
