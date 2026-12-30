<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: research:wp8-verify-screen-static -->
# Research: wp8-verify-screen-static (the partner's verify screen in its static form)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp8-verify-screen-static
**Repo:** cotraining (worktree C:/dev/af-wt/wp8-verify-screen-static)
**Date:** 2026-12-30

CoTraining BUILD wave W12b, slice `wp8-verify-screen-static` (WP8, WP5), pulled forward before the WP4 gate by cotraining-D10 (platform repo `delivery/cotraining/decisions/2026-12-30-1.md`; WAVE-PLAN row line 144 there: "Screen 17 against the proof read contract"). The task: build screen 17 in its static form (UX-SPEC layout and states, shared components and tokens), wired to the approve/dispute main already has, with the snap areas drawn as the empty or missed-snap state from synthetic fixtures. No image from any server, no capture (D6). Build and test commands come from the repo's CLAUDE.md (it has one); verification is `node scripts/check.mjs`.

## Scope and Success Criteria

- Scope in: evolve `apps/mobile/features/verify/VerifyScreen.tsx` (screen 17, the one verify screen) to UX-SPEC 5 and 9; a presentational snap-set area drawn from Views (no image, no icon library); catalogue strings da and en; synthetic fixtures; tests; apps/mobile AGENTS.md rows; the slice's DECISIONS section.
- Scope out (named follow-ups behind the gate): the snap viewer (flip Back/Front, Show back blur, Report this snap per snap), the 5-minute media URL, re-proof wiring (`wp5-verify-reproof`), the live screen 17 (`wp5-mobile-verify`), sticky-bar behaviour on a device. No `services/`, `scripts/spikes/`, `infra/`. No new dependency.
- Assumptions (unattended, no one to ask):
  1. There is no "proof read contract" in the repo yet: no endpoint, schema or type returns a snap set (see Evidence). "Static form" therefore means the snap area is driven by a local view-model plus synthetic fixtures, not by the API.
  2. The existing verify screen is evolved; no second route (the task says so and `app/verify/[session].tsx` already exists).
  3. All new Danish copy is the implementer's draft and is marked for David's read (UX-SPEC 11; DESIGN-DIRECTION assumption 7), as W7 decision 10 did.
