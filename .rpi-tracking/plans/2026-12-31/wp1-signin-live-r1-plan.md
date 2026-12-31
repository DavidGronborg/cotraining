<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-signin-live-r1 | agent: plan:wp1-signin-live-r1 -->
# Implementation Plan: wp1-signin-live-r1 (integration round 1 of wp1-signin-live)

**Research:** `.rpi-tracking/research/2026-12-31/wp1-signin-live-r1-research.md`
**Date:** 2026-12-31
**Task kind:** change - integration round: finish a keep-both rebase resolution and close four carried Minors
Recurrence verdict: DOWN - the class "a magic-link base with the wrong path passes every guard and fails silently behind a 202" goes down because both the API config guard and infra/verify.mjs refuse any base other than an https URL on the link host whose path is exactly /auth/magic-link, with tests that fail the class

Worktree: `C:/dev/af-wt/wp1-signin-live-r1` (repo cotraining, branch `run/wp1-signin-live-r1`, cut from main e316212; round 0's slice is staged, uncommitted). All paths below are relative to it. The repo has its own CLAUDE.md: install with `uv sync --project services/api` and `npm ci`, verify with `node scripts/check.mjs`.

## Overview

Keep round 0's staged keep-both resolution, merge the three doubled rows in `apps/mobile/AGENTS.md` into one line each, fix the carried Minors F-m7 to F-m10, and record round 1 as decision 16 of the W14d section.

## Objectives

### User Requirements

- "this is a re-review round. ... conflicts resolved by hand keep-both" in docs/DECISIONS.md, test_settings.py, infra/verify.mjs, app.config.ts, session.ts — Source: task (STAGE-INPUT `task`)
- "check that sign-out runs the push unregister hook and the magic-link flow both, in the right order" — Source: task
- "three rows (the intro paragraph, the app/ row and the lib/auth/ row) appear TWICE ... merge each pair into one line holding both slices' additions" — Source: task
- "Round 0's review is carried ... (Complete, 4 Minor): fix the Minors if cheap." — Source: task
- "Record round 1 in one line in the slice's DECISIONS section." — Source: task
- "Read CLAUDE.md, AGENTS.md, apps/mobile/AGENTS.md, services/api/AGENTS.md; install what CLAUDE.md says." — Source: task
- Bounds: "no real users; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote; never log in to Apple, Google or Expo. Do not edit scripts/spikes/. No new dependency beyond round 0's. No migration." — Source: task
- "Verification: node scripts/check.mjs exits 0 with the slice staged." and the retry rule for tests/db XX000 / deadlock / jest timeout, up to 12 reruns, each noted — Source: task

### Derived Objectives

- The five code conflict files stay as staged: research found them consistent (session.ts order correct: `beforeSignOut()` push DELETE first, then the held-link clear, then logout) — Derived from: research §Evidence, §Premise
- The association claims only `/auth/magic-link` (F-m10) — Derived from: research §Open Decisions (recommendation "do it")
- Everything the round changes is new bytes after round 0's seal, so the slice is re-reviewed — Derived from: research §Open Decisions "Re-review need"

## Root Cause and Fix

N/A - change: an integration round, not a defect fix.

## Context

### Files this plan touches

- `apps/mobile/AGENTS.md` — modify: merge lines 5/6, 12/13, 32/33
- `docs/DECISIONS.md` — modify: add decision 16 after decision 15 of `## W14d decisions` (section at line 1155; decision 15 ends near line 1173)
- `services/api/cotraining/adapters/auth/config.py` — modify: path guard at line 172 (F-m7)
- `services/api/tests/auth/test_config.py` — modify: test at lines 181-197 (F-m7)
- `infra/verify.mjs` — modify: rule at lines 231-233 and self-test cases near 508-510 (F-m7)
- `docs/DEPLOY.md` — modify: line 68 wording of the two refusals (F-m7)
- `apps/mobile/features/auth/MagicLinkRequestScreen.test.tsx` — modify: one fallback-branch case (F-m8)
- `apps/mobile/lib/auth/providers/apple.ts` — temporary control edit, reverted (F-m9); must end byte-identical to its staged version
- `apps/mobile/lib/auth/session.ts` — read-only, plus a temporary control edit at line 314, reverted (F-m9); must end byte-identical
- `apps/mobile/lib/auth/providers/apple.test.ts`, `apps/mobile/lib/auth/session.test.ts` — read-only (the tests the controls must turn red)
- `apps/web/scripts/write-association.mjs` — modify: `AUTH_COMPONENT` (line 27) and header comment lines 3-4 (F-m10)
- `apps/web/scripts/write-association.test.mjs` — modify: line 17 (F-m10)
- `apps/web/scripts/verify-export.mjs` — modify: comment line 13 only (F-m10; the check imports `AUTH_COMPONENT`)
- `apps/web/scripts/verify-export.test.mjs` — modify: lines 159 and 230-235 (F-m10)
- `apps/web/AGENTS.md` — modify: lines 5 and 19, the association path (F-m10)
- `apps/web/components/MagicLinkPage.tsx` — modify: comment line 4 (F-m10)
- `docs/RELEASE-IOS.md` — modify: line 94, "claims `/i/*` and `/auth/*`" (F-m10)
- `.rpi-tracking/changes/2026-12-31/wp1-signin-live-r1-changes.md` — add (Implement's log: the F-m9 controls and every check.mjs retry)
- `apps/web/public/staticwebapp.config.json` — read-only: the `/auth/*` and `/en/auth/*` header routes stay broad on purpose
- `apps/mobile/lib/auth/magic-link.ts`, `apps/mobile/features/auth/MagicLinkRequestScreen.tsx`, `services/api/cotraining/composition.py` — read-only references
- `services/api/tests/test_settings.py`, `apps/mobile/app.config.ts`, `apps/mobile/app/_layout.tsx` — read-only (resolution confirmed by research)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md` (repo root) — install and verify commands, no secrets
- `apps/mobile/AGENTS.md`, `services/api/AGENTS.md`, `apps/web/AGENTS.md` — per-directory rules; docs ship with code
- A config refusal is an `AuthNotConfigured` naming the variable, never its value — `config.py:150-175`
- An infra/verify.mjs rule comes with self-test cases in the same file — `verify.mjs:501-511`
- A negative control is recorded in the changes log as applied-and-reverted with its red result — round 0's changes log, rework round 2
- Synthetic values only (`*.example.test`)

### External dependencies

- None new. `urllib.parse` (stdlib) for the Python guard.

## Adjacent Code

- `services/api/cotraining/composition.py:181` — passes `config.magic_link_base_url()` to the identity commands; unchanged, the guard runs in `email_sender_config` before composition uses it.
- `services/api/cotraining/app/identity/commands.py:332` — `_with_token(base, plain)` appends the token; unchanged. With the stricter guard a base never carries a query or fragment.
- `apps/mobile/lib/auth/magic-link.ts:7,34-45` — the app accepts `auth/magic-link` on any https host; unchanged, the guard now matches it.
- `apps/web/scripts/verify-export.mjs:72` `MAGIC_LINK_ROUTES = ['/auth/*', '/en/auth/*']` and `staticwebapp.config.json:20,27` — the no-referrer/no-store headers stay on all of `/auth/*`; broader headers are harmless and protect any later page. Unchanged.
- `apps/web/scripts/verify-export.mjs:145-148` — checks each of `INVITE_COMPONENT` and `AUTH_COMPONENT`; follows the constant, so code unchanged.
- `apps/mobile/lib/auth/session.ts` sign-out (`beforeSignOut()` then generation bump, `signingOut`, `usePendingMagicLink.getState().clear()`, logout) — research confirmed the order; unchanged.

## Simplest Version Considered

The smallest change meeting the task: merge the three doubled AGENTS.md rows and add the DECISIONS line (research Alternative A). This plan adds the four Minors because the task asks for them "if cheap" and research sized each as small and local: F-m7 is a few lines in two guards plus tests, F-m8 one test case, F-m9 two applied-and-reverted controls with no committed code change, F-m10 one constant plus its tests and four doc/comment mentions.

## Implementation Checklist

### [ ] Phase 0: Setup

<!-- parallelizable: false -->

- [ ] Step 0.1: Read `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`, `services/api/AGENTS.md`; run `uv sync --project services/api` and `npm ci` in the worktree
  - Why: user requirement (read and install what CLAUDE.md says)
  - Success: both commands exit 0; `git -C C:/dev/af-wt/wp1-signin-live-r1 diff --cached --stat` unchanged by them (no lockfile rewrite)
  - Validation: `git -C C:/dev/af-wt/wp1-signin-live-r1 status --short`

### [ ] Phase 1: Merge the doubled AGENTS.md rows

<!-- parallelizable: true -->

- [ ] Step 1.1: In `apps/mobile/AGENTS.md`, replace intro lines 5 and 6 with one line: line 6's text (sign-in's) with push's W14b sentence (the `wp7-push-client` sentence from line 5) inserted directly before the W14d sentence; keep line 6's closing clause "it grows `features/*`, `lib/push/` and `modules/dual-capture/`"
  - Why: user requirement (merge each pair); research §Evidence AGENTS.md:5 and 6
  - Success: exactly one line begins "The CoTraining Expo app"; it holds both "wp7-push-client" and "W14d"
  - Validation: `grep -c "^The CoTraining Expo app" apps/mobile/AGENTS.md` prints 1; `grep "^The CoTraining Expo app" apps/mobile/AGENTS.md | grep -c "wp7-push-client.*W14d"` prints 1
- [ ] Step 1.2: Replace the `app/` rows (lines 12 and 13) with line 13 (sign-in's), adding inside the `_layout.tsx` parenthesis, after the account link, push's clause "; `PushMount` mounts `lib/push/PushLifecycle` with the session, the pact and the navigator's readiness" (copy push's exact wording from line 12)
  - Why: user requirement; research §Evidence AGENTS.md:12 and 13
  - Success: one row starts "| `app/` |", and it names `PushMount`, `welcome/email-link.tsx` and `welcome/magic-link.tsx`
  - Validation: `grep -c '^| `app/` |' apps/mobile/AGENTS.md` prints 1; `grep '^| `app/` |' apps/mobile/AGENTS.md | grep -c 'PushMount.*\|magic-link'` prints 1
- [ ] Step 1.3: Replace the `lib/auth/` rows (lines 32 and 33) with line 33 (sign-in's), swapping its `capability.ts (the device report, not sent until WP7)` for push's `capability.ts (the device report; lib/push/store.ts adds the push token and sends it)` and adding push's `sign-out-hooks.ts (work run before a sign-out while the bearer is valid: the push device's DELETE; best effort, at most 3 s)` entry; keep sign-in's `flags.ts (..., magicLinkEnabled since W14d)`, `apple-name.ts`, `magic-link.ts`, `pending-magic-link.ts`
  - Why: user requirement; research §Evidence AGENTS.md:32 and 33 ("not sent until WP7" is wrong on this tree)
  - Success: one row starts "| `lib/auth/` |"; it names `sign-out-hooks.ts`, `pending-magic-link.ts`, and no longer contains "not sent until WP7"
  - Validation: `grep -c '^| `lib/auth/` |' apps/mobile/AGENTS.md` prints 1; `grep -c "not sent until WP7" apps/mobile/AGENTS.md` prints 0; `grep '^| `lib/auth/` |' apps/mobile/AGENTS.md | grep -c "sign-out-hooks.ts.*\|pending-magic-link"` prints 1
- [ ] Step 1.4: Check no other row of `apps/mobile/AGENTS.md` is doubled
  - Why: research §Evidence ("these are the only three")
  - Success: no table row opener (`| \`...\` |`) appears twice
  - Validation: `grep -o '^| `[^`]*` |' apps/mobile/AGENTS.md | sort | uniq -d` prints nothing

### [ ] Phase 2: F-m7, API guard on the link base path

<!-- parallelizable: true -->

- [ ] Step 2.1: In `services/api/cotraining/adapters/auth/config.py:172`, replace `magic_link_base_url().startswith("https://")` with a check that `urllib.parse.urlsplit(base)` has `scheme == "https"`, a non-empty `netloc`, `path == "/auth/magic-link"`, empty `query` and empty `fragment`, and the base has no whitespace (add `from urllib.parse import urlsplit` with the other imports). Change the message to `f"{MAGIC_LINK_BASE_URL_ENV} must be https://<host>/auth/magic-link with {EMAIL_SENDER_ENV}=acs"` (names the variable, never the value)
  - Why: carried review F-m7 (RT20); research §Selected Approach, pattern `config.py:172`
  - Success: `acs` with `https://links.example.test/auth/magic-link` builds; `https://links.example.test/`, `https://links.example.test`, `https://links.example.test/i/x`, `https://links.example.test/auth/magic-link/` and `https://links.example.test/auth/magic-link?x=1` raise `AuthNotConfigured`
  - Validation: `uv run --project services/api pytest services/api/tests/auth/test_config.py -q`
- [ ] Step 2.2: In `services/api/tests/auth/test_config.py:181-197`, extend the parametrize list of `test_email_sender_acs_needs_an_https_link_base` with the five wrong bases of Step 2.1 (keep the two existing), update the asserted message to the new text, and reword the comment to "Review F-m3, F-m7: ... and any base other than https://<host>/auth/magic-link"
  - Why: F-m7; testable guard for the recurrence verdict
  - Success: 7 parametrized cases pass; the existing acs-success tests using `LINK_BASE` stay green
  - Validation: `uv run --project services/api pytest services/api/tests/auth/test_config.py -q`

### [ ] Phase 3: F-m7, infra guard on the link base path

<!-- parallelizable: true -->

- [ ] Step 3.1: In `infra/verify.mjs:231-233`, replace `/^https:\/\/[^\s/]+/` with `/^https:\/\/[^\s/?#]+\/auth\/magic-link$/` and the problem text with `'emailSender is acs but magicLinkBaseUrl is not https://<host>/auth/magic-link'`
  - Why: F-m7; research pattern `verify.mjs:230-232`
  - Success: the fixture `https://links.example.test/auth/magic-link` passes; a host-only or other-path base is one problem
  - Validation: `node infra/verify.mjs --self-test`
- [ ] Step 3.2: Add two self-test cases after line 510 (comment "Review F-m7: the path must be /auth/magic-link"): `['email sender acs with a host-only link base', emailSenderProblems(emailTemplate, emailOn.replace('https://links.example.test/auth/magic-link', 'https://links.example.test/')).length, 1]` and `['email sender acs with another link path', emailSenderProblems(emailTemplate, emailOn.replace('https://links.example.test/auth/magic-link', 'https://links.example.test/i/magic-link')).length, 1]`
  - Why: verify.mjs convention (rule plus self-test); F-m7
  - Success: self-test prints `ok` for both new names and for "both companions set"
  - Validation: `node infra/verify.mjs --self-test`
- [ ] Step 3.3: In `docs/DEPLOY.md:68`, change "or an https `magicLinkBaseUrl`" to "or a `magicLinkBaseUrl` of the form `https://<host>/auth/magic-link`", and "a link base that is not https" to "a link base that is not `https://<host>/auth/magic-link`"
  - Why: docs ship with the code (CLAUDE.md); F-m7
  - Success: line 68 names the full form twice; no "an https `magicLinkBaseUrl`" left
  - Validation: `grep -c "an https \`magicLinkBaseUrl\`" docs/DEPLOY.md` prints 0

### [ ] Phase 4: F-m8, request-screen fallback test

<!-- parallelizable: true -->

- [ ] Step 4.1: In `apps/mobile/features/auth/MagicLinkRequestScreen.test.tsx`, after the network case (line ~57), add `it('says the sign-in failed on any other answer', ...)`: `requestMagicLink.mockResolvedValue({ ok: false, kind: 'unauthorized' })`, render, `send(TESTER)`, expect the text the screen renders for `auth.error.failed` (read `MagicLinkRequestScreen.tsx` for how it renders that key, including any `{{provider}}` interpolation, and match the same rendered string), and `queryByText(da.auth.magicLink.sent)` is null
  - Why: carried review F-m8 (RT25), `MagicLinkRequestScreen.tsx:45`
  - Success: the new case passes; temporarily changing the fallback at line 45 to `'auth.error.network'` makes it red (record in changes log, revert)
  - Validation: `npm --workspace @cotraining/mobile test -- MagicLinkRequestScreen`

### [ ] Phase 5: F-m9, two applied-and-reverted controls

<!-- parallelizable: true -->

- [ ] Step 5.1: Control A: in `apps/mobile/lib/auth/providers/apple.ts`, add `AppleAuthentication.AppleAuthenticationScope.EMAIL` to `requestedScopes`; run the apple test; expect "asks for the full name only, never the email (W14d)" red; revert with `git -C C:/dev/af-wt/wp1-signin-live-r1 checkout -- apps/mobile/lib/auth/providers/apple.ts` (restores the staged version)
  - Why: carried review F-m9 (RT26), `apple.test.ts:60`
  - Success: red result recorded in the changes log under Validation; `git diff -- apps/mobile/lib/auth/providers/apple.ts` empty after revert
  - Validation: `npm --workspace @cotraining/mobile test -- providers/apple`
- [ ] Step 5.2: Control B: in `apps/mobile/lib/auth/session.ts:314` (`confirmAge`), drop the `, pending.displayName` argument of `completeSignIn`; run the session test; expect "still fills it after the 16+ step" red; revert with `git -C C:/dev/af-wt/wp1-signin-live-r1 checkout -- apps/mobile/lib/auth/session.ts`
  - Why: F-m9 (the name prefill after the 16+ step)
  - Success: red result recorded; `git diff -- apps/mobile/lib/auth/session.ts` empty after revert
  - Validation: `npm --workspace @cotraining/mobile test -- lib/auth/session`

### [ ] Phase 6: F-m10, narrow the association to /auth/magic-link

<!-- parallelizable: true -->

- [ ] Step 6.1: `apps/web/scripts/write-association.mjs:27`: `AUTH_COMPONENT = '/auth/magic-link'`; lines 3-4 comment: "the mailed sign-in link `/auth/magic-link` (W14d, `/auth/magic-link?token=…`)"
  - Why: carried review F-m10 (RT30); research §Open Decisions recommendation
  - Success: built Apple file components are `[{ '/': '/i/*' }, { '/': '/auth/magic-link' }]`
  - Validation: `node --test apps/web/scripts/write-association.test.mjs`
- [ ] Step 6.2: `apps/web/scripts/write-association.test.mjs:17`: expect `{ '/': '/auth/magic-link' }`
  - Why: F-m10
  - Success: test green with the new constant, red with the old
  - Validation: `node --test apps/web/scripts/write-association.test.mjs`
- [ ] Step 6.3: `apps/web/scripts/verify-export.test.mjs`: line 159 fixture `'/auth/*'` → `'/auth/magic-link'`; lines 230-235 test title and expected message to `/auth/magic-link`; add one case: an Apple file with `[{ '/': '/i/*' }, { '/': '/auth/*' }]` is named as lacking `/auth/magic-link` (the old broad claim now fails)
  - Why: F-m10; a test that fails a regression to `/auth/*`
  - Success: all verify-export tests green
  - Validation: `node --test apps/web/scripts/verify-export.test.mjs`
- [ ] Step 6.4: Text mentions of the Apple claim: `apps/web/scripts/verify-export.mjs:13` comment ("/i/* and /auth/magic-link components"), `apps/web/AGENTS.md:5` ("also claims `/auth/magic-link`") and `:19` ("their `/i/*` and `/auth/magic-link` paths"; keep "the `/auth/*` headers"), `apps/web/components/MagicLinkPage.tsx:4` comment, `docs/RELEASE-IOS.md:94` ("claims `/i/*` and `/auth/magic-link`"). Leave every header-route mention of `/auth/*` and `/en/auth/*` as is
  - Why: docs ship with the code; F-m10
  - Success: no text says the Apple file claims `/auth/*`
  - Validation: `grep -rn "claims \`/auth/\*\`\|/i/\* and /auth/\* comp\|claims \`/i/\*\` and \`/auth/\*\`" apps/web docs --include=*.md --include=*.mjs --include=*.tsx` prints nothing (DECISIONS.md decision 5 is history and stays; decision 16 supersedes it)

### [ ] Phase 7: Record round 1

<!-- parallelizable: false -->

- [ ] Step 7.1: In `docs/DECISIONS.md`, `## W14d decisions (slice wp1-signin-live, 2026-12-31)`, add after decision 15 one line: `16. **Integration round 1** (W15e, slice wp1-signin-live-r1): the rebase onto main e316212 kept both sides of wp7-expo-push-sender and wp7-push-client (settings count 109, both verify.mjs senders, both app.config switches, sign-out runs the push unregister hook before the held link is cleared) and merged the three doubled apps/mobile/AGENTS.md rows; the carried Minors are fixed: the link base must be https://<host>/auth/magic-link in config.py and infra/verify.mjs (F-m7), the request screen's fallback is tested (F-m8), two applied-and-reverted controls are recorded (F-m9), and the Apple file claims /auth/magic-link instead of decision 5's /auth/* (F-m10).`
  - Why: user requirement ("one line in the slice's DECISIONS section"); research ("decision 16")
  - Success: one new numbered line 16 in the W14d section; W14b and W14c sections untouched
  - Validation: `grep -c "^16\. \*\*Integration round 1\*\*" docs/DECISIONS.md` prints 1

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Stage the round (`git -C C:/dev/af-wt/wp1-signin-live-r1 add -A -- apps docs infra services`, never `scripts/spikes/`), then run `node scripts/check.mjs` in the worktree
  - Commands: `node scripts/check.mjs`
  - Success: exit 0. If it fails only in tests/db with XX000 on ct_owner or a deadlock, or a jest timeout under load (parallel wp4 slices), wait and rerun, up to 12 times, noting each retry in the changes log
- [ ] Step 8.2: Confirm bounds: `git -C C:/dev/af-wt/wp1-signin-live-r1 diff --cached --stat main` shows no file under `scripts/spikes/`, no lockfile change beyond round 0's, no new migration under `services/api/**/migrations`; the secret scan inside check.mjs is green
- [ ] Step 8.3: Fix minor issues inline (ruff format, eslint, type errors)
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Whole slice verifies — Command: `node scripts/check.mjs` — Traces to: user requirement (Verification)
- One line per doubled row — Command: `grep -o '^| \`[^\`]*\` |' apps/mobile/AGENTS.md | sort | uniq -d` prints nothing, and `grep -c "^The CoTraining Expo app" apps/mobile/AGENTS.md` prints 1 — Traces to: user requirement (merge each pair)
- Path guard, API — Command: `uv run --project services/api pytest services/api/tests/auth/test_config.py -q` — Traces to: F-m7
- Path guard, infra — Command: `node infra/verify.mjs --self-test` — Traces to: F-m7
- Fallback branch tested — Command: `npm --workspace @cotraining/mobile test -- MagicLinkRequestScreen` — Traces to: F-m8
- Association narrowed — Command: `node --test apps/web/scripts/write-association.test.mjs apps/web/scripts/verify-export.test.mjs` — Traces to: F-m10
- F-m9 controls leave no trace — Command: `git -C C:/dev/af-wt/wp1-signin-live-r1 diff -- apps/mobile/lib/auth/session.ts apps/mobile/lib/auth/providers/apple.ts` empty — Traces to: F-m9
- Decision recorded — Command: `grep -c "^16\. \*\*Integration round 1\*\*" docs/DECISIONS.md` prints 1 — Traces to: user requirement

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The merged AGENTS.md lines read as one sentence each and lose no clause of either slice — How to verify: compare each merged line with both of its source lines in `git -C <wt> diff --cached main -- apps/mobile/AGENTS.md` — Traces to: user requirement
- A mailed link opens the app with the narrowed claim — How to verify: David, at DEPLOY.md "Email sender" step 7 on his own iPhone (not in this round: no deploy, no eas) — Traces to: F-m10

## Testing

Characterisation first: before any edit, run `node scripts/check.mjs` once on the staged tree as received and record the result (it is round 0's reviewed behaviour plus the keep-both merge). Then per phase the focused suites named in each step: pytest `test_config.py`, `infra/verify.mjs --self-test`, the mobile jest files, the web `node --test` files. Negative controls: F-m9 A and B (applied, red, reverted); the F-m8 case red when the fallback maps to `network`; the F-m7 cases red when the guard reverts to the prefix test (apply the old line, see the five new pytest cases and two self-test cases fail, revert); the F-m10 new case red with `AUTH_COMPONENT = '/auth/*'`. Each control is recorded in the changes log with its red output and reverted with `git checkout --` of that file from the index.

Why it was not caught: N/A - change: round 0's guards checked only the scheme, which the review found (F-m7)

## Falsifiable Verification

- `acs` refuses a base with any path but `/auth/magic-link`. Fails when: `pytest test_config.py` passes with the guard reverted to `startswith("https://")`, or a parametrized wrong base does not raise
- infra/verify.mjs refuses the same in the parameter file. Fails when: `node infra/verify.mjs --self-test` prints `ok` for the two new cases with the old regex, or prints `FAIL` for "both companions set"
- The request screen shows the failed message for a non-503, non-network answer. Fails when: the F-m8 case stays green with the fallback mapped to `auth.error.network`
- The FULL_NAME-only scope and the post-16+ prefill are each guarded by a test. Fails when: control A or B leaves its named test green
- The Apple file claims only `/auth/magic-link` for sign-in. Fails when: `verify-export.test.mjs` passes with an Apple file holding `/auth/*` instead
- Every doubled AGENTS.md row is one line. Fails when: `uniq -d` over the row openers prints a line
- Sign-out runs the push hook before the held-link clear. Fails when: `session.ts` `signOut` calls `usePendingMagicLink.getState().clear()` before `deps.beforeSignOut()` (read at review; the file is unchanged by this round)

## Bug Class and Guard

N/A - change: an integration round; F-m7 adds its own test-backed guard inside the change

## Risks

- Apple's `/auth/magic-link` component is an exact path; a link with a trailing slash would not open the app — Mitigation: the F-m7 guard refuses a base ending `/`, so every mailed link is `/auth/magic-link?token=…`
- An existing environment with a base other than the exact form would 503 after this ships — Mitigation: `main.dev.bicepparam:33` is `''` and the sender is `log`; DEPLOY.md step 5 already names the exact form
- Parallel wp4 slices load the shared DB and jest — Mitigation: the task's retry rule, each retry noted
- New bytes after round 0's seal — Mitigation: expected; this is a re-review round and every change is listed above for the reviewer
- A control revert restores the wrong content — Mitigation: revert with `git checkout -- <file>` (index = staged round 0), then `git diff -- <file>` empty

## Open Decisions (resolve before implementing)

- F-m10 narrowing — Recommended: do it (research recommendation; nothing else lives under `/auth`, review RT30). Taken unattended. Impact if deferred: the Apple file keeps claiming every future `/auth/*` page for the app; dropping Phase 6 and the F-m10 clause of decision 16 is the fallback if the web tests prove costly.
- Header routes for `/auth/*` and `/en/auth/*` — Recommended: keep them broad (no narrowing of `staticwebapp.config.json` or `MAGIC_LINK_ROUTES`). Impact if deferred: none; no-store/no-referrer on more paths is harmless.
- Exact link-base form (no trailing slash, no query) — Recommended: as Step 2.1. Impact if deferred: a base the app's universal link would not match could pass.

## Out of Scope

- RT2 (bind a magic link to its device) — Reason: contract change, deferred by the carried review; must land before the sender is on for anyone but David
- RT5/RT19 (second link, retry on the open screen) and RT7 (send-failure metric) — Reason: notes, not Minors
- Any edit to the five code conflict files beyond the F-m9 temporary controls (`session.ts`, `app.config.ts`, `_layout.tsx`, `test_settings.py`, the push parts of `verify.mjs`) — Reason: research found the resolution consistent
- Editing W14d decision 5's text — Reason: decisions are history; decision 16 supersedes the `/auth/*` claim
- `scripts/spikes/`, new dependencies, migrations, any deploy, az, gh, eas or login call, any git remote — Reason: task bounds
- Committing, pushing or rebasing — Reason: the main session owns commits
