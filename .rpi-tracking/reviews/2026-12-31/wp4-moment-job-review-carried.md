<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-moment-job | agent: review:wp4-moment-job -->
# Review: wp4-moment-job (the moment job, E4-5; W15b)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-moment-job-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-moment-job-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-research.md`
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d (the slice staged in the worktree C:/dev/af-wt/wp4-moment-job, repository cotraining, branch run/wp4-moment-job)
**Review date:** 2026-12-31

## Overall Status

⚠️ Needs Rework

- Critical: 1
- Major: 1
- Minor: 8

One critical finding: the mechanism assumes the tick's next ring can start a second execution while the first is still running, and the S-2 data the slice itself cites says it cannot. Later moments of a live session can then be lost silently. The fix changes the mechanism the plan chose, so the work goes back to the plan. The rest of the slice is sound: every plan step is done, the unit tests and the infra self-test pass on re-run, `fire_at` stays out of every event, log and message, the first-writer-wins on the outbox key holds, and the Bicep change stays as small as the task asked.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- **F-C1 (RT1):** A running execution blocks the next ring, so moments outside its one read are lost: `services/api/cotraining/app/moment/service.py:343` (one `due_moments` read per pass), `services/api/cotraining/app/moment/wake.py:41` (one ring per tick process), `infra/main.bicep:811-820` (azure-queue rule, `queueLength '1'`, no consumer). Confidence: 85/100
  - Why (check #2, research fidelity, and check #5 of the plan's own risk analysis): a pass reads `[start - 60 s, start + 360 s)` once and then runs until its last moment's window and grace close, up to 545 s. The next tick process rings about 300 s after the first ring. The S-2 raw file (`docs/spikes/results/S-2-jobs-moment-20261229T230357Z-raw.json`, trials 1 to 3) shows the scaler starting exactly one execution and no second one over about 100 two-second polls while the message sat on the queue, visible for more than 100 s of that, with that one execution running. That is KEDA's default job strategy: new executions = messages / queueLength - running executions. So a ring made while an execution runs starts nothing, and with `messagettl` 30 s (`settings.py:114`) the message has expired before that execution ends. Example: a moment A at start + 200 s keeps execution 1 alive to about start + 385 s. The same session's next moment B, at least `snap_min_gap_minutes` (5 min) later, falls at start + 500 s. That is outside execution 1's read, the second ring starts no execution, and by the third ring (about start + 600 s) B is more than `moment_late_catchup_seconds` (60 s) old, so `any_due` and `due_moments` never return it. B gets no trigger, no push and no `moment_missed`. Sessions draw several moments at least 5 minutes apart (`domain/moment_draw.py`), so this hits a real share of second and later moments, and two pairs' sessions can hit it too. DECISIONS items 2, 11 and 13, the plan's Risks ("at most two executions per moment by the horizon arithmetic") and the `wake.py` docstring all assume that overlapping executions start. No test can show this, because the fakes have no scaler. I verified the counting rule only against the S-2 data and KEDA's documented default strategy, not on a hosted run.
  - Recommended action: `/rpi-plan` re-plans the coverage. For example, the running execution keeps re-reading the due window each step and takes on new moments while its replica budget allows, so the next execution only has to start after this one has ended. Or the doorbell outlives a running execution, or the tick keeps ringing every beat after a refused start. Then add a test that pins it (a fake scaler that starts nothing while an execution runs), correct DECISIONS 2, 11 and 13 and the wake docstring, and make S-2 step 5b measure executions per ring and moments lost across back-to-back periods.

### Major

- **F-M1 (RT2):** An execution that dies after the trigger leaves a live push that can go out after the window: `services/api/cotraining/app/moment/service.py:197-205`, `services/api/cotraining/adapters/db/moment_jobs.py:38`. Confidence: 85/100
  - Why (zero-context, confirmed by the lead): the trigger, ack wait, drain, window-close give-up and missed record all live in one execution's memory. The due read skips any moment whose `snap_now` row exists. If the execution dies after the trigger commits (a database error in `drain_once` or `give_up`, an eviction), nothing gives the row up, and the tick's drain sends it whenever it is due, minutes after the 120 s window. DECISIONS item 10 accepts the lost `moment_missed`. It does not cover the late push, which breaks the plan's derived objective that a push never invites a capture after the window.
  - Recommended action: in the same rework, make the drain refuse a `snap_now` row past its window (for example an expiry instant in the payload the drain checks, which is drain bookkeeping with no migration), or record the residual case as a decision David accepts.

### Minor

- **F-m1 (RT3):** `give_up` returns false when another unit holds the row, and the job ignores that, so a send the tick holds at window close that ends in a retry stays live: `services/api/cotraining/app/outbox.py:248`, `services/api/cotraining/app/moment/service.py:199`. Confidence: 80/100. The same drain-side expiry as F-M1 closes it.
- **F-m2 (RT4):** `NoCaptureYet` is wired in production, so every hosted moment writes `moment_missed (window_expired)` until the media pipeline lands. This is documented (decision 7), but nothing marks it for a later consumer: `services/api/cotraining/app/moment/service.py:113`, `services/api/cotraining/composition.py:450`. Confidence: 80/100
- **F-m3 (RT5):** The wake docstring claims every drawn moment is covered by an execution that starts before it. F-C1 makes this false, and nothing ties the claim's margin to the interval: `services/api/cotraining/app/moment/wake.py:9`. Confidence: 90/100
- **F-m4 (RT11):** No test pins the edge margin and the late catch-up against the wake interval and the start latency, though DECISIONS item 2 relies on that relation: `services/api/tests/test_settings.py:230`. Confidence: 80/100
- **F-m5 (RT12):** No negative control is recorded for the AC-7.6 ended-session guard, the AC-4.7 not-before-`fire_at` check or the AC-4.10 missed record. The test lens asks for one per acceptance criterion: `services/api/tests/app/test_moment_service.py:304`. Confidence: 80/100
- **F-m6 (RT13):** A test comment describes a no-device drain, but the rig registers a device and the test exercises only the failing sender: `services/api/tests/app/test_moment_service.py:331`. Confidence: 95/100
- **F-m7 (RT19):** The doorbell TTL of 30 s is several KEDA polls long, so a pass that ends early (all moments lost or skipped) can start another empty execution. Choose the TTL again in the F-C1 re-plan: `services/api/cotraining/settings.py:114`. Confidence: 80/100
- **F-m8 (RT26):** Necessity option: `moment_wake_lead_seconds` is now read only by its own settings test and a comment in the S-2 harness. It can be dropped or kept: `services/api/cotraining/settings.py:105`. Confidence: 85/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); the fidelity member ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always, ran); security dropped (no critical path)
Findings log: written

