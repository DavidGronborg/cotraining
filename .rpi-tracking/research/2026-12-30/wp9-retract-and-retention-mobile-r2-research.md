<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r2 | agent: research:wp9-retract-and-retention-mobile-r2 -->
# Research: wp9-retract-and-retention-mobile round 2 (confirm round 1 on the new main)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp9-retract-and-retention-mobile-r2
**Repo:** cotraining (worktree `C:/dev/af-wt/wp9-retract-and-retention-mobile-r2`)
**Date:** 2026-12-30

Round 1 of slice `wp9-retract-and-retention-mobile` (Settings: Download my data and Delete my account; screen 24 a named follow-up) ran research, plan and implement, then stopped on a tooling fault (an empty conformance baseline), so it was never reviewed. Its work is applied staged here unchanged (23 staged paths: 12 new files under `apps/mobile`, the modified Settings screen and test, `http.ts`, the da and en catalogues, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`, `docs/STORE-METADATA.md`, and round 1's three tracking files). Main moved from b9c0a5e to ea24027 meanwhile. This round confirms round 1 against its plan and against the API on main, changes nothing unless it finds a defect, and records round 2 in the slice's DECISIONS section in one line. Read-only: nothing under `apps/`, `services/`, `scripts/spikes/` or `infra/` was changed by this stage. I ran `npm ci` (gitignored `node_modules`; `package-lock.json` unchanged) and the slice's suites.

## Scope and Success Criteria

- Scope in: compare round 1's staged files and logs with the plan (every step, every file); read `services/api/cotraining/http/me.py`, `settings.py` and the contract on main; list what main changed since b9c0a5e; decide whether any defect or integration defect exists; fix the one line to add.
- Scope out: any edit to `services/`, `scripts/spikes/`, `infra/`, `packages/`; camera, media, push or realtime I/O; deploy, az, gh, eas, any git remote; re-deciding round 1's open decisions (they stay David's).
- Assumptions (nobody could be asked):
  - A1. Round 1's research and plan are binding and not re-opened: their open decisions were taken unattended on the research's recommendations and stay overridable by David at the gate.
  - A2. The `accountData` block name (round 1 deviation: `da.ts` already has a top-level `account`) is accepted as a plan-faithful adaptation; the plan's keys are unchanged.
  - A3. The round 2 line goes in `docs/DECISIONS.md` as item 12 of the existing W11 section, not a new section.
- Success criteria for this research:
  - The planner can write a plan of no more than one file without re-investigating (the evidence below shows nothing else needs to change).
  - The "no defect" conclusion is supported by the API read and by the suites run on this tree.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-retract-and-retention-mobile --term "Download my data" --term useRequestExport --term requestErasure --repo <worktree>` exited 0 with `hits: 1`, source `branch`: `run/wp9-retract-and-retention-mobile`, reported "merged into HEAD". Disposition: the same slice's round-1 branch, whose tip is b9c0a5e, an ancestor of ea24027 with no commit of its own (`git rev-parse --short run/wp9-retract-and-retention-mobile` prints b9c0a5e); round 1 was never committed. Not shipped: `git ls-tree -r HEAD --name-only | grep -c "features/account\|lib/api/account"` prints 0, and no commit, pickaxe, head-file or worktree hit exists. The change is on this tree only, staged.
- Task kind: change - STAGE-INPUT `taskKind`; this round confirms and records, and changes nothing unless a defect shows.
- Premise: CONFIRMED - the claims the task rests on, each checked at ea24027: (1) round 1's implement finished with no blockers: changes log `## Blockers` reads "None" (`.rpi-tracking/changes/2026-12-29/wp9-retract-and-retention-mobile-changes.md:148-150`) and every Plan step status is `[x]` (`:103-129`). (2) Round 1's work is applied staged here unchanged: `git diff --cached --name-only | wc -l` prints 23 (20 slice files plus the three tracking files), and `git ls-tree` shows none of it in HEAD. (3) Main's only change since the base is the API-only slice `wp9-report-blocker-profile`: `git log --oneline b9c0a5e..HEAD` lists ea24027 and 8c423de; `git diff b9c0a5e HEAD --stat -- packages apps/mobile docs/STORE-METADATA.md` prints nothing, and `services/api/cotraining/http/me.py` is not in the diff. (4) The slice's `docs/DECISIONS.md` section sits after main's W11b section (`docs/DECISIONS.md:891` W11b, `:899` W11, then `## David's decisions`).

## Research Questions

1. Does anything main changed since b9c0a5e reach the slice's files, the contract or the routes the slice calls?
2. Do the erasure and export routes on main still match what `lib/api/account.ts` and the panels assume: methods, paths, body, status codes, shapes, refusals?
3. Does round 1's staged work match its plan: every planned file present, every step marked, bounds respected?
4. Do the slice's suites and the catalogue and modal guards pass on this tree?
5. Is there a defect or an integration defect that justifies a change?
6. Where does the round 2 line go?

## Selected Approach

**Confirm, change no code, add one line (item 12) to the slice's `## W11 decisions` section in `docs/DECISIONS.md`.**

**Rationale:** Main's two new commits touch only `services/api`, `docs/DECISIONS.md` (W11b section and corrections to W11/W10 items 14, 19, 20) and tracking files; nothing under `apps/mobile`, `packages/contracts` or `me.py` (Question 1). The routes, shapes and refusals on main equal round 1's assumptions line for line (Question 2). All 20 planned files are staged and no plan step is open (Question 3). The slice's suites pass on this tree: 11 suites, 111 tests (Question 4). No defect found, so the plan changes only the one DECISIONS line that the task asks for; the full `node scripts/check.mjs` (exit 0 required) is the implementer's step.

**Pattern reference:** `docs/DECISIONS.md:899-910` (the W11 section's numbered items, each marked unattended and overridable; item 10 is the screen 24 follow-up) and the per-round style of `docs/DECISIONS.md:891-895` (W11b items 1 to 3 as corrections after review).

**Implementation impact (preview, not a plan):**

- `docs/DECISIONS.md`: one new item 12 at the end of the W11 section (before `## David's decisions`): round 2 re-confirmed the round-1 slice on ea24027 against `me.py` and the staged plan, found no defect, changed no code.
- `.rpi-tracking/` files for this round (plan, changes, and this research) only.
- Not touched: `services/`, `scripts/spikes/`, `infra/`, `packages/`, `apps/mobile/**`, `package.json`, `package-lock.json`.

## Evidence

### Codebase

API on main, read only:

- `services/api/cotraining/http/me.py:32-40` - router prefix `/v1/me`; `current_user` dependency on every route; 401 and 503 documented on every route. Matches `account.ts:10-12`.
- `me.py:128-133` - `ExportResponse {export_id: UUID, status: Literal["ready","expired"], created_at, expires_at, size_bytes: int}`. `account.ts` `asExport` checks exactly these five fields and the two statuses.
- `me.py:219-236` - `DELETE ""`: `status_code=202`, `ErasureResponse {erasure_request_id: UUID}`, 404 "no such user", docstring: "A repeated request answers the open request's id". `account.ts` `requestErasure` is `DELETE /v1/me` with no body through `asErasure`.
- `me.py:239-254` - `POST /export`, 202, 404, `ExportUnavailable` becomes 503. `requestExport` is `POST /v1/me/export`, no body.
- `me.py:257-270` - `GET /exports/{export_id}`, 404 for another user's. `getExport` encodes the id into the path.
- `me.py:273-302` - `GET /exports/{export_id}/file`: `application/zip`, `Content-Disposition: attachment`, `Cache-Control: no-store`, 404, 503. `getExportFile` sends `Accept: application/zip` and a bearer, maps non-2xx through `errorFor`, refuses a non-zip 200 as `shape`.
- `services/api/cotraining/settings.py:171,173,180` - `erasure_completion_days: int = 30`, `export_ttl_hours: int = 24`, `export_reuse_minutes: int = 60`; mirrored by `features/account/rules.ts` (`ERASURE_COMPLETION_DAYS = 30`, `EXPORT_TTL_HOURS = 24`) and pinned by `rules.test.ts`.
- `packages/contracts/src/schema.d.ts:1146-1155` - `ErasureResponse` and `ExportResponse` types, unchanged since b9c0a5e (empty `git diff b9c0a5e HEAD -- packages`).

What main changed since b9c0a5e (`git diff --stat b9c0a5e HEAD`, 14 files):

- Only: tracking files of `wp9-report-blocker-profile` (plan, research, changes, reviews, seals, a union-review log), `docs/DECISIONS.md` (+14 -?: W11b section at `:891` and corrections to existing items at `:800-809`), `services/api/AGENTS.md`, `services/api/cotraining/app/trust/commands.py` and three API test files. No file under `apps/mobile`, `packages/contracts`, `docs/STORE-METADATA.md`, or the routes this slice calls.

Mobile, round 1's staged work (reading the three new source files and the `http.ts` diff):

- `apps/mobile/lib/api/account.ts:1-110` - the four calls and `accountErrorKind` as planned (Step 1.2); contract types from `@cotraining/contracts`, none hand-written.
- `apps/mobile/lib/api/http.ts:46-47` - the only change: `export` on `errorFor`, plus a comment (Step 1.1). `git diff --cached` shows one hunk.
- `apps/mobile/features/account/DeleteAccountPanel.tsx:33-80` - closed state shows the action; open state shows the confirmation with `{ days: ERASURE_COMPLETION_DAYS }`, "Keep" first, no focus call, "Delete account" busy while pending, `erase.mutate(undefined, { onSuccess: () => void signOut() })`, an error line by `accountErrorKind` with the confirmation left open. No `Modal` import.
- `apps/mobile/features/account/DownloadDataPanel.tsx:34-110` - request, ready (live region plus `useAnnounce`) or expired (Request again), the Open button only when `useExportFileOpener()` is not null, otherwise `notHere`; errors with Retry; no polling.
- `apps/mobile/features/account/queries.ts:9-21` - both mutations through `useSession` `authed`.
- `apps/mobile/lib/i18n/da.ts:285-287` - the new block is `accountData` (top-level `account` already exists at `da.ts:159`), with the "awaits David's and counsel's read" comment; plan deviation recorded in the changes log `:133-135` and DECISIONS item 5.
- `docs/DECISIONS.md:899-910` - W11 items 1 to 11 present; item 10 is the screen 24 follow-up.
- `docs/STORE-METADATA.md:155` - the deletion-request line says the in-app controls have landed; the file opener and the web link stay open.
- `apps/mobile/AGENTS.md:17-18` - `features/settings/` row updated and a `features/account/` row added.

Verification run today on this tree (`C:/dev/af-wt/wp9-retract-and-retention-mobile-r2`, after `npm ci`; `git status --short package-lock.json` prints nothing):

- `npm test -w @cotraining/mobile -- features/account features/settings lib/api/account lib/api/http lib/i18n components/modal-guard`: "Test Suites: 11 passed, 11 total; Tests: 111 passed, 111 total".
- Round 1's own log: `node scripts/check.mjs` exit 0, 18 steps, mobile 97 suites and 1485 tests, on b9c0a5e (`changes.md:84`, `:93-97`). The full chain on ea24027 has not been run by this stage; it is the implementer's verification, and the API-side change in 8c423de reaches only report routes.

### External

- None. No library or service claim is made.

### Conventions Observed

- A slice's DECISIONS section is `## W<n> decisions (slice <slug>, <date>)`, numbered items, each choice marked unattended and overridable - `docs/DECISIONS.md:899`, `:891`.
- A later round's findings land as numbered items in the same section (W11b items 1 to 3 as corrections) - `docs/DECISIONS.md:891-895`.
- The main session owns commits; implement stages stage but never commit - `.rpi-tracking/changes/2026-12-29/wp9-retract-and-retention-mobile-changes.md:157`.

## Alternatives Evaluated

### Alternative A: re-derive and rewrite parts of round 1 (copy, structure, the `accountData` name)

- Summary: use the round to polish copy, rename the block back to `account` by merging into the existing one, or add the export adapter.
- Pros: none that the task asks for.
- Cons: the task says change nothing unless it is a defect or an integration defect; the rename would mix two screens' copy and break the plan-faithful tests; an adapter needs two native modules and a new development build, which is David's decision (round 1 research Alternative C).
- Rejected because: no defect shown (Evidence above); the task's bounds say change nothing otherwise.

### Alternative B: a new `## W11c decisions` section for round 2

- Summary: record the round in its own section.
- Pros: separates the round from round 1.
- Cons: the task says "in the slice's DECISIONS section in one line"; a second section splits one slice's record; W11b is a different slice.
- Rejected because: the task names the slice's existing section and one line.

### Alternative C: run the full `node scripts/check.mjs` in this research stage

- Summary: confirm the chain exit 0 now.
- Pros: earlier evidence.
- Cons: 8 min 36 s per run in round 1; research writes no code and the plan's verification step is the implementer's, with the slice staged.
- Rejected because: the targeted suites (111 tests) cover every file this slice owns, and the plan carries the full chain as its Step 6.1.

## Open Decisions for the User

- None new this round. Round 1's open decisions stand, each overridable by David at the gate: the export file opener as a port with no adapter (`expo-file-system`, `expo-sharing` and a new development build are David's), export wording without a link or mail, the delete copy ("within `{{days}}` days", shared history stays; for David and counsel to read), sign-out straight after the 202, a lost 202, and screen 24 as a named follow-up. They are listed in `docs/DECISIONS.md` W11 items 2, 3, 5, 6, 7 and 10.
- A note for the gate, not a decision: the round 1 commit does not exist yet. The main session commits the slice (`apps/mobile`, `docs`, `.rpi-tracking`) with the review seals after round 2's review; on this client repository the merge to main is David's (A10).

## Potential Next Research

- The export file adapter (fetch with bearer through `getExportFile`, write, share) - Reason: the one thing this slice cannot finish; needs David's dependency decision. Reference: `me.py:273-302`, round 1 research Alternative C.
- Screen 24 and the retract API - Reason: needs snaps, `snap_retract_seconds` and David's retract decision. Reference: `UX-SPEC.md:113,195,257`, W11 item 10.
- A deletion-pending read state - Reason: the API answers 401 on every route after the request. Reference: `docs/DECISIONS.md` W10 item 14 A1.
- Device check of the confirmation and the ready line (VoiceOver, TalkBack, largest text) - Reason: only a device can confirm it; David's TestFlight step. Reference: W11 item 11.
