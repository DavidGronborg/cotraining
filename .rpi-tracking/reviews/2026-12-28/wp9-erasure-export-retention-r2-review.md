<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: review:wp9-erasure-export-retention-r2 -->
# Review: wp9-erasure-export-retention-r2 (rework round 2: erasure, export and retention)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-erasure-export-retention-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp9-erasure-export-retention-r2-research.md`
**Reviewed at commit:** 09966081dc4bbc1d09c171593acfd3a3f0854799 (round 1, round 2 and its second pass staged on top, uncommitted)
**Review date:** 2026-12-28

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 4

Re-review 2 (after the implementer's second pass): both majors of the first review of this round (per-request isolation in the erasure tick, per-key tolerance in retention) and all seven minors are fixed, each with a test and a negative control, and I re-ran the slice's app and HTTP tests (95 passed). One new major stands: a partner can renew a completed pact the requester still belongs to, which puts the requester into a new pending pact they can never sign or leave, so the completion is blocked past the 30 days of AC-9.2 by an ordinary partner action. DECISIONS item 14 (A2) and the tick docstring say only a pact joined in flight can block; that premise does not hold. The fix needs `app/pact/commands.py` and a test, which are outside the plan's file list, so the route is the plan (see the Iteration Path).

Run notes (unattended): worktree `C:/dev/af-wt/wp9-erasure-export-retention-r2` of the external repository `C:/dev/cotraining`. Skill texts read in the platform: rpi-review v1.0.8 1e94c1dec59a, rpi-conventions v1.1.13 67c025802547 (the project copy and the preloaded personal copy carry the same header); both equal `SKILLS.lock.json`. No Agent tool: the five checks ran in this context. This log is rewritten in place for re-review 2; the first review's findings are kept under `## Re-review 2` with their status, and their rows below keep their text.

## Findings

Reported findings carry confidence 80 or higher. Observations rated 50 to 79 are in their own section below. These are the open findings after re-review 2; the first review's F-M1, F-M2 and F-m1 to F-m7 are fixed (see `## Re-review 2`).

### Critical

None. Every plan step and every added rework step is `[x]` in the log's `## Plan step status`, and validation ran and passed (`node scripts/check.mjs` exit 0 with the slice staged, pytest 1993 passed).

### Major

- **F-M3 (RT23, RT24, RT39):** A pact renewal puts the erasure-requested user into a new pending pact, which blocks the completion with no exit — `services/api/cotraining/app/erasure/commands.py:120`, `services/api/cotraining/app/pact/commands.py:422-425`, `services/api/cotraining/adapters/db/erasure.py:80-84`, `docs/DECISIONS.md:781` — Confidence: 90/100
  - Why: zero-context and second opinion B, verified against the code. `_leave_pacts` skips a pact whose status is terminal (`completed` or `ended`), so the requester stays a current member (`left_at` unset) of every completed pact. `PactService.renew` lets any member renew a completed pact and copies every current member (`_current(members)`, `left_at is None`) into a new `pending` pact. `_OPEN_PACTS` counts a pending pact (`status NOT IN ('completed', 'ended')`), so the claiming unit raises `_Blocked` every beat. The requester gets 401 on every route (A1), so they can neither sign nor leave the new pact; only the partner's leave releases it, and the partner is waiting for a signature that never comes. The request then misses `due_at`, with only the `overdue=` count to show it. The same path works after a completion: `pact_members.user_id` is kept as a pseudonym, so a renewal re-adds the erased pseudonym to a pending pact that can never activate. No test covers a renewal after a request or after a completion (no erasure test mentions renew). The slice's own text claims the opposite: DECISIONS item 14, A2 ("Only a pact joined in flight can block") and `app/erasure/tick.py:13-15` ("only a pact joined in flight can do this"). This is the design premise of A2, which David may override and which was taken unattended on that premise.
  - Recommended action: in `PactService.renew`, copy only members whose erasure is neither requested nor done (`users.erasure_requested_at` or `erased_at` set), or refuse the renewal with a pact conflict when such a member exists; pick one and record it. Test both orders: a renewal after the request (the request then completes on the next settled beat) and after the completion (the new pact holds no pseudonym member). Negative control: drop the new filter, and both tests fail. Correct the A2 sentence and the tick docstring. `app/pact/commands.py` and its test file are not in the plan's "Files this plan touches", and round 1's wave stopped on exactly that kind of file-list gap, so the plan names them first.

### Minor

- **F-m8 (RT27):** Two concurrent account deletions answer 500 for the second — `services/api/cotraining/app/erasure/commands.py:85-88` — Confidence: 80/100. Both calls read `open_request` as none before either commits; the second insert then hits `ux_erasure_requests_open` (`0010_erasure_export_retention.py:80`), and nothing maps the integrity error, so the caller gets a 500 instead of the open request's id the docstring promises. Catch the unique violation and re-read the open request; a two-call test with the fake raising on the second insert covers it.
- **F-m9 (RT35, RT34):** Permanently failing export deletes can fill the retention batch for good — `services/api/cotraining/app/retention/tick.py:137-149`, `services/api/cotraining/adapters/db/retention.py:54-58` — Confidence: 80/100. A row whose delete raises stays `ready` and first in `expires_at, id` order, and the paging only steps past held rows, not failed ones. With `retention_batch` (500) such rows no later export is ever pruned: the starvation F-M5 closed for held requests, now for failed keys. It needs 500 stuck files, so it is an edge (the same class as the first review's F-m7). Page past failed rows within the beat as past held ones, or order by a retry marker.
- **F-m10 (RT38, RT37):** The per-request failure handler's own bookkeeping write is unguarded — `services/api/cotraining/app/erasure/tick.py:116-119` — Confidence: 80/100. `_mark_waiting` runs inside the `except Exception` branch; if it raises (the database is down, a lock timeout), the beat ends, while the module docstring (lines 33-36) says the requests behind still run this beat. Guard it (record the class, continue) or qualify the docstring.
- **F-m11 (RT32):** The widened free-text query's `citext` and text-array branches have no probe — `services/api/tests/db/test_erasure_coverage.py:53-55` — Confidence: 80/100. Negative control (c) creates `varchar`, `char`, `json` and `varchar[]` columns; the `udt_name = 'citext'` branch and the `_text`, `_bpchar`, `_citext` array names could be dropped and every test would still pass. Add a `char(1)[]` (and `citext` where the extension exists) column to the probe table.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Re-review 2: rows RT1 to RT22 are the first review's, unchanged but for their status; RT23 on are this round's. The test lens again received an empty `team.lensFiles` and reviewed the test and fake files of `team.files`; I accept that, as before. The security lens was dropped by the pick, not NOT_RUN; the access path in `http/deps.py` was read in the five checks. No member raised a BLOCK.

Fact-checks and corrections this round: the zero-context reviewer cited `app/erasure/commands.py:252`, `:217` and `:209` and `adapters/export_files.py:96`, lines past the end of those files; the claims hold, so the rows cite the lines they rest on (`app/pact/commands.py:423`, `app/erasure/commands.py:88`, `:77`, `adapters/export_files.py:54`). Second opinion A's REQUEST_CHANGES on failed-delete starvation holds, but needs 500 permanently failing files, so it is filed as a minor (F-m9), as the first review filed the same edge for held requests. Second opinion A's claim that deleting files before `erase_user` is a gap is the order RT18 already dismissed: a failure now moves the request back and the next beat heals the row (the delete is idempotent for a missing key). Second opinion B's claim that the export zip's AC-9.2 window is unstated does not hold: DECISIONS item 14 (line 782) states that a kept row stays `ready` and retention expires it with its file at `expires_at`. Second opinion B's point that the leave and the blob erase run before the commit is the order A2 chose, recorded as a note. The zero-context reviewer's named-push point is the stated limit of DECISIONS item 14 (F-m2), whose subject-id fix needs an outbox payload change: deferred.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/tick.py:99 | One erasure request whose completion raises an unexpected error never gets checked_at and sorts first every beat, so every request behind it waits forever
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/export/service.py:94 | A failed commit after the sink write leaves a zip with no row, while item 14 and the tick docstring say no zip is ever left that no row names
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/retention/tick.py:128 | One export file whose delete raises rolls back the retention step every beat, so no later export expires and media expiry never runs
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/tick.py:149 | A request blocked by a pact joined in flight can wait past due_at with no signal; a count of blocked requests past due_at in the tick line would show it
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/erasure.py:252 | The erasure clears game_facts before taking lock_projection, against the AGENTS rule; a concurrent replay can re-insert a fact naming the erased verifier
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/model.py:105 | A kept export row stays for good with the user id, and the tombstoned export event keeps its export id, which ties the events back to the user row
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/tests/db/test_erasure_coverage.py:48 | The free-text guard checks text, jsonb and text arrays only; a later varchar, json or citext column would pass unmapped
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0010_erasure_export_retention.py:184 | The security-definer export function trusts the actor the API passes; a documented choice that marks a trust boundary
- RT9 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/app/retention/tick.py:126 | Retention deletes export files with no per-key tolerance and no test covers a failed delete; same defect as RT3
- RT10 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_erasure_store.py:404 | The open_pacts DB test covers active, left and ended memberships but not a completed or a pending pact
- RT11 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_erasure_coverage.py:84 | The coverage guard and the legal-hold seam test will fail once sibling 0009 lands, by design; the merge must classify its columns and wire the adapter
- RT12 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/retention/tick.py:132 | The export prune step deletes files unguarded, so one failing key blocks every later export; same defect as RT3
- RT13 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/tick.py:97 | A completion error other than gone or blocked aborts the beat and the request keeps sorting first; same defect as RT1
- RT14 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/retention/tick.py:123 | Retention awaits the sink delete with no guard, so one failing key aborts the export step and media expiry every beat; same defect as RT3
- RT15 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/tick.py:149 | A request blocked by an open pact waits without limit and past due_at with no alarm; same as RT4
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/erasure.py:73 | Open requests always sort before held ones, so a batch full of permanently blocked open requests keeps every held request from being asked again
- RT17 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/commands.py:124 | The leave tolerance catches only the pact rule refusals, terminal state and illegal transition, so the claim that it swallows other conflicts does not hold
- RT18 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/tick.py:152 | Deleting export files before the commit is the order F-m9 asked for; a failed commit leaves a ready row that reads 404, the safe side
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/tick.py:127 | necessity: with no sink on the tick, export rows and files stay until their TTL after erasure; the task allowed keeping rows, a sink on the tick would shorten it
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:363 | necessity: the refresh owner check adds one read per refresh as a defence for a refresh in flight; an option to drop it, not a defect
- RT21 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/erasure/tick.py:153 | Export files go before the commit; a failed commit leaves ready rows whose read answers 404 until retention expires them
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/export/service.py:90 | A reused export whose file has gone answers a 404 download for up to the reuse window; rare and self-healing
- RT23 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:423 | A partner can renew a completed pact; renew copies every current member, the erasure-requested user included, into a new pending pact they can never sign or leave
- RT24 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/tick.py:167 | That pending pact keeps open_pacts true, so completion stays blocked past due_at with only the overdue count; no test covers a renewal, and one can re-add an erased pseudonym
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/tick.py:110 | necessity: a blocked request has no exit of its own; the tick could apply the pact leave rule for the user, an option beside the renewal fix
- RT26 | SUGGEST | deferred | contract-change | af-reviewer | zero-context | services/api/cotraining/adapters/db/erasure.py:148 | Named-push deletion is a case-sensitive substring match on the display name; a stated limit, and a subject id needs an outbox payload change
- RT27 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/commands.py:88 | Two concurrent deletion calls both see no open request; the second insert hits the partial unique index and answers 500, not the open request id
- RT28 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/commands.py:77 | Blobs are erased only at request time; a blob written by a call in flight in that window is not erased at completion, latent until WP4
- RT29 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/export_files.py:54 | The delete tolerates a missing file, so a tick whose export directory differs from the API host reports files gone while the zip stays elsewhere
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/deps.py:66 | current_user now reads the user row on every authenticated request, a cost worth measuring
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0010_erasure_export_retention.py:55 | down_revision 0008 beside the sibling 0009 gives two alembic heads until one re-points; documented, and no test fails on two heads
- RT32 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_erasure_coverage.py:53 | The widened free-text query has citext and text-array branches no probe exercises; negative control c covers varchar, char, json and varchar arrays only
- RT33 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_erasure_tick.py:261 | The isolation test fails at the entry to erase_user; no test fails a request after a partial write and shows rollback and isolation hold
- RT34 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/retention/tick.py:147 | A batch of permanently failing export keys would refill the step every beat; same defect as RT35
- RT35 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/retention/tick.py:137 | A row whose file delete keeps failing stays ready and sorts first; with a batch of them later exports never expire, an edge filed as minor
- RT36 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/tick.py:114 | Files deleted before erase_user leave a ready row when the erasure raises; the order RT18 dismissed, and the retry now heals it
- RT37 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/tick.py:96 | The bookkeeping write in the failure handler can raise and end the beat; same as RT38
- RT38 | SUGGEST | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/erasure/tick.py:118 | The failure handler calls the bookkeeping write unguarded; if it raises the beat ends, while the docstring says the requests behind still run
- RT39 | REQUEST_CHANGES | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/tick.py:156 | A pact joined or renewed after the leave keeps the request blocked for good, the user cannot leave it, and the tick only counts it overdue; same as RT23
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/commands.py:85 | Blobs and pacts go before the request commits; a failed commit leaves the user with access but without them, the order A2 chose
- RT41 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/erasure.py:136 | The kept export zip window is stated in DECISIONS item 14, retention expires it at expires_at, so the claim that it is unstated does not hold
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/deps.py:68 | current_user makes one extra database round trip per authenticated request; acceptable for the access cut
- RT43 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/composition.py:84 | The legal hold port still answers no hold; the wiring to sibling 0009 is a named follow-up guarded by the seam test
- RT44 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/erasure/commands.py:75 | A refused pre-request leave is skipped, so the request records and then waits as blocked without limit; same root as RT23

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: recorded, not filed as findings.

- `lock_user` takes `FOR UPDATE` on the user row inside every export request, and the build now runs on a thread inside that transaction, so a slow build holds the lock — `services/api/cotraining/app/export/service.py:85,95` — Confidence: 60/100 — exports are rare and the user is cut off once erasure starts; unmeasured.
- The hold check `user_held` runs before the claim and outside its transaction (round 1's F-m3, scoped out) — `services/api/cotraining/app/erasure/tick.py:103` — Confidence: 70/100 — stays a follow-up until the real adapter is wired.

## Documented Deviations (not findings)

- `ErasureRequestRecord.checked_at` added so the fake sorts as the SQL does — Rationale: changes log §Additional or Deviating Changes.
- `ErasureCounts.export_errors` and the `export_errors=` log suffix carry exception class names only — Rationale: Step 3.4 asks for logging by class; the tick has no logger of its own.
- Settings bounds asserted in tests only — Rationale: `Settings` validates no key's bounds; none was invented.
- `app/erasure/__init__.py` docstring updated — Rationale: it described round 1's order, which this round reverses.
- `tests/db/test_grants.py` and `tests/db/test_migration.py` unchanged — Rationale: the matrix in `grants.py` drives the grants test, and the migration test lists no `erasure_requests` column.
- The export content test moves its clock past the reuse window — Rationale: reuse would otherwise answer the scenario's first export.
- The F-M2 order negative control removes the pre-request leave instead of moving it — Rationale: one exact-text replacement shows the same failure.
- Second pass: `forfeit_entries.currency` mapped as not personal — Rationale: the widened guard found it (a `char(3)` ISO code).
- Second pass: `overdue`, `failures` and retention `export_errors` appear on the tick line only when non-zero — Rationale: stable base lines keep the earlier log tests valid.

## Outstanding (not findings)

- Manual criterion: each negative control failed before restore — the first pass's twelve and the second pass's ten controls, with their failing output, are in the changes log; pending human verification.
- Manual criterion: DECISIONS records rework round 2 — items 14 and 15 exist (read in this review); pending human verification.
- Manual criterion: every file the round wrote is in the plan's list — `git status --short` shows the round's files within the plan's "Files this plan touches" (plan, research, this log and the findings log untracked, the rest staged); pending human verification.

## Re-review 2

The implementer's second pass worked the first review of this round as its work list. Each finding, verified against the code:

- F-M1 (RT1, RT13) fixed: `complete_due` wraps the hold question and the completion in `except Exception`, records the class in `failures`, calls `_mark_waiting` and continues (`app/erasure/tick.py:101-119`); tests with a failing `erase_user` and a failing `user_held` and a negative control (narrowed to `except _Gone`) are in the log.
- F-M2 (RT3, RT9, RT12, RT14) fixed: retention deletes each file in its own `try` and keeps a failed row out of `remove` (`app/retention/tick.py:114-131,148-150`); media expiry still runs; test and negative control in the log.
- F-m1 (RT2) fixed: `ExportService` deletes the written key best-effort when `run_command` raises (`app/export/service.py:118-125`); item 14 and the tick docstring are qualified.
- F-m2 (RT4, RT15) fixed: `overdue` counts blocked requests past `due_at` (`app/erasure/tick.py:113-114`).
- F-m3 (RT5) fixed: the handler takes `lock_projection` before `erase_user` (`app/erasure/tick.py:171`).
- F-m4 (RT6) fixed by the option the finding offered: the limit and two options for David are stated in DECISIONS item 15 (line 794); no code.
- F-m5 (RT7) fixed: the query reads `varchar`, `char`, `citext`, `json` and text-type arrays (`tests/db/test_erasure_coverage.py:50-57`); the residual probe gap is F-m11.
- F-m6 (RT10) fixed: pending and completed pacts are tested in SQL and in the fake.
- F-m7 (RT16) fixed: `_PENDING` orders by `checked_at NULLS FIRST` before the status key (`adapters/db/erasure.py:71-75`), and the fake sorts the same.

New this round: F-M3 (pact renewal), and F-m8 to F-m11. The five checks, in brief:

1. Plan coverage: steps 0.1 to 8.4 and the four added rework rows are `[x]`, each with its files. No finding.
2. Research fidelity: the review commit equals the research commit (0996608); no citation drift. The second pass follows the first review's recommended actions. F-M3 is a gap in the premise of the selected approach (A2), not a divergence from it.
3. Conventions: the projection lock now precedes the projection writes (`services/api/AGENTS.md`); counts carry class names only; one command one event. No finding.
4. Validation: ruff, format, mypy, contracts and `node scripts/check.mjs` passed per the log (pytest 1993 passed); my re-run passed.
5. Scope: no `apps/`, `infra/` or `scripts/spikes/` file changed; migration stays 0010; `NoLegalHoldYet` stays wired as a named follow-up. No finding.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

Both review rounds of this slice ended Needs Rework, for different causes in one family: a waiting state with no way out. The first review found two starvation paths (an exception that bypassed the rotation in the erasure tick, and an unguarded file delete in retention); the second pass fixed both, with tests. This round's major is not the same cause: it lies outside the slice's files, in the pact renewal, which the plan and research never considered, so the premise of decision A2 ("only a pact joined in flight can block") is wrong. That is why the route is the plan rather than another implement pass: the fix needs files the plan does not list, and round 1's wave stopped on exactly that.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest tests/app/test_erasure_tick.py tests/app/test_erasure_commands.py tests/app/test_export_service.py tests/app/test_retention_tick.py tests/http/test_erasure_access.py tests/http/test_erasure_routes.py tests/http/test_export_routes.py tests/test_tick.py -p no:cacheprovider` — pass: `95 passed in 1.65s`
- `node scripts/check.mjs` — not re-run (about five minutes, and the compose Postgres is shared with sibling slices); the changes log records exit 0 on the second pass's first run with the slice staged.

## Follow-Up Work

### Deferred from scope (planned)

- Wire the real `LegalHold` adapter over sibling 0009's holds; classify `reports.target_id` and `holds.subject_id`; re-point 0010's `down_revision` — Source: changes log follow-ups, plan §Out of Scope.
- Round 1's F-m3 (the hold inside the claiming unit), F-m5 (port contract test name), F-m7 (sink sweep of keys with no row) — Source: plan §Out of Scope.
- A deadline alarm for a request blocked past `due_at`; subject-id matching of partner pushes (RT26) — Source: changes log follow-ups.
- The kept export row tie (first review's F-m4): DECISIONS item 15's two options for David — Source: changes log follow-ups.

### Discovered during review (new)

- Pact renewal must not copy an erasure-requested or erased member — Reason: F-M3 above, Severity: Major.
- Concurrent deletion requests, failed-key paging in retention, the guarded bookkeeping write, the coverage probe — Reason: F-m8 to F-m11 above, Severity: Minor.

## Iteration Path

- ⚠️ Needs Rework, findings indicate the plan was wrong → `/clear`, then `/rpi-plan wp9-erasure-export-retention-r2`.
