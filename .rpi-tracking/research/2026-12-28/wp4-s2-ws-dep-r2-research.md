<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-s2-ws-dep-r2 | agent: research:wp4-s2-ws-dep-r2 -->
# Research: wp4-s2-ws-dep re-review round 2 (integration check after the rebase onto main)

**Commit:** 503c803242a39af836b0e9efe4a5c1ca58daeedf
**Branch:** run/wp4-s2-ws-dep-r2
**Repo:** wp4-s2-ws-dep-r2 (worktree of cotraining)
**Date:** 2026-12-28

Round 1 of slice `wp4-s2-ws-dep` read Complete. Landing it conflicted with main in `docs/DECISIONS.md` and `docs/spikes/S-2.md`, and the conflicts were resolved by keeping both sides. The seal refuses an integration edit, so this round confirms the resolution is correct and loses nothing. Round 1's review is `.rpi-tracking/reviews/2026-12-28/wp4-s2-ws-dep-review.md` (Complete, 0 critical; its line 112 says to keep both sides of the 600ee3f rebase). The staged tree is read through `git diff --cached` against HEAD 503c803, which is main.

## Scope and Success Criteria

- Scope: the staged slice against main (503c803, holding 600ee3f and the pact-profile slice). In: S-2.md preconditions 4 and 5 and open-question line 5; the DECISIONS sections; text lost anywhere. Out: apps/, packages/, infra/, scripts/spikes/ (untouched), any deploy, az, gh or eas call, and the network.
- Assumptions: this stage writes only its research artefact (no Edit tool, `writes` lists only this path), so the one-line round 2 record in the slice's DECISIONS section is left for the next stage, stated in Open Decisions.
- Success criteria:
  - each integration claim in the task is confirmed or refuted by a diff citation;
  - the verification commands' state is recorded exactly.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-s2-ws-dep --repo <worktree> --term websockets==15.0.1 --term test_spike_s2_uvicorn` exited with 22 hits. They are one pickaxe hit (7b7266a, slice wp4-spike-s2-hosted, which recorded the dependency as deferred) and its `.rpi-tracking` files in HEAD and in other worktrees (the same slice's tracking files, copies of the same history): related, not the same change. No `test_spike_s2_uvicorn` hit and no `wp4-s2-ws-dep` branch or main commit. This slice is the staged round 1 plus this round.
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - the claims the task rests on are verified under Evidence: main's precondition 4 is unchanged in the staged tree (the staged diff of S-2.md has no hunk at line 38), precondition 5 and open question 5 are this slice's, and the DECISIONS diff is a pure 10-line addition.

## Research Questions

- Is precondition 4 in S-2.md main's text (600ee3f), and precondition 5 this slice's? Yes (Evidence 1, 2).
- Are the DECISIONS sections both whole and in order? Yes (Evidence 3).
- Does open question 5 agree with precondition 5? Yes (Evidence 4).
- Was any other text lost? No (Evidence 5).
- Do the verification commands pass? The new uvicorn test passes. `node scripts/check.mjs` exits 1 in this worktree on an environmental step only (Evidence 6).

## Selected Approach

Confirm the integration, change no source, and add nothing but the round 2 line in the slice's DECISIONS section.

**Rationale:** the staged diff against main shows exactly the round 1 changes and no hunk touching main's text, so there is no integration defect to fix. A change that is not needed would be a new integration edit the seal would refuse.

**Pattern reference:** `docs/DECISIONS.md:768-776` (the slice's own section, one `W9 decisions` heading per slice).

**Implementation impact (preview, not a plan):**

- `docs/DECISIONS.md`: append one line to the numbered list of "W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)": "6. Round 2 (re-review after the rebase onto 600ee3f and 503c803): the integration was read and holds; both preconditions and both W9 sections kept, nothing lost."
- Nothing else.

## Evidence

### Codebase

1. `docs/spikes/S-2.md:38` (precondition 4) - identical to main's: `git diff --cached docs/spikes/S-2.md` has exactly two hunks, at open question 5 (line 31) and precondition 5 (line 39), and none at line 38. Main's line 38 is the 600ee3f text (foreign-execution checks, "`jobs` refuses to start while the job has a running execution"), and the staged line 38 carries the same, ending "This precondition is what prevents all three."
2. `docs/spikes/S-2.md:39` (precondition 5) - the slice's text: `wp4-s2-ws-dep` (W9) locked `websockets==15.0.1` in `services/api/pyproject.toml` and `services/api/uv.lock`, the loopback test file, 403 with the flag off, and the image-built-before-it warning. It replaces main's "the image has neither today ... could not lock offline" text, which the lock makes false. Preconditions 1-3 and 6 are unchanged from main.
3. `docs/DECISIONS.md:762-776` - `git diff --cached docs/DECISIONS.md` is one hunk of 10 added lines and no deletion. The order is `W9 decisions (slice wp4-spike-s2-minors)` at 751, `W9 decisions (slice wp6-pact-profile-streak)` at 762 (its item 1 intact), the slice's `W9 decisions (slice wp4-s2-ws-dep)` at 768 (five numbered items, 770-774), then `David's decisions` at 778. Both main sections are whole and the slice's section sits after them.
4. `docs/spikes/S-2.md:31` (open question 5) - "The `websockets` dependency (precondition 5 below): settled, locked by slice `wp4-s2-ws-dep`." It agrees with precondition 5, which says the same dependency is locked.
5. Nothing else was lost: `git diff --cached --numstat` shows 4 deletions in all: 2 in S-2.md (lines 31, 39) and 2 in `services/api/AGENTS.md` (the Stack row naming `websockets`, and the line beside it); `pyproject.toml` +1, `uv.lock` +22, DECISIONS +10 and the test file +92 delete nothing.
6. Verification, run today in this worktree:
   - `uv run --offline pytest tests/http/test_spike_s2_uvicorn.py -q` (from `services/api`): 3 passed.
   - `node scripts/check.mjs`: pytest ok (1866 passed in 214.61 s), scan clean, then `contracts: check failed: openapi-typescript is not installed: run npm ci at the repository root`, exit 1. The failing step is the root `node_modules` missing in this fresh worktree, not the slice: the slice touches no `apps/`, `packages/` or contract file. `npm ci` needs the registry, which this stage's bounds forbid, so it was not run. Round 1's review (line 52) records the same command at exit 0 with the dependencies installed.

### External

- None: no network call.

### Conventions Observed

- One `W9 decisions (slice <slug>, <date>)` section per slice, numbered items - `docs/DECISIONS.md:751, 762, 768`.
- A rebase conflict where both sides append is resolved by keeping both, in the order the sections landed - review line 112.

## Alternatives Evaluated

### Alternative A: re-resolve the conflicts differently

- Summary: rewrite precondition 4 or merge the two DECISIONS sections.
- Pros: none found.
- Cons: a changed line is an integration edit the seal refuses.
- Rejected because: Evidence 1 and 3 show both sides are intact.

### Alternative B: fix check.mjs's contracts step here

- Summary: run `npm ci`.
- Pros: gets check.mjs to exit 0 here.
- Cons: needs the network, outside D6's bounds.
- Rejected because: the failure is the missing install, not the slice (Evidence 6); the main session, with its node_modules, can run it.

## Open Decisions for the User

- Round 2 line - the DECISIONS line is not written by this stage (read-only artefact scope); the next stage adds it as in Implementation impact. Recommendation: add it as the 6th item.
- check.mjs exit 0 - needs `npm ci` at the repository root in a session with the registry (or the main checkout's node_modules). Recommendation: run it there before landing; no code change is expected.

## Potential Next Research

- None.
