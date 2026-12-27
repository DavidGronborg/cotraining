<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: union-review:wp0-hosted-jobs-db -->
# Review: W7c union review of wp0-hosted-jobs-db, wp5-rescue-api, wp8-streak-visuals and wp8-copy-catalogue

**Related plan:** each slice's own plan under its worktree, .rpi-tracking/plans/2026-12-27/
**Changes log:** each slice's own changes log under its worktree, .rpi-tracking/changes/2026-12-27/
**Research:** each slice's own research under its worktree, .rpi-tracking/research/2026-12-27/ (all four record commit 58b2d7a0a2070f2e4c952cab7da8329986d75cc6)
**Reviewed at commit:** slices 58b2d7a0a2070f2e4c952cab7da8329986d75cc6 plus their staged changes; cotraining main b9eac95f51af99fd04e0e2f012ac1a6ff090b5b0
**Review date:** 2026-12-27

## Overall Status

⚠️ Needs Rework

- Critical: 1
- Major: 0
- Minor: 2

Scope: one review over the four slices of this wave, each diffed from 58b2d7a (the commit its research records) in its own worktree, and against cotraining `main`, which moved since the wave started: `000001b` (wp3-mobile-plan) and `b9eac95` landed after 58b2d7a. Each slice's own review reads Complete; this review looks only at what two slices, or a slice and the new `main`, change in common. Three of the four slices (wp0-hosted-jobs-db, wp8-streak-visuals, wp8-copy-catalogue) integrate cleanly; wp5-rescue-api breaks the mobile typecheck once it sits on today's `main`.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- **F-C1 (RT1):** wp5-rescue-api's required `WeekResponse.rescues` breaks the mobile typecheck on today's main — `apps/mobile/lib/testing/fixtures.ts:161` (main, from 000001b wp3-mobile-plan) against `services/api/cotraining/http/planning.py:157` and `packages/contracts/src/schema.d.ts` (wp5-rescue-api) — Confidence: 100/100
  - Why: wp5 adds `rescues: list[SessionResponse] = []` to the week response; the regenerated client types it as a required field (`rescues: components["schemas"]["SessionResponse"][]`, no `?`; the slice's own RT29 noted this). At 58b2d7a no mobile code built a `WeekResponse` literal, so the slice's own checks were green. wp3-mobile-plan, landed on `main` after the wave's base, added the fixture `week()` in `apps/mobile/lib/testing/fixtures.ts:161`, which returns a `WeekResponse` literal with no `rescues`. After wp5 rebases onto `main`, `scripts/check.mjs` step `mobile typecheck` (`tsc --noEmit -p tsconfig.json`, whose include covers `lib/testing/fixtures.ts`) fails with TS2741. Demonstrated with a three-line TypeScript file holding that fixture's literal: it fails against wp5's `schema.d.ts` (TS2741, property `rescues` is missing) and passes against main's (`--strict`, the workspace's TypeScript).
  - Recommended action: rework wp5-rescue-api on a rebase onto `main`: add `rescues: []` to the `week()` fixture (one line, a file outside the slice's declared list, so record the deviation), or make the field optional in the client type as `rescue_of` is (W7 decision 10's reasoning). Then run `node scripts/check.mjs` on the rebased tree.

### Major

None.

### Minor

- **F-m1 (RT2):** wp0-hosted-jobs-db and wp5-rescue-api both rewrite the Overview paragraph of `services/api/AGENTS.md:5` — Confidence: 100/100
  - Why: wp0 replaces "as in compose and hosted today" with the hosted tick's `database-url-jobs`; wp5 adds the rescue route to the route list on the same line. The second slice to rebase conflicts on that line and must carry both edits; taking either side whole drops the other's documentation. The seal leaves `.md` files out, so no seal refuses it, which makes a hand resolution easy to get wrong silently.
  - Recommended action: land wp0 first or second, and on the second rebase resolve line 5 to hold both changes; check the text against both slices' diffs.
- **F-m2 (RT3):** wp8-streak-visuals and main both rewrite the components row of `apps/mobile/AGENTS.md:12` — Confidence: 100/100
  - Why: main's wp3-mobile-plan changed lines 11 to 20 of the layout table; wp8-streak-visuals changes row 12 (the components row). A three-way merge of the slice's file onto main conflicts (git merge-file exit 1). Docs, so outside the seal, as F-m1.
  - Recommended action: on rebase, keep main's rows and re-apply the slice's additions to row 12.

## Review team

Posture: union
Lenses: none run; the lead read the four diffs and their overlaps itself (no Agent tool in this mode)
Findings log: written

- RT1 | BLOCK | confirmed | - | af-reviewer | lead | apps/mobile/lib/testing/fixtures.ts:161 | wp5-rescue-api makes WeekResponse.rescues required in the client; main's week fixture from wp3-mobile-plan has no rescues, so mobile typecheck fails after the rebase
- RT2 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:5 | wp0-hosted-jobs-db and wp5-rescue-api rewrite the same Overview line; the second rebase must carry both edits by hand, outside the seal
- RT3 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/AGENTS.md:12 | wp8-streak-visuals and main both rewrite the components row of the mobile layout table; the rebase conflicts and must keep both

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings.

- None.

## Documented Deviations (not findings)

- None at union level. Each slice's own review covers its deviations (for example wp5's edits to `domain/checkin.py` and the check-in tests, and wp8-copy-catalogue's edit to `PactTermsScreen.test.tsx` and its wiring in `scripts/check.mjs`, both recorded in their changes logs and decisions).

## Outstanding (not findings)

- wp0-hosted-jobs-db: every step of `docs/DEPLOY.md` "Identity, database and migrations" (secrets, image, deploy, migrate) is David's; nothing was deployed. Once both wp0 and wp5 are deployed, the hosted tick runs as `ct_jobs` and the 0007 migration must have run before the image with the rescue code serves (W7 wp0 decision 3 already orders migrate after deploy; the tick logs and continues until then).
- Landing a client-repository slice (cotraining) is an A10 action David accepts.

## Validation Re-run (if performed)

Integration checks, run read-only on copies in the session scratchpad (no worktree changed):

- Copy catalogue (wp8-copy-catalogue's `catalogues.test.ts` logic, replicated with the workspace TypeScript compiler API) on main's `apps/mobile` with wp8-copy-catalogue's `da.ts` and `en.ts` and wp8-streak-visuals' component files three-way merged in: pass (237 keys, 42 rendered sources; no missing, empty, placeholder-mismatched or unused key; no rendered literal). The `da.ts` and `en.ts` merges with main's 68 new keys are clean. The removed `auth.loading` is used nowhere on main.
- Negative control: the same check on main alone flags `pactTerms.screenshot` (placeholder mismatch) and `auth.loading` (unused), the two gaps wp8-copy-catalogue fixes, so the replica can fail.
- wp8-copy-catalogue alone: pass (174 keys, 36 rendered sources).
- `tsc --noEmit --strict` on a minimal file holding main's `week()` fixture literal: fails against wp5-rescue-api's `schema.d.ts` (TS2741, `rescues`), passes against main's (F-C1).
- wp5-rescue-api grants and wp0-hosted-jobs-db's tick: `ct_jobs` keeps table-level SELECT and INSERT on `planned_sessions` and 0007 adds only `ct_readonly`'s column grant, so the hosted tick wp0 enables can run wp5's rescue-aware steps. No conflict between wp0's `infra/`, `scripts/` and `docs/DEPLOY.md` and any other slice.
- `docs/DECISIONS.md`: all four slices and main append a section at the same place (after line 500); each heading is distinct ("W7 decisions (slice ...)"), so a keep-both resolution is correct. Not filed.

## Follow-Up Work

### Deferred from scope (planned)

- None at union level.

### Discovered during review (new)

- A client type field with a server default is required in the generated client (wp5 RT29 noted it; F-C1 is its first cost). A contract slice could make defaulted response fields optional in generation, or the mobile fixtures could be typed by a builder that tracks the schema. Reason: the next field with a default breaks the fixtures the same way. Severity: minor.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp5-rescue-api` (it reads this review log as its work list).
