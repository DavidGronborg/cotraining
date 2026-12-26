<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-mobile-signin-profile-r2 | agent: union-review:wp1-mobile-signin-profile-r2 -->
# Review: union review of wave wf-wave-wp1-mobile-signin-profile-r2 (one slice, wp1-mobile-signin-profile-r2)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-mobile-signin-profile-r2-plan.md` (in the slice worktree C:/dev/af-wt/wp1-mobile-signin-profile-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp1-mobile-signin-profile-r2-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-26/wp1-mobile-signin-profile-r2-research.md` (slice worktree)
**Reviewed at commit:** slice HEAD 37ee59e0a386a3a6802240798312c39518b2333a with the round-2 change staged, on branch run/wp1-mobile-signin-profile-r2 of the external repository cotraining; cotraining main at f39af0701096d1c216f31984cd7e8723ecc88f64; merge-base d0b3bd5ae0e7cf7c0586e980801c0200edb8aed0
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The wave has one slice, so the integration surface is the slice against what main gained since its merge-base: wp1-identity-api round 3, wp1-identity-hosting rounds 1 and 2, and wp2-pact-api rounds 1 and 2 (ten commits). The slice lands cleanly on main, the API contract the app consumes did not change, and the only integration defect is a minor one in the decisions log's reference convention.

## Findings

Reported findings carry confidence of 80 or more.

### Critical

- none

### Major

- none

### Minor

- **F-m1 (RT1):** Unqualified W4 decision references in the app become ambiguous on main — `apps/mobile/lib/auth/nonce.ts:2` (new in round 2), also `apps/mobile/lib/auth/providers/google.ts:1`, `apps/mobile/lib/auth/session.ts:3`, `apps/mobile/features/profile/AccountBar.tsx:1` — Confidence: 85/100
  - Why: main's `docs/DECISIONS.md` (wp2-pact-api section, its References paragraph) now says there are two W4 sections, that a reference names the slice ("W4 hosting decision N", "W4 pact-api decision N"), and maps unqualified references only for `infra/` and `services/api`. After this slice lands there are three W4 sections, each numbered from 1, and the app's comments say "W4 decision 6", "W4 decision 9" with no rule saying which section they mean. Neither side was wrong alone: the pact convention landed after this slice branched.
  - Recommended action: a one-sentence addition to this slice's DECISIONS preamble (unqualified W4 references in `apps/mobile` mean the mobile section), or qualify the references as "W4 mobile decision N", in the slice's next round or a follow-up. Not fixed at landing, because an edit at landing makes the seal read integration-edit.

## Review team

Posture: union
Lenses: none run as members; the lead read the slice's round-2 diff from 37ee59e and main's ten commits since d0b3bd5 for what both change
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/lib/auth/nonce.ts:2 | Unqualified W4 decision references in the app are ambiguous once main has three W4 sections; the pact-api References paragraph maps only infra and services api

## Lower-confidence notes (below report threshold)

- none

## Documented Deviations (not findings)

- The stale sentence "The mobile app has no dev sign-in screen yet" is left unedited by the slice (W4 mobile decision 12, file ownership). On main it has moved: `docs/DEPLOY.md:57` in the hosting section's dev sign-in paragraph, and `services/api/AGENTS.md:71`. Decision 12 still names both files correctly; the follow-up stands. Rationale: plan Out of Scope, decision 12.

## Outstanding (not findings)

- The slice review's Outstanding items carry over unchanged: Google sign-in end to end on an iPhone with a real iOS client id (including the nonce in the code-flow ID token), the pill clearance on a Dynamic Island iPhone once WP4 makes live reachable, and David's read of W4 mobile decisions 6, 14 and 15.
- Landing on the cotraining repository is an A10 action David accepts first (the fast-forward of main).

## Validation Re-run (if performed)

- `git cherry -v main HEAD` in the slice worktree: the branch's two identity-api commits (2ca1105, 978c15e) are patch-equivalent to main's (8fa110e, dee7bd2) and drop on rebase; only 37ee59e (mobile round 1) is the slice's own. Pass.
- Simulated rebase with `git merge-tree --write-tree`: 37ee59e onto main with base 978c15e, then the staged round-2 index onto that with base 37ee59e. Both merges exit 0 with no conflict. The rebased tree differs from main only under `apps/mobile/`, `docs/DECISIONS.md`, `docs/RELEASE-IOS.md`, `package-lock.json` and the tracking directory: no `services/`, `infra/` or `packages/` change. Main changed none of the slice's mobile files or `package-lock.json` since the merge-base. Pass. (The probe wrote only unreferenced git objects; no ref, index or working file changed.)
- Contract fidelity on main: the schemas the app imports (`TokenPairResponse`, `ProviderSignIn`, `DevSignIn`, `RefreshRequest`, `LogoutRequest`, `MeResponse`, `MePatch`, `DeviceRegistration`, `DeviceResponse`) are byte-identical between the slice's base 978c15e and main in `packages/contracts/src/schema.d.ts`, and every route the app calls (`/v1/auth/{apple,google,dev,refresh,logout}`, `/v1/me`, `/v1/me/devices`, `/v1/me/devices/{device_id}`) exists in main's `openapi.json`. Main's pact routes are additive. Pass.
- Identity round 3 on main changed only a comment and tests around the timezone validator (`services/api/cotraining/http/fields.py`); the IANA zone the app sends (`apps/mobile/lib/auth/device-zone.ts`) meets the same rule. Pass.
- `docs/DECISIONS.md` after the simulated rebase: the slice's round-2 hunk sits only inside the W4 mobile section, after main's hosting and pact-api sections; no section heading or number collides. Pass.
- I did not re-run `node scripts/check.mjs` on the rebased tree: it would need a checkout outside this stage's writes, and the rebased mobile files are byte-identical to the tree the slice review checked green (485 passed), against contract types that did not change. Assumption recorded below.

## Follow-Up Work

### Deferred from scope (planned)

- The stale dev sign-in sentence in `docs/DEPLOY.md` and `services/api/AGENTS.md` (W4 mobile decision 12). Source: plan Out of Scope.
- The slice review's five minors RT1 to RT5 (2026-12-26 slice review log). Source: that log.

### Discovered during review (new)

- RT1 above: qualify the app's W4 decision references against main's convention. Reason: the pact-api References paragraph landed after the slice branched, Severity: minor.

## Assumptions

- With one minor finding and no conflict, I set the status to Complete; RT1 stays confirmed and open for the next round or a follow-up.
- I took the rebase simulation and the contract comparison as the integration evidence instead of a fresh `check.mjs` run on the rebased tree, for the reason under Validation Re-run.
- The slice's diff base is the research commit 37ee59e; the slice's own round-2 change is the staged index against it, which the slice review covered in full.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
