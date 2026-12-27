<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-rescue-mobile | agent: union-review:wp5-rescue-mobile -->
# Review: union review of wave wf-wave-wp5-rescue-mobile (one slice, wp5-rescue-mobile)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-rescue-mobile-plan.md` (in worktree C:/dev/af-wt/wp5-rescue-mobile)
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp5-rescue-mobile-changes.md` (in worktree C:/dev/af-wt/wp5-rescue-mobile)
**Research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-mobile-research.md` (in worktree C:/dev/af-wt/wp5-rescue-mobile)
**Reviewed at commit:** dabbfb1f0f5f58219079966e968cd4cbb10c8949 plus the slice's staged changes, compared with cotraining main 4b99ebcefb5c8234e1a73275997fd9629af84d34
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so the integration question is the slice against what landed on main since its research commit dabbfb1: `562e340` (wp6-projections-stats-api-r3) and its union log `4b99ebc`. They share one file, `docs/DECISIONS.md`, where both insert a new section at the same place; nothing else overlaps. Main's contract change is additive only, the slice touches no contract, service, package or infra path, and the slice's mobile suites and typecheck pass again here. Two NOTE rows, no defect.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Lenses: none picked; the union lead reviewed the overlap between the slice and main itself
Findings log: written

Method: `git -C C:/dev/af-wt/wp5-rescue-mobile diff --cached --name-only dabbfb1` (the slice, staged and uncommitted) against `git -C C:/dev/af-wt/wp5-rescue-mobile diff --name-only dabbfb1 main` (57 files, all under services/api, packages/contracts, docs and services/api/AGENTS.md). The intersection is `docs/DECISIONS.md` alone.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:595 | Main and the slice each insert a new decisions section before the David decisions heading at the same line, so the rebase conflicts there; keep both sections whole, main first, or the seal reads integration-edit
- RT2 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/features/pact/PactProfileScreen.tsx:156 | The wave's declared file list omits PactProfileScreen, RescueRowItem and refusal.test; all three are documented changes log deviations inside apps/mobile and the slice review read them

Integration checks that found nothing:

- Contracts: main's diff of `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` removes no line (12 hunks, additions only: stats, recap, forfeits, badges). The recap's `rescued` is optional (`rescued?: number`, main's DECISIONS W7 stats item 16), so no mobile fixture or type the slice uses changes. The slice's mobile typecheck passes in its worktree.
- Semantics: main counts a week as verified plus rescued in the stats and recap, which matches the slice's `weekProgress` (W8 decision 7) and week close (W7 rescue-api decision 8). Main's two live weeks rule (stats item 17 and 20) reads `streak_state` only, and the slice offers a rescue only while its week reads `locked` (W8 decision 10); main does not change week close or the week's status, so that gate still means what the slice review verified.
- Ownership: main touched nothing under `apps/`; the slice touched nothing under `services/`, `packages/`, `infra/` or `apps/web/`.
- Secrets: a pattern scan of the slice's staged files and its five tracking files found no credential-shaped value.

The slice's own review (round 2, Complete, one minor F-m6 on the screen's untested week-error and week-stale states) stands; this union review neither repeats nor reopens it.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- `features/pact/PactProfileScreen.tsx`, `features/rescue/RescueRowItem.tsx` and `features/rescue/refusal.test.ts` changed though the wave's declared list does not name them — Rationale: changes log rework entries (third WeekProgress caller; one rescue-row rule in one place; the claimFailure table for round-1 F-m3).

## Outstanding (not findings)

- Carried from the slice review: David's read of the Danish `rescue` copy; the flow end to end on a device against the local compose API with synthetic users; W8 decision 2 (offer to the partner only, SPEC AC-5.5 says both) for David to confirm.
- At landing: resolve the `docs/DECISIONS.md` conflict by keeping both sections byte for byte (RT1), then `merge-slice.mjs --require review,union-review`.

## Validation Re-run (if performed)

- `npx jest --ci features/rescue features/checkin features/today features/plan features/verify features/pact lib/api/rescue lib/i18n` (from `apps/mobile` in the slice worktree) — pass, 26 suites, 495/0
- `npm run typecheck -w @cotraining/mobile` (slice worktree) — pass
- `git diff dabbfb1 main -- packages/contracts` — additions only
- `node scripts/check.mjs` not re-run: its pytest step shares the compose Postgres with other runs, and main's API change does not reach the mobile code the slice changed.

## Follow-Up Work

### Deferred from scope (planned)

- `missed_at` and a rescue deadline on `SessionResponse` — Source: the slice plan's Out of Scope (API slice).

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
