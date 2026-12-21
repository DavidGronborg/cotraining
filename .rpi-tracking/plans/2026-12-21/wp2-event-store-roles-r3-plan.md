<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: plan:wp2-event-store-roles-r3 -->
# Implementation Plan: wp2-event-store-roles round 3 (scan-clean tracking artefacts, drop the placeholder allowlist entry)

**Research:** `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r3-research.md`
**Date:** 2026-12-21
**Task kind:** change - STAGE-INPUT taskKind; closes review findings on tracking text and the scanner allowlist, no behaviour change
Recurrence verdict: DOWN - tracking artefacts that quote secret-shaped literals are caught, because removing the placeholder exemption lets the committed-tree scan fail every such quote and DECISIONS records the describe-never-quote rule

Text rule for this plan and every artefact of this round: the old revision-0001 constant and the credential-URL placeholder are described, never reproduced. "The old constant" means revision 0001's former module-private environment-variable prefix constant, whose name held the word for a password and whose value was the environment-variable name stem. "The placeholder" means the credential-URL shape with a scheme, a user part and a pass part and no host.

## Overview

Reword the six tracking lines that reproduce the old constant or the placeholder, delete the now-unneeded fourth `value` entry of `ALLOWLIST` in `scripts/secret-scan.mjs`, and record the choice in DECISIONS W2, so the committed tree scans clean with the scanner at its pre-round-2 strength.

## Objectives

### User Requirements

- "F-C1 / F-M1: the round-2 research artefact ... (lines 24 and 53) quotes the old constant so that the committed tree fails `node scripts/secret-scan.mjs`. Reword those lines so they describe the constant without reproducing the matching text." — Source: task item 1
- "Every artefact this round writes (research, plan, changes, review) must also pass the scan once committed: write about the constant, never quote it." — Source: task item 1
- "F-m1: give the new `value` allowlist entry in scripts/secret-scan.mjs a `rules` list naming the rule it covers, if the scanner's entry format supports one; otherwise record why not." — Source: task item 2
- "F-m2 is an option: decide whether the allowlist entry is still needed once the round-1 plan's quote is the only reason, and record the choice in this slice's W2 DECISIONS section." — Source: task item 3
- "check that services/api/AGENTS.md, which git auto-merged with dom-moment-draw's rewrite of its overview, reads correctly for both slices. Change nothing else unless the full check fails on this rebased tree" — Source: task
- Verification: stage every change including `.rpi-tracking`, then `node scripts/check.mjs --full` exits 0 and `node scripts/secret-scan.mjs` reports 0 findings. — Source: task "Verification"

### Derived Objectives

- Drop the placeholder entry rather than narrow it: narrowing with a `rules` list breaks `scripts/secret-scan.test.mjs:176`, which is outside this slice's ownership, and the entry is only needed by three prose lines that can be reworded. — Derived from: research §Selected Approach (Q2, Q3)
- Reword line 59 of this round's own research artefact as well: it reproduces the placeholder (in its description of the `url-credentials` rule), and with the entry removed it is a live `url-credentials` finding. — Derived from: planner probe, below (research gap: research listed three placeholder lines, the probe finds a fourth in the research itself)
- Leave `services/api/AGENTS.md` and the tzdata pin unchanged: both read correctly on the rebased tree. — Derived from: research §Evidence (`services/api/AGENTS.md:5`, `docs/DECISIONS.md:98`, `services/api/pyproject.toml:12`)

Planner probe (2026-12-21, HEAD 77b5aaef plus the untracked r3 research): `scanText` with `ALLOWLIST` minus its fourth entry over every tracked file under `.rpi-tracking`, `docs`, `scripts` and `services/api/AGENTS.md`, plus the r3 research, gives exactly seven findings: round-1 plan :98 `url-credentials`; r2 research :24 and :53 `generic-assignment`, :44 and :57 `url-credentials`; `scripts/secret-scan.mjs:74` `url-credentials` (the entry itself, gone once deleted); r3 research :59 `url-credentials`.

## Root Cause and Fix

N/A - change task: closes review findings on tracking text and an allowlist entry; the scan defect it fixes is already diagnosed in research §Premise.

