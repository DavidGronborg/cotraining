<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: union-review:wp4-mobile-live-client -->
# Review: union of wave wf-wave-wp4-mobile-live-client (W16b, slice wp4-mobile-live-client)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md` (in the slice worktree C:/dev/af-wt/wp4-mobile-live-client)
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-mobile-live-client-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2027-01-01/wp4-mobile-live-client-research.md` (slice worktree)
**Reviewed at commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (the research commit and cotraining main; the slice is staged, uncommitted)
**Review date:** 2027-01-01

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Union review, mode union-review, over the one slice STAGE-INPUT `slices` names: `wp4-mobile-live-client` (worktree C:/dev/af-wt/wp4-mobile-live-client, branch run/wp4-mobile-live-client). This log is written in the integration worktree C:/dev/af-wt/w16b-union, which holds none of the slice's changes; the slice was read and diffed with `git -C` in its own worktree, from bf2f5fb, the commit its research records. HEAD, the merge-base with main and cotraining main are all bf2f5fb, so there is no drift and no rebase to check. Skill texts read from the platform checkout: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.13 67c025802547 (the preloaded copy carries the same header); both equal `SKILLS.lock.json`. The slice's own review (round 2, Complete) and its seal hold: `review-seal.mjs verify` printed `HOLDS review afc42194db55`.

With one slice in the union there is no pair inside it that changes a file in common. The integration edges examined are therefore the slice against main and against the two other cotraining slices in flight from the same base: `wp4-dual-capture-module` (same wave W16b, its review reads Needs Rework, so it is not in this union) and `wp4-media-pipeline-r4` (wave W16c). Nothing found stands as a finding; two landing notes are recorded below.

## Findings

Reported findings carry confidence 80 or above. Lower-confidence observations go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Lenses: none run as members; the union lead read the slice's wiring into shared files (the route layout, the route test, Today, both catalogues, AGENTS.md, DECISIONS.md) and the sibling slices' file lists
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/AGENTS.md:56 | The sibling slice wp4-dual-capture-module rewrites this same Boundaries line, so whichever slice lands second needs a hand-merged line and a fresh review round for it
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1249 | Both W16b slices insert a W16b decisions section at the same point; bare W16b decision N references in the live code become ambiguous once both land, as with the repo's several W12a sections

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings.

- None beyond the two rows above, which are landing notes rather than defects in this slice.

## Documented Deviations (not findings)

- The slice's own review lists its deviations (flat frames, per-screen connection, copy keys, the Resume key, the source guard not naming the plaintext store); none of them reaches a file another slice changes.

## Outstanding (not findings)

- Carried from the slice review: David's read of the da and en `live` copy; the partner-sees-it-within-seconds check on a device against a local API with two synthetic testers; the hosted VERIFY items (ingress idle timeout against the 25 s ping, AC-4.13's 10 s p90), which belong to the WP4 gate.
- Landing order with wp4-dual-capture-module (RT1, RT2): when that slice comes back from rework, the second of the two to land resolves `apps/mobile/AGENTS.md` line 56 by hand (a changed line, so its seal reads integration-edit and it is reviewed again), and `docs/DECISIONS.md` by keeping both sections whole, which the seal accepts as rebased.

## Validation Re-run (if performed)

The repository's CLAUDE.md names `node scripts/check.mjs` as the verification. Its database, Python and compose steps were not re-run here: the slice changes nothing under `services/`, `infra/` or `packages/`, and other cotraining worktrees (the media slice) may hold the local database. The steps that cover the slice's paths were run in the slice worktree:

- `npx tsc --noEmit` in `apps/mobile` — pass (exit 0)
- `npx jest` in `apps/mobile`, the whole mobile suite, including the route tests through the real root layout, `CameraLivePill.routes`, the chat and verify realtime guards, `lib/live`'s source guard and `lib/auth/no-async-storage` — pass (138 suites, 2156 tests)
- `npm run lint -w @cotraining/mobile` — pass (`--max-warnings 0`, no output)
- `node scripts/secret-scan.mjs --root .` — pass (1591 files, 0 findings)
- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp4-mobile-live-client --slug wp4-mobile-live-client` (platform checkout) — HOLDS review afc42194db55

Integration checks, each read in the code:

- Route wiring: `app/_layout.tsx` adds `partner` inside the existing `signedIn && hasPact` group and nowhere else; `app/partner.tsx` only re-exports; `features/pact/routes.test.tsx` maps `partner` and proves `/partner` does not exist without a pact. No other in-flight slice edits `_layout.tsx`, the route test, `TodayScreen.tsx` or the catalogues.
- wp4-dual-capture-module: shares only `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` with this slice (RT1, RT2). It changes `app.config.ts` and adds `features/capture` and `modules/dual-capture`; this slice imports neither, and its source guard forbids camera and media imports in `features/live`, so the two meet in no code.
- wp4-media-pipeline-r4: touches nothing under `apps/mobile`; it changes only the docstring of the live channel's `notify` port and adds no server frame, so the client's exact-key frame allow-list (`features/live/frames.ts`) still matches the server. Its only shared file is `docs/DECISIONS.md`, where it appends at another point.
- The snap seam (`features/live/snaps.ts`, `PartnerSnaps.tsx`) draws nothing, and the source guard's media rule (the slice review's RT29) stays for a later mobile media slice to relax in the same change; no in-flight slice does that yet.

## Follow-Up Work

### Deferred from scope (planned)

- Snap images on screen 15 through the `features/live/snaps.ts` seam — Source: plan Out of Scope (the media pipeline's mobile side).

### Discovered during review (new)

- When wp4-dual-capture-module lands after this slice, resolve the shared AGENTS.md Boundaries line by hand and run its review again — Reason: RT1, Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
