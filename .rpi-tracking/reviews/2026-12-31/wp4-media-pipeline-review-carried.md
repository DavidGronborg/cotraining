<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-media-pipeline | agent: review:wp4-media-pipeline -->
# Review: wp4-media-pipeline (BlobStore port, user-delegation SAS, snaps table, media job)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-media-pipeline-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-media-pipeline-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-media-pipeline-research.md`
**Reviewed at commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp4-media-pipeline), round 2 after rework round 2
**Review date:** 2026-12-31

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 3

Round 2, run unattended as the review lead of wf-wave run wf-wave-wp4-media-pipeline (rpi-review v1.0.8 1e94c1dec59a; rpi-conventions v1.1.13 67c025802547, the platform copy and the preloaded copy carry the same header, both equal to SKILLS.lock.json). Every round-1 critical, major and minor is fixed, and I checked each fix in the code (see Re-review 2). One new major stands, raised by the zero-context reviewer and verified by me. `complete` accepts a snap after its upload URL has expired, and `count_open` stops counting such a snap at expiry. An owner can therefore get around the SPEC per-session snap cap without limit. The fix is small and sits in one file. Three minors are a test gap and a stranding edge in the job, and all three can be fixed within the diff. The Agent tool is not available to this role, so all five checks ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None open. Round 1's F-C1 is fixed (Re-review 2).

### Major

- **F-M3 (RT20):** The per-session snap cap can be bypassed by completing uploads after their URL expired — `services/api/cotraining/app/snaps/commands.py:178` — Confidence: 90/100
  - Why: correctness of a rule the slice introduced (SPEC:347, `snaps_per_session_max` 3 per side). `request_upload` counts with `count_open(session, side, now)`, and the count leaves out a `pending_upload` row whose `upload_expires_at <= now` (`adapters/db/snaps.py:70`, `domain/snaps.py:98`). `complete` (commands.py:176-200) checks only `status == pending_upload`. `_MARK_UPLOADED` (`adapters/db/snaps.py:72-74`) has no expiry condition. So the owner can PUT the blob inside the five-minute window, let the URL expire without completing, and ask for another URL, which the cap no longer blocks. Repeating this while the session is live and then completing every snap turns all of them `uploaded`. They are processed, and the cap is exceeded without bound. No test covers complete after expiry.
  - Recommended action: in `complete`, refuse a snap whose `upload_expires_at` has passed (for example, mark it `rejected` with a closed code and delete the blob, perhaps allowing a short grace for a PUT that ended just before expiry). Alternatively, re-count at complete under the week lock. Add an app test and a Postgres twin: issue, upload, expire, issue again, then complete both, and only the cap's worth may end `uploaded`.

### Minor

- **F-m7 (RT21, RT33):** Snaps waiting for a retry when the run budget ends are stranded until an unrelated wake-up — `services/api/cotraining/jobs/media.py:52` — Confidence: 85/100. The job drains every wake-up before it claims (line 52). The loop then stops when the next backoff would pass the deadline (lines 72-75), which leaves released snaps `uploaded` with no queue message. The same happens when a replica is killed mid-run. The tick re-wake is planned Out of Scope, but an in-diff fix exists: before the run exits, call `wakeup.wake()` once when the run still holds released snaps (`waiting > 0`) or ends on the budget. Add a job test for it.
- **F-m8 (RT26):** The F-C1 second erase is only counted, not ordered — `services/api/cotraining/app/erasure/commands.py:129` — Confidence: 80/100. The tests assert two calls. Moving the second call back inside the request's unit of work would still pass, and nothing tests a failure of the post-commit erase. Assert the call order against the commit (the fake unit of work can record it), and cover a raising second erase.
- **F-m9 (RT27):** The retention delete-failure branch is untested — `services/api/cotraining/adapters/db/snaps.py:285` — Confidence: 85/100. If a rendition delete raises, the snap should stay `ready`, record the error class and be retried on the next beat. No test covers this. A reorder that expired the row first would orphan the blobs without any test noticing.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). The lead covered the security points again in check 3. The SAS scopes are one blob each and user-delegation only. No key or secret appears in code, tests or Bicep. The ranged download now bounds what a re-written blob can cost. The new STORAGE check in infra/verify.mjs holds shared keys off and the containers private.
Findings log: written

