<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-mobile-start-live-r1 | agent: research:wp4-mobile-start-live-r1 -->
# Research: wp4-mobile-start-live-r1 (integration round 1: finish the rebase of round 0 onto main e316212)

**Commit:** e316212a355a1cd0230157395972a2a2e240cd0d
**Branch:** run/wp4-mobile-start-live-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-mobile-start-live-r1 of C:/dev/cotraining)
**Date:** 2026-12-31

Round 0 of wp4-mobile-start-live (W15a: screens 7 to 10 and 14, the consent sheet at Start, the server-stored consent text versions; cotraining-D12) reviewed Complete (0 Critical, 0 Major), but its rebase onto main conflicted with wp7-push-client (0d00a6f). Round 0's whole commit is staged here. This research records the state of the hand-resolved conflicts, what remains to fix, and the carried Minors, so the plan can act without re-investigating. The existing round 0 research (`wp4-mobile-start-live-research.md`) still governs the feature itself; this file covers only the integration.

## Scope and Success Criteria

- Scope in: the AGENTS.md duplicates; verify the DECISIONS, i18n and `_layout.tsx` merges; the carried review's four Minors (F-m9 to F-m12, review RT28 to RT30, RT34) and the union review's integration Minor if cheap; one line for round 1 in the slice's DECISIONS section; `npm ci` and `node scripts/check.mjs`.
- Scope out: any change to `infra/`, `scripts/spikes/`, a new dependency, a migration, an adapter for the camera (wp4-capture-lib), RT43 (a contract change, deferred), and any deploy, az, gh or eas call.
- Assumptions: (1) the union review's one Minor ("an integration line to resolve at rebase") is the AGENTS.md duplicate-line pair the task names; the union log itself is not in this worktree (only its seal, `.rpi-tracking/reviews/2026-12-31/wp4-mobile-start-live-union-review.seal.json`). (2) The slice is `change` work on a staged tree; no conflict markers remain. (3) No hub or gate is reachable beyond the structured result.
- Success criteria for this research:
  - the planner knows exactly which lines of `apps/mobile/AGENTS.md` to merge and delete;
  - the planner knows which carried Minors are cheap and where each fix lives;
  - the one blocker to `check.mjs` exit 0 is named with options.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-mobile-start-live-r1 --repo <worktree> --term wp4-mobile-start-live --term ConsentSheet --term consent_version` exited 0 with 33 hits, 0 in commits or branches. Dispositioned: the 2 pickaxe and 2 head-file hits for `ConsentSheet` are W3's `wp8-shared-components` plan and research (related: that slice's own component, a different one); the worktree-file hits are the same two files copied into 13 worktrees, plus sibling slices' plans that cite `wp4-mobile-start-live` as a dependency (`wp4-live-channel-r1`, `wp4-moment-job`), and this slice's own round 0 staged here and in its union worktree `w15-wp4-mobile-start-live-r1-union` (the same change in progress, which is this round's predecessor and not a second implementation). `git log main --grep=wp4-mobile-start-live` returns nothing: the change is not on main.
- Task kind: change - STAGE-INPUT `taskKind`; round 1 of an existing slice.
- Premise: CONFIRMED - each claim the task makes was checked in the worktree today: (a) HEAD is e316212 on `run/wp4-mobile-start-live-r1` and the slice is staged (`git status`); (b) no conflict markers remain (`git diff --name-only --diff-filter=U` empty; grep for `<<<<<<<` empty); (c) `docs/DECISIONS.md` holds both W14b (`:1136`) and W15a (`:1155`) sections, before `## David's decisions` (`:1174`); (d) `apps/mobile/lib/i18n/da.ts` has `push` at `:635` and `session` at `:671`, `en.ts` has `push` at `:630` and `session` at `:666`, both as top-level siblings (indent 2, closing `};` at `da.ts` end and `en.ts:723`); (e) `apps/mobile/AGENTS.md` has the `app/` row twice (`:11`, `:12`) and the D6 bullet twice (`:57`, `:59`); (f) `app/_layout.tsx` holds both `PushMount` (`:101`, `:146`) and the `session/[session]` screen (`:58`).

