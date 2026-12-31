<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-mobile-start-live-r1 | agent: union-review:wp4-mobile-start-live-r1 -->
# Review: union review of wave wf-wave-wp4-mobile-start-live-r1 (one slice, wp4-mobile-start-live-r1, onto main e316212)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-mobile-start-live-r1-plan.md` (in the slice worktree C:/dev/af-wt/wp4-mobile-start-live-r1)
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-r1-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-31/wp4-mobile-start-live-r1-research.md` (slice worktree; records commit e316212)
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d (slice staged on run/wp4-mobile-start-live-r1; diffed with git -C on the slice worktree, cached against main)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so the integration surface is the slice against main e316212, which now carries wp7-push-client (0d00a6f), the commit round 0's rebase conflicted with. Five files are changed by both: `apps/mobile/AGENTS.md`, `apps/mobile/app/_layout.tsx`, `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` and `docs/DECISIONS.md`. Each one is whole. No integration defect was found.

- `apps/mobile/AGENTS.md`: the `app/` row appears once and holds both push's `PushMount` clause and the `session/[session]` guard and route entries. The D6 bullet appears once, before the push bullet. Its claim that cotraining-D12 lifted the build lock for the camera session as well as for push, with the real-user lock still standing, matches the decision text (platform `delivery/cotraining/decisions/2026-12-31-2.md:8-9`).
- `apps/mobile/app/_layout.tsx`: the only change against main is the `session/[session]` screen inside the `hasPact` group and its doc-comment entry. Push's `PushMount` is untouched.
- i18n: there is one top-level `session` group in each catalogue, a sibling of `push`, and main had no `session` key before. No key collides.
- `docs/DECISIONS.md`: W14b stays whole. The W15a section follows it, before David's decisions, and its item 15 records round 1.
- Cross-slice semantics: the camera Start's consent fields go into the `session_started` domain event only (`services/api/cotraining/app/checkin/commands.py:446-468`). wp7's `push(... Trigger.session_started ...)` call is separate and carries none of them. The session feature imports nothing from `lib/push`, and `lib/push/boundary.test.ts` still passes, so the push permission's single ask site holds.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- None.

## Review team

Posture: union
Lenses: none (a union review runs no team; the lead read the shared files and the cross-slice paths itself)
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/lib/push/links.ts:56 | A tapped start_session push still opens Today though the camera session route now exists; a named follow-up for the capture or snap-now slices, not a defect

## Lower-confidence notes (below report threshold)

- The push deep link for `start_session` (trigger `slot_starting`) still lands on Today, now that `/session/[session]` exists. Today offers the manual Start and, once an adapter exists, the camera key, so nothing breaks. Routing the tap to the session route is a choice for the capture slices — `apps/mobile/lib/push/links.ts:56` — Confidence: 55/100 — whether the spec wants the deep link to open the session screen is not settled.

## Documented Deviations (not findings)

- `useCameraStart` takes an optional `onSettled`, and F-m11 uses a ref beside the state. Both come from the slice changes log §Additional or Deviating Changes, and the slice review accepted them.

## Outstanding (not findings)

- `node scripts/check.mjs` is red on one secret-scan finding at `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, which is on main. I re-ran the scan: 1504 files, 1 finding, and that line is the only hit. The slice adds none. David decides how to clear it, and the decision affects every W15a slice.
- Manual: David reads the merged D6 bullet (`apps/mobile/AGENTS.md:56`) against cotraining-D12. My reading found it consistent, but the verification is his.
- Carried from the slice review: the session copy needs David's and counsel's read, and AC-X12 is still open. Merging into C:/dev/cotraining is an A10 action that David accepts first.

## Validation Re-run (if performed)

- `npm --workspace @cotraining/mobile test -- lib/push features/session features/pact/routes components/CameraLivePill lib/i18n` (slice worktree) — pass (23 suites, 295 tests)
- `npm --workspace @cotraining/mobile run typecheck` (slice worktree) — pass
- `node scripts/secret-scan.mjs` (slice worktree) — 1504 files, 1 finding (main's wp7 plan line only)
- Not re-run: pytest and the full check.mjs. Parallel slices share the Postgres, and the slice changes log's run 2 covers them.

## Follow-Up Work

### Deferred from scope (planned)

- Carried from the slice review: RT43 of round 0 (a contract change) and RT32 (for wp4-capture-lib).

### Discovered during review (new)

- A `start_session` push could deep link to `/session/<id>` once the camera path is reachable — Reason: the new route and push's links.ts meet here. Severity: note

## Iteration Path

- ✅ Complete → review done. David may proceed with commit and merge, an A10 action on the client repository. First he clears the Outstanding items: the secret-scan line on main and the manual read of the D6 bullet.
