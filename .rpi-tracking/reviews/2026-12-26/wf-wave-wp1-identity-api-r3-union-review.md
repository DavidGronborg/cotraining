<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: union-review:wp1-identity-api-r3 -->
# Review: union review of wave wf-wave-wp1-identity-api-r3 (one slice, wp1-identity-api-r3)

**Related plan:** C:/dev/af-wt/wp1-identity-api-r3/.rpi-tracking/plans/2026-12-26/wp1-identity-api-r3-plan.md
**Changes log:** C:/dev/af-wt/wp1-identity-api-r3/.rpi-tracking/changes/2026-12-26/wp1-identity-api-r3-changes.md
**Research:** C:/dev/af-wt/wp1-identity-api-r3/.rpi-tracking/research/2026-12-26/wp1-identity-api-r3-research.md
**Slice review:** C:/dev/af-wt/wp1-identity-api-r3/.rpi-tracking/reviews/2026-12-26/wp1-identity-api-r3-review.md
**Reviewed at commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563 plus the three staged slice files; main at d0b3bd5ae0e7cf7c0586e980801c0200edb8aed0
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The wave holds one slice, so there is no slice-to-slice overlap; the integration surface is the slice against main, which moved from the slice's merge-base 1baa0d8 to d0b3bd5 (wp8-shared-components rounds 1 and 2, and its union log). The slice's own diff from its research commit (e4b5a90) is the three declared files plus its changes log: `docs/DECISIONS.md` (one added line, item 22), `services/api/cotraining/http/fields.py` (comment lines only) and `services/api/tests/http/test_fields.py` (two new tests and a fixture). The staged diff matches the declared list exactly; nothing else is modified.

The one file both sides change is `docs/DECISIONS.md`: a dry-run merge of the slice HEAD with main conflicts there, because both insert a new slice section immediately before `## David's decisions`. It is an append-append conflict that a keep-both resolution clears; see F-m1. No code file is shared: main touches only `apps/mobile/**` and `docs/DECISIONS.md`, the slice only `services/api/**` and `docs/DECISIONS.md`.

Landing note: the slice branch also carries rounds 1 and 2, not yet on main (commits 4464c7a, e4b5a90). They were reviewed in their own rounds (round-2 union review Complete, round-2 slice review Needs Rework on RT18 and RT19, which this round closes per the slice review). The seal fingerprints the whole branch from its merge-base with main, so landing this slice lands rounds 1 to 3 together.

## Findings

Reported findings carry confidence 80 or more.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** `docs/DECISIONS.md` conflicts with main on rebase — `docs/DECISIONS.md:258` — Confidence: 95/100
  - Why: integration check. `git merge-tree --write-tree main HEAD` reports CONFLICT (content) in `docs/DECISIONS.md` only. Main adds the section "W3 decisions (slice wp8-shared-components, 2026-12-21)" (17 lines) at line 258, before `## David's decisions`; the slice adds its whole "W3 decisions (slice wp1-identity-api ...)" section (rounds 1 and 2, 26 lines) at the same spot, and round 3's item 22 (`docs/DECISIONS.md:283`) is the last line of that section.
  - Recommended action: at the rebase, keep both sections whole and unchanged, one after the other, with item 22 directly after item 21 inside the wp1-identity-api section (never after the wp8 heading), and `## David's decisions` after both. That is the keep-both resolution the seal accepts as `rebased`; any edit to either side's lines reads `integration-edit` and needs another review. No rework of the slice.

## Review team

Posture: union
Lenses: none run in this stage; the slice review ran the team (fidelity aligned, zero-context, second opinions A and B, test lens)
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:258 | DECISIONS conflicts with main on rebase: both sides add a slice section before the David decisions heading; keep both whole, item 22 stays inside the wp1 section
- RT2 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/http/test_fields.py:60 | The Linux run of the new field tests is still pending, carried from the slice review as deferred access-blocked; CI ubuntu-latest runs it first
- RT3 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/http/fields.py:38 | No code file is shared with main: main changes only apps/mobile and DECISIONS, so the validator and its tests merge without overlap

## Lower-confidence notes (below report threshold)

- None.

## Documented Deviations (not findings)

- The defaults wording the task places in decision 20 sits in item 19 — Rationale: the task's numbering is off by one; kept byte for byte (slice changes log, Additional or Deviating Changes).

## Outstanding (not findings)

- The Linux run of `services/api/tests/http/test_fields.py`, pending on CI ubuntu-latest — from the slice changes log, Manual verification (pending human). A push that triggers CI on the client repository is an A10 action that is David's.
- F-m4 (`_with_token` in `services/api/cotraining/app/identity/commands.py`) left, recorded in DECISIONS item 22.
- The DECISIONS rebase resolution (F-m1) at landing.

## Validation Re-run (if performed)

Run in `C:/dev/af-wt/wp1-identity-api-r3/services/api` on Windows:

- `uv run pytest tests/http/test_fields.py -q -p no:randomly` — pass (25 cases, no failure)
- `uv run ruff check cotraining/http/fields.py tests/http/test_fields.py` — pass
- `git merge-tree --write-tree --name-only main HEAD` — one conflict, `docs/DECISIONS.md` (F-m1)
- `git diff --name-only 1baa0d8 main` against `git diff --name-only 1baa0d8 HEAD` — the only shared path is `docs/DECISIONS.md`
- `node scripts/check.mjs --full` — not re-run (it binds the compose ports other worktrees may hold); the slice changes log records exit 0, 20 steps

## Follow-Up Work

### Deferred from scope (planned)

- F-m4 `_with_token` query splicing — Source: research, Potential Next Research.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
