<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp5-rescue-api-r2 | agent: plan:wp5-rescue-api-r2 -->
# Implementation Plan: wp5-rescue-api-r2 (round 2: `WeekResponse.rescues` optional in the contract, union F-C1)

**Research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-api-r2-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind`; round 1 is staged and unmerged, so no behaviour on main changes
Recurrence verdict: DOWN - the class "a contract field typed required by a schema default breaks client literals" goes down because a contract test pins `rescues` as not required and without a schema default, and decision 14 records the `Field(default_factory=list)` rule for later response fields

Paths are relative to the worktree `C:/dev/af-wt/wp5-rescue-api-r2` (repository `C:/dev/cotraining`, branch `run/wp5-rescue-api-r2`). `S/` = `services/api/`. Every command runs from the worktree root; git as `git -C C:/dev/af-wt/wp5-rescue-api-r2`. Commands come from the repository's `CLAUDE.md`, never the platform's.

## Overview

Make `WeekResponse.rescues` optional in the generated TypeScript client by declaring it with `Field(default_factory=list)` and regenerating the contracts, so main's `week()` mobile fixture type-checks, and change no other round 1 behaviour.

## Objectives

### User Requirements

- "The one thing to fix (union F-C1, Critical): round 1 adds `rescues: list[SessionResponse] = []` to the week response, and the regenerated client types it as required, so main's `week()` fixture in apps/mobile/lib/testing/fixtures.ts:161 ... fails `mobile typecheck` with TS2741." — Source: STAGE-INPUT task
- "Prefer making the field optional in the generated client type, as rescue_of already is (round 1's W7 decision 10 reasoning) ... record the choice as a new decision in the slice's own W7 section." — Source: STAGE-INPUT task
- "Only if that is not possible, add `rescues: []` to the fixture and record the out-of-list file as a deviation." — Source: STAGE-INPUT task (fallback; research shows the preferred fix is possible, so not used)
- "Change nothing else in round 1's behaviour; re-run round 1's negative controls." — Source: STAGE-INPUT task
- "docs/DECISIONS.md was resolved keep-both and services/api/AGENTS.md line 5 already carries both ... edits (union F-m1): keep both." — Source: STAGE-INPUT task
- "Verification: `node scripts/check.mjs --full` exits 0 with the slice staged ...; negative control for F-C1: make the field required again and see mobile typecheck fail against the week fixture; restore with git checkout --." — Source: STAGE-INPUT task
- Bounds (D6): synthetic only, no secrets, no cloud, no git remote, no push, camera, media, realtime or network I/O. — Source: STAGE-INPUT task

### Derived Objectives

- The schema for `WeekResponse.rescues` carries no `"default"` and stays out of `required`, so openapi-typescript emits `rescues?:` — Derived from: research §Research Questions (a schema `default` makes the generated property non-optional)
- The runtime response is unchanged: every week response still carries the list — Derived from: research §Selected Approach (`planning.py:224` always sets it)
- Decision 1's sentence "the generated client types it as always present" is amended to point at decision 14 — Derived from: research §Implementation impact
- A contract test pins the shape so a later edit back to `= []` fails pytest as well as mobile typecheck — Derived from: Recurrence verdict

## Root Cause and Fix

N/A - task kind is new (round 2 of an unmerged slice). For the record: the `= []` default puts `"default": []` in the schema (`packages/contracts/openapi.json:1355-1362`), and the generator types a defaulted property as present (`packages/contracts/src/schema.d.ts:1175-1179`); `Field(default_factory=list)` emits no schema default (research, pydantic run).

## Context

### Files this plan touches

- `services/api/cotraining/http/planning.py` — modify: line 157 declaration and the comment at lines 154-156
- `services/api/tests/test_openapi.py` — modify: add one contract test
- `packages/contracts/openapi.json` — regenerate (never hand-edit)
- `packages/contracts/src/schema.d.ts` — regenerate (never hand-edit)
- `docs/DECISIONS.md` — modify: decision 1's one clause and new decision 14 in "W7 decisions (slice wp5-rescue-api, 2026-12-27)"
- `apps/mobile/lib/testing/fixtures.ts` — read-only reference (lines 161-174, the `week()` literal); edited only in the fallback, which this plan does not expect to need
- `services/api/AGENTS.md` — read-only; line 5 and line 93 keep both slices' edits and do not state `rescues` as required, so no change
- `packages/contracts/AGENTS.md`, `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `apps/mobile/AGENTS.md` — read-only rules
- `C:/dev/cotraining/.rpi-tracking/reviews/2026-12-27/wf-wave-wp0-hosted-jobs-db-union-review.md` — read-only (F-C1, F-m1)
- `services/api/cotraining/domain/week_close.py`, `services/api/cotraining/app/checkin/tick.py` — patched temporarily by round 1's negative controls and restored; no net change

