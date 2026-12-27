<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp5-rescue-api-r2 | agent: implement:wp5-rescue-api-r2 -->
# Changes: wp5-rescue-api-r2 (round 2: `WeekResponse.rescues` optional in the contract, union F-C1)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-rescue-api-r2-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT `autonomy: pause` is the workflow's gate policy, not a per-phase pause request)

Worktree `C:/dev/af-wt/wp5-rescue-api-r2` (repository `C:/dev/cotraining`, branch `run/wp5-rescue-api-r2`, base 9a0a9e6, round 1 staged). Commands come from the repository's `CLAUDE.md`.

## Summary

Round 1 declared `rescues: list[SessionResponse] = []` on `WeekResponse`. That literal default put `"default": []` into the OpenAPI schema, so openapi-typescript typed the field as required. As a result main's `week()` fixture (`apps/mobile/lib/testing/fixtures.ts`) failed `mobile typecheck` (union review F-C1). Round 2 declares the field `Field(default_factory=list)`. The schema loses the default and the generated client reads `rescues?:`, the same shape `rescue_of` has. The two generated contract files were regenerated, and the diff is only that field. A contract test pins the shape. `docs/DECISIONS.md` gets decision 14 in the slice's W7 section, and decision 1's clause is amended. The runtime response is unchanged, because the route still sets the list on every week. No mobile file was touched, so the fixture fallback was not used. `node scripts/check.mjs --full` exits 0 with the slice staged: 20/20 steps, 1757 pytest (round 1's 1756 plus the new test) and 844 mobile tests. The F-C1 negative control and round 1's two negative controls each fail when patched and restore clean.

## Changes

### Added

- `services/api/tests/test_openapi.py` (new test in an existing file): `test_week_rescues_is_optional_in_the_contract`. It asserts `rescues` is in `WeekResponse.properties`, is not in `required` and has no `default`.

### Modified

- `services/api/cotraining/http/planning.py`: `rescues: list[SessionResponse] = Field(default_factory=list)` (was `= []`). The comment above it explains why the field has no schema default (decision 14).
- `packages/contracts/openapi.json`: regenerated. The only change is that `"default": []` under `WeekResponse.rescues` is removed.
- `packages/contracts/src/schema.d.ts`: regenerated. The only change is `rescues?: components["schemas"]["SessionResponse"][];`, with the `@default []` doc line gone.
- `docs/DECISIONS.md`: in "W7 decisions (slice wp5-rescue-api, 2026-12-27)", one clause of decision 1 is amended ("it carries no schema default, so the generated client types it optional (decision 14); every response still carries it, ...") and decision 14 is added after 13. No other section changed, so the keep-both resolution (F-m1) holds.

### Removed

- None.

## Validation

### Phase 0: Install and characterise

- `uv sync --project services/api`: pass. `npm ci`: pass (npm audit notice only).
- `npm run typecheck -w @cotraining/mobile` on round 1 as staged: **fail, as expected (the red baseline)**. `lib/testing/fixtures.ts(162,3): error TS2322: Type '{ ... rescues?: ... }' is not assignable to type '{ ... }'`. tsc reports it as TS2322 rather than TS2741 because `week()` spreads `overrides` (a `Partial`) into the literal. The cause is the same: `rescues` is required.
- `git status --short`: only first-column `A`/`M` on round 1's paths, plus the untracked r2 research and plan. Nothing unstaged.

### Phase 1: The contract change

- `git diff -- services/api/cotraining/http/planning.py`: only the field line and the comment changed.
- `npm run generate -w @cotraining/contracts`: pass. The diff is exactly the `rescues` default removal in `openapi.json` and `rescues?:` in `schema.d.ts`.
- `npm run check -w @cotraining/contracts`: pass ("committed client is current and type-checks").
- `uv run --directory services/api pytest tests/test_openapi.py -q`: pass (4 passed).
- `ruff check` and `ruff format --check` on both edited Python files: pass.

### Phase 2: Decisions record

- `git diff -- docs/DECISIONS.md`: decision 1 has one changed line and one line was added (decision 14, contiguous after 13, before "## David's decisions").
- `grep -c '^14\. \*\*`rescues` is optional' docs/DECISIONS.md`: 1.

### Phase 3: Negative controls (after `git add services/api packages/contracts docs/DECISIONS.md`)

- F-C1 control: `planning.py` was set back to `= []`. `git diff --stat` showed one file, one line. `npm run generate` then changed both generated files (`openapi.json` +1, `schema.d.ts` +5/-2). `npm run typecheck -w @cotraining/mobile` **failed** with `lib/testing/fixtures.ts(162,3): error TS2322` on `rescues`. `pytest tests/test_openapi.py` **failed** on `test_week_rescues_is_optional_in_the_contract`. Restored with `git checkout -- services/api/cotraining/http/planning.py packages/contracts/openapi.json packages/contracts/src/schema.d.ts`. Afterwards `git diff --stat` was empty and `default_factory=list` was present at `planning.py:158`.
- Round 1 control 1: `domain/week_close.py:57` was changed from `<` to `<=` (one line). `pytest tests/app/test_rescue_properties.py -x -q` **failed** with `AssertionError: ('no_rescue_available', None)`, the same as round 1. Restored with `git checkout --`, and the diff was empty.
- Round 1 control 2: `app/checkin/tick.py:413` was changed from `rescue_deadlines=deadlines` to `rescue_deadlines=()` (one line). `pytest tests/app/test_rescue_tick.py -q -k wait` **failed** with `assert 'failed' == 'locked'`, the same as round 1. Restored with `git checkout --`. The diff was empty and `rescue_deadlines=deadlines` was present once.

