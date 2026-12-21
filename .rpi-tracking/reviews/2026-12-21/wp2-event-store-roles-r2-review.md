<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: review:wp2-event-store-roles-r2 -->
# Review: wp2-event-store-roles round 2 (clear the secret-scan hits, add tzdata)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md`
**Reviewed at commit:** fee94a15907907d6ec8be688ace089e903666dae (HEAD, with the round-2 work staged, not committed)
**Review date:** 2026-12-21

## Overall Status

⚠️ Needs Rework

- Critical: 1
- Major: 1
- Minor: 2

The source changes are right: the constant rename clears the hit in revision 0001, the tzdata pin agrees across `pyproject.toml` and `uv.lock`, and the staged tree scans clean (exit 0, 0 findings, re-run by this review). One defect stands: this round's own research artefact fails the secret scan once it is committed. The merge recipe commits the slice with its `.rpi-tracking/`, so the round's stated goal (the committed tree passes `check.mjs` step 1) is not yet met. The fix is two lines of wording in a file only the research phase may write.

Repository rules applied: the worktree is the external repository `C:/dev/cotraining`. Its `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md` give the checks. The rpi skills, `SKILLS.lock.json` and `scripts/findings-log.mjs` were read from the platform repository.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- **F-C1 (RT1):** The round-2 research artefact fails the secret scan once committed. Evidence: `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md:24` and `:53`. Confidence: 100/100
  - Why: check #4 (validation evidence), raised by the test lens and verified by the lead. Lines 24 and 53 quote the round-1 constant's full assignment line. I staged that file and the r2 plan into a scratch copy of the index (`GIT_INDEX_FILE`; the real index was not touched) and ran `node scripts/secret-scan.mjs`. It exited 1 with 4 findings, all `generic-assignment`, at research lines 24 and 53, each reported once from the work tree and once from the staged blob. The r2 plan scans clean. The implementer recorded this as a blocker, because the research path was forbidden to the implement stage.
  - Recommended action: reword research lines 24 and 53 so they name the constant by its identifier only and never quote the assignment with its value. Line 86 names the old identifier without an assignment and does not match. Then re-run `node scripts/secret-scan.mjs` with the research and plan staged. Only the research phase may write that file.

### Major

- **F-M1 (RT2, RT3):** The same defect as F-C1, raised as REQUEST_CHANGES by the fidelity check and by second opinion A. Evidence: `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md:24`. Confidence: 100/100
  - Why: the same scratch-index scan as F-C1.
  - Recommended action: as F-C1. Fixing F-C1 closes this.

### Minor

- **F-m1 (RT4):** The new `value` allowlist entry has no `rules` list. Evidence: `scripts/secret-scan.mjs:72`. Confidence: 90/100
  - What it does: `allowedBy` (`scripts/secret-scan.mjs:100-107`) applies a value entry without `rules` to every rule. A generic-assignment hit whose matched text contains the placeholder is therefore hidden as well as the url-credentials hit.
  - Why it is this way: the changes log gives the reason, and it holds. `scripts/secret-scan.test.mjs:176` quotes every value entry under a secret-named key, so `rules: ['url-credentials']` would leave a generic-assignment finding in that end-to-end test.
  - Recommended action: either accept the entry as it is (it is narrow in practice, with no host and no credential) or narrow it and adapt the test line. The test file is outside this slice's ownership, so a decision is needed before changing it.
- **F-m2 (RT5):** An option, not a verdict: the allowlist entry is needed only because the committed round-1 plan quotes the placeholder. Evidence: `scripts/secret-scan.mjs:68`. Confidence: 85/100
  - Why: the entry is global, not tied to a path. Rewording the round-1 plan would avoid widening the scan. That plan was committed and was forbidden to the implement stage, so the entry is a reasonable route, and it is recorded as DECISIONS W2 decision 15.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

The lead verified the one BLOCK (RT1) against its cited line with a scratch-index scan: confirmed. The lead fact-checked the second-opinion claims. The uv.lock tzdata block sits at line 582, one line below the cited 581: confirmed. `uv lock --check` resolves: confirmed by re-run. No other reference to the old name exists: confirmed by grep. Ruff does not flag the new name: `uv run ruff check alembic` passes. The image takes its dependencies from uv.lock: confirmed at `services/worker/Dockerfile:23-27`. No second-opinion claim was dismissed.

