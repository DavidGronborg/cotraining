<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile-r2 | agent: research:wp6-streak-recap-mobile-r2 -->
# Research: wp6-streak-recap-mobile, rework round 2 (integrated tree)

**Commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 (round 1's change staged, uncommitted, on top)
**Branch:** run/wp6-streak-recap-mobile-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp6-streak-recap-mobile-r2)
**Date:** 2026-12-27

Round 1 of wp6-streak-recap-mobile (screens 18 and 20, Today's streak chip, the recap links) was reviewed Complete and rebased onto main after wp5-rescue-mobile (bc9880e) landed. The orchestrator resolved seven conflicts by hand, so the seals no longer cover the integrated tree. This round (1) verifies the hand merge, (2) removes the streak copy of `RESCUE_WINDOW_HOURS` (round 1 union F-m1), and (3) makes the recap count verified plus rescued against the target (union F-m2). Repo rules: `CLAUDE.md` and `apps/mobile/AGENTS.md` in the worktree; the verification command is `node scripts/check.mjs`. No `node_modules` is installed in the worktree yet (`ls node_modules` empty), so the implementer installs first and no test was run in this phase.

## Scope and Success Criteria

- Scope in: `apps/mobile` and the `W8 decisions (slice wp6-streak-recap-mobile)` section of `docs/DECISIONS.md` (rework round 2 entry). Out: `services/`, `packages/`, `infra/`, `apps/web`, the platform repo.
- Assumptions:
  - The server's recap `verified` excludes rescued sessions (cited below), so verified plus rescued is the met count.
  - Wording of the changed copy is the planner's call within the catalogue rules (no digit outside placeholders, banned words); a recommendation is given.
  - No `node_modules` here, so merge integrity was checked by reading and grep, not by running tsc or jest; the plan makes the full check the proof.
- Success criteria for this research:
  - The planner can begin without re-investigating the merge, the two findings or the test files to touch.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp6-streak-recap-mobile --term streak-recap --term RecapLink --term "recap/[week]" --repo <worktree>` exited 0 with hits. Every hit is this same slice's round 1: commit e03f729 and branch `run/wp6-streak-recap-mobile` (not an ancestor of HEAD, checked with `git merge-base --is-ancestor e03f729 HEAD`, so not on main), the sibling worktrees `C:/dev/af-wt/wp6-streak-recap-mobile` and `C:/dev/af-wt/w8b-union` (round 1 and its union review). They are the base of this rework, not a second delivery. Nothing of the F-m1 or F-m2 change exists yet (see Premise).
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the claims the task rests on, each checked at the recorded commit with round 1 staged:
  - `features/streak/view.ts:14` imports `RESCUE_WINDOW_HOURS` from `./rules` and uses it at `view.ts:35`; `features/streak/rules.ts:9` declares it; `features/streak/rules.test.ts:20` has its drift row.
  - Main's `features/rescue/rules.ts:11` already declares `RESCUE_WINDOW_HOURS = 24`, with its own drift row at `features/rescue/rules.test.ts:23`.
  - `features/recap/RecapScreen.tsx:85-87` shows `line.verified` against `line.target` (`recap.verifiedOf`), and `:90` the rescued line; `features/recap/view.ts:55-64` maps `verified` straight from the wire.
  - Main's `weekProgress` counts `verified || rescued` (`features/checkin/verdict.ts:149`), shown by `WeekProgress.tsx` as "approved this week" (`en.ts:361`, `da.ts:363`).

## Research Questions

1. Did the hand merge keep every rescue behaviour from main and every streak/recap behaviour from round 1 exactly once?
2. What does F-m1 touch, and what else reads the streak copy of the constant?
3. Does the server's recap `verified` include rescued sessions, so that F-m2 is needed, and what must change?
4. What happens to the copy keys and the catalogue tests?

## Selected Approach

Fix the two findings in place and make the re-review rest on the full check.

**Rationale:** The merge reads clean on every file the task names (Evidence, Merge check), so no merge repair is expected; the planner still has `node scripts/check.mjs` and the named negative controls to prove it. F-m1 is a pure removal because main's `rescue/rules.ts` already carries the mirror and its drift row. F-m2 is a view-layer change: the server keeps `verified` and `rescued` apart (`services/api/cotraining/app/checkin/tick.py:26-27`, `app/stats/model.py:83-84`), the same sum main's `weekProgress` takes (`verdict.ts:149`), so the recap computes `counted = verified + rescued` once, in `recap/view.ts`.

**Pattern reference:** `features/checkin/verdict.ts:142-153` (`weekProgress`, the sum), `features/rescue/rules.ts:11` (the one mirror), `features/checkin/WeekProgress.tsx:28` with `en.ts:361` (the copy shape "N of M approved").

**Implementation impact (preview, not a plan):**

- F-m1: `features/streak/view.ts` (import `RESCUE_WINDOW_HOURS` from `../rescue/rules`, keep `STREAK_RISK_HOURS` from `./rules`; update the header comment if it names the streak mirror); `features/streak/rules.ts` (delete the constant, its doc line, and the header sentence that lists it if any); `features/streak/rules.test.ts` (drop the `RESCUE_WINDOW_HOURS` row; keep `STREAK_RISK_HOURS`); the `apps/mobile/AGENTS.md` `features/streak/` row and any rule line that names the streak mirror of the rescue window (grep `RESCUE_WINDOW` there found none in code; check the AGENTS rows by text).
- F-m2: `features/recap/view.ts` (`MemberLine` gains the counted number, or `verified` is replaced by it; keep `rescued` for the breakdown); `features/recap/RecapScreen.tsx:85-90` (counted against target; rescued line stays when `rescued > 0`); `lib/i18n/da.ts` and `en.ts` `recap.verifiedOf`, `verified_one/_other` (copy); `features/recap/view.test.ts` and `RecapScreen.test.tsx` (new negative control: a week met through a rescue reads met; add `rescued` to a fixture member; the existing members at `RecapScreen.test.tsx:126` carry none, so they stay as they are); `lib/testing/fixtures.ts:219` already has `verified: 3, rescued: 1, target: 3`, whose displayed count changes from 3 to 4 of 3 (see Open Decisions: change the fixture to 2 verified plus 1 rescued so it reads 3 of 3).
- Record: a "Rework round 2" entry in the `W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)` section of `docs/DECISIONS.md` (section at line 643, items 1-12), covering both findings.

## Evidence

### Codebase

Merge check (read at the recorded commit, round 1 staged; `grep` for conflict markers across `app features components` and `AGENTS.md` returned none):

- `apps/mobile/app/_layout.tsx:21-22,45-51` - one `Stack.Protected guard={signedIn && hasPact}` holds `pact/index`, `pact/terms`, `plan`, `verify/[session]`, `rescue/[session]`, `streak`, `recap/[week]`, each declared once; the doc comment names both `rescue/[session]` and `streak`/`recap/[week]`. Main's guard and round 1's guard are one guard (there is a single `hasPact` group), not two declarations.
- `apps/mobile/components/CameraLivePill.routes.test.tsx:76-87` - both mock blocks present once (`lib/api/rescue` at :78, the stats api at :80-87); `:200-213` the route list holds `/rescue/synthetic-1`, `/recap/synthetic-1`, `/streak`; `:247-251` both render assertions (`rescue`, `streak-building`, `recap-not-found`).
- `apps/mobile/features/pact/routes.test.tsx:17-20,29,45,96-107,123-125` - imports, mocks and route table hold rescue, streak and recap once each; `:242-267` the three "does not exist without a pact" cases; `:326-348` the with-pact cases for `/rescue` and `/streak` (the recap one follows).
- `apps/mobile/features/plan/PlanScreen.test.tsx:686-` - the `Plan week: rescue (wp5-rescue-mobile)` describe block is present; the duplicate-title scan (`it`/`describe` titles, `sort | uniq -d`) found none in `PlanScreen.test.tsx`, `TodayScreen.test.tsx`, `routes.test.tsx` or the camera route test.
- `apps/mobile/features/today/TodayScreen.tsx:40-44,102,109-110,136-149,207` - imports for the rescue pieces and `RecapLink`/`TodayStreak` once each (duplicate-import scan empty); `<RecapLink week={previous.data} />` at :109 sits directly above `WeekProgress` with `rescues={current.data.rescues}` at :110; `TodayStreak` at :207; rescue rows and offers at :136-149.
- `apps/mobile/AGENTS.md:11,20-23,102,104` - the `app/` row, the `features/rescue/`, `features/today/`, `features/streak/`, `features/recap/` rows and the rule lines at :102 and :104 are present; the planner confirms the merged words once more by reading the rows whole.
- `docs/DECISIONS.md:627,643` - `W8 decisions (slice wp5-rescue-mobile)` and `W8 decisions (slice wp6-streak-recap-mobile)` sit side by side.
- Not checked by this phase: whether tsc and jest pass on the merge (no `node_modules`). The check run in the plan is the proof.

F-m1:

- `apps/mobile/features/streak/rules.ts:8-9` declares the copy; `rules.test.ts:19-21` has both rows; `view.ts:14,35` is the only consumer (grep over `apps/mobile` for `RESCUE_WINDOW`: streak `rules.ts:9`, `rules.test.ts:20`, `view.ts:14,35`, and rescue's own `rules.ts:11`, `rules.test.ts:23`, `RescueScreen.tsx:43,105,127`, `RescueScreen.test.tsx:25,178`).
- `features/streak/view.test.ts:52-58` tests "past the end of a locked week, counts to the end of the rescue window" and holds no import of the constant; it keeps passing once the value comes from the rescue mirror (both 24).
- `features/rescue/rules.ts:11` and `rules.test.ts:19-27` - the single mirror and its drift test against `services/api/cotraining/settings.py`.

F-m2:

- `services/api/cotraining/app/checkin/tick.py:26-27` - week close counts "verified plus rescued" against the target, and a verified rescue row counts for nobody's `verified`; its original counts as rescued for its owner.
- `services/api/cotraining/app/stats/model.py:83-90` - `MemberRecapView` has separate `verified`, `missed`, `rescued`, "a rescued session is no longer missed".
- `apps/mobile/lib/api/stats.ts:93-96` - `rescuedOf` reads an absent `rescued` as 0 (the generated client types it optional).
- `apps/mobile/features/recap/view.ts:55-64` - `MemberLine` copies `verified` and `rescued` apart; `RecapScreen.tsx:84-90` shows `verified` against the target, so a week met 2 verified plus 1 rescued of 3 reads "2 of 3 verified" on a succeeded week.
- `en.ts:58-64` and `da.ts:57-64` - `recap.verifiedOf`, `verified_one/_other`, `rescued_one/_other`. Danish already says "godkendt" (approved); English says "verified". `checkin.progress` is "{{verified}} of {{target}} approved this week" (`en.ts:361`) and "godkendt i ugen" (`da.ts:363`).
- `lib/testing/fixtures.ts:219` - `weekRecap` member A has `verified: 3, rescued: 1, target: 3`; `RecapScreen.test.tsx:126` has a member with no `rescued`; `view.test.ts:43-45` tests the absent-reads-0 mapping.
- `components/modal-guard.test.ts` scans every source file for modal imports and presentations; the new screens add none, so its coverage of `/rescue`, `/streak` and `/recap` is the scan plus the two route tests above, no per-route list (grep of `modal-guard.test.ts` for `rescue|streak|recap` found nothing).

### External

- None needed. Everything is in the repository.

### Conventions Observed

- One mirror per server setting, with a drift test reading `settings.py` - `features/rescue/rules.ts:11` with `rules.test.ts:19-27`; `features/streak/rules.ts` for the one number it keeps (`STREAK_RISK_HOURS`).
- Copy takes numbers by interpolation and holds no digit outside placeholders - `features/rescue/rules.test.ts:38-48`; the catalogue test is `lib/i18n/catalogues.test.ts`.
- A negative control is a test that fails before the change, named in the plan (STAGE-INPUT verification list).
- DECISIONS entries for a rework round live in the slice's own W8 section (round entries in `wp5-rescue-mobile`, `docs/DECISIONS.md:627-`).

## Alternatives Evaluated

### Alternative A: show only `verified + rescued`, drop the rescued line

- Summary: one counted number, no breakdown.
- Pros: smallest screen; no "N rescued" line.
- Cons: the task keeps the rescued line as the breakdown; the rescue count is information the screen has today.
- Rejected because: the task says to keep it.

### Alternative B: compute the sum in `RecapScreen.tsx`

- Summary: add `line.verified + line.rescued` inline in the component.
- Pros: no view change.
- Cons: the pure view is where the rule is tested with fixed data (`view.test.ts`); inline arithmetic goes untested at unit level and could drift from `weekProgress`.
- Rejected because: `view.ts` is the tested layer (`view.test.ts:43`).

### Alternative C: reuse `weekProgress` from `features/checkin/verdict.ts`

- Summary: feed the recap members through `weekProgress`.
- Pros: one function for the sum.
- Cons: it takes a `MemberPlan` with sessions and rescue rows, which the recap does not carry (the recap has counts only), so an adapter would have to invent session rows.
- Rejected because: `verdict.ts:142-153` needs `plan.sessions`; the recap offers three integers (`model.py:83-90`).

## Open Decisions for the User

None blocking. Decisions taken unattended (David may override):

- Wording: recommend English "{{count}} of {{target}} approved" and "{{count}} approved" for the counted line (matching `checkin.progress`, `en.ts:361`), Danish unchanged ("godkendt"); the line `recap.rescued_*` stays as the breakdown. The key `verifiedOf` may be renamed (`approvedOf`) or kept; the planner picks one and updates every use (`RecapScreen.tsx:86-87` is the only one).
- Fixture: change `weekRecap` member A to `verified: 2, rescued: 1, target: 3` so the default recap reads 3 of 3 through a rescue; recommended, since it exercises F-m2 in every recap test.
- Round 1's other minors are out of scope this round.

## Potential Next Research

- The pact profile still shows a placeholder band (`wp6` decision 3) - Reason: out of this round's scope. Reference: `docs/DECISIONS.md:643` item 3.
- The at-risk hours bound overstates time where an open rescue deadline is earlier than the week end - Reason: an API deadline field would make it exact. Reference: `features/streak/view.ts:8-10`.
