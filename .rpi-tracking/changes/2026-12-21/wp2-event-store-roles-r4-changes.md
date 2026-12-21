<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles-r4 | agent: implement:wp2-event-store-roles-r4 -->
# Changes: wp2-event-store-roles round 4 (verify and review)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-r4-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended; no pause was asked for)

## Summary

Round 4 verified the rebased round-3 tree and changed no source, doc or config file. HEAD is 7ebde70 (round 3) and main is its ancestor. docs/DECISIONS.md has no conflict markers, and its W2 sections run in order: dom-time-rules, dom-moment-draw, wp8-tokens-contrast, dom-state-machines, then wp2-event-store-roles. Each section numbers its decisions from 1 with no gap. services/api/AGENTS.md reads correctly. With this round's artefacts staged, the secret scan reports 0 findings and `node scripts/check.mjs --full` exits 0. This log names the revision-0001 prefix constant only by description and never writes its value. The allowlist entry in scripts/secret-scan.mjs stays, as decision 16 records.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r4-changes.md`: this changes log.

### Modified

- None. No source, doc or config file changed in this round.

### Removed

- None.

## Validation

### Phase 1: Re-confirm the tree

- `git log -1 --oneline`: pass (7ebde70, "wp2-event-store-roles: round 3").
- `git merge-base --is-ancestor main HEAD`: pass (exit 0).
- `git grep -nE "^(<<<<<<<|=======|>>>>>>>)" -- docs/DECISIONS.md`: pass (no output, exit 1).
- DECISIONS.md headings: ADRs :5, W0 :17, W1a :32 and :54, W1b :80, then W2 dom-time-rules :94 (1-9), dom-moment-draw :108 (1-10), wp8-tokens-contrast :123 (1-8), dom-state-machines :136 (1-16), wp2-event-store-roles :157 (1-16), David's decisions :178, Spec inconsistencies :184. This matches the research. No section interleaves with another.
- services/api/AGENTS.md: Overview, Stack, Boundaries, Commands and Conventions read correctly. The `cotraining.adapters.db` boundary, the `run_command` rule, the alembic and `tests/db` commands, the migration rule and the append-only `domain_events` rule are all present. Nothing contradicts CLAUDE.md.
- `git diff --stat main -- services/api/cotraining/domain/`: pass (empty).

### Phase 3: Validation (project-wide)

- `git add -A .rpi-tracking`: the round-4 research, plan and changes log are staged.
- `node scripts/secret-scan.mjs`: pass (`secret-scan: 265 files, 0 findings`, exit 0, with the three round-4 artefacts staged; five PNGs under design/art over 2097152 bytes were skipped by design). Rerun after this line was written: still 0 findings.
- `node scripts/check.mjs --full`: pass (exit 0, last line `check: all 16 steps ok (--full)`). ruff, ruff format, mypy, the scan, contracts, mobile lint and mobile typecheck all ok; pytest `845 passed`; mobile Jest `10 passed` suites with `170 passed` tests; compose smoke `GET http://127.0.0.1:4710/health -> 200`, `compose smoke ok`.

### Manual verification (pending human)

- W2 sections of docs/DECISIONS.md are in order, each numbered without a gap. How to verify: read the headings at :94-:176. Status: **pending human verification** (the implementer's own reading is recorded above).
- services/api/AGENTS.md reads correctly. How to verify: read the file. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate. Every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | HEAD 7ebde70; main is an ancestor |
| Step 1.2 | `[x]` | no conflict marker; order and numbering as research recorded; no edit |
| Step 1.3 | `[x]` | services/api/AGENTS.md reads correctly; no edit |
| Step 2.1 | `[x]` | this log; the constant is described, never quoted |
| Step 3.1 | `[x]` | `.rpi-tracking` staged; no other file changed |
| Step 3.2 | `[x]` | secret scan: see Validation |
| Step 3.3 | `[x]` | full check: see Validation |
| Step 3.4 | `[x]` | nothing failed, so nothing needed fixing |

## Additional or Deviating Changes

- None.

## Blockers

None.

## Release Summary

One file was added: this changes log. No source changed. The slice's code is unchanged from round 3, which round 2's review found correct, and the scan findings that review left open are cleared. The round's tracking artefacts (research, plan and this log) are staged for the main session's commit. The secret scan must stay at 0 findings once they are committed, and it did with them staged. Nothing was pushed, deployed or run against anything but localhost: the compose smoke uses 127.0.0.1. Merging to cotraining main is an A10 action that David accepts first. For information, research found that the stale directory C:/dev/af-wt/wp2-event-store-roles-r3 makes the platform's already-shipped search fail. David can remove it at the next worktree tidy.
