<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r4 | agent: union-review:wp2-event-store-roles-r4 -->
# Review: union review of wave wp2-event-store-roles-r4 (CoTraining W2, round 4)

**Related plan:** C:/dev/af-wt/wp2-event-store-roles-r4/.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-r4-plan.md
**Changes log:** C:/dev/af-wt/wp2-event-store-roles-r4/.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r4-changes.md
**Research:** C:/dev/af-wt/wp2-event-store-roles-r4/.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r4-research.md
**Reviewed at commit:** slice wp2-event-store-roles-r4 HEAD 7ebde7053db083d8bff9c9ca6b710964238501bf with its round-4 tracking artefacts staged on top; repository C:/dev/cotraining, main 098d3cae89ae4d65839e32ccb6818cfe336f6855
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The union holds one slice, wp2-event-store-roles-r4. Its merge-base with main is main's tip (098d3ca), which already carries dom-state-machines round 3 (93d895a), so the slice tree is the union tree and needs no rebase. The diff from main (30 files, excluding the tracking directory) adds the persistence package, revision 0001, the run_command helper, the database tests and their pins, and edits four files main also holds: docs/DECISIONS.md, services/api/AGENTS.md, scripts/check.mjs and scripts/secret-scan.mjs. Nothing under services/api/cotraining/domain/ differs from main. The full check passes on the union tree. Two observations stay below the report threshold.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Integration checks against what main changed since the slice began (dom-time-rules, dom-moment-draw, wp8-tokens-contrast, dom-state-machines):

1. docs/DECISIONS.md: the slice's section (wp2-event-store-roles, items 1 to 16) sits after dom-state-machines (items 1 to 16), before David's decisions, with no conflict marker. The round-3 union note about both slices inserting at one spot is resolved: the two sections are whole and in landing order.
2. services/api/AGENTS.md: the slice changes only the Stack row, the adapters boundary line, the commands block and two conventions; the overview at line 5 (the line the dom-moment-draw merge touched) is main's text unchanged.
3. services/api/pyproject.toml and uv.lock: only this slice changes them; the tzdata pin (decision 14) serves dom-time-rules, which adds none of its own.
4. scripts/check.mjs: only this slice changes it; the state-machine tests run inside the same pytest step, with asyncio_mode auto, and pass (845 tests in the slice's own run).
5. The domain package is untouched; cotraining.app imports nothing from cotraining.domain, so the event store and the state machines meet only in later slices.

## Review team

Posture: union
Findings log: written

The union reviewer worked alone, in its own context, over the one slice in STAGE-INPUT slices. The slice's own review (wp2-event-store-roles-r4-review.md, Complete, no findings) was read as input and not repeated here.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/app/events.py:78 | run_command repeats the aware-datetime test that main now keeps in one guard, zone_time.require_aware, so the two refusal messages can drift apart
- RT2 | NOTE | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:5 | The package overview still names only moment_draw among the domain modules; the state machines from main and the db adapter from this slice are absent there

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- Second aware-datetime check (RT1) — services/api/cotraining/app/events.py:78 — Confidence: 55/100 — main's dom-state-machines decision 15 folded the machines onto zone_time.require_aware (zone_time.py:28) as the one guard. run_command's own check is behaviourally the same and lives in cotraining.app, not the domain, so the one-guard decision does not strictly reach it; a follow-up slice may fold it.
- Overview omits the machines and the adapter (RT2) — services/api/AGENTS.md:5 — Confidence: 60/100 — carried from the round-3 union review. The boundaries at lines 21 to 28 cover both, so nothing an agent must obey is missing.

## Documented Deviations (not findings)

- None at union level. The slice's deviations (check.mjs --full, the secret-scan allowlist entry) are recorded in docs/DECISIONS.md items 10, 15 and 16 and accepted by the slice reviews.

## Outstanding (not findings)

- The slice's round-4 tracking artefacts are staged and uncommitted in C:/dev/af-wt/wp2-event-store-roles-r4; the main session commits them with the seals before landing.
- The two manual criteria of the changes log (DECISIONS.md W2 order, services/api/AGENTS.md reading) stay pending human verification; this reviewer's reading agrees with the slice review's.
- Landing into C:/dev/cotraining main is an A10 action David accepts first.

## Validation Re-run (if performed)

Run in C:/dev/af-wt/wp2-event-store-roles-r4 (the union tree), with the command from the cotraining CLAUDE.md, against localhost only:

- `node scripts/check.mjs --full` — pass, `check: all 16 steps ok (--full)`: secret scan, scripts tests, infra verify, ruff, ruff format, mypy, pytest with the database tests required against the compose postgres, the scan, contracts, mobile lint, typecheck and test, then the compose smoke and down -v. The compose project was not running before the run.

## Follow-Up Work

### Deferred from scope (planned)

- Drop the placeholder allowlist entry in scripts/secret-scan.mjs once the tracking lines that quote it are reworded (DECISIONS.md wp2-event-store-roles item 16).
- Per-worktree compose projects and ports for check.mjs --full (item 10).

### Discovered during review (new)

- Fold run_command's aware-datetime check onto zone_time.require_aware, and name the state machines and the db adapter in the services/api/AGENTS.md overview — Reason: RT1 and RT2, Severity: NOTE

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
