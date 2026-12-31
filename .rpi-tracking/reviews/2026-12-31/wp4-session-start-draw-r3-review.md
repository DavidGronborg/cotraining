<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-session-start-draw-r3 | agent: review:wp4-session-start-draw-r3 -->
# Review: wp4-session-start-draw integration round 3

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-session-start-draw-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-session-start-draw-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-session-start-draw-r3-research.md`
**Reviewed at commit:** 71619bb5fb671da35c34cd08c58e3f460a0e5015 with the slice staged, worktree C:/dev/af-wt/wp4-session-start-draw-r3, branch run/wp4-session-start-draw-r3
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

The round meets every requirement of the task. No conflict marker remains outside the tracking directory. Revision 0015 revises 0014 and is the only alembic head. `HEAD_REVISION` is 0015 and the role lock is kept. A Start writes one `session_started` event and one outbox row, and neither names a moment. Two documentation nits are confirmed, and neither blocks landing.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT2):** DECISIONS item 10 still says revision 0015 revises 0012 and names the old test `test_downgrade_to_0012_relabels_camera_and_drops_the_moments` — docs/DECISIONS.md:1087 — Confidence: 85/100
  - Why: check #3. Item 13 (docs/DECISIONS.md:1090) records the re-point and points back to item 10, but the test is now `test_downgrade_below_0015_relabels_camera_and_drops_the_moments` (services/api/tests/db/test_snap_moments_migration.py:165). The history in item 10 is correct for round 1. Only the test name has gone stale.
  - Recommended action: name the current test in item 10, or say in item 13 that it was renamed. This can go in the landing commit or a later docs pass.
- **F-m2 (RT3):** The Start's comment says there is no camera, so there is no consent to withhold, but a drawn Start now marks the session `camera` — services/api/cotraining/app/checkin/commands.py:403 — Confidence: 80/100
  - Why: check #3. The line is unchanged from base, but round 1's draw made it untrue for the drawn path. The camera consent acknowledgement is a named follow-up (DECISIONS item 11).
  - Recommended action: make the comment say that the drawn path also passes `consent=True` until the consent acknowledgement follow-up lands.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); the fidelity check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) picked and ran; security (score 0) dropped, reason no critical path. No BLOCK was raised, so none needed verifying.
Findings log: written

Lead verification. I fact-checked each second-opinion claim against the code. Second opinion B's REQUEST_CHANGES (RT13) is dismissed. The state it describes is W12a decision 6 (docs/DECISIONS.md, item 6): a re-proof draws nothing, keeps the first moments and is marked manual. `test_a_re_proof_draws_nothing_and_keeps_the_first_moments` (services/api/tests/app/test_snap_moment_draw.py:182) pins this, and the round-0 and round-1 reviews already recorded it (round-0 RT4, round-1 RT4). The moment job that would read those rows does not exist yet (D6). B's SUGGEST on the export (RT14) is also dismissed: decision 11 names `planned_minutes` and moments in the data export as the wp9 follow-up. The zero-context NOTE on two racing Starts (RT7) is dismissed. `_member_session` reads the session through `locked_session` under its week's row lock (services/api/cotraining/app/checkin/commands.py:296-299, `FOR UPDATE` in adapters/db/planning.py:82), so a second Start sees `live`, the state machine refuses it, and it draws nothing. All other claims hold at their cited lines. Some citations are a line or two off: the comment is at commands.py:403, the range check at :370 and the fake store at fakes.py:1298. Those rows cite the corrected lines.

Scope note: `team.files` lists 19 paths, the files this round changed. Round 1's other staged files (`adapters/db/planning.py`, `adapters/db/snap_moments.py`, `adapters/system_random.py`, `http/checkin.py`, and the route, store and random tests) are byte-identical to round 1's reviewed work, which had 0 Major. This round did not reopen them.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-session-start-draw-r3-changes.md:67 | check.mjs exit 0 is taken from the changes log; the lead re-ran the slice suites, alembic heads and ruff instead of the full chain
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1087 | Item 10 still names the old downgrade test and says 0015 revises 0012; item 13 records the re-point but the renamed test is not reflected there
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:403 | The comment says no camera so no consent to withhold, yet a drawn Start marks the session camera with consent True; name the consent follow-up here
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:411 | A re-proof relabels a drawn session manual and keeps its scheduled moments; the future moment job must check the session mode and status
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0015_snap_moments.py:67 | The planned_session_id foreign key has no ON DELETE rule; a later step that deletes a started session must remove its moments first
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:370 | planned_minutes is bounded by session_max_hours only, not by the day close, so a late Start can draw moments after its day ends
- RT7 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:367 | Racing drawn Starts; dismissed, the session is read under its week row lock, so the second Start is refused by the machine and draws nothing
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/fakes.py:1298 | The in-memory snap moment store does not check that the planned session exists, so a fakes test cannot catch an insert for an unknown session
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_snap_moments_migration.py:31 | The planned Step 2.2 negative control was skipped; BELOW follows the file and the timeline_items grant assertion pins the 0014 parent
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_snap_moment_draw.py:226 | The one event and one outbox row test has no recorded negative control; its exact list and count assertions would fail on a missing or second producer
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/commands.py:425 | Moments are inserted before the session row in the same transaction, so a later failure rolls both back
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/model.py:146 | snap_moments is mapped as code columns only with no user key; export coverage is the wp9 follow-up of decision 11
- RT13 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:410 | Re-proof keeps a drawn session's moments under mode manual; dismissed, W12a decision 6 records it and test_snap_moment_draw.py:182 pins it
- RT14 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:75 | planned_minutes missing from the check-in export; dismissed, W12a decision 11 names it with the moments as the wp9 export follow-up
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/model.py:146 | snap_moments is classified as code columns with no user key, consistent with no ct_erasure grant in 0015, as round 0 decided
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0015_snap_moments.py:95 | Upgrade grants match grants.py, and the downgrade revokes and drops cleanly with its written recovery path

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. These are recorded, not filed as findings. Anything below 50 is left out.

- A late-day drawn Start can draw moments after the day closes — services/api/cotraining/app/checkin/commands.py:370 — Confidence: 55/100 — Neither the diff nor the decisions say whether this is intended. It matters only once the moment job exists (RT6).

## Documented Deviations (not findings)

- `npm ci` at the worktree root — Rationale: there was no `node_modules`, and the contracts generator needs the locked install. The lockfile is unchanged (changes log, Additional or Deviating Changes).
- The Step 2.2 negative control was not run — Rationale: `BELOW` is computed from the revision file, and a scratch tree would need its own database. I accept this: the `timeline_items` INSERT assertion only holds on a 0014 parent, so the test already fails against the wrong parent (RT9).
- `QuietPolicy` was dropped from the `commands.py` imports — Rationale: unused after the merge, as the plan's open decision recommended.

## Outstanding (not findings)

- Manual: `services/api/AGENTS.md` line 5 keeps both slices' facts. Status: pending human verification (changes log, Manual verification).
- Manual: no `fire_at` in a log statement. The Step 3.2 grep hits are in `ports.py` docs, the `SecretInstant` construction and the store's INSERT bind. Status: pending human verification. My own read of `commands.py` found no log call.
- The VERIFY items of W12a decisions 2, 3 and 12 still wait for David.
- Landing on the client repository (union review, rebase, fast-forward) is David's A10 action.

## Validation Re-run (if performed)

- `git grep -n '^<<<<<<<\|^>>>>>>>' -- . ':!*.png' ':!.rpi-tracking'` — pass, no output
- `uv run alembic heads` (services/api) — pass, `0015 (head)` only
- `uv run ruff check .` — pass, all checks passed
- `uv run ruff format --check .` — pass, 326 files already formatted
- `uv run pytest tests/app/test_snap_moment_draw.py tests/app/test_checkin_analytics.py tests/app/test_checkin_commands.py tests/test_system_random.py` — pass, exit 0
- `uv run pytest tests/db/test_snap_moments_migration.py tests/db/test_grants.py tests/db/test_snap_moments_store.py` (localhost cotraining-postgres-1 with no `ct_test_*` database before the run) — pass, exit 0
- `node scripts/check.mjs` was not re-run. It takes about 12 minutes, and the changes log records exit 0 (18 steps, 2542 pytest passed, 2026-12-30T23:55:01Z) with the slice staged. The tree has changed since then only in DECISIONS item 13 and the tracking files.

## Follow-Up Work

### Deferred from scope (planned)

- The Scheduler port, the moment job, push at a moment, capture, the realtime channel and the camera consent acknowledgement — Source: plan Out of Scope, W12a decision 11.
- `planned_minutes` and moments in the data export (wp9) — Source: W12a decision 11.

### Discovered during review (new)

- When the moment job lands, it must skip the moments of a session that a re-proof relabelled manual, and moments that fall after the day closes — Reason: RT4 and RT6. Severity: NOTE.
- A retention or re-plan step that deletes started sessions must delete their `snap_moments` first, or add ON DELETE in an expand-only revision — Reason: RT5. Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. You can commit and merge the slice once the Outstanding items are cleared: the two manual checks, then the union review and David's A10 landing on the client repository.
