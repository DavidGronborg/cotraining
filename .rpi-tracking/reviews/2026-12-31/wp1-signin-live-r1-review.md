<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-signin-live-r1 | agent: review:wp1-signin-live-r1 -->
# Review: wp1-signin-live-r1 (integration round 1 of wp1-signin-live)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp1-signin-live-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp1-signin-live-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp1-signin-live-r1-research.md`
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d, with round 0 and round 1 staged and uncommitted, worktree C:/dev/af-wt/wp1-signin-live-r1, repo cotraining
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

Skill text loaded: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547 (platform copy and preloaded copy carry the same header), equal to SKILLS.lock.json. The repo has its own CLAUDE.md; the verification command is `node scripts/check.mjs`, from it and the task.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- none

### Major

- none

### Minor

- **F-m1 (RT18):** the merged intro line of apps/mobile/AGENTS.md ends "it grows `features/*`, `lib/push/` and `modules/dual-capture/` ... in later waves", but `lib/push/` exists since W14b and the same line says so; main's line names only `features/*` and `modules/dual-capture/` — `apps/mobile/AGENTS.md:5` — Confidence: 85/100
  - Why: check 3 (convention, docs ship with code); the keep-both merge took sign-in's older tail. Recommended action: drop `lib/push/` from the tail.
- **F-m2 (RT1):** `verifySource` skips a listed magic-link source that does not exist, and its comment says verifyExport catches that; it does not when only the source is renamed or moved and the exported URL stays — `apps/web/scripts/verify-export.mjs:243` — Confidence: 85/100
  - Why: zero-context finding, verified against lines 239-251. Recommended action: report a missing listed source as a problem.
- **F-m3 (RT2):** decisions 5 and 15 of W14d carry no superseded marker, while decision 16 narrows both; the file marks superseded decisions inline elsewhere (line 386, lines 840-875) — `docs/DECISIONS.md:1163` — Confidence: 80/100
  - Why: check 3; decision 16 names the narrowing, but a reader of decision 5 alone gets round 0's `/auth/*`. Recommended action: add a one-line "Superseded in part by decision 16" note to each.
- **F-m4 (RT8):** the SWA route `/auth/*` is broader than the association's single path; harmless (headers only), but undocumented — `apps/web/public/staticwebapp.config.json:27` — Confidence: 80/100
- **F-m5 (RT9):** the magic-link forbidden-token scan strips only full-line `//` comments, so a trailing comment naming location fails the check (fail-closed false positive) — `apps/web/scripts/verify-export.mjs:216` — Confidence: 80/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test 99.5 (pinned always), ran; security dropped (score 0, no critical path)
Findings log: written

Every member finding was fact-checked against the code; none was dismissed. No member raised a BLOCK. RT8's citation is corrected from line 19 to line 27, where the `/auth/*` route stands. `scripts/secret-scan.mjs` was not in `team.files`; the lead reviewed it (RT16).

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/web/scripts/verify-export.mjs:243 | A listed magic-link source that does not exist is skipped silently, so a renamed page source is never scanned while the export still passes
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1163 | W14d decisions 5 and 15 carry no superseded marker although decision 16 narrows both, unlike the inline markers used elsewhere in the file
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/scripts/verify-export.mjs:249 | Only full-line comments are stripped before the forbidden-token scan; trailing or block comments give a strict-side false positive
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/auth/config.py:160 | The link-base guard and the infra regex accept userinfo and any port text in the host; low risk, the value is set by hand
- RT5 | NOTE | confirmed | - | af-reviewer | test | apps/web/scripts/verify-export.test.mjs:243 | verifyExport still passes an Apple file that claims the broad auth wildcard beside the exact path; only the generator test pins the narrowing
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/session.ts:383 | Sign-out runs the push unregister hook first while the bearer works, then clears the held magic link, then revokes
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/web/scripts/write-association.mjs:27 | The association component, verify-export, the API guard and the infra rule all require the same exact magic-link path
- RT8 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/web/public/staticwebapp.config.json:27 | The SWA auth wildcard route is broader than the single association path; harmless, a comment or test saying so would help
- RT9 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/web/scripts/verify-export.mjs:216 | The bare word location in code or a trailing comment fails the magic-link scan; fail-closed and cheap to live with
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/AGENTS.md:11 | The app and lib/auth rows each appear once after the merge
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/session.ts:382 | The sign-out order is correct for both slices
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/auth/config.py:178 | The exact link-base rule round-trips with the association component and the infra regex
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/web/scripts/write-association.mjs:73 | A mailed link with a trailing slash would not open the app; the API exact-path check prevents that today
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/verify.mjs:57 | Both secret-name parameters are name-only and both sender checks run
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/AGENTS.md:11 | The app and lib/auth rows hold both slices additions
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:93 | Out-of-plan allowlist entry for a variable-name assignment in a plan already on main; documented, goes stale if main fixes it first
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1174 | Decision 16 records round 1 and narrows decisions 5 and 15, which stay as history
- RT18 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/AGENTS.md:5 | The merged intro still lists lib/push as growing in later waves although the same line says it exists since W14b

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- main has moved past the slice's base (455e844, release-ios, on top of e316212); the land rebase may touch `docs/RELEASE-IOS.md` and `docs/DECISIONS.md` again — Confidence: 60/100 — not checked file by file; the merge-slice check will say.

