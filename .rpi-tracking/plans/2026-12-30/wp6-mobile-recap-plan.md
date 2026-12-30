<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: plan:wp6-mobile-recap -->
# Implementation Plan: wp6-mobile-recap (screen 20, share the recap as text, no snap)

**Research:** `.rpi-tracking/research/2026-12-30/wp6-mobile-recap-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; adds a share action to the existing screen 20
Recurrence verdict: DOWN - "recap gap left unowned" class: the screen header, AGENTS.md row and a DECISIONS section name the remaining image follow-up and a test pins that the shared message carries no snap and no forfeit text, so the next slice starts from a written, tested boundary instead of rediscovering it

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp6-mobile-recap`, branch `run/wp6-mobile-recap` from `main` ea24027. Its `CLAUDE.md` gives the verification command (`node scripts/check.mjs`, = `--fast`) and the install commands (`npm ci`, `uv sync --project services/api`). Every path below is relative to the worktree. No Agent tool in this stage: the planner did the read-only checks in its own context.

Start gates (research `### Start Gates`): Already shipped NO, Premise CONFIRMED, task kind change. None blocks. No new dependency is needed, so the task's "say so and stop" does not trigger.

## Overview

Add a "Share recap" key to screen 20 (a loaded, closed week only) that opens react-native's existing `Share` sheet with a plain-text summary of the week (date, each member's counted of target, the streak change line, XP), with no snap, no image and no forfeit text, and name the shareable PNG as a follow-up.

## Objectives

### User Requirements

- "first establish what wp6-streak-recap-mobile already built of screen 20 and list it" — Source: task. Done in research §Evidence/Codebase; the plan copies the list into the DECISIONS section (Step 3.2) so it survives the tracking directory.
- "build what is missing: the weekly recap screen 20 from the existing stats and streak API, and its shareable image without any snap (the share sheet that main already uses, react-native Share, for text or a rendered image only if a library already in apps/mobile/package.json can render a view to an image; otherwise share text and name the image as a follow-up)" — Source: task. The screen exists; no view-to-image library is installed (research §Start Gates premise b), so text is shared and the image is a named follow-up.
- "Nothing shows or uploads a snap (D6)." — Source: task.
- "Copy through the catalogue (lib/i18n), marked for David's read; a11y per checkEachTest; tokens and shared components." — Source: task.
- "Add the slice's own DECISIONS section." — Source: task.
- "The plan must list every file it writes, tests included. No new dependency" — Source: task.
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: task.

### Derived Objectives

- The share key renders only in the loaded recap branch, never on loading, error, offline, not-found or not-closed — Derived from: research §Open Decisions 4 and decision 6 of wp6-streak-recap-mobile (an open week has no recap).
- The shared message leaves out forfeit text (user-entered free text) — Derived from: research §Selected Approach "Share content" and §Open Decisions 2 (assumed omit).
- The message is built from data by a pure function in `features/recap/view.ts`, so its content rules are unit-tested without React — Derived from: research §Selected Approach, pattern `view.ts:72-89`.
- Numbers reach copy only by interpolation from the API — Derived from: `apps/mobile/AGENTS.md:104`.
- The screen header's "Gap" comment, the `features/recap/` row of `apps/mobile/AGENTS.md` and the Conventions line say the recap is shared as text only, and that the image and best snap remain follow-ups — Derived from: CLAUDE.md non-negotiable 7 (docs ship with the code) and research §Implementation impact.

## Root Cause and Fix

N/A - change: a new action on an existing screen, no defect.

## Context

### Files this plan touches

