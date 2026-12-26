<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: review:wp2-mobile-invite-terms-today -->
# Review: Mobile invite flow, pact terms and Today (screens 3, 4, 5)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp2-mobile-invite-terms-today-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp2-mobile-invite-terms-today-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp2-mobile-invite-terms-today-research.md`
**Reviewed at commit:** 2a8fe8e87147f8764f4bb9d4341419688219e107 (the slice staged, not committed; round 2)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4 (team rows RT23, RT25, RT26, RT32)

Round 2. All nine round-1 findings (F-M1 to F-M3, F-m1 to F-m6) are fixed, and I checked each against the code. `node scripts/check.mjs --fast` exits 0 again in my own run, with all 18 steps and 670 mobile tests. Scope is still clean. No member raised a BLOCK, and nothing at Major or above stands. Four minor findings remain. They are confirmed, small and UX-level, and none blocks the slice's goal. I list them below and under Follow-Up so David can weigh them at the gate or give them to a later slice. Repository: external, `C:/dev/cotraining`. Rules come from its `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`. The procedure came from the platform's `.claude/skills/rpi-review/SKILL.md`. I ran unattended with no Agent tool, so I did the five checks in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None. Every plan step and the added Rework 2 row are marked `[x]` in the changes log, and validation ran and passes (checks 1 and 4).

### Major

- None. Round 1's F-M1, F-M2 and F-M3 are fixed (see Re-review 2).

### Minor

- **F-m7 (RT23): with a completed pact as current, Today shows no key, so decision 16's new-pact offer can only be reached through a link.** Evidence: `apps/mobile/features/today/TodayScreen.tsx:85` (the completed line), with `owesSignature` and `owesInvite` both needing `pending` (lines 69-70). The test at `TodayScreen.test.tsx:132-143` asserts zero buttons. `NoPact`, the only other key to `/invite`, shows only when there is no pact (line 66). Confidence: 90/100.
  - Why: the round-1 fix for F-m3 made the invite entry offer Create beside a completed pact (`InviteEntryScreen.tsx:33`, W5 decision 16). No screen leads there, though: a grep for `/invite` in the app finds only `NoPact` and the Share key. The zero-context reviewer raised this as REQUEST_CHANGES. I grade it Minor, as round 1 graded F-m3, because a pact completes only after its full length (four weeks by default) and renewal proper (AC-2.5) is out of scope.
  - Recommended action: a secondary key to `/invite` on Today's completed state, with the Today test changed to match. Or restate decision 16 to say the offer waits for the renewal slice.
- **F-m8 (RT25): the invite entry gives a pair no way on except Back.** Evidence: `apps/mobile/features/pact/InviteEntryScreen.tsx:107`. Confidence: 85/100. With a two-member pending pact or an active pact, the entry shows only the "already in a pact" line. A key to the terms when a signature is owed, or to Today, would remove the dead end. This is rare, because Today sends a pair to the terms and not to `/invite`.
- **F-m9 (RT26): in a pending pact where I have signed and my partner has not, Today does not say it is waiting for the partner.** Evidence: `apps/mobile/features/today/TodayScreen.tsx:69-100`. In that state Today shows the Cast and nothing else (test `TodayScreen.test.tsx:125-130`), while the terms screen says it is waiting for the partner. UX-SPEC 5's "Waiting for Mette" pattern would fit Today too. Confidence: 85/100.
- **F-m10 (RT32, necessity): `CONSENT_TEXT_VERSION` has no reader except its own test.** Evidence: `apps/mobile/features/pact/rules.ts:26`, and a grep finds only `rules.test.ts:47`. Confidence: 95/100. This is an option, not a verdict. W5 decision 5 keeps it on purpose for the `services/api` slice that will send it, so keeping it is defensible.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer: opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test score 872, pinned always, ran; security score 0, dropped (no critical path)
Findings log: written

