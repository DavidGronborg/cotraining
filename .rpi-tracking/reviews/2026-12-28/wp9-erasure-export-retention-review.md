<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: review:wp9-erasure-export-retention -->
# Review: wp9-erasure-export-retention (erasure path, data export, retention in the tick)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-erasure-export-retention-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp9-erasure-export-retention-research.md`
**Reviewed at commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14 (slice staged, uncommitted, worktree C:/dev/af-wt/wp9-erasure-export-retention)
**Review date:** 2026-12-28

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 6
- Minor: 9

The slice is well built and well evidenced: every plan step is marked done, `node scripts/check.mjs` exited 0 with the slice staged, seven negative controls are recorded, and no file under `apps/`, `infra/` or `scripts/spikes/` changed. Six confirmed defects in the erasure and export paths need a rework round. Four are about what happens around the anonymisation: a live access token can write to the account after it is erased, pact leaves that fail are never retried, export rows are deleted when no sink is configured, and exports have no limit. The other two are in the hold batching and the coverage guard. None is a plan or research error, so the route is `/rpi-implement`.

Procedure: the platform's `.claude/skills/rpi-review/SKILL.md` (v1.0.8, 1e94c1dec59a, equal to `SKILLS.lock.json`), with rpi-conventions v1.1.13 (67c025802547), the same in the preloaded personal copy and the project copy. The rules are from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`.

## Findings

Reported findings carry confidence 80 or higher. Observations rated 50 to 79 are listed in their own section below.

### Critical

None. Every plan step is marked `[x]` in the log's `## Plan step status`, and validation ran and passed.

### Major

- **F-M1 (RT4):** A live access token keeps writing after the completion — `services/api/cotraining/adapters/db/erasure.py:65`, `services/api/cotraining/http/deps.py:50`, `services/api/cotraining/app/identity/commands.py:432` — Confidence: 85/100
  - Why: zero-context, verified. `_PENDING` takes open requests without regard to `due_at`, so the completion runs at the next beat. `current_user` checks only the JWT, which lives `access_token_minutes` (15). In that window `update_profile` has no erasure check and writes `display_name` back onto the anonymised row with a `profile_updated` event whose actor is the real user id. The user can also register a device (push token), create or join a pact, request an export, or open a second erasure request (RT20). DECISIONS W10 item 12 accepts the window for devices only.
  - Recommended action: either refuse every write for a user whose `erasure_requested_at` is set (one check in the commands, or a dependency on the mutating routes), or delay the completion until `requested_at + access_token_minutes`. Add a test that a profile patch after the request leaves the erased row empty, with a negative control.
- **F-M2 (RT5, RT24):** Leaving the pacts happens after the request commits, and nothing retries it — `services/api/cotraining/app/erasure/commands.py:104` — Confidence: 85/100
  - Why: zero-context and second opinion B, verified. The request commits first, which cuts sign-in and refresh. `_leave_pacts` and `erase_user_blobs` then run as separate commands. Any failure other than `PactConflict` or `PactNotFound`, or a crash, leaves the partner in an active pact with a member who is erased. `ErasureTick` never leaves pacts, and only the user can repeat the request, while the access token lasts.
  - Recommended action: make the completion leave every non-terminal pact (and erase the blobs) before it anonymises, or refuse to complete while one is open. Test it with a request whose leave failed.
- **F-M3 (RT6, RT25):** Erasure deletes export rows that the tick has no way to delete the files for — `services/api/cotraining/app/erasure/tick.py:82`, `services/api/cotraining/adapters/db/erasure.py:116` — Confidence: 85/100
  - Why: zero-context and second opinion B, verified. `erase_user` always deletes the `data_exports` rows. The files are deleted only when `self._exports` is not None, and only after the commit. `build_erasure_tick` takes its sink from the tick process's own `COTRAINING_EXPORT_DIR`. A tick without one, or with a different one, leaves zips of full personal data with no row, and retention can never find them. Retention guards this case already (`retention/tick.py`, it skips the export step without a sink). Erasure does not, and a `delete()` that raises also skips the rest of the batch's keys.
  - Recommended action: when no sink is configured, keep the export rows or skip the completion. Make the file deletion tolerate one failed key.
