<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: research:wp6-mobile-recap -->
# Research: wp6-mobile-recap (screen 20, shareable recap without snaps)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp6-mobile-recap
**Repo:** cotraining (worktree C:/dev/af-wt/wp6-mobile-recap)
**Date:** 2026-12-30

cotraining-D10 pulled `wp6-mobile-recap` forward before the WP4 gate, without snaps. The task: establish what `wp6-streak-recap-mobile` already built of screen 20, then add what AC-6.5 still lacks that needs no snap: a share action for the recap (text, or a rendered image only if a library already in `apps/mobile/package.json` can render a view to an image). No new dependency, D6 bounds hold. CLAUDE.md of the repo is the rulebook (it has one; the verification command is `node scripts/check.mjs`).

## Scope and Success Criteria

- Scope in: a Share key on `RecapScreen` (a closed, loaded recap only) that opens the existing react-native `Share` sheet with a text built from the recap, copy in both catalogues (marked for David's read), tests (including a negative control and the a11y pass), the slice's own DECISIONS section, and AGENTS.md updates. Scope out: any image rendering (no library, see below), any snap or best-snap block (D6, no source), `services/`, `packages/contracts`, `scripts/spikes/`, `infra/`, any dependency.
- Assumptions: (1) the best snap stays absent: AC-6.5 says the shareable image contains no snap unless the user picks one, and no picking exists before the camera loop; (2) the share text is a plain-text summary, not an image; (3) the repository's local `main` ea24027 is the base and the worktree needs `node_modules` linked or installed from the main checkout's (the worktree has none; the main checkout `C:/dev/cotraining/node_modules` exists), which is an implement-stage setup, not a dependency change.
- Success criteria for this research:
  - the planner can begin without re-investigating what screen 20 already shows;
  - the image question is settled with evidence (no capable library installed);
  - the approach lists the files to write.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp6-mobile-recap --term wp6-mobile-recap --term recap.share --term Share.share --repo <worktree>` exited 0 with hits, all dispositioned: pickaxe 61125cd and e03f729 (`wp6-streak-recap-mobile`) and 562e340 (`wp6-projections-stats-api`) are RELATED (they built screen 20 without sharing and name `wp6-mobile-recap` as the follow-up, DECISIONS.md:649 decision 7); 6aa9475 and the `Share.share` plan hits are RELATED (the invite share, the pattern to mirror); every `.rpi-tracking` hit is a plan or research of those slices; the sibling worktrees (w11c, w12a, w12b union, wp10-*, wp4-*, scenelys) hold only the same older plans. No branch or worktree builds the same change: `Share` appears in no `features/recap/` file (Grep, below).
- Task kind: change - STAGE-INPUT `taskKind`: adds to the existing screen 20.
- Premise: CONFIRMED - (a) screen 20 exists and shows sessions, streak change, XP and forfeits but no share and no image: `apps/mobile/features/recap/RecapScreen.tsx:9-12` (header comment names the gap) and the render at `:182-236`; no `Share` import in `features/recap/` (the only `Share` users are `features/pact/InviteEntryScreen.tsx:8,63` and the checkin `VerdictLine` text, unrelated); (b) no view-to-image library is a direct dependency: `apps/mobile/package.json:12-35` lists no `react-native-view-shot`, no Skia, no `expo-sharing`; `expo-file-system` appears only transitively in `package-lock.json:10960,11151` and is not a renderer; (c) main already shares through react-native `Share`: `InviteEntryScreen.tsx:63`.

## Research Questions

1. What of screen 20 did `wp6-streak-recap-mobile` build? (answered, list below)
2. Can a view be rendered to an image with what `apps/mobile/package.json` already holds? (no)
3. How does main use the share sheet, and how is it tested? (InviteEntryScreen pattern)
4. What must the share text contain and omit (D6, AI-RISK, E6-5)?
5. Which copy, a11y and catalogue rules bind the new strings and key?

## Selected Approach

A "Share recap" key on screen 20 that shares a plain-text recap through `Share.share({ message })`, built by a pure function in `features/recap/view.ts`; the shareable image is named as a follow-up.

**Rationale:** The task allows a rendered image only if a library already in `package.json` can render a view to one; none can (`package.json:12-35`), and a native module would need a new dev build and a network install, which the task forbids. Text via `Share` is exactly main's existing share path (`InviteEntryScreen.tsx:63`, tested with `jest.spyOn(Share, 'share')` at `InviteEntryScreen.test.tsx:46`). A text summary carries no snap by construction (E6-5/AC-6.5), so D6 and the AI-RISK prohibitions are not touched.

**Pattern reference:** `apps/mobile/features/pact/InviteEntryScreen.tsx:62-64` (`void Share.share({ message: t(...) }).catch(() => undefined)`); `apps/mobile/features/recap/view.ts:72-89` (pure view; `recapView` already gives members, xp, change, forfeits).

**Implementation impact (preview, not a plan). Files the plan must list:**

- `apps/mobile/features/recap/view.ts` and `view.test.ts`: a pure `recapShare(view, names)` returning the keys and values for the message (or the message parts), no React.
- `apps/mobile/features/recap/RecapScreen.tsx` and `RecapScreen.test.tsx`: the Share key (an `ActionButton`, secondary, `testID="recap-share"`) inside the loaded branch only, after the forfeits block; the header comment's "Gap" line updated (image and best snap remain follow-ups).
- `apps/mobile/lib/i18n/da.ts` and `en.ts`: new keys in the `recap` block (`recap.share`, `recap.shareMessage`, and the pieces below), both catalogues, same placeholders; marked "for David's read" in a comment as the Danish native read stays open (UX-SPEC 11, DECISIONS.md:656 decision 12).
- `apps/mobile/AGENTS.md`: the `features/recap/` row and a Conventions line (the recap is shared as text only; no snap, no image).
- `docs/DECISIONS.md`: a new section `W12b decisions (slice wp6-mobile-recap, 2026-12-30)`.
- `.rpi-tracking/` plan, changes and review files of this slice.
- No `package.json`, lockfile, `app.config.ts`, `app/` route, `services/`, `packages/`, `infra/` or `scripts/spikes/` change.

**Share content (recommendation):** week date, each member's counted of target (names as shown on screen), the streak change line (reached N weeks, or the neutral "Nobody's fault" line), XP. Forfeit text is left out of the shared message: it is the pact's free text (a user-entered string that leaves the app in a message) and the recap's purpose is a card to show off, not the debt; see Open Decisions 2. Numbers come from the API by interpolation, never literals (AGENTS.md convention, `apps/mobile/AGENTS.md` streak line).

## Evidence

### Codebase

What `wp6-streak-recap-mobile` already built of screen 20 (the list the task asks for):

- `apps/mobile/features/recap/RecapScreen.tsx:1-247` - `/recap/[week]`, `hasPact`-guarded. Header: closed weeks only, the recap is never asked for an open week (`:3-6`); shows what the API returns (`:8-12`); states skeleton, error/offline with Retry, not found with a key to Today (`:14-16`); a11y: member figures and streak change as one described element, "Updated" spoken once on iOS after a Retry (`:18-20`).
- Sections rendered (`RecapScreen.tsx:182-236`): header "Week of {{date}}" (`recap-` testID `recap`); Sessions per member (`Member`, `:84-104`: counted of target, missed, rescued); Streak change (`StreakChange`, `:107-120`, `StreakChip` building or lost plus the line); XP (`recap-xp`); Forfeits as the pact's own words without amount, or "No forfeit this week.".
- `features/recap/view.ts:1-89` - `isClosedWeek`, `parseWeekParam`, `streakChange`, `recapView` (members me first, `counted` = verified + rescued, forfeits, xp, change).
- `features/recap/queries.ts:11-22` - `useWeekRecap`, enabled only for a closed week; `RecapLink.tsx` (Today and Plan week link "Last week's recap", closed weeks only).
- Catalogue block `recap` in `lib/i18n/en.ts:49-74` and `da.ts:49-73` (title, week, notClosed, notFound, loadError, offline, sessions, countedOf, counted/missed/rescued plurals, reached/ended, xp, forfeits, forfeitYou/Partner, noForfeit, link).
- Tests: `RecapScreen.test.tsx` (282 lines; negative control for an open week, closed week asks once, `hostTypes()` helper asserting no Image at `:44-56`, `checkEachTest`, the iOS "Updated" cases), `view.test.ts`, `RecapLink.test.tsx`. Fixture `weekRecap` at `lib/testing/fixtures.ts:210-225`.
- What is missing against AC-6.5 (SPEC.md:191): the best snap (no source before the camera loop, DECISIONS.md:652 decision 7; D6 forbids it) and the shareable image / any share action. Both the screen header (`:9-12`) and decision 7 name `wp6-mobile-recap` as the slice that adds them.
- `features/pact/InviteEntryScreen.tsx:8,62-64` and `InviteEntryScreen.test.tsx:4,46` - the share-sheet pattern and its test spy. Copy `invite.shareMessage` in `da.ts:174`, `en.ts:174`.
- `apps/mobile/package.json:12-35` - dependencies: expo, expo-router, react-native 0.88.2, react-native-safe-area-context, react-native-screens, zustand and others; no view-shot, Skia, sharing or canvas library; `package-lock.json:10960,11151` - `expo-file-system` transitive only.
- `apps/mobile/lib/i18n/catalogues.test.ts` (DECISIONS.md:545-ff decision 1-3): every key in da and en with the same placeholders, every key used by code, no rendered string literal outside the catalogue; a new key unused by code fails `check.mjs`.
- `apps/mobile/lib/testing/a11y.ts:241` - `checkEachTest`; `features/auth/ui.tsx:18` - `ActionButton` (carries `minHeight` 44 and a role and label).
- Worktree has no `node_modules`; `C:/dev/cotraining/node_modules` exists (Bash `ls` today). `node scripts/check.mjs` needs it.

### External

None needed: no new library. (react-native `Share` is already in use at `InviteEntryScreen.tsx:63`.)

### Conventions Observed

- Screen strings only through the catalogue, da and en, same placeholders - `apps/mobile/AGENTS.md` Conventions; `catalogues.test.ts`.
- Shared components and tokens, no raw colour or size; controls at least `MIN_TARGET` via `minHeight`, never `hitSlop` - `features/auth/ui.tsx`, `apps/mobile/AGENTS.md`.
- Inline, never a Modal - `components/modal-guard.test.ts`; `Share.share` opens the native sheet, as the invite does.
- A number in copy by interpolation from the API or `rules.ts` - `apps/mobile/AGENTS.md`.
- A slice's decisions as an own `docs/DECISIONS.md` section, "Taken unattended on the plan's recommendation; David may override" - DECISIONS.md:643, 762.
- Each screen test ends in `checkEachTest()`, with negative controls - `RecapScreen.test.tsx`.

## Alternatives Evaluated

### Alternative A: Render the card to an image (view-shot or Skia)

- Summary: draw the recap card and share it as a PNG.
- Pros: matches "shareable image" in AC-6.5 literally.
- Cons: needs `react-native-view-shot` or a Skia build, plus `expo-sharing` or file access to hand a file to the sheet.
- Rejected because: no such library is in `apps/mobile/package.json:12-35`; a native module needs a new dev build and a network install, which the task forbids ("if one is needed, say so and stop"). It is named a follow-up (David adds the dependency and a dev build).

### Alternative B: Share the recap as an image drawn by hand (Views to a data URI)

- Summary: compose pixels without a library.
- Rejected because: React Native has no built-in view-to-bitmap; it would be an invented renderer with no evidence it works on device.

### Alternative C: Share text from a pure function (selected)

- Pros: no dependency, mirrors `InviteEntryScreen`, trivially testable with a `Share.share` spy, carries no snap.
- Cons: not an image.

### Alternative D: Add a best-snap block with a placeholder

- Rejected because: D6 and decision 7 forbid any snap or snap placeholder before the camera loop; the test's `hostTypes()` check asserts no Image.

## Open Decisions for the User

- Shareable image - the text share lands now; the PNG waits for a dependency decision. Recommendation: a follow-up slice that adds `react-native-view-shot` (installed with `npx expo install`, needs a new dev build) once David accepts it; until then the Share key is text-only. Assumed text-only here.
- Forfeit text in the shared message - options: omit (recommended: it is the pact's free text and the card is for the streak and sessions) or include. Assumed omit.
- Danish and English wording of the new keys is David's read (UX-SPEC 11 keeps the Danish native read open). Assumed: drafted on the plan's recommendation, flagged in the catalogue comment and the DECISIONS section.
- Whether the Share key should also show on an open week - recommendation no: an open week has no recap and none is asked for (decision 6).

## Potential Next Research

- Image share - Reason: the AC-6.5 image itself. Reference: option A above; `react-native-view-shot` against Expo SDK 58.
- Best snap pick (user's pick) - Reason: needs the camera loop and the media job; held by D6. Reference: DECISIONS.md:652 decision 7, SPEC.md:191.
- A `risk_deadline` field and a "no closed week yet" field on the stats API - Reason: unrelated open items of decisions 1 and 2, not this slice. Reference: DECISIONS.md:645-646.
