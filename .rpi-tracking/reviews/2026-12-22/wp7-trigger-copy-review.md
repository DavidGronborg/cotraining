<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: review:wp7-trigger-copy -->
# Review: wp7-trigger-copy (push copy catalogue and rotation function)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp7-trigger-copy-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp7-trigger-copy-changes.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp7-trigger-copy-research.md`
**Reviewed at commit:** 2064fd1348042c1a2cae59488b99a10dad612adf (worktree C:/dev/af-wt/wp7-trigger-copy, branch run/wp7-trigger-copy, slice files staged, working tree equal to the index)
**Review date:** 2026-12-22 (round 2)

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Round 2 closes round 1's work list. F-M1 (the Danish genitive) is fixed: both variants are reworded, a test refuses the placeholder followed by s or an apostrophe in Danish, and the genitive negative control is recorded. I rendered both variants with Thomas and Lars and they now read correctly. F-m1 to F-m3 are fixed as well: the name is normalised to one line, the inner mappings are read-only, and the render tests run over names ending in s, x or z. The chain is green on my re-run. Two Minor items remain, both test hygiene: an invisible zero-width character written literally in a test case, and no negative control for the round-2 render tests. Neither affects behaviour, and neither is worth a third round. They are listed under Follow-Up so they can be fixed when the slice lands or in W16.

External repository: the rules come from `C:/dev/cotraining/CLAUDE.md` (worktree copy) and the verification command is `node scripts/check.mjs`. The rpi skills and `SKILLS.lock.json` were read in the platform checkout. The `Agent` tool is not available to this role, so I ran all five checks in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None open. F-M1 (RT1, with RT10 and RT11) is fixed in round 2 and verified (see Re-review 2).

### Minor

- **F-m6 (RT16, RT17):** A test case holds a literal invisible U+200B before the name. See `services/api/tests/domain/test_push_copy.py:203`. Confidence: 100/100. I confirmed the bytes (342 200 213) with `od`. In source it looks identical to the plain-name case, so an editor or formatter can strip it silently and the case would then test nothing new. Fix: write it as the `\u200b` escape, as the `\x00` case beside it does.
- **F-m7 (RT19):** The round-2 tests `test_render_puts_the_name_on_one_line`, `test_render_collapses_inner_whitespace_and_control_characters` and `test_catalogue_is_read_only_inside` have no recorded negative control. See `services/api/tests/domain/test_push_copy.py:197`. Confidence: 85/100. The changes log records controls only for completeness and for the genitive. These properties are not among the task's acceptance criteria, which is why this stays Minor. Fix: revert `_one_line` to a plain strip, show the control-character cases fail, then restore.

Round 1's F-m1 (RT2), F-m2 (RT3) and F-m3 (RT4) are fixed. F-m4 and F-m5 (RT10, RT11) are closed by the F-M1 fix.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed), so the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran. Its lensFiles list was empty, but because the lens is pinned the member reviewed the test file anyway, re-ran it (32 cases passed) and returned two SUGGESTs. security was dropped (no critical path): the diff touches no secret, token or I/O.
Findings log: written