### Standards to follow

- `packages/contracts/AGENTS.md` Boundaries — generated files only through `npm run generate -w @cotraining/contracts`, committed with the change
- Repository `CLAUDE.md` Commands — install with `uv sync --project services/api` and `npm ci` before checks; verify with `node scripts/check.mjs --full`
- Round 1's W7 section convention — unattended choices are numbered decisions, David may override
- Memory "verify the verification step" — every negative-control patch is confirmed applied with `git diff --stat` before running, and the restore is confirmed clean

### External dependencies

- openapi-typescript (version pinned in the root lockfile) — its handling of a schema `default` is inferred from this repo's outputs, not its docs (research §External); rely on the regenerated diff
- pydantic v2 (pinned in `services/api/uv.lock`) — `Field(default_factory=...)` omits the schema default
- Docker with Compose — `check.mjs --full` starts compose postgres and the smoke

## Adjacent Code

- `services/api/cotraining/http/planning.py:127-130` — `SessionResponse.rescue_of: UUID | None = None`: already optional with no schema default; unchanged, it is the pattern
- `services/api/cotraining/http/planning.py:224` — `rescues=[session_response(r) for r in view.rescues]`: always sets the field, so the runtime body is unchanged; no edit
- `apps/mobile/lib/testing/fixtures.ts:161-174` — `week()` literal without `rescues`: type-checks once the field is optional; no edit
- `services/api/tests/http/test_rescue_routes.py` and `S/tests/http/test_planning_routes.py` — read response JSON, where `rescues` is still present; unchanged
- Other `"default"` fields in `openapi.json` (`:8, :317, :620, :848, :1226, :1259`) — same generator rule, not in this slice's scope (Out of Scope)

## Simplest Version Considered

The smallest change is the one-line declaration change plus regeneration. This plan adds three things: the comment above the field saying why it has no schema default (so the next editor does not "simplify" it back to `= []`), decision 14 with an amended decision 1 (the task asks for the decision record), and one contract test in `test_openapi.py` (the mechanism behind the DOWN verdict, so pytest fails before the mobile typecheck does). The fixture edit (`rescues: []`) is smaller still but edits a file outside ownership and leaves the parallel wp5-manual-checkin-mobile literals to fail after merge, so it is the fallback only.

## Implementation Checklist

### [ ] Phase 0: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain: `uv sync --project services/api` and `npm ci` at the worktree root
  - Why: task "Install what CLAUDE.md says before running checks"; research §Scope (no `node_modules` in the worktree)
  - Success: both commands exit 0; `node_modules/` exists
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Record the red baseline: `npm run typecheck -w @cotraining/mobile` with round 1 staged as is
  - Why: union F-C1; proves the failure exists before the fix
  - Success: exit non-zero with TS2741 naming `rescues` at `apps/mobile/lib/testing/fixtures.ts` (around line 161); recorded in the changes log
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 0.3: Confirm the index holds round 1 exactly and nothing is unstaged: `git -C <wt> status --short` shows only `A`/`M` in the first column for round 1's paths plus the untracked r2 research and this plan
  - Why: the negative controls restore from the index (`git checkout --`), so the starting index must be round 1
  - Success: no second-column `M` on any source path
  - Validation: `git -C C:/dev/af-wt/wp5-rescue-api-r2 status --short`

### [ ] Phase 1: The contract change

<!-- parallelizable: false -->

- [ ] Step 1.1: In `S/cotraining/http/planning.py:157` change `rescues: list[SessionResponse] = []` to `rescues: list[SessionResponse] = Field(default_factory=list)`; extend the comment at lines 154-156 with one sentence: no schema default on purpose, so the generated client types it optional, like `rescue_of` (decision 14). `Field` is already imported (`planning.py:19`)
  - Why: research §Selected Approach; task "Prefer making the field optional in the generated client type"
  - Success: the line reads `Field(default_factory=list)`; no other line of the class changes
  - Validation: `git -C C:/dev/af-wt/wp5-rescue-api-r2 diff -- services/api/cotraining/http/planning.py` shows only the field line and the comment
