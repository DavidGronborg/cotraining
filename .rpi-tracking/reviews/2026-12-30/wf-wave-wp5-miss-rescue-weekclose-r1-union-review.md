<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-miss-rescue-weekclose-r1 | agent: union-review:wp5-miss-rescue-weekclose-r1 -->
# Review: union review of wave wf-wave-wp5-miss-rescue-weekclose-r1 (one slice, wp5-miss-rescue-weekclose-r1)

**Slices:** wp5-miss-rescue-weekclose-r1, worktree C:/dev/af-wt/wp5-miss-rescue-weekclose-r1, branch run/wp5-miss-rescue-weekclose-r1
**Slice review:** .rpi-tracking/reviews/2026-12-30/wp5-miss-rescue-weekclose-r1-review.md in the slice worktree (Complete, 0 critical, 0 major, 0 minor)
**Changes log:** .rpi-tracking/changes/2026-12-30/wp5-miss-rescue-weekclose-r1-changes.md in the slice worktree, over the staged round 0 log wp5-miss-rescue-weekclose-changes.md
**Research commit:** a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7, which is also the slice's HEAD and merge-base with main
**Reviewed at commit:** a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7 plus the slice's index (worktree equals index for every tracked file); cotraining main is now 2c1e9ba
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

This union holds one slice, so there is no slice-on-slice overlap. The integration edges reviewed are the slice against main as it is now (2c1e9ba, two commits past the slice's base a961e6a) and against the CoTraining branches still in flight that touch the same backend files. Repo rules: `C:/dev/cotraining` is the registered external repository; its `CLAUDE.md` and `services/api/AGENTS.md` apply, and the rpi skills were read in the platform repository. The slice was diffed with `git -C C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 diff --cached a961e6a`. The integration worktree `C:/dev/af-wt/w12d-union` holds none of the slice's changes.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Integration checks:

1. Main since the base. `git log a961e6a..main` holds b02773d (wp8-verify-screen-static), 7184134 (its W12c union log) and 2c1e9ba (wp4-spike-s2 results). They change `apps/mobile/**`, `docs/spikes/**`, `.rpi-tracking/**` and `docs/DECISIONS.md`. Apart from tracking files, the only path the slice shares with them is `docs/DECISIONS.md` (RT1). Main changed no file under `services/`, so the slice's code, migration and tests meet main unchanged.
2. W12b's Analytics port (already in the base a961e6a). `PactService.__init__` (`services/api/cotraining/app/pact/commands.py:155`) takes no analytics recorder, and `composition.build_pact_tick` builds none. This matches DECISIONS W12a decision 8: the closed catalogue has no completion event. The check-in tick's analytics is untouched (`grep` on `app/checkin/tick.py` and `jobs/tick.py` finds no recorder).
3. The migration chain. The slice's `0012_pact_completion_grants.py` sits on 0010, and `tests/db/support.py:41` sets `HEAD_REVISION` to 0012. The in-flight sibling branches `wp7-triggers-nudges` (0013), `wp4b-pair-chat-api` (0014) and `wp4-session-start-draw` (0015) each sit on 0010 and each edits `tests/db/support.py:41`. Each says its landing re-points `down_revision`. That is their landing step, not a defect here (RT2).
4. Shared code files with in-flight siblings. `adapters/db/grants.py`, `composition.py`, `jobs/tick.py` and `tests/test_tick.py` are also edited by `wp7-triggers-nudges`, and `grants.py` and `composition.py` by `wp4b-pair-chat-api` and `wp4-session-start-draw`. Those branches are not in this union and are not on main. Each will rebase over this slice when it lands, and its own review covers that.

## Review team

Posture: union
Lenses: none run as members; the union lead covered integration with main and with the in-flight sibling branches
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:944 | Main 2c1e9ba and the slice each insert a new section after the recap decisions; rebasing gives a docs conflict, resolved by keeping both sections as they are
- RT2 | NOTE | confirmed | - | af-reviewer | lead | services/api/alembic/versions/0012_pact_completion_grants.py:29 | Sibling branches add 0013, 0014 and 0015 on 0010; after 0012 lands each must re-point its down_revision and HEAD_REVISION at its own landing
- RT3 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/app/pact/commands.py:155 | PactService takes no analytics recorder, matching decision 8; the W12b Analytics port is not bypassed

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The wave's `declared` list names `docs/decisions.md` in lower case and lists only round 1's files, while the slice's index also carries round 0's files (`services/api/AGENTS.md`, `adapters/db/grants.py`, `app/checkin/tick.py`, `app/pact/model.py`, `composition.py`, `jobs/tick.py` and five more test files) — STAGE-INPUT slices[0].declared — Confidence: 55/100 — round 0's files were reviewed in round 0's own Complete review, and the case difference is harmless on Windows; it matters only if a later case-sensitive check compares the list.

## Documented Deviations (not findings)

- None at union level. The slice's three wording deviations are recorded in its own review.

## Outstanding (not findings)

- When the slice is rebased onto main 2c1e9ba, resolve `docs/DECISIONS.md` by keeping both new sections (RT1). Docs are left out of the seal's fingerprint, so the seal is not affected.
- The hosted apply of revision 0012 is David's A10 migration step. Nothing in this slice applies it.
- On the client repository the merge itself is an A10 action David accepts.
- DECISIONS W12a decision 8 is a manual criterion still waiting for David's read (from the slice review).

## Validation Re-run (if performed)

- `uv run pytest tests/app/test_checkin_tick.py tests/app/test_rescue_tick.py tests/app/test_pact_commands.py tests/test_tick.py -q` (services/api, slice worktree) — pass, 107 tests
- `uv run ruff check .` (services/api, slice worktree) — pass, "All checks passed!"
- `git status --short` after the run — unchanged: only the staged slice and its untracked round 1 tracking files
- `git diff --name-only a961e6a main` (C:/dev/cotraining) — no path under `services/`; the one shared path is `docs/DECISIONS.md`
- The full `node scripts/check.mjs` was not re-run: main moved only in `apps/mobile` and docs, and the slice's changes log records exit 0 on a961e6a

## Follow-Up Work

### Deferred from scope (planned)

- `analytics-tick-transitions`, `wp5-pause-freeze`, a terminal path for a week whose lock is refused, and RT1 of the W12a union review (owned by `wp7-triggers-nudges`) — Source: the slice's DECISIONS W12a decisions 3, 5, 7 and 8

### Discovered during review (new)

- At their landings, `wp7-triggers-nudges`, `wp4b-pair-chat-api` and `wp4-session-start-draw` re-point their revisions onto the head (0012 first) and resolve `tests/db/support.py:41` — Reason: all three sit on 0010 beside this slice's 0012, Severity: note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