- RT1 | BLOCK | confirmed | - | af-reviewer | test | .rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md:24 | Round-2 research quotes the round-1 constant assignment at lines 24 and 53; staged in a scratch index the secret scan exits 1 with generic-assignment hits, so check step 1 fails on commit
- RT2 | REQUEST_CHANGES | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md:24 | Untracked round-2 research quotes the old constant assignment at lines 24 and 53, so the scan reports generic-assignment hits once it is committed
- RT3 | REQUEST_CHANGES | confirmed | - | af-crosscheck | second-opinion-a | .rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md:24 | Once committed the research file fails the secret scan at lines 24 and 53, so check step 1 fails; reword the quotes before the commit
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:72 | The new value allowlist entry has no rules list, so it also hides a generic-assignment hit that contains the placeholder; narrowing it needs the scanner end-to-end test adapted
- RT5 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:68 | necessity: the global value entry exists only because round-1 logs quote the placeholder; rewording those logs would avoid widening the scan
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/pyproject.toml:12 | Nothing in this diff uses tzdata; zoneinfo prefers a system zone database where one exists, and an exact pin needs a bump cadence
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:38 | The renamed constant duplicates the roles adapter constant by value; acceptable for a self-contained migration, but the copies can drift
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:72 | No test pins the new allowlist entry or the negative control; the stale-entry check guards the entry if the logs stop matching
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/pyproject.toml:12 | The tzdata pin is verified only by a manual zoneinfo command in the changes log; a zone-key test is left to dom-time-rules
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/alembic/versions/0001_domain_events.py:38 | The negative control for the rename is a manual swap recorded in the changes log, not a regression test
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:72 | The allowlist entry is a value match with a reason, as the task permits; the round-1 plan could not be reworded from this stage
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/uv.lock:581 | The tzdata 2026.6 lock entry matches the pyproject pin and requires-dist, and no other package moved
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0001_domain_events.py:38 | The rename is consistent with its use at line 93 and with the roles adapter; no other reference to the old name remains
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0001_domain_events.py:93 | The environment variable name is unchanged and matches the roles adapter; ruff does not flag the new name (lead re-ran it)
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/pyproject.toml:12 | The tzdata pin agrees across pyproject and uv.lock, and the image takes its dependencies from uv.lock, so no Dockerfile change is needed

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- Plan Step 3.1 was done by another route: a `value` allowlist entry instead of rewording the round-1 plan. Rationale: `.rpi-tracking/plans/**` was forbidden to the implement stage, and the task allows an allowlist entry when it carries its reason (changes log §Additional or Deviating Changes; DECISIONS W2 decision 15).
- Added Step 4.5: DECISIONS W2 decision 15 records the rename and the allowlist entry. Rationale: the scan's allowlist convention needs each entry's reason recorded.

## Outstanding (not findings)

- Plan Step 3.2 is `[?]`: the research artefact could not be reworded from the implement stage (changes log §Blockers). F-C1 tracks the work.
- Manual checks pending a human (changes log §Manual verification): DECISIONS items 14 and 15 read in the W2 section's style, and the allowlist entry is narrow enough.
- The image needs a rebuild to carry tzdata (changes log §Release Summary).

## Validation Re-run (if performed)

- `node scripts/secret-scan.mjs` on the real index (round-2 work staged, r2 research and plan untracked): pass, 174 files, 0 findings, exit 0.
- `node scripts/secret-scan.mjs` on a scratch copy of the index with the r2 research and plan also staged: fail, exit 1, 4 findings, all `generic-assignment` at research lines 24 and 53.
- `uv lock --check --project services/api`: pass, 39 packages resolved.
- `uv run ruff check alembic` (in `services/api`): pass.
- `node scripts/check.mjs --full` was not re-run here. The changes log reports all 16 steps ok with the work staged.

## Follow-Up Work

### Deferred from scope (planned)

- A test that a zone key resolves without a system zone database belongs to dom-time-rules. Source: DECISIONS W2 decision 14.

### Discovered during review (new)

- A tracking artefact that quotes a scanned pattern fails the repo's secret scan once it is committed. Research and plan stages in this repo should name scan-matching identifiers without their assignment, and run `scanText` on their own artefact. Reason: this defect, and the round-1 plan's placeholder before it. Severity: minor.

## Iteration Path

- ⚠️ Needs Rework, findings indicate research was incomplete → `/clear`, then `/rpi-research wp2-event-store-roles-r2`. Only the research phase may reword lines 24 and 53 of its artefact. The source changes need no further rework.
