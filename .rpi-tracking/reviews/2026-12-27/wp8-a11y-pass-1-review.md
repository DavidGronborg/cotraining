<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp8-a11y-pass-1 | agent: review:wp8-a11y-pass-1 -->
# Review: CoTraining accessibility pass 1 (slice wp8-a11y-pass-1)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp8-a11y-pass-1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp8-a11y-pass-1-research.md`
**Reviewed at commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp8-a11y-pass-1 of C:/dev/cotraining)
**Review date:** 2026-12-27 (round 2)

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Round 2. The rework fixes all three round-1 Major findings and every round-1 Minor finding at its cited line:

- The 44 pt floor now comes from `minHeight` and never from slop, and the helper no longer counts slop. Negative controls cover a bare parent and a padded parent.
- Verify, Rescue, Profile and Check-in end each have an iOS announcement test.
- `ErrorText` has its own test file.

Validation is green, and the scope is clean. What is left is three minor findings, in four rows (RT30, RT33, RT34, RT43). None blocks landing. The landing session can tidy them, or pass 2 can pick them up.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below. The round-1 findings F-M1 to F-M3 and F-m1 to F-m10 are fixed (see `## Re-review 2`).

### Critical

None.

### Major

None.

### Minor

- **F-m11 (RT30, RT34):** Stray blank lines remain after rework 2. Evidence:
  - `apps/mobile/features/pact/PactProfileScreen.tsx:222`, after the members header;
  - `apps/mobile/features/pact/PactTermsScreen.tsx:155`, in the StyleSheet;
  - `apps/mobile/features/settings/SettingsScreen.test.tsx:163`, the first line of a test case;
  - `apps/mobile/features/rescue/RescueScreen.test.tsx:147`, after the cold-start wait.

  The changes log says a scan of the slice's files found none, but these four remain. Lint passes and no formatter is configured. Confidence: 100/100
- **F-m12 (RT33):** Only the approved branch of the Verify announcement has an iOS spy test. A wrong `verify.done.disputed` key would be silent in every test. Evidence: `apps/mobile/features/verify/VerifyScreen.tsx:67`; the dispute case at `VerifyScreen.test.tsx:196` spies on nothing. Confidence: 90/100
- **F-m13 (RT43):** necessity option. The explicit `accessibilityLabel` on VerdictLine and WeekProgress repeats the child lines, which an accessible View already reads, so the two can drift apart. Evidence: `apps/mobile/features/checkin/VerdictLine.tsx:52`, `apps/mobile/features/checkin/WeekProgress.tsx:30`. Confidence: 80/100. This is an option, not a defect: the joined name is also what the helper and the tests assert.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test score 365.5 pinned always (ran); security dropped, score 0, reason no critical path. The pick total was 937.4 against a budget of 5; small false, fallback false.
Findings log: written

No member raised a BLOCK in round 2, so there was no BLOCK to re-verify. The round-1 rows keep their text, and only their status changed. A row is `fixed` where I read the fix at the cited line in round 2 and where the round-2 tests cover it. The NOTE rows that ask for a device check or a pass-2 look stay `confirmed`.

I fact-checked every round-2 claim against the tree. Five rows are dismissed because their citation does not resolve to the code it describes. That is the rule round 1 applied to RT22. Each of these claims is still covered:

