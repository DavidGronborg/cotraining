<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-signin-live-r1 | agent: implement:wp1-signin-live-r1 -->
# Changes: wp1-signin-live-r1 (integration round 1 of wp1-signin-live)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp1-signin-live-r1-plan.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp1-signin-live-r1-research.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave; autonomy pause applies to gates, not to plan phases)
**Worktree:** `C:/dev/af-wt/wp1-signin-live-r1` (repo cotraining, branch `run/wp1-signin-live-r1`, base main e316212). The repo has its own CLAUDE.md; install and verify commands come from it (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`).

## Summary

Round 0's keep-both rebase resolution is kept as staged (the five code conflict files are untouched). This round merges the three doubled rows of `apps/mobile/AGENTS.md` into one line each, fixes the four carried Minors (F-m7 link-base path guard in the API and in `infra/verify.mjs`; F-m8 the request screen's fallback test; F-m9 two applied-and-reverted controls; F-m10 the Apple association narrowed from `/auth/*` to `/auth/magic-link`), records round 1 as W14d decision 16, and adds one secret-scan allowlist entry: the scan failed on a file already on main (the wp7-expo-push-sender plan quotes `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"`), so `node scripts/check.mjs` could not exit 0 for any slice on this base.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-31/wp1-signin-live-r1-changes.md` — this log

### Modified

- `apps/mobile/AGENTS.md` — the intro, `app/` and `lib/auth/` rows, each doubled by the rebase, merged into one line each: sign-in's line plus push's W14b sentence; plus `PushMount`; plus push's `capability.ts` wording (replacing "not sent until WP7") and its `sign-out-hooks.ts` entry
- `services/api/cotraining/adapters/auth/config.py` — `MAGIC_LINK_PATH`; `_is_mailed_link_base` (https, a host, path exactly `/auth/magic-link`, no query, fragment or whitespace) replaces the `startswith("https://")` test; the message names the form and the variable, never the value; docstring
- `services/api/tests/auth/test_config.py` — the link-base refusal is parametrized over 7 wrong bases (5 new), with the new message
- `infra/verify.mjs` — the `magicLinkBaseUrl` rule is `^https://[^\s/?#]+/auth/magic-link$`; new problem text; doc comment; two self-test cases (host-only base, another path)
- `docs/DEPLOY.md` — "Email sender" step 5 names the form `https://<host>/auth/magic-link` for both refusals
- `apps/mobile/features/auth/MagicLinkRequestScreen.test.tsx` — new case: an answer other than 503 or network shows `auth.error.failed` with the email provider and not the sent text
- `apps/web/scripts/write-association.mjs` — `AUTH_COMPONENT = '/auth/magic-link'`; header comment
- `apps/web/scripts/write-association.test.mjs` — expects `/auth/magic-link`
- `apps/web/scripts/verify-export.mjs` — comment only (the check follows `AUTH_COMPONENT`)
- `apps/web/scripts/verify-export.test.mjs` — fixture and title/message to `/auth/magic-link`; new case: an Apple file claiming `/auth/*` instead is named
- `apps/web/AGENTS.md` — the Apple file claims `/auth/magic-link`; the header rows keep `/auth/*`
- `apps/web/components/MagicLinkPage.tsx` — comment only
- `docs/RELEASE-IOS.md` — step 12.3: claims `/i/*` and `/auth/magic-link`
- `docs/DECISIONS.md` — W14d decision 16, "Integration round 1", one line
- `scripts/secret-scan.mjs` — one `value` allowlist entry, `generic-assignment` only, for `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"` (see Additional or Deviating Changes)

### Removed

- none

Unchanged on purpose: `apps/mobile/lib/auth/session.ts`, `apps/mobile/lib/auth/providers/apple.ts`, `apps/mobile/features/auth/MagicLinkRequestScreen.tsx` (temporary controls only, each reverted with `git checkout --` to the index and `git diff` empty afterwards), `apps/mobile/app.config.ts`, `apps/mobile/app/_layout.tsx`, `services/api/tests/test_settings.py`, `apps/web/public/staticwebapp.config.json`.

## Validation

### Phase 0: Setup

- `uv sync --project services/api` — pass; `npm ci` — pass (audit notice only); `git status` shows no lockfile change
- Characterisation `node scripts/check.mjs` on the tree as received — **fail at the secret scan**: `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149 generic-assignment ACCE…(49 chars)`. The file is on main e316212 (committed by 2e4b732), unchanged by this slice, so main's own check is red at this step.
- `node scripts/check.mjs --keep-going` (characterisation, the remaining steps): scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy all ok; pytest onwards ran while this round's F-m7 edits were already in the tree (the long DB suite overlapped the edits), so the final run below is the binding one.

### Phase 1: AGENTS.md rows

- `grep -c "^The CoTraining Expo app"` — 1; with `wp7-push-client.*W14d` — 1
- `grep -c '^| \`app/\` |'` — 1; it holds `PushMount` and the magic-link routes
- `grep -c '^| \`lib/auth/\` |'` — 1; holds `sign-out-hooks.ts` and `pending-magic-link.ts`; `grep -c "not sent until WP7"` — 0
- `grep -o '^| \`[^\`]*\` |' | sort | uniq -d` — prints nothing

### Phase 2: F-m7, API guard

- `uv run --directory services/api pytest tests/auth/test_config.py -q` — pass (all)
- Negative control: the guard reverted to `startswith("https://")` — 5 FAILED (`https://links.example.test/`, `https://links.example.test`, `.../i/x`, `.../auth/magic-link/`, `.../auth/magic-link?x=1`); restored from a byte copy, `cmp` equal
- `ruff check`, `ruff format --check` on both files — pass

### Phase 3: F-m7, infra guard

- `node infra/verify.mjs --self-test` — exit 0; "both companions set" ok (0), "host-only link base" ok (1), "another link path" ok (1)
- Negative control: the old regex `/^https:\/\/[^\s/]+/` — the two new cases FAIL (findings 0, expected 1); restored from a byte copy, `cmp` equal, self-test exit 0
- `grep -c "an https \`magicLinkBaseUrl\`" docs/DEPLOY.md` — 0

### Phase 4: F-m8

- `npm --workspace @cotraining/mobile test -- MagicLinkRequestScreen` — 6 passed
- Negative control: fallback `'auth.error.failed'` changed to `'auth.error.network'` in `MagicLinkRequestScreen.tsx` — 1 failed, 5 passed; reverted with `git checkout --`, diff empty
- `npx eslint features/auth/MagicLinkRequestScreen.test.tsx --max-warnings 0` — pass

### Phase 5: F-m9 controls (applied and reverted)

- Control A: `AppleAuthenticationScope.EMAIL` added to `requestedScopes` in `providers/apple.ts` — `npm ... test -- providers/apple`: 1 failed, 7 passed; the red test is "signInWithApple › asks for the full name only, never the email (W14d)". Reverted with `git checkout --`; `git diff --quiet` clean.
- Control B: `, pending.displayName` dropped from `confirmAge`'s provider branch in `session.ts` — `npm ... test -- lib/auth/session`: 1 failed, 47 passed; the red test is "the first-sign-in name (W14d) › still fills it after the 16+ step". Reverted with `git checkout --`; `git diff --quiet` clean.

### Phase 6: F-m10

- `node --test apps/web/scripts/write-association.test.mjs apps/web/scripts/verify-export.test.mjs` — 84 pass, 0 fail
- Negative control: `AUTH_COMPONENT = '/auth/*'` — 3 fail ("an Apple file without the /auth/magic-link path is named", "an Apple file claiming /auth/* instead of /auth/magic-link is named", "unset env gives empty id lists …"); restored from a byte copy, `cmp` equal
- The text grep of Step 6.4 prints nothing outside `docs/DECISIONS.md` (decision 5 is history)

### Phase 7: Decision

- `grep -c "^16\. \*\*Integration round 1\*\*" docs/DECISIONS.md` — 1

### Phase 8: Project-wide validation

- `node scripts/secret-scan.mjs` after the allowlist entry — 0 findings
- `git add -A -- apps docs infra services scripts/secret-scan.mjs` (nothing under `scripts/spikes/`); `git diff --cached --stat main` lists no lockfile, migration or spikes path
- `node scripts/check.mjs` with the slice staged — **pass, exit 0, first run, no retry needed**: "check: all 18 steps ok (--fast)"; secret scan ok; pytest 2689 passed (20 min 22 s, the parallel wp4 slices share the DB); mobile jest 116 suites, 1819 tests passed; web lint, typecheck, test and build ok (`verify-export: ok`)
- The characterisation `--keep-going` run, by contrast, showed `test_email_sender_acs_needs_an_https_link_base` failing for its two old bases: pytest collected the edited test (new message) while the guard edit was mid-way; the staged run above is green

### Manual verification (pending human)

- The merged AGENTS.md lines read as one sentence each and lose no clause of either slice — How to verify: compare each merged line with both source lines in `git -C C:/dev/af-wt/wp1-signin-live-r1 diff --cached main -- apps/mobile/AGENTS.md` — Status: **pending human verification**
- A mailed link opens the app with the narrowed claim — How to verify: David, `docs/DEPLOY.md` "Email sender" step 7 on his own iPhone (no deploy or eas in this round) — Status: **pending human verification**
- Sign-out order (push unregister hook, then the held-link clear, then logout) — read at review in `apps/mobile/lib/auth/session.ts` `signOut`; this round did not change the file — Status: **pending human verification** (research confirmed it)

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | read CLAUDE.md, AGENTS.md, apps/mobile and services/api AGENTS.md; both installs exit 0 |
| Step 1.1 | `[x]` | intro merged |
| Step 1.2 | `[x]` | `app/` row merged |
| Step 1.3 | `[x]` | `lib/auth/` row merged |
| Step 1.4 | `[x]` | no other doubled row |
| Step 2.1 | `[x]` | `config.py` guard |
| Step 2.2 | `[x]` | `test_config.py` 7 cases |
| Step 3.1 | `[x]` | `infra/verify.mjs` rule |
| Step 3.2 | `[x]` | two self-test cases |
| Step 3.3 | `[x]` | `docs/DEPLOY.md` step 5 |
| Step 4.1 | `[x]` | fallback test, with control |
| Step 5.1 | `[x]` | control A, reverted |
| Step 5.2 | `[x]` | control B, reverted |
| Step 6.1 | `[x]` | `AUTH_COMPONENT` |
| Step 6.2 | `[x]` | write-association test |
| Step 6.3 | `[x]` | verify-export tests, new `/auth/*` case |
| Step 6.4 | `[x]` | comment and doc mentions |
| Step 7.1 | `[x]` | decision 16 |
| Step 8.0 (added) | `[x]` | secret-scan allowlist entry (see Additional or Deviating Changes) |
| Step 8.1 | `[x]` | staged; check.mjs result below |
| Step 8.2 | `[x]` | bounds checked below |
| Step 8.3 | `[x]` | nothing to fix inline beyond the docstring reflow |
| Step 8.4 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- `scripts/secret-scan.mjs`: one `value` allowlist entry (rule `generic-assignment` only) for `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"`.
  - Reason: the characterisation run failed at the secret scan on `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, a file committed on main by 2e4b732 and not touched by this slice; the match is an environment-variable name assigned to its constant, not a credential. Without the entry `node scripts/check.mjs` cannot exit 0 on this base, and the verification the task names is exit 0. The entry follows the existing pattern (6b410b8 allowlisted a Key Vault secret name the same way) and carries its reason. If main fixes the same finding first, this entry conflicts or goes stale (the scan fails a stale entry): keep exactly one.
  - Trace: out-of-band (Step 8.1's gate).
- `config.py`: the path is a module constant `MAGIC_LINK_PATH` and the check a helper `_is_mailed_link_base`, rather than inline at the call; the error message is split over two f-strings for the line limit. Trace: Step 2.1.
- `infra/verify.mjs` doc comment over `emailSenderProblems` updated to the new rule; `write-association.mjs` header comment says round 1 narrowed it from `/auth/*`; `apps/web/AGENTS.md` line 5 says so too. Trace: Steps 3.1, 6.1, 6.4.
- MagicLinkRequestScreen test uses kind `unauthorized` as the plan says; the expected text is `da.auth.error.failed` with `{{provider}}` replaced by `da.auth.provider.email`, as the screen renders it. Trace: Step 4.1.
- The characterisation run's pytest and later steps overlapped this round's edits (the DB suite runs long under the parallel wp4 slices); the final staged run is the evidence. Trace: plan §Testing.

## Blockers

- none

## Release Summary

17 files changed by this round on top of round 0's staged slice (15 source and doc files, the secret-scan allowlist, this log). No dependency, no migration, no lockfile change, nothing under `scripts/spikes/`. No deploy, az, gh or eas call was made; no login. Operator notes: an environment whose `COTRAINING_MAGIC_LINK_BASE_URL` (or `magicLinkBaseUrl`) is anything but `https://<host>/auth/magic-link` with `acs` now answers 503 / fails `infra/verify.mjs` (the dev parameter file has `''` and `log`, so nothing changes today); the next web deploy's Apple file claims `/auth/magic-link` instead of `/auth/*`. Every change is new bytes after round 0's seal, so the slice is reviewed again (expected: re-review round).
