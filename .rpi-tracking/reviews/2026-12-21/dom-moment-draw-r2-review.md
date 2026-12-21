<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: review:dom-moment-draw-r2 -->
# Review: dom-moment-draw round 2 (W2 union review F-m1, F-m3)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-moment-draw-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/dom-moment-draw-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/dom-moment-draw-r2-research.md`
**Reviewed at commit:** a35468e7d295505aeee172c25855edbeee49de48 (working tree: docs/DECISIONS.md and services/api/AGENTS.md modified, blob hashes b7bffa59 and 682816a4, equal to STAGE-INPUT since.dirty)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Both round-2 asks are met by two documentation edits, no code changed, and `node scripts/check.mjs` passes on this tree (re-run by the reviewer). Repository: the external repo C:/dev/cotraining, worktree C:/dev/af-wt/dom-moment-draw-r2; its own CLAUDE.md supplied the verification command. Skill text loaded from the platform: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.11 e98bc35f780e, both equal to SKILLS.lock.json.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- None.

Check results:

1. Plan coverage: every plan step (1.1, 1.2, 2.1 to 2.5) is `[x]` in the changes log's Plan step status, each with a matching file or command record. No finding.
2. Research fidelity: the review commit equals the research commit (a35468e7). Citations spot-checked: `moment_draw.py:39-41` is `_require_aware`, raising ValueError on a naive datetime (holds); `services/api/AGENTS.md:5` was the "first domain module" sentence (holds, now rewritten); DECISIONS.md decisions 1 to 9 sit at lines 98-106 and none names the guard merge (holds). Implementation follows the selected approach (reword line 5, append decision 10). No finding.
3. Convention compliance: decision 10 follows the section's pattern (numbered, bold lead phrase, reason, follow-up stated). The AGENTS.md sentence keeps the other clauses of the paragraph unchanged. No finding.
4. Validation evidence: the changes log records check.mjs exit 0 and 25 passed in test_moment_draw.py; the reviewer re-ran both (see Validation Re-run). No finding.
5. Scope discipline: `git status --short` lists only the two docs and three tracking files. No finding.

F-m1 met: services/api/AGENTS.md:5 now reads that the package keeps its pure domain rules in `cotraining.domain`, whose modules include `cotraining.domain.moment_draw`; no ordinal, no count, and no module named that is absent from this branch.
F-m3 met: docs/DECISIONS.md:107, decision 10, names `zone_time.require_aware` as the target, a follow-up slice after W2 lands, and states that no file in this wave deletes the local guard. The code is unchanged.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, which is opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran and found nothing, as the diff is documentation only; security dropped (no critical path)
Findings log: written

No member raised a BLOCK. Second-opinion claims fact-checked: A's claim that the local guard is `_require_aware` at moment_draw.py:39 holds; B's two claims hold against the diff. Zero-context claims fact-checked against the sibling branch dom-time-rules-r2 (C:/dev/af-wt/dom-time-rules-r2/services/api/cotraining/domain/zone_time.py:28-31): `require_aware` lives in `cotraining.domain.zone_time` and makes the identical check (tzinfo None or utcoffset None, ValueError with the same message), so the same-check claim in decision 10 is true and RT3 is dismissed. RT2 holds but is a nitpick: the entry names the slice dom-time-rules beside the module, and zone_time sits in the same domain package, so the lead lowers it to NOTE.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:107 | Decision 10 is a new entry rather than an edit to decision 9; the task allowed it and no existing decision named the merge.
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:107 | Decision 10 names the target as zone_time.require_aware without its package; it is cotraining.domain.zone_time, so the full path would read clearer.
- RT3 | SUGGEST | dismissed | - | af-reviewer | zero-context | docs/DECISIONS.md:107 | The same-check claim could not be verified on this branch; the sibling zone_time.require_aware raises the identical ValueError on the identical condition, so the claim holds.
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:107 | The follow-up slice after W2 is recorded only as prose in the decision entry, with no register or owner in this file.
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/AGENTS.md:5 | The overview wording anticipates sibling domain modules from other W2 slices and stays accurate either way.
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:107 | Decision 10 was added as a new entry; its text is accurate and the follow-up is stated.
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/AGENTS.md:5 | The overview names the domain package and moment_draw as one of its modules, claiming no order or count.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- Decision 10 names the target without its package path (RT2) — docs/DECISIONS.md:107 — Confidence: 55/100 — real but a nitpick; the slice name beside it locates it.
- The follow-up slice has no register entry in this repo (RT4) — docs/DECISIONS.md:107 — Confidence: 50/100 — the W2 union review and the wave ledger may track it; not checked here.

## Documented Deviations (not findings)

- Decision 10 added as a new entry instead of amending decision 9 — Rationale: no existing entry names the guard merge (plan Open Decisions, research Alternatives A); the task allowed "decision 9 or whichever names the merge".

## Outstanding (not findings)

- Manual: confirm the AGENTS.md line 5 sentence stays true once dom-time-rules and dom-state-machines land — from changes log Manual verification (pending human). The reviewer read it: it claims only that the modules include moment_draw, which stays true.
- Manual: confirm decision 10 does not imply this wave deletes the local guard — from changes log Manual verification (pending human). The reviewer read it: it says no file in this wave deletes the local guard.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (worktree root) — pass ("check: all 14 steps ok (--fast)", mobile tests 79 passed)
- `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q` — pass (25 tests, no failure, 100 percent)
- `git hash-object docs/DECISIONS.md services/api/AGENTS.md` — equal to STAGE-INPUT since.dirty

## Follow-Up Work

### Deferred from scope (planned)

- Make moment_draw import cotraining.domain.zone_time.require_aware and delete `_require_aware`, after W2 lands — Source: plan Out of Scope, decision 10
- `window_end`/`in_window` local-zone arithmetic — Source: DECISIONS.md decision 8 follow-up

### Discovered during review (new)

- When decision 10's follow-up is written, name the full module path cotraining.domain.zone_time — Reason: RT2, Severity: note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