No member raised a BLOCK in round 2. I fact-checked every second-opinion claim against the code. I dismissed two. RT34: settings are code defaults only, and settings.py line 7 says no environment override exists, so the request model's import-time cap equals the live one, as the existing pattern in http/fields.py and http/chat.py already does. RT37 is a necessity option: the backoff, the in-run wait and the budget are the round-1 F-M1 and F-m6 fixes behind AC-4.3. Removing them would bring back the immediate re-claim. Rows RT1 to RT19 keep their round-1 text, and only their status changed.

- RT1 | BLOCK | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/processor.py:129 | Erasure race: a snap processing at DELETE /v1/me gets renditions written after the blob eraser ran; the row turns ready and completion clears names without deleting blobs. No test.
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/azure/blobs.py:135 | download reads the blob whole with no length after the stat; a blob re-written large inside the SAS window is read into memory before the size check.
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/images.py:198 | A JPEG with an MPF secondary image opens as format MPO and is refused as not_an_image; the check sits at images.py line 48; untested.
- RT4 | NOTE | fixed | - | af-reviewer | zero-context | services/api/cotraining/jobs/media.py:250 | One execution may run up to media_batch_max claims of media_batch_max snaps under a 300 s replicaTimeout equal to the lease; a killed run spends attempts.
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/commands.py:401 | An upload SAS issued before DELETE /v1/me stays valid for its minutes, so a raw upload can land after erasure; only the one-day uploads rule removes it.
- RT6 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/snaps/processor.py:129 | On a refused finish_ready the written renditions and the raw upload are not deleted, so an erased user's images stay in proofs until the 90-day rule.
- RT7 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/cotraining/jobs/media.py:40 | The job loop re-claims a snap released for retry in the same execution, so one storage blip spends every attempt at once; no job-level test, no backoff.
- RT8 | REQUEST_CHANGES | fixed | - | af-reviewer | test | infra/main.bicep:171 | AC-4.1 and AC-4.4 rest on allowSharedKeyAccess, allowBlobPublicAccess and publicAccess None, but no verify.mjs check or test holds them.
- RT9 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/app/snaps/processor.py:117 | Untested processor branches: the BlobTooLarge cap, the attempt limit for a run that died mid-snap, and a false finish_ready.
- RT10 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/app/test_media_processor.py:133 | The pixel-cap test proves no decode only via exif_transpose not being called; an earlier load or convert would still pass.
- RT11 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/snaps_support.py:38 | AC-4.2 fixture images are generated in memory with synthetic EXIF, GPS and ICC data and a guard proves the metadata is there; meets the intent.
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/azure/queue.py:1 | The queue wake-up is a hand-rolled stdlib REST client; only the hosted check confirms it, a pending human verification item.
- RT13 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/azure/blobs.py:109 | The upload SAS grants create plus write, so the client can overwrite the blob until expiry, also after complete has statted it.
- RT14 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | infra/main.bicep:849 | The media job keeps replicaTimeout 300 s; check that the claims a run may take fit inside it, or a replica dies mid-batch and waits out the lease.
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/azure/queue.py:98 | A run dying between get and delete lets KEDA start another job after the lease; harmless, the rows are the work list.
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/snaps/processor.py:130 | A refused finish_ready is counted as failed in MediaReport and the run log though the row is not failed.
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/settings.py:110 | snap_max_pixels 4M with snap_max_mb 8: a native 12MP phone JPEG fails too_many_pixels unless the capture downsizes; confirm with the capture slice.
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:242 | The pre-existing 90-day proofs lifecycle rule ignores legal holds, so a held snap could lose its blobs; worth a VERIFY item.
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/azure/blobs.py:129 | A write-capable upload SAS stays valid after complete; the download cap and the re-encode bound the impact, DECISIONS item 4 names it.
- RT20 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/commands.py:178 | complete accepts a pending snap after its upload URL expired while count_open stops counting it at expiry, so an owner can exceed the per-side snap cap without limit; untested.
- RT21 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/media.py:52 | The job drains every wake-up before it claims; a snap released for retry when the budget ends, or left by a killed replica, waits for an unrelated upload.
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/images.py:57 | A ValueError from malformed EXIF in exif_transpose is not mapped to ImageRefused, so such a snap waits out the lease and the retries instead of failing at once.
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/azure/blobs.py:54 | Blob SDK calls use the azure-core default timeouts, not storage_request_timeout_seconds; a hung call can outlast the run budget, the lease covers it.
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/azure/queue.py:45 | urlopen follows redirects with the Authorization header and HTTPS is checked on the first URL only; a no-redirect opener would close it.
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/commands.py:160 | An upload SAS issued before DELETE /v1/me stays valid after both erases; a blob written then waits for the one-day uploads rule, as RT5 said.
- RT26 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/erasure/commands.py:129 | The F-C1 second erase is only counted; no test shows it runs after the request commits, and a failure of that post-commit erase is untested.
- RT27 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/adapters/db/snaps.py:285 | SqlAssetRetention.expire_due has no test for a raising rendition delete; a reorder that expires the row first would orphan blobs unseen.
- RT28 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_media_job.py:172 | Nothing pins the Bicep media job replicaTimeout 300 to media_claim_lease_seconds, so the coupling the budget relies on can drift silently.
- RT29 | NOTE | confirmed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-31/wp4-media-pipeline-changes.md:119 | Round-2 chain run 1 went red on two migration role tests outside the named retry case and passed on rerun; watch it as a shared-cluster flake.
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/azure/queue.py:77 | The hand-rolled Queue REST calls match the documented API as far as known; only the hosted dev run proves it, a VERIFY item.
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:849 | The media job now needs the 0016 grants for ct_jobs before its first execution; docs/DEPLOY.md says the migrate job applies 0016 and the first media check follows that deploy.
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/settings.py:127 | A 150 s budget plus one batch of ten large snaps should fit the 300 s replicaTimeout, but no test enforces it; a hosted timing check would settle it.
- RT33 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/jobs/media.py:52 | Same stranding as RT21, also after a failed wake-up in complete; DECISIONS item 3 says a lost wake-up loses no snap, which holds only until the next upload.
- RT34 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/snaps.py:62 | The route caps byte_size at import time from DEFAULTS while the service uses live settings; settings have no environment override, so the two caps agree.
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0016_snaps.py:94 | Expired pending_upload rows are never swept; harmless, they leave the cap and their blobs age out; a sweep could join the tick re-wake follow-up.
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/snaps/commands.py:166 | complete deletes a refused blob before marking the row rejected; benign, the state is re-read when the mark finds the snap moved on.
- RT37 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/jobs/media.py:63 | necessity: the retry backoff, in-run wait and run budget could shrink to one claim pass per run; they are the round-1 fixes behind AC-4.3, so they stay.
- RT38 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-media-pipeline-changes.md:209 | Root CLAUDE.md and AGENTS.md still state D6 without D12; left for David when the wave lands.
- RT39 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-media-pipeline-changes.md:124 | Hosted SAS upload and read, the KEDA wake of the media job and the back-image blur decision stay pending human verification.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The ValueError path of exif_transpose (RT22) — `services/api/cotraining/app/snaps/images.py:57` — Confidence: 60/100 — I did not confirm that Pillow 13 raises ValueError rather than SyntaxError on malformed EXIF. Adding ValueError to the caught tuple would settle it cheaply.
- Blob SDK default timeouts against the run budget (RT23) — `services/api/cotraining/adapters/azure/blobs.py:54` — Confidence: 60/100 — passing `timeout=storage_request_timeout_seconds` per call would bound it, and the lease already makes it safe.

