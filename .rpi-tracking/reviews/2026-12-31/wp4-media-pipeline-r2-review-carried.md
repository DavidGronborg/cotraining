<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r2 | agent: review:wp4-media-pipeline-r2 -->
# Review: wp4-media-pipeline-r2 (integration round 2 of the media pipeline on main 9d8cb16)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-media-pipeline-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-media-pipeline-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-media-pipeline-r2-research.md`
**Reviewed at commit:** 9d8cb16d86e63f5e49c59c197b3bf423848cb837 (the slice staged, uncommitted, in worktree C:/dev/af-wt/wp4-media-pipeline-r2 of C:/dev/cotraining)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The five hand-made merge resolutions hold, both carried Minors (F-m1, F-m2) are fixed, and round 2 is recorded in one line (DECISIONS W14a item 21). The implementer found one semantic integration break that the textual merge did not show. Main's W15a camera Start requires consent, so the shared test helper `camera_live` broke 52 media tests. The fix is test-only: the helper now passes main's synthetic consent fixture. That fix is a documented deviation, and I confirm it is the right integration. No production behaviour depends on it. I re-ran `node scripts/check.mjs` myself, and it exited 0 on the first attempt with no retry (Validation Re-run). Skill texts loaded: rpi-review v1.0.8 | 1e94c1dec59a, and rpi-conventions v1.1.13 | 67c025802547. The platform copy and the preloaded copy carry the same header, and both match SKILLS.lock.json.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Five checks:

1. **Plan coverage.** Every step from 1.1 to 4.4 is marked `[x]` in the changes log's `## Plan step status`. Each step maps to a listed file or to recorded command output. Step 2.7 was added and carries a deviation entry.
2. **Research fidelity.** The research commit equals the review commit, 9d8cb16, so no citation can have drifted. I spot-checked these citations, and each resolves: `composition.py:71-81` (the port import is the union of nine names), `test_settings.py:177` (119), `services/api/AGENTS.md:30-31`, `jobs/media.py:87-88` (the else arm), and `adapters/db/erasure.py:139-141` (completion only marks snap rows `erased` and clears blob names, which is the premise F-m1 corrects). The F-m2 test follows the cited pattern (`test_media_job.py:184-215`, the `_capped` helper).
3. **Convention compliance.** `ruff check` and `ruff format --check` are clean over `cotraining` and `tests`. Synthetic data only: the consent `s1-1`/`en` and the error text "synthetic storage outage".
4. **Validation evidence.** The changes log records `check.mjs` exit 0 on retry 2 of 12. Both earlier failures were `tests/db` cluster-role contention or machine load, and the log notes each retry. The task lists XX000 on `ct_owner` as a retryable failure. Run 1's failure was SQLSTATE 42501 on the same `ct_owner` role, plus a WinError 10055, so it was not literally on that list. The implementer said so, and the tests passed alone. My own re-run passed on the first attempt, which settles it. The negative control for the new test is recorded: with `rewake = 0` the test fails (`[0, 0] != [0, 30]`), and the restore leaves an empty diff.
5. **Scope discipline.** This round changes 5 files: one docs file, comments in `erasure/commands.py`, and three test files. There is no edit under `apps/` or `scripts/spikes/`, no dependency change (`pyproject.toml` and `uv.lock` are round 1's), no change to migration 0016 (still on 0015), and `apiMinReplicas` stays 0. `scripts/secret-scan.mjs` has no diff from main, because main already carries the single merged `ACCESS_TOKEN_ENV` entry (`:93`).

Merge resolutions checked first, as the task asks:

- No conflict markers remain in any non-markdown file (`git grep`).
- `docs/DECISIONS.md` keeps W15a, W14d, W14c, W14b and W14a.
- `services/api/AGENTS.md:30` keeps sign-in's auth line with its two EmailSenders, and `:31` keeps the media pipeline's azure line.
- `composition.py` imports the union.
- `test_composition.py` holds 16 test functions with no duplicate name, the sign-in sender tests and the storage section are both whole, and both sections' imports are present at `:17-33`.
- `test_settings.py` asserts 119, and its comment sums 103 + 5 + 1 + 10.
- `secret-scan.mjs` has one `ACCESS_TOKEN_ENV` entry with one reason.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always), ran; its lensFiles list was empty because the lens globs match no Python test file (platform issue RT50 from round 1), so the member read the round 2 test edits directly and found nothing; I covered the lens myself too (the new test has a negative control, data is synthetic, no network). security dropped (no critical path).
Findings log: written

