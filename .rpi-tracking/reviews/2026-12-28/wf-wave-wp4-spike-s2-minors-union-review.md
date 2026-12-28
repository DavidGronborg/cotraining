<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-spike-s2-minors | agent: union-review:wp4-spike-s2-minors -->
# Review: wf-wave-wp4-spike-s2-minors union review (one slice: wp4-spike-s2-minors)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-minors-plan.md` (in the slice worktree C:/dev/af-wt/wp4-spike-s2-minors)
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-minors-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-minors-research.md` (slice worktree)
**Reviewed at commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14 (cotraining main; the slice is staged on run/wp4-spike-s2-minors, not committed)
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Union review of wave run wf-wave-wp4-spike-s2-minors in the registered external repository C:/dev/cotraining. The wave holds one slice, `wp4-spike-s2-minors`, so there is no second slice in this wave whose changes could collide with it. The integration checks therefore cover (a) the slice against the current `main` and (b) the slice against the other open cotraining worktrees of other waves, read for overlap only. Rules come from the slice worktree's `CLAUDE.md` and `AGENTS.md`. The rpi skills and `SKILLS.lock.json` were read in the platform checkout. rpi-review 1.0.8 | 1e94c1dec59a and rpi-conventions 1.1.13 | 67c025802547 (the project copy and the preloaded copy carry the same header) both equal the lock.

## Findings

Reported findings carry confidence 80 or above. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None. The slice's own review (Complete, round 2) leaves three minors open (F-m5 to F-m7). They belong to that review and are not raised again here. They are listed under Outstanding.

## Integration checks

- **Base drift.** cotraining `main` is 313dd99, the commit the slice's research records and the worktree's HEAD. Nothing has landed since, so no research citation can have moved and there is nothing to rebase.
- **Diff equals the declared set.** `git diff --cached --stat` in the slice worktree names exactly seven files: `scripts/spikes/s2/lib.mjs`, `measure.mjs`, `s2.test.mjs`, the two `samples/results-*.json`, `docs/spikes/S-2.md` and `docs/DECISIONS.md`. There are no unstaged changes. Nothing is under `apps/`, `packages/`, `services/` or `infra/`.
- **Consumers of the changed contract.** `jobsVerdicts` rows gain `foreignTrials` (and `foreignNote`), and `pendingInterrupt` loses its `deps` argument. `git grep` outside `scripts/spikes/s2/` finds no other reader of `jobsVerdicts`, `interruptedTrials` or `interruptGrace` (only the runbook and DECISIONS text). The two sample results files are updated to match the deep-equal at the `recomputeVerdicts` test.
- **Suite rerun.** `node --test scripts/spikes/s2/s2.test.mjs` in the slice worktree: 81 tests, 81 pass, 0 fail.
- **Slice seal.** From the platform checkout, `review-seal.mjs verify --worktree C:/dev/af-wt/wp4-spike-s2-minors --slug wp4-spike-s2-minors` prints `HOLDS review 73c30d104e1a`. The tree reviewed here is the tree the slice review sealed.
- **Other open worktrees (other waves).** `wp10-runbook-release-config` and `wp9-erasure-export-retention` have no source change. `wp4-s2-ws-dep` changes `services/api/pyproject.toml` and `uv.lock` only. `wp9-report-block-admin` changes `apps/`, `packages/contracts/` and `docs/DECISIONS.md`. Only the last two touch a file or a statement this slice also touches (RT1, RT2: notes, not findings, because neither is in this wave).

## Review team

Posture: union
Lenses: none run; the union lead reviewed alone (one slice in the wave)
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:751 | Slice wp9-report-block-admin of another wave also inserts a new section directly before the David decisions heading; the second to land meets a textual conflict there
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/spikes/S-2.md:39 | Slice wp4-s2-ws-dep of another wave adds websockets to the api dependencies; precondition 5 then reads stale, and its line sits next to this slice edit at line 38
- RT3 | NOTE | confirmed | - | af-reviewer | lead | - | The wave declared docs/decisions.md and docs/spikes/s-2.md in lower case and two sample paths twice; the tree paths are DECISIONS.md and S-2.md

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings.

- Landing order of the two DECISIONS sections — `docs/DECISIONS.md:751` — Confidence: 70/100 — If wp9-report-block-admin (W10) lands first, this slice's W9 section lands after the W10 one. Sections are appended in landing order, so a W9 heading below a W10 heading is expected and correct, but a reader may find it surprising. Resolve the conflict by keeping both blocks byte for byte, so the seal reads `rebased` rather than `integration-edit`.

## Documented Deviations (not findings)

- None at the union level. The slice's deviations (the possible-own rule for an unmatched trial, the widened log assertion in the extended foreign test, `--cooldown 0` in the after-match test, the named early-start residual, offline installs, an errored foreign trial kept as failed) are recorded in its changes log and accepted by its own review.

## Outstanding (not findings)

- The slice review's open minors F-m5 (no tests for the early-start `used` line, the cleanup `noteEarlyStarts` call and the window's lower edge), F-m6 (a foreign execution never joins `used`) and F-m7 (a second execution started by the trial's own message would read foreign). All three err towards not-measured. They are recorded in the slice review's Follow-Up Work.
- Manual criteria still pending a human: the runbook's precondition 4, step 12 and the "If a step fails" paragraph read as one instruction; whether the 90 s peek wait is enough on the hosted queue.
- Landing is an A10 action on the client pipeline: the merge into cotraining `main` is David's to accept.

## Validation Re-run (if performed)

- `node --test scripts/spikes/s2/s2.test.mjs` (slice worktree) — pass: 81 tests, 81 pass, 0 fail.
- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp4-spike-s2-minors --slug wp4-spike-s2-minors` (platform checkout) — `HOLDS review 73c30d104e1a`.
- `node scripts/check.mjs` was not rerun. Its install steps would need the local caches, and the slice's changes log records an offline run with exit 0 and all 18 steps ok, with the slice staged.

## Follow-Up Work

### Deferred from scope (planned)

- A post-match observation window or an execution-name marker, to close the starts-first and not-yet-started residuals. Source: the slice plan's Out of Scope.

### Discovered during review (new)

- When wp4-s2-ws-dep lands, update `docs/spikes/S-2.md` precondition 5, which says the websockets dependency is not in `uv.lock`. Reason: RT2, a cross-wave overlap. Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