- Row RT32: `WeekProgress.tsx` has 36 lines. The empty-name filter is at line 28, and the profile form makes the case unreachable.
- Row RT36: `a11y.test.tsx` has 230 lines. The claim stands: no committed test shows `checkEachTest` failing on a bad final state, and the proof lives only in the changes log's scratch controls.
- Row RT40: TextLink is at `ui.tsx:92`, and RT23 already holds the claim.
- Row RT41: ErrorText is at `ui.tsx:82`, and RT5 already holds the claim.
- Row RT44: TextLink's label is at `ui.tsx:95`, and the claim folds into the RT43 option.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/profile/AccountBar.tsx:35 | AccountBar links reach 44 pt only through slop below the bar, which has no bottom padding; RN says slop never extends past the parent, so the real target is about 34 pt
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/lib/testing/a11y.ts:164 | hitArea adds hitSlop without checking the parent has room for it, so the 44 pt check passes for slop the platform clips
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/settings/SettingsScreen.tsx:63 | Policy rows stack with an 8 pt gap and 16 pt slop each, so their touch areas overlap, and the block has no padding to hold the last row's slop
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/settings/SettingsScreen.test.tsx:38 | The Link mocks drop href and onPress under asChild, so no test shows TextLink still navigates; the Settings mock also overwrites its testID
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/auth/ui.tsx:82 | ErrorText announces only plain string children; an array or element child is silent on iOS, which is neither tested nor documented
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/checkin/VerdictLine.tsx:59 | VerdictLine uses line text as React key; two identical lines would give a duplicate-key warning, so a fixed slot key is safer
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/AGENTS.md:106 | The Expo install rule is split over two lines and the second starts with a stray space
- RT8 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/checkin/WeekProgress.tsx:36 | Stray blank lines before closing braces and after JSX blocks, a double blank in Rescue Offer, and a blank line splitting the Rescue imports
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/rescue/RescueScreen.test.tsx:1 | The 5 s timeout on the first Rescue wait treats a cold-start flake under the full parallel chain; the slow first read is worth tracking
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/checkin/VerdictLine.tsx:1 | VerdictLine and WeekProgress are shared with Today and Plan week, so their grouping into one element reaches those screens too; pass 2 should check them with VoiceOver
- RT11 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/features/verify/VerifyScreen.tsx:67 | The Verify, Rescue, Profile saved and Session ended announcements have no test that they speak once and stay silent on mount
- RT12 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/features/auth/ui.tsx:82 | ErrorText now announces on mount, which changes every error state, yet no test asserts it speaks once per error or stays silent for a non-string child
- RT13 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/components/PactBand.test.tsx:41 | The main StreakChip and PactBand describe.each renders every streak state but has no checkEachTest, although the changes log says every describe calls it
- RT14 | NOTE | fixed | - | af-reviewer | test | apps/mobile/features/checkin/CheckInPanel.test.tsx:89 | The Platform.OS replacement here and in the Settings test is never restored; harmless only because the preset default is ios
- RT15 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/rescue/RescueScreen.test.tsx:137 | The cold-start flake is handled by a 5 s timeout on one wait; a chain-level worker cap would treat the cause
- RT16 | NOTE | fixed | - | af-reviewer | test | apps/mobile/lib/testing/a11y.ts:247 | checkEachTest has no direct test of its redirect skip or its nothing-rendered skip
- RT17 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/auth/AgeScreen.test.tsx:52 | A findByText argument is split across lines with no indent, and stray blank lines remain in the CheckInPanel and Settings tests
- RT18 | NOTE | fixed | - | af-crosscheck | fidelity | apps/mobile/features/checkin/VerdictLine.tsx:60 | The lines are keyed by their own text; a collision is unlikely because the lines differ by construction
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | - | The first Rescue case's wait was lengthened to 5 s to get the chain green, a timing workaround the changes log documents
- RT20 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/testing/a11y.ts:164 | The hit area is computed from style because jest has no layout, so a device pass still has to confirm the 44 pt targets and dynamic type
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/ScreenHeader.tsx:1 | ScreenHeader no longer caps its title at two lines, so out-of-scope screens wrap long titles too; pass 2 should look at their layouts
- RT22 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | apps/mobile/features/checkin/WeekProgress.tsx:254 | Stray blank line before the WeekProgress closing brace; the citation does not resolve because the file has 37 lines, and the claim stands as RT8
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/auth/ui.tsx:103 | TextLink relies on the link role and slop reaching the host through Link asChild; the device check under VoiceOver and TalkBack should confirm it
- RT24 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/WeekProgress.tsx:36 | Stray blank lines in WeekProgress, a11y.ts and several screens; the mobile chain has no formatter, so they pass lint
- RT25 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/profile/AccountBar.tsx:1 | AccountBar now renders TextLink in the layout, so Today, Plan, Streak and Recap inherit it; rerun the sibling slice's tests after both land
- RT26 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/auth/ui.tsx:94 | ErrorText does not re-announce a repeated identical error while it stays mounted; a decision note would be enough
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/VerdictLine.tsx:55 | VerdictLine and WeekProgress are one accessible element each; the device check should confirm the joined phrase reads well in da and en
- RT28 | NOTE | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/testing/a11y.ts:249 | checkEachTest relies on a describe-level afterEach running before the root cleanup; a one-test sanity case would pin that order
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/testing/a11y.ts:96 | necessity: hit-area checking from style passes a control whose real size differs; keep the check and rely on the device pass, with no layout simulation
- RT30 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:222 | Stray blank lines remain after rework 2: in the PactProfile members block, in the PactTerms StyleSheet at line 155 and as the first line of a Settings test case at line 163
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/rescue/RescueScreen.test.tsx:146 | The first Rescue wait keeps its 5 s timeout; the slow cold first render is observed, its cause is the author's belief and is not shown
- RT32 | NOTE | dismissed | - | af-reviewer | zero-context | apps/mobile/features/checkin/WeekProgress.tsx:318 | The citation does not resolve, the file has 36 lines; the empty-name claim holds at line 28 and is unreachable because the profile form refuses empty names
- RT33 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/verify/VerifyScreen.tsx:67 | Only the approved branch of the Verify announcement has an iOS spy test; the disputed key stays untested
- RT34 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/rescue/RescueScreen.test.tsx:147 | A stray blank line follows the cold-start wait in the first Rescue case, although the changes log says the stray test blank lines were removed
- RT35 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/profile/ProfileScreen.test.tsx:75 | The iOS spy and Platform.OS are restored only at the end of the test body, so a failing assertion leaks the mock into later cases
- RT36 | NOTE | dismissed | - | af-reviewer | test | apps/mobile/lib/testing/a11y.test.tsx:236 | The citation does not resolve, the file has 230 lines; the claim that no committed test shows checkEachTest failing holds and is recorded in the prose
- RT37 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/testing/a11y.test.tsx:88 | The test name about a text link with no slop is stale now that slop is never counted; the assertion is still right
- RT38 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/components/motion-guard.test.ts:1 | Reduced motion is covered only by a static scan, acceptable because no motion exists in the in-scope code
- RT39 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/home/HomeScreen.tsx:34 | Two Pressables on the unrouted HomeScreen have roles but no labels; the changes log lists them for a clean-up slice
- RT40 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | apps/mobile/features/auth/ui.tsx:147 | The citation is a style line, TextLink is at line 92; the Link asChild merge claim holds and stands as RT23
- RT41 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | apps/mobile/features/auth/ui.tsx:137 | The citation is a style line, ErrorText is at line 82; the string-only claim holds and stands as RT5, now documented and tested
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/testing/a11y.ts:154 | The hit area is computed from style with no layout, so a clipping or shrinking parent is invisible; the device check confirms
- RT43 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/checkin/VerdictLine.tsx:52 | necessity: the explicit label repeats the child lines an accessible View already reads and can drift from them; the same holds on WeekProgress
- RT44 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/features/auth/ui.tsx:150 | The citation is a style line, the TextLink label is at line 95; the duplicate-label option folds into RT43

