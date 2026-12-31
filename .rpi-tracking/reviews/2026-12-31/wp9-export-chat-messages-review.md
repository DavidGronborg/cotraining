<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-export-chat-messages | agent: review:wp9-export-chat-messages -->
# Review: the data export covers the pair chat and nudges

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp9-export-chat-messages-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp9-export-chat-messages-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp9-export-chat-messages-research.md`
**Reviewed at commit:** 71619bb5fb671da35c34cd08c58e3f460a0e5015 (branch run/wp9-export-chat-messages, slice staged and uncommitted)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The slice does what the task asks. The export gains `chat.json` (only the user's own messages and reactions) and `nudges.json` (nudges sent and received, with `sent_by_me` and no person id). The partner's text stays out and is marked VERIFY for David. A pure guard fails on any `PERSONAL_DATA_MAP` table that is neither exported nor excused with a reason. No migration was needed. The W12n DECISIONS section ships with the code. Repo note: this is the cotraining worktree. Its `CLAUDE.md` supplied the commands, and the rpi skills and `SKILLS.lock.json` were read in the platform repo. The `rpi-review` header 1.0.8 `1e94c1dec59a` matches the lock.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** No negative control is recorded for the partner-exclusion assertions — `services/api/tests/db/test_export_store.py:296` — Confidence: 80/100
  - Why: the test lens requires a negative control for every acceptance criterion. Control (c) proves the `kind` filter. No control drops `actor_id = :user_id` to show that the `TEXT_B` and partner-id assertions fail. Reading the test makes it plain that they would fail, because B's message would then be in `chat.json`. The gap is in the recorded evidence, not in the behaviour.
  - Recommended action: when the file is next touched, record one more control (drop the `actor_id` filter from `chat_message` and watch the `TEXT_B` assertion fail). This does not block the merge.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

No member raised a BLOCK. I fact-checked every second-opinion claim against the code. Both chat queries and the nudge query read only columns that exist in `0014_pair_chat.py:52-61` and `0013_partner_nudges.py:47-59`. `ct_api` holds table SELECT on both tables (`0013_partner_nudges.py:69`, `0014_pair_chat.py:83`). The zip's file list matches `GROUPS`. All of these claims hold. Two citations by the zero-context reviewer pointed past the end of their files (`test_export_coverage.py:350`, `test_export_store.py:265`). In the rows below I cite the lines they describe.

- RT1 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_export_store.py:296 | No recorded negative control drops the actor filter to prove the partner-text and partner-id assertions can fail
- RT2 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:108 | Chat ORDER BY seq could tie across pacts; dismissed because seq is a global identity column with a UNIQUE constraint in revision 0014
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:100 | The guard works per table, so a future TimelineKind would not be exported and the guard would stay green; today a CHECK allows only message and reaction
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/test_export_coverage.py:350 | The whole-word read check accepts a table that is only joined; the docstring states the limit and the db tests are the behavioural proof
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_export_store.py:266 | The db test never runs a call_out nudge with a real session id, and never covers a user in two pacts
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_export_builder.py:41 | The builder fixture puts the partner id in a nudge session_id to test redaction; real call-outs hold a planned-session id, and a comment would make that clear
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1074 | Several privacy choices are VERIFY David and open; the gate should treat them as open decisions
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_export_builder.py:41 | The builder fixture uses an unrealistic session_id shape to prove partner-id redaction in the new files
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_export_coverage.py:41 | The read check finds the table name anywhere in the group SQL, joins included, which is weaker than proving a select from it
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1074 | The partner message exclusion, received-nudge inclusion and four excused tables are marked VERIFY David
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/db/export.py:131 | The registry covers all 25 map tables, a documented superset of the task wording on a user key
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/export.py:109 | A reaction exports ref_id, which may be the partner message id; it is an item id, never text or a user id
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/export.py:117 | A call-out exports session_id, which can be the partner planned session; an opaque id, covered by DECISIONS W12n item 3 VERIFY
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/export.py:152 | The guard checks SQL text, not row ownership; acceptable because the db test covers behaviour
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:117 | Nudge session_id may point at the partner session; already under the VERIFY of DECISIONS W12n item 3
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:110 | A reaction ref_id can point at a partner message; only an opaque id leaks and the README states the exclusion
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:150 | necessity: EXPORT_READS and the whole-word SQL check go beyond the requested listed-with-a-reason guard; research Alternative D chose them

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. (Confidence < 50 is omitted.)

- The guard does not see new timeline kinds (RT3) — `services/api/cotraining/adapters/db/export.py:100` — Confidence: 60/100 — a new kind needs a migration that changes `ck_timeline_items_kind`, and that slice would have to extend the chat SQL itself. A pure test that maps every `TimelineKind` to an export kind would close the gap.
- A research citation is off by a few lines — `services/api/alembic/versions/0014_pair_chat.py:83` — Confidence: 70/100 — research cites the `ct_api` grant at `0014_pair_chat.py:100`, but it is at line 83, and the file has not changed since 71619bb. The claim itself holds. Nothing in the implementation relied on the line number.
- A received call-out exports the id of a session that the partner may own (RT13, RT15) — `services/api/cotraining/adapters/db/export.py:117` — Confidence: 55/100 — it is an opaque id, not a user id. DECISIONS W12n item 3 and plan §Risks record it under David's VERIFY.

## Documented Deviations (not findings)

- The README's closing paragraph is wrapped over two lines, and the README test asserts the two phrases separately — Rationale: the 100-column ruff limit (from changes log §Additional or Deviating Changes).
- `test_export_builder.py` imports `README` — Rationale: Step 3.2's test reads it.
- No `delivery/<slug>/STATUS.json` — Rationale: the cotraining worktree has no `delivery/` directory.

## Outstanding (not findings)

- The partner's messages and reactions stay out, and a received nudge is in — pending human verification: David reads DECISIONS W12n items 2 and 3 (VERIFY).
- The excused tables' reasons (reports, blocks, legal_holds, game_facts) — pending human verification: David reads `NOT_EXPORTED` and DECISIONS W12n item 5.
- The DECISIONS and AGENTS.md texts — I read both diffs: they match plan Step 4.1, no other DECISIONS section changed, and the AGENTS.md bullet adds the bold export-registry rule beside the erasure rule. Closed by this review.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest -q tests/test_export_coverage.py tests/app/test_export_builder.py` — pass (12 passed)
- `uv run --directory services/api pytest -q tests/db/test_export_store.py` — pass (5 passed, as `ct_api`, against local cotraining-postgres-1; no `InsufficientPrivilege`)
- `PERSONAL_DATA_MAP` has 25 tables; `EXPORTED` (15) and `NOT_EXPORTED` (10) together cover all 25 — pass
- `git diff --name-only 71619bb -- services/api/alembic services/api/tests/db/support.py services/api/cotraining/adapters/db/grants.py` — empty (no migration, `HEAD_REVISION` stays 0014)
- `git status --short` — only the seven planned files are staged, plus the untracked tracking files; nothing under `apps/`, `scripts/spikes/` or `infra/`
- `node scripts/check.mjs` (worktree root, slice staged) — pass: `check: all 18 steps ok (--fast)` (10 min 48 s); no tests/db retry was needed

## Follow-Up Work

### Deferred from scope (planned)

- Export the user's own reports and blocks — Source: plan §Out of Scope; DECISIONS W12n item 5.
- `wp9-report-chat-message`, and chat retention after a pact ends — Source: research §Potential Next Research.
- Chat snaps and media in the export — Source: plan §Out of Scope (D6).

### Discovered during review (new)

- A guard that maps every `TimelineKind` to an export kind, or to an excused kind — Reason: RT3. Severity: NOTE.
- A db test of a `call_out` nudge and of a user in two pacts — Reason: RT5. Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge, but first clears the items under "Outstanding": David's VERIFY items in DECISIONS W12n 2, 3 and 5.
