<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: implement:wp6-mobile-recap -->
# Changes: wp6-mobile-recap (screen 20, share the recap as text, no snap)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp6-mobile-recap-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended, wf-wave; no pause requested)

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp6-mobile-recap`, branch `run/wp6-mobile-recap` from `main` ea24027. Rules and commands from the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`; the rpi skills and `SKILLS.lock.json` were read in the platform. No Agent tool in this stage: all work ran in this agent's own context.

## Summary

What `wp6-streak-recap-mobile` (W8) already built of screen 20 is listed in `docs/DECISIONS.md` W12b decision 1: the closed-week and Monday-date guards, sessions per member (counted of target, missed, rescued), the streak change, XP, forfeits in the pact's words, the loading, error, offline and not-found states, the a11y pass, `RecapLink` and the tests. What was missing without a snap was a share action. No library in `apps/mobile/package.json` renders a view to an image, so this slice adds a "Share recap" key on a loaded closed recap that opens react-native `Share` (the invite's share sheet) with a plain-text message: the week's date, each member's sessions counted of target, the streak change and the XP. A pure `recapShare` in `features/recap/view.ts` picks what may leave the app; it never carries the forfeit text, and nothing draws, shows or uploads a snap (D6). The copy is in both catalogues, marked for David's read. The shareable PNG is named as follow-up `wp6-recap-image` (needs `react-native-view-shot` or Skia, `expo-sharing` and a new dev build). No dependency, no schema, no service change.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-30/wp6-mobile-recap-changes.md` — this log.

### Modified

