<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: union-review:wp1-identity-api-r2 -->
# Review: W3 round 2 union review, slices wp9-policy-drafts and wp7-trigger-copy (cotraining)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp9-policy-drafts-plan.md` and `.rpi-tracking/plans/2026-12-22/wp7-trigger-copy-plan.md`, each in its slice worktree
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp9-policy-drafts-changes.md` and `.rpi-tracking/changes/2026-12-22/wp7-trigger-copy-changes.md`, each in its slice worktree
**Research:** `.rpi-tracking/research/2026-12-22/wp9-policy-drafts-research.md` and `.rpi-tracking/research/2026-12-22/wp7-trigger-copy-research.md`, both recording commit 2064fd1348042c1a2cae59488b99a10dad612adf
**Reviewed at commit:** 2064fd1348042c1a2cae59488b99a10dad612adf (main of C:/dev/cotraining; both slices staged and uncommitted on run/wp9-policy-drafts and run/wp7-trigger-copy, merge-base equal to main)
**Review date:** 2026-12-22

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Union review of the two slices of this wave round in the external repository cotraining. Each slice was diffed from main (its research commit, 2064fd1, which is also main's tip, so no citation drift) with git -C in its own worktree; the integration worktree C:/dev/af-wt/w3-union-r2 holds none of their changes and only carries this log and the findings log. Both slice reviews read Complete (wp9-policy-drafts 0/0/1, wp7-trigger-copy round 2 0/0/2).

What the two slices change in common: only `docs/DECISIONS.md`, where each appends one decisions section at the same place (after the wp0-web-static section, before `## David's decisions`). The files are otherwise disjoint: wp9 adds eight files under `docs/legal/`, wp7 adds `services/api/cotraining/domain/push_copy.py` and its test. No code of one slice imports, reads or tests anything of the other, and no verification artefact is shared.

One cross-slice inconsistency in substance (F-m1): the policy drafts state that a manual check-in uses no push, while wp7's decision 4 and its module docstring say the session_finished push serves a manual check-in too. It sends nothing today and nothing is published, so it does not hold the landing; it is a wording reconciliation for the landing commit or W16.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** The two slices disagree on whether a manual check-in triggers a push — wp7-trigger-copy `docs/DECISIONS.md:235` (decision 4: "session_finished (Verify) serves a manual check-in as well") and `services/api/cotraining/domain/push_copy.py:10-11` against wp9-policy-drafts `docs/legal/privacy-policy.en.md:109` ("A manual check-in uses no camera, no media, no push and no realtime transport [Source: D8]"), the same in `privacy-policy.da.md:111` and `records-of-processing.en.md:111` — Confidence: 85/100
  - Why: union check of what the two slices state in common. The record (platform `delivery/cotraining/decisions/2026-12-21-1.md`, cotraining-D8) says the manual loop has "No camera, media, push or realtime I/O (D6 holds)", which is what wp9 copies. wp7's note reads as the opposite for the post-gate product (W16 wires session_finished pushes). Both land in the same `docs/DECISIONS.md`, so the decision log would carry two incompatible readings of D8, and counsel would get a privacy draft that a later slice already contradicts. Neither slice sends anything today, so no behaviour is wrong.
  - Recommended action: reconcile the wording when landing, or in W16 `wp7-triggers-nudges`: either qualify wp7's decision 4 and docstring as post-gate only (pre-gate D8 has no push), or qualify the drafts' sentence as the pre-gate mode and add the question to box Q17. Which reading holds after the gate is David's decision (D8 leaves it open).

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: union review runs without a team)
Fidelity: NOT_RUN (reason: union review runs without a team) (af-reviewer, opus)
Second opinion A: NOT_RUN (reason: union review runs without a team)
Second opinion B: NOT_RUN (reason: union review runs without a team)
Lenses: none picked; the lead covered the integration edges itself (shared file, cross-slice statements, seal behaviour of the shared file)
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:235 | wp7 decision 4 says the session_finished push serves a manual check-in, while the wp9 policy drafts and D8 say a manual check-in uses no push; reconcile the wording, the post-gate reading is David's

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- STAGE-INPUT `declared` lists the slices' paths in lower case (`docs/decisions.md`, `docs/legal/readme.md`, `docs/legal/questions-for-counsel.md`) while the files are `docs/DECISIONS.md`, `docs/legal/README.md` and `docs/legal/QUESTIONS-FOR-COUNSEL.md` — Confidence: 55/100 — harmless on this case-insensitive Windows tree; would matter only to a case-sensitive path comparison in the tooling.

## Documented Deviations (not findings)

- wp7-trigger-copy runs ahead of W15 because it has no dependency — Rationale: wp7 DECISIONS section "W15 early", preamble.
- Both slices leave the root `CLAUDE.md` and `AGENTS.md` unchanged (outside their file ownership) — Rationale: wp9 decision 9; the main session adds the rows on landing.

## Outstanding (not findings)

- **Landing the second slice conflicts in `docs/DECISIONS.md`.** Simulated with `git merge-file` on the staged blobs against main: exactly one conflict, both sides inserting a section at the same line. The resolution is to keep both sections whole (wp9's "Policy drafts" then wp7's "W15 early", or the reverse), each followed by one blank line before the next `## ` heading. A mechanical union resolution drops the blank line between the two sections; add it back. `docs/` is outside the seal's fingerprint (review-seal.mjs DOCS_PATTERNS), so this resolution does not turn either seal into integration-edit.
- **Root `CLAUDE.md` structure table** (`docs/` row) does not yet mention `docs/legal/`: wp9 decision 9 leaves it to the main session at landing.
- Danish copy in both slices awaits David's native read (wp7 decision 8; wp9 decision 8: the Danish drafts are marked machine-drafted).
- Each slice's own Outstanding items carry forward unchanged (see the two slice review logs).

## Validation Re-run (if performed)

- `git merge-file -p` of the three `docs/DECISIONS.md` blobs (main, wp9 index, wp7 index) in a scratch directory — 1 conflict, as described under Outstanding; the `--union` result keeps both sections intact.
- `node scripts/check.mjs` was not re-run on a combined tree: the slices share no code path and no verification artefact, wp9 is docs only, and each slice review records its own green run on the same base.

## Follow-Up Work

### Deferred from scope (planned)

- W16 `wp7-triggers-nudges` decides whether a manual check-in sends the session_finished push — Source: wp7 decision 4.

### Discovered during review (new)

- Reconcile the manual check-in push wording across `docs/DECISIONS.md` and `docs/legal/` (F-m1) — Reason: the two slices read D8 differently, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