## Documented Deviations (not findings)

- snap_rejected as a third event kind — Rationale: a rejected upload changes the row and every state change has one event (changes log §Additional or Deviating Changes).
- MediaFailure codes and SnapRefusal.EMPTY added, with the migration's CHECK — Rationale: closed codes for failure_code.
- The per-side cap ignores rejected and expired-unused intents — Rationale: an abandoned attempt would use up a side. This deviation is what F-M3 makes exploitable, because complete does not apply the same expiry.
- Three extra settings (sas_start_skew_seconds, delegation_key_minutes, storage_request_timeout_seconds) — Rationale: the literal scan allows numbers only in settings.py.
- Step 3.4: Container.snaps is None without storage (503) instead of a raising NoBlobsYet — Rationale: one switch, as the export does.
- read_url also applies the block and session-visibility rule — Rationale: AC-X7, THREAT-MODEL T5.
- request_upload takes the week's row lock — Rationale: the concurrent cap race.
- Injectable generate_blob_sas and blob_service inside adapters.azure — Rationale: composition must not import azure.
- Two comment blocks in main.bicep updated — Rationale: docs ship with the code.
- npm ci in the worktree — Rationale: contract regeneration and check.mjs need node_modules.
- Rework round 2: two settings (media_retry_backoff_seconds, media_run_budget_seconds), a ct_jobs column grant on users in 0016, a second blob erase in request_erasure — Rationale: F-C1, F-M1, F-m6 (changes log, DECISIONS W14a item 19).

## Outstanding (not findings)

