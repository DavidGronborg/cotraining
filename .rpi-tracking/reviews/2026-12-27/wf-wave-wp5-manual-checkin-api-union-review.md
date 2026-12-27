<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: union-review:wp5-manual-checkin-api -->
# Review: union review of wave wf-wave-wp5-manual-checkin-api (two slices, wp5-manual-checkin-api and wp3-mobile-plan)

**Related plan:** `.rpi-tracking/plans/2026-12-27/SLUG-plan.md` in each slice worktree under C:/dev/af-wt, SLUG being the slice slug
**Changes log:** `.rpi-tracking/changes/2026-12-27/SLUG-changes.md` in each slice worktree
**Research:** `.rpi-tracking/research/2026-12-27/SLUG-research.md` in each slice worktree, each recording commit 6b410b8502a6fefa86f06187cf7c0ecbfd2c7e67
**Reviewed at commit:** main 6b410b8502a6fefa86f06187cf7c0ecbfd2c7e67, with each slice staged and uncommitted on its worktree at that commit, repo cotraining (C:/dev/cotraining)
**Review date:** 2026-12-27

## Overall Status

⚠️ Needs Rework

- Critical: 1
- Major: 0
- Minor: 1

Both slices sit on the same base, main 6b410b8, which is also the commit each research artefact records, so there is no citation drift. Each slice review reads Complete in round 2 (wp5 with 0 findings, wp3 with 5 Minors). Taken alone, each tree passes its checks. Together they do not. wp5 adds nine required check-in fields to `SessionResponse` and two to `WeekResponse` in the generated contract. wp3 adds test fixtures typed against the old contract. Over wp5's contract, the mobile type check (`npm run typecheck -w @cotraining/mobile`, a step of `node scripts/check.mjs`) fails with two TS2322 errors. Whichever slice lands second turns main's check red.

Unattended run: nobody could be asked. The repository's rules come from the cotraining CLAUDE.md, AGENTS.md, `services/api/AGENTS.md` and `apps/mobile/AGENTS.md`. The procedure comes from the platform's `.claude/skills/rpi-review/SKILL.md` (1.0.8, 1e94c1dec59a) and `rpi-conventions` (1.1.13, 67c025802547). Both equal `SKILLS.lock.json`, and the project copy of rpi-conventions has the same header as the preloaded copy. No Agent tool was available, so every check ran in this context. I diffed each slice with `git -C <slice worktree> diff --cached 6b410b8`, because the slices are staged, not committed. The integration worktree C:/dev/af-wt/w7a-union holds neither slice's changes. I used it only for this log and the findings file.

Integration points checked:

- **Shared files.** Only `docs/DECISIONS.md` is changed by both slices. No code, test, config or lockfile path overlaps: wp5 stays in `services/api/` and `packages/contracts/`, wp3 in `apps/mobile/`.
- **Contracts against the mobile client (F-C1).** wp5's contract change is additive on the wire: no field is removed or renamed, and wp3's runtime guards (`apps/mobile/lib/api/planning.ts:25` and `:33`) check only `id`, `slot_start_at`, `user_id`, `week_start`, `status` and `plans`, so extra fields pass at runtime. For the type checker it is not additive: the new fields have no default, so `schema.d.ts` marks them required, and wp3's `session()` and `week()` fixtures build those types as object literals without them.
- **Session states.** wp5 moves a session through `due`, `live`, `submitted`, `disputed`, `verified`, `missed` (`services/api/cotraining/domain/planned_session.py:45`). wp3 offers a reschedule and mounts `CheckInEntry` only on `status === 'planned'` in a locked week (`apps/mobile/features/plan/SessionRow.tsx:172`, `features/plan/week.ts:151`). wp5 applies `BecomeDue` inline at Start (`services/api/cotraining/domain/checkin.py:66`), so a session not yet started stays `planned` in storage, and a started one no longer offers a move. The server refuses anything the row should have withheld.
- **Week states.** wp5 adds `closed_at` and `streak` to the week. wp3 renders every non-`planning` week as the locked week (`apps/mobile/features/plan/PlanScreen.tsx:200`), so a closed week shows as locked and offers no move, since the offer needs `locked`. The display is correct, but the streak is not shown. That is outside wp3's scope.
- **Check-in routes.** wp3's `CheckInEntry` stub names `/v1/sessions/{session_id}` as the address of the next slice's calls. wp5 adds `/v1/sessions/{session_id}/start|end|approve|dispute` (`packages/contracts/openapi.json`). The two agree.
- **Rules mirrored in the app.** wp3 mirrors `reschedules_per_user_per_week` in `apps/mobile/features/pact/rules.ts`. wp5 changes `services/api/cotraining/settings.py` only by adding check-in keys, so the mirrored value still holds.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- **F-C1 (RT1): the union fails the mobile type check: wp3's session and week fixtures lack the check-in fields that wp5's contract makes required.** See `apps/mobile/lib/testing/fixtures.ts:122` and `:153`. Confidence: 100/100.
  - Why: check #4 (validation evidence), run over the union. I compiled wp3's `apps/mobile` with `@cotraining/contracts` resolved to wp5's `packages/contracts/src`, a scratch tsconfig that extends wp3's own, and wp3's TypeScript (see Validation Re-run). It gives TS2322 at `fixtures.ts(122,3)`: `check_in_mode` and the other eight new session fields are missing. It also gives TS2322 at `fixtures.ts(153,3)`: `closed_at` and `streak` are missing. The same compile of wp3 against its own contract exits 0. `node scripts/check.mjs` runs this type check, so main goes red whichever slice lands second.
  - Recommended action: land wp5-manual-checkin-api first. Then rework wp3-mobile-plan on a base that holds wp5's contract, and give `session()` the nine fields (`started_at`, `ended_at`, `check_in_mode`, `verdict_source`, `verified_at`, `missed_reason`, `dispute_reason` as null; `snap_count` and `reproof_count` as 0) and `week()` `closed_at` and `streak` as null. The fix cannot go into wp3 on today's base: there the new keys are excess properties and fail the same check. A rework round gets its own worktree, and it re-runs `node scripts/check.mjs` and both reviews.

