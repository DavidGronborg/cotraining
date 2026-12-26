<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-pact-api-r2 | agent: union-review:wp2-pact-api-r2 -->
# Review: union review of wave wf-wave-wp2-pact-api-r2 (one slice, wp2-pact-api-r2)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp2-pact-api-r2-plan.md` (in the slice worktree C:/dev/af-wt/wp2-pact-api-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp2-pact-api-r2-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-26/wp2-pact-api-r2-research.md` (slice worktree)
**Reviewed at commit:** slice HEAD 4fb8694d11d6e20719e1383a575ce1146f243a01 plus the staged round-2 files, on main 4b9699fa5d36f7584429b8ef129af640e6a6241e, repo cotraining
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so the union review looks at what that slice shares with main and with work still in flight. Main is 4b9699f, the merge-base of run/wp2-pact-api-r2. Its only commit above main is round 1 (4fb8694), which is also the research commit. So the slice lands on the tree it was researched and reviewed on, and no other slice's change sits between them. The repository's rules come from `C:/dev/cotraining/CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`. The verification command is the repo's own `node scripts/check.mjs --full` (not re-run here, see Validation).

Integration points checked:

- **Revision chain and head pins.** 0003 `down_revision` is `"0002"`, so head is 0003. `tests/db/test_migration_admin.py` from the hosting slice now pins `("0003",)` at both asserts. No other test pins head 0002: `test_pact_migration.py` downgrades to 0002 on purpose, and `test_migration.py`'s docstring already names 0003 as head.
- **The hosting pattern.** The 0003 guard copies 0002's `DO` blocks and their order: grant after `_CREATE`, then the owner loop, then the revoke, then `_GRANTS`. The slice review diffed the two blocks byte for byte. The fourth `STRIPPED` control fits `_strip`'s exactly-once rule, because the grant line occurs once in 0003.
- **Decision numbering across the two W4 sections.** The hosting section runs 1 to 12 and its round 2 runs 13 to 17 (`docs/DECISIONS.md:302-325`). The pact-api section runs 1 to 14, and its round 2 adds 15 to 18 without renumbering anything. The new references paragraph (`docs/DECISIONS.md:331`) matches both. Hosting decision 14's "both revisions" stays as that slice's record, and pact-api decision 15 says it extends it.
- **Docs that both W4 slices touch.** The edits to `docs/DEPLOY.md:35`, `:49` and `services/api/AGENTS.md:22`, `:50`, `:89` only qualify references in lines the hosting slice landed. They do not change their meaning.
- **Work in flight outside this wave.** run/wp1-mobile-signin-profile-r2 (its own wave, w4-union-mobile-r2) also edits `docs/DECISIONS.md` in its round 2. No other file overlaps with this slice's eight. The second of the two to land rebases one shared doc (Lower-confidence notes).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None. The slice review's two minors (its RT1 DEPLOY.md qualifier and RT12 race-test timing) stay in that review's log and findings file. They are within the slice and are not integration defects, so this review does not file them again.

## Review team

Posture: union
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:348 | DECISIONS.md is also edited by the in-flight mobile signin profile round 2 in another wave; whichever lands second rebases it and needs its seal to read rebased, not integration-edit

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- A shared doc with another wave (RT1). — `docs/DECISIONS.md:348` — Confidence: 60/100 — The two slices edit different W4 sections, so a textual conflict is unlikely, but whoever lands second still has to rebase.

## Documented Deviations (not findings)

- None at the union level. The slice's deviations (admin-test docstring wording, the extra event-count assert, open decisions O1 to O3) are listed in its own review log.

## Outstanding (not findings)

- The hosted behaviour of 0003 stays unproven until David's first `mode: migrate` (docs/DEPLOY.md; D6). That step is David's.
- David can still choose the text correction of pact-api decision 8 over decision 16's code fix.
- Landing is David's: this is a client-type repository with no remote. The fast-forward of main is his under A10.

## Validation Re-run (if performed)

Run in the slice worktree C:/dev/af-wt/wp2-pact-api-r2, against the compose postgres on 127.0.0.1:4711 with synthetic data only:

- `uv run --directory services/api ruff check`: pass
- `uv run --directory services/api ruff format --check`: pass (142 files)
- `uv run --directory services/api pytest tests/app/test_pact_commands.py`: pass (29)
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_migration_admin.py tests/db/test_migration.py tests/db/test_pact_migration.py tests/db/test_grants.py tests/db/test_pact_events.py tests/db/test_pact_store.py tests/http/test_pact_membership.py`: pass (78, none failed or skipped)
- `uv run --directory services/api mypy`: pass (137 source files)
- `uv run --directory services/api python -m tools.scan`: clean
- `docker compose -f infra/compose.yaml down -v` afterwards
- I did not re-run `node scripts/check.mjs --full`. The changes log records exit 0, with 20 steps ok and the slice files staged. Main has not moved since then (4b9699f).

## Follow-Up Work

### Deferred from scope (planned)

- The unqualified W4 references in `infra/main.bicep` and the round-1 code comments are covered by the references convention. Source: slice plan §Out of Scope.

### Discovered during review (new)

- When the mobile signin profile round 2 lands after this slice, check that its seal reads `rebased` on `docs/DECISIONS.md` (RT1). Reason: one shared doc across two waves. Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
