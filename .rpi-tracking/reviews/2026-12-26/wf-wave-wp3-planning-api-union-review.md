<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp3-planning-api | agent: union-review:wp3-planning-api -->
# Review: union review of wave wf-wave-wp3-planning-api (two slices, wp3-planning-api and wp8-pact-profile-settings-shell)

**Related plan:** `.rpi-tracking/plans/2026-12-26/SLUG-plan.md` in each slice worktree under C:/dev/af-wt, SLUG being the slice slug
**Changes log:** `.rpi-tracking/changes/2026-12-26/SLUG-changes.md` in each slice worktree
**Research:** `.rpi-tracking/research/2026-12-26/SLUG-research.md` in each slice worktree, each recording commit 4f58fa1d8fae41fc7ed193d622f2bbcd90d45a3a
**Reviewed at commit:** main 4f58fa1d8fae41fc7ed193d622f2bbcd90d45a3a, with each slice staged and uncommitted on its branch run/SLUG at that commit, repo cotraining (C:/dev/cotraining)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Both slices sit on the same base, main 4f58fa1, which is also the commit each research artefact records, so there is no citation drift. Each slice review reads Complete (wp3 round 1, wp8 round 2). This review looks only at what the two slices share. The repository's rules come from the cotraining CLAUDE.md, AGENTS.md and the per-directory AGENTS.md files (`services/api/AGENTS.md`, `apps/mobile/AGENTS.md`). The procedure comes from the platform's `.claude/skills/rpi-review/SKILL.md` (1.0.8, 1e94c1dec59a) and `rpi-conventions` (1.1.13, 67c025802547), both equal to `SKILLS.lock.json`; the project copy of rpi-conventions has the same header as the preloaded copy. I ran unattended with no Agent tool, so every check ran in this context. Each slice was diffed with `git -C <slice worktree> diff --cached 4f58fa1`, because the slices are staged, not committed. The integration worktree C:/dev/af-wt/w6-union holds neither slice's changes and was used only for this log and the findings file.

Integration points checked:

- **Shared files.** Only `docs/DECISIONS.md` is changed by both slices. No code, test, config, contract or lockfile overlaps: wp3 stays in `services/api/` and `packages/contracts/`, wp8 in `apps/mobile/`.
- **DECISIONS.md merge.** Both slices insert their W6 section at the same place, directly before `## David's decisions` (base line 447). In the session scratchpad, wp8's hunk does not apply exactly over wp3's file and applies with fuzz at the shifted offset. The second slice to rebase will conflict there; the integrator keeps both blocks as they are. Docs are outside the seal fingerprint, so this conflict does not refuse a seal.
- **Contracts.** wp3 adds to `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` and removes no line from either: the diff has no deleted lines. wp8 reads `PactResponse` and `me` through those types (`apps/mobile/lib/api/pact.ts`, `lib/auth/session.ts`) and changes no contract, so the mobile type check holds over wp3's contract.
- **The language of the lock push against the Settings language chips.** wp3's `plan_locked` push picks its language from `users.locale`, `en` for exactly `en` and `da` otherwise (`services/api/cotraining/app/planning/tick.py:78`). wp8's Settings screen saves `locale` through `MePatch` with only the catalogue languages `da` and `en` (`apps/mobile/features/settings/SettingsScreen.tsx:97`). The values match, so a member who switches to English on screen 22 gets the English lock push.
- **The partner fallback name.** wp3's push says "your partner" or "din makker" when the partner has no display name (`tick.py:61`). The app's own catalogue uses the same English words (`apps/mobile/lib/i18n/en.ts:178`). The copy is consistent.
- **The pact's dates.** wp8's "Ends" reads `ends_at` as the exclusive local midnight after the last week, citing `services/api/cotraining/app/pact/commands.py`. wp3 does not change that file or the pact's columns, so the meaning holds after the union.
- **Repo-wide checks.** No test in `apps/mobile` reads `docs/DECISIONS.md` or the contracts as text in a way wp3 changes, and wp3's `tests/test_settings.py` key count (83) reads only `services/api/cotraining/settings.py`, which wp8 does not touch. The union adds no cross-file check that a per-slice check could miss.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1): two sections now number W6 decisions from 1, and both slices cite them as plain W6 decision N.** Evidence: `apps/mobile/features/settings/policy-links.ts:3` cites "W6 decision 6" for the policy pages, and `services/api/cotraining/domain/planning.py:9` cites "W6 decision 6" for the whole-week plan rule. wp3 cites W6 decisions 1 to 14 from code, settings and `services/api/AGENTS.md`; wp8 cites decisions 1, 3, 6 and 11 from code, tests and `apps/mobile/AGENTS.md`. Confidence: 85/100.
  - Why: check #3 (docs ship with the code). Each citation was unambiguous on its own slice's tree. After the union, "W6 decision 6" names two different decisions. The W4 sections settled the same problem with a References paragraph and qualified citations (`docs/DECISIONS.md:352`), and the W5 union review raised the same pattern (its RT2).
  - Recommended action: the second slice to land adds a References line to its W6 section, as the W4 pact-api section does: unqualified W6 references in `services/api` mean the planning section and in `apps/mobile` the shell section, and new citations name the slice ("W6 planning decision N", "W6 shell decision N"). A doc edit is outside the seal fingerprint, so it needs no new review round. Not a landing blocker: every citation sits in the subtree of the slice whose section it means.

