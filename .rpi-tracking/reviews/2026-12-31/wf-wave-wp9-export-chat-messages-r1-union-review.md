<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-export-chat-messages-r1 | agent: union-review:wp9-export-chat-messages-r1 -->
# Review: union review of wave wf-wave-wp9-export-chat-messages-r1 (one slice, wp9-export-chat-messages-r1)

**Related plan:** C:/dev/af-wt/wp9-export-chat-messages-r1/.rpi-tracking/plans/2026-12-31/wp9-export-chat-messages-r1-plan.md
**Changes log:** C:/dev/af-wt/wp9-export-chat-messages-r1/.rpi-tracking/changes/2026-12-31/wp9-export-chat-messages-r1-changes.md
**Research:** C:/dev/af-wt/wp9-export-chat-messages-r1/.rpi-tracking/research/2026-12-31/wp9-export-chat-messages-r1-research.md
**Slice review:** C:/dev/af-wt/wp9-export-chat-messages-r1/.rpi-tracking/reviews/2026-12-31/wp9-export-chat-messages-r1-review.md (Complete, 0 critical, 0 major, 3 minor)
**Reviewed at commit:** c34951fb5759bfe3067e985c086f80cc5ae60ee6 (slice HEAD with round 0 and round 1 staged, uncommitted; repository cotraining); cotraining main is now 6b10addcf09691d76030a4664f565be542e6889f
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, so there is no second slice to integrate with inside the wave. The integration surface that remains is the slice against main, which moved since the slice's base (c34951f to 6b10add: W13a wp4b-mobile-chat, cdb1de0). Main's change touches apps/mobile, docs/DECISIONS.md and the tracking directory only; the slice touches services/api and docs/DECISIONS.md. The one shared file is docs/DECISIONS.md, where both add a new section at the same anchor (after W12a item 13, before the David's decisions heading). That is a textual conflict on rebase, resolved by keeping both sections; it is a doc and outside the seal's fingerprint. No code, contract, migration or dependency is shared. Two notes, no reported findings.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50-79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Notes (NOTE rows in Review team, not work items):

- **RT1:** docs/DECISIONS.md conflicts with main's W13a section on rebase — docs/DECISIONS.md:1092 — Confidence: 95/100
  - Why: union check. Main 6b10add inserts "## W13a decisions (slice wp4b-mobile-chat, 2026-12-31)" directly after W12a item 13 (main's docs/DECISIONS.md:1092); the slice inserts "## W12n decisions (slice wp9-export-chat-messages, 2026-12-31)" at the same line. Two insertions at one anchor conflict in git. Neither section refers to the other; W13a states no API, contract or dependency change.
  - Recommended action: at landing, resolve keep-both (W13a first, as main has it, then W12n), each section byte for byte. docs are left out of the seal, so the seals still hold.
- **RT2:** the wave's declared list names docs/decisions.md; the file is docs/DECISIONS.md — Confidence: 90/100
  - Why: STAGE-INPUT slices[0].declared spells the path in lower case; the slice changes docs/DECISIONS.md (git diff --cached). It reads the same on Windows, not in a case-sensitive comparison. The declared list also names round 1's four files only; round 0's builder.py, test_export_builder.py and services/api/AGENTS.md are staged in the same worktree and reviewed in the slice review's team.
  - Recommended action: none in the slice; noted for the landing check.

## Review team

Posture: union
Findings log: written

The union review ran alone: no team members. Both rows are the lead's.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1092 | Main W13a and the slice add a DECISIONS section at the same anchor, so a rebase conflicts; resolve keep-both, docs are outside the seal
- RT2 | NOTE | confirmed | - | af-reviewer | lead | - | The wave declared list spells docs/decisions.md in lower case while the slice changes docs/DECISIONS.md; same file on Windows only

## Union checks

1. **What the slices change in common.** One slice: nothing inside the wave. Against main since the slice base: `git -C C:/dev/cotraining diff --name-only c34951f main` lists apps/mobile, docs/DECISIONS.md and main's .rpi-tracking files; the slice (`git -C C:/dev/af-wt/wp9-export-chat-messages-r1 diff --cached --stat c34951f`) lists docs/DECISIONS.md, services/api/AGENTS.md, adapters/db/export.py, app/export/builder.py and three test files. Shared: docs/DECISIONS.md only (RT1).
2. **Semantic interaction.** Main's mobile chat (W13a) reads and writes the chat API's message and reaction kinds only (W13a items 1 and 4); the slice's export reads exactly those two kinds (`export.py` chat_message and chat_reaction groups, `WHERE kind = 'message'` and `kind = 'reaction'`). Nothing in W13a adds a timeline kind, a mapped table or a contract, so the export coverage guard and the chat export hold on the merged tree.
3. **Slice review.** Complete with a team (fidelity aligned, zero-context, second opinions A and B, test lens); its three Minors are optional hardening (RT3, RT5, RT10 there). RT1 of the carried union review (snap_moments with no registry entry) is fixed: `NOT_EXPORTED["snap_moments"]` with a VERIFY David reason, and the negative controls now assert only the gap they plant.
4. **Plan, research and scope.** Research commit c34951f equals the slice HEAD. The four round-1 files match the plan; no migration (the head stays 0015), no grant, no dependency, nothing under apps, infra or scripts/spikes.

## Lower-confidence notes (below report threshold)

None.

## Documented Deviations (not findings)

- As in the slice review: characterisation ran after Step 1.1 by temporarily removing the entry; W12n item 5 says "the last five"; the coverage section comment is padded to 100 columns (changes log, Additional or Deviating Changes).

## Outstanding (not findings)

- David accepts snap_moments as NOT_EXPORTED with the named follow-up, and planned_minutes in planning.json (W12n items 5 and 7) — pending human verification.
- Round-0 VERIFY items (W12n items 2, 3 and 5) still stand.
- The slice is staged, not committed; landing (commit, rebase onto main 6b10add with the RT1 keep-both resolution, merge-slice check, fast-forward) is David's, an A10 action on a client repository.

## Validation Re-run (if performed)

- `uv run pytest tests/test_export_coverage.py tests/app/test_export_builder.py -q` (services/api, slice worktree) — pass, 12 passed.
- `git -C C:/dev/cotraining diff --name-only c34951f main` — no services/api, packages or infra path; docs/DECISIONS.md the only shared file.
- The database suites were not re-run here; the slice review ran them with COTRAINING_REQUIRE_DB=1 (17 passed) and the implementer's `node scripts/check.mjs` exited 0. Main's change touches no Python file, so the merged tree's API tests equal the slice's.

## Follow-Up Work

### Deferred from scope (planned)

- Export an ended session's snap moments without fire_at once the moment job writes them (revision 0016 or later) — Source: W12n item 5.
- A column-level export guard — Source: research Potential Next Research.

### Discovered during review (new)

- None beyond the slice review's.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