- [ ] Step 1.2: Regenerate the contracts: `npm run generate -w @cotraining/contracts`
  - Why: `packages/contracts/AGENTS.md` (generated, never hand-edited); research §Implementation impact
  - Success: `git diff -- packages/contracts` shows only the removal of `"default": []` under `WeekResponse.rescues` in `openapi.json` and, in `schema.d.ts`, `rescues` becoming `rescues?:` with its `@default []` comment line gone; nothing else. If the diff shows anything else, stop and record it (Phase 4, Step 4.4)
  - Validation: `git -C C:/dev/af-wt/wp5-rescue-api-r2 diff -- packages/contracts` and `npm run check -w @cotraining/contracts` exits 0
- [ ] Step 1.3: Add `test_week_rescues_is_optional_in_the_contract` to `S/tests/test_openapi.py`: load `json.loads(render())["components"]["schemas"]["WeekResponse"]`, assert `"rescues" in schema["properties"]`, `"rescues" not in schema.get("required", [])` and `"default" not in schema["properties"]["rescues"]`. Docstring names F-C1 and decision 14
  - Why: Recurrence verdict mechanism; research §Implementation impact ("a contract test ... would pin it")
  - Success: the test passes after Step 1.1; with the field reverted to `= []` it fails (Phase 3, Step 3.1)
  - Validation: `uv run --directory services/api pytest tests/test_openapi.py -q`

### [ ] Phase 2: Decisions record

<!-- parallelizable: false -->