- `apps/mobile/features/recap/view.ts` — modify: add `RecapShare` type and pure `recapShare(view)`.
- `apps/mobile/features/recap/view.test.ts` — modify: tests for `recapShare`.
- `apps/mobile/features/recap/RecapScreen.tsx` — modify: the Share key and the message composition; header comment.
- `apps/mobile/features/recap/RecapScreen.test.tsx` — modify: share tests, negative controls, a11y via the existing `checkEachTest()`.
- `apps/mobile/lib/i18n/da.ts` — modify: three keys in the `recap` block, with a "for David's read" comment.
- `apps/mobile/lib/i18n/en.ts` — modify: the same three keys, same placeholders, same comment.
- `apps/mobile/AGENTS.md` — modify: the `features/recap/` row (line 23) and the streak/recap Conventions line (line 104).
- `docs/DECISIONS.md` — modify: new section `## W12b decisions (slice wp6-mobile-recap, 2026-12-30)` inserted directly before `## David's decisions` (line 899).
- `.rpi-tracking/plans/2026-12-30/wp6-mobile-recap-plan.md` — add: this plan (this stage).
- `.rpi-tracking/changes/2026-12-30/wp6-mobile-recap-changes.md` — add: implement stage's changes log.
- `.rpi-tracking/reviews/2026-12-30/wp6-mobile-recap-review.md` (and its seal) — add: review stage.
- Read-only references: `apps/mobile/features/pact/InviteEntryScreen.tsx:62-64` and `InviteEntryScreen.test.tsx:4,46` (Share pattern and spy); `apps/mobile/features/auth/ui.tsx:18` (`ActionButton`); `apps/mobile/lib/i18n/catalogues.test.ts` (key coverage, placeholder parity, no literals); `apps/mobile/lib/testing/a11y.ts:241` (`checkEachTest`); `apps/mobile/lib/testing/fixtures.ts:210-225` (`weekRecap`, `forfeit`); `apps/mobile/package.json:12-35` (no renderer); `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`.

No `package.json`, `package-lock.json`, `app.config.ts`, `app/` route, `components/`, `services/`, `packages/`, `infra/` or `scripts/spikes/` change. No snapshot or golden directory exists under `features/recap/`, so verification rewrites nothing.

### Standards to follow

- `CLAUDE.md` (cotraining) — verification `node scripts/check.mjs`; Repeat threshold 3; no secrets; no deploy, az, gh, eas or git remote.
- `apps/mobile/AGENTS.md` Conventions — catalogue-only strings in both languages with the same placeholders; shared components and theme tokens, no raw colour or size; controls at least `MIN_TARGET` through `minHeight` (the shared `ActionButton` carries it), never `hitSlop`; inline states, no Modal; every screen test calls `checkEachTest()` inside each `describe`; numbers by interpolation.
- `docs/DECISIONS.md` slice-section form — "Taken unattended on the plan's recommendations; David may override any." with numbered decisions, `**VERIFY (David):**` where his read is owed (DECISIONS.md:891-897).
- D6 bounds (task) — no camera, media, push or realtime I/O; synthetic fixtures only.

### External dependencies

- react-native `Share` — already in use (`InviteEntryScreen.tsx:8,63`); RN 0.88.2 per `apps/mobile/package.json`. No new library.

## Adjacent Code

- `apps/mobile/features/recap/RecapScreen.tsx:182-236` — the loaded branch renders the recap blocks; the Share key is appended after the forfeits block inside the same `Shell`. The other branches (`Loading`, `NotFound`, `Failed`, not-closed) do not change and must not show the key.
- `apps/mobile/features/recap/RecapScreen.tsx:186-189` — `nameOf` and `dayText` already compute the names and date shown on screen; the share message reuses both so it says exactly what the screen shows. Not changed.
- `apps/mobile/features/recap/view.ts:72-89` — `recapView` gives the rows; `recapShare` reads its output and does not change it.
- `apps/mobile/features/pact/InviteEntryScreen.tsx:62-64` — the share pattern mirrored (`void Share.share({ message }).catch(() => undefined)`); not changed.
- `apps/mobile/features/recap/RecapLink.tsx` — the entry link; unaffected.
- `apps/mobile/lib/i18n/catalogues.test.ts` — fails if a new key is unused by code or the placeholders differ between da and en; not changed, it checks this slice.

## Simplest Version Considered