## Research Questions

- Q1. Which AGENTS.md lines are duplicates, and what must each merged line hold?
- Q2. Are the i18n, DECISIONS and `_layout.tsx` merges whole?
- Q3. Which carried Minors are cheap, and where do they land?
- Q4. What stops `node scripts/check.mjs` from exiting 0, and what is the install state?

## Selected Approach

Resolve the integration in place: merge each AGENTS.md pair into one line, keep the already-whole i18n, DECISIONS and layout merges, fix the four carried Minors with small test-and-view edits, add a one-line round 1 note to the W15a section, then run `npm ci` and `node scripts/check.mjs`; name the secret-scan baseline line as the one thing outside the slice.

**Rationale:** the merges outside AGENTS.md are already whole (Premise c, d, f). The AGENTS.md duplicates are residue of a conflict resolved "keep both" on a line each side edited, so one pair line must replace each. The Minors are all in files the slice owns (review F-m9 to F-m12).

**Pattern reference:** push's rows in `apps/mobile/AGENTS.md:35` (`lib/push/`) and `:58` (the push bullet, "cotraining-D12 lifted D6's build lock for push"), which the merged lines mirror; the existing drift-test pattern at `apps/mobile/features/pact/rules.test.ts:98`.

**Implementation impact (preview, not a plan):**

- `apps/mobile/AGENTS.md`:
  - `app/` row: delete line 11 (push's edit, base wording) and keep line 12 (round 0's), adding to it push's addition from line 11: `; \`PushMount\` mounts \`lib/push/PushLifecycle\` with the session, the pact and the navigator's readiness`. Main's row (`git show main:apps/mobile/AGENTS.md`, line 11) shows push's addition is that clause alone, after "the test sign-in strip and the account link".
  - D6 bullet: line 57 is main's untouched original (main line 55) and line 59 is round 0's edit (adds `push`, `photo or push permission`, and the camera-permission port sentence). Delete line 57. Line 59 stays, with one added sentence: cotraining-D12 lifted the build lock for push and for the camera session alike; real users still wait for C1 to C4. The push bullet at line 58 stays as is.
- `apps/mobile/features/pact/rules.ts` and `rules.test.ts`: F-m9, add the retention-days value to the session fingerprint input and record the new hash.
- `apps/mobile/features/session/view.ts` and `view.test.ts`: F-m10, map the non-retryable refusals (`week_not_locked`, `pact_not_active`) to `session.notStartable`.
- `apps/mobile/features/session/SessionScreen.tsx` and its test: F-m11 (a local `starting` flag before the permission await, feeding the sheet's busy key) and F-m12 (start the store live on a partner camera session that is not live and assert it stays live).
- `docs/DECISIONS.md`: one round 1 line in the W15a section (`:1155`), in the style of `### Integration round 1` at `:1062`.

## Evidence

### Codebase

