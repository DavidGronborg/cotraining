<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: plan:wp8-verify-screen-static -->
# Implementation Plan: wp8-verify-screen-static (the partner's verify screen, static form)

**Research:** `.rpi-tracking/research/2026-12-30/wp8-verify-screen-static-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; it evolves the existing screen 17 (`apps/mobile/features/verify/VerifyScreen.tsx`)
Recurrence verdict: DOWN - the class "a snap area that loads or captures before the D6 gate" goes down because a source-text guard test fails any image, camera or network import in the snap area, and a render test fails on any `Image` element on the verify screen

Repository: external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp8-verify-screen-static`, branch `run/wp8-verify-screen-static`, base `ea24027`. Commands come from the worktree's `CLAUDE.md` (it has one). Every path below is relative to the worktree. Ran unattended: no subagent was used; the planning was done in this context.

## Overview

Evolve screen 17 in place with a presentational snap area (`SnapSet`) fed by a pure view-model (`snaps.ts`) that draws the UX-SPEC's empty, missed-plate and "Couldn't load" states from Views and synthetic fixtures, without loading or capturing any image, and leave the existing approve/dispute wiring untouched.

## Objectives

### User Requirements

- The partner's verify screen in its static form: the UX spec's layout and states, built with shared components and tokens — Source: STAGE-INPUT `task`.
- Wired to the manual check-in approve/dispute that main already has — Source: STAGE-INPUT `task`; research §Start Gates Premise (a) `VerifyScreen.tsx:72-90`.
- Snap areas rendered as the spec's empty or missed-snap state from synthetic fixtures; no image loaded from any server, nothing captures (D6) — Source: STAGE-INPUT `task`, Bounds.
- If a verify screen already exists, evolve it rather than add a second — Source: STAGE-INPUT `task`; research §Alternatives A.
- Copy through the catalogue, marked for David's read; a11y per `checkEachTest` — Source: STAGE-INPUT `task`.
- The slice's own DECISIONS section — Source: STAGE-INPUT `task`.
- Every file written listed, tests included; no new dependency — Source: STAGE-INPUT `task`.
- Verification: `node scripts/check.mjs` exits 0 with the slice staged — Source: STAGE-INPUT `task`.

### Derived Objectives

- The expected snap count in copy comes from `features/pact/rules.ts` `SNAPS_PER_SESSION_MIN/MAX` by interpolation, never a literal — Derived from: research §Selected Approach; `features/checkin/rules.test.ts:32-48` (digit rule covers the `verify` block).
- The missed plate is never red: no `danger-*` token in the snap area — Derived from: research §External (UX-SPEC 5 row 17).
- One accessible element per slot with a spoken label; text, not colour alone — Derived from: research §Codebase (AGENTS.md Conventions, accessibility line 110).
- Snap-level missed reasons (`window_expired`, `not_reached`, `capture_failed`) are a closed set distinct from `VerdictLine`'s session-level `MISSED_REASONS` — Derived from: research §Codebase (`VerdictLine.tsx` note).
- No proof read contract is invented; the gap is stated in the file header — Derived from: research §Alternatives B, assumption 1.

## Root Cause and Fix

N/A - change, not a bug: the slice adds the snap area screen 17 lacks.

## Context

### Files this plan touches

