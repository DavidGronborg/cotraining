<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: union-review:wp0-mobile-shell -->
# Review: wf-wave-wp0-mobile-shell union review (CoTraining BUILD wave W1a: wp0-mobile-shell and wp0-infra-bicep)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp0-mobile-shell-plan.md` and `.rpi-tracking/plans/2026-12-21/wp0-infra-bicep-plan.md` (each in its slice worktree under C:/dev/af-wt)
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp0-mobile-shell-changes.md` and `.rpi-tracking/changes/2026-12-21/wp0-infra-bicep-changes.md` (each in its slice worktree)
**Research:** `.rpi-tracking/research/2026-12-21/wp0-mobile-shell-research.md` and `.rpi-tracking/research/2026-12-21/wp0-infra-bicep-research.md` (each in its slice worktree)
**Reviewed at commit:** a979753e880c549ae4fc044909fd6bc64908a1ee (cotraining main, the base both research artefacts record; every slice change is uncommitted in its worktree)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The two W1a slices are file-disjoint except for one file, `docs/DECISIONS.md`. The mobile shell changes the root workspace files (`package.json`, `package-lock.json`, `.gitignore`, `scripts/check.mjs`, `CLAUDE.md`, `AGENTS.md`) and `apps/mobile/**`. The infra slice changes `infra/**` (except `compose.yaml`), `.github/workflows/deploy.yml` and `docs/DEPLOY.md`. Neither slice's verification reads the other's files: `scripts/check.mjs` runs the Python checks, the contracts check and the mobile lint, typecheck and test, and `tools/scan.py` walks only `services/api`. `infra/verify.mjs` stays outside `check.mjs` by design (infra decision 7). So the union adds no failing step to either slice's check.

The shared file merges with one textual conflict, which can be resolved by keeping both sides. Both slices insert a new section headed "W1a decisions" at the same place, after W0 decision 10. The infra slice's second hunk, an added line under "Spec inconsistencies", merges cleanly. I checked this by running `git merge-file` on copies of the base and both versions in the session scratchpad. It produced one conflict block, and both blocks are self-contained sections. One Minor finding stands: after the merge, the doc has two lists both called "W1a decisions" and both numbered from 1. Plain cross-references such as "See W1a decision 1" then become ambiguous.

Repository: `C:/dev/cotraining`. The slice worktrees are `C:/dev/af-wt/wp0-mobile-shell` and `C:/dev/af-wt/wp0-infra-bicep`. This log sits in the integration worktree `C:/dev/af-wt/wp1a-union`, which holds neither slice's changes, so each slice was diffed with git -C against its own worktree. The rules come from the cotraining `CLAUDE.md`, `AGENTS.md`, `infra/AGENTS.md` and `apps/mobile/AGENTS.md`. The skill texts were read from the platform: rpi-review v1.0.8 `1e94c1dec59a` and rpi-conventions v1.1.11 `e98bc35f780e`, and both match `SKILLS.lock.json`. Each slice's own review log (both read Complete) covers that slice's five checks. This union review covers what the two change together.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** two sections called "W1a decisions" in docs/DECISIONS.md, each numbered from 1, make W1a cross-references ambiguous after the merge. Evidence: `docs/DECISIONS.md:62` in the wp0-infra-bicep worktree ("See W1a decision 1") and `docs/DECISIONS.md:56` ("decision 12's"), next to wp0-mobile-shell's own `## W1a decisions` at `docs/DECISIONS.md:32`, where decision 1 is Expo SDK 58. Confidence: 85/100.
  - Why: this is a union check of the one file both slices change. Each slice alone has a single "W1a decisions" list. After the merge, the bare reference at infra line 62 could point to either list. The section headings name the slice, so a careful reader can work it out, but the reference itself cannot.
  - Recommended action: qualify the references as "W1a decision 1 (wp0-infra-bicep)", or renumber one section. Do it after both slices land, as a one-line docs edit on main or in the next slice that touches DECISIONS.md. Editing either slice now would be an integration edit and would void that slice's seal.

## Review team

Posture: union
Lenses: none run as members; the lead read the union of both slices, with the shared and root files first
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:62 | Both slices add a section headed W1a decisions numbered from 1; after the merge the bare reference See W1a decision 1 is ambiguous between them

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: listed for the record, not filed as findings. (Below 50 is left out.)

- The mobile slice raises the root `engines.node` to `>=22.13`, but the infra `deploy.yml` sets up no Node version and runs `node infra/verify.mjs` on the runner's default Node. Location: `package.json:9` (mobile) and `.github/workflows/deploy.yml:61` (infra). Confidence: 55/100. `verify.mjs` imports only Node built-ins, and the workflow runs no `npm ci`, so nothing enforces the floor or fails today. A `setup-node` step would keep the two aligned if the workflow ever installs workspaces.
- `docs/RELEASE-IOS.md:81` tells David to set `EXPO_PUBLIC_API_BASE_URL` to the hosted API address "once it exists". Neither document names where that address comes from: the `apiFqdn` deployment output at `infra/main.bicep:584`. Confidence: 60/100. This is a cross-reference between the two slices' docs, not a defect in either slice.

## Documented Deviations (not findings)

- Infra: `deploy.yml` runs on `workflow_dispatch` only, not "on push to main" as SPEC section 5 says. Rationale: D6 makes deploys David's (infra decision 1, recorded under "Spec inconsistencies").
- Mobile: every EAS profile is strict, `development` included (mobile decision 9). Rationale: an EAS development build also needs the real ids.

## Outstanding (not findings)

- **Landing order and the conflict.** Whichever slice lands second hits one rebase conflict in `docs/DECISIONS.md`, after W0 decision 10. Resolve it by keeping both "W1a decisions" sections exactly as written, one after the other. The seal then reports the file as `rebased`. Any other resolution reads as an integration edit and needs a fresh review of that slice.
- Each slice's own Outstanding items still apply. Mobile: David confirms the export-compliance declaration before the first `eas submit` (mobile decision 10). Infra: David confirms the role definition ids in the what-if output, and sets `decommissionDate` before the first deploy.
- Landing is an A10 action on the client repository: David accepts the merge of each slice.

## Validation Re-run (if performed)

- `git merge-file -p` on scratch copies of `docs/DECISIONS.md` (base a979753, mobile, infra): one conflict block, the two W1a sections, which resolves cleanly by keeping both. The Spec inconsistencies hunk merged on its own.
- `node infra/verify.mjs --self-test` in the wp0-infra-bicep worktree: pass. It works on in-memory texts only and makes no cloud call.
- Overlap check: the changed and untracked files of both slices against a979753, excluding the tracking directory. The only common path is `docs/DECISIONS.md`.
- `node scripts/check.mjs` was not re-run on a combined tree, because no tree holds both slices. Each slice's review re-ran its own check green, and neither slice's check reads the other's files (see the status summary above).

## Follow-Up Work

### Deferred from scope (planned)

- Wiring `infra/verify.mjs` into `scripts/check.mjs` or CI: owned by `wp0-ci-secretscan` (infra decision 7).

### Discovered during review (new)

- Qualify or renumber the W1a cross-references in `docs/DECISIONS.md` after both slices land (F-m1). Reason: the two slices add parallel sections with the same name. Severity: Minor.
- Name the `apiFqdn` output in `docs/RELEASE-IOS.md` step 9. Reason: it connects the iOS build to the hosted API. Severity: below the report threshold.

## Iteration Path

- ✅ Complete → review done. David may go ahead with the merge of each slice (an A10 action on cotraining), after he clears the items under "Outstanding". Keep both W1a sections when the DECISIONS.md conflict comes up.
