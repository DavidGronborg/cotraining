<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp3-mobile-plan-r2 | agent: implement:wp3-mobile-plan-r2 -->
# Changes: wp3-mobile-plan-r2 (rework round 2: the W7a union review's F-C1 and F-m)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp3-mobile-plan-r2-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, `/wf-wave`)

Procedure: rpi-implement 1.0.4 (fc18a1a671ed) and rpi-conventions 1.1.13 (67c025802547), read from the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); both equal `SKILLS.lock.json`. fabrik-data was not run: no schema changed. Commands come from this repository's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`). No subagent was used; the work ran in this agent's own context.

## Summary

The staged round-1 change (screen 6, Plan week at `/plan`) now compiles against wp5-manual-checkin-api's regenerated contract (f75adbd). `session()` in `apps/mobile/lib/testing/fixtures.ts` gained the nine new `SessionResponse` fields (seven null, `snap_count` and `reproof_count` 0) and `week()` gained `closed_at` and `streak` as null, all placed before `...overrides` so every existing override still wins (F-C1). The wp3-mobile-plan W7 section of `docs/DECISIONS.md` gained a References paragraph, placed where the W4 pact-api section has its own, that says which section an unqualified W7 reference means (F-m). No other compile or test error came from the new contract. Round-1 behaviour is unchanged: mobile jest still passes 58 suites and 807 tests, and both negative controls still catch their mutation.

## Changes

### Added

- none

### Modified

- `apps/mobile/lib/testing/fixtures.ts`: `session()` adds `started_at`, `ended_at`, `check_in_mode`, `verdict_source`, `verified_at`, `missed_reason`, `dispute_reason` (null) and `snap_count`, `reproof_count` (0); `week()` adds `closed_at` and `streak` (null). No cast.
- `docs/DECISIONS.md`: one `References.` paragraph inside `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)`, after its intro paragraph and before decision 1. The wp5 W7 section is untouched; the diff is one added paragraph plus its blank line.

### Removed

- none

## Validation

### Phase 0: Install and characterise

- `npm ci`: pass (the audit notice only)
- `npm run typecheck -w @cotraining/mobile` before any edit: fails, as the research predicted, with exactly two errors, `lib/testing/fixtures.ts(122,3)` and `(153,3)` TS2322 (the missing `check_in_mode` … and `closed_at`/`streak` fields)
- `npm test -w @cotraining/mobile` before any edit: pass, 58 suites, 807 tests

### Phase 1: Fixtures

- `npm run typecheck -w @cotraining/mobile`: pass (exit 0, no errors)

### Phase 2: Decisions paragraph

- `git diff -- docs/DECISIONS.md` against the index (round 1's staged bytes): only the added paragraph and one blank line, inside the wp3 W7 section

### Phase 3: Validation

- Negative controls, unmutated: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "target"` 5 passed; `-t "reschedule"` 11 passed; `features/plan/week.test.ts` 14 passed
- Mutation A (`canAddSlot` returns `selectedCount < target + 99`): `features/plan` 2 failed / 63 passed: "Plan week: planning the week › refuses a day over the target: the chip is disabled and nothing is added" and "the plan rules › adds a slot only below the target (the over-target negative control)". Restored with `git checkout -- apps/mobile/features/plan/week.ts`
- Mutation B (`now < Date.parse(session.slot_start_at) &&` replaced by `true &&` in `canOfferReschedule`): `features/plan` 4 failed / 61 passed: "Plan week: reschedule (AC-3.4) › after the slot started no reschedule is offered: at the slot start", "… one minute after the slot start", "… an open screen withdraws Move once the slot starts, at the next tick", and "the reschedule rules › is offered only before the slot starts (the after-start negative control)". Restored with `git checkout -- apps/mobile/features/plan/week.ts`; `git diff -- apps/mobile/features/plan/week.ts` is empty afterwards (0 lines)
- `git add apps/mobile/lib/testing/fixtures.ts docs/DECISIONS.md`, then `node scripts/check.mjs`: pass, exit 0, "check: all 18 steps ok (--fast)": secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test (58 suites, 807 tests), web lint, web typecheck, web test, web build. This run came after both mutations had been restored.

### Manual verification (pending human)

- The References paragraph reads correctly and sits only in the wp3 W7 section. How to verify: read `docs/DECISIONS.md` under the heading `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)`. Status: **pending human verification**

## Rework 2

| Finding or defect | Files changed | Note |
|---|---|---|
| F-C1 (Critical, W7a union review) | `apps/mobile/lib/testing/fixtures.ts` | Nine session fields and two week fields added before `...overrides`; the mobile typecheck compiles against wp5's contract; no other compile or test error appeared |
| F-m (Minor, W7a union review) | `docs/DECISIONS.md` (wp3-mobile-plan W7 section only) | The References paragraph, worded and placed as plan Step 2.1 says |

No stray paths: round 1's staged files and its tracking logs were left as they were.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`; typecheck had the two expected errors; jest 58/807 green |
| Step 1.1 | `[x]` | `fixtures.ts` `session()` |
| Step 1.2 | `[x]` | `fixtures.ts` `week()`; typecheck exits 0 |
| Step 2.1 | `[x]` | `docs/DECISIONS.md`, the wp3 W7 section, before decision 1 |
| Step 3.1 | `[x]` | both files staged; `node scripts/check.mjs` exit 0 |
| Step 3.2 | `[x]` | both controls green, each mutation turned its cases red, `week.ts` restored to the index |
| Step 3.3 | `[x]` | nothing minor to fix |
| Step 3.4 | `[x]` | nothing beyond minor and no error outside `fixtures.ts` |

## Additional or Deviating Changes

- Step 3.2 ran before Step 3.1's `check.mjs` run, so the final check ran on the restored `week.ts`. The plan's Risks section allows this order.
  - Trace: Steps 3.1 and 3.2
- Both open decisions in the plan were taken as the plan recommends: the paragraph sits after the intro, mirroring W4 pact-api, and uses the names "W7 check-in decision N" and "W7 plan-week decision N". David may change either.
  - Trace: plan §Open Decisions

## Blockers

None.

## Release Summary

Two files changed, both staged in the worktree index with round 1's change: `apps/mobile/lib/testing/fixtures.ts`, a test helper that no app module imports, so the shipped app does not change, and `docs/DECISIONS.md`, one paragraph. There is no API, contract, schema, migration or native change, and the step needs no deploy. Bounds (D6) were kept: synthetic data only, no secret, no cloud call, no remote, no eas command. Nothing is committed; landing is the main session's job, and on this client-style repository a merge is David's call.
