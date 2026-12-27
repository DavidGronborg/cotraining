<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-rescue-api-r2 | agent: review:wp5-rescue-api-r2 -->
# Review: wp5-rescue-api-r2 (round 2 of wp5-rescue-api, union F-C1, WeekResponse.rescues optional in the contract)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-rescue-api-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp5-rescue-api-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-api-r2-research.md`
**Reviewed at commit:** 9a0a9e628ef7e3985e5ba0020590f09f2a75dbd3 with round 1 and round 2 staged, uncommitted (worktree C:/dev/af-wt/wp5-rescue-api-r2, repository cotraining, branch run/wp5-rescue-api-r2)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Union F-C1 is fixed the preferred way, on the contract side. `WeekResponse.rescues` is declared `Field(default_factory=list)` (`services/api/cotraining/http/planning.py:158`). The regenerated schema has no default and does not list the field as required, so the client now reads `rescues?:` (`packages/contracts/src/schema.d.ts:1176`). Main's `week()` fixture type-checks unchanged, and no file under `apps/` was touched. I re-ran `node scripts/check.mjs --full` with the slice staged and it exits 0 on all 20 steps: pytest 1757 passed against the database, contracts ok, mobile typecheck ok, mobile tests 844/844. Only one Minor finding is open, an optional symmetric pin for `rescue_of`. It does not hold the slice back.

Run context, from the platform session root: this repository is external (STAGE-INPUT `repo` C:/dev/cotraining), so its commands come from its own `CLAUDE.md`. The skill texts were read in the platform: rpi-review is `v1.0.8 | 1e94c1dec59a`, and rpi-conventions is `v1.1.13 | 67c025802547` in both the project copy and the preloaded copy. Both match `SKILLS.lock.json`.

## Findings

Every reported finding has confidence of at least 80. Observations at 50 to 79 are in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- **F-m1 (RT4):** The contract test pins `WeekResponse.rescues` but not `SessionResponse.rescue_of`, which decision 10 relies on for the same optional shape. Evidence: `services/api/tests/test_openapi.py:33`; grep finds no `rescue_of` in that file. Confidence: 85/100.
  - Why: check #4 (validation coverage), raised by the zero-context reviewer and confirmed by me. This is a guard gap, not a defect. `rescue_of` is optional today (no schema default, not required), and the contracts check plus mobile typecheck would catch a regression, though only indirectly.
  - Recommended action: add a symmetric assertion for `SessionResponse.rescue_of` to the same test, either in the landing commit or in a later contract slice. This is an option, not a blocker.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, a different tier from the implementer, which is opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 0, pinned always); security dropped (no critical path). The test lens ran even though team.lensFiles was an empty list, because it is pinned. It reviewed team.files, as it says.
Findings log: written

The team raised no BLOCK, so nothing needed re-verifying at that level. I fact-checked every second-opinion claim against the code and dismissed none. A's and B's claims hold: `schema.d.ts:1176` is `rescues?:`, `planning.py:225` sets the list on every week, and the contracts check regenerates the client and byte-compares it. Two member citations were off by a line or two and are corrected below: fidelity's decision 1 is at `docs/DECISIONS.md:561`, not 559, and the test lens's decision 14 is at `:574`, not 576. The zero-context NOTE about skipped migration tests is resolved: under `check.mjs --full` (COTRAINING_REQUIRE_DB=1) the database tests ran and passed, 1757 in total.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/db/test_rescue_migration.py:1 | The migration test file is round 1 work listed in team.files; it carries no round 2 change and nothing wrong was found in it
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:561 | Decision 1 now says the rescues field is optional and points to decision 14, matching the generated client types
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_rescue_migration.py:42 | The six migration tests skip without a database; the lead ran check full with the database required and they passed within 1757
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/test_openapi.py:33 | necessity: the new contract test pins rescues as optional but not SessionResponse.rescue_of, which decision 10 relies on the same way
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:564 | Decisions 4 and 5 knowingly depart from SPEC wording on the offer recipient and the route; they are recorded for David to confirm
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_rescue_migration.py:33 | The schema does not enforce rescuer different from owner; only the app rule owner_cannot_rescue does, which is round 1 design
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/planning.py:158 | rescues uses default_factory so the schema has no default; the regenerated openapi.json matches render and schema.d.ts agrees
- RT8 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_openapi.py:33 | The new test pins the server schema only; the client side is guarded indirectly by main week fixture passing mobile typecheck
- RT9 | NOTE | confirmed | - | af-reviewer | test | docs/DECISIONS.md:574 | Decision 14 sets a general rule for later response fields, but no guard checks every response property for a literal default
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | packages/contracts/src/schema.d.ts:1176 | rescues is optional in the client while the server always sends it, so client code reading it must handle undefined
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/test_openapi.py:39 | The consumer side of F-C1 is caught by mobile typecheck against the week fixture; the lead re-ran check full and it passed
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/test_openapi.py:39 | The pin test covers the schema, not schema.d.ts; a regeneration drift is caught by the contracts stale check instead
- RT13 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:561 | Decision 1 says the field defaults to an empty list and also that it carries no schema default; accurate at runtime versus schema, but terse

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. These are recorded for reference and are not filed as findings. Anything below 50 is left out.

