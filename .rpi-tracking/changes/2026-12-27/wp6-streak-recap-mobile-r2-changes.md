<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile-r2 | agent: implement:wp6-streak-recap-mobile-r2 -->
# Changes: wp6-streak-recap-mobile, rework round 2 (integrated tree)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-streak-recap-mobile-r2-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, STAGE-INPUT autonomy `pause` applies to the gate, not to phases inside Implement)

Worktree: `C:/dev/af-wt/wp6-streak-recap-mobile-r2` (external repository `C:/dev/cotraining`, branch `run/wp6-streak-recap-mobile-r2`, base `d5c9e20`). Repo rules read: `CLAUDE.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` W8 sections. Verification command from the repo's `CLAUDE.md`: `node scripts/check.mjs`.

## Summary

The hand merge of round 1 onto main (wp5-rescue-mobile, bc9880e) was re-verified on the installed tree and found clean: no conflict marker, no duplicate import or test title, every rescue and streak/recap route, guard, mock and test case present once; mobile tsc, lint and jest were green before any edit, so nothing in the merge was changed. Union F-m1: `features/streak/view.ts` now reads `RESCUE_WINDOW_HOURS` from `features/rescue/rules.ts`; the streak copy and its drift row are removed, so the app holds one mirror of `rescue_window_hours`. Union F-m2: the recap row carries `counted` (verified plus rescued) and screen 20 shows it against the target, as week close and `weekProgress` count; the rescued line stays as the breakdown. The copy keys became `recap.countedOf` / `recap.counted_*`, English "approved" (as `checkin.progress`), Danish text unchanged ("godkendt"). The default `weekRecap` fixture is now a week met through a rescue (2 verified + 1 rescued of 3). Both are recorded as item 13 of the W8 wp6-streak-recap-mobile decisions. `node scripts/check.mjs` exits 0 with the slice staged (18/18 steps), and the four negative controls fail as described and pass once restored.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-27/wp6-streak-recap-mobile-r2-changes.md` — this log

### Modified

- `apps/mobile/features/streak/view.ts` — imports `RESCUE_WINDOW_HOURS` from `../rescue/rules` and `STREAK_RISK_HOURS` from `./rules`; header comment names the rescue mirror (F-m1)
- `apps/mobile/features/streak/rules.ts` — `RESCUE_WINDOW_HOURS` and its doc line deleted; header says it mirrors `streak_risk_hours` only and the rescue window is mirrored once, in `features/rescue/rules.ts` (F-m1)
- `apps/mobile/features/streak/rules.test.ts` — the `RESCUE_WINDOW_HOURS` drift row dropped; header and describe title name the single number and point at `features/rescue/rules.test.ts` (F-m1)
- `apps/mobile/features/recap/view.ts` — `MemberLine.counted` (verified plus rescued, with a doc comment citing `tick.py` and `weekProgress`); `memberLine` computes `rescuedOf(m)` once (F-m2)
- `apps/mobile/features/recap/RecapScreen.tsx` — the member line shows `counted` against the target through `recap.countedOf` / `recap.counted`; the missed and rescued lines unchanged (F-m2)
- `apps/mobile/lib/i18n/en.ts` — `recap.verifiedOf`/`verified_*` renamed `countedOf: '{{counted}} of {{target}} approved'`, `counted_one/_other: '{{count}} approved'` (F-m2)
- `apps/mobile/lib/i18n/da.ts` — the same renames, text kept: `'{{counted}} af {{target}} godkendt'`, `'{{count}} godkendt'` (F-m2)
- `apps/mobile/lib/testing/fixtures.ts` — `weekRecap` member A: `verified: 2, rescued: 1, target: 3` (a week met through a rescue)
- `apps/mobile/features/recap/view.test.ts` — new case "counts verified plus rescued against the target, as week close does (union F-m2)" asserting `[userId, verified, rescued, counted]` = `[USER_B, 2, 0, 2]`, `[USER_A, 2, 1, 3]`
- `apps/mobile/features/recap/RecapScreen.test.tsx` — the succeeded case is titled as a week met through a rescue, with a comment on member A's sum (assertions "3 af 3 godkendt", "1 reddet" kept); "says it in English too" adds "3 of 3 approved" and "1 rescued"
- `apps/mobile/AGENTS.md` — `features/streak/` row: `rules.ts` holds `STREAK_RISK_HOURS` only and the rescue window is read from `features/rescue/rules.ts`; `features/recap/` row: the recap rows count verified plus rescued against the target, as week close and `weekProgress` do
- `docs/DECISIONS.md` — W8 decisions (slice wp6-streak-recap-mobile) item 13, rework round 2; no other section touched (diff `@@ -658,0 +659 @@`, one added line)

### Removed

- None (the streak `RESCUE_WINDOW_HOURS` constant and its drift row are removed inside modified files, above)

## Validation

### Phase 1: Install and verify the hand merge

- `npm ci` — pass; `uv sync --project services/api` — pass; `git status --short package-lock.json` — empty (lockfile unchanged)
- Conflict markers, `grep -rnE '^(<<<<<<<|=======|>>>>>>>)' apps/mobile (ts, tsx, md; node_modules excluded) docs/DECISIONS.md` — none
- Duplicate imports (`grep '^import ' | sort | uniq -d`, and duplicate `from '…'` sources) in `features/today/TodayScreen.tsx`, `TodayScreen.test.tsx`, `features/plan/PlanScreen.test.tsx`, `features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx`, `app/_layout.tsx` — none
- Duplicate `it`/`describe` titles (full title line, `sort | uniq -d`) in those test files plus `RecapScreen.test.tsx`, `StreakScreen.test.tsx` — none. (A first, quote-truncating scan reported `it("my partner` and `it("Today` as duplicates; they were prefixes cut at an apostrophe, and the full-title scan showed no duplicate.)
- Tests removed against main (`git diff d5c9e20 --cached -- apps/mobile`, removed `it(`/`describe(` lines): two, each replaced in place by round 1 — the route-list case (renamed to add streak and recap) and Today's "active: both people, the band, …" (now "…, the streak chip, …", `TodayScreen.test.tsx:137`). No test dropped.
- `app/_layout.tsx:44-52` — one `Stack.Protected guard={signedIn && hasPact}` holding `pact/index`, `pact/terms`, `plan`, `verify/[session]`, `rescue/[session]`, `streak`, `recap/[week]`, once each; the doc comment names all of them
- `components/CameraLivePill.routes.test.tsx` — `/rescue/synthetic-1` (:210), `/recap/synthetic-1` (:211), `/streak` (:213) in the route list once each, render assertions at :248, :250, :251; both mock blocks (rescue api :77-78, stats api :80-87) once
- `features/plan/PlanScreen.test.tsx` — `Plan week: rescue (wp5-rescue-mobile)` (:686) and `Plan week: the recap link (wp6-streak-recap-mobile)` (:800) both present
- `features/today/TodayScreen.tsx:109-110` — `<RecapLink week={previous.data} />` directly above `<WeekProgress plan={mine} rescues={current.data.rescues} />`
- `components/modal-guard.test.ts` — scans every source file of the workspace, so `/rescue`, `/streak` and `/recap` screens are covered by construction (proved by NC4c below)
- Merge fixes: none needed
- `npm run typecheck -w @cotraining/mobile` — pass; `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `npm test -w @cotraining/mobile` (before any edit) — 1269/1271 with 2 failures in `components/PactBand.test.tsx` and `features/rescue/RescueScreen.test.tsx`; rerun alone (`npx jest components/PactBand features/rescue/RescueScreen`) — 82/82 pass. Recorded as load flakes per the task note (neither suite is touched by the merge's conflicted lines in a way the rerun did not exercise); the full check below ran 1271/1271.

### Phase 2: F-m1

- `grep -rn "RESCUE_WINDOW_HOURS =" apps/mobile` — only `features/rescue/rules.ts:11`
- `grep -rn RESCUE_WINDOW apps/mobile/features/streak` — only `view.ts:14` (import) and `view.ts:36` (use)
- `npx jest features/streak features/rescue/rules` — pass (in the targeted run below)

### Phase 3: F-m2

- `grep -rn "recap.verified" apps/mobile --include=*.ts --include=*.tsx` — empty
- `npx jest features/recap features/streak lib/i18n lib/api/stats features/rescue/rules components/CameraLivePill.routes features/pact/routes` — 179/179 pass (catalogue test green)

### Phase 5: Project-wide validation

- Staged: `git add -A apps/mobile docs/DECISIONS.md .rpi-tracking` (no commit)
- `node scripts/check.mjs` — exit 0, "all 18 steps ok (--fast)": secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1627 passed, 208 skipped; no `SQLSTATE XX000` failure, no rerun needed), scan, contracts, mobile lint, mobile typecheck, mobile test (80 suites, 1271/1271), web lint, web typecheck, web test, web build
- `git status --short services packages infra apps/web` — empty (file ownership kept)
- Negative controls, each a temporary edit restored with `git checkout -- <file>` from the index, `git diff --stat` empty after each:
  - NC1 (a `streak_state` with no screen state): `'synthetic_frozen'` added to `STREAK_STATES` (`components/PactBand.tsx:22`) → `npx jest features/streak/StreakScreen` 1 failed / 13 (the iterated "draws the server state %s as its own screen state" case). Restored.
  - NC2 (an open week's recap reachable): `isClosedWeek` returns `true` (`features/recap/view.ts:17`) → `npx jest features/recap/RecapScreen features/recap/view` 8 failed / 30. Restored.
  - NC3 (a week met through a rescue reads met; the pre-F-m2 behaviour): `counted: m.verified` in `features/recap/view.ts` → `npx jest features/recap` 3 failed / 35 (the view unit case, the Danish "3 af 3 godkendt" and the English "3 of 3 approved"). Restored.
  - NC4a: `CameraLivePill.routes.test.tsx` lists and asserts `/rescue/synthetic-1`, `/streak`, `/recap/synthetic-1` (lines above).
  - NC4b: each of `rescue/[session]`, `streak`, `recap/[week]` moved from the `hasPact` guard to the `signedIn` guard in turn → `npx jest features/pact/routes` 1 failed / 27 each, the failing case being respectively "/rescue/<id> does not exist …", "/streak does not exist …", "/recap/<week> does not exist …". Restored. (A first sed attempt on the bracketed names failed to delete the line and produced a duplicate screen, 27/27 red; that run was void and redone with a node edit.)
  - NC4c: `import { Modal } from 'react-native'` appended to `features/streak/StreakScreen.tsx`, `features/recap/RecapScreen.tsx`, `features/rescue/RescueScreen.tsx` in turn → `npx jest components/modal-guard` 1 failed / 14 each. Restored.

### Manual verification (pending human)

- The English "N of M approved" reads naturally beside "1 rescued" and "0 missed" on screen 20 — How to verify: read the recap block in the English render, or `en.ts` `recap` — Status: **pending human verification**
- The Danish native read of the recap block stays open (UX-SPEC 11) — How to verify: a Danish speaker reads `da.ts` `recap` — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci`, `uv sync`; lockfile unchanged |
| Step 1.2 | `[x]` | scans clean; no merge fix needed |
| Step 1.3 | `[x]` | tsc, lint green; jest 1269/1271 with two load flakes that pass alone |
| Step 2.1 | `[x]` | `features/streak/view.ts` |
| Step 2.2 | `[x]` | `features/streak/rules.ts` |
| Step 2.3 | `[x]` | `features/streak/rules.test.ts` |
| Step 2.4 | `[x]` | `apps/mobile/AGENTS.md` `features/streak/` row |
| Step 3.1 | `[x]` | `features/recap/view.ts` |
| Step 3.2 | `[x]` | `lib/i18n/en.ts`, `lib/i18n/da.ts` |
| Step 3.3 | `[x]` | `features/recap/RecapScreen.tsx` |
| Step 3.4 | `[x]` | `lib/testing/fixtures.ts` |
| Step 3.5 | `[x]` | `features/recap/view.test.ts` (new case beside the existing one) |
| Step 3.6 | `[x]` | `features/recap/RecapScreen.test.tsx` |
| Step 3.7 | `[x]` | `apps/mobile/AGENTS.md` `features/recap/` row |
| Step 4.1 | `[x]` | `docs/DECISIONS.md` item 13; item 1 does not name the streak mirror, so it is unchanged |
| Step 5.1 | `[x]` | `node scripts/check.mjs` exit 0 |
| Step 5.2 | `[x]` | NC1-NC4 fail as described, restored |
| Step 5.3 | `[x]` | no minor issue to fix |
| Step 5.4 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- NC1 was made in `components/PactBand.tsx` (where `STREAK_STATES` is declared), not `lib/api/stats.ts` as the plan says; `stats.ts` imports the list from there.
  - Reason: the plan named the importing file; the edit had to go where the constant lives (`satisfies readonly string[]` so the extra member compiles for jest).
  - Trace: Step 5.2 NC1.
- NC4c appended `import { Modal }` plus an export rather than a rendered `<Modal />`.
  - Reason: the modal guard is a source scan of imports; an import alone is what it refuses, and a render adds nothing to the control.
  - Trace: Step 5.2 NC4c.
- `features/streak/rules.test.ts` keeps `it.each` with a single row, so the drift test's shape stays the pattern of `features/checkin/rules.test.ts`.
  - Reason: smallest change; lint and format accept it.
  - Trace: Step 2.3.
- `features/streak/view.ts`'s header names the rescue mirror in an added sentence rather than inside the parenthesis the plan pointed at, to keep the comment's lines under the line width.
  - Trace: Step 2.1.

## Blockers

None.

## Release Summary

11 files modified in `apps/mobile` and one section of `docs/DECISIONS.md`, plus this log; no new dependency, no schema, contract or API change, nothing in `services/`, `packages/`, `infra/` or `apps/web`. The slice stays staged, uncommitted, in the worktree. The integrated tree needs its review and union-review seals rewritten by the next review stage before it can land; landing on the cotraining main is David's A10 action.