Round 2. Rows RT1 to RT22 are kept from round 1 with only their status changed. I marked a row `fixed` only after reading the fix and seeing the check pass. No member raised a BLOCK. I fact-checked every second-opinion claim against the code. SO-A's claim at `_layout.tsx:66` is RT9 again. Its claim at `native-intent.ts:13` is confirmed: `node_modules` is present now, and `expo-router/build/types.d.ts:43-46` types the event as `{ path: string; initial: boolean }`, which `parseInvitePath` reads in either form (`invite-link.ts:21-33`). SO-A's `invite-link.ts:30` and SO-B's `invite-link.ts:33` are RT16 again, as are the zero-context reviewer's any-host note and the test lens's `invite-link.test.ts:22` note (RT13). SO-B's `_layout.tsx:62` is RT20 again. SO-B's necessity claim at `rules.ts:26` holds, checked by grep. The fidelity check's `DECISIONS.md:397` note is RT10 again. No claim was dismissed.

Two zero-context citations pointed past the end of their files (`TodayScreen.tsx:242`, `_layout.tsx:208`). I re-cited them to the lines that show the behaviour. The zero-context reviewer's REQUEST_CHANGES on the double navigation (RT24) is a NOTE here. It restates RT9 and RT20, and whether the router reuses a mounted preview for the same code cannot be checked without a device (confidence 60, see the notes).

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/queries.ts:35 | sides returns no partner when the session is signed in with no profile read, so a two-member pending pact reads as alone
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/today/TodayScreen.tsx:68 | with no profile and two members Today shows the waiting-to-join line and Share invite and never offers Sign; no test covers it
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactTermsScreen.tsx:119 | the same no-profile path on the terms screen hides the sign form behind the waiting-to-join line
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/queries.ts:90 | the preview query keys its cache entry by the invite code with the default gcTime, against the slice's own AGENTS.md rule
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/queries.test.tsx:123 | the never-in-the-cache test checks only query data, never the keys or the mutation cache, so it passes trivially
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/queries.ts:26 | a completed pact counts as current forever, so the app offers no way to start a new pact after one completes
- RT7 | NOTE | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/InviteEntryScreen.tsx:31 | alone on the entry screen counts members only, while Today and Terms also count a partner who left, so the two screens disagree
- RT8 | NOTE | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/InvitePreviewScreen.tsx:43 | Accept is offered while the user already has a pact, and after the refetch the terms screen can show the older pact; see RT14
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app/_layout.tsx:67 | a link opened while signed in is held too, so the layout effect replaces to the preview the router is already opening
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/rules.ts:26 | the consent text version is kept and never sent; documented as W5 decision 5, the server part of AC-2.3 stays open
- RT11 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/today/TodayScreen.tsx:81 | Today renders a paused line and a completed line, but its screen test has no case for either status
- RT12 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/pact/InvitePreviewScreen.test.tsx:117 | the offline case waits out the real retry back-off inside an 8 second wait and can flake under load
- RT13 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/pact/invite-link.ts:19 | https links from any host are accepted on purpose, and no test pins the foreign-host case
- RT14 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/features/pact/queries.ts:30 | currentPact takes the first non-ended pact but the server lists oldest first, so a joined or renewed pact loses to an older one
- RT15 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/features/pact/queries.ts:26 | completed counts as current, so the entry screen offers neither create nor a code after a pact completes; confirm W6 covers it
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/pact/invite-link.ts:28 | the https branch accepts any host, wider than the associated-domain config, harmless because the preview is public
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/pact/rules.ts:1 | the mirrored numbers match the current settings defaults, checked
- RT18 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/pact.ts:89 | necessity: getPact is exported but only its own test calls it
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/InvitePreviewScreen.tsx:36 | an accept conflict shows the same expired words as a dead code, which follows the AC-2.2 no-naming rule
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/app/_layout.tsx:70 | a held code is cleared only on the signed-in to signed-out step and can linger in memory after an abandoned sign-in
- RT21 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/components/ScreenHeader.tsx:1 | ScreenHeader sits outside the named folders; the underChrome prop is additive and recorded as plan Open Decision 2
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/auth/session.ts:56 | authed is exposed additively outside the named folders, recorded as plan Open Decision 1
- RT23 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/today/TodayScreen.tsx:85 | with a completed pact as current Today shows its line and no key, so the new-pact offer of decision 16 is reachable only through a link
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app/_layout.tsx:67 | a link opened while signed in navigates twice, and a reused preview for the same code would leave the code held; unverified on a device
- RT25 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/InviteEntryScreen.tsx:107 | with a pair in a pending or active pact the entry shows only the in-a-pact line and offers no way on but Back
- RT26 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/today/TodayScreen.tsx:69 | pending with my signature in and my partner's owed, Today shows both people and nothing else, unlike the terms screen
- RT27 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/InvitePreviewScreen.tsx:44 | if the refetch after Accept does not yet list the joined pact the redirect never fires and Accept shows again with no message
- RT28 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/queries.ts:52 | nothing stops a user in an active pact from accepting or creating another, and the newer one then replaces it on Today; decision 9 asks David
- RT29 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/pact/routes.test.tsx:134 | this case cannot fail on the guard alone, because the terms screen also redirects with no pact; the loading-list case is the real control
- RT30 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/pact/routes.test.tsx:191 | the deep-link route tests seed the held code by hand and no test runs a system link end to end; left to the device check
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/app/+native-intent.ts:13 | the hook assumes the router passes a full URL or a relative path; the installed types give a string path and the parser reads both
- RT32 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/rules.ts:26 | necessity: the consent text version constant is read only by its own test until an API slice records consent
- RT33 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/+native-intent.ts:11 | whether the hook fires for the custom scheme on a device is a manual check for David, with the recorded redirect-route fallback