- Decision 1's two statements, "defaults to `[]`" and "carries no schema default", sit next to each other and could read as a contradiction. Both are true: the first is the runtime default, the second is the schema. Citation: `docs/DECISIONS.md:561`. Confidence: 60/100. It is wording only (RT13).
- Run 1 of the implementer's `check.mjs --full` hit two 5 s jest timeouts in wp8-streak-visuals' test files (`components/streak-motion.test.tsx`, `components/PactBand.test.tsx`). My run passed, 844/844. This may be a flake on main, outside this slice. Confidence: 55/100. It is the first recorded case.

## Documented Deviations (not findings)

- tsc reports the baseline and control error as TS2322, where the task expected TS2741. `week()` spreads `overrides` into the literal, and both errors name `rescues`. Rationale: from the changes log, §Additional or Deviating Changes.
- The field comment was extended in place rather than with a separate sentence. Rationale: wording only.
- `check.mjs --full` was run twice because of the unrelated jest timeouts above. Rationale: from the changes log. My independent run passed first time.
- No `delivery/<slug>/STATUS.json` was written. Rationale: the external repository has no `delivery/` folder. STAGE-INPUT `writes` for this review names no STATUS.json either, so this stage writes none.

## Outstanding (not findings)

- Manual check: decision 14 and the amended decision 1 read correctly, and the rest of `docs/DECISIONS.md` keeps both sides (F-m1). I read the section and the diff from 9a0a9e6: the only change is the slice's W7 section, added before "## David's decisions". David should still read it. Source: changes log §Manual verification.
- Manual check: once landed, wp5-manual-checkin-mobile's `WeekResponse` literals type-check without `rescues`. The union review of the wave that lands both slices covers this.
- Decisions 4 and 5 (offer to the partner only, and the route shape) depart from SPEC wording and are David's to confirm. They come from round 1 and are unchanged.

## Validation Re-run (if performed)

The commands ran in C:/dev/af-wt/wp5-rescue-api-r2 with the slice staged.

- `uv run --directory services/api pytest tests/test_openapi.py -q`: pass, 4 tests.
- `npm run check -w @cotraining/contracts`: pass ("committed client is current and type-checks").
- `npm run typecheck -w @cotraining/mobile`: pass, no errors against main's `week()` fixture.
- `node scripts/check.mjs --full`: pass, exit 0, "check: all 20 steps ok (--full)". Pytest 1757 passed with the database required, mobile tests 844/844 (59 suites), web lint, typecheck, test and build ok, compose smoke ok. The compose stack was taken down afterwards.
- `git status --short -- apps infra` and `git diff --cached --stat 9a0a9e6 -- apps infra`: both empty.
- Index comparison against round 1's worktree (`C:/dev/af-wt/wp5-rescue-api`): beyond round 1, round 2 changes only `planning.py` (the field line and two comment lines), `test_openapi.py` (the new test), `openapi.json` (one `"default": []` line removed) and `schema.d.ts` (`rescues?:`, with the `@default []` doc gone). The other differences in `docs/DECISIONS.md` and `services/api/AGENTS.md` come from main's merged slices (keep-both, F-m1).
- I did not re-run the negative controls myself. They need source edits outside this stage's writes. The changes log records all three failing when patched and restoring clean. Round 1's own staged tree, with the required field, is the F-C1 red baseline: the union review saw it fail mobile typecheck, and the implementer reproduced that in Step 0.2.

## Follow-Up Work

### Deferred from scope (planned)

- Other response fields with a literal schema default (`openapi.json` `"default": false` and `"default": 4` fields), which the generator types as required. Source: plan §Out of Scope and research §Potential Next Research.

### Discovered during review (new)

- A guard that checks every response schema property for a literal default, enforcing decision 14's general rule. Reason: RT9. Severity: Minor (note).
- Possible flake in main's mobile jest cold-start cases (`streak-motion.test.tsx`, `PactBand.test.tsx`). Reason: implementer run 1. Severity: note. Propose a fix slice if it happens a second time.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
