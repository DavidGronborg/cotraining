<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-export-chat-messages | agent: union-review:wp9-export-chat-messages -->
# Review: union review of wave W12n (wp9-export-chat-messages)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp9-export-chat-messages-plan.md` (in the slice worktree C:/dev/af-wt/wp9-export-chat-messages)
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp9-export-chat-messages-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-31/wp9-export-chat-messages-research.md` (slice worktree)
**Reviewed at commit:** slice base 71619bb5fb671da35c34cd08c58e3f460a0e5015 with the slice staged (tree 2dc0cc9), against cotraining main c34951f
**Review date:** 2026-12-31

## Overall Status

⚠️ Needs Rework

- Critical: 1
- Major: 0
- Minor: 1

The wave has one slice, so there is no second slice to collide with. The integration risk is main itself. Since the slice's base 71619bb, main has gained wp4-session-start-draw (dad4878, W12m union review c34951f). That change adds `snap_moments` to `PERSONAL_DATA_MAP` and `planned_minutes` to `planned_sessions`. The slice's own work is sound: the slice review was Complete, and I re-ran its eight coverage tests on the slice tree, where all of them pass. On the trial merge of the slice with main, though, seven of the eight fail. The slice cannot land until it is reworked onto main. Repo note: this is the cotraining repository. The rpi skills and `SKILLS.lock.json` were read in the platform repo. The `rpi-review` header 1.0.8 `1e94c1dec59a` and the `rpi-conventions` header 1.1.13 `67c025802547` match the lock.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- **F-C1 (RT1):** On main, the export coverage guard fails because `snap_moments` has no entry — `services/api/cotraining/adapters/db/export.py:152` — Confidence: 100/100
  - Why: this is an integration check. main dad4878 adds `"snap_moments": {"delivery": _N, "status": _N, "missed_reason": _N}` to `cotraining/app/erasure/model.py` (main, after line 143). The slice's `EXPORTED` (export.py:135) and `NOT_EXPORTED` (export.py:152) predate that table. `git merge-tree --write-tree` of the slice tree with main merges the code without a conflict. I then ran `pytest tests/test_export_coverage.py` on that merged tree (archived to the scratchpad, with the slice's venv and the merged package first on the path). It gave 7 failed, 1 passed. The guard reports `snap_moments: not exported and no reason`, and every negative control fails because each asserts an exact one-item list. The changes log's Release Summary foresaw this and handed the entry to the integrator. But an entry the integrator writes in `export.py` is an integration edit: the seal reads `integration-edit` on it, and the slice would have to be reviewed again anyway.
  - Recommended action: run a rework round in its own `-r2` worktree, rebased onto main c34951f. Add `snap_moments` to `NOT_EXPORTED` with its reason: revision 0015 gives `ct_api` INSERT only, so the export role cannot read it, and `fire_at` must stay unreadable by the API (main DECISIONS W12a item 8); the moments hold codes only and no user key. Mark the entry VERIFY David, as the slice does for the other excused tables. Resolve the `docs/DECISIONS.md` conflict by keeping both sections (RT3). Then re-run `node scripts/check.mjs` on the rebased tree.

### Major

None.

### Minor

- **F-m1 (RT2):** On main, the user's own `planned_minutes` is not exported, and the per-table guard cannot see it — `services/api/cotraining/adapters/db/export.py:67` — Confidence: 85/100
  - Why: main revision 0015 adds `planned_sessions.planned_minutes`, the length the owner's Start asks for. main DECISIONS W12a item 11 names "`planned_minutes` and moments in the data export (wp9)" as a follow-up. The planning read (export.py:67) lists its columns explicitly, so the new column stays out. `tests/test_export_coverage.py` works per table, so it stays green. The value is the user's own, and `ct_api` can already read it. This is outside the slice's task as written, but the slice is the wp9 export, and main assigns the item here.
  - Recommended action: in the same rework round, either add `planned_minutes` to the planning SELECT with a builder and db test, or record it in the W12n DECISIONS section as an open follow-up that answers W12a item 11.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: union review, one lead over the wave)
Fidelity: NOT_RUN (reason: union review; the slice review's fidelity check was aligned)
Second opinion A: NOT_RUN (reason: union review)
Second opinion B: NOT_RUN (reason: union review)
Lenses: none (union review reads the integration edges; the slice review ran the test lens, and security was dropped)
Findings log: written

- RT1 | BLOCK | confirmed | - | af-reviewer | lead | services/api/cotraining/adapters/db/export.py:152 | On main c34951f the export coverage guard fails: snap_moments, added to the personal-data map by dad4878, has no EXPORTED or NOT_EXPORTED entry; 7 of 8 coverage tests fail on the trial merge
- RT2 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/cotraining/adapters/db/export.py:67 | Main adds planned_sessions.planned_minutes and names it a wp9 export follow-up; the planning read omits it and the per-table guard cannot see a column
- RT3 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1074 | The W12n section conflicts with main's W12a wp4-session-start-draw section at the same anchor; keep both sides byte for byte; item 4 reads stale once the head is 0015

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. (Confidence < 50 is omitted.)

- The DECISIONS sections conflict, and item 4's wording ages (RT3) — `docs/DECISIONS.md:1074` — Confidence: 70/100 — both main and the slice insert a section directly before `## David's decisions`. That is the only textual conflict in the trial merge. Keeping both sections as written, main's first, keeps the slice's lines byte for byte, so the seal can read `rebased`. Item 4 says `HEAD_REVISION` stays 0014. That is true of this slice, but after the rebase the head is 0015, so the rework can say "adds no revision" instead.

## Documented Deviations (not findings)

- No deviations beyond those the slice review recorded (the README wrap, the README import in the builder test, no `STATUS.json`).

## Outstanding (not findings)

- David's VERIFY items in the slice's DECISIONS W12n items 2, 3 and 5 (the partner's messages and reactions stay out, received nudges are in, the reasons for excused tables), still pending human verification. The rework adds `snap_moments` to item 5's list.

## Validation Re-run (if performed)

- `git merge-tree --write-tree --merge-base 71619bb main <slice tree 2dc0cc9>` — one conflict, `docs/DECISIONS.md`; `services/api/AGENTS.md` auto-merges (main changed the Overview line, the slice the export bullet)
- `pytest -q tests/test_export_coverage.py` on the slice's own code (via the slice venv) — pass (8 passed)
- `pytest -q tests/test_export_coverage.py` on the trial-merged `services/api` (scratchpad copy, `cotraining` imported from it, confirmed by `snap_moments in PERSONAL_DATA_MAP` printing True) — fail (7 failed, 1 passed: `snap_moments: not exported and no reason`)
- `git -C <slice> diff 71619bb main -- services/api/alembic/versions/0015_snap_moments.py` — `ct_api` holds INSERT on `snap_moments` and `UPDATE (planned_minutes)` on `planned_sessions`; `ct_jobs` holds SELECT on `snap_moments`

## Follow-Up Work

### Deferred from scope (planned)

- The slice review's follow-ups stand: the user's own reports and blocks in the export, `wp9-report-chat-message`, chat retention after a pact ends, snaps and media.

### Discovered during review (new)

- A column-level export guard, comparing the user-owned columns of each exported table with the SELECT lists — Reason: RT2 shows that a new column of an exported table bypasses the per-table guard. Severity: SUGGEST.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp9-export-chat-messages` (it reads this review log as its work list).
