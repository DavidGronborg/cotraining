<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: union-review:wp2-event-store-roles-r2 -->
# Review: union of wave wf-wave-wp2-event-store-roles-r2 (dom-time-rules-r2, dom-moment-draw-r2, wp8-tokens-contrast-r2)

**Related plan:** each slice's plan under its own worktree, .rpi-tracking/plans/2026-12-21/(slug)-plan.md
**Changes log:** each slice's changes log under its own worktree, .rpi-tracking/changes/2026-12-21/(slug)-changes.md
**Research:** each slice's research under its own worktree, .rpi-tracking/research/2026-12-21/(slug)-research.md (dom-time-rules-r2 records 24cbb4c, dom-moment-draw-r2 a35468e, wp8-tokens-contrast-r2 72a7a55: each its branch's round-1 commit)
**Reviewed at commit:** 24cbb4c, a35468e and 72a7a55 in the three worktrees of C:/dev/cotraining, round-2 work uncommitted on each run/(slug) branch; all three branch from 017fc39, and main is now bc6af4e (four hosting and docs commits, no slice file)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The three round-2 slices integrate. Each was diffed from the commit its research records. Their round-2 changes overlap in one file only, `docs/DECISIONS.md`, and in different sections of it (dom-time-rules edits its decision 1, dom-moment-draw appends its decision 10, wp8-tokens-contrast changes no tracked file outside its tracking logs). The merged tree on main's tip passes the secret scan with every tracking artefact committed, the scripts tests and every Python check. One documentation inconsistency remains between two slices' sections: it is Minor and does not block the land.

Of the round-1 union findings (wave wf-wave-wp2-event-store-roles, `C:/dev/af-wt/wp2-union`): F-m1 is closed by dom-moment-draw-r2 (`services/api/AGENTS.md:5` now names the package `cotraining.domain` rather than one first module); F-m2 is closed for these slices (the only unqualified references, `test_zones.py:61` and `:79`, now name the slice; the bare references in wp2-event-store-roles belong to that slice, not in this union); F-m4 is closed in wording here (dom-time-rules decision 1 now assigns `tzdata` to wp2-event-store-roles-r2, whose staged `services/api/pyproject.toml` adds `tzdata==2026.6`); F-m3 is half closed (dom-moment-draw's decision 10 names the follow-up, but dom-time-rules' decision 9 was not updated, see F-m1 below). F-C1 was wp2-event-store-roles', which is not in this union.

Mode union-review. The repository is the external `C:/dev/cotraining`; its `CLAUDE.md` supplied the commands. The rpi skills, `SKILLS.lock.json` and `scripts/findings-log.mjs` were read from the platform repository. The integration worktree `C:/dev/af-wt/wp2-union-r2` holds none of the slices' changes; each slice was read and diffed in its own worktree.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1): In the merged DECISIONS, dom-time-rules decision 9 still assigns folding the two timezone-aware guards to dom-moment-draw and names `snap_window`, while dom-moment-draw decision 10 says a follow-up slice after W2 does it** — `docs/DECISIONS.md:106` (worktree dom-time-rules-r2; the same line in the merged tree), beside `docs/DECISIONS.md:107` (worktree dom-moment-draw-r2; line 121 in the merged tree) — Confidence: 95/100
  - Why: check #3 (docs ship with the code), applied across the union. Round-1 union finding F-m3 recommended updating decision 9. dom-time-rules-r2's research scoped itself to F-m2 and F-m4 only, and dom-moment-draw-r2 answered F-m3 in its own section. In the merged tree `services/api/cotraining/domain/` has no `snap_window.py` (dom-moment-draw round 1 removed it), so decision 9 names a module that does not exist and gives the fold to a slice that, by decision 10, declines it. The two guards themselves are as decision 10 describes: `moment_draw.py:39` and `zone_time.py:28`.
  - Recommended action: reword decision 9 to point at decision 10's follow-up (or drop its second clause), either in the follow-up slice that folds the guard or the next slice that touches dom-time-rules' section. Not at land time: an edit to a sealed file then reads `integration-edit`.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: union review runs as one reviewer over every slice)
