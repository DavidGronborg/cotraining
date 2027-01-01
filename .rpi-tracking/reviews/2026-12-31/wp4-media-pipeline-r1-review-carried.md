<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r1 | agent: review:wp4-media-pipeline-r1 -->
# Review: wp4-media-pipeline-r1 (rework round 1 of the media pipeline on the W14c base)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-media-pipeline-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-media-pipeline-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-media-pipeline-r1-research.md`
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d with the slice staged, worktree C:/dev/af-wt/wp4-media-pipeline-r1, branch run/wp4-media-pipeline-r1
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Every open finding of the carried review (F-M3, F-m7, F-m8, F-m9) has a fix and a test. The merge resolutions hold, and the media job no longer receives the Expo token reference. No Major was found, so none needed fixing in this round. The two Minors below are carried as follow-ups. Skill texts loaded: rpi-review v1.0.8, 1e94c1dec59a, and rpi-conventions v1.1.13, 67c025802547. The project copy and the preloaded copy carry the same header, and both match SKILLS.lock.json.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT40, RT41):** The best-effort second erase rests on a false premise. The code says "the completion step erases the blobs again", but the completion does not erase blobs. Evidence: services/api/cotraining/app/erasure/commands.py:21-23, :87-89 and :139. Confidence: 95/100
  - Why (checks #2 and #3): `erase_user_blobs` is called only in `request_erasure`. The completion step (`ErasureTick`, `adapters/db/erasure.py:139-141`) only marks the snap rows `erased` and clears their blob names. DECISIONS W10 item 1 and W14a item 12 say the same. The research stated this premise without a citation that bears it out (research line 41, Open Decision 1), and the plan's Open Decision 1 rationale repeats it. So when a rendition raced the first erase and the second erase then raises, that rendition outlives the completion, and nothing names it any more. Only the 90-day `proofs` lifecycle rule (`infra/main.bicep:260-265`) removes it. This needs a race and a storage failure together. The residual is bounded, and it is the same class item 19 already accepts. Option 1, letting the error propagate, would leave the same residual: after the request commits, `current_user` refuses the user, so a retry of `DELETE /v1/me` never reaches a third erase. That is why this is Minor and not Major. `test_a_raising_second_erase_still_answers_the_request` cannot prove a later erase, because none happens.
  - Recommended action: in a follow-up round, correct the three comments and record the residual in DECISIONS item 20, next to item 19's. If David wants it closed, the completion (or the media job's cleanup) could erase the user's prefix again before the rows are marked `erased`. The tick has no `BlobEraser` today, so that is a wiring change.
- **F-m2 (RT42):** No test reaches the `while ... else` arm with `waiting > 0`, so the delayed re-wake at the batch cap, or at a budget that ends mid-claim, is unpinned. Evidence: services/api/cotraining/jobs/media.py:87-88. Confidence: 85/100
  - Why (check #4, test lens): `test_a_run_capped_by_the_batch_rewakes_at_once` (`tests/test_media_job.py:223-230`) caps a run with no released snap, so it covers `rewake = 0` only. The changes log's negative control mutated the budget branch (`:83`), not this one.
  - Recommended action: add a capped run in which one snap is released for retry, and assert that `delays` ends in the backoff.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always, ran); security dropped (no critical path)
Findings log: written

The lead checked each member's claim against the code. No member raised a BLOCK. The zero-context reviewer's REQUEST_CHANGES on the second erase holds as a fact, and I re-rated it to SUGGEST for the reasons under F-m1. Several citations from the zero-context reviewer pointed at diff positions, not file lines (`commands.py:470`, `:482`, `:420`, `http/snaps.py:655`). The rows below give the real file lines. Four members reported the KEDA count of invisible messages, so it is one deferred row (RT48). The second opinion's question about the uploads lifecycle rule is answered by the code, so that row is dismissed (RT51).

- RT40 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/commands.py:139 | Second erase comment says completion erases again; completion only clears blob names, so a raced rendition outlives a failed second erase until the 90-day proofs rule
- RT41 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_erasure_commands.py:1 | The raising second erase test cannot prove a later erase because none happens; folded into RT40
- RT42 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/jobs/media.py:88 | No test reaches the loop else arm with a released snap waiting; a capped run with a retried snap should assert the backoff delay
- RT43 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/commands.py:247 | The read check does not refuse a ready snap of an owner whose deletion is requested; the blob is already erased, so the signed URL reaches nothing
- RT44 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/commands.py:259 | The planning-week hiding rule and a partner who left the pact have no command or route test
- RT45 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/snaps.py:62 | The byte_size schema bound uses DEFAULTS at import while check_upload uses runtime settings; a raised snap_max_mb is refused by the schema first
- RT46 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/commands.py:197 | The refusal branch blob delete is unguarded; a storage error answers 500 and the snap stays pending, so a retried complete refuses again
- RT47 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/commands.py:162 | The upload SAS stays writable until it expires, so an owner can overwrite after complete; the job rechecks size and format, as DECISIONS item 4 states
- RT48 | NOTE | deferred | deploy-step | af-reviewer | test | infra/main.bicep:893 | The KEDA queue rule sets no queueLengthStrategy; if invisible messages count, a delayed re-wake starts empty executions during the backoff; first hosted check
- RT49 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_snap_commands.py:177 | The race test does not pin the raw blob: the pre-check expiry path deletes it, the SQL guard path leaves it to the one-day uploads rule
- RT50 | NOTE | confirmed | - | af-reviewer | test | .claude/workflows/wf-wave.js:913 | Platform: the test lens globs match no test_*.py file, so lensFiles was empty for this Python repo; a platform glob fix may be worth a slice
- RT51 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | infra/main.bicep:242 | Asked to confirm an uploads lifecycle rule backs an expired never-completed snap; the one-day uploads rule exists and verify checks storage
- RT52 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/jobs/media.py:88 | At the batch cap with nothing left the else arm still re-wakes at once, so one empty execution can follow; bounded by the cap
- RT53 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:91 | A secret-scan allowlist entry for a hit in a plan log committed on main by wp7 is outside the plan file list; recorded as a deviation for David
- RT54 | NOTE | deferred | deploy-step | af-crosscheck | fidelity | services/api/cotraining/adapters/azure/queue.py:83 | Put Message visibilitytimeout is checked only as a URL, not against the live service; joins DECISIONS item 18 VERIFY list
- RT55 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/erasure/commands.py:138 | A raising second erase is logged and answered per plan Open Decision 1 option 2, taken unattended; David may override

