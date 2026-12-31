<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-signin-live-r1 | agent: union-review:wp1-signin-live-r1 -->
# Review: union review of wave wf-wave-wp1-signin-live-r1 (one slice, wp1-signin-live-r1)

**Related plan:** .rpi-tracking/plans/2026-12-31/wp1-signin-live-r1-plan.md (in worktree C:/dev/af-wt/wp1-signin-live-r1)
**Changes log:** .rpi-tracking/changes/2026-12-31/wp1-signin-live-r1-changes.md (in worktree C:/dev/af-wt/wp1-signin-live-r1)
**Research:** .rpi-tracking/research/2026-12-31/wp1-signin-live-r1-research.md (in worktree C:/dev/af-wt/wp1-signin-live-r1)
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d (the slice's base and research commit; rounds 0 and 1 staged and uncommitted). Repository C:/dev/cotraining main is now 1b0925d, two commits ahead (0c4407e wp4-mobile-start-live and its union log)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

The wave holds one slice, wp1-signin-live-r1 (W15e, integration round 1 of the real sign-in), so no two wave slices can change a file in common. The integration question is the slice against main as it is now and against the other open slices of the same repository (wp4-live-channel-r1, wp4-media-pipeline-r1, wp4-moment-job-r1, all on base e316212). The tree reviewed is consistent with its base; nothing found blocks it. Two of the three Minors are landing work for whoever rebases, not defects in this tree.

Written unattended by af-reviewer in mode union-review. Rules read: the worktree's `CLAUDE.md`, `apps/mobile/AGENTS.md` and `services/api/AGENTS.md`; the verification command is `node scripts/check.mjs` (the repo CLAUDE.md and the slice's research), of which the quick steps were re-run below. Skill text read in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547, both equal to SKILLS.lock.json. The Agent tool is not available to this role; all checks ran in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** rebasing onto main 1b0925d conflicts on one line both sides changed, the `app/` row of the mobile AGENTS file — apps/mobile/AGENTS.md:11 — Confidence: 100/100
  - Why: `git merge-tree --write-tree` of the staged slice tree (as a dangling commit on e316212) against main reports two conflicts. In this one, main (0c4407e) adds `session/[session]` to the guards list of the `app/` row, and the slice adds the W14d magic-link routes and `PushMount` to the same line. It is not two appends: a hand merge is needed, the seal will read `integration-edit` for this file, and the slice needs one more review round after the land rebase.
  - Recommended action: at the land, merge the line by hand (the slice's line plus main's `, recap/[week] and session/[session]`), then run a no-code re-review round so the seal matches.
- **F-m2 (RT2):** four open slices each add their own allowlist entry for the same main-side line, and a keep-both rebase leaves a stale entry that fails the scan — scripts/secret-scan.mjs:93 — Confidence: 95/100
  - Why: this slice, wp4-media-pipeline-r1 and wp4-moment-job-r1 each add a `value` entry matching `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"` with a different reason, and wp4-live-channel-r1 adds a wider one. `allowedBy` returns the first covering entry (secret-scan.mjs:126), so a second entry is never used, `staleEntries` reports it (line 146) and the scan exits 1 (line 243). Main has no entry yet, so the first slice to land is clean and every later one must drop its own entry, which is a changed side and reads `integration-edit`.
  - Recommended action: whoever lands second drops its entry on rebase and takes a re-review round; or a direct fix on main first (one entry), after which every slice drops its own.
- **F-m3 (RT3):** the API rules file still says `acs` refuses anything but an https link base, while round 1 narrowed the rule to exactly `https://<host>/auth/magic-link` — services/api/AGENTS.md:65 — Confidence: 90/100
  - Why: check 3 (docs ship with the code). `config.py:191` now refuses any base that `_is_mailed_link_base` (lines 153-164) rejects: a host-only base, another path, a query or a fragment. The `COTRAINING_MAGIC_LINK_BASE_URL` row (line 65) and the `COTRAINING_EMAIL_SENDER` row (line 66, "an https COTRAINING_MAGIC_LINK_BASE_URL") predate that. The slice review did not list it: the file was not in round 1's changes.
  - Recommended action: name the exact form and decision 16 in both rows, in the land's re-review round (F-m1) or the next round.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: union review, no team)