The smallest change: one `recap.shareMessage` key and a Share button that interpolates the four values inline in `RecapScreen.tsx`. This plan adds two things to it: (1) a pure `recapShare(view)` in `view.ts` that selects what may leave the app (members' counted and target, streak change, XP; never forfeits), so the "no forfeit text, no snap" rule is unit-tested in one place rather than implied by a template; and (2) a per-member line key (`recap.shareMember`) so the message lists both members in the screen's order without concatenating translated fragments by hand. Both stay within the files the research named.

## Implementation Checklist

### [ ] Phase 0: Worktree setup (no dependency change)

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the Node workspaces in the worktree with `npm ci --prefer-offline` at the worktree root; if it fails for lack of network, create a directory junction `node_modules` -> `C:/dev/cotraining/node_modules` instead (gitignored, `.gitignore:1`), and record which was used in the changes log. Likewise `uv sync --project services/api --offline` (fallback: note in the changes log whether the Python legs of `check.mjs` could run).
  - Why: research §Scope assumption 3; `CLAUDE.md:36-37`.
  - Success: `node_modules/` exists in the worktree; `git -C C:/dev/af-wt/wp6-mobile-recap status --short` lists no `package-lock.json` or `package.json` change.
  - Validation: `git -C C:/dev/af-wt/wp6-mobile-recap diff --name-only -- package-lock.json apps/mobile/package.json` prints nothing.

### [ ] Phase 1: The pure share model

<!-- parallelizable: false -->

- [ ] Step 1.1: In `apps/mobile/features/recap/view.ts`, after `recapView`, add `export type RecapShare = { members: { userId: string; isMe: boolean; counted: number; target: number | null }[]; change: StreakChange; xp: number }` and `export function recapShare(view: RecapView): RecapShare` that copies members (order kept: me first), `change` and `xp`, and nothing else (no forfeits, no reliability, no missed or rescued). Extend the file's header comment by one sentence: what the share may carry (sessions counted of target, streak change, XP) and that forfeit text and any snap never leave the app through it (D6, E6-5).
  - Why: research §Selected Approach and "Share content"; user requirement "Nothing shows or uploads a snap".
  - Success: `recapShare` exists, is pure (no React or i18n import added to `view.ts`), and its return type has no `forfeits` field.
  - Validation: `npm --workspace @cotraining/mobile run typecheck` (as `check.mjs` runs it) or `node scripts/check.mjs` in Phase 5.
- [ ] Step 1.2: In `apps/mobile/features/recap/view.test.ts`, add a `describe('recapShare')` with: (a) a succeeded `weekRecap` fixture gives `change.kind 'reached'`, `xp` equal to the fixture's, members me first with `counted` = verified + rescued; (b) a failed week gives `change.kind 'ended'`; (c) negative control: a recap carrying a `forfeit` fixture with synthetic text gives an object whose `JSON.stringify` does not contain that text and has no `forfeits` key; (d) a member with `target: null` keeps `target: null`.
  - Why: research §Selected Approach (pure, unit-tested); Derived Objective "leaves out forfeit text".
  - Success: the four cases pass; (c) fails if `recapShare` returns `view.forfeits`.
  - Validation: `npx --workspace @cotraining/mobile jest features/recap/view.test.ts` (or the mobile test leg of `node scripts/check.mjs`).

### [ ] Phase 2: Copy and the screen

<!-- parallelizable: false -->

- [ ] Step 2.1: In `apps/mobile/lib/i18n/en.ts` `recap` block (after `link`, line 73), add with a comment line above them `// wp6-mobile-recap (W12b): the share text; drafted unattended, for David's read (UX-SPEC 11). No snap, no forfeit.`:
  - `share: 'Share recap'`
  - `shareMember: '{{name}}: {{sessions}}'`
  - `shareMessage: 'CoTraining, week of {{date}}\n{{members}}\n{{streak}}\n{{xp}}'`
  - Why: user requirement "Copy through the catalogue (lib/i18n), marked for David's read"; research §Implementation impact.
  - Success: the keys exist with exactly these placeholders.
- [ ] Step 2.2: In `apps/mobile/lib/i18n/da.ts` `recap` block (after `link`, line 72), add the same comment (in English, as the file's comments are) and:
  - `share: 'Del opsummeringen'`
  - `shareMember: '{{name}}: {{sessions}}'`
  - `shareMessage: 'CoTraining, ugen fra {{date}}\n{{members}}\n{{streak}}\n{{xp}}'`
  - Why: as 2.1; `catalogues.test.ts` placeholder parity.
  - Success: same keys and placeholders as en; `en.ts` typechecks against `typeof da`.
  - Validation (2.1-2.2): `catalogues.test.ts` passes in the mobile test leg.
- [ ] Step 2.3: In `apps/mobile/features/recap/RecapScreen.tsx`: import `Share` from `react-native` (add to the existing import) and `recapShare` from `./view`; in the loaded branch, after the `recap-forfeits` block, add `<ActionButton label={t('recap.share')} onPress={share} secondary testID="recap-share" />`, where `share` builds `const data = recapShare(view)`, `members` = `data.members.map((m) => t('recap.shareMember', { name: nameOf(m), sessions: m.target === null ? t('recap.counted', { count: m.counted }) : t('recap.countedOf', { counted: m.counted, target: m.target }) })).join('\n')`, `streak` = `data.change.kind === 'reached' ? t('recap.reached', { count: data.change.weeks }) : t('recap.ended')`, `xp` = `t('recap.xp', { xp: data.xp })`, and calls `void Share.share({ message: t('recap.shareMessage', { date: dayText(recap.data.week_start, i18n.language), members, streak, xp }) }).catch(() => undefined)`. `nameOf` takes `MemberLine`; widen its parameter to `{ isMe: boolean }` so it accepts share members. Replace the header's "Gap" sentence (lines 9-11) with: the recap is shared as text through the share sheet (date, sessions, streak change, XP; never the forfeit text); the best snap and a shareable image remain follow-ups, the image needing a view-to-image library and a new dev build (docs/DECISIONS.md W12b wp6-mobile-recap).
  - Why: research §Selected Approach, pattern `InviteEntryScreen.tsx:62-64`; user requirement "tokens and shared components" (`ActionButton` carries role, label and `minHeight`).
  - Success: the key renders only in the loaded branch; no raw string literal, colour or size added; no `Image` or `Modal` added.
  - Validation: Step 2.4 tests; mobile lint and typecheck in Phase 5.
- [ ] Step 2.4: In `apps/mobile/features/recap/RecapScreen.test.tsx`, import `Share` from `react-native` (existing import line 10), add `let shareSpy` set in `beforeEach` with `jest.spyOn(Share, 'share').mockResolvedValue({ action: 'sharedAction', activityType: undefined })` (as `InviteEntryScreen.test.tsx:46`) and restored after, and add a `describe('share')` with `checkEachTest()` and: (a) a succeeded closed week: pressing `recap-share` calls `Share.share` once with a `message` containing the week date as shown, both members' counted-of-target text, the reached line and the XP text (en); (b) a failed week: the message contains `en.recap.ended`; (c) negative control: a recap with a `forfeit` fixture whose text is synthetic shows that text on screen but the shared message does not contain it; (d) negative control: an open week (`locked`) renders no `recap-share` and `Share.share` is not called; (e) error and not-found states render no `recap-share`; (f) Danish: with locale `da` the message starts with `CoTraining, ugen fra`; (g) the existing `hostTypes()` assertion holds with the key present (no `Image`); (h) a rejected `Share.share` (mockRejectedValueOnce) leaves the screen rendered with no unhandled rejection.
  - Why: user requirements "Nothing shows or uploads a snap", "a11y per checkEachTest"; Derived Objectives; research §Conventions Observed (negative controls).
  - Success: all cases pass; (c) fails if forfeits enter the message, (d) fails if the key leaks into the not-closed branch.
  - Validation: `npx --workspace @cotraining/mobile jest features/recap` (or the mobile test leg of `node scripts/check.mjs`).

### [ ] Phase 3: Docs ship with the code

<!-- parallelizable: false -->

- [ ] Step 3.1: In `apps/mobile/AGENTS.md`: on line 23 (`features/recap/` row) add after the RecapScreen description "; since W12b (`wp6-mobile-recap`) a Share recap key on a loaded recap shares the week as text through react-native `Share` (`recapShare` in `view.ts` picks what leaves the app: sessions, streak change, XP, never forfeit text or a snap)"; on line 104 add one sentence: "The recap is shared as text only, built from `recapShare`; no image, no snap, no forfeit text leaves the app through it." Add "and (W12b) a Share recap key" to the `wp6-streak-recap-mobile` sentence of the intro paragraph (line 5) only if it fits that sentence's form; otherwise leave line 5.
  - Why: CLAUDE.md non-negotiable 7; research §Implementation impact.
  - Success: `grep -n "recapShare" apps/mobile/AGENTS.md` shows the row and the Conventions line.
  - Validation: `(manual verification)` of wording; the grep above.
- [ ] Step 3.2: In `docs/DECISIONS.md`, insert directly before `## David's decisions` a section `## W12b decisions (slice wp6-mobile-recap, 2026-12-30)` with the intro "WP6 AC-6.5, screen 20; pulled forward by cotraining-D10 before the WP4 gate, without snaps. Taken unattended on the plan's recommendations; David may override any. No migration, no dependency." and decisions: 1. What W8 already built of screen 20 (the list from research §Evidence/Codebase, condensed: closed-week guard, sessions per member, streak change, XP, forfeits, states, a11y, RecapLink). 2. Share as text, not an image: no view-to-image library in `apps/mobile/package.json`; the PNG is follow-up `wp6-recap-image` needing `react-native-view-shot` (or Skia) and `expo-sharing`, a new dev build and David's acceptance of the dependency. 3. The message carries date, sessions counted of target, the streak change and XP; never forfeit text (free text written in the pact) and never a snap (D6, E6-5); **VERIFY (David):** alternative: include the forfeit. 4. The key shows only on a loaded closed week's recap. 5. The da and en wording of `recap.share`, `recap.shareMember`, `recap.shareMessage` is drafted unattended; **VERIFY (David):** the Danish read (UX-SPEC 11). 6. The best snap stays absent until the camera loop (unchanged from W8 decision 7).
  - Why: user requirements "Add the slice's own DECISIONS section" and "establish what wp6-streak-recap-mobile already built … and list it".
  - Success: the heading exists once and sits before `## David's decisions`.
  - Validation: `grep -n "^## W12b decisions (slice wp6-mobile-recap" docs/DECISIONS.md` prints one line.

### [ ] Phase 4: Changes log

<!-- parallelizable: false -->

- [ ] Step 4.1: Write `.rpi-tracking/changes/2026-12-30/wp6-mobile-recap-changes.md` per rpi-implement, recording the Phase 0 install route and each step's mark.
  - Why: rpi-conventions (the changes log is the durable record).
  - Success: the file exists with `## Plan step status`.

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Stage the slice (`git -C C:/dev/af-wt/wp6-mobile-recap add -A -- apps/mobile docs .rpi-tracking`, never `node_modules`) and run project-wide validation.
  - Commands: `node scripts/check.mjs` from the worktree root.
  - Success: exit 0. If a leg fails only because the worktree lacks a tool the task forbids installing (Bicep CLI, network for `uv sync`), record the exact leg and output in the changes log and stop for Review rather than skip it.
- [ ] Step 5.2: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 5.3: For anything beyond minor: stop, document, hand back to Review.
- [ ] Step 5.4: Scope check: `git -C C:/dev/af-wt/wp6-mobile-recap diff --cached --name-only` lists only the eight files under "Files this plan touches" plus `.rpi-tracking/` files.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification.
- `recapShare` excludes forfeit text (view negative control) — Command: `npx --workspace @cotraining/mobile jest features/recap/view.test.ts` — Traces to: Derived Objective "leaves out forfeit text".
- Share key present only on a loaded closed recap, message content correct in en and da, no Image — Command: `npx --workspace @cotraining/mobile jest features/recap/RecapScreen.test.tsx` — Traces to: user requirements D6, checkEachTest.
- Catalogue parity and key use — Command: `npx --workspace @cotraining/mobile jest lib/i18n/catalogues.test.ts` — Traces to: user requirement "Copy through the catalogue".
- No dependency change — Command: `git -C C:/dev/af-wt/wp6-mobile-recap diff --cached --name-only -- package-lock.json apps/mobile/package.json` prints nothing — Traces to: task "No new dependency".

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Danish and English share wording reads naturally — How to verify: David reads the three new keys in `da.ts` and `en.ts` — Traces to: user requirement "marked for David's read".
- The native share sheet opens with the text on a device and VoiceOver reads the key as "Share recap, button" — How to verify: David on the next TestFlight build, open last week's recap, press Share recap — Traces to: AC-8.7 hand step (apps/mobile/AGENTS.md:110).

## Testing

Characterisation first: the existing `RecapScreen.test.tsx` (open-week negative control, closed-week asks once, `hostTypes()` no-Image check, the iOS "Updated" cases) and `view.test.ts` run unchanged and must stay green before and after; the implementer runs `features/recap` tests once before editing to record the baseline. New tests: `view.test.ts` `recapShare` cases (Step 1.2) and `RecapScreen.test.tsx` `share` describe (Step 2.4), each under `checkEachTest()`. Negative controls: forfeit text absent from the shared message (both unit and screen), Share key absent on an open week and on error/not-found. The implementer proves each negative control by temporarily returning `view.forfeits` from `recapShare` / rendering the key in the not-closed branch, seeing the test fail, then restoring with `git -C <worktree> checkout -- <file>` only if the file was otherwise unchanged, else by undoing the edit by hand (memory: verify the verification step). Suites: the mobile leg of `node scripts/check.mjs` (lint, typecheck, jest) and the full check.

Why it was not caught: N/A - change, not a defect.

## Falsifiable Verification

- Pressing Share recap on a closed week shares a text with the week date, both members' sessions, the streak line and XP. Fails when: `shareSpy` is not called once, or its `message` lacks any of `en.recap.week`'s date text, the `countedOf` text for either member, the reached/ended line, or the `recap.xp` text.
- No forfeit text leaves the app through the share. Fails when: the shared `message` contains the synthetic forfeit text the screen shows, or `recapShare`'s output has a `forfeits` key.
- No snap or image is drawn. Fails when: `hostTypes()` contains `Image` with the key present.
- The key never appears outside a loaded closed recap. Fails when: `screen.queryByTestId('recap-share')` is non-null on an open (`locked`) week, an error or a not-found state.
- The catalogue stays complete. Fails when: `catalogues.test.ts` reports a missing, unused or placeholder-mismatched `recap.share*` key.
- No dependency was added. Fails when: `git diff --cached --name-only` lists `package.json` or `package-lock.json`.
- The slice verifies. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - change: no defect class; the new tests guard the share boundary.

## Risks

- The worktree cannot install offline and a junctioned `node_modules` resolves workspace packages to the main checkout — Mitigation: this slice does not change `packages/contracts` or workspace manifests; record the route in the changes log; when removing the worktree later, unlink the junction, never `rm -rf` (memory: landing a wave slice).
- A `check.mjs` leg unrelated to mobile (Bicep CLI, `uv sync` offline) fails in the worktree — Mitigation: Step 5.1 records the leg and stops for Review instead of skipping it.
- A sibling W12 slice also inserts a DECISIONS section before `## David's decisions`, giving a rebase conflict — Mitigation: keep the section self-contained so a conflict resolves by keeping both blocks (seal reads `rebased`).
- `Share.share` rejects on dismissal on some platforms — Mitigation: `.catch(() => undefined)` as the invite does; test (h).
- The newline-separated message reads poorly in some share targets — Mitigation: David's manual read; wording lives in the catalogue, so changing it is a copy edit.

## Open Decisions (resolve before implementing)

- Shareable image — Recommended: text now, PNG as follow-up `wp6-recap-image` once David accepts `react-native-view-shot` (or Skia) plus `expo-sharing` and a new dev build. Impact if deferred: AC-6.5's "shareable image" stays partially met (text, not image) until then. Assumed text-only.
- Forfeit text in the shared message — Recommended: omit (free text from the pact, and the card is for streak and sessions). Impact if deferred: none; adding it later is one field and one key. Assumed omit.
- Danish and English wording of `recap.share`, `recap.shareMember`, `recap.shareMessage` — Recommended: the drafts in Steps 2.1-2.2, flagged in the catalogue comment and DECISIONS decision 5. Impact if deferred: a copy edit after David's read.
- Share key on an open week — Recommended: no (an open week has no recap; W8 decision 6). Impact if deferred: none.

## Out of Scope

- Rendering the recap card to an image — Reason: no library in `apps/mobile/package.json`; a native module needs a network install and a new dev build, forbidden here.
- Any best-snap block, placeholder or picker — Reason: D6; no source before the camera loop (W8 decision 7).
- `services/`, `packages/contracts`, `scripts/spikes/`, `infra/` — Reason: task bounds; the stats and recap API already supply everything.
- `risk_deadline` or "no closed week yet" stats fields — Reason: unrelated open items of W8 decisions 1-2.
- Any deploy, EAS build, az, gh call or git remote — Reason: task bounds and A10.