The lead fact-checked each member's claims against the staged tree. Several zero-context and second-opinion citations pointed past the end of their file (for example `service.py:465` in a 364-line file, and `composition.py:948` in a 505-line file). Their claims held, so the rows below carry the line each claim really rests on. Fidelity read the task as met. The lead does not dispute any of its requirement rows on their own terms, but F-C1 shows that the "timing does not depend on a delayed queue message" row does not mean every moment is reached. Second opinion B's fan-out claim, and the cost claim that rests on it, are dismissed: the S-2 raw file shows the opposite behaviour, one execution with a message present. That same evidence is what F-C1 rests on. The zero-context REQUEST_CHANGES is kept as a Major finding: decision 10 covers only half of it.

- RT1 | BLOCK | confirmed | - | af-reviewer | lead | services/api/cotraining/app/moment/service.py:343 | One read per pass while a running execution blocks the next ring (S-2 saw one execution per present message), so a later moment outside the read and past catch-up never fires and leaves no record
- RT2 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:197 | An execution that dies after the trigger leaves no missed record and an unsent snap_now row the tick can send after the capture window
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:248 | give_up returns false when another unit holds the row and the job ignores it, so a send that ends in a retry stays live past the window
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:113 | NoCaptureYet is wired in production, so every hosted moment records moment_missed until the media pipeline lands; mark it where later consumers meet it
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/wake.py:9 | The docstring claims every drawn moment is covered by an execution started before it; untested, and false under overlapping executions
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:470 | build_moment_wake builds its own engine in the tick process, one more pool and an any_due query each beat
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/azure/queue.py:90 | The HTTPError branch returns the status without closing the error response; the failure stage is lost for other errors
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:187 | The lateness log line next to the platform timestamp gives fire_at after the moment fired; the secret-until-fired rule still holds
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:91 | The allowlist entry fixes another slice's plan log on the base and rides in this slice; documented as deviation 7 and DECISIONS item 14
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | infra/main.bicep:827 | The moment job gets the Expo token but runs no receipt check, so unregistered-device receipts for snap_now are never acted on
- RT11 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/test_settings.py:230 | No test pins edge margin and late catch-up against wake interval and start latency, which DECISIONS item 2 relies on
- RT12 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_moment_service.py:304 | No negative control is recorded for the ended-session guard, the not-before-fire_at check or the missed record
- RT13 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_moment_service.py:331 | The comment describes a no-device drain but the rig registers a device and tests only the failing sender path
- RT14 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_moment_job_store.py:80 | On Postgres only the half-open end of the due window is checked; the catch-up lower bound is exercised only on the fake
- RT15 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/moment/service.py:347 | No pass-level test counts a lost or skipped_ended outcome in the pass report line
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:91 | The secret-scan allowlist entry is out of the task scope; documented, David may want it as its own change
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/moment/service.py:113 | Until the media pipeline lands every window records moment_missed and every push goes; documented in DECISIONS 6 and 7
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/wake.py:41 | A session started after a ring in the same period can have a moment that fires late or is missed; F-C1 widens this case
- RT19 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/settings.py:114 | The 30 s doorbell TTL spans several KEDA polls, so a short pass can be followed by an empty execution; choose it again with F-C1
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/service.py:197 | A crashed owner leaves no moment_missed and no re-read; accepted in DECISIONS item 10
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:839 | The moment job now carries the tick env and the jobs database URL; verify.mjs pins exactly those refs; no leak
- RT22 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/settings.py:114 | Claimed one ring starts about six executions; the S-2 raw file shows one execution over about 100 polls with a message present
- RT23 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | infra/main.bicep:808 | Claimed the cost ignores per-poll fan-out up to maxExecutions; the S-2 data shows no fan-out while an execution runs
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/moment/service.py:174 | A late start up to the 60 s catch-up still triggers beyond the 15 s tolerance; lateness_ms lets S-2 count it
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/moment_jobs.py:38 | The due read skips a moment once its row exists, so a dead owner leaves no missed record; recorded as decision 10
- RT26 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/settings.py:105 | necessity: moment_wake_lead_seconds is now read only by its own test and kept for old S-2 rows; dropping it is optional

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The changes log counts a mobile jest cache EPERM (`features/today/TodayScreen.test.tsx`) as the task's load-flake retry. The task's rule names a jest timeout, not an EPERM. The retry gave exit 0 and the slice touches nothing under `apps/`, so the verification stands — `.rpi-tracking/changes/2026-12-31/wp4-moment-job-changes.md:105` — Confidence: 60/100 — a reading of the retry rule, not a defect.

