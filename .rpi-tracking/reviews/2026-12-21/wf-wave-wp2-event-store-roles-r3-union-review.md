<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: union-review:wp2-event-store-roles-r3 -->
# Review: union review of wave wp2-event-store-roles-r3 (CoTraining W2, round 3)

**Related plan:** C:/dev/af-wt/dom-state-machines-r3/.rpi-tracking/plans/2026-12-21/dom-state-machines-r3-plan.md
**Changes log:** C:/dev/af-wt/dom-state-machines-r3/.rpi-tracking/changes/2026-12-21/dom-state-machines-r3-changes.md
**Research:** C:/dev/af-wt/dom-state-machines-r3/.rpi-tracking/research/2026-12-21/dom-state-machines-r3-research.md
**Reviewed at commit:** slice dom-state-machines-r3 HEAD 3e5b96e41148fa3df530999991fecadf2b5bc4cf with its round-3 changes staged on top, uncommitted; repository C:/dev/cotraining, main 41e2cba92a7e05f0db13f633c50e90f05dd13531
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The union holds one slice, dom-state-machines-r3. Its merge-base with main is main's tip (41e2cba), so the slice's tree is the union tree and no rebase is needed. The diff from main touches only the five machine modules, the shared core, their tests and one new section of docs/DECISIONS.md; it changes no file another landed slice owns. It builds on main's dom-time-rules (`zone_time.require_aware`, re-exported by `state_machine.py:21`) and no longer imports the deleted `snap_window.py`. The integration checks below pass on the union tree. Two observations go below the report threshold.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Findings log: written

The union reviewer worked alone, in its own context, over the one slice in STAGE-INPUT `slices`. The slice's own review (dom-state-machines-r3-review.md, Complete, four minors for later slices) was read as input and not repeated here. Integration check: what the slice changes in common with main and with the other round-3 slice of the wave (wp2-event-store-roles-r3, which is not in this union's slice list). The only file both round-3 slices change is docs/DECISIONS.md.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:136 | Both round-3 slices insert a new W2 decisions section at the same place in DECISIONS.md, so the second to land conflicts there; keep both sections whole, in landing order
- RT2 | NOTE | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:5 | The package overview names moment_draw among the domain modules but not the five state machines or the shared core this slice adds

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- DECISIONS.md landing conflict (RT1) — docs/DECISIONS.md:136 — Confidence: 70/100 — wp2-event-store-roles-r3 (C:/dev/af-wt/wp2-event-store-roles-r3) also adds its section directly after W1b item 8, before David's decisions. The conflict is textual only: the two sections are disjoint and number their items independently. Docs are outside the seal's fingerprint, so resolving it by keeping both blocks does not invalidate either seal. Not a defect of this union, which holds only dom-state-machines-r3.
- Package overview omits the machines (RT2) — services/api/AGENTS.md:5 — Confidence: 60/100 — the rules at line 21 cover the machines (pure, no I/O), and DECISIONS items 1 to 16 document them, so nothing an agent must obey is missing. The event-store slice also edits line 5's paragraph; whichever lands second can name the machines when it resolves that line.

## Documented Deviations (not findings)

- None at union level. The slice's own deviations are recorded in its changes log and accepted by its review.

## Outstanding (not findings)

- The slice's round-3 changes are staged and uncommitted in C:/dev/af-wt/dom-state-machines-r3; the main session commits them with the seals before landing.
- Landing into C:/dev/cotraining main is an A10 action on a client-shaped repository with no remote; it is David's to accept.
- The four minors of the slice review (F-m1 to F-m4) are carried to the store, scheduler and persistence slices, as that review says.

## Validation Re-run (if performed)

Run in C:/dev/af-wt/dom-state-machines-r3 (the union tree), with the commands from the cotraining CLAUDE.md:

- `uv run --directory services/api pytest -q tests/domain` — pass
- `uv run --directory services/api pytest -q` — pass (database tests skip without Postgres, as documented)
- `uv run --directory services/api ruff check` — pass
- `uv run --directory services/api ruff format --check` — pass (49 files)
- `uv run --directory services/api mypy` — pass (48 source files, strict)
- `uv run --directory services/api python -m tools.scan` — pass (clock and random guard, literal scan)
- `node scripts/secret-scan.mjs` — pass (229 files, 0 findings)

The full `node scripts/check.mjs` was not re-run here (it needs the Bicep CLI and the mobile toolchain, which this slice does not touch); the slice review records its exit 0.

## Follow-Up Work

### Deferred from scope (planned)

- The slice review's F-m1 to F-m4 — Source: dom-state-machines-r3-review.md

### Discovered during review (new)

- Name the five machines and the shared core in the services/api/AGENTS.md overview — Reason: RT2, Severity: NOTE

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
