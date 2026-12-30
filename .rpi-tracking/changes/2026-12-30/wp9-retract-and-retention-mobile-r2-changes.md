<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r2 | agent: implement:wp9-retract-and-retention-mobile-r2 -->
# Changes: wp9-retract-and-retention-mobile round 2 (confirm round 1 on main ea24027)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp9-retract-and-retention-mobile-r2-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended; nobody asked for pause-per-phase)

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp9-retract-and-retention-mobile-r2`, branch `run/wp9-retract-and-retention-mobile-r2`, HEAD ea24027 (unchanged; no commit). Commands from the worktree's `CLAUDE.md`. No Agent tool: every step ran in this agent's own context.

## Summary

Round 2 confirmed round 1's staged slice (Settings: Download my data and Delete my account) on main ea24027 and changed no code. Main's two commits since b9c0a5e reach no file under `apps/mobile`, `packages`, `me.py`, `settings.py` or `docs/STORE-METADATA.md`. The erasure and export routes in `services/api/cotraining/http/me.py:219-302` on main still match what `apps/mobile/lib/api/account.ts` assumes: `DELETE /v1/me` gives 202 `ErasureResponse { erasure_request_id }`; `POST /v1/me/export` gives 202 `ExportResponse { export_id, status: ready|expired, created_at, expires_at, size_bytes }` (`me.py:128-133`); `GET /v1/me/exports/{id}` returns the same shape; `GET .../file` returns `application/zip`; the refusals are 404 and 503 (`_unavailable`). `settings.py:171,173` still read 30 days and 24 hours. One line was added: item 12 of the slice's W11 section in `docs/DECISIONS.md`. It is staged with the slice. The full `node scripts/check.mjs` exits 0.

**Rework 1 (2026-12-30, review `.rpi-tracking/reviews/2026-12-30/wp9-retract-and-retention-mobile-r2-review.md`).** The review covered round 1's code too and found one major defect (RT1/F-M1): "Keep my account" stayed pressable while the deletion request was in flight, and its `erase.reset()` detached the mutation, so a 202 arriving afterwards never signed out. Keep is now `disabled={erase.isPending}`. A new test holds the DELETE pending and shows Keep disabled. Pressing it leaves the panel open, and resolving the 202 signs out once. Without the fix the test fails. `docs/DECISIONS.md` W11 item 12 is rewritten (RT1, RT2), and item 7 now carries its VERIFY (David) marker (RT3). Mobile lint, typecheck and the full mobile test run pass (97 suites, 1486 tests). `node scripts/check.mjs` ran twice after the fix and failed both times in the same place: pytest's `tests/db` cases, on the shared local Postgres (`setting the password of role ct_owner failed`, SQLSTATE XX000), while other CoTraining pytest processes used it. See Blockers.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-30/wp9-retract-and-retention-mobile-r2-changes.md`: this log

### Modified

- `docs/DECISIONS.md`: item 12 added at line 914, the last item of `## W11 decisions (slice wp9-retract-and-retention-mobile, 2026-12-29)` (heading at :899), directly before `## David's decisions` (:916). One added line, nothing removed (`git diff --numstat` showed `1 0`). Staged with `git add`. Rework 1: item 12 rewritten (RT1, RT2) and item 7 given its VERIFY (David) marker (RT3).
- `apps/mobile/features/account/DeleteAccountPanel.tsx` (rework 1, RT1): "Keep my account" takes `disabled={erase.isPending}`; header comment says why.
- `apps/mobile/features/account/DeleteAccountPanel.test.tsx` (rework 1, RT1): new case "Keep is off while the request runs, so the 202 still signs out" holds the DELETE pending, shows Keep disabled, presses it (the panel stays), resolves the 202 and expects one sign-out.

### Removed

- None.

## Validation

### Phase 1: Install and confirm the tree