Fidelity: NOT_RUN (reason: union review; fidelity ran per slice)
Second opinion A: NOT_RUN (reason: union review runs as one reviewer)
Second opinion B: NOT_RUN (reason: union review runs as one reviewer)
Lenses: none picked; the union reviewer covered integration edges, the secret scan and the test lens items itself
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:106 | Merged DECISIONS: dom-time-rules decision 9 still gives the guard fold to dom-moment-draw and names snap_window, which the union lacks; dom-moment-draw decision 10 defers it to a follow-up slice

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- dom-time-rules decision 1 now says the slice wp2-event-store-roles-r2 adds `tzdata` — `docs/DECISIONS.md:98` (worktree dom-time-rules-r2) — Confidence: 60/100 — that slice is not in this union: its own review reads Needs Rework (a tracking artefact fails the secret scan, its F-C1), though its staged `pyproject.toml` does add `tzdata==2026.6`. If it lands later the text holds ("Until then" covers the gap); if it is dropped, decision 1 points at nothing.
- `apps/mobile/lib/tokens/source.ts:10` (wp8-tokens-contrast, round 1) cites "docs/DECISIONS.md, W2." without the slice name, the same ambiguity as round-1 F-m2, now across up to five W2 sections — Confidence: 55/100 — it cites a section, not a numbered decision, and only one W2 section is about tokens, so a reader still finds it; it is not in any round-2 diff.

## Documented Deviations (not findings)

- wp8-tokens-contrast-r2 changed no source, test or doc file; its round 2 is tracking artefacts only. Rationale: its own review (`wp8-tokens-contrast-r2-review.md`) records that the branch was not rebased, which belongs to the main session, and that the rebased tree passes.
- dom-moment-draw-r2 keeps the local `_require_aware` rather than importing `zone_time.require_aware`. Rationale: `zone_time` is not on its branch (its decision 10).

## Outstanding (not findings)

- Land order: dom-time-rules decision 1 expects wp2-event-store-roles-r2 to add `tzdata`; until that slice lands, `test_zones.py`'s ZoneInfo cross-checks skip (6 skips in the rerun below, with the slice-qualified reason).
- At land, `docs/DECISIONS.md` conflicts once per slice at the same append point (line 93 on main); keep both sides, which reads `rebased` under the seal. The scratch merge below did exactly that.
- Mobile lint, typecheck and tests were not rerun on the union: no round-2 slice changes `apps/mobile/`, and wp8-tokens-contrast-r2's own review checked the rebased tree.
- The database tests are not in these slices; none of the three touches `services/api/tests/db` or the migrations.
- Landing on C:/dev/cotraining is an A10 action David accepts.

## Validation Re-run (if performed)

Method: a scratch clone of C:/dev/cotraining in the session scratchpad, nothing written to any worktree. Each slice's branch (round 1 committed) plus its round-2 working-tree files, the `.rpi-tracking/` artefacts included, was committed on its own branch, then merged onto main's tip bc6af4e in the order dom-time-rules-r2, dom-moment-draw-r2, wp8-tokens-contrast-r2.

- Merge: dom-time-rules-r2 merged clean; dom-moment-draw-r2 and wp8-tokens-contrast-r2 each conflicted only in `docs/DECISIONS.md` (the `## W2 decisions` append after line 93) and merged when both sides were kept. `services/api/AGENTS.md` merged clean.
- `node scripts/secret-scan.mjs`: pass, `189 files, 0 findings` (tracking artefacts committed, so scanned)
- `node --test scripts/*.test.mjs`: pass, 19 of 19
- `uv sync --frozen --offline` (services/api): pass
- `uv run ruff check`: pass
- `uv run ruff format --check`: pass (35 files)
- `uv run mypy`: pass (34 source files)
- `uv run python -m tools.scan`: pass (clean)
- `uv run pytest`: pass, 225 passed and 6 skipped (the `test_zones.py` ZoneInfo cross-checks: no tz database, as dom-time-rules decision 1 documents)

## Follow-Up Work

### Deferred from scope (planned)

- Fold `moment_draw._require_aware` into `zone_time.require_aware`. Source: dom-moment-draw decision 10.
- `tzdata` as a runtime dependency. Source: dom-time-rules decision 1, carried by wp2-event-store-roles-r2.

### Discovered during review (new)

- Reword dom-time-rules decision 9 to match dom-moment-draw decision 10. Reason: F-m1, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