## Re-review 2

### Re-review 2 status

✅ Complete

The round-1 findings, each read against the code:

- **F-M1, F-m1 (RT1, RT2, RT3): fixed.** `sides` decides `alone` from the members who have not left, whether or not `myId` is known (`queries.ts:79-84`). Today shows the profile-unread line with Retry and offers no Share invite and no Sign (`TodayScreen.tsx:71,86-91`). The terms screen does the same (`PactTermsScreen.tsx:126`, with a test at `PactTermsScreen.test.tsx:69`).
- **F-M2 (RT4): fixed.** The preview query has `gcTime: 0` and an unmount effect that removes its exact key (`queries.ts:135,142`). The AGENTS.md rule and W5 decision 14 now describe exactly that.
- **F-m2 (RT5): fixed.** `cacheText` serialises the query keys and data and the mutation keys, variables and data (`queries.test.tsx:119-122`). Both cache tests use it (lines 198, 209), and the changes log records the controls going red.
- **F-M3 (RT14, RT8): fixed.** `currentPact` ranks running pacts before completed ones, then by last join, then by `created_at` (`queries.ts:42-66`). The Accept redirect waits for the joined pact itself (`InvitePreviewScreen.tsx:44`). W5 decision 9 is restated.
- **F-m3 (RT6, RT15, RT7): fixed as recommended.** The entry offers Create beside a completed pact (`InviteEntryScreen.tsx:33`). Alone comes from `sides` (line 34). The reachability gap the zero-context reviewer found is new finding RT23.
- **F-m4 (RT11): fixed.** An `it.each` covers paused and completed (`TodayScreen.test.tsx:132-143`).
- **F-m5 (RT12): fixed.** The test client uses `retryDelay: 0` (`InvitePreviewScreen.test.tsx:52`).
- **F-m6 (RT18): fixed.** A grep finds no `getPact` left in `apps/mobile`.

Five checks, round 2:

1. Plan coverage. Every step and the added Rework 2 row are marked `[x]`. No blockers.
2. Research fidelity. HEAD is still 2a8fe8e, the research commit, so no citation drifted. The rework stays inside the selected approach (TanStack Query hooks over typed `lib/api` calls).
3. Conventions. The slice's AGENTS.md rule on invite codes and the code now agree. Lint passes with zero warnings.
4. Validation. I re-ran it (below), and it passes.
5. Scope. Nothing staged under `services/`, `infra/` or `apps/web/`. `docs/DECISIONS.md` has 21 insertions and 0 deletions against 2a8fe8e. The working tree equals the index for `apps` and `docs`, and nothing is untracked outside `.rpi-tracking/`.

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The double navigation for a link opened while signed in (RT9, RT24) may leave the code held, if the router reuses an already-mounted preview for the same code and its mount-only `take()` does not run again. Evidence: `apps/mobile/app/_layout.tsx:66-68`, `apps/mobile/features/pact/InvitePreviewScreen.tsx:28-30`. Confidence: 60/100. This depends on the router's behaviour on a device. The code is cleared on sign-out either way.

## Documented Deviations (not findings)

- The query client moved to `lib/query-client.ts`. Rationale: the route tests seed that one instance (changes log, Additional or Deviating Changes).
- `useIssueInvite` takes the pact id at `mutate`. Rationale: the id is only known after the create (same section).
- Accept redirects by render, not in `onSuccess`. Rationale: the navigation must not beat the `hasPact` guard (same section).
- A route case was added that only the guard passes. Rationale: the first guard control stayed green, and that control was fixed (same section).
- The sign-out clear runs only on the step from signed-in to signed-out. Rationale: a code held at a cold start must survive (same section).
- No partner-day loading string. Rationale: there is no partner-day data until W6 (same section).
- `authed` on `SessionState` and `ScreenHeader underChrome` sit outside the named folders. Rationale: plan Open Decisions 1 and 2, W5 decisions 1 and 2.
- Rework 2 added a plan step row and the copy key `pactTerms.meUnknown`. Rationale: changes log, Rework 2.

## Outstanding (not findings)

- Both link forms open the preview on a development build. Pending human verification (David, a device with `COTRAINING_LINK_DOMAIN` set and an association file).
- The copy reads natively in da and en and never shames. Pending human verification (David at gate:experience), now including `pactTerms.meUnknown`.
- Labels, focus order and dynamic type on a device. Pending human verification.
- The consent text version is not sent with a signature. Left over for a `services/api` slice (W5 decision 5).
- May a user hold more than one running pact, or should the API refuse a second? Open for David (W5 decision 9).

## Validation Re-run (if performed)

- `node scripts/check.mjs --fast` (worktree root, slice staged): pass, exit 0, all 18 steps ok, in 78 s. Mobile: 51 suites, 670 tests. The mobile tests include the camera-live route test, the modal guard and the AC-8.5 cases.
- `git diff --cached --name-only` filtered to `services/`, `infra/` and `apps/web/`: empty (grep exit 1).
- `git diff 2a8fe8e --numstat -- docs/DECISIONS.md`: 21 insertions, 0 deletions.
- `git diff --stat -- apps docs`: empty, so the reviewed tree is the staged tree.

## Follow-Up Work

### Deferred from scope (planned)

- Pause, leave and renew UI (AC-2.4, AC-2.5). Source: plan Out of Scope.
- Streak and week projection for Today's band (W6). Source: research Open Decision 2.
- Sending the consent text version (`services/api`). Source: plan Out of Scope.
- The web `/i/{code}` page and the association file (`wp0-web-invite-links`). Source: plan Out of Scope.

### Discovered during review (new)

- A key from Today's completed state to the invite entry, or decision 16 restated (RT23). Reason: the offer exists but no screen leads to it. Severity: Minor.
- A way on from the invite entry for a pair (RT25), and a waiting-for-partner line on Today when only my signature is in (RT26). Reason: UX dead ends found by the zero-context reviewer. Severity: Minor.
- Whether the app should allow more than one running pact per user, or the API should enforce one (RT28). Reason: decision 9 leaves it open. Severity: a product question for David.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