- `apps/mobile/features/recap/view.ts` — `ShareMember`, `RecapShare` and pure `recapShare(view)` (members' counted and target, me first; streak change; XP; no forfeits); header comment says what the share may carry.
- `apps/mobile/features/recap/view.test.ts` — `describe('recapShare')`: content, failed week, negative control (no forfeit text, no `forfeits` key), a member with no target.
- `apps/mobile/features/recap/RecapScreen.tsx` — `Share` import; `share()` composes the message from `recapShare` through the catalogue and calls `Share.share({ message })` with `.catch(() => undefined)`; a secondary `ActionButton` `recap-share` after the forfeits block in the loaded branch only; `nameOf` widened to `{ isMe: boolean }`; header comment's "Gap" sentence rewritten.
- `apps/mobile/features/recap/RecapScreen.test.tsx` — `Share` import; `describe('share the recap as text (W12b wp6-mobile-recap)')` with `checkEachTest()` and nine cases (see Validation).
- `apps/mobile/lib/i18n/en.ts` — `recap.share`, `recap.shareMember`, `recap.shareMessage`, with a "for David's read" comment.
- `apps/mobile/lib/i18n/da.ts` — the same three keys, same placeholders, same comment.
- `apps/mobile/AGENTS.md` — the `features/recap/` row and the streak/recap Conventions line name the text share and `recapShare`.
- `docs/DECISIONS.md` — new section `## W12b decisions (slice wp6-mobile-recap, 2026-12-30)` before `## David's decisions`, six decisions, two **VERIFY (David)**.

### Removed

- none

## Validation

### Phase 0: Worktree setup

- `npm ci --prefer-offline --no-audit --no-fund` at the worktree root — pass (1430 packages from the npm cache, 1 min 13 s; no junction needed). `uv sync` ran inside `node scripts/check.mjs` — pass.
- `git diff --cached --name-only -- package-lock.json apps/mobile/package.json` — prints nothing.

### Phase 1: The pure share model

- `npx jest features/recap/view.test.ts` (in `apps/mobile`) — pass, four new `recapShare` cases.

### Phase 2: Copy and the screen

- `npx jest features/recap lib/i18n` (in `apps/mobile`) — pass, 63 of 63 (5 suites, `catalogues.test.ts` included: keys in both languages, same placeholders, used by code, no literal).
- First run: 3 of the new screen cases failed after a case that unmounted and cleared the client mid-test; split into two cases ("an error has no share key", "a week outside the pact has no share key"), each with a `...Once` rejection — pass. Minor test-structure fix.
- Negative controls proven: with `recapShare` temporarily returning `forfeits` and the message temporarily appending the forfeit text, and a share key temporarily rendered in the not-closed branch, 4 tests failed (view content, view negative control, screen forfeit negative control, screen open-week negative control); both files were restored from byte copies taken before the patch (the files were already modified, so `git checkout --` was not usable) and `grep` confirmed neither patch remained; re-run 63 of 63 pass.
- New screen cases: succeeded week shares exactly date, both members' counted of target, the reached line and XP (en); failed week contains `en.recap.ended`; forfeit text shown on screen but absent from the message; open (`locked`) week has no key and no call; error has no key; not-found has no key; Danish message starts `CoTraining, ugen fra <date>`; no `Image` and no snap testID with the key present; a rejected `Share.share` leaves the recap on screen.

### Phase 3: Docs

- `grep -c recapShare apps/mobile/AGENTS.md` — 2 (row and Conventions line).
- `grep -n "^## W12b decisions (slice wp6-mobile-recap" docs/DECISIONS.md` — one line, directly before `## David's decisions`.

### Phase 5: Project-wide validation

- `node scripts/check.mjs` with the slice staged, run 1 — **fail on the pytest leg only**: 41 failed, 68 errors, 2029 passed, all in `services/api/tests/db/` with `setting the password of role ct_owner failed (SQLSTATE XX000)` from the shared localhost Postgres (`cotraining-postgres-1`, 127.0.0.1:4711). This slice changes no Python, migration or database file; the error is concurrent role DDL from another slice's DB tests on the same server (sibling W12b slices run in parallel; "one DB-test run at a time"). Legs before it passed: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy. `check.mjs` stops at the first failing step, so the later legs were run directly:
  - `uv run --directory services/api python -m tools.scan` — pass (clean).
  - `npm run check -w @cotraining/contracts` — pass (client current, type-checks).
  - `npm run lint -w @cotraining/mobile` — pass (zero warnings).
  - `npm run typecheck -w @cotraining/mobile` — pass.
  - `npm test -w @cotraining/mobile` — pass, 92 suites, 1446 tests.
- `node scripts/check.mjs` with the slice staged (changes log included), run 2 — **fail on the pytest leg only**: 1 failed, 4 errors, 2130 passed; the same `ct_owner` password error, in other DB tests than run 1.
- `node scripts/check.mjs`, run 3, started after the server showed no `ct_test_*` database for 30 s — **fail on the pytest leg only**: 8 failed, 8 errors, 2120 passed, the same error; at its end `pg_stat_activity` showed another run's `ct_test_b9776d5d...` database active, so a sibling run started during it.
- `uv run --directory services/api pytest tests/db -q`, run 4, after 20 s of no `ct_test_*` database — fail, 3 failed and 6 errors, the same error, again in other tests.
- Reading: every failure in four runs is `setting the password of role ct_owner failed (SQLSTATE XX000)` (or a role error next to it) from `ALTER ROLE` in `alembic/versions/0001_domain_events.py` `_set_password_sql`; roles are cluster-wide, so two runs' fixtures on one Postgres race on the same role row. The failing set differs each run, and nothing this slice touches is Python or SQL. Every other leg of `check.mjs` passed in all three runs.
- `git diff --cached --name-only` — the eight source and doc files plus `.rpi-tracking/` files only.

### Manual verification (pending human)

- Danish and English share wording reads naturally — How to verify: David reads `recap.share`, `recap.shareMember`, `recap.shareMessage` in `apps/mobile/lib/i18n/da.ts` and `en.ts` — Status: **pending human verification**
- The native share sheet opens with the text on a device and VoiceOver reads the key as "Share recap, button" — How to verify: on the next TestFlight build, open last week's recap and press Share recap — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci --prefer-offline` succeeded offline; no junction; no manifest or lockfile change |
| Step 1.1 | `[x]` | `apps/mobile/features/recap/view.ts` |
| Step 1.2 | `[x]` | `apps/mobile/features/recap/view.test.ts` |
| Step 2.1 | `[x]` | `apps/mobile/lib/i18n/en.ts` |
| Step 2.2 | `[x]` | `apps/mobile/lib/i18n/da.ts` |
| Step 2.3 | `[x]` | `apps/mobile/features/recap/RecapScreen.tsx` |
| Step 2.4 | `[x]` | `apps/mobile/features/recap/RecapScreen.test.tsx`; case (e) split into two cases |
| Step 3.1 | `[x]` | `apps/mobile/AGENTS.md` rows 23 and 104; line 5 left (the sentence form did not take the addition) |
| Step 3.2 | `[x]` | `docs/DECISIONS.md` |
| Step 4.1 | `[x]` | this log |
| Step 5.1 | `[?]` | `node scripts/check.mjs` exits 1 on the pytest DB tests only, from shared-Postgres contention; see Blockers |
| Step 5.2 | `[x]` | the test split above; no lint or type fix needed |
| Step 5.3 | `[x]` | nothing beyond minor in the slice; the DB leg is recorded under Validation |
| Step 5.4 | `[x]` | staged list is the eight files plus `.rpi-tracking/` |

## Additional or Deviating Changes

- The baseline run of `features/recap` tests before editing was not taken separately: the first test run came after the source edits. The existing recap tests run unchanged (no existing case edited) and pass on the edited tree.
  - Reason: ordering slip while `npm ci` ran in the background; the characterisation suite was not modified, so it still pins the old behaviour.
  - Trace: plan §Testing.
- `RecapScreen.tsx` has a local `counted(line)` helper for the share's member line instead of the inline ternary in the plan; `Member` keeps its own copy unchanged.
  - Reason: the message reads better with one helper; same keys and values as the plan.
  - Trace: Step 2.3.
- Plan case 2.4(e) ("error and not-found states render no `recap-share`") is two test cases rather than one.
  - Reason: unmounting and clearing the client mid-test left later cases in the describe unable to render.
  - Trace: Step 2.4.

## Blockers

- **`node scripts/check.mjs` did not exit 0 in this stage.** Its pytest leg failed in four runs on `services/api/tests/db/` with the cluster-wide role error `setting the password of role ct_owner failed (SQLSTATE XX000)` while other CoTraining runs were using the same localhost Postgres (127.0.0.1:4711); a sibling's `ct_test_*` database was seen active during the runs. The slice changes no Python, migration or database file, and every other leg passed: secret scan, scripts test, infra verify, uv sync, ruff, mypy, plus the later legs run by hand (scan, contracts, mobile lint, typecheck, and 1446 of 1446 mobile tests). Options: (a) re-run `node scripts/check.mjs` in this worktree, slice staged, when no other CoTraining DB test runs (one DB-test run at a time), before review or landing; (b) accept the four runs' evidence as contention and land on a serialized re-run on `main` after the merge. Recommended: (a), in the review stage or by the main session before the seal.

## Release Summary

Eight files in `apps/mobile` and `docs` (four source and test files under `features/recap/`, two catalogues, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`) plus this slice's tracking files. No dependency, no native module, no schema, migration or service change; the app needs no new dev build: the share key works on the existing build through react-native `Share`. Follow-ups: `wp6-recap-image` (the PNG, needs a dependency David accepts and a new dev build) and the best snap (camera loop, D6). Two VERIFY (David) items in `docs/DECISIONS.md` W12b: whether the forfeit belongs in the share, and the Danish read.