### Major

None.

### Minor

- **F-m1 (RT2): two sections now number W7 decisions from 1, and both slices cite them as plain W7 decision N.** See `apps/mobile/features/plan/week.ts:12` ("W7 decision 2", wp3's day and time chips) and `services/api/cotraining/http/fields.py:65` ("W7 decision 9", wp5's dispute reason). Confidence: 85/100.
  - Why: check #3 (docs ship with the code). Each citation was unambiguous on its own slice's tree. After the union, "W7 decision 2" names two decisions. wp5's `settings.py` already qualifies its section as "W7 (wp5)", but its code citations do not. The W6 union review raised the same pattern (its RT1).
  - Recommended action: the second slice to land adds a References line to its W7 section, as the W4 pact-api section does. Unqualified W7 references in `services/api` mean the check-in section, and in `apps/mobile` the Plan-week section. New citations name the slice. A doc edit is outside the seal fingerprint. It can ride on F-C1's rework round.

## Review team

Posture: union
Findings log: written

- RT1 | BLOCK | confirmed | - | af-reviewer | lead | apps/mobile/lib/testing/fixtures.ts:122 | Over the wp5 contract the wp3 session and week fixtures lack the new required check-in, closed and streak fields, so the mobile type check fails with two TS2322 errors
- RT2 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/features/plan/week.ts:12 | Two W7 sections each number decisions from 1, and both slices cite plain W7 decision N, which after the union names two different decisions
- RT3 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:479 | Both slices insert their W7 section at the same place after base line 479; the second to rebase conflicts there and keeps both blocks unchanged

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- The DECISIONS.md rebase conflict (RT3) — `docs/DECISIONS.md:479` — Confidence: 70/100 — both hunks start at base line 479, so the conflict is certain. It is harmless when both blocks are kept, and docs are outside the seal fingerprint. It is listed so the integrator expects it.

## Documented Deviations (not findings)

- None at the union level. Each slice records its own deviations in its changes log, and its review accepted them. Those include the undeclared paths each touches: wp5's `app/outbox.py`, `app/pact/commands.py` and `tests/http/test_planning_routes.py`, and wp3's `features/auth/ui.tsx`, `features/plan/refusal.ts` and `features/plan/useNow.ts`.

## Outstanding (not findings)

- The slice reviews' own open findings stay in their logs and findings files and are not filed again here (wp3 F-m8 to F-m11 and the rest of its round-2 minors; wp5's Follow-Up notes).
- Landing is an A10 action on a client repository: the fast-forward of each slice into cotraining main is David's.

## Validation Re-run (if performed)

- `node node_modules/typescript/bin/tsc -p apps/mobile/tsconfig.json --noEmit` in the wp3 worktree (wp3 on its own contract): exit 0.
- `tsc -p <scratchpad>/union-tsc/tsconfig.json` from the wp3 worktree. The config extends wp3's `apps/mobile/tsconfig.json`, includes wp3's `apps/mobile` sources, maps `@cotraining/contracts` to a scratchpad copy of wp5's `packages/contracts/src` and takes types from wp3's `node_modules/@types`. Result: exit 2, two errors, TS2322 at `apps/mobile/lib/testing/fixtures.ts(122,3)` (`check_in_mode` missing) and `(153,3)` (`closed_at` missing). Neither worktree was changed.
- No full merged chain was run. A merged tree would need a commit or a further worktree in the client repository, which this stage may not create. The type check is the step the union breaks. The API side is unaffected, because wp3 changes nothing under `services/` or `packages/`.

## Follow-Up Work

### Deferred from scope (planned)

- The check-in key itself, and showing session states beyond `planned` and the week's streak on `/plan`. Source: wp3's `CheckInEntry` stub, slice wp5-manual-checkin-mobile.

### Discovered during review (new)

- Contract fields without a server default become required TypeScript fields, so an additive API slice breaks every mobile fixture of that type. A future API slice that adds response fields should name the mobile fixtures it breaks, or land before the mobile slice that types them. Reason: F-C1. Severity: Critical (this wave).
- Qualify the W7 decision citations by slice (RT2). Reason: two W7 sections in one file. Severity: Minor.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp3-mobile-plan` (it reads this review log as its work list), after wp5-manual-checkin-api lands, on a base that holds its contract.