### Phase 4: Project-wide validation

- `docker compose -f infra/compose.yaml ps`: no `cotraining` project was up beforehand. Other projects' containers ran, untouched.
- `node scripts/check.mjs --full`, run 1: **fail**, 1 step. `mobile test` had two jest 5 s timeouts on the first case of `components/streak-motion.test.tsx` and of `components/PactBand.test.tsx` (wp8-streak-visuals' files, which this slice does not touch). Every other step was ok: pytest 1757 passed, contracts ok, mobile typecheck ok.
- `npm test -w @cotraining/mobile` alone: pass (59 suites, 844 tests).
- `node scripts/check.mjs --full`, run 2: **pass**, exit 0, "check: all 20 steps ok (--full)". Pytest 1757 passed (round 1's 1756 + 1). Contracts ok, mobile typecheck ok, mobile tests 844/844, copy-catalogue tests ok, compose smoke ok. The compose stack was taken down by the check (`ps -q` empty afterwards).
- `git status --short -- apps infra`: empty. `git diff --cached --stat 9a0a9e6 -- apps`: empty. No mobile file changed.

### Manual verification (pending human)

- Decision 14 and the amended decision 1 read correctly, and the rest of `docs/DECISIONS.md` keeps both sides. How to verify: read the W7 wp5-rescue-api section and `git diff --cached 9a0a9e6 -- docs/DECISIONS.md`. Status: **pending human verification**.
- After landing, wp5-manual-checkin-mobile's `WeekResponse` literals type-check without `rescues`. How to verify: the union review of the wave that lands both. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | uv sync, npm ci |
| Step 0.2 | `[x]` | red baseline recorded (TS2322 at fixtures.ts:162, same cause as F-C1) |
| Step 0.3 | `[x]` | index holds round 1, nothing unstaged |
| Step 1.1 | `[x]` | `services/api/cotraining/http/planning.py` |
| Step 1.2 | `[x]` | `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` regenerated, diff only `rescues` |
| Step 1.3 | `[x]` | `services/api/tests/test_openapi.py` |
| Step 2.1 | `[x]` | `docs/DECISIONS.md` decision 1 clause |
| Step 2.2 | `[x]` | `docs/DECISIONS.md` decision 14 |
| Step 3.0 | `[x]` | round 2 staged before the controls |
| Step 3.1 | `[x]` | F-C1 control fails patched, restored clean |
| Step 3.2 | `[x]` | round 1 control 1 fails patched, restored clean |
| Step 3.3 | `[x]` | round 1 control 2 fails patched, restored clean |
| Step 4.1 | `[x]` | `check.mjs --full` exit 0 on run 2 (run 1: two unrelated jest timeouts, see Deviations) |
| Step 4.2 | `[x]` | no `apps/` or `infra/` change |
| Step 4.3 | `[x]` | nothing to fix (ruff clean) |
| Step 4.4 | `[x]` | nothing beyond minor; fallback not needed |

## Additional or Deviating Changes

- The baseline and control errors are reported as TS2322, where the task and plan expected TS2741.
  - Reason: `week()` builds the literal as `{ ..., ...overrides }`, and tsc then reports the missing required `rescues` as an assignability error (TS2322) on the whole object rather than TS2741. Both errors name `rescues`. The fix and the control behave as the plan predicted.
  - Trace: Steps 0.2 and 3.1.
- The comment above the field was extended in place (two lines) instead of with a separate sentence.
  - Reason: wording only. It says the same thing as Step 1.1's sentence.
  - Trace: Step 1.1.
- `check.mjs --full` was run twice.
  - Reason: run 1's only failure was two 5 s jest timeouts in wp8-streak-visuals' test files (the first case of each file, which looks like a cold start under load). The suite passed alone (844/844) and on run 2. This is noted for review as a possible flake in main's mobile tests, not fixed here, because it is outside this slice's ownership. Count: first case seen in this slice.
  - Trace: Step 4.1.
- `delivery/<slug>/STATUS.json` was not written.
  - Reason: the external repository has no `delivery/` folder, and STAGE-INPUT `writes` names no STATUS.json path (only `**`).
  - Trace: out-of-band (agent procedure step 6).

## Blockers

- None.

## Release Summary

Round 2 touches 5 files on top of round 1's staged diff: `services/api/cotraining/http/planning.py`, `services/api/tests/test_openapi.py`, `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` (both regenerated) and `docs/DECISIONS.md`, plus this log. All are staged except this log and the r2 research and plan. No database change: revision 0007 and the rest of round 1's behaviour are as round 1 left them. The OpenAPI contract changes in one way only: `WeekResponse.rescues` loses its schema default, so it becomes optional in the TypeScript client. That is backward compatible, and the server response is unchanged. No secrets, no cloud, no network and no remote. Nothing was committed or pushed; the main session owns the commit. Next: the review, then a union re-review with the wave's other slices.