## Review team

Posture: union
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/features/settings/policy-links.ts:3 | Two W6 sections each number decisions from 1, and both slices cite plain W6 decision N, which after the union names two different decisions
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:447 | Both slices insert their W6 section before the David decisions heading; the second to rebase conflicts there and keeps both blocks unchanged

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- The DECISIONS.md rebase conflict (RT2) — `docs/DECISIONS.md:447` — Confidence: 70/100 — certain to occur, but harmless when both blocks are kept; listed so the integrator expects it.

## Documented Deviations (not findings)

- None at the union level. Each slice's deviations (for wp3 the week row created inside the command, W6 planning decision 3, and the undeclared `adapters/db/config.py` and `tests/http/conftest.py`, both in its changes log; for wp8 the `me` read through the session store, W6 shell decision 9) are recorded in that slice's changes log and accepted in its review.

## Outstanding (not findings)

- The slice reviews' own open minors stay in their logs and findings files and are not filed again here (wp3 F-m1 to F-m5, wp8 F-m7 to F-m10 and the rest of its round-2 minors).
- wp3 decisions 8 and 14 and D-2 are David's: the week-1 shortfall, the hosted tick without a database login (AC-3.2 does not hold hosted until an `infra/` slice), and AC-3.3 met by `plan_locked` only.
- wp8 decision 6: the policy pages do not exist in `apps/web` yet; the Settings rows stay disabled until a link domain and the pages exist. David's before launch.
- Landing is an A10 action on a client repository: the fast-forward of each slice into cotraining main is David's.

## Validation Re-run (if performed)

- No combined chain was run: the slices change disjoint code trees, the contract change is additive, and each slice review re-ran its own checks (wp3 the full pytest suite with the database tests, wp8 `node scripts/check.mjs`, 18 of 18). A merged tree would need a commit or a second worktree in the client repository, which this stage may not create.
- `patch --dry-run -p1` of wp8's DECISIONS.md hunk over wp3's file, in the session scratchpad — applies with fuzz 2 at offset 19; `git apply --check` — refuses, as expected for two inserts at one place.

## Follow-Up Work

### Deferred from scope (planned)

- The hosted tick's `ct_jobs` login and `COTRAINING_DATABASE_URL` — Source: wp3 decision 14, an `infra/` slice.
- Pact leave, pause and renew on `/pact` — Source: wp8 decision 8.

### Discovered during review (new)

- Qualify the W6 decision citations by slice (RT1) — Reason: two W6 sections in one file, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
