<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-s2-ws-dep-r2 | agent: union-review:wp4-s2-ws-dep-r2 -->
# Review: union review of wave wf-wave-wp4-s2-ws-dep-r2 (one slice, wp4-s2-ws-dep-r2)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-s2-ws-dep-r2-plan.md` (in the slice worktree C:/dev/af-wt/wp4-s2-ws-dep-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-r2-changes.md` (in the slice worktree)
**Research:** `.rpi-tracking/research/2026-12-28/wp4-s2-ws-dep-r2-research.md` (in the slice worktree)
**Reviewed at commit:** 503c803242a39af836b0e9efe4a5c1ca58daeedf, slice staged; cotraining main is 557197c66af0bed27bc516a26c7fb4c5f3fbb505
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, wp4-s2-ws-dep-r2 (re-review round 2 of wp4-s2-ws-dep), so no two slices of this wave touch a file in common. The slice is staged on 503c803 in its worktree: websockets 15.0.1 in services/api/pyproject.toml and uv.lock, the uvicorn loopback test, services/api/AGENTS.md, S-2.md open question 5 and precondition 5, and one W9 section in docs/DECISIONS.md. The slice review (wp4-s2-ws-dep-r2-review.md) is Complete with one Minor, RT1, round 1 wording carried forward.

The integration edge this review found is with main, not with a sibling: main moved one commit past the slice base (557197c, wp8-forfeit-word), and that commit adds its own W9 section to docs/DECISIONS.md at the same point the slice inserts its section (after the wp6-pact-profile-streak section, before the David's decisions heading). The rebase at landing will stop on a textual conflict there. Both are pure additions with nothing in common, so keeping both blocks whole resolves it; see RT1 below. 557197c changes no other file the slice touches (apps/mobile, apps/web and DECISIONS only).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:768 | Main 557197c adds its wp8-forfeit-word W9 section at the same insertion point; the landing rebase conflicts there, resolved by keeping both blocks whole, main first.
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:777 | Item 6 says both earlier W9 sections are whole; after the rebase a third, wp8-forfeit-word, precedes it. True of the tree reviewed, not a defect.
- RT3 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:768 | STAGE-INPUT declares docs/decisions.md in lower case; the file is docs/DECISIONS.md, the same path on this Windows tree.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The seal may read the DECISIONS.md conflict resolution as integration-edit if the diff re-aligns the shared blank line between the two added sections (seen before when two slices add blocks to one file) — docs/DECISIONS.md:767 — Confidence: 60/100 — depends on how git aligns the hunk after the rebase; merge-slice.mjs reports it either way.

## Documented Deviations (not findings)

- The slice review's documented deviations stand: check.mjs ran four times in Implement, runs 1 to 3 failing on a cold jest cache and shared-Postgres role collisions outside the slice; the slice review's own check run was green.

## Outstanding (not findings)

- Rebase onto main 557197c at landing, keeping both W9 sections in docs/DECISIONS.md byte for byte (RT1), then merge-slice.mjs with review and union-review required. This is a client repository (cotraining): the fast-forward and any push are A10 actions David accepts.
- The slice review's RT1 (W8 decision 16 pointer) and RT2 (wheel-size range) wait for the next edit of the slice's DECISIONS section.
- The round 2 tracking files are untracked in the slice worktree; the main session adds them with the slice commit.

## Validation Re-run (if performed)

- `git -C C:/dev/af-wt/wp4-s2-ws-dep-r2 diff --cached --stat`: 13 files, 913 insertions, 4 deletions; code and docs as the slice review lists
- `git diff --stat 503c803 557197c`: apps/mobile InvitePreviewScreen.test.tsx and da.ts, apps/web copy.ts, docs/DECISIONS.md; only DECISIONS overlaps the slice
- `uv run --offline pytest tests/http/test_spike_s2_uvicorn.py -q` (services/api in the slice worktree): pass, 3 passed
- Headings in the slice's DECISIONS.md: 699 W8 hosted, 751 W9 minors, 762 W9 pact-profile-streak, 768 W9 ws-dep, 779 David's decisions; no conflict markers

Five checks over the union: plan coverage and validation as in the slice review (every step marked, check.mjs green on the staged tree); research fidelity, research commit equals the reviewed HEAD; conventions, one W9 heading per slice as main's sections do; scope, no file under apps, packages, infra or scripts/spikes is staged, so the slice does not touch what 557197c changed in apps.

## Follow-Up Work

### Deferred from scope (planned)

- None.

### Discovered during review (new)

- None beyond the landing note RT1.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