## Documented Deviations (not findings)

- The trigger command re-reads the session under its week lock (`locked_session`). Rationale: an End during the up-to-6-minute wait must be honoured (changes log deviation 1; DECISIONS item 14).
- The window-close give-up runs at `window_ends_at`, before the grace. Rationale: a retry must not invite a capture during the grace (deviation 2).
- `partner_first_name` is the partner's display name. Rationale: every `snap_now` variant renders `{partner}` (deviation 3; the plan's assumption A4 asked for this check).
- `DueMoment` has no zone or locale. Rationale: the command reads the owner from the pact (deviation 4).
- The test fakes live in the test modules, `tests/fakes.py` is unchanged, and the store takes an engine. Rationale: deviations 5 and 6.
- No advisory lock, no LISTEN adapter, no `--poll` mode, no tick re-check, against the research's items 6, 8, 9 and 12. Rationale: plan assumption A2, Out of Scope and Open Decisions. The unique dedupe key alone is the first-writer-wins, and the real-Postgres concurrent test shows it.
- `scripts/secret-scan.mjs` allowlist entry. Rationale: the base failed the scan on another slice's committed plan log (deviation 7; DECISIONS item 14).

## Outstanding (not findings)

- Manual: DECISIONS items 1 and 2 state the mechanism and its expected accuracy. Pending David, and item 2 must be corrected under F-C1.
- Manual: S-2 rows `job-moment-wake` and `job-moment-trigger` and steps 5 and 5b. Pending David. Under F-C1, step 5b should also count executions per ring and moments lost across back-to-back periods.
- Manual: hosted accuracy (50 of 50 within 15 s) and whether the queue accepts the managed-identity bearer put. These wait for David's next S-2 run (no az call in this slice).
- Manual: the diff touches no file under `apps/`, `alembic/versions/`, `pyproject.toml` or `uv.lock`. The lead read `git diff --cached --stat` against e316212 and confirms it.
- Records outside this repository that David holds: TECH-SPEC ADR-01 (the delayed message is superseded) and THREAT-MODEL T22 (the tick and the moment job send snap-now).

## Validation Re-run (if performed)

- `uv run --directory services/api pytest tests/app/test_moment_service.py tests/app/test_moment_wake.py tests/azure tests/test_settings.py tests/test_tick.py tests/test_moment_job.py tests/app/test_outbox_drain.py tests/app/test_notify_policy_table.py -q -p no:cacheprovider`: pass (282 tests, no database needed).
- `node infra/verify.mjs --self-test`: pass (every case ok, including "moment job given a role password" and "no tick job" 6).
- `node scripts/check.mjs` was not re-run: parallel wave slices share the database and the jest cache. The changes log records exit 0 on retry 1 with the slice staged.

## Follow-Up Work

### Deferred from scope (planned)

- The LISTEN `AckWaiter` and the `moment.ack` publisher. Source: plan Out of Scope (`wp4-live-channel`).
- The `snaps` read for `CaptureProbe` and a warm `MediaProcessor`. Source: plan Out of Scope (`wp4-media-pipeline`).
- A duplicate-free missed record after a crash and the tick re-check, waiting for the grants slice. Source: plan Open Decisions.
- S-2 harness automation of the two new rows. Source: plan Open Decisions.

### Discovered during review (new)

- The moment job carries the Expo token but runs no receipt check (RT10). Reason: the existing hosted-receipt limitation now covers a second sender. Severity: note.

## Iteration Path

- ⚠️ Needs Rework, findings indicate the plan was wrong → `/rpi-plan wp4-moment-job`.
