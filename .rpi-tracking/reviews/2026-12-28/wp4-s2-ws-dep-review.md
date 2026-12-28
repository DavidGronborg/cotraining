<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-s2-ws-dep | agent: review:wp4-s2-ws-dep -->
# Review: wp4-s2-ws-dep (lock websockets 15.0.1, prove a real uvicorn upgrade)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-s2-ws-dep-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp4-s2-ws-dep-research.md`
**Reviewed at commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14 (run/wp4-s2-ws-dep, slice staged and uncommitted, worktree C:/dev/af-wt/wp4-s2-ws-dep of C:/dev/cotraining)
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

The slice does what the task asks. David's lock change is carried byte for byte. The new loopback test starts a real uvicorn and proves both the echo and the 403 refusal. The docs and the DECISIONS section match the diff. The changes log left one verification gap: check.mjs never went green because of the shared-Postgres contention. That gap is now closed. The review re-ran `node scripts/check.mjs` with the slice staged, and it exited 0 (see Validation Re-run).

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) have their own section below.

### Critical

- None.

### Major

- None.

### Minor

- **F-m1 (RT13):** The no-library guard reads `uvicorn.Config.ws_protocol_class`, which uvicorn sets only inside `Config.load()` (`.venv/Lib/site-packages/uvicorn/config.py:507-540`) and does not document as public. A uvicorn upgrade could rename it. The assertion would then fail with an AttributeError rather than pass silently, so a break would be loud. Evidence: `services/api/tests/http/test_spike_s2_uvicorn.py:68`. Confidence: 85/100.
  - Why: second opinion B, fact-checked by the lead against uvicorn 0.58's config.py.
  - Recommended action: none required. Optionally, add a comment that names the dependency on uvicorn internals.
- **F-m2 (RT3):** The team's file set left out `services/api/pyproject.toml` and `services/api/uv.lock`, the two files that actually change the image. Evidence: `docs/DECISIONS.md:755`. Confidence: 90/100.
  - Why: the zero-context reviewer pointed it out, and STAGE-INPUT `team.files` confirms it. The lead closed the gap. Both diffs were read: one dependency line and one `websockets` package block with cp312 wheels and the matching `requires-dist` entry. `git hash-object` gives `8b4929e8...` and `0ba43d6f...`, equal to STAGE-INPUT `since.dirty`. `uv lock --check --offline` resolves 46 packages. The review seal fingerprints every path changed from the merge-base, so it covers both files.
  - Recommended action: no slice change. This is a gap in team coverage, recorded for the workflow, and it does not count against the slice.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Fidelity marked one requirement unmet: check.mjs exits 0 with the slice staged. The lead re-verified it, and it is now met. The re-run exited 0 with 1866 pytest passed, tests/db included. The fidelity verdict stays aligned. No member raised a BLOCK.

- RT1 | NOTE | dismissed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-changes.md:63 | Gap closed: the lead re-ran check.mjs with the slice staged on a quiet Postgres and it exited 0, all 18 steps, 1866 pytest passed
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/http/test_spike_s2_uvicorn.py:55 | Flag and app are read at connect time so monkeypatch after server start works; the protocol-class assertion separates a missing server library from a client failure
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:755 | pyproject and uv.lock were outside the team file set; the lead reviewed both diffs and hashes and the seal fingerprints them; no slice change
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/http/test_spike_s2_uvicorn.py:18 | Top-level client import means an uninstalled library fails at collection, before the NO_LIBRARY message; control B shows exactly that
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/http/test_spike_s2_uvicorn.py:66 | The test asserts only a non-None protocol class, not the sansio class DECISIONS item 2 names; pinning the name would catch a uvicorn change
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/http/test_spike_s2_uvicorn.py:78 | The refusal test lacks the protocol-class assertion, so without a library it fails on 404 not 403, as negative control A recorded
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/http/test_spike_s2_uvicorn.py:43 | uvicorn exits via sys.exit on a startup failure (server.py:119), so the early-stop guard would not see a bind error; unlikely on port 0
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/http/test_spike_s2_uvicorn.py:65 | Tests depend on the route reading the flag per connection; a one-line comment would guard a later refactor that caches it at start-up
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_spike_s2_uvicorn.py:63 | The library assertion would also pass with wsproto; harmless while the lock holds only websockets
- RT10 | NOTE | dismissed | - | af-reviewer | test | services/api/tests/http/test_spike_s2_uvicorn.py:1 | Verification gap closed: the lead re-ran check.mjs and it exited 0 with tests/db green
- RT11 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | services/api/tests/http/test_spike_s2_uvicorn.py:62 | Claim that only the flag-on test carries the negative control fails its fact-check: control A shows the refusal tests also fail, on 404
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:758 | The wheel size and protocol claims hold: the lock lists the x86_64 manylinux wheel at 182523 bytes, and the import check printed WebSocketsSansIOProtocol
- RT13 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/http/test_spike_s2_uvicorn.py:68 | The guard reads the ws_protocol_class attribute that uvicorn Config.load sets internally; a uvicorn bump could rename it, though the failure would be loud
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:755 | The test builds its own Config; the lead checked that entrypoints.py:37-43 passes no ws override, so the default auto choice matches production
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/http/test_spike_s2_uvicorn.py:79 | The flag is set after server start; it works because spike.py:19-21 reads the environment per connection
- RT16 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:756 | necessity: merging the two refusal cases fails its fact-check; the cited line is DECISIONS item 2, and unset and off are distinct inputs the task names