- **F-M4 (RT8):** Exports have no limit, and the zip is built on the event loop — `services/api/cotraining/app/export/service.py:61` — Confidence: 80/100
  - Why: zero-context, verified. Each `POST /v1/me/export` reads all of the user's data, builds the zip synchronously in the request and writes a new file that lives `export_ttl_hours` (24). There is no reuse of a ready export and no per-user count or rate. The repository rate-limits other user-triggered writes (magic links).
  - Recommended action: return the user's ready, unexpired export if there is one, or cap the count per user with a settings key. Consider running `build_export` with `asyncio.to_thread`.
- **F-M5 (RT13):** Held erasure requests can starve the batch — `services/api/cotraining/adapters/db/erasure.py:67` — Confidence: 85/100
  - Why: test lens, verified. `_PENDING` selects `status IN ('open','held')` oldest first, `LIMIT erasure_batch` (10). Ten held requests fill every beat, so no newer request ever completes, which breaks the AC-9.2 30-day bound. No test covers it. It is latent while `NoLegalHoldYet` is wired, and it becomes live once the sibling slice's hold is.
  - Recommended action: order open requests before held ones, or page past the held ones. Add a test with more held requests than the batch size ahead of an open one.
- **F-M6 (RT15):** The coverage guard misses user-id columns that have no foreign key — `services/api/tests/db/test_erasure_coverage.py:17` — Confidence: 80/100
  - Why: test lens, verified. The guard collects only columns with an FK to `users` and text, text[] and jsonb columns. Uuid user columns without an FK already exist (`domain_events.actor_id`, `game_facts.verifier_id` and `owner_id`). A later column of that kind would pass unnoticed. That defeats the plan's recurrence guard for the case that hurts most.
  - Recommended action: also collect uuid columns whose names mark a user (for example `*_id` other than the table's own `id`, or an explicit allow-list), so that each one must be in `PERSONAL_DATA_MAP` or on a named non-user list. Add a negative control.

### Minor

- **F-m1 (RT7):** The tombstone can be linked back through timestamps and pact membership — `services/api/cotraining/app/erasure/tick.py:105` — Confidence: 80/100. `user_erased` has an `occurred_at` microseconds from `users.erased_at` and `erasure_requests.completed_at`, both keyed by user id. In a two-member pact the tombstone's events are the erased member's anyway. The link reaches only a nameless pseudonym row (W10 decision 1), so the impact is small. Downgraded from REQUEST_CHANGES: state the limit in DECISIONS rather than claim no link.
- **F-m2 (RT9, RT21, RT27):** Partner pushes are deleted by a case-sensitive substring match on the display name — `services/api/cotraining/adapters/db/erasure.py:121` — Confidence: 85/100. A short name over-deletes, and other casing under-deletes. Tie the match to a subject id in the outbox payload, or document the limit.
- **F-m3 (RT10):** The hold check runs outside the claiming transaction — `services/api/cotraining/app/erasure/tick.py:73` — Confidence: 80/100. Ask the hold after `claim()`, inside the handler, once the real adapter is wired.
- **F-m4 (RT14):** Retention has the same held-rows batch starvation — `services/api/cotraining/adapters/db/retention.py:36` — Confidence: 80/100.
- **F-m5 (RT16):** The held-asset assertion tests the fake, not production code — `services/api/tests/app/test_retention_tick.py:146` — Confidence: 80/100. Name it a port contract test.
- **F-m6 (RT20):** Requesting erasure or an export after completion is accepted — `services/api/cotraining/app/erasure/commands.py:76` — Confidence: 85/100. This is fixed together with F-M1.
- **F-m7 (RT26):** An export file can outlive a failed commit — `services/api/cotraining/app/export/service.py:80` — Confidence: 80/100. This is documented. Give the blob-sink follow-up a sweep of keys that have no row.
- **F-m8 (RT28):** The payload scrub removes a whole top-level key whose value merely contains the user id — `services/api/cotraining/adapters/db/erasure.py:76` — Confidence: 80/100. The trigger allows only removing keys, and DECISIONS W10 item 1 states it. A partner's event loses unrelated data in that key. Document which event types this hits.

- **F-m9 (RT25):** Export files are deleted only after the rows are gone — `services/api/cotraining/app/erasure/tick.py:80` — Confidence: 85/100. This is fixed together with F-M3: a failed delete must not leave a zip that nothing names.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

No member raised a BLOCK. I checked every REQUEST_CHANGES and second-opinion claim against the cited code (erasure adapter, erasure commands and tick, export service, retention adapter and tick, composition, http/deps.py, http/me.py, identity commands). I lowered RT7 to SUGGEST because the link reaches only a pseudonym with no personal columns. I dismissed RT31: the synthesised status is what keeps the status route honest between beats, and the `>=` and strict `<` describe the same expiry instant. Duplicates are kept as their own rows and share one F-entry. The security lens was dropped by the pick. As lead I read the erasure and export paths for security anyway: there is no secret, `ct_api` reads no event content (`ct_export_events` is single-actor), and the export key is a canonical UUID, so no traversal is possible.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/composition.py:84 | Production wires NoLegalHoldYet, so held data is unprotected until the sibling hold lands; the integrator must wire the real adapter.
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0010_erasure_export_retention.py:1 | 0010 and the sibling 0009 both revise 0008, two heads at integration; the re-point is documented.
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-changes.md:1 | The sibling tables are not in the erasure map yet; the coverage test fails at integration by design.
- RT4 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/erasure.py:65 | Completion runs at the next beat while the 15-minute access token still works, so profile edits, devices, pacts and exports can be written onto the erased account.
- RT5 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/commands.py:104 | Pact leaves and blob erasure run after the request commits; a failure is never retried and the partner keeps a live pact with an erased member.
- RT6 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/tick.py:83 | Erasure deletes export rows even when the tick has no sink, leaving personal-data zips on disk that retention can never find.
- RT7 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/tick.py:105 | The tombstone is linkable to the pseudonymous user row by timestamps and pact membership; state the limit instead of claiming no link.
- RT8 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/export/service.py:61 | Every export request builds a new zip on the event loop and stores a new file with no per-user limit or reuse of a ready export.
- RT9 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/erasure.py:121 | Partner pushes are deleted by a case-sensitive substring of the display name, over-deleting for short names.
- RT10 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/tick.py:68 | The legal-hold check runs outside the transaction that claims the request; ask it after the claim once a real hold is wired.
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/erasure.py:85 | The event scrub scans every payload in the event table inside the completion transaction; fine at today's volume.
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:107 | The export holds only events the user acted in; confirm the access-request scope against AC-9.2.
- RT13 | REQUEST_CHANGES | confirmed | - | af-reviewer | test | services/api/cotraining/adapters/db/erasure.py:67 | Held requests share the oldest-first batch with open ones, so ten held requests starve every newer deletion; no test covers it.
- RT14 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/adapters/db/retention.py:36 | Retention batches the same way, so a kind with a full batch of held rows never prunes again.
- RT15 | REQUEST_CHANGES | confirmed | - | af-reviewer | test | services/api/tests/db/test_erasure_coverage.py:17 | The coverage guard misses user-id uuid columns without a foreign key, a kind the schema already has.
- RT16 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_retention_tick.py:146 | The held-asset assertion only exercises the fake asset retention; mark it a port contract test.
- RT17 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_legal_hold_seam.py:24 | The seam check fires on the sibling 0009; its subject kinds differ from the stub's, so the real adapter needs a mapping test.
- RT18 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_retention_store.py:88 | Magic links carry no user id, so a held user's links are pruned regardless; no test or decision states it.
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0010_erasure_export_retention.py:50 | No test fails before the merge when 0009 and 0010 form two heads; the docstring and log say so.
- RT20 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/erasure/commands.py:76 | After completion a live token can open a second erasure request or export the anonymised account; refuse both.
- RT21 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/erasure.py:117 | The display-name substring match over- or under-deletes partner pushes; document or tie to an id.
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:239 | The erasure step is off hosted until the infra follow-up wires the erasure login; visible as ERASURE_OFF.
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/export/service.py:84 | The export file is written before the commit; a failed commit leaves an orphan, as documented.
- RT24 | REQUEST_CHANGES | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/commands.py:104 | Pact leave and blob erase after the commit cannot be retried once access is cut; do both in the erasure tick.
- RT25 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/tick.py:80 | Export files are deleted after the rows are gone, so a failed delete leaves a zip nothing names.
- RT26 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/export/service.py:80 | A sink put whose commit fails leaves a file with no row; a sink listing would let retention sweep it.
- RT27 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/erasure.py:125 | Named-push deletion by display-name substring depends on the body carrying the full name; tie it to the row or document it.
- RT28 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/erasure.py:76 | The scrub removes a whole payload key that merely contains the user id, so a partner event loses unrelated data.
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0010_erasure_export_retention.py:49 | The merge needs a single-head check before it lands.
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/legal_hold.py:36 | NoLegalHoldYet fails open; the real hold must be wired before the erasure login is set anywhere.
- RT31 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/export/service.py:100 | necessity: get_export synthesises an expired status before retention prunes; optional duplication of the retention rule.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. Recorded here, not filed as findings. Anything below 50 is left out.

- The zip build on the event loop is cheap today — `services/api/cotraining/app/export/service.py:71` — Confidence: 60/100 — before WP4 the zip holds rows only, a few KB per synthetic user, so the event-loop part of F-M4 matters less than the unbounded files do.

## Documented Deviations (not findings)

- The completion rebuilds the XP and badge projections, and `ct_erasure` gained the matching grants (new Step 4.5). Rationale: clearing the verifier alone failed replay equality (AC-6.6); see DECISIONS W10 item 10.
- One `SqlErasureStore` serves both phases, and the login decides what succeeds. Rationale: one unit-of-work property per table.
- The grants differ in detail from the plan's list (dispute and forfeit text, `data_exports` RETURNING, no `ct_api` refresh DELETE). Rationale: the SQL that was actually needed. Negative control 6 guards the matrix.
- Two characterisation tests changed on purpose (`ct_erasure` inserts events, `ct_jobs` deletes outbox rows). The old refusal is now asserted at 0008.
- Partner outbox rows that name the user are deleted, and dispute and forfeit texts are cleared. Rationale: the plan's Risks.
- Export partner ids are replaced and push tokens left out. Retention skips the export step when there is no sink. The builder tests live in `tests/test_tick.py`, and `NoBlobsYet` in `adapters/blobs.py`.

## Outstanding (not findings)

- Manual: spot-run one negative control (pending human verification, changes log).
- Manual: confirm that nothing under `apps/`, `scripts/spikes/` or `infra/` changed. I checked it: `git diff --cached --stat 313dd99 -- apps scripts/spikes infra` is empty.
- Manual: read DECISIONS "W10 decisions" for assumptions and follow-ups (pending human verification).
- For David: the PROPOSED retention periods (W10 item 2), the hold semantics (item 4, counsel), and the hosted erasure login (item 7, infra).
- Integration with wp9-report-block-admin: re-point `down_revision`, set `HEAD_REVISION`, wire the real `LegalHold`, and classify the sibling's columns in `PERSONAL_DATA_MAP`.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest -q -p no:cacheprovider` on the slice's non-database tests (erasure commands and tick, export builder and service, retention tick, export files, legal-hold seam, erasure and export routes, tick, settings) — pass, exit 0. I did not re-run the database tests or the full `node scripts/check.mjs`, because other slices share the compose Postgres. The changes log records check.mjs exit 0 with 1936 passed.
- Research fidelity: the research commit is 313dd99, equal to the review base, so no citation drift is possible. I spot-checked the selected approach (two-phase erasure, ports for the sink, hold and blobs, a one-actor `SECURITY DEFINER` export function) against `app/erasure/tick.py`, `app/export/service.py`, `composition.py:77` and `adapters/db/export.py`, and it is followed.

## Follow-Up Work

### Deferred from scope (planned)

- Blob `ExportSink` and `BlobEraser` adapters, and moving the zip build into the media job (WP4, D6). Source: plan, Out of Scope.
- The real `LegalHold` adapter after wp9-report-block-admin, and a real `AssetRetention` (WP4).
- The hosted erasure login (infra, David), inactive-account deletion, the analytics delete call, and the mobile export and delete screens.

### Discovered during review (new)

- A sweep of sink keys that have no row, for the blob-sink follow-up (RT23, RT26). Reason: orphan files after a failed commit. Severity: Minor.
- Check the access-request scope of the export against AC-9.2 (RT12). Reason: events other members recorded about the user are left out. Severity: Minor.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/rpi-implement wp9-erasure-export-retention` (it reads this review log as its work list: F-M1 to F-M6, then the minors).
