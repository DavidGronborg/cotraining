<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r3 | agent: union-review:wp9-retract-and-retention-mobile-r3 -->
# Review: union review of wave wf-wave-wp9-retract-and-retention-mobile-r3

**Slices:** wp9-retract-and-retention-mobile-r3 (worktree C:/dev/af-wt/wp9-retract-and-retention-mobile-r3)
**Slice review:** .rpi-tracking/reviews/2026-12-30/wp9-retract-and-retention-mobile-r3-review.md (in the slice worktree)
**Research:** .rpi-tracking/research/2026-12-30/wp9-retract-and-retention-mobile-r3-research.md (in the slice worktree)
**Repository:** C:/dev/cotraining (external, registered); integration worktree C:/dev/af-wt/w11d-union
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308, slice rounds 1 to 3 staged on top, uncommitted
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, so no two slices change anything in common. The union review therefore checked the slice against what the repository's main branch did after the slice's research commit ea24027: main is now at 5ce5a26, and its changes since ea24027 touch 118 paths. Four of them are also changed by the slice: apps/mobile/AGENTS.md, apps/mobile/lib/i18n/da.ts, apps/mobile/lib/i18n/en.ts and docs/DECISIONS.md. A three-way merge of each (base ea24027, slice index, main), run in the scratchpad and touching neither worktree, merges the first three cleanly. docs/DECISIONS.md conflicts at one place only: both sides append a new section at the end of the file, before the David's decisions section. Keeping both sides unchanged resolves it, which the seal reports as rebased. Only NOTE rows remain.

Commands and the verification come from the slice worktree's CLAUDE.md (external repository). The rpi skills and SKILLS.lock.json were read in the platform checkout. Skill headers loaded: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.13 67c025802547, and both equal the lock. The platform copy of rpi-conventions and the preloaded copy carry the same header.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

### Integration checks

1. **Slice against slice.** There is one slice in the wave, so nothing to cross-check.
2. **Slice against main since ea24027.** Overlapping files:
   - apps/mobile/lib/i18n/en.ts and da.ts: main adds the recap share strings and the verify snaps block (W12b, W12c). The slice adds the top-level accountData block. They are different keys in different hunks, there is no duplicate key, and the merge is clean.
   - apps/mobile/AGENTS.md: main edits the verify and recap rows and adds a snap-area rule. The slice's edits are elsewhere, and the merge is clean.
   - docs/DECISIONS.md: both sides append at the end. Main appends W12a to W12d sections; the slice appends its W11 section. This is the one conflict, and keeping both sides resolves it (RT1).
3. **Main against the slice's dependencies.** The slice imports lib/testing/fixtures.ts (opaque) and the contracts' schema types. Main changes both, but only adds to them: fixtures gains snapSlot and its type, and packages/contracts gains new operations and schemas with no removed line touching an erasure or export schema. Main changes nothing else the slice imports (lib/api/http.ts, lib/auth/session.ts, features/auth/ui.tsx, features/settings/).
4. **The slice's own code (spot-check).** apps/mobile/features/account/queries.ts:18-20 signs out in the hook's own onSuccess. DeleteAccountPanel.tsx:95 calls erase.mutate() with no options, and Keep stays disabled while pending (:84). This agrees with the slice review, which re-ran its checks with the slice staged (73 targeted tests, check.mjs exit 0 with all 18 steps).

## Review team

Posture: union
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:899 | Rebasing onto main conflicts here: main appended its W12a to W12d sections where the slice appends its W11 section; keep both sides as they are so the seal reads rebased
- RT2 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/lib/i18n/en.ts:285 | Main added recap and verify strings to both catalogues since ea24027; the merge is clean and the slice's accountData keys do not collide, but the combined tree has not had a chain run yet

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Below 50 is omitted.)

- After the rebase, the slice's W11 section in docs/DECISIONS.md will follow main's W12 sections, out of wave order — docs/DECISIONS.md:899 — Confidence: 50/100 — wording and order only; the file appends in landing order elsewhere too.

## Documented Deviations (not findings)

- The union review compared the one slice with main's movement since the research commit, because a single-slice wave has no slice pairs. Rationale: integration defects in a single-slice wave can only come from main.

## Outstanding (not findings)

- On a device, leaving Settings by the back gesture while Delete account runs still ends signed out: David, on a TestFlight build against a synthetic account. Carried from the slice's changes log, Manual verification.
- W11 item 7, the lost-202 behaviour, is marked VERIFY (David).
- After the rebase onto main, the integrator runs node scripts/check.mjs on the rebased tree (RT2) before landing. On a client repository the fast-forward is an A10 action David accepts first.

## Validation Re-run (if performed)

- git merge-file over base ea24027, the slice index and main 5ce5a26, for the four overlapping files: three are clean, and docs/DECISIONS.md has one append-at-end conflict.
- git diff ea24027 main on lib/testing/fixtures.ts and packages/contracts: additions only.

## Follow-Up Work

### Deferred from scope (planned)

- None from the union review. The slice's own follow-ups stand in its review.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