Round 2 fact-check notes. I checked the zero-context member's claims against the code. A frozen TriggerCopy is unhashable: `hash(CATALOGUE[Trigger.nudge])` raises `TypeError: unhashable type: 'dict'`. A ZWJ in a name becomes a space: Ali, ZWJ, Reza renders "Ali Reza sent you a nudge. Open chat.". The second loop of the genitive test does render each Danish variant twice (lines 191 to 194). variant() indexes the language directly. All of these hold, and all stay NOTE. Second opinion A's and B's length-bound notes match DECISIONS item 6, which hands the bound to W16 as round 1 asked. Second opinion B's necessity claim is dismissed: `render` is plan Step 2.4 (plan line 130), and the name normalisation was requested by this review's round-1 F-m1. The fidelity member did not re-run check.mjs; I did, and it passed. No member raised a BLOCK.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:160 | Danish genitive written as the partner placeholder plus s renders a misspelling for names ending in s, x or z, for example Thomass pas; reword to avoid the genitive and add a test
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:431 | render strips only the ends of the name; inner whitespace, control characters and length are not bounded, so a newline gives a two-line push and the length cap can be exceeded
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:81 | MappingProxyType wraps only the outer mappings; the inner per-language dicts of the labels and of every variants field stay mutable at runtime
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/tests/domain/test_push_copy.py:49 | render and length tests use only two well-formed names; no name ending in s, with inner whitespace or at a maximum length is tested
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:164 | da and en variants at the same index are independent texts, not translations; only placeholders are paired by index
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:91 | Danish labels Kald op and Se svaret read unidiomatically or ambiguously; already covered by the pending native read in DECISIONS item 8
- RT7 | SUGGEST | deferred | contract-change | af-crosscheck | second-opinion-a | services/api/cotraining/domain/push_copy.py:306 | Brief gives session_missed the action Rescue (partner) while both recipients get the same copy; per-recipient wording depends on the W16 recipient contract
- RT8 | SUGGEST | deferred | contract-change | af-crosscheck | second-opinion-a | services/api/cotraining/domain/push_copy.py:185 | SPEC 6A names the snap action with its window; W16 should bind the action to the window setting, not to the label text
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/push_copy.py:81 | action labels are language text; a W16 payload should carry the Action enum value, not the label
- RT10 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/push_copy.py:160 | same Danish genitive defect as RT1 in partner_due; fixed by the RT1 rework
- RT11 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/push_copy.py:280 | same Danish genitive defect as RT1 in slot_overdue; no test uses a name ending in s
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/push_copy.py:81 | the action label closes every body and W16 still maps the Action to a button or link, so the text may duplicate the button
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/push_copy.py:341 | necessity: week_recap sits beside view_week with near-identical Danish labels; defensible because the Brief lists them as separate actions
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:241 | the 120-character cap is this slice's conservative choice, not Apple's limit, recorded as such and left to the AC-7.5 device test
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/push_copy.py:11 | the Brief puts push copy in the i18n catalogue; the server-side domain placement is a documented deviation with its reason in DECISIONS item 1
- RT16 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/domain/test_push_copy.py:203 | a parametrize case holds a literal invisible zero-width space before the name; an editor can strip it silently, so write it as an escape
- RT17 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/domain/test_push_copy.py:203 | same invisible zero-width space literal as RT16, seen by the test lens; write it as an escape like the NUL case beside it
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/domain/test_push_copy.py:203 | same invisible zero-width space literal as RT16; an explicit escape makes the intent visible
- RT19 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/domain/test_push_copy.py:197 | the round-2 render normalisation and read-only tests have no recorded negative control; the log records controls only for completeness and the genitive
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:450 | the one-line normaliser turns every category C character into a space, including ZWJ and ZWNJ that belong in some names; deleting format characters would keep them intact
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:101 | TriggerCopy is a frozen dataclass but its read-only variants mapping makes hash raise TypeError; say so in the docstring or disable hashing explicitly
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:430 | variant raises KeyError for a language other than da or en; W16 must normalise the stored language before calling it
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/domain/test_push_copy.py:192 | the second loop of the genitive test walks both languages but always renders da, so each Danish variant is rendered twice; correct but redundant
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/push_copy.py:443 | render does not bound the name length, so the 120-character cap holds for names up to 12 characters; DECISIONS item 6 hands the bound to W16
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/push_copy.py:434 | name length bound left to W16 as recorded in DECISIONS item 6; not a defect
- RT26 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/push_copy.py:434 | necessity: render and the name normaliser go beyond the task; dismissed because render is plan Step 2.4 and the normaliser was this review's round-1 request
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:238 | the length bound is a recorded handoff to W16 in DECISIONS item 6, not a defect
- RT28 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:231 | the Brief puts copy in the i18n catalogue; the slice places it in the server domain module with the choice recorded
- RT29 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:238 | the fidelity member did not re-run the chain or the negative control; the lead re-ran the chain and it passed

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- English action as a one-word closing sentence ("View.", "React.", "Nudge.") reads terse as push text. See `services/api/cotraining/domain/push_copy.py:274`. Confidence: 55/100. This is a matter of taste: UX-SPEC 11 asks that the action name stay fixed, and this wording does keep it fixed.

## Documented Deviations (not findings)