## Context

### Files this plan touches

- `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md` — modify lines 24, 44, 53, 57 (round-2 artefact; tracking text, outside the seal fingerprint)
- `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md` — modify line 98 (round-1 plan; tracking text)
- `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r3-research.md` — modify line 59 (this round's research)
- `scripts/secret-scan.mjs` — modify: delete the fourth `ALLOWLIST` entry (lines 72-76)
- `docs/DECISIONS.md` — modify W2 decision 15 (line 154) and add W2 decision 16
- `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r3-changes.md` — add (implement's log)
- `scripts/secret-scan.test.mjs` — read-only reference (`:88-92`, `:102-110`, `:176` read `ALLOWLIST` dynamically; no edit)
- `services/api/AGENTS.md` — read-only check (no edit planned)
- `services/api/pyproject.toml`, `services/api/uv.lock` — read-only (tzdata pin stays)
- `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r2-changes.md` — read-only (its line 98 says the entry was added without quoting it; it is the round-2 record and scans clean)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md` (repo root), `services/api/AGENTS.md` — commands and the "No secrets" rule; `Repeat threshold: 3`
- `scripts/secret-scan.mjs:44-55` header comment — every entry has a reason; an entry that suppresses nothing is stale and fails the scan, so the list shrinks when an entry is no longer needed (pattern: the two lockfile entries removed in round 1)
- `docs/DECISIONS.md` W2 section — numbered continuation per slice and round
- Text rule above: describe, never reproduce

### External dependencies

- None new. `npm ci` and `uv sync --project services/api` install the existing lockfiles before `check.mjs --full`; Docker for the compose smoke.

## Adjacent Code

- `scripts/secret-scan.mjs:95-102` (`allowedBy`) — reads `rules` on a `value` entry; unchanged, the format stays as it is.
- `scripts/secret-scan.mjs:119-121` (`staleEntries`) — makes the deletion mandatory once the lines are reworded: an entry matching nothing fails the scan. Unchanged.
- `scripts/secret-scan.test.mjs:176` — quotes every `value` entry under a secret-named key; it reads `ALLOWLIST` at run time, so with three entries it builds three lines and still passes. Unchanged.
- `services/api/alembic/versions/0001_domain_events.py` — holds the renamed constant since round 2; unchanged.

## Simplest Version Considered

The smallest change that clears F-C1/F-M1 is rewording only r2 research lines 24 and 53 and keeping the entry (research Alternative B, the fallback). This plan adds the rewording of the four placeholder lines and the deletion of the entry, because that settles F-m1 and F-m2 in the same round at no behavioural cost and returns the scanner to its pre-round-2 strength, which the review prefers. If implement may not edit the round-1 plan, it takes the fallback (Open Decisions).

## Implementation Checklist

### [ ] Phase 1: Reword the tracking lines

<!-- parallelizable: true -->

- [ ] Step 1.1: Reword `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md` lines 24 and 53 so each names the old constant only as "revision 0001's former environment-variable prefix constant (its name held the password word)" and says its value was the environment-variable name stem, with no `=` or `:` after any secret-named identifier and no quoted value. Keep the rest of each line, including line 24's `167 files, 2 findings` count.
  - Why: task item 1 (F-C1, F-M1); research §Implementation impact
  - Success: the probe below reports no `generic-assignment` finding for that file
  - Validation: `node scripts/secret-scan.mjs` after staging (Phase 3)
- [ ] Step 1.2: Reword the same file's lines 44 and 57 to say "the credential-URL placeholder (scheme, user and pass placeholders, no host)" with no literal.
  - Why: research §Selected Approach (Q3); needed before Step 2.1
  - Success: no `url-credentials` finding for that file without the fourth entry
  - Validation: Phase 3 scan
- [ ] Step 1.3: Reword `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md:98` to describe "a connection string with a user and password in the URL text" instead of the literal.
  - Why: research §Implementation impact; task item 3 (the round-1 plan's quote was the entry's remaining reason)
  - Success: no `url-credentials` finding for that file without the fourth entry
  - Validation: Phase 3 scan
- [ ] Step 1.4: Reword `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r3-research.md:59` so the `url-credentials` rule is described as "a scheme, `://`, a user part, `:`, a password part of 3+ characters, then `@`" without forming the shape, and check its lines 22 and 44 stay non-matching.
  - Why: task item 1 ("every artefact this round writes ... must also pass the scan"); planner probe
  - Success: no finding for that file without the fourth entry
  - Validation: Phase 3 scan

### [ ] Phase 2: Drop the allowlist entry and record the decision

<!-- parallelizable: false -->

- [ ] Step 2.1: Delete the fourth `ALLOWLIST` entry (the placeholder `value` entry, `scripts/secret-scan.mjs:72-76`). Keep the header comment, including the sentence that a `rules` list narrows a `value` entry, and the first three entries.
  - Why: task items 2 and 3 (F-m1, F-m2); research §Selected Approach (stale once Phase 1 lands)
  - Success: `ALLOWLIST` has three entries; `git diff main -- scripts/secret-scan.mjs` shows only round-2's earlier changes, without the placeholder entry
  - Validation: `node --test scripts/secret-scan.test.mjs`
- [ ] Step 2.2: Edit `docs/DECISIONS.md` W2 decision 15 (line 154): replace the sentence that says the scanner gains a `value` entry with one saying the quoting tracking lines were reworded in round 3 and this slice leaves the allowlist unchanged; keep the rename sentence and the negative-control sentence. Do not reproduce the placeholder or the old constant.
  - Why: task item 3; research §Implementation impact
  - Success: decision 15 no longer mentions an added entry
  - Validation: Phase 3 scan; `(manual verification)` of the wording
- [ ] Step 2.3: Add W2 decision 16 after decision 15: "Round 3 (review F-m1, F-m2): the placeholder entry was dropped, not narrowed. The entry format supports a `rules` list on a `value` entry (`allowedBy`), but narrowing it to `url-credentials` breaks `scripts/secret-scan.test.mjs`'s stale-entry test, which quotes each value entry under a secret-named key; and once the tracking lines describe the placeholder instead of quoting it, nothing needs the entry, so `staleEntries` would fail the scan if it stayed. Rule for tracking text: describe a secret-shaped literal, never reproduce it." Also note in one clause that `services/api/AGENTS.md` and the tzdata pin were checked against main and left unchanged.
  - Why: task items 2 and 3 ("otherwise record why not", "record the choice"); research §Alternatives A and B
  - Success: decision 16 exists in the W2 list and contains no literal
  - Validation: Phase 3 scan

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Install and stage: `npm ci`, `uv sync --project services/api`, then `git add -A` (every change including `.rpi-tracking`, the r3 research, this plan and the r3 changes log). Do not commit.
  - Why: task "Verification" (the scan reads tracked and staged files)
  - Success: `git status --short` shows no untracked file under `.rpi-tracking`
- [ ] Step 3.2: Run `node scripts/secret-scan.mjs`
  - Success: last line reports `0 findings`, no `stale` line, exit 0
- [ ] Step 3.3: Run `node --test scripts/secret-scan.test.mjs scripts/ci-workflow.test.mjs`
  - Success: all pass
- [ ] Step 3.4: Run `node scripts/check.mjs --full`
  - Success: exit 0 (needs Docker and the Bicep CLI; if either is absent, record the exact failing step, run `node scripts/check.mjs` and report both)
- [ ] Step 3.5: Negative control: with the changes staged, run `node -e` importing `scanText` from `scripts/secret-scan.mjs` on an in-memory line that forms the placeholder shape, and confirm one `url-credentials` finding. Build the line by string concatenation in the command so no artefact reproduces it.
  - Why: proves the scanner is not weakened (DECISIONS decision 15's negative control)
  - Success: one finding printed
- [ ] Step 3.6: Fix minor issues inline (wording that still matches a rule); anything beyond that, stop and record it in the changes log for Review.
- [ ] Step 3.7: Write the changes log with the provenance line, the step marks, and the scan's final line; it must describe, never quote. Stage it and rerun Step 3.2.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Committed-plus-staged tree scans clean — Command: `node scripts/secret-scan.mjs` — Traces to: task item 1, task "Verification"
- Scanner tests pass with three entries — Command: `node --test scripts/secret-scan.test.mjs` — Traces to: task item 2, research Q2
- Full check green on the rebased tree — Command: `node scripts/check.mjs --full` — Traces to: task "Verification"
- The placeholder no longer occurs in tracked or staged text — Command: `git grep -c --cached -F -e "://user:pass@"` returns nothing — Traces to: task item 3, research Q3

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The reworded lines still say what they said, minus the literal — How to verify: read the six reworded lines beside `git diff --cached` — Traces to: task item 1
- `services/api/AGENTS.md` reads correctly for this slice and dom-moment-draw — How to verify: read its Overview (line 5) and Boundaries/Commands sections — Traces to: task, research Q4
- DECISIONS 15 and 16 record the choice and the reason `rules` was not added — How to verify: read `docs/DECISIONS.md` W2 — Traces to: task items 2 and 3

## Testing

No behaviour changes, so no characterisation is added. The scanner's own tests (`scripts/secret-scan.test.mjs`) cover the allowlist shape and the stale-entry rule and run unchanged against the shorter list; the secret scan over the staged tree is the test of the rewording; `check.mjs --full` runs the full suite (pytest, mypy, ruff, mobile, compose smoke) to show the rebase is intact. Negative control: Step 3.5 shows the scan still flags the placeholder shape.

Why it was not caught: N/A - change task; the round-2 review caught it.

## Falsifiable Verification

- The committed-plus-staged tree has no secret-scan finding. Fails when: `node scripts/secret-scan.mjs` prints any `generic-assignment` or `url-credentials` line, or `N findings` with N above 0.
- No allowlist entry is stale. Fails when: the scan prints a `stale` line or exits 1 with no finding.
- The scanner is not weakened. Fails when: Step 3.5's in-memory placeholder line gives no `url-credentials` finding.
- The rest of the rebased tree is unaffected. Fails when: `node scripts/check.mjs --full` exits non-zero.

## Bug Class and Guard

N/A - change task: the class guard already exists (the committed-tree secret scan in `check.mjs`); this plan removes an exemption from it rather than adding one.

## Risks

- Implement's `writes` list may not include the round-1 plan or the r2/r3 research — Mitigation: fallback in Open Decisions (keep the entry, still reword the r2 lines 24 and 53 and the r3 line 59 if allowed, record why `rules` was not added).
- A reworded line still matches a rule — Mitigation: Step 3.2 runs after staging; Step 3.6 fixes wording.
- The round-3 review artefact quotes a literal and re-breaks the tree — Mitigation: the text rule at the top of this plan and DECISIONS 16; the review stage reruns the scan.
- `check.mjs --full` fails for environment reasons (Docker, Bicep CLI, a port held by another worktree's compose) — Mitigation: Step 3.4 records the failing step and runs `--fast`; DECISIONS decision 10 notes the shared compose port.

## Open Decisions (resolve before implementing)

- Who edits the prior tracking artefacts (round-1 plan :98, r2 research, r3 research :59) — Recommended: the round-3 implement stage, as the task assigns this rewording to round 3 and tracking text sits outside the review-seal fingerprint. Impact if deferred: if implement may not edit them, take research Alternative B: keep the fourth entry unchanged, reword only the lines implement may edit (at minimum r2 research 24 and 53), and record in DECISIONS 16 that `rules` was not added because narrowing breaks `scripts/secret-scan.test.mjs:176`.
- Keep or drop the allowlist entry (F-m2) — Recommended: drop (decided here, as the task leaves it open and research recommends it). Impact if deferred: none; the fallback above covers it.

## Out of Scope

- `services/api/cotraining/domain/` — Reason: task forbids it.
- `scripts/secret-scan.test.mjs` — Reason: outside this slice's ownership; no edit needed once the entry is dropped.
- `services/api/AGENTS.md` and the tzdata pin — Reason: both read correctly on the rebased tree (research Q4, Q5); change only if the full check fails.
- `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r2-changes.md` — Reason: round-2 record, scans clean.
- Per-worktree compose project and port; a `ZoneInfo` regression test — Reason: research Potential Next Research, not this round.
