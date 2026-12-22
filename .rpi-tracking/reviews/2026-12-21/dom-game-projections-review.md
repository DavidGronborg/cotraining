<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: review:dom-game-projections -->
# Review: dom-game-projections (XP, levels, reliability and badges as pure folds)

**Related plan:** .rpi-tracking/plans/2026-12-21/dom-game-projections-plan.md
**Changes log:** .rpi-tracking/changes/2026-12-21/dom-game-projections-changes.md
**Research:** .rpi-tracking/research/2026-12-21/dom-game-projections-research.md
**Reviewed at commit:** 4440ada24763377be1ebf872aafde8188deaa174 (slice staged, uncommitted; round 2 reviews the reworked tree)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Round 2. All five round-1 findings (F-M1 and F-m1 to F-m4) are fixed, and I verified each fix against the code and by re-running the checks. `level_for` now reads the exponent from its decimal text and returns at once for 1.3 (I ran it: 247 XP is level 2 and 246 is level 1). The streak run resets on a gap. All three folds settle conflicts through `game_facts.resolved`. Conflict tests run in both arrival orders. Non-default `Settings` tests and negative controls now cover reliability and badges. The round-2 team raised no BLOCK and no REQUEST_CHANGES. I fact-checked each of their SUGGEST items. Each holds only for configuration or inputs the system does not produce today, or it repeats coverage another test already gives, so I rated them below the report threshold and recorded them as notes for the wire-up slice and the integrator. Two member claims are dismissed because the landed state machine already prevents them (see Review team).