- An extra test, `test_every_action_has_a_label_in_both_languages`. Rationale: Step 1.4 covers only the actions that some trigger actually uses (changes log, Additional or Deviating Changes).
- `render` normalises the name and the tests pin that behaviour. Rationale: Step 2.4, extended by round 1's F-m1 (changes log, Rework 2).
- A private `PARTNER` constant. Rationale: the placeholder is spelled in one place only (changes log).
- Placement under `domain/` rather than the Brief's i18n catalogue. Rationale: the push is server-built text (DECISIONS item 1, research Selected Approach).
- The name's length bound is left to W16 instead of truncating in `render`. Rationale: a bound is a rule, rules live in `settings.py`, and this slice may not edit it (DECISIONS item 6). Round 1's F-m1 allowed this option.

## Outstanding (not findings)

- David reads the 60 Danish variants for native Danish and tone. Source: changes log, Manual verification (pending human).
- The "Both" copy (plan_locked, session_missed, week_closed) needs a read as each partner. Source: changes log, Manual verification (pending human).
- The 120-character cap needs checking on a real lock screen. Source: changes log, Manual verification (pending human), owned by the AC-7.5 device test.
- Landing the slice in the cotraining repository is David's merge (A10, client-style repository).

## Validation Re-run (if performed)

Five checks, round 2:

1. Plan coverage: every plan step and the round-2 rework row are `[x]` in the changes log, and each maps to one of the three changed files. Pass.
2. Research fidelity: the review commit still equals the research commit (2064fd1), so citations cannot drift. The module keeps the Selected Approach. Pass.
3. Convention compliance: ruff, format and mypy are green inside the chain and the scan is clean. The Danish genitive is gone: grep finds the placeholder followed by s or an apostrophe only in two English variants (lines 171 and 290), where English writes it that way. Pass, apart from the F-m6 hygiene item.
4. Validation evidence: re-run below, green. Both negative controls are recorded with `git checkout --` restores. I did not re-run them because this stage may not edit source files.
5. Scope discipline: the staged diff is still three owned files (`docs/DECISIONS.md`, `push_copy.py`, `test_push_copy.py`). No settings, apps, identity or landed-domain edit, and nothing sends. Pass.

Commands:

- `uv run --directory services/api pytest tests/domain/test_push_copy.py -q`: pass (32 passed)
- `node scripts/check.mjs` with the three slice files staged: pass (`check: all 18 steps ok (--fast)`)
- `git diff --stat`: empty (the working tree equals the index)
- `render` probe: partner_due da index 1 with "Thomas" gives "Det er tid til, at Thomas træner. Giv et skub.", and slot_overdue da index 1 with "Lars" gives "Lars er forsinket til passet. Kald op." F-M1 is fixed.
- `hash(CATALOGUE[Trigger.nudge])` raises `TypeError` (RT21 confirmed). A name with a ZWJ renders with a space in its place (RT20 confirmed).

## Re-review 2

Round 1 work list: F-M1 fixed (verified by the render probe and the new genitive test with its negative control). F-m1 fixed: `render` puts the name on one line and refuses an empty result, and the length bound is recorded as W16's in DECISIONS item 6, which was one of the two options the finding offered. F-m2 fixed (inner `MappingProxyType`, asserted in `test_catalogue_is_read_only_inside`). F-m3 fixed (six synthetic names across every template). RT7 and RT8 stay deferred (contract-change, W16). The new round-2 findings are two Minor test-hygiene items (F-m6, F-m7) and NOTEs.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- The source of the rotation index, recipients, timing and the outbox go to W16 `wp7-triggers-nudges`. Source: plan, Out of Scope.
- Apple and Android text limits go to the AC-7.5 device test. Source: research, Potential Next Research.

### Discovered during review (new)

- F-m6 (RT16 to RT18): write the zero-width test case as an escape. Reason: an invisible literal can be stripped silently. Severity: Minor.
- F-m7 (RT19): a negative control for the render normalisation tests. Reason: no recorded proof that they can fail. Severity: Minor.
- W16 must bound the name length, normalise the stored language, and carry the Action enum value in payloads (RT9, RT22, RT24). Per-recipient session_missed copy and the snap window binding stay with W16 (RT7, RT8). Severity: Minor.
- The name normaliser could delete format characters such as ZWJ instead of spacing them, and TriggerCopy could disable hashing explicitly (RT20, RT21). Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
