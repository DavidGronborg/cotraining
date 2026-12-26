<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: union-review:wp1-identity-api-r3 -->
# Review: W4 union review, slices wp8-shared-components-r2 and wp2-pact-api (cotraining)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp8-shared-components-r2-plan.md` and `.rpi-tracking/plans/2026-12-22/wp2-pact-api-plan.md`, each in its slice worktree
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp8-shared-components-r2-changes.md` and `.rpi-tracking/changes/2026-12-22/wp2-pact-api-changes.md`, each in its slice worktree
**Research:** `.rpi-tracking/research/2026-12-22/wp8-shared-components-r2-research.md` (commit 98895c4302b1a4c7b58905537637d7ff722f005e) and `.rpi-tracking/research/2026-12-22/wp2-pact-api-research.md` (commit e4b5a902b15abd154bab9cff47c7d17daf2fd563)
**Reviewed at commit:** wp8-shared-components-r2 at 98895c4 and wp2-pact-api at e4b5a90, each with its slice staged and uncommitted; both research commits equal the slice HEADs, so no citation drift; main of C:/dev/cotraining is 1baa0d8
**Review date:** 2026-12-22

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Union review of the two slices of this wave in the external repository cotraining. Each slice was diffed from its research commit with git -C in its own worktree (`git diff --cached HEAD`); the integration worktree C:/dev/af-wt/w4-union holds none of their changes and carries only this log. Both slice reviews read Complete (wp8-shared-components-r2 0/0/5, wp2-pact-api 0/0/2). The rpi-review text (v1.0.8, 1e94c1dec59a) and rpi-conventions (v1.1.13, 67c025802547) were read from the platform's `.claude/skills`; both equal `SKILLS.lock.json`, and the preloaded rpi-conventions copy carries the same header. The repository's own CLAUDE.md names `node scripts/check.mjs` as its verification command. No Agent tool was available, so every check ran in this context.

What the two slices change in common: only `docs/DECISIONS.md`. wp8 rewrites decisions 2 and 5 and adds decision 12 inside its own W3 section; wp2-pact-api adds a new `## W4 decisions (slice wp2-pact-api, 2026-12-22)` section after the identity section its branch carries. The code is otherwise disjoint: wp8 touches 9 files under `apps/mobile/`, wp2-pact-api touches `services/api/` and the generated `packages/contracts/`. The one cross-surface link checked is the mobile app's only contract import, `HealthResponse` in `apps/mobile/lib/api/health.ts:3`: the regenerated contract still exports it (`packages/contracts/src/index.ts:6`, `schema.d.ts:526`), and the contract diff only adds operations and schemas there, so the mobile typecheck is not affected by the pact contract. No verification artefact is shared (no lockfile, snapshot or generated file in both), and neither slice changes `scripts/check.mjs`, the root CLAUDE.md or AGENTS.md.

No integration defect was found. The landing notes below (the `docs/DECISIONS.md` conflict and the pact branch's identity commits) are mechanical, not findings.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: union review runs without a team)
Fidelity: NOT_RUN (reason: union review runs without a team) (af-reviewer, opus)
Second opinion A: NOT_RUN (reason: union review runs without a team)
Second opinion B: NOT_RUN (reason: union review runs without a team)
Lenses: none picked; the lead covered the integration edges itself (the shared file, the contract consumed across the app and the API, shared verification artefacts, the branch base)
Findings log: written (no rows, so the writer writes no file)

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- STAGE-INPUT `declared` for wp2-pact-api lists `services/api/tests/app/identity_support.py`, `tests/test_composition.py`, `tests/db/test_grants.py` and `tests/db/test_uow.py`, which its diff does not change, and omits `services/api/tests/db/test_identity_migration.py`, which it does (the head pin moves from 0002 to 0003, recorded in the changes log at step 6.4) — Confidence: 55/100 — a declared-list drift for the tooling, not a defect; the slice review covered the actual 32-file set.

## Documented Deviations (not findings)

- wp2-pact-api runs on the identity round-3 branch, not on main — Rationale: wp2-pact-api research, assumption 1 (WAVE-PLAN change 9).

## Outstanding (not findings)

- **Landing order: wp2-pact-api carries the identity commits.** Its branch is main plus 4464c7a and e4b5a90 (wp1-identity-api rounds 1 and 2), which are not on main. Its fast-forward lands identity with it, so land identity (run/wp1-identity-api-r3) first, or take both together; merge-slice requires main to be an ancestor of the slice HEAD after the rebase.
- **Landing the second slice conflicts in `docs/DECISIONS.md`.** Simulated with `git merge-file -p` on the staged blobs against main (1baa0d8): exactly one conflict, both branches inserting whole sections at the same line, before `## David's decisions` (wp8 its W3 shared-components section, wp2-pact-api the W3 identity section and the W4 pact section). Keep both sides whole; the `--union` result keeps every section intact but drops the blank line between the wp8 section and the identity heading: add it back. `docs/` is outside the seal fingerprint (`DOCS_PATTERNS` in review-seal.mjs), so this resolution does not turn either seal into integration-edit.
- Each slice's own Outstanding items carry forward unchanged: wp8's AC-4.11 device check (VoiceOver with a modal open, TalkBack with two live regions); wp2-pact-api's handoff to David (hosted migration step for 0003, a shared rate-limit store or one replica, the tick wiring of `expire_pauses` and `complete_due`). On this client repository each land is an A10 action David accepts.

## Validation Re-run (if performed)

- `git merge-file -p` and `git merge-file --union -p` of the three `docs/DECISIONS.md` blobs (main, wp8 index, wp2-pact-api index) in a scratch directory — 1 conflict, as described under Outstanding.
- `node scripts/check.mjs` was not re-run on a combined tree: the slices share no code path and no verification artefact, the only shared file is a doc, and each slice review records its own green run (wp8 `node scripts/check.mjs`, wp2-pact-api `node scripts/check.mjs --full`).

## Follow-Up Work

### Deferred from scope (planned)

- None from this union beyond each slice's own list.

### Discovered during review (new)

- The sibling W4 slices outside this union also edit what wp2-pact-api builds on: run/wp1-identity-hosting-r2 changes `services/api/alembic/versions/0001_domain_events.py` and `0002_identity.py`, and both it and run/wp1-mobile-signin-profile change `docs/DECISIONS.md` and the regenerated contract. Their own union reviews own that check; whichever lands after wp2-pact-api regenerates the contract and re-runs `test_pact_migration.py` and the head pins — Reason: same base commit e4b5a90, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