Repository: the external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/dom-game-projections`, branch `run/dom-game-projections`. Its rules come from its own `CLAUDE.md` and `services/api/AGENTS.md`. The rpi skills and `SKILLS.lock.json` were read in the platform. rpi-review v1.0.8 (1e94c1dec59a) and rpi-conventions v1.1.11 (e98bc35f780e), both the preloaded and the project copy, match the lock. The `Agent` tool is not available to this stage, so all five checks ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- None open. F-M1 (RT1 to RT4) was fixed in round 2; see Re-review 2.

### Minor

- None open. F-m1 to F-m4 (RT5 to RT7, RT11 to RT13, RT16) were fixed in round 2; see Re-review 2.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test score 0 pinned always (ran; team.lensFiles was empty because the lens globs do not match this repo's Python test paths, so the member reviewed the test files and their modules from team.files, which I accept); security dropped, reason: no critical path. I covered security myself in check #3: the slice holds no secret, network call, clock or random, and uses synthetic ids only.
Findings log: written

Round 1 rows RT1 to RT20 keep their text. Only their status changes: each one the round-2 rework fixed, and I verified, reads fixed. Round 2 rows start at RT21. No member raised a BLOCK. Every round-2 member item was a SUGGEST or a NOTE. I fact-checked each one against its line and re-cited the ones whose line numbers did not match the file (badges.py has 114 lines and test_game_xp.py 199). Severity changes, with reasons:
- Row RT23 (zero-context, raised as SUGGEST). The hang for a level exponent of zero or below, or a base of zero, is real. But `settings.py` holds code defaults only, with no override path, and none of the landed settings is range-checked either. Confidence 50, so NOTE.
- Row RT24 and RT38 (zero-context and second opinion B, raised as SUGGEST). The behaviour is real, but it needs an `as_of` in the past. The projection (BRIEF: a replay to the end of the log, shown on the profile and on invites) is computed at the latest instant, and no fact is ever later than that. Confidence 60, so NOTE.
- Row RT25 (zero-context, raised as SUGGEST). The state machine refuses Start before a session is due (`planned_session.py:441` for planned, `:450` for due). So only a start typed in by hand for a manual check-in could be early, and that check belongs to the mapper. Confidence 55, so NOTE.
- Row RT30 (test lens, raised as SUGGEST). The replay case is weak, but `test_game_xp.py:73` already pins the auto-approval rule with a fast verify. Confidence 50, so NOTE.

Dismissed: RT28. The owner cannot verify their own session (`planned_session.py:340`, refusal owner_cannot_verify).

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/xp.py:81 | level_for builds the exponent from a float, so a non-dyadic value such as 1.3 gives a denominator near 2 to the 52 and the power never completes
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/cotraining/domain/xp.py:81 | No test runs a non-default level exponent or base, so the float-to-Fraction hang for values like 1.4 goes unseen
- RT3 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/xp.py:81 | A non-dyadic level exponent gives a huge Fraction denominator and an enormous integer power; limit the denominator or document the constraint
- RT4 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/xp.py:81 | Float exponent to Fraction gives a huge denominator for values like 1.1; only bites when settings are overridden
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/badges.py:100 | The streak run counts sorted week keys without checking they are one week apart, so a missing week does not break the run
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/xp.py:170 | XP keeps the first entry and ignores missed facts while reliability and badges let the later fact win, so the projections can disagree
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/tests/domain/test_game_reliability.py:109 | No test covers one session id with both a verified and a missed fact in either arrival order
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/xp.py:91 | The match in the XP entry builder has no default case, so a new fact type would fail later with an opaque TypeError
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/test_settings.py:83 | The hard-coded key count 54 will conflict with the sibling slice at union; DECISIONS item 15 says it is resolved by hand
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/reliability.py:54 | A missed fact carries no rescue flag, so a missed rescue session would lower its owner's score; this rests on the mapper never emitting one
- RT11 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/domain/reliability.py:52 | The later-wins rule for a session with both verified and missed facts has no test, and the replay history holds no such conflict
- RT12 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/domain/xp.py:170 | Disagreeing week-closed facts for one week: XP credits the perfect week first-wins while badges keep the later fact; no test pins the rule
- RT13 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/domain/test_game_reliability.py:100 | Only AC-6.1 has a negative control; reliability and badge thresholds are never tested through a non-default Settings
- RT14 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_settings.py:83 | The key count is hard-coded to 54 and the sibling slice may add keys; union integration must recount
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/test_settings.py:83 | Key count 54 will conflict with the sibling slice at union; only the integrator needs to recount
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/xp.py:170 | A repeated week-closed fact is first-wins in XP but later-wins in the streak badge, so perfect-week XP and the streak can disagree
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/badges.py:81 | A verified rescue session also awards first verified session to its owner; consistent with DECISIONS but not stated for the badge
- RT18 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/settings.py:110 | necessity: reliability_scale may be unneeded; dismissed because the literal scan forbids 100 in the domain, so the setting is required
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/xp.py:117 | The fast-proof bonus is measured from the session start, a documented deviation from research decision 8; David confirms at the gate
- RT20 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/reliability.py:3 | The slow-verifier reliability penalty is not modelled; recorded as a known gap in DECISIONS item 6
- RT21 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/xp.py:122 | Round 2: the fast-proof bonus is measured from the session start, not the submit; documented as plan decision 8 and DECISIONS item 8
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/badges.py:107 | Round 2: the streak run also resets on a gap week with no closed fact; DECISIONS item 12 now states it
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/xp.py:91 | The level loop never ends for a level exponent of zero or below or a base of zero; settings are code defaults with no override, so a guard can wait for one
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/reliability.py:48 | The window filters on the slot start only, so a past as-of instant counts facts resolved after it; never seen when computed at the latest instant
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/xp.py:122 | The fast-proof test has no lower bound; the state machine refuses an early Start, so only a hand-entered manual check-in start could be early
- RT26 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/game_facts.py:130 | A later missed or failed fact takes back XP and badges already shown; the wire-up slice should treat them as recomputed views
- RT27 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/game_facts.py:116 | Nothing checks that fact instants are timezone-aware; one naive datetime from a mapper would raise inside every fold
- RT28 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/cotraining/domain/badges.py:87 | Self-verification would earn verification credit; dismissed because the session state machine refuses an owner verifying their own session
- RT29 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/test_settings.py:83 | Round 2: the hard-coded key count 54 needs a recount at the union merge with the sibling slice
- RT30 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_game_replay.py:57 | The replay auto-approval session is verified slowly, so it would earn no verification XP anyway; the unit test for auto-approval covers the rule
- RT31 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/domain/badges.py:87 | No test shows a verification later overturned by a missed fact stops counting toward the 50-verifications badge
- RT32 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/domain/game_facts.py:116 | The repr tie-break for distinct facts with the same instant and seq is deterministic but not pinned by a test
- RT33 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_game_xp.py:164 | Only the level exponent goes through a non-default Settings for XP; the other XP values rely on the literal scan
- RT34 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_settings.py:83 | Round 2 test lens: the union review should check the merged key count and expected rows
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/settings.py:99 | The game settings block reuses the existing reliability window key; expect an adjacent-hunk conflict with the sibling slice at landing
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/xp.py:86 | The exponent parses from its decimal text, including exponent notation; a very long decimal makes the integer powers large but still finite
- RT37 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/game_facts.py:116 | The ordering builds a set, so every fact type must stay hashable; a list field added by a future mapper would break it
- RT38 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/reliability.py:48 | Round 2: a session due in the window but resolved after the as-of instant still counts; filtering on the fact instant would make past scores consistent
- RT39 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/badges.py:105 | The streak badge counts closed weeks itself while the sibling slice has its own streak module; the two counts could drift until switched

## Lower-confidence notes (below report threshold)

Confidence 50–79. Recorded here, not filed as findings. (Below 50 is left out.)

- No default case in the `_entries` match — `services/api/cotraining/domain/xp.py:96` — Confidence: 60/100 — the fact union is closed and mypy strict passes (RT8).
- A missed rescue session would lower its owner's reliability — `services/api/cotraining/domain/reliability.py:55` — Confidence: 55/100 — only if the mapper emits such a fact (RT10).
- `level_for` hangs on a level exponent of zero or below, or a base of zero — `services/api/cotraining/domain/xp.py:91` — Confidence: 50/100 — needs a nonsensical code default; a positivity guard or a settings test fits the slice that adds setting overrides (RT23).
- Reliability for an `as_of` in the past reads facts resolved after it — `services/api/cotraining/domain/reliability.py:48` — Confidence: 60/100 — the projection is computed at the latest instant, so it never shows; filter on `fact.at` if a historical score is ever wanted (RT24, RT38).
- A hand-entered manual check-in start before the slot would earn the fast-proof bonus — `services/api/cotraining/domain/xp.py:122` — Confidence: 55/100 — the state machine refuses an early Start, so this is the mapper's input check (RT25).
- Replay auto-approval case does not bite — `services/api/tests/domain/test_game_replay.py:57` — Confidence: 50/100 — `test_game_xp.py:73` covers the rule (RT30).

## Documented Deviations (not findings)

- `ordered()` and, from round 2, `resolved()` live in `game_facts.py`, shared by the three folds. Rationale: one copy, one conflict rule (changes log §Additional or Deviating Changes).
- The fast-proof bonus is measured from `started_at`, not `submitted_at` (plan decision 8, DECISIONS item 8). Rationale: under D4 a session is submitted at its end. David should confirm this at the gate.
- The replay history holds 51 facts, not about 60, and adds hand-written reliability and badge expectations.
- `SessionPlannedFact` was dropped and `pact_id` added to the session facts (plan Step 3.1).
- Round 2 changed XP from keeping the first fact to letting the later fact win (review F-m2). DECISIONS item 13 records this.
- `services/api/AGENTS.md` was not updated: it is out of scope, outside the task's file ownership.

## Outstanding (not findings)

- The decisions taken unattended still need checking against the Brief. Pending David's reading of the W3 decisions section in `docs/DECISIONS.md` (changes log §Manual verification).
- The slow-verifier penalty gap (DECISIONS item 6). Pending David.

## Validation Re-run (if performed)

- `uv run pytest -q tests/domain/test_game_xp.py tests/domain/test_game_reliability.py tests/domain/test_game_badges.py tests/domain/test_game_replay.py tests/test_settings.py` (in `services/api`) — pass (166 tests; 142 in round 1)
- `uv run python -m tools.scan` — pass (`scan: clean (clock/random guard and literal scan)`)
- `timeout 20 uv run python -c` calling `level_for(247, Settings(level_exponent=1.3))` and `level_for(246, …)` — pass: printed 2 and 1 at once (the F-M1 fix; round 1 hung)
- `node scripts/check.mjs` (worktree root, slice staged) — pass (`check: all 14 steps ok (--fast)`, mobile 206 passed)
- The changes log records the round-2 negative controls: reliability_scale set to 99 gave 9 failures, and badge_streak_weeks set to 9 gave 8 failures; both were restored and `git diff --quiet` was clean. I did not repeat them.

Check notes, round 2. #1 Plan coverage: all 18 plan steps and the five rework rows are `[x]` in the changes log, each with its files. #2 Research fidelity: HEAD equals the research commit 4440ada, so no citation can have drifted. The one behaviour change (XP now lets the later fact win) is recorded as a deviation. #3 Conventions: the new code keeps the module shape (frozen, slotted, kw_only dataclasses, no clock and no random). The week step is `timedelta(weeks=1)`, which is scan-safe. #4 Validation: ruff, format, mypy, pytest, the scan and check.mjs all pass as recorded, and I re-ran pytest, the scan and check.mjs. #5 Scope: round 2 touched only four domain modules, three test files and DECISIONS. No landed domain module was edited.

## Re-review 2

### Re-review 2 status

✅ Complete

Round-1 work list, each verified:
- F-M1 (RT1 to RT4): `xp.py:86` builds the exponent with `Fraction(str(settings.level_exponent))`. `test_game_xp.py:161` pins hand-computed boundaries for 1.3 and 1.6, and I ran the 1.3 case.
- F-m1 (RT5): `badges.py:107` resets the run when two closed weeks are not one week apart. `test_game_badges.py:211` covers it.
- F-m2 (RT6, RT12, RT16): `game_facts.py:130` `resolved()` is read by `xp.py:173`, `reliability.py:45` and the badge fold. Each subject gets one rule.
- F-m3 (RT7, RT11): the conflict tests run in both arrival orders, at `test_game_reliability.py:118` and `:125`, `test_game_xp.py:180` and `:194`, and `test_game_badges.py:223` and `:230`.
- F-m4 (RT13): non-default `Settings` tests at `test_game_reliability.py:139` and `test_game_badges.py:241`, `:247` and `:252`, plus the recorded negative controls.

## Follow-Up Work

### Deferred from scope (planned)

- The app mapper from `domain_events` to the fact types, the projection tables and the replay command (AC-6.6). Source: plan §Out of Scope. It should also check aware datetimes (RT27) and hand-entered starts (RT25), and treat XP and badges as recomputed views (RT26).
- The slow-verifier penalty formula. Source: research §Potential Next Research.
- Switching the streak badge to the sibling slice's streak counter once both slices land. Source: plan decision 12 (RT39).

### Discovered during review (new)

- At union review, run `python -m tools.scan` with the sibling `dom-week-close-streak-verdict` merged in, because 30, 100 and 1.5 are new forbidden literals. Also recount the key count in `test_settings.py` and resolve the adjacent settings hunk (RT29, RT34, RT35). Reason: the two slices share files. Severity: Minor.
- When setting overrides are introduced, validate that `level_exponent` and `level_xp_base` are positive (RT23). Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