Fidelity: NOT_RUN (reason: union review, no team)
Second opinion A: NOT_RUN (reason: union review, no team)
Second opinion B: NOT_RUN (reason: union review, no team)
Lenses: none (union review)
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/AGENTS.md:11 | Rebasing onto main 1b0925d conflicts on the app row, which main and the slice both changed on one line; a hand merge reads integration-edit and needs a re-review round
- RT2 | SUGGEST | confirmed | - | af-reviewer | lead | scripts/secret-scan.mjs:93 | Four open slices add their own allowlist entry for the same main-side line; after the first lands, a kept second entry is never used, reads stale and fails the scan
- RT3 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:65 | The API rules file says acs refuses anything but an https link base; round 1 requires exactly the https magic-link path, so rows 65 and 66 are stale
- RT4 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1155 | Rebasing onto main conflicts in DECISIONS where W14d and W15a both add a section before the decisions of David; keep both sections whole so the seal reads rebased
- RT5 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/app/_layout.tsx:38 | The other files main and the slice both changed merge clean as adjacent additions: the root layout, the pill routes test, both i18n files and the API rules file
- RT6 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/test_settings.py:166 | The settings count is 109 here, 115 and 118 in the open wp4 slices; each later land sets a new sum by hand and reads integration-edit for this test
- RT7 | NOTE | dismissed | - | af-reviewer | lead | - | The slice review note that release-ios 455e844 sits on top of the base does not hold: 455e844 is an ancestor of e316212 and already in the reviewed tree

## Lower-confidence notes (below report threshold)

- Jest was not run on the merged tree (that needs a checkout of main plus the slice, which is the land's step). The auto-merged `_layout.tsx` keeps main's `session/[session]` screen beside the two W14d `Stack.Protected` blocks, and the merged `CameraLivePill.routes.test.tsx` adds `magicLinkEnabled` beside main's edits without a shared line — Confidence: 70/100 — read, not run; `node scripts/check.mjs` after the rebase decides it.
- The open wp4-media-pipeline-r1 and wp4-moment-job-r1 slices also change `infra/verify.mjs`, `infra/main.bicep`, `docs/DEPLOY.md`, `services/api/cotraining/composition.py` and `services/api/cotraining/settings.py`; not merged file by file here — Confidence: 60/100 — the order they land in decides who resolves; their own union reviews cover it.

## Documented Deviations (not findings)

- `scripts/secret-scan.mjs` allowlist entry (rule generic-assignment only) — Rationale: main's own wp7-expo-push-sender plan line failed the scan, so check.mjs could not exit 0 on this base (changes log §Additional or Deviating Changes). Its landing cost is F-m2.

## Outstanding (not findings)

- The merged AGENTS.md lines lose no clause of either slice — pending human verification (changes log §Manual verification); F-m1 adds a third side to the `app/` row at the land.
- A mailed link opens the app with the narrowed claim — David, `docs/DEPLOY.md` "Email sender" step 7, on his own iPhone.
- Sign-out order — read in the slice review at `apps/mobile/lib/auth/session.ts:381-387`; main 0c4407e does not touch `session.ts`.
- The land itself: rebase, merge-slice and the fast-forward on the client repository are an A10 action David accepts first.

## Validation Re-run (if performed)

- `git merge-tree --write-tree` of the staged slice tree against main 1b0925d — conflicts in `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`; auto-merged `apps/mobile/app/_layout.tsx`, `apps/mobile/components/CameraLivePill.routes.test.tsx`, `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts`, `services/api/AGENTS.md`
- `node scripts/secret-scan.mjs` (slice worktree) — pass, 1494 files, 0 findings
- `node infra/verify.mjs --self-test` — pass, exit 0
- `node --test apps/web/scripts/write-association.test.mjs apps/web/scripts/verify-export.test.mjs` — pass, 84 of 84
- `node scripts/check.mjs` — not re-run (20+ minutes on the DB the parallel wp4 slices share); the changes log records exit 0 with the slice staged

## Follow-Up Work

### Deferred from scope (planned)

- RT2 of round 0, binding a magic link to its device (contract change) — Source: research §Scope and Success Criteria.

### Discovered during review (new)

- F-m1 to F-m3: land-time work and one doc row pair — Reason: union review against main and the open slices, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