- `apps/mobile/AGENTS.md:11` and `:12` - two `app/` rows. Line 11 holds `PushMount` and not `session/[session]`; line 12 holds `session/[session]` (guard list and route entry) and not `PushMount`. Main's row (`git show main:apps/mobile/AGENTS.md:11`) is line 11 less nothing: push's only edit to the row was the `PushMount` clause.
- `apps/mobile/AGENTS.md:57`, `:58`, `:59` - the D6 bullet (original, identical to main line 55), the push bullet (main line 56), and round 0's rewritten D6 bullet. Only `:57` and `:59` are a pair.
- `apps/mobile/AGENTS.md:36` - the `lib/live/` row carries round 0's W15a sentence; `:35` the `lib/push/` row: both present, no duplicate (main has `lib/live` at line 34).
- `apps/mobile/AGENTS.md:5` - the intro paragraph carries the W14b push sentence; check in the plan whether it needs one W15a sentence (round 0's research may have added it; the staged diff would show).
- `apps/mobile/app/_layout.tsx:58, :101, :146` - the `session/[session]` screen, `PushMount` and its use, together.
- `apps/mobile/lib/i18n/da.ts:635, :671` and `en.ts:630, :666` - `push` then `session`, both top-level, each with its own comment header; the files differ from main by 64 added lines each (`git diff --cached --stat main`).
- `docs/DECISIONS.md:1136, :1155, :1174` - W14b, W15a, "David's decisions".
- `scripts/secret-scan.mjs` run today: `1498 files, 1 findings`, the one at `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` (`generic-assignment`, the `ACCESS_TOKEN_ENV` constant name line). That file is on main (c1e5998 is the last commit to touch the scanner; it has no allowlist for this line). `node scripts/check.mjs` runs the scan first, so it cannot exit 0 on this tree.
- `node_modules` is absent in the worktree (`ls node_modules apps/mobile/node_modules` fails): `npm ci` and `uv sync --project services/api` are needed first (CLAUDE.md:36-38).
- Carried review `.rpi-tracking/reviews/2026-12-31/wp4-mobile-start-live-review-carried.md`: Minors F-m9 (`rules.test.ts:98`), F-m10 (`view.ts:69`), F-m11 (`SessionScreen.tsx:128`), F-m12 (`SessionScreen.test.tsx:342`); RT43 deferred (`contract-change`); RT32 a note for wp4-capture-lib.

### External

- None.

### Conventions Observed

- Integration rounds are recorded as one `### Integration round N (main <sha>, <date>)` entry inside the slice's DECISIONS section - `docs/DECISIONS.md:1062`, `:1070`.
- Round 0's plan is read-only after its gate; round 1's work goes into this round's own plan and changes log.
- Source-text tests fold CRLF (CLAUDE.md of the platform repo, "Worktree LF"): tests read `fields.py` as text (`rules.test.ts:56-63`).

## Alternatives Evaluated

### Alternative A: Redo the rebase with a three-way merge tool

- Summary: abort the staged state and re-run the rebase to get a fresh conflict set.
- Pros: a machine-checked result.
- Cons: throws away the by-hand resolution that is already whole in four files; the seal check treats any resolution other than keep-both as `integration-edit` anyway.
- Rejected because: Premise (c) to (f) shows only AGENTS.md remains wrong.

### Alternative B: Leave the AGENTS.md duplicates and fix at land

- Summary: let David's landing clean the lines.
- Pros: no work now.
- Cons: the union Minor stays open and a doubled D6 bullet gives two different rules for the same lock.
- Rejected because: the task names the merge and it is a few lines.

### Alternative C: Reword the wp7 plan line to clear the scan

- Summary: edit `wp7-expo-push-sender-plan.md:149` so the scan reads 0 findings.
- Pros: check.mjs can pass.
- Cons: edits another slice's committed tracking file and is a security-scanner-adjacent choice; the carried review calls it David's decision (options: a scanner allowlist entry, a rewording, or accepting the red).
- Rejected because: it is out of the slice's scope; recorded below as an open decision.

## Open Decisions for the User

- The secret-scan finding at `wp7-expo-push-sender-plan.md:149` blocks `node scripts/check.mjs` from exiting 0 on every W15a slice - options: (a) one exact `value` allowlist entry in `scripts/secret-scan.mjs`; (b) reword that plan line; (c) accept the red step and run the other check.mjs steps individually. Recommendation: (b) if David lets a slice touch it, since it is a constant name in prose and changes no scanner. Until decided, treat that one finding as the known baseline and report every other step green.
- The consent, camera-needed, no-camera, live and end copy (en and da) still awaits David's and counsel's read (RT14, RT39); the D8 manual-mode tension with UX-SPEC 4 to 7 goes with it. Recommendation: unchanged from round 0; not this round's work.
- AC-X12: whether the consent sheet counts as a change to how the camera is used. Recommendation: unchanged, David decides at merge.

## Potential Next Research

- RT43, planned minutes on the session read - Reason: needs a contract change. Reference: carried review RT43.
- RT32, `LiveSession` resets the indicator to off on mount - Reason: a hazard for wp4-capture-lib. Reference: `apps/mobile/features/session/LiveSession.tsx:45`.
- RT31 and RT40: confirm no TestFlight build that signs a pact is in testers' hands before the API ships (`PactSign` is non-additive). Reference: `services/api/cotraining/http/pacts.py:65`.