## Lower-confidence notes (below report threshold)

- On iOS, React Native's RCTView hit-testing enters subviews outside the parent when the parent does not clip, so the AccountBar slop may have worked there: `apps/mobile/features/profile/AccountBar.tsx:35`. Confidence: 70/100. Round 2 makes this moot, because the slop is gone.
- The AccountBar's smaller top padding (`space.s`) together with its 44 pt link boxes changes the bar's height slightly on every screen, Today and Plan included: `apps/mobile/features/profile/AccountBar.tsx:36`. Confidence: 60/100. The change is visual only, the changes log records it, and the device check settles it.

## Documented Deviations (not findings)

These come from the changes log's Additional or Deviating Changes:

- **Rework 2: `minHeight` replaces `LINK_SLOP`.** Rationale: the platform clips slop to the parent, so the helper no longer counts it (F-M1).
- **TextLink** (Link asChild around a Pressable) instead of slop on each Link. Rationale: RN Text has no hitSlop.
- **Text line in a View:** `hitArea` counts the tallest text line of a View host.
- **No `a11y` catalogue block:** every accessible name reuses visible catalogue text.
- **`checkEachTest()`:** a describe-level hook checks the state each test ends in.
- **ErrorText announces on its own mount.**
- **Rescue's accepted line is announced from the always-mounted `Offer`.**
- **Profile chips carry `disabled` state, and loading and checkbox labels shrink to wrap.**
- **The first Rescue test wait takes a 5 s timeout** for a cold-start flake under the full parallel chain.