- Success criteria for this research:
  - The planner can write the plan without re-investigating the existing screen, the tokens, the a11y helpers or the copy rules.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - ran `node scripts/already-shipped.mjs --slug wp8-verify-screen-static --term verify-screen-static --term VerifySnaps --repo <worktree>` from the platform: exit 1, one hit, `worktree-file` in C:/dev/af-wt/wp10-admin-metrics-crash `.rpi-tracking/research/2026-12-30/wp10-admin-metrics-crash-research.md` (a sibling wave slice's research that names this slice in passing): unrelated. No commit, pickaxe or branch hit. The built screen 17 for the manual loop (`wp5-manual-checkin-mobile`) is related, not the same change: it has no snap area, which this slice adds (see Premise).
- Task kind: change - STAGE-INPUT `taskKind`; it evolves an existing screen.
- Premise: CONFIRMED - (a) a verify screen exists and approve/dispute are wired: `apps/mobile/features/verify/VerifyScreen.tsx:72-90` (`useApproveSession`, `useDisputeSession` mutations on Approve and Send dispute), route `apps/mobile/app/verify/[session].tsx`; (b) it shows no snap area and its lead says "no snaps" as a sentence only: `apps/mobile/lib/i18n/en.ts:413` (`lead: '{{name}} checked in by hand: no snaps. You decide.'`); (c) no snap-set data exists to read: `packages/contracts/openapi.json` mentions snaps only as `snap_count` (line 1659) and `missed_reason` (1590) on the session response, and `apps/mobile/lib/testing/fixtures.ts:141` sets `snap_count: 0`; `grep -i proof` over code, contracts and docs finds only `.rpi-tracking` artefacts. The task's claim that "main already has" approve/dispute is true; the WAVE-PLAN's "proof read contract" does not exist on main (assumption 1).

## Research Questions

1. Is there a verify screen already, and what does it do? (evolve or add)
2. What does the UX spec require of screen 17 beyond what is built?
3. What data can the snap area draw from before the gate?
4. Which shared components, tokens, copy rules and a11y helpers bind?
5. Which files does the slice write, and does anything need a new dependency?

## Selected Approach

**Evolve `VerifyScreen` in place: add a presentational `SnapSet` (empty, missed-plate and "couldn't load" slots, drawn from Views) fed by a pure view-model `snaps.ts` derived from the session, with synthetic slot fixtures for the tests.**

**Rationale:** The screen, its approve/dispute wiring, the `canVerify` and `canSendDispute` guards, the already-decided conflict and the states of UX-SPEC 5 are built and tested (VerifyScreen.tsx:1-262, VerifyScreen.test.tsx 377 lines). What UX-SPEC 17 adds is the snap area: the "no snaps. {name} ended with 0 of {n}. You decide." empty state, the striped missed plate with a cross and "Missed", never red, and the partial "Couldn't load" slot (UX-SPEC 7 row 17, lines 152). The only data about snaps on main is `snap_count` and `missed_reason`, so the view-model derives the area from those and everything richer comes from synthetic fixtures in tests. Nothing loads an image, so D6 holds and no dependency is needed.

**Pattern reference:** `features/checkin/VerdictLine.tsx` (a small presentational component, one accessible element, joined label, shared `styles as ui`); `features/streak/view.ts` (pure view-model, `now` passed in); `features/recap/RecapScreen.tsx:9-10` (a source gap stated in the file header, no placeholder drawn). DESIGN-SYSTEM.md line 55: `SnapStrip` is "prints plus dashed ? slots; a missed slot as a striped plate", used on screens 9, 14, 17.

**Implementation impact (preview, not a plan). Files the plan will write:**

- `apps/mobile/features/verify/snaps.ts` (new): pure `snapAreaOf(session, expected)` returning `{ kind: 'empty' | 'slots', slots }` where a slot is `missed` (with a reason from the closed set `window_expired`, `not_reached`, `capture_failed`) or `unavailable`; the expected count comes from `features/pact/rules.ts` `SNAPS_PER_SESSION_MIN/MAX` (2 and 3), never a literal.
- `apps/mobile/features/verify/snaps.test.ts` (new).
- `apps/mobile/features/verify/SnapSet.tsx` (new): the area; striped plate drawn from Views using `lib/tokens` colours, no icon library, no emoji, no image; cross mark drawn from Views; one accessible element per slot with a label; text, not colour alone.
- `apps/mobile/features/verify/SnapSet.test.tsx` (new): fixtures for empty, missed (all three reasons), partial; `checkEachTest()` in each describe; negative control that no `Image` and no URL is rendered.
- `apps/mobile/features/verify/VerifyScreen.tsx` (edit): mount `SnapSet`; the lead for a session with no snaps reads from the new copy; keep approve/dispute untouched.
- `apps/mobile/features/verify/VerifyScreen.test.tsx` (edit): the snap-area cases and the lead copy; existing cases stay.
- `apps/mobile/lib/testing/fixtures.ts` (edit): synthetic `snapSlot()` fixtures (synthetic names only).
- `apps/mobile/lib/i18n/da.ts`, `en.ts` (edit): `verify.snaps.*` strings (empty, missed gentle copy, unavailable, alt-text sentence), da marked for David's read; the key-set test compares the catalogues.
- `apps/mobile/AGENTS.md` (edit): `features/verify/` row and one convention line (a snap area draws no image before the gate).
- `docs/DECISIONS.md` (edit): the slice's own section "W12b decisions (slice wp8-verify-screen-static, 2026-12-30)".
- A tracking changes/review log belongs to later phases.

If a new dependency turns out to be needed (none is expected), the plan says so and stops.

## Evidence

### Codebase

- `apps/mobile/features/verify/VerifyScreen.tsx:1-262` - the one verify screen, route `/verify/[session]`, under `hasPact`; shows times, minutes, `VerdictLine`, auto-approval line, `Verdict` (Approve, Dispute with inline reason, confirmation in a polite live region), `ReportPanel` for the partner's checked-in session, states loading/offline/error/not found/stale/profile unread.
- `VerifyScreen.tsx:72-81, 91-100` - Approve and Send dispute go through `useApproveSession`, `useDisputeSession` and `canVerify` / `canSendDispute` (`features/checkin/verdict.ts:122,129`); the file header (lines 1-26) names the rules to keep.
- `apps/mobile/features/verify/VerifyScreen.test.tsx:108-135, 237-377` - negative controls (owner never offered keys; no blank dispute), UX-SPEC 5 states, Report cases; `checkEachTest` imported (line 10).
- `apps/mobile/lib/i18n/en.ts:411-441` - the `verify` catalogue block; `lead` says "no snaps" as text. `da.ts` is the typed source; `en` is `typeof da` (AGENTS.md Conventions).
- `apps/mobile/lib/testing/fixtures.ts:121-146` - `session()` fixture with `snap_count: 0`, `missed_reason: null`; `USER_A`, `USER_B`, `PACT_ID` synthetic.
- `packages/contracts/openapi.json:1590,1659` - the session response carries `missed_reason` and `snap_count`; no snap list, no media URL.
- `apps/mobile/features/pact/rules.ts:6-9` - `SNAPS_PER_SESSION_MIN = 2`, `SNAPS_PER_SESSION_MAX = 3` mirrored from `cotraining.settings`, drift-tested.
- `apps/mobile/features/checkin/VerdictLine.tsx` - state words incl. missed reasons; `MISSED_REASONS` there are the session-level reasons (`below_minimum`, `day_ended`, ...), different from the snap-level reasons of UX-SPEC 9 (`window_expired`, `not_reached`, `capture_failed`).
- `apps/mobile/lib/testing/a11y.ts:174-251` - `expectAccessibleControls`, `expectTextScales`, `expectHeader`, `checkEachTest({header})`; every screen test calls it.
- `apps/mobile/AGENTS.md` Boundaries and Conventions - no camera/upload/push/realtime before C1-C4; no raw colour or size; marks drawn from Views, no icon library, no emoji, no image; targets at least `MIN_TARGET`; no `maxFontSizeMultiplier`/`numberOfLines`; `useAnnounce` for state changes.
- `docs/DECISIONS.md:583-593` (W7 wp5-manual-checkin-mobile decisions 2, 5, 9, 10, 11): the dispute reason is inline, the owner sees read-only, the already-decided conflict re-reads, Danish copy awaits David's read; heading shape of the newest section at line 891 (`## W11b decisions (slice ..., date)`).

### External

- Platform repo `delivery/cotraining/design/UX-SPEC.md` (read, no web source): section 5 row 17 (line 152): empty "No snaps. Jonas ended with 0 of 3. You decide."; skeleton; error "Couldn't load the snaps. Retry." with Approve and Dispute disabled until the set loads; partial slots "Couldn't load", the missed slot "a striped plate with a cross and 'Missed', never red"; stale auto-approval countdown only if Q9 keeps auto-approve. Section 9 (lines 200-206): sticky Approve/Dispute bar above the fold; missed copy "One snap was missed. The session still counts: you decide."; Dispute needs a reason. Section 8: blur-by-default, per-snap Report and retract are proposals needing C1 and David (not built here). Section 11: sentence case, banned words ("capture", "media", "content" in user copy; "Try again"), numbers from config. Section 12: 4.5:1 text, 44 pt targets, alt text on snaps ("Jonas's front snap, 17:49"), dynamic type.
- Platform repo `delivery/cotraining/design/DESIGN-SYSTEM.md:55`: the `SnapStrip` entry. `delivery/cotraining/decisions/2026-12-30-1.md` (D10): the pull-forward and its bounds.

### Conventions Observed

- A presentational component per concern, no data fetching, tests beside it (`components/`, `features/*/`).
- Pure view-model modules with `now` or numbers passed in (`features/streak/view.ts`, `features/recap/view.ts`).
- Copy through the catalogue only, da typed source, en `typeof da`, key-set test; Danish marked for David's read in the slice's DECISIONS (decision 10 of W7).
- Each screen test runs `checkEachTest()` and holds a negative control named in its header.
- A gap with no source is stated in the file header and drawn as nothing (`RecapScreen.tsx:9-10`).

## Alternatives Evaluated

### Alternative A: a second screen `verify-snaps` next to the manual one
- Summary: a new route for the snap-set form.
- Pros: leaves the tested screen untouched.
- Cons: two screens for one route purpose; duplicate states and approve/dispute wiring.
- Rejected because: the task says to evolve an existing screen rather than add a second one; `/verify/[session]` already exists and is guarded.

### Alternative B: add a typed proof read client and mock it
- Summary: invent a `GET .../proof` type in `lib/api` to match the "proof read contract".
- Pros: the screen would already match the future API.
- Cons: types come from `@cotraining/contracts`, never hand-written (AGENTS.md Conventions); no such endpoint exists, `services/` is out of bounds.
- Rejected because: it would invent a contract; the spec is the source of truth. Named as the follow-up behind the gate instead.

### Alternative C: draw image placeholders (grey boxes with a blurred look)
- Summary: lay the snap area out for the viewer.
- Pros: closer to the final layout.
- Cons: `RecapScreen` set the precedent of drawing no snap and no placeholder; a placeholder implies a loader.
- Rejected because: the viewer is a follow-up, and the empty and missed states are the only ones the spec's text defines without an image.

## Open Decisions for the User

- Danish copy for `verify.snaps.*` - drafted by the implementer; recommendation: ship as drafted and read in David's pass, as W7 decision 10.
- Q9 (auto-approval line) stays as built (AC-5.3, UX-SPEC 9 note 6); recommendation: no change.
- Whether the slot count shown in "ended with 0 of {n}" is the pact's maximum (3) or a range "2 or 3": recommendation: use the range from `rules.ts` ("0 of 2 or 3"), because the per-session count is a draw and no field carries it.
- The sticky bar of UX-SPEC 9 (Approve and Dispute above the fold): recommendation: keep the built inline keys in this static slice; a pinned bar needs a device check (E8-6) and is a follow-up.

## Potential Next Research

- The proof read contract (snap list, media URL of 5 minutes, per-snap states) - Reason: `wp5-verify-reproof` and the live screen need it; none exists on main. Reference: `openapi.json:1659`, WAVE-PLAN lines 144, 154.
- Back-image blur, Report this snap, alt text with real times - Reason: needs C1 and Q3. Reference: UX-SPEC 8, 12.
- Sticky bar and dynamic type on a device - Reason: E8-6 is device-only. Reference: UX-SPEC 12.