- `npm ci`: pass (completed; the only notice was npm audit's)
- `git status --short package-lock.json`: printed nothing, so the lockfile is unchanged
- `git diff --cached --name-only | wc -l`: 23 (round 1's paths); none under `services/`, `scripts/spikes/`, `infra/` or `packages/`
- `git diff b9c0a5e HEAD --stat -- apps/mobile packages services/api/cotraining/http/me.py services/api/cotraining/settings.py docs/STORE-METADATA.md`: printed nothing
- Read-only API check: I compared `me.py:125-145,219-302` and `settings.py:171,173` with `apps/mobile/lib/api/account.ts`. They match and show no defect.

### Phase 2: Record round 2

- `grep -n "^## W11 decisions\|^12\. \*\*Round 2\|^## David's decisions" docs/DECISIONS.md`: 899 / 914 / 916, exactly one item-12 line, inside the section
- `git diff --numstat -- docs/DECISIONS.md` (before staging): `1 0`
- After `git add docs/DECISIONS.md`: `git diff --name-only -- docs/DECISIONS.md` printed nothing; `git log -1 --format=%H` printed ea24027a1d2db131fb7b5aa926c95891bb849308

### Phase 3: Project-wide validation

- `node scripts/check.mjs` (with the slice staged, item 12 included): **pass, exit 0**, `check: all 18 steps ok (--fast)`. Steps: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (471.7 s), scan, contracts ("committed client is current and type-checks"), mobile lint, mobile typecheck, mobile test (Test Suites 97 passed of 97; Tests 1485 passed of 1485, the same counts as round 1 on b9c0a5e), web lint, web typecheck, web test, web build.
- `git status --short -- services scripts/spikes infra packages package-lock.json`: printed nothing

### Manual verification (pending human)

- Round 1's open decisions (W11 items 2, 3, 5, 6, 7, 10) still read as David wants. How to verify: David reads `docs/DECISIONS.md` W11 at the gate. Status: **pending human verification**
- Device check of the confirmation and the ready line (VoiceOver, TalkBack, largest text, da and en). How to verify: David on a TestFlight build (W11 item 11). Status: **pending human verification**

### Rework 1: Validation

- Negative control: with the new test in place and before the fix, `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel` failed with 1 failed and 9 passed (`accessibilityState` received `disabled: false`). After the fix: 10 of 10 passed.
- The first version of the new case printed an act() warning, from the mutation's notify after the test ended. Proof: the other 9 cases ran alone (`-t "^(?!.*Keep is off)"`) with no warning. I fixed it by waiting for the panel to unmount. After that the file ran with no warning.
- `npm run lint -w @cotraining/mobile` (eslint, `--max-warnings 0`): pass
- `npm run typecheck -w @cotraining/mobile`: pass
- `npm test -w @cotraining/mobile`: pass, 97 suites and 1486 tests (round 2's 1485, plus the new case)
- `node scripts/check.mjs` (slice staged, fix included), run 1: **fail, exit 1**. Steps 1 to 8 ok; pytest reported 20 failed, 2039 passed and 80 errors. Every failure is under `tests/db`, and the error is `setting the password of role ct_owner failed (SQLSTATE XX000)`.
- `node scripts/check.mjs`, run 2: **fail, exit 1**. Same steps ok; pytest reported 23 failed, 2041 passed and 73 errors. All 96 failures are under `tests/db`. Errors: the same role-password error (91), and `role "ct_owner" cannot be dropped because some objects depend on it` (2). At both runs `tasklist` showed other `pytest.exe` processes on the machine.
- The steps check.mjs never reached after pytest, run by hand: `uv run --frozen python -m tools.scan` (services/api) exit 0; `node packages/contracts/scripts/check-stale.mjs` exit 0. I re-ran the mobile steps as above. I did not re-run the web steps: the slice stages no path under `apps/web` or `packages` (`git diff --cached --name-only -- apps/web packages` printed nothing), and round 2's exit-0 run covered them.
- `git diff --cached --name-only -- services | wc -l`: 0. The slice changes no Python and no migration.

## Rework 1

| Finding or defect | Files changed | Note |
|---|---|---|
| RT1 (F-M1, major) | `apps/mobile/features/account/DeleteAccountPanel.tsx`, `apps/mobile/features/account/DeleteAccountPanel.test.tsx`, `docs/DECISIONS.md` | Keep is disabled while `erase.isPending`. New test with a held DELETE, red without the fix. Item 12 no longer says that no defect was found |
| RT2 (F-m1, minor) | `docs/DECISIONS.md` | Item 12 now states the check results: exit 0 before the fix, and after it every step passed except the DB tests, which failed on the shared Postgres |
| RT3 (F-m2, minor) | `docs/DECISIONS.md` | Item 7's heading now carries **VERIFY (David).** |
| RT4 to RT9 (NOTE) | none | Notes, not on the work list. RT8: the tracking files stay untracked, for the main session to stage. RT9: expiry is re-evaluated only on render, left as it is (below threshold, 24 h TTL) |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci` ran; lockfile unchanged; 23 staged paths, none forbidden |
| Step 1.2 | `[x]` | diff b9c0a5e..HEAD over the slice's reach is empty |
| Step 2.1 | `[x]` | not needed: no defect or integration defect found in Phase 1 or Phase 3 |
| Step 2.2 | `[x]` | `docs/DECISIONS.md:914`, item 12, the plan's text verbatim |
| Step 2.3 | `[x]` | `docs/DECISIONS.md` staged; HEAD still ea24027 |
| Step 3.1 | `[x]` | `node scripts/check.mjs` exit 0, all 18 steps ok |
| Step 3.2 | `[x]` | nothing to fix |
| Step 3.3 | `[x]` | not needed: nothing beyond minor |
| Rework 1: RT1 (added) | `[x]` | DeleteAccountPanel.tsx and its test; see Rework 1 |
| Rework 1: RT2, RT3 (added) | `[x]` | `docs/DECISIONS.md` items 12 and 7 |
| Rework 1: check.mjs (added) | `[?]` | pytest tests/db failed both runs on the shared local Postgres; see Blockers |

## Additional or Deviating Changes

- None. One note: this round's new tracking files (research, plan and this log under `.rpi-tracking/*/2026-12-30/`) are untracked, not staged. The plan only asked for `docs/DECISIONS.md` to be staged, and the main session stages tracking files when it commits.

## Blockers

- In this round, `node scripts/check.mjs` did not exit 0. Both runs failed only in pytest's `tests/db`, on the shared local Postgres at 127.0.0.1:4711, with a role-setup error (`setting the password of role ct_owner failed`), while other CoTraining pytest processes ran against the same database. The review's own re-run hit the same error. The slice changes no Python, migration or service file, and every other step passed. Options: (a) the main session re-runs `node scripts/check.mjs` in this worktree once no other DB-test run is active (one DB-test run at a time), before landing; (b) treat round 2's exit-0 run as covering the Python side, and the mobile run of this round as covering the fix. Recommended: (a).

## Release Summary

Rework 1: 3 files changed and staged (`DeleteAccountPanel.tsx` with one prop and a comment, `DeleteAccountPanel.test.tsx` with one case, and `docs/DECISIONS.md` items 7 and 12). No dependency, contract, schema or settings change. Before landing, re-run `node scripts/check.mjs` once the shared Postgres is free (Blockers). Round 2's text follows.

This round changed 1 source file (`docs/DECISIONS.md`, one line) and added 1 tracking file (this log). No code, contract, schema, settings or dependency changed. The slice is still uncommitted and staged on ea24027. The main session commits it with the review seals after the review. This is a client repository, so the merge to main is David's (A10). There are no deploy notes: nothing was deployed, and no az, gh, eas or git remote call was made.
