<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-signin-live-r1 | agent: research:wp1-signin-live-r1 -->
# Research: wp1-signin-live-r1 (integration round 1 of wp1-signin-live)

**Commit:** e316212a355a1cd0230157395972a2a2e240cd0d (round 0's whole slice staged on top, uncommitted)
**Branch:** run/wp1-signin-live-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp1-signin-live-r1)
**Date:** 2026-12-31

Round 0 of wp1-signin-live (real sign-in: Apple name prefill, magic link by ACS mail) reviewed Complete, but its rebase onto main e316212 conflicted with wp7-expo-push-sender and wp7-push-client in six files. The staged tree holds a keep-both hand resolution. This research checks that resolution, finds what is left to merge, and sizes round 0's four Minors. The repo has its own CLAUDE.md; the verification command is `node scripts/check.mjs` (given in the task).

## Scope and Success Criteria

- Scope in: the six conflict files, the duplicated rows in apps/mobile/AGENTS.md, the sign-out and magic-link order in session.ts, the four carried Minors (F-m7 to F-m10), one line for round 1 in the slice's DECISIONS section. Out: scripts/spikes/, new dependencies, migrations, any deploy, az, gh, eas or login call, RT2 (deferred, contract change).
- Assumptions: the staged tree is the only copy of round 0 (no commit of it exists); the "first" of each duplicated AGENTS.md pair is push's wording and the "second" is sign-in's, judged by content below.
- Success criteria:
  - the planner can fix every item without re-investigating;
  - each claim about the resolution has a citation.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --repo <worktree>` exited 2 (its search ran in a stale union worktree, `w14-wp1-signin-live-union`, which has no .git), so the search was run by hand as the skill allows: `git log --all -i -F --grep` and `-S` for `usePendingMagicLink` and `emailConnectionSecretName` return no commit; the slug term hits only the push waves' commit messages (2e4b732, 0d00a6f, e3202f6, e316212), which name this slice as a sibling and are unrelated. No branch `*signin-live*` other than this round's `run/wp1-signin-live-r1` (and the older `run/wp1-mobile-signin-profile` pair, W4, unrelated). Open worktree w15-wp1-signin-live-r1-union is this round's own union worktree.
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - (1) no conflict markers remain in the tree (grep of apps, docs, infra, services returned none); (2) `services/api/tests/test_settings.py:166` says 109, main has 108 (`git show main:...:164`), and the comment at lines 159-163 names both +5 push and +1 email; (3) `infra/verify.mjs:57` holds both `expoAccessTokenSecretName` and `emailConnectionSecretName`, and lines 703 and 707 run `pushSenderProblems` and `emailSenderProblems`; (4) `apps/mobile/app.config.ts:109-110` reads both `COTRAINING_PUSH` and `EXPO_PUBLIC_MAGIC_LINK`, line 169-176 emit the push plugin and `extra.push` and `extra.magicLink`; (5) `apps/mobile/lib/auth/session.ts:35-36` imports `runBeforeSignOut` and `usePendingMagicLink`; (6) three AGENTS.md rows are doubled, as the task says (below).

## Research Questions

- Is the session.ts resolution right, including the order at sign-out?
- Which AGENTS.md lines are doubled, and what does each merged line hold?
- Are the other four conflict files consistent?
- Which of the four Minors are cheap?

## Selected Approach

Keep round 0's resolution as staged, merge the three doubled AGENTS.md rows by hand into one each, fix F-m7, F-m8, F-m9 and F-m10 in this round, and add decision 16 to the W14d section.

**Rationale:** The code files check out (below), so the only defect from the rebase is the doubled text. The Minors are small, local and have their tests next to them. F-m7 is the one that matters: the plan's own step 7 test would catch a wrong path, but a guard costs a few lines in two places, and DEPLOY.md already names the right value.

**Pattern reference:** `services/api/cotraining/adapters/auth/config.py:172` (https guard raising `AuthNotConfigured`) and `infra/verify.mjs:230-232` (the same rule with self-test cases at 508-510).

**Implementation impact (preview, not a plan):**

- `apps/mobile/AGENTS.md` lines 5-6, 12-13, 32-33: three pairs become three single lines.
- `services/api/cotraining/adapters/auth/config.py` (F-m7), `services/api/tests/auth/test_config.py`.
- `infra/verify.mjs` rule at 232 plus self-test cases (F-m7); DEPLOY.md only if its wording needs the path (it already names it).
- `apps/mobile/features/auth/MagicLinkRequestScreen.test.tsx` (F-m8): one fallback-branch case.
- `apps/mobile/lib/auth/providers/apple.test.ts` and the changes log (F-m9): two applied-and-reverted controls, recorded.
- `apps/web/scripts/write-association.mjs:73` and its test, `apps/web/public/staticwebapp.config.json` unchanged (F-m10, optional, see Open Decisions).
- `docs/DECISIONS.md`: one line, decision 16, "Integration round 1".

## Evidence

### Codebase

- `apps/mobile/lib/auth/session.ts:35-36` - both imports present; `signOut` at the `signOut:` entry runs `deps.beforeSignOut()` first (the push unregister DELETE, still with a valid bearer), then bumps `generation`, sets `signingOut`, then `usePendingMagicLink.getState().clear()`, then waits out refreshes, calls the logout and `signedOut(null)`. The push hook runs before anything is revoked or cleared, and the held-link clear does not need the bearer, so the order is right. `defaultDeps.beforeSignOut` is `runBeforeSignOut()` (same file, end of `defaultDeps`). The `SessionDeps` type carries `beforeSignOut?`. The magic-link members (`requestMagicLink`, `signInWithMagicLink`, `PendingSignIn`, `confirmAge` branching on `provider === 'email'`) sit beside them without overlap.
- `apps/mobile/app/_layout.tsx:15,18,38,102-105,123-129,168` - `usePendingMagicLink`, `PushLifecycle`, `useDropMagicLinkWhenSignedIn` and `PushMount` all present; `Stack.Protected guard={magicLinkEnabled() && signedOut}` at 71 and 76.
- `apps/mobile/AGENTS.md:5 and 6` (intro) - line 5 is push's: it ends with the W14b sentence (`wp7-push-client`) and "it grows `features/*` and `modules/dual-capture/`", with no W14d. Line 6 is sign-in's: it ends with the W14d sentence and "it grows `features/*`, `lib/push/` and `modules/dual-capture/`" but has no W14b sentence. Everything before is byte-identical. Merged line: line 6's text with the W14b sentence inserted before the W14d one, keeping line 6's final clause (it already names `lib/push/`).
- `apps/mobile/AGENTS.md:12 and 13` (`app/` row) - line 12 is push's: `PushMount` mounts `lib/push/PushLifecycle...`, and the `+native-intent.ts` sentence names only the invite mapping. Line 13 is sign-in's: the held magic link dropped while signed in, `welcome/email-link.tsx` and `welcome/magic-link.tsx`, the route-name rule and the magic-link native-intent mapping, but no `PushMount`. Merged: line 13 with `; PushMount mounts lib/push/PushLifecycle with the session, the pact and the navigator's readiness` added inside the `_layout.tsx` parenthesis (after the account link).
- `apps/mobile/AGENTS.md:32 and 33` (`lib/auth/` row) - line 32 is push's: `capability.ts (the device report; lib/push/store.ts adds the push token and sends it)`, `sign-out-hooks.ts (work run before a sign-out while the bearer is valid: the push device's DELETE; best effort, at most 3 s)`, `flags.ts (the sign-in switches from extra)`. Line 33 is sign-in's: `flags.ts (..., magicLinkEnabled since W14d)`, `apple-name.ts`, `magic-link.ts`, `pending-magic-link.ts`, and the older `capability.ts (the device report, not sent until WP7)`. Merged: line 33 with push's `capability.ts` wording (the older "not sent until WP7" would be wrong on this tree) and push's `sign-out-hooks.ts` entry added; `session.ts` description may gain "magic link" but need not.
- Other lines of apps/mobile/AGENTS.md were checked for a second pair: the `grep -c` of the three row openers shows two each, so these are the only three.
- `docs/DECISIONS.md` - sections W14c (line 1121), W14b (1136) and W14d (1155) are all present once; W14d decisions run 1-15, so round 1 is decision 16 (it is a keep-both resolution that needed no new rule).
- `services/api/cotraining/adapters/auth/config.py:172` - F-m7: the guard is `magic_link_base_url().startswith("https://")` only. The app parser accepts only `auth/magic-link` and the association claims `/auth/*` (the review's citations: `apps/mobile/lib/auth/magic-link.ts:15`, `write-association.mjs:73`).
- `infra/verify.mjs:230-232` - F-m7 on the infra side: `/^https:\/\/[^\s/]+/` tests the prefix only. Self-test fixtures use `https://links.example.test/auth/magic-link` (line 509-510), so a stricter rule keeps the 'both companions set' case green.
- `infra/verify.mjs:57,703,707` and `apps/mobile/app.config.ts:109-110,169-176` - as in the Premise.

### External

- None. No library or service behaviour is claimed beyond round 0's research.

### Conventions Observed

- A config refusal is an `AuthNotConfigured` naming the variable, never a value - `config.py:150-175`.
- infra/verify.mjs rules come with self-test cases in the same file - `verify.mjs:501-511, 561-566`.
- A negative control is recorded in the changes log as applied-and-reverted with its red result - round 0's changes log, Validation, rework round 2 (per the review's F-m9 text).

## Alternatives Evaluated

### Alternative A: leave the four Minors for a later slice

- Summary: merge only the AGENTS.md rows and the DECISIONS line.
- Pros: the smallest diff, no new seal surface in files already reviewed.
- Cons: F-m7 stays open before the sender is switched on; the fix is five lines.
- Rejected because: the task says fix the Minors if cheap, and all four are.

### Alternative B: take push's lines whole and re-add sign-in's text

- Summary: start from push's version of each pair.
- Pros: none over the chosen way.
- Cons: sign-in's version is longer in the `app/` and `lib/auth/` rows, so more text is re-added and more is lost by a slip.
- Rejected because: starting from sign-in's line and adding push's small additions (above) loses nothing.

## Open Decisions for the User

- F-m10 (narrow the association to `/auth/magic-link`) - Recommendation: do it. Nothing else lives under `/auth` today (review RT30), and a narrower claim leaves later auth web pages on the web. Alternative: keep `/auth/*` and note it. This touches `staticwebapp.config.json` routes only if they need the same narrowing (they need not). Taken unattended on the recommendation; the plan may drop it if the web verify test is costly.
- Re-review need: edits to config.py, verify.mjs, write-association.mjs and tests are new bytes after round 0's seal, so the seal will read `integration-edit` for them; a re-review round is expected anyway (the task calls this a re-review round).

## Potential Next Research

- RT2 (bind a magic link to its device, a contract change) - Reason: login CSRF; must land before the sender is on for anyone but David. Reference: the carried review, Follow-Up Work.
- RT5/RT19 (a second link on a failed open screen) and RT7 (a send-failure metric) - Reason: notes, not Minors. Reference: the carried review.

## Verification note

Run `node scripts/check.mjs` with the slice staged. The parallel wp4 slices share the DB tests: on XX000 or a deadlock in tests/db, or a jest timeout under load, wait and rerun up to 12 times and note each retry in the changes log.
