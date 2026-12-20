<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-skeleton | agent: union-review:wp0-skeleton -->
# Review: wf-wave-wp0-skeleton union review (CoTraining BUILD wave W0)

**Related plan:** `.rpi-tracking/plans/2026-12-20/wp0-skeleton-plan.md` (in the slice worktree C:/dev/af-wt/wp0-skeleton)
**Changes log:** `.rpi-tracking/changes/2026-12-20/wp0-skeleton-changes.md` (in the slice worktree)
**Research:** `.rpi-tracking/research/2026-12-20/wp0-skeleton-research.md` (in the slice worktree)
**Reviewed at commit:** d1a69040164f1691ab68be776f874fa86116020e (cotraining main, the base of every slice; all slice files untracked)
**Review date:** 2026-12-20

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, wp0-skeleton, so there is no second slice whose changes could collide with it. This union review checked what remains of the integration question: the slice against the base it lands on, and the slice's tree against the tree its own review sealed. Repository C:/dev/cotraining is external; its rules are the slice's own CLAUDE.md and AGENTS.md (the base had none), and the verification command is the one they name, `node scripts/check.mjs`. This stage has no Agent tool, so all work ran in this context.

## Findings

Reported findings carry confidence 80 or more. None of this union review's own.

### Critical

None.

### Major

None.

### Minor

None. The slice review's seven Minor findings (its RT1 to RT7) stand in the slice's own log and findings file. They are single-slice findings, not integration defects, and are not repeated here.

## Review team

Posture: union
Lenses: none run; the union review is the lead's own reading across slices.
Findings log: written (no rows, so the writer writes no file)

No union-level finding. Checks made:

- Base drift: cotraining main is d1a6904, equal to the slice's merge-base and the research commit. Nothing landed on main since the slice was planned.
- Declared against actual: the 63 untracked non-tracking files of the slice equal its declared list exactly (case-folded; the declared list names CLAUDE.md, AGENTS.md, DECISIONS.md and Dockerfile in lower case). No undeclared file, and no declared file missing.
- No collision with the base: the slice adds files only and modifies none of the 71 tracked files (README.md, design/art).
- New .gitattributes against existing files: it sets text=auto eol=lf and marks png binary. The 64 tracked png files are already binary in the index, and the 7 tracked md files are stored LF (CRLF only in the Windows checkout), so the attribute renormalises nothing and git status shows no tracked file modified.
- .gitignore ignores no declared file (uv.lock, package-lock.json, openapi.json and schema.d.ts are all listed as untracked, so they will be committed).
- .dockerignore keeps design/ (the art originals) and docs/ out of the root build context that infra/compose.yaml uses.
- The slice review seal still holds: review-seal verify printed HOLDS review 5bb57e1e9735, so the tree is the one the slice review saw.

## Lower-confidence notes (below report threshold)

None.

## Documented Deviations (not findings)

- The slice's deviations are listed and accepted in its own review log (httpx2, TypeScript 5.9.3, direct check-stale spawn, uv run --directory, CR003, extra tests, --keep-going). None crosses a slice boundary.

## Outstanding (not findings)

- The slice review's manual criteria are still pending David: a full reading of ADR 0001-0005, the no-secret and no-personal-data spot check, the CLAUDE.md Commands block, and acceptance of the W0 decisions in docs/DECISIONS.md.
- On landing, run `node scripts/check.mjs --full` on cotraining main (WAVE-PLAN). Landing on the client repository is David's action under A10.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (slice worktree root) — pass: check: all 7 steps ok (--fast); 133 tests passed; ruff, format and mypy (28 files) clean; scan clean; contracts current and type-checking.
- `git status --short --ignored` was identical before and after the re-run: the worktree is unchanged.
- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp0-skeleton --slug wp0-skeleton` (platform root) — HOLDS review 5bb57e1e9735.
- The compose smoke (`--full`) was not re-run here; the changes log records one passing full run.

## Follow-Up Work

### Deferred from scope (planned)

- CI and the secret scan (W1 wp0-ci-secretscan), as the slice review lists.

### Discovered during review (new)

- None at union level. The slice review's Minor follow-ups (scan hardening, the stale-client negative control, the scan CLI exit-code test) remain open for W1.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