## Lower-confidence notes (below report threshold)

Confidence 50–79: listed for the record, not filed as findings. (Below 50 is left out.)

- KEDA azure-queue counting invisible messages. Evidence: infra/main.bicep:885-893. Confidence: 70/100. I recall that KEDA's azure-queue scaler counts all messages unless `queueLengthStrategy` is `visibleonly`, but I could not check that offline against the Container Apps KEDA version. If it is right, the 30 s delayed message starts about two empty executions before it turns visible. The waste is bounded, and no snap is lost.
- Partner read of a deletion-requested owner's snap (RT43). Evidence: commands.py:247. Confidence: 60/100. The blob is already gone, so the exposure is a dead URL plus the snap's metadata. This is round-0 code.

## Documented Deviations (not findings)

- The secret-scan allowlist entry in `scripts/secret-scan.mjs`. Rationale: main is red on `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, an environment variable name. I confirmed that line on main. The log is another slice's and is read-only, and the entry is the narrowest form. David may prefer a fix on main. (changes log, Additional or Deviating Changes)
- The Step 1.4 negative control was run with the fake guard removed too (defence in depth). The budget test's delay is 0, and a new inside-the-backoff test pins the backoff delay. `infra/AGENTS.md` changed. The self-test count went from 6 to 8. `scan_allowlist.py` lost a blank line to ruff format. Rationale: each one is given in the changes log.

## Outstanding (not findings)

- Manual check: a delayed Put Message (`visibilitytimeout`) wakes the hosted media job after the delay, and KEDA does not count it before then. Pending human verification on the first hosted run (DECISIONS item 18, `docs/DEPLOY.md`).
- Manual check: the product choice on F-m8 (best-effort second erase). Pending David. Read it together with F-m1: its stated premise is wrong, and its residual matches option 1's.

## Validation Re-run (if performed)

- `node infra/verify.mjs`: pass ("all checks ok", storage access ok)
- `node infra/verify.mjs --self-test`: pass (exit 0)
- `uv run --frozen pytest tests/app/test_snap_commands.py tests/test_media_job.py tests/app/test_erasure_commands.py tests/test_azure_queue.py tests/http/test_media_routes.py`: pass (53 passed)
- I did not re-run the full `node scripts/check.mjs`, to keep clear of the parallel wave's shared database. The changes log records its third run, with the slice staged and its own log file, as exit 0, "all 18 steps ok (--fast)", 2821 pytest passed. `--fast` is the default for `check.mjs` (`scripts/check.mjs:4`).

Checks against the task and the earlier rounds, verified in the code:

- F-M3. `complete` refuses at or after `upload_expires_at` (`commands.py:184-191`). `_MARK_UPLOADED` requires `upload_expires_at > :at`, the exact complement of `_COUNT_OPEN` (`adapters/db/snaps.py:68-76`). A mark refused while the row is still pending gives 409 `upload_expired` (`commands.py:200-205`).
- F-m7. One re-wake at the end of a run, delayed by the backoff after a released snap (`jobs/media.py:67-95`). A clean end or a failed claim posts none.
- Merge resolutions. The media job has its own `mediaSecretNames`, `mediaSecretRefs` and `mediaEnv` (`infra/main.bicep:516-528`). Its block uses them (`:902`, `:914`), with no tick list, no Expo token and no push switch. `tickSecretNames` keeps the Expo term (`:477`). `scan_allowlist.py` keeps both entries.
- Earlier fixes. `_FINISH_READY` still refuses a requested deletion (`adapters/db/snaps.py:99-104`). The storage hardening checks pass in verify. The retry and processor tests pass in the chain the log records.
- Research fidelity. The research commit e316212 equals HEAD, so its citations have not drifted. I spot-checked `snaps.py:68-92`, `media.py:46-80` and `main.bicep:477`.

## Follow-Up Work

### Deferred from scope (planned)

- The tick's re-wake of `uploaded` and stale `processing` rows (DECISIONS W14a item 17). Source: plan Out of Scope.
- The client's handling of 409 `upload_expired` in `apps/mobile`. Source: plan Out of Scope.

### Discovered during review (new)

- F-m1: correct the second-erase comments, and record or close the residual. Severity: Minor.
- F-m2: test the else arm with a released snap. Severity: Minor.
- Consider `queueLengthStrategy: visibleonly` on the media job's scale rule, after the hosted check shows how KEDA counts. Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