- Real user-delegation SAS upload and read against the hosted account, and 401/403 on an unsigned URL — from changes log §Manual verification (pending human): David's "First hosted media check" in docs/DEPLOY.md.
- KEDA wakes the media job from an API message and the queue is empty after — pending human verification.
- Blur-by-default for the back image (THREAT-MODEL T1) — David decides with counsel under C1 (DECISIONS W14a item 2); pending human verification.
- The root CLAUDE.md and AGENTS.md still state D6 without D12 — for David when the wave lands (changes log).
- Parallel W14a slices touch the same files (composition.py, ports.py, settings.py and its key count, fakes.py, main.bicep, verify.mjs, pyproject and lock, the docs). The integration keeps both sides, and the union review checks it.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest -q tests/app/test_media_processor.py tests/test_media_job.py tests/test_azure_blobs.py tests/test_azure_queue.py tests/app/test_snap_commands.py tests/domain/test_snaps.py tests/app/test_erasure_commands.py tests/http/test_media_routes.py tests/http/test_media_membership.py` — pass (167 tests, round 2 tree)
- `node infra/verify.mjs --self-test` — pass, including the STORAGE cases
- `node scripts/check.mjs` — not re-run: it takes 20 to 35 minutes on the shared Postgres while the parallel slices run. The changes log records rework run 2 with exit 0 and 2744 pytest passes. Run 1 was red on two cluster-wide role tests from a parallel chain (RT29).

## Re-review 2

Round-1 findings, each checked against the round-2 code:

- F-C1 (RT1, RT6) fixed. `_process` asks `erasure_requested` before it downloads (`processor.py:142`). `_FINISH_READY` refuses in the same statement when the owner has `erasure_requested_at` (`adapters/db/snaps.py:99-103`). A refused finish for an erasing owner deletes every blob name of the snap (`processor.py:169-170`, `_drop_erased`). `request_erasure` erases the blobs again after the commit (`app/erasure/commands.py:129`). The negative controls in the changes log were observed red.
- F-M1 (RT7) fixed. `_CLAIM` takes an `uploaded` row only after `claimed_at <= retry_at` (`adapters/db/snaps.py:83-88`), and `run_media` waits out the backoff within its budget (`jobs/media.py:58-76`). Job-level tests exist.
- F-M2 (RT8) fixed. `storageAccessProblems` in `infra/verify.mjs:321` has self-test cases for each flip (lines 582-587), and the self-test passes.
- F-m1 (RT2, RT13) fixed: `download_blob(offset=0, length=max_bytes + 1)` (`adapters/azure/blobs.py:139`). F-m2 (RT3) fixed: `JPEG_FORMATS` includes MPO (`images.py:26`). F-m3, F-m4 (RT9, RT10) fixed by the named tests. F-m5 (RT16) fixed: `dropped` in `MediaReport`. F-m6 (RT14, RT4) fixed: `media_run_budget_seconds` 150, with `replicaTimeout` unchanged.

New in round 2: F-M3 (RT20) and the minors F-m7 to F-m9.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

- Round 1 causes: an erasure race that left an erased user's renditions in proofs (F-C1), an immediate re-claim that spent every retry at once (F-M1), and no check holding the storage access flags (F-M2), plus six minors. All are fixed and verified in round 2.
- Round 2 cause: the per-session cap can be bypassed through complete after expiry (F-M3), plus three minors (job stranding, two test gaps).
- Same cause or not: different. Round 2's major is a new defect in another path (the intent and complete commands, not the processor or the job). Round 1 did not raise it, and the round-2 rework did not introduce it: it was in the first implementation. The fixes for round 1 hold. The remaining work is a small fix in `commands.py` with its tests, plus the three minors.

## Follow-Up Work

### Deferred from scope (planned)

- The ARCHITECTURE media_assets pair table and moment binding — Source: plan §Out of Scope (wp4-moment-job).
- A blurred back rendition — Source: plan §Out of Scope (T1, C1).
- A tick re-wake of stuck uploaded or processing rows — Source: plan §Out of Scope. F-m7 asks only for the in-run re-wake.
- The blob ExportSink and image bytes in the export — Source: plan §Out of Scope (D-7).

### Discovered during review (new)

- A VERIFY item on the proofs lifecycle rule versus legal holds (RT18) — Reason: the 90-day rule deletes blobs whatever the hold, Severity: NOTE.
- Confirm with the capture slice that uploads stay under 4 MP (RT17) — Reason: otherwise valid phone photos fail, Severity: NOTE.
- A sweep of expired pending_upload rows (RT35) and a no-redirect opener for the queue client (RT24) — Reason: hygiene, Severity: NOTE.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-media-pipeline` (it reads this review log as its work list).