- [ ] Step 2.1: In `docs/DECISIONS.md`, section "W7 decisions (slice wp5-rescue-api, 2026-12-27)", decision 1 (around line 561): replace the clause "the generated client types it as always present, which holds for every response, and no app reads a week response yet" with "it carries no schema default, so the generated client types it optional (decision 14); every response still carries it, and no app reads a week response yet". Touch nothing else in the file (keep-both resolution, F-m1)
  - Why: research §Implementation impact (decision 1's sentence is now wrong); task "keep both"
  - Success: `git diff -- docs/DECISIONS.md` shows one changed line in decision 1 plus Step 2.2's addition, nothing in other sections
  - Validation: `git -C C:/dev/af-wt/wp5-rescue-api-r2 diff -- docs/DECISIONS.md`
- [ ] Step 2.2: Append decision 14 after decision 13 in the same section: "**`rescues` is optional in the contract** (round 2, union review F-C1). `WeekResponse.rescues` is declared `Field(default_factory=list)`, not `= []`: a pydantic literal default writes `"default": []` into the schema, and the generator types a defaulted property as always present, so main's `week()` fixture and any `WeekResponse` literal built before this slice (wp5-manual-checkin-mobile builds them in parallel) failed `mobile typecheck` with TS2741. Without the schema default the client reads `rescues?:`, as `rescue_of` (decision 10); the server still sends the list on every week. `tests/test_openapi.py` pins it. The fallback, `rescues: []` in `apps/mobile/lib/testing/fixtures.ts`, was not used. A later response field that must not break existing client literals uses `default_factory` or `None`, never a literal default."
  - Why: task "record the choice as a new decision in the slice's own W7 section"
  - Success: decision 14 exists directly after 13 and before "## David's decisions"
  - Validation: `grep -n "^14\. \*\*\`rescues\` is optional" docs/DECISIONS.md` prints one line

### [ ] Phase 3: Negative controls

<!-- parallelizable: false -->

- [ ] Step 3.0: Stage the round 2 edits first: `git -C <wt> add services/api packages/contracts docs/DECISIONS.md`
  - Why: `git checkout --` restores from the index; unstaged, the F-C1 restore would bring back round 1's required field (round 1 plan Risk, Step 7.3)
  - Success: `git status --short` shows no second-column `M` on those paths
  - Validation: `git -C C:/dev/af-wt/wp5-rescue-api-r2 status --short -- services/api packages/contracts docs`
- [ ] Step 3.1: F-C1 control: in `S/cotraining/http/planning.py` put back `rescues: list[SessionResponse] = []`; confirm with `git diff --stat` (one file, one line); run `npm run generate -w @cotraining/contracts`; confirm `git diff --stat -- packages/contracts` shows both generated files changed; run `npm run typecheck -w @cotraining/mobile` and see it fail with TS2741 on `rescues` in `apps/mobile/lib/testing/fixtures.ts`; run `uv run --directory services/api pytest tests/test_openapi.py -q` and see the new test fail. Restore with `git checkout -- services/api/cotraining/http/planning.py packages/contracts/openapi.json packages/contracts/src/schema.d.ts` and confirm `git diff --stat` is empty and `grep -n "default_factory=list" services/api/cotraining/http/planning.py` finds the field
  - Why: task "negative control for F-C1: make the field required again and see mobile typecheck fail against the week fixture; restore with git checkout --"
  - Success: typecheck exits non-zero with TS2741, pytest reports one failure, then the tree is clean against the index
  - Validation: the commands in the step
- [ ] Step 3.2: Round 1 control 1 (two rescues in one week): in `S/cotraining/domain/week_close.py:57` change `rescues_used < settings.rescues_per_week` to `rescues_used <= settings.rescues_per_week`; confirm `git diff --stat` shows one line; run `uv run --directory services/api pytest tests/app/test_rescue_properties.py -x -q` and see it fail (round 1 saw `AssertionError: ('no_rescue_available', None)`); restore with `git checkout -- services/api/cotraining/domain/week_close.py`; confirm clean
  - Why: task "re-run round 1's negative controls"; round 1 changes log Phase 7
  - Success: the property test fails patched; diff empty after restore
  - Validation: the commands in the step
- [ ] Step 3.3: Round 1 control 2 (close before the window ends): in `S/cotraining/app/checkin/tick.py:413` change `rescue_deadlines=deadlines` to `rescue_deadlines=()`; confirm one line changed; run `uv run --directory services/api pytest tests/app/test_rescue_tick.py -q -k wait` and see it fail (round 1: `assert 'failed' == 'locked'`); restore with `git checkout -- services/api/cotraining/app/checkin/tick.py` (from the index); confirm diff empty and `rescue_deadlines=deadlines` present once
  - Why: task "re-run round 1's negative controls"
  - Success: the wait test fails patched; restored file equals the index
  - Validation: the commands in the step

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: With the slice staged (Step 3.0, re-run `git add` if anything changed since), make sure no compose project `cotraining` is up (`docker compose -f infra/compose.yaml ps`; if this run left one, `docker compose -f infra/compose.yaml down -v`, local only), then run `node scripts/check.mjs --full`
  - Why: task verification; round 1 Deviations 8 (`--full` refuses when compose is already up)
  - Success: exit 0, "check: all 20 steps ok (--full)", including mobile typecheck and the copy-catalogue test
  - Validation: `node scripts/check.mjs --full`
- [ ] Step 4.2: Confirm scope: `git -C <wt> status --short -- apps infra` is empty and `git -C <wt> diff --cached --stat 9a0a9e6 -- apps` is empty (no mobile file touched)
  - Why: task file ownership; fallback not used
  - Success: both empty
  - Validation: the commands in the step
- [ ] Step 4.3: Fix minor issues inline (ruff format, import order, line length) and re-run the affected check
- [ ] Step 4.4: For anything beyond minor (a regenerated diff wider than `rescues`, a typecheck failure not about `rescues`, an existing test that asserted `"default": []`): stop, document in the changes log, hand back to Review; use the fixture fallback only if Step 1.2's regeneration cannot make the field optional, and then record `apps/mobile/lib/testing/fixtures.ts` as an out-of-list deviation

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full check passes with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: task verification
- Mobile typecheck passes against main's `week()` fixture — Command: `npm run typecheck -w @cotraining/mobile` — Traces to: union F-C1
- The generated client is fresh — Command: `npm run check -w @cotraining/contracts` — Traces to: `packages/contracts/AGENTS.md`
- The contract pins `rescues` optional — Command: `uv run --directory services/api pytest tests/test_openapi.py -q` — Traces to: Recurrence verdict
- F-C1 negative control fails patched and restores clean — Command: Step 3.1 — Traces to: task negative control
- Round 1's two negative controls fail patched and restore clean — Command: Steps 3.2, 3.3 — Traces to: task "re-run round 1's negative controls"
- No file under `apps/` changed — Command: `git -C C:/dev/af-wt/wp5-rescue-api-r2 status --short -- apps` — Traces to: task file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Decision 14 and the amended decision 1 read correctly and the rest of `docs/DECISIONS.md` keeps both sides — How to verify: read the W7 wp5-rescue-api section and `git diff --cached 9a0a9e6 -- docs/DECISIONS.md` — Traces to: task "record the choice", F-m1
- After landing, wp5-manual-checkin-mobile's `WeekResponse` literals type-check without `rescues` — How to verify: union review of the wave that lands both — Traces to: task (parallel slice)

## Testing

Characterisation first: Step 0.2 records the red mobile typecheck (TS2741) on round 1 as staged, and the pytest pass count of the full check is compared with round 1's last run (1756 passed with the database); the only expected difference is +1 for the new contract test. Suites: the full `check.mjs --full` chain (secret scan, ruff, mypy, pytest with database, scan, contracts stale check, mobile lint, typecheck, test, copy-catalogue, web, compose smoke). New test: `test_week_rescues_is_optional_in_the_contract` in `S/tests/test_openapi.py`. Negative controls: Step 3.1 (F-C1: required field, mobile typecheck and the new test fail), Steps 3.2 and 3.3 (round 1's two), each confirmed applied before running and restored from the index after staging.

