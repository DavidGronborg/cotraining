<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp3-mobile-plan-r2 | agent: research:wp3-mobile-plan-r2 -->
# Research: wp3-mobile-plan-r2 (rework round 2: fix the W7a union review's F-C1 and F-m)

**Commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6 (main, with round 1's change staged)
**Branch:** run/wp3-mobile-plan-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp3-mobile-plan-r2)
**Date:** 2026-12-27

Round 1 (screen 6, Plan week at `/plan`) was reviewed Complete alone, but the W7a union review found that over wp5's regenerated contract (now on main, f75adbd) the mobile type check fails. This research confirms the failure, its extent and the docs fix, so the plan can be a two-edit change. Procedure: rpi-research 1.1.0 (e8878b30dd5a) and rpi-conventions 1.1.13 (67c025802547), read from the platform; both equal SKILLS.lock.json. The repo has CLAUDE.md, so its commands were used (`npm ci`, `node scripts/check.mjs`).

## Scope and Success Criteria

- Scope: `apps/mobile/lib/testing/fixtures.ts` (`session()`, `week()`), any other compile or test error wp5's contract causes in the staged change, and one References line in the wp3-mobile-plan W7 section of `docs/DECISIONS.md`. Out: services/, packages/, infra/, apps/web, round 1's tracking logs, any check-in UI.
- Assumptions: the staged round-1 change is the base to keep whole; the union review's field list is authoritative and is checked against the contract below.
- Success criteria for this research:
  - the planner can begin without re-investigating which errors exist;
  - the exact field values to add are cited.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --repo <worktree>` with terms `wp3-mobile-plan-r2`, `check_in_mode`, `References` exited 1 with 176 hits, all dispositioned: hits are tracking logs (the union review and wp5's logs for `check_in_mode`, older slices' logs for the generic word `References`). None is this change: no commit, branch or file already holds the fixture fix or the References line (`git log -S` hits were wp5's contract commit f75adbd, which is the cause, not the fix). Related: the W7a union review, which is this task's input.
- Task kind: new - STAGE-INPUT taskKind (authoritative); the work is a rework round repairing round-1 fixtures and a doc line.
- Premise: N/A - taskKind is new; for the record the failing state was reproduced: after `npm ci`, `npm run typecheck -w @cotraining/mobile` in this worktree fails with exactly two errors: `lib/testing/fixtures.ts(122,3)` TS2322 (`check_in_mode` and others missing from the session) and `lib/testing/fixtures.ts(153,3)` TS2322 (`closed_at` missing from the week). `apps/mobile/lib/testing/fixtures.ts:122-139` (`session()`) and `:153-163` (`week()`) are the object literals. `packages/contracts/src/schema.d.ts:1025` (`check_in_mode: string | null`) and `:1135`, `:1153` (`closed_at`, `streak`) are the new required fields.

## Research Questions

- Which compile or test errors does wp5's contract cause in the staged change? Answer: only the two above. `npm run test -w @cotraining/mobile` ran 58 suites, 807 tests, all passing (jest does not type-check), so no test error exists today.
- Which values do the new fields take? Per the task and the union review (`.rpi-tracking/reviews/2026-12-27/wf-wave-wp5-manual-checkin-api-union-review.md`, F-C1): session `started_at`, `ended_at`, `check_in_mode`, `verdict_source`, `verified_at`, `missed_reason`, `dispute_reason` = null; `snap_count`, `reproof_count` = 0; week `closed_at`, `streak` = null.
- Where does the References line go and what does it say? The W7 wp3 section is `docs/DECISIONS.md:501-517` (14 numbered decisions, last at line 517, then `## David's decisions`). The model is the W4 pact-api section's `References.` paragraph at `docs/DECISIONS.md:352` (heading at 348).

## Selected Approach

Add the nine session fields and two week fields to the two fixture builders, add the References paragraph to the W7 wp3 section, run `node scripts/check.mjs`.

**Rationale:** the failure is confined to two object literals in a test helper that no app module imports (`fixtures.ts:1`), the defaults sit before `...overrides` so every existing override still wins, and no behaviour changes. The union review's recommended action names the same edit.

**Pattern reference:** `apps/mobile/lib/testing/fixtures.ts:100-118` (`pact()` lists every nullable contract field explicitly as null); W4 pact-api References paragraph at `docs/DECISIONS.md:352`.

**Implementation impact (preview, not a plan):**

- `apps/mobile/lib/testing/fixtures.ts`: `session()` gains seven nulls and two zeros; `week()` gains `closed_at: null`, `streak: null`.
- `docs/DECISIONS.md`: one `References.` paragraph after the W7 wp3 intro or at the section end, saying unqualified W7 references in `apps/mobile` mean the Plan-week section and in `services/api` the check-in section (the union review's F-m1 cites `features/plan/week.ts:12` "W7 decision 2" and `services/api/cotraining/http/fields.py:65` "W7 decision 9"). Docs sit outside the seal fingerprint.

## Evidence

### Codebase

- `apps/mobile/lib/testing/fixtures.ts:122-139` - `session()` literal lacks the nine fields; `:153-163` - `week()` lacks two.
- `packages/contracts/src/schema.d.ts:1025,1135,1153` - the required fields, regenerated by f75adbd.
- Typecheck run today in the worktree: two TS2322 errors only; mobile jest 807/0.
- `docs/DECISIONS.md:482` and `:501` - both W7 sections, wp5 first.

### External

- None.

### Conventions Observed

- Fixtures list nullable fields explicitly and spread overrides last - `fixtures.ts:67-112`.
- A References paragraph qualifies ambiguous section names by slice - `docs/DECISIONS.md:352`, `:374`.
- Synthetic values only; opaque values via `opaque()` - `fixtures.ts:5-14` (the new values are null and 0, no new secret-shaped literals).

## Alternatives Evaluated

### Alternative A: make the contract fields optional

- Summary: change the contract so the fields default.
- Rejected because: packages/ and services/ are out of this slice's ownership, and wp5's contract is landed on main.

### Alternative B: cast the fixtures (`as Schemas[...]`)

- Summary: silence the type check.
- Rejected because: it hides a future contract drift, which is the very check the fixture typing provides.

## Open Decisions for the User

- None. The field values and the References wording are fixed by the task. Assumption: the References paragraph is placed at the end of the W7 wp3 section (after decision 14), as W4's is a paragraph under its section.

## Potential Next Research

- Show session states beyond `planned` and the week streak on `/plan` - Reason: deferred to slice wp5-manual-checkin-mobile. Reference: union review, Follow-Up Work.
- Name the mobile fixtures an additive API slice breaks - Reason: F-C1's process lesson. Reference: union review, Follow-Up Work.