## Outstanding (not findings)

- **Largest text size, both languages:** no clipped or overlapping text at the largest accessibility text size in da and en, on a device. This is David's to check (AC-8.7, E8-6) and is pending human verification.
- **VoiceOver:** reading order, each field label read once, and the save, send, start, end and error announcements, on a device. Pending human verification.
- **Danish strings:** no new string was added. David to confirm that none is wanted.
- **The sibling slice:** after both slices land, rerun the tests of wp6-streak-recap-mobile-r2, which inherits AccountBar's TextLink, the ScreenHeader wrap, the shared-style floor and ErrorText's announcement.

## Validation Re-run (if performed)

Run in `C:/dev/af-wt/wp8-a11y-pass-1`, slice staged, nothing unstaged (`git diff --stat` is empty):

- `npm run typecheck -w @cotraining/mobile`: pass.
- `npm run lint -w @cotraining/mobile` (eslint, max-warnings 0): pass.
- `npx jest --ci` over lib/testing, components, features/auth, pact, profile, settings, checkin, verify and rescue (run from `apps/mobile`): pass, 42 suites and 600 tests. This matches the changes log's Phase 9.
- `node scripts/check.mjs`: not re-run by the review. The changes log records exit 0, all 18 steps, mobile 76 suites and 1207/1207. The zero-context reviewer re-ran the full mobile jest at 1207 tests, tsc and eslint, all green.
- Scope: `git diff --cached --name-only` lists nothing under services, packages, infra or apps/web, nothing under features today, plan, streak, recap or home, and neither `app/_layout.tsx` nor a route test. `docs/DECISIONS.md:643` holds the `W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)` section.
- Research commit d5c9e20 equals HEAD, so there is no citation drift.

## Re-review 2

I read each round-1 finding at its cited line:

- **F-M1 (RT1, RT2):** fixed.
  - `LINK_SLOP` is gone. TextLink and the policy rows take `styles.linkTarget` (`minHeight: MIN_TARGET`, `features/auth/ui.tsx:95`, `features/settings/SettingsScreen.tsx:49`).
  - `lib/testing/a11y.ts:16` states that slop is never counted, and `hitArea` at line 154 adds no slop.
  - Negative controls at `lib/testing/a11y.test.tsx:106` and `:117` fail for a slop-only link in a bare parent and in a padded parent.
  - The changes log's scratch control (TextLink back to slop) fails Settings, TopChrome and Welcome.
- **F-M2 (RT11):** fixed. Verify, Rescue, Profile and CheckInPanel each have an iOS spy test: no call on mount, then one call with the catalogue text. Only Verify's disputed branch is left uncovered, which is the new RT33.
- **F-M3 (RT12):** fixed. `features/auth/ui.test.tsx` has six cases: appearance, mount, going away, new words, a non-string child, and Android.
- **F-m1 to F-m10:** fixed at their cited lines:
  - VerdictLine is keyed by slot at line 60.
  - The AGENTS.md install rule is one line again.
  - PactBand's main `describe.each` calls `checkEachTest` at line 45.
  - The Link mocks pass `href` and `onPress` under `asChild`, and `SettingsScreen.test.tsx:190` asserts the href.
  - Platform.OS is restored.
  - The `checkEachTest` order, redirect and nothing-rendered cases are added.
  - The decision notes are in `docs/DECISIONS.md`.
  - The residue of F-m6 and F-m8 (four blank lines in other files) is the new F-m11.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- The slice's `## Pass 2 input`: Today, Plan week, streak, recap, `app/_layout.tsx`, the two route tests and `features/home/HomeScreen.tsx`. Source: plan Out of Scope and changes log Pass 2 input.
- A visible focus ring and external-keyboard focus, and Voice Control name-contains-text. Source: plan Out of Scope.

### Discovered during review (new)

- F-m11 to F-m13: four blank lines, the Verify disputed announcement test, and the joined-label option. Reason: round-2 team findings. Severity: minor. These are cheap to fold into the landing commit or into pass 2; doing so after sealing makes the seal stale.
- A chain-level jest worker cap in `scripts/check.mjs`, so the Rescue cold-start timeout can go. Reason: RT9, RT15 and RT31. Severity: minor. It is outside this slice's file ownership.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