Fact-checks: RT11 is dismissed because changes-log negative control A records `assert 404 == 403` for both refusal tests. RT16 is dismissed because the citation does not show what it claims, and the two parameters cover the production default (unset) and the explicit off. RT1 and RT10 are dismissed because the lead's re-run closed the gap they described.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: kept for the record, not filed as findings. Anything below 50 is left out.

- If several W9 slices land, the rebase onto main 600ee3f has to keep both sides: two W9 sections before `## David's decisions` in DECISIONS.md, plus main's precondition 4 next to this slice's precondition 5 in S-2.md. Evidence: `docs/DECISIONS.md:751`. Confidence: 70/100. The plan's Risks section names this; it is for the integrator, not a defect.

## Documented Deviations (not findings)

- `npm ci --offline` ran in the worktree, writing only the gitignored `node_modules`. Rationale: check.mjs's contracts and mobile steps need it, and CLAUDE.md names it as the install step (changes log, Additional or Deviating Changes).
- Negative control A showed the refusal tests also fail without a library (404). That is stronger than the plan expected, and no code changed because of it.
- S-2.md open question 5 (line 31) was touched as well as precondition 5. Rationale: plan OD-2. Without it, the runbook would ask David a question this slice already answers.

## Outstanding (not findings)

- Step 4.1 was marked `[?]` with a documented blocker (shared-Postgres `ct_owner` contention). The review's re-run cleared it: check.mjs exits 0.
- Manual: the hosted `ws` rows of S-2 no longer read open-failed. This needs David's networked S-2 run on an image built after this slice lands.
- Manual: the docs read true. The lead read S-2.md lines 31 and 39, the AGENTS.md Stack row and Overview clause, and the DECISIONS section against the diff, and they agree. David's own reading is still his to give.

## Validation Re-run (if performed)

- `git hash-object services/api/pyproject.toml services/api/uv.lock`: pass. The hashes are `8b4929e82ad634aa3187840e01d6dd2308986dd2` and `0ba43d6fd2c1879a3a8f6fd2144c0c95abdc925e`, equal to STAGE-INPUT.
- `uv lock --check --project services/api --offline`: pass (`Resolved 46 packages`).
- `uv run --directory services/api --frozen --offline pytest tests/http/test_spike_s2.py tests/http/test_spike_s2_uvicorn.py -q`: pass (all dots, 100%).
- `node scripts/check.mjs` with the slice staged (21:09 to 21:14 UTC): pass, exit 0, `all 18 steps ok (--fast)`. The steps covered the secret scan, scripts test, infra verify, uv sync, ruff, format and mypy, then pytest (`1866 passed`, tests/db included, with no XX000), scan, contracts, the mobile steps and the web steps.
- The negative controls were not re-run here. The changes log records both, A at line 75 and B at line 76, with commands and results, and the lock hashes still match after B.

## Follow-Up Work

### Deferred from scope (planned)

- Tuning uvicorn's WebSocket ping settings for the 2 h hold. Source: research, Potential Next Research, and DECISIONS W9 item 5. The hosted ws run measures the defaults first.

### Discovered during review (new)

- Optional hardening of the test: add the protocol-class assertion to the refusal test, pin the class name, and comment on the per-connection flag read (RT5, RT6, RT8). Reason: the team notes. Severity: minor.
- The workflow's team file set left out the lock files (RT3). Reason: the diffstat member's file list does not carry pyproject.toml and uv.lock. Severity: minor. This is a platform follow-up, not this slice's.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge. First clear the items under "Outstanding": David's networked S-2 run and his reading of the docs. On landing, keep both sides of the 600ee3f rebase.