No member raised a BLOCK. I fact-checked every member's claim against the code. Seven hold as NOTEs. One claim fails its fact-check: RT4 says the DECISIONS items are out of order. Items 19 and 20 are in chronological order: item 19 is the original slice's rework round 2, and item 20 is the later integration round r1 on the W14c base. The blank line between items is the form those items already use. That row is dismissed.

- RT1 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/commands.py:143 | A raising second erase is logged by exception class only with no correlation id; deliberate, no personal data in logs, but an operator cannot reconcile it by hand
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/commands.py:140 | necessity: the second erase also runs on the already-open and concurrent-insert answers, costing two more storage enumerations; harmless and asserted by the four-call test
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_erasure_commands.py:89 | The journaled test patches commit on the unit instance, so it proves order only while run_command commits through that attribute; it passes today
- RT4 | NOTE | dismissed | - | af-reviewer | zero-context | docs/DECISIONS.md:1218 | necessity: claimed items 19 to 21 read out of chronological order; they do not, item 19 is the original rework round 2 and item 20 the later r1 integration round
- RT5 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/commands.py:142 | The second erase catches Exception only, so a cancellation after the commit propagates; matches the documented best-effort residual of item 20
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:93 | One ACCESS_TOKEN_ENV allowlist entry with one merged reason and no duplicate; main already carries it, so the slice has no diff there
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/commands.py:137 | The concurrent-insert path also runs the second erase; only call-count tests cover it and none orders it against the winner commit
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/app/snaps_support.py:109 | The camera_live helper now passes the synthetic consent W15a camera Start requires; test-only and in scope, recorded as Step 2.7
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | - | The fidelity check did not run check.mjs; the lead re-ran it and it exited 0 with all 18 steps ok on the first attempt

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The DECISIONS item 20 correction calls its source "round 2 review, F-m1", but F-m1 comes from the round 1 review (wp4-media-pipeline-r1), which this round 2 fixes — docs/DECISIONS.md:1221 — Confidence: 55/100 — the label can also be read as the round that corrected the item, so the reader is not misled about the content.

## Documented Deviations (not findings)

- Step 2.7 (added): `snaps_support.camera_live` passes `**CONSENT`. Rationale: main's W15a camera Start refuses `consent_required` without consent. The textual merge did not show this break, and it failed 52 media tests. The fix is test-only and uses main's own synthetic fixture. I confirm this is the right integration: the media routes need no product change for consent. (from changes log §Additional or Deviating Changes)
- Step 2.3 wording: the inline comment was shortened so it stays within ruff's 100-character line limit.
- Step 2.2 wording: the docstring keeps the F-m8 reference beside F-m1.
- Step 3.2: item 21 also names the consent fix, so the one line records everything the round changed.
- Step 1.2: `--collect-only` was run without `-q`, because `addopts` already sets `-q`.

## Outstanding (not findings)

- F-m1 residual: should it be closed in code with an erase in the completion step (research Alternative A)? David reads DECISIONS W14a items 19-20. Pending human verification.
- Best-effort second erase (RT55 of round 1): keep it, or have David override it? Pending David.
- Item 18 hosted checks: delegation SAS upload and read, KEDA wake, the delayed Put Message, and the KEDA `queueLengthStrategy` (RT48). These are on David's first hosted run, following `docs/DEPLOY.md` "First hosted media check".
- The seals: round 1's rebase conflicted, so this tree also needs a fresh union review before it merges.

## Validation Re-run (if performed)

- `uv run --frozen pytest tests/test_media_job.py tests/app/test_erasure_commands.py tests/app/test_snap_commands.py tests/app/test_media_processor.py tests/http/test_media_routes.py tests/http/test_media_membership.py tests/test_composition.py tests/test_settings.py` (services/api): pass, 220 passed in 6.51s
- `uv run --frozen ruff check cotraining tests` and `ruff format --check cotraining tests`: pass ("All checks passed!", 341 files already formatted)
- `node scripts/check.mjs` (worktree root, slice staged): pass, exit 0, `check: all 18 steps ok (--fast)`; pytest 2890 passed in 526.50s; mobile tests 2017 passed. First attempt, no retry needed.

## Follow-Up Work

### Deferred from scope (planned)

- Tick re-wake of `uploaded` and stale `processing` rows. Source: DECISIONS W14a item 17.
- Client handling of 409 `upload_expired` in `apps/mobile`. Source: round 1 review, Deferred from scope.
- Platform: the wf-wave test-lens globs match no `test_*.py` file (RT50). Source: research §Potential Next Research.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