Why it was not caught: N/A - round 1 ran on a base without main's `week()` fixture; the union review on the merged tree caught it, as intended

## Falsifiable Verification

- Main's `week()` fixture type-checks with round 1's rescue contract. Fails when: `npm run typecheck -w @cotraining/mobile` reports TS2741 on `rescues`
- The generated client types `rescues` as optional. Fails when: `grep -n "rescues" packages/contracts/src/schema.d.ts` shows `rescues:` without `?` under `WeekResponse`
- The schema carries no default for `rescues` and does not require it. Fails when: `test_week_rescues_is_optional_in_the_contract` fails, or negative control 3.1 leaves it passing
- The runtime week response is unchanged. Fails when: any existing route test in `S/tests/http/` that reads `rescues` fails, or the pytest count drops below round 1's 1756 plus one
- Round 1's rules still hold. Fails when: negative control 3.2 or 3.3 passes instead of failing, or the full check fails
- The regeneration changed only `rescues`. Fails when: `git diff -- packages/contracts` (before staging) shows a line not about `WeekResponse.rescues`

## Bug Class and Guard

N/A - task kind is new; the guard for the class is still added (the contract test, Step 1.3) because it is the Recurrence verdict's mechanism.

## Risks

- The generator still emits `rescues` required without a default (the openapi-typescript rule is inferred, not documented) — Mitigation: Step 1.2 checks the regenerated `schema.d.ts`; if not `rescues?:`, stop (Step 4.4) and take the fixture fallback with a recorded deviation
- `git checkout --` in the F-C1 control restores round 1's required field — Mitigation: Step 3.0 stages round 2 first; Step 3.1 greps for `default_factory=list` after the restore
- mypy strict or ruff objects to `Field(default_factory=list)` — Mitigation: the pattern is plain pydantic v2 and `Field` is already imported; any lint fix is minor (Step 4.3)
- `--full` refuses because a compose stack is up — Mitigation: Step 4.1 checks and downs this run's local stack only
- The DECISIONS.md edit disturbs the keep-both resolution — Mitigation: Step 2.1 edits one clause; Step 2.1's diff check

## Open Decisions (resolve before implementing)

- Contract-side optional field versus fixture edit — Recommended: contract-side (`Field(default_factory=list)`, decision 14), taken unattended on the task's stated preference and the research; David may override. Impact if deferred: none, the fallback stays available in Step 4.4
- Where the pin test lives — Recommended: `S/tests/test_openapi.py` (the schema-dump tests), not the route tests, since it is a contract property. Impact if deferred: none

## Out of Scope

- Other response fields with a literal schema default (`openapi.json:8, :317, :620, :848, :1226, :1259`) — Reason: not part of F-C1 and changes unrelated client types (research Alternative B, Potential Next Research)
- Changing openapi-typescript options in `packages/contracts/scripts/generate.mjs` — Reason: widens the change to every defaulted field (research Alternative B)
- Any edit to `apps/mobile/` including `fixtures.ts` — Reason: ownership; fallback only (task)
- `services/api/AGENTS.md` — Reason: lines 5 and 93 already carry both slices' edits and say nothing about required-ness (task "keep both")
- Any other round 1 behaviour, migration 0007, routes or tick steps — Reason: task "Change nothing else in round 1's behaviour"
- Commit, push, merge, cloud, network — Reason: D6 bounds; the main session owns commits