- `apps/mobile/features/verify/snaps.ts` — add (pure view-model)
- `apps/mobile/features/verify/snaps.test.ts` — add
- `apps/mobile/features/verify/SnapSet.tsx` — add (presentational component)
- `apps/mobile/features/verify/SnapSet.test.tsx` — add (component tests, source guard, negative controls)
- `apps/mobile/features/verify/VerifyScreen.tsx` — modify (mount `SnapSet`, header comment)
- `apps/mobile/features/verify/VerifyScreen.test.tsx` — modify (snap-area cases, no-Image control)
- `apps/mobile/lib/testing/fixtures.ts` — modify (synthetic `snapSlot()` fixture)
- `apps/mobile/lib/i18n/da.ts` — modify (`verify.lead` text, `verify.snaps.*`)
- `apps/mobile/lib/i18n/en.ts` — modify (same keys)
- `apps/mobile/AGENTS.md` — modify (`features/verify/` row; one convention line)
- `docs/DECISIONS.md` — modify (new section `## W12b decisions (slice wp8-verify-screen-static, 2026-12-30)`)
- `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md` — add (Implement's log; later phase)
- Read-only references: `apps/mobile/features/checkin/VerdictLine.tsx`, `apps/mobile/features/checkin/rules.test.ts`, `apps/mobile/features/pact/rules.ts`, `apps/mobile/components/LensMark.tsx`, `apps/mobile/components/metrics.ts`, `apps/mobile/lib/tokens/index.ts`, `apps/mobile/lib/tokens/source.ts`, `apps/mobile/lib/testing/a11y.ts`, `apps/mobile/lib/i18n/catalogues.test.ts`, `apps/mobile/features/auth/ui.tsx`, `packages/contracts/openapi.json`, platform `delivery/cotraining/design/UX-SPEC.md` (sections 5, 9, 11, 12), `delivery/cotraining/design/DESIGN-SYSTEM.md:55`.

No snapshot or golden directory, generated fixture or lockfile is rewritten: `npm ci` installs from the existing `package-lock.json` without changing it.

### Standards to follow

- `CLAUDE.md` (worktree) — commands, D6 bounds, synthetic data, no secrets.
- `AGENTS.md` and `apps/mobile/AGENTS.md` — no raw colour or size (read `lib/tokens` or `components/metrics.ts`); marks drawn from Views, no icon library, no emoji, no image; targets at least `MIN_TARGET`; no `numberOfLines`/`maxFontSizeMultiplier`/`allowFontScaling={false}`; `checkEachTest()` in each `describe` (`{ header: false }` for a component test); a multi-line status is one accessible element with a joined name.
- Catalogue rules: `da.ts` is the typed source, `en.ts` is `typeof da`; same placeholders in both; every key used (`catalogues.test.ts`); no digit outside placeholders and no banned word in `checkin`/`verify` copy (`rules.test.ts`); UX-SPEC 11 user copy never says "capture", "media" or "content".
- `components/motion-guard.test.ts` — no `Animated` or `LayoutAnimation`; a static `transform: rotate` is not motion.
- Git stores LF; a source-text test folds `\r\n` to `\n` first.

### External dependencies

- None new. Uses what `apps/mobile/package.json` already has (react-native, react-i18next, jest-expo, React Native Testing Library). Install with `npm ci` at the worktree root (`CLAUDE.md` Commands) because `node_modules` is absent in the worktree.

## Adjacent Code

- `apps/mobile/features/verify/VerifyScreen.tsx:52-146` (`Verdict`) — Approve, Dispute and Send dispute through `canVerify`/`canSendDispute`; does not change: the snap area is display only and the static form has no snap load to wait on, so the spec's "keys disabled until the set loads" has no trigger yet (Out of Scope).
- `apps/mobile/features/verify/VerifyScreen.tsx:220-224` — the lead `verify.lead`; its text changes (the "no snaps. You decide." part moves to the snap area's empty state so it is not said twice); the key stays, so `VerifyScreen.test.tsx:143` keeps reading it from the catalogue.
- `apps/mobile/features/checkin/VerdictLine.tsx:25-32` — session-level `MISSED_REASONS`; does not change: snap-level reasons are a different set and live in `snaps.ts`.
- `apps/mobile/features/verify/PendingVerify.tsx` — Today's pending item; does not change: it shows no snaps.
- `apps/mobile/features/recap/RecapScreen.tsx:9-10` — states a source gap and draws nothing; does not change, it is the pattern the header comment mirrors.
- `apps/mobile/lib/testing/fixtures.ts:121-146` (`session()`, `snap_count: 0`) — does not change; the new `snapSlot()` sits next to it.

## Simplest Version Considered

The smallest change is one catalogue string and one `Text` on `VerifyScreen` that says "No snaps. {name} ended with {count} of {min} or {max}. You decide." That meets the empty state only. This plan adds the slot view-model and the drawn missed plate and "Couldn't load" slot because the task asks for the missed-snap state from synthetic fixtures, and UX-SPEC 5 row 17 defines both; and it adds the source guard because the D6 bound is the invariant this slice must not break. It adds no viewer, no loader and no API type.

## Implementation Checklist

### [ ] Phase 0: Install

<!-- parallelizable: false -->

- [ ] Step 0.1: Run `npm ci` at the worktree root (and `uv sync --project services/api` so `check.mjs`'s Python legs can run)
  - Why: `CLAUDE.md` Commands; `node_modules` is absent in the worktree.
  - Success: both exit 0; `git -C C:/dev/af-wt/wp8-verify-screen-static status --short` shows no change to `package-lock.json` or `services/api/uv.lock`.
  - Validation: `npm ci && uv sync --project services/api`

- [ ] Step 0.2: Characterise: run the existing verify, catalogue and rules tests before any edit
  - Why: CLAUDE.md (platform) non-negotiable 2, existing behaviour is an acceptance criterion.
  - Success: all pass on the untouched tree; record the counts in the changes log.
  - Validation: `npm test -w @cotraining/mobile -- features/verify lib/i18n features/checkin/rules.test.ts`

### [ ] Phase 1: View-model

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `apps/mobile/features/verify/snaps.ts`
  - Content: header comment naming the gap (no proof read contract on main: the session carries only `snap_count` and `missed_reason`, `packages/contracts/openapi.json:1590,1659`; the snap viewer, the 5-minute media URL and re-proof are follow-ups behind the gate; nothing here loads or captures, D6). Exports:
    - `SNAP_MISSED_REASONS = ['window_expired', 'not_reached', 'capture_failed'] as const` and `type SnapMissedReason`.
    - `type SnapSlot = { kind: 'missed'; reason: string | null } | { kind: 'unavailable' }`.
    - `type SnapArea = { kind: 'empty'; count: number; min: number; max: number } | { kind: 'slots'; slots: readonly SnapSlot[]; missed: number }`.
    - `snapMissedReasonKey(reason: string | null)` returning `verify.snaps.reason.<reason>` for a known reason, else `verify.snaps.reason.other` (mirrors `missedReasonKey` in `VerdictLine.tsx`).
    - `snapAreaOf(session: Pick<PlannedSession, 'snap_count'>, slots?: readonly SnapSlot[]): SnapArea` — given non-empty `slots` (synthetic, tests only before the gate) returns `{ kind: 'slots', slots, missed: <count of missed> }`; else `snap_count <= 0` returns `{ kind: 'empty', count: 0, min: SNAPS_PER_SESSION_MIN, max: SNAPS_PER_SESSION_MAX }`; else returns `snap_count` slots of `{ kind: 'unavailable' }` (no read exists for them yet).
  - Why: research §Selected Approach, §Implementation impact; pattern `features/streak/view.ts`.
  - Success: file typechecks; no import of `react-native` `Image`, `expo-image`, `expo-camera`, `fetch` or `lib/api` beyond the `PlannedSession` type.
  - Validation: `npm run typecheck -w @cotraining/mobile`

- [ ] Step 1.2: Add `apps/mobile/features/verify/snaps.test.ts`
  - Cases: manual session (`session()` fixture, `snap_count: 0`) gives `empty` with min 2, max 3 read from `rules.ts` (assert equal to the constants, not literals); `snap_count: 2` with no slots gives two `unavailable`; explicit fixture slots (all three reasons plus one `unavailable`) pass through with `missed` = 3; `snapMissedReasonKey` maps each known reason and maps `null` and `'bogus'` to `other`; every string under `da.verify.snaps` and `en.verify.snaps` avoids `/\b(capture|media|content)\b|optag|medie|indhold/i` (UX-SPEC 11 user-copy words).
  - Why: research §Implementation impact; UX-SPEC 11.
  - Success: test passes.
  - Validation: `npm test -w @cotraining/mobile -- features/verify/snaps.test.ts`

### [ ] Phase 2: Copy and fixtures

<!-- parallelizable: false -->

- [ ] Step 2.1: In `apps/mobile/lib/i18n/da.ts` (`verify` block, line 413), change `lead` to `'{{name}} har tjekket ind manuelt.'` and add `snaps`:
  - `title`: `'Snaps'` (a section header)
  - `empty`: `'Ingen snaps. {{name}} sluttede med {{count}} af {{min}} eller {{max}}. Du bestemmer.'`
  - `missed`: `'{{count}} snap blev misset. Træningen tæller stadig: du bestemmer.'`
  - `missedMark`: `'Misset'`
  - `unavailable`: `'Kunne ikke hentes'`
  - `slot`: `'Snap {{n}} af {{total}}: {{state}}'` (the slot's spoken name)
  - `reason`: `window_expired` `'Tiden til den løb ud.'`, `not_reached` `'Træningen sluttede før den.'`, `capture_failed` `'Telefonen kunne ikke tage den.'`, `other` `'Grunden kendes ikke.'`
  - Why: STAGE-INPUT task (copy through the catalogue, da marked for David's read); UX-SPEC 5 row 17 and 9 (research §External); digit rule (`rules.test.ts:38`) makes `{{count}}` carry the 0.
  - Success: `da.ts` typechecks.
- [ ] Step 2.2: In `apps/mobile/lib/i18n/en.ts` (`verify` block, line 411), the same keys: `lead` `'{{name}} checked in by hand.'`; `snaps.title` `'Snaps'`; `empty` `'No snaps. {{name}} ended with {{count}} of {{min}} or {{max}}. You decide.'`; `missed` `'{{count}} snap was missed. The session still counts: you decide.'`; `missedMark` `'Missed'`; `unavailable` `"Couldn't load"`; `slot` `'Snap {{n}} of {{total}}: {{state}}'`; `reason.window_expired` `'Its time ran out.'`, `not_reached` `'The session ended before it.'`, `capture_failed` `"The phone couldn't take it."`, `other` `'Reason not known.'`
  - Why: as 2.1; UX-SPEC 11 sentence case, no "Try again", no "capture"/"media"/"content" in copy.
  - Success: `catalogues.test.ts` and `features/checkin/rules.test.ts` pass (same placeholders, no digit, no banned word).
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n features/checkin/rules.test.ts`
- [ ] Step 2.3: Add `snapSlot(overrides)` to `apps/mobile/lib/testing/fixtures.ts` after `session()` (line 146): returns a `SnapSlot`, default `{ kind: 'missed', reason: 'window_expired' }`; imports the type from `../../features/verify/snaps`. Synthetic only; no name, no URL.
  - Why: research §Implementation impact; CLAUDE.md synthetic data rule.
  - Success: typechecks.
  - Validation: `npm run typecheck -w @cotraining/mobile`

### [ ] Phase 3: Component

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/features/verify/SnapSet.tsx`
  - Props: `{ area: SnapArea; name: string }`. Header comment: DESIGN-SYSTEM `SnapStrip` (line 55) in its static form; draws no image and no placeholder of one; never red; the viewer, blur and per-snap Report are follow-ups.
  - Renders a `ui.label`-styled section title `verify.snaps.title` with `accessibilityRole="header"`; then:
    - `empty`: one `Text` (`ui.body`) `t('verify.snaps.empty', { name, count, min, max })`, testID `verify-snaps-empty`.
    - `slots`: when `missed > 0`, a `Text` `t('verify.snaps.missed', { count: missed })` (testID `verify-snaps-missed`); a wrapping row (`flexDirection: 'row', flexWrap: 'wrap'`, gap `space[2]`) of slots. Each slot is one `View` with `accessible`, `accessibilityRole="image"` is NOT used (no image); use `accessibilityRole="text"` and `accessibilityLabel={t('verify.snaps.slot', { n, total, state })}` where `state` is `missedMark` plus the reason text for a missed slot, `unavailable` for the other; testID `verify-snap-<n>`.
    - Missed slot: a plate `width: space[8], height: space[8]`, `overflow: 'hidden'`, `borderRadius: radius.panel`, `borderWidth: hairline`, `borderColor: themes.light['border-strong']`, background `themes.light['surface-sunken']`; diagonal stripes as a few absolutely placed `View`s (`height: edgeSm`, `backgroundColor: themes.light['border-subtle']`, `transform: [{ rotate: '-45deg' }]`) offset by `space[*]` steps; a cross of two rotated `View`s (`±45deg`) in `themes.light['ink-soft']` as in `components/LensMark.tsx`'s strike; under the plate the word `missedMark` and the reason in `ui.label` (text, not colour alone).
    - Unavailable slot: the same box with `borderStyle: 'dashed'`, `borderColor: themes.light['border-strong']`, no fill pattern, the word `unavailable` under it.
  - No `Image`, no `expo-image`, no icon library, no emoji, no `Animated`, no raw colour or number (sizes from `lib/tokens` `space`/`radius`/`edgeSm`/`hairline`), no `danger-*` token; no `numberOfLines`.
  - Why: research §Selected Approach, §Pattern reference; apps/mobile/AGENTS.md Conventions; UX-SPEC 5 row 17, 12.
  - Success: typechecks and lints clean.
  - Validation: `npm run typecheck -w @cotraining/mobile && npm run lint -w @cotraining/mobile`

- [ ] Step 3.2: Add `apps/mobile/features/verify/SnapSet.test.tsx`
  - `describe` blocks each call `checkEachTest({ header: false })` (the section title is a header; if the helper then needs `header: true`, use what `a11y.ts:174-251` requires and note it).
  - Cases, `it.each(LOCALES)` in da and en: empty (count 0, min/max from `rules.ts`) shows the `empty` copy with the name `user-synthetic-b`; missed slots for each of the three reasons and `null` show the `missed` line, `missedMark` and the reason text, and each slot's accessible name equals `t('verify.snaps.slot', …)`; a partial set (two missed plus one unavailable) shows `unavailable` once and three slots.
  - Negative controls: `screen.UNSAFE_queryAllByType(Image)` is empty for every case; no rendered prop holds a `uri` or `source`; no style colour in the tree equals `themes.light['danger-solid']` or `['danger-surface']` (walk `toJSON()` styles).
  - Source guard: read `SnapSet.tsx` and `snaps.ts` with `readFileSync`, fold `\r\n` to `\n`, strip comments, and fail on `/\bImage\b|expo-image|expo-camera|expo-av|expo-media|fetch\(|https?:\/\/|lucide|@expo\/vector-icons/`.
  - Why: D6 bound (STAGE-INPUT Bounds); recurrence verdict; AGENTS.md accessibility line.
  - Success: test passes; the guard is shown to fail once by adding `import { Image } from 'react-native'` to `SnapSet.tsx`, then that line is removed again (the file is new, so `git checkout --` cannot restore it); record the failing and passing outputs in the changes log.
  - Validation: `npm test -w @cotraining/mobile -- features/verify/SnapSet.test.tsx`

### [ ] Phase 4: Screen

<!-- parallelizable: false -->

- [ ] Step 4.1: Edit `apps/mobile/features/verify/VerifyScreen.tsx`
  - Import `SnapSet` and `snapAreaOf`; after the lead / own-session `Text` (line 224) and before the times block (line 225), render `<SnapSet area={snapAreaOf(session)} name={ownerName} />` for both the partner's and my own session (read-only either way). No slot list is passed: the screen has no snap read before the gate.
  - Update the file header (lines 1-20): "no snaps" now shows in the snap area (slice wp8-verify-screen-static), drawn from the session's `snap_count`; no image is loaded and nothing captures; the viewer, 5-minute media URL and re-proof are the follow-ups behind the gate.
  - Leave `Verdict`, `ReportPanel`, the states and every guard unchanged.
  - Why: STAGE-INPUT task (evolve, wire to the existing approve/dispute); research §Selected Approach.
  - Success: typechecks; `git diff` of the file touches only the import lines, the header comment and the one added element.
  - Validation: `npm run typecheck -w @cotraining/mobile`

- [ ] Step 4.2: Edit `apps/mobile/features/verify/VerifyScreen.test.tsx`
  - In `describe('verify: my partner’s manual session')` (line 135): add `it.each(LOCALES)` "shows the empty snap area with the pact's snap range" asserting the `verify.snaps.empty` text interpolated with `user-synthetic-b`, `0`, `SNAPS_PER_SESSION_MIN`, `SNAPS_PER_SESSION_MAX`, and that Approve and Dispute are still offered.
  - Add a case with `session({ snap_count: 2, … submitted overrides as the existing case uses })`: two `verify-snap-*` slots read `unavailable`, and Approve still sends through the mocked approve call as the existing approve case does.
  - In `describe('verify: negative controls')` (line 108): add "loads no image" — for a manual and a snap-count session, `UNSAFE_queryAllByType(Image)` is empty.
  - Keep every existing case; the lead assertion at line 143 keeps working because it reads the catalogue.
  - Why: STAGE-INPUT task (a11y per `checkEachTest`; wired to approve/dispute); D6.
  - Success: whole file passes.
  - Validation: `npm test -w @cotraining/mobile -- features/verify`

### [ ] Phase 5: Docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Edit `apps/mobile/AGENTS.md`: extend the `features/verify/` row (line 19) with `SnapSet` (the snap area, static form: empty state, striped missed plate with a cross, "Couldn't load" slot, drawn from Views) and `snaps.ts` (pure: the area from `snap_count` and synthetic slots); add one Conventions line: "Before the D6 gate the verify snap area draws no image and loads nothing; `SnapSet.test.tsx` fails on an image, camera or network import in it."
  - Why: CLAUDE.md (platform) rule 7, docs ship with the code; research §Implementation impact.
  - Success: the row and line are present.
  - Validation: `(manual verification)` read the diff.
- [ ] Step 5.2: Edit `docs/DECISIONS.md`: add `## W12b decisions (slice wp8-verify-screen-static, 2026-12-30)` after the W11b section (before `## David's decisions`, line 899), numbered: 1 evolved screen 17 in place, no second route; 2 no proof read contract exists, the area is derived from `snap_count` and synthetic slots, no API type invented; 3 the empty state's range "{min} or {max}" from `rules.ts` (no field carries the drawn count); 4 a counted snap with no read shows "Couldn't load" until the proof read lands; 5 snap-level missed reasons are their own closed set; 6 the lead lost "no snaps. You decide." to avoid saying it twice; 7 the keys stay inline, the sticky bar of UX-SPEC 9 is a follow-up (device check E8-6); 8 the "error, keys disabled until the set loads" and skeleton states of row 17 wait for the loader; 9 Danish copy of `verify.snaps.*` and the new `verify.lead` drafted by the implementer, awaiting David's read; 10 named follow-ups behind the gate: the snap viewer (flip, blur, per-snap Report), the 5-minute media URL, re-proof (`wp5-verify-reproof`), the live screen 17 (`wp5-mobile-verify`).
  - Why: STAGE-INPUT task (own DECISIONS section); research §Open Decisions.
  - Success: section present with the heading shape of line 891.
  - Validation: `(manual verification)` read the diff.

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation with the slice staged
  - Commands: `git -C C:/dev/af-wt/wp8-verify-screen-static add -A apps/mobile docs .rpi-tracking` then `node scripts/check.mjs` from the worktree root (it runs the secret scan on the staged diff, ruff, mypy, pytest, scan, contracts, mobile lint, typecheck and test). Staging is not committing; the main session commits.
  - Success: exit 0.
- [ ] Step 6.2: Confirm the bounds: `git -C C:/dev/af-wt/wp8-verify-screen-static diff --cached --stat` lists only the files in "Files this plan touches" (no `services/`, `scripts/spikes/`, `infra/`, `package.json`, `package-lock.json`).
- [ ] Step 6.3: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 6.4: For anything beyond minor (for example `check.mjs` failing on a missing Bicep CLI, which is an environment gap, not the slice): stop, record the exact output in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The view-model returns empty, unavailable and fixture slots as specified — Command: `npm test -w @cotraining/mobile -- features/verify/snaps.test.ts` — Traces to: research §Selected Approach.
- The snap area renders every state with accessible names and no image — Command: `npm test -w @cotraining/mobile -- features/verify/SnapSet.test.tsx` — Traces to: STAGE-INPUT task, D6.
- Screen 17 shows the snap area and keeps approve/dispute — Command: `npm test -w @cotraining/mobile -- features/verify` — Traces to: STAGE-INPUT task.
- Catalogues complete, no digit or banned word in verify copy — Command: `npm test -w @cotraining/mobile -- lib/i18n features/checkin/rules.test.ts` — Traces to: AC-8.6, UX-SPEC 11.
- The whole repo check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Danish copy reads well — How to verify: David reads `verify.lead` and `verify.snaps.*` in `apps/mobile/lib/i18n/da.ts` — Traces to: STAGE-INPUT task (marked for David's read).
- The striped plate and cross look like DESIGN-SYSTEM's `SnapStrip`, not red, at the largest text size, and VoiceOver reads each slot as one phrase — How to verify: on a development build or TestFlight (E8-6), open a verify link for a synthetic session — Traces to: UX-SPEC 5 row 17, 12.

## Testing

Characterisation first: Step 0.2 runs the existing verify, catalogue and rules tests on the untouched tree and records the counts; the existing `VerifyScreen.test.tsx` cases stay and must still pass after Step 4.1. New suites: `snaps.test.ts` (pure), `SnapSet.test.tsx` (render, a11y via `checkEachTest`, source guard), and new cases in `VerifyScreen.test.tsx`. Negative controls: no `Image` element on the screen or in the area; no `danger-*` colour in the area; the source guard is shown to fail once on a planted `Image` import and then reverted (Step 3.2). All through `npm test -w @cotraining/mobile`, and finally `node scripts/check.mjs`.

Why it was not caught: N/A - change, not a bug.

## Falsifiable Verification

- A manual session's verify screen shows "No snaps. user-synthetic-b ended with 0 of 2 or 3. You decide." in English and the Danish equivalent. Fails when: `VerifyScreen.test.tsx`'s new empty-area case reports the text not found.
- The snap area renders no image in any state. Fails when: `UNSAFE_queryAllByType(Image)` returns a non-empty array in `SnapSet.test.tsx` or `VerifyScreen.test.tsx`.
- The snap area's source imports no image, camera or network module. Fails when: the source guard in `SnapSet.test.tsx` matches, as it must on the planted `Image` import in Step 3.2.
- The missed plate is never red. Fails when: the style walk finds `themes.light['danger-solid']` or `['danger-surface']` in the area's tree.
- Approve and Dispute still work on the evolved screen. Fails when: any existing `VerifyScreen.test.tsx` case, or the new snap-count approve case, fails.
- The snap copy takes its numbers by interpolation and uses no banned word. Fails when: `features/checkin/rules.test.ts` or `snaps.test.ts`'s word check fails.
- The slice stays in bounds. Fails when: `git diff --cached --stat` lists a path under `services/`, `scripts/spikes/`, `infra/`, or a package manifest or lockfile.
- The repo check passes. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - change, not a bug; the D6 source guard in `SnapSet.test.tsx` is part of the feature's tests, not a class fix.

## Risks

- Sibling W12 slices also append a `## W12b decisions` section to `docs/DECISIONS.md` and rows to `apps/mobile/AGENTS.md` — Mitigation: add a self-contained section and touch only the `features/verify/` row; a rebase conflict resolves by keeping both sides.
- `checkEachTest({ header: false })` may refuse the section title header in a component test — Mitigation: use the option `a11y.ts` requires and note it in the changes log.
- `node scripts/check.mjs` needs the Bicep CLI for `infra/verify.mjs` (CLAUDE.md) — Mitigation: if it fails only there, record the output; it is environment, not slice, and Review decides.
- Rotated stripe Views overflow their plate on Android — Mitigation: `overflow: 'hidden'` on the plate; layout itself is a device check (Manual).
- The fixture file importing a feature type creates an odd dependency direction — Mitigation: type-only import (`import type`); no runtime cycle.

## Open Decisions (resolve before implementing)

- Danish copy for `verify.snaps.*` and the shortened `verify.lead` — Recommended: ship as drafted in Step 2.1, marked for David's read in DECISIONS (as W7 decision 10). Impact if deferred: none for the build; wording changes later are catalogue-only.
- The count in the empty state: the range "{min} or {max}" vs the maximum only — Recommended: the range from `rules.ts` (no field carries the drawn per-session count). Impact if deferred: one string.
- A counted snap with no read (`snap_count > 0`) shows "Couldn't load" — Recommended: yes, the spec's partial-slot word, until the proof read contract lands. Impact if deferred: such sessions cannot exist before the gate (capture is locked), so none.
- Sticky Approve/Dispute bar of UX-SPEC 9 — Recommended: keep the built inline keys; the pinned bar needs a device check (E8-6) and is a follow-up. Impact if deferred: layout only.
- Q9 auto-approval line — Recommended: unchanged (research §Open Decisions). Impact if deferred: none.

## Out of Scope

- The snap viewer (flip Back/Front, Show back blur, Report this snap per snap) — Reason: needs C1 and Q3; follow-up behind the gate (UX-SPEC 8).
- The 5-minute media URL and the proof read contract — Reason: no endpoint exists; `services/` and contracts are out of bounds (D6, research §Alternatives B).
- Re-proof wiring (`wp5-verify-reproof`) and the live screen 17 (`wp5-mobile-verify`) — Reason: named follow-ups behind the gate.
- The row 17 skeleton and "Couldn't load the snaps. Retry." error with keys disabled — Reason: they belong to a loader the static form does not have.
- Sticky bar and dynamic type on a device — Reason: device-only (E8-6).
- Any camera, upload, push or realtime I/O, real users, deploy, `az`, `gh`, `eas` or git remote — Reason: D6 and STAGE-INPUT Bounds.