## Five checks

1. **Plan coverage:** every step in the plan has a `[x]` row in the changes log's `## Plan step status`, each with its file in the Modified list; Step 8.0 is an added row, traced in Additional or Deviating Changes. No finding.
2. **Research fidelity:** research commit e316212 equals the review-time HEAD. The selected approach (keep the keep-both resolution, merge the three doubled rows, fix F-m7 to F-m10, add decision 16) is what the diff does. Citations spot-checked: `infra/verify.mjs:57` (both name-only parameters), `apps/mobile/lib/auth/session.ts:35-36` imports and the `signOut` body at 381-387 (push hook, then held-link clear, then revoke), `config.py` guard pattern (now `_is_mailed_link_base`, lines 153-164 and 191). No finding.
3. **Conventions:** the repo CLAUDE.md and the apps/mobile, apps/web and services/api AGENTS.md files; docs ship with the code (DEPLOY.md, RELEASE-IOS.md, both AGENTS.md, DECISIONS.md). F-m1 and F-m3 are doc drift.
4. **Validation:** the changes log records `node scripts/check.mjs` exit 0 with the slice staged, first run, 18 steps; every new guard carries a negative control that went red and was restored. Re-run below.
5. **Scope:** no `scripts/spikes/` path, no lockfile, no migration, no dependency. One out-of-plan edit, documented (below).

## Documented Deviations (not findings)

- `scripts/secret-scan.mjs` allowlist entry for `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"`, rule generic-assignment only — Rationale: main's own `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` (committed by 2e4b732) failed the scan, so check.mjs could not exit 0 on this base; verified that the line is on main and that main's scan has no such entry (from changes log §Additional or Deviating Changes).
- `MAGIC_LINK_PATH` and `_is_mailed_link_base` as a module constant and helper rather than inline — Rationale: Step 2.1, line limit and readability.

## Outstanding (not findings)

- The merged AGENTS.md lines read as one sentence each and lose no clause of either slice — pending human verification (changes log §Manual verification). The lead compared the diff against main: intro, `app/` and `lib/auth/` each appear once and hold both slices' additions; F-m1 is the one stale clause found.
- A mailed link opens the app with the narrowed claim — David, `docs/DEPLOY.md` "Email sender" step 7, on his own iPhone.
- Sign-out order — the lead read `apps/mobile/lib/auth/session.ts:381-387`: the push hook runs first, then the held link is cleared, then the tokens are revoked. Confirmed by reading; the device check stays David's.

## Validation Re-run (if performed)

- `node scripts/secret-scan.mjs` — pass, 1494 files, 0 findings
- `node infra/verify.mjs --self-test` — pass, exit 0
- `node --test apps/web/scripts/write-association.test.mjs apps/web/scripts/verify-export.test.mjs` — pass, 84 pass, 0 fail
- `uv run --directory services/api pytest tests/auth/test_config.py -q` — pass
- `npx jest features/auth/MagicLinkRequestScreen lib/auth/session` (apps/mobile) — pass, 54 of 54
- `node scripts/check.mjs` — not re-run by the lead (20+ minutes on the DB shared with four parallel slices); the changes log records exit 0 with the slice staged

## Follow-Up Work

### Deferred from scope (planned)

- RT2 of round 0 (contract change) — Source: research §Scope and Success Criteria.

### Discovered during review (new)

- F-m1 to F-m5 above; each is a few lines and can ride the next round or the land — Reason: review, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
