<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: union-review:dom-week-close-streak-verdict -->
# Review: W3 union review (dom-week-close-streak-verdict, dom-game-projections, wp0-web-static)

**Related plan:** each slice's own, under its worktree: .rpi-tracking/plans/2026-12-21/ named by slug
**Changes log:** each slice's own, under its worktree: .rpi-tracking/changes/2026-12-21/ named by slug
**Research:** each slice's own, under its worktree: .rpi-tracking/research/2026-12-21/ named by slug (all three record commit 4440ada24763377be1ebf872aafde8188deaa174)
**Reviewed at commit:** 4440ada24763377be1ebf872aafde8188deaa174 in all three slice worktrees (each slice staged and uncommitted on top of it); integration worktree C:/dev/af-wt/w3-union at the same commit
**Review date:** 2026-12-21 (run date; the wall clock read 2026-12-22)

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

All three slice reviews read Complete. This union review looked for what two slices change in common, and built the union tree to check it: the three staged diffs (tracking directories left out) applied cleanly, in any order, to an export of 4440ada in a scratch directory outside every worktree, except `docs/DECISIONS.md`, which all three slices change at the same insertion point. On the union tree the Python verification passes: literal scan and clock guard clean, ruff check and format clean, mypy strict clean on 82 files, pytest 986 passed and 59 skipped (the database tests, no local Postgres), and the secret scan reads 348 files with 0 findings. No integration defect was found. Two notes for the landing are recorded below.

Unattended run: no person was present. The repository is the external cotraining repo; its CLAUDE.md supplied the commands (`uv run --directory services/api ...`, `node scripts/secret-scan.mjs`). The rpi skills and SKILLS.lock.json were read in the platform: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.11 e98bc35f780e both match the lock. No Agent tool is available to this role, so the checks ran in this context.

## Findings

Reported findings carry confidence 80 or above. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Lenses: none; one union reader (af-reviewer) over the three slices' staged diffs from 4440ada
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/domain/badges.py:107 | Two streak counters: the badge run resets on a week gap, the streak fold in streak.py counts outcomes with no dates, so the two can disagree if a pact week ever has no close fact
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:178 | All three slices insert their W3 block at the same line before the David decisions heading; the second and third land need a keep-both resolution and may hit a seal re-alignment

## Shared surface between the slices

| Path | Slices | Union result |
|---|---|---|
| `docs/DECISIONS.md` | all three | Same insertion point (after W2 decision 16, before `## David's decisions`). Each adds a self-contained `## W3 decisions (slice ...)` block with its own numbering; keeping all three blocks in land order reads correctly. RT2. |
| `services/api/cotraining/domain/` | week-close (week_close, streak, verdict), game-projections (game_facts, xp, reliability, badges) | New modules only, no name collision, no landed module edited by either. |
| `services/api/tests/domain/` | both Python slices | New test files only, distinct names; no conftest change. |
| `services/api/cotraining/settings.py`, `tests/test_settings.py` | game-projections only | Week-close adds no key (its decision 9), so the 54-key count holds in the union; game-projections decision 15 anticipated a hand resolution that turns out to be unneeded. |
| Literal scan (AC-X1) | both Python slices | Game-projections adds 30, 100 and 1.5 as new settings defaults, which the scan then forbids in every domain module. The union scan over week-close's modules is clean. |
| `services/api/pyproject.toml`, `uv.lock` | week-close only (hypothesis dev dependency) | Game-projections' tests do not import hypothesis; the union lock syncs offline. |
| `package.json`, `package-lock.json`, `scripts/check.mjs`, `apps/web/**` | wp0-web-static only | No other slice touches the Node side; check.mjs keeps its Python steps unchanged. |

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- Two streak counters can disagree — services/api/cotraining/domain/badges.py:107 and services/api/cotraining/domain/streak.py:46 — Confidence: 60/100 — game-projections decision 12 counts closed weeks itself and resets on a gap, while `fold_streak` takes undated outcomes. They agree whenever every pact week gets a close fact, which the close job should guarantee; whether a gap can happen is not settled by these slices. Documented as a later switch once both land.
- DECISIONS.md landing alignment — docs/DECISIONS.md:178 — Confidence: 60/100 — three insertions at one point. A keep-both resolution is a rebase the seal accepts when the slice's lines arrive byte for byte, but the blank line between blocks can re-align in the diff after rebase (the case recorded in the platform's seal notes), and then `merge-slice.mjs` reads integration-edit and a no-code re-review round is needed.

## Documented Deviations (not findings)

- game-projections decision 12: the 10-week streak badge counts weeks itself rather than importing the sibling's unlanded streak module — Rationale: the sibling was not landed when the slice ran; a later slice can switch once both land.
- game-projections decision 15: the settings key count "resolved by hand at union" — no resolution needed, since week-close adds no key.
- wp0-web-static decision 10: root CLAUDE.md and AGENTS.md still describe `apps/web` as empty — Rationale: outside the slice's file ownership; the main session updates them when it lands the slice.

## Outstanding (not findings)

- Root `CLAUDE.md` and `AGENTS.md` of cotraining: add the web commands and drop the "apps/web empty" text when wp0-web-static lands (docs ship with the code).
- The web steps (`web lint`, `web typecheck`, `web test`, `web build`) were not re-run here: no other slice touches the Node side, so the union tree's web side equals wp0-web-static's own tree, which its slice review verified.
- The database tests skip without the compose Postgres; `node scripts/check.mjs --full` on main after each land runs them.

## Validation Re-run (if performed)

On a union tree in a scratch directory: an export of 4440ada with the three staged diffs applied (`docs/DECISIONS.md` and the tracking directories left out), Python env in the scratch directory.

- `uv sync --offline` (services/api) — pass
- `uv run python -m tools.scan` — pass (clean)
- `uv run ruff check` — pass; `uv run ruff format --check` — pass (85 files)
- `uv run mypy` — pass (82 source files)
- `uv run pytest` — pass (986 passed, 59 skipped: database tests, no Postgres)
- `node scripts/secret-scan.mjs` — pass (348 files, 0 findings)

## Follow-Up Work

### Deferred from scope (planned)

- Switch the 10-week streak badge to the streak module, or give the streak fold a gap rule, once both slices land — Source: game-projections decision 12

### Discovered during review (new)

- Land order for DECISIONS.md: land the slices one at a time, resolve each DECISIONS.md conflict by keeping both blocks unchanged, and expect a no-code re-review round if the seal reads integration-edit — Reason: three blocks at one insertion point, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
