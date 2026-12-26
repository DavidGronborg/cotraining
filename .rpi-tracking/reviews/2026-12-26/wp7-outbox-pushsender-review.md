<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: review:wp7-outbox-pushsender -->
# Review: wp7-outbox-pushsender (transactional outbox, PushSender port, tick drain, quiet hours)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp7-outbox-pushsender-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp7-outbox-pushsender-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp7-outbox-pushsender-research.md`
**Reviewed at commit:** 2a8fe8e87147f8764f4bb9d4341419688219e107 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp7-outbox-pushsender of C:/dev/cotraining; round 2 reviewed the staged tree after rework 2)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4 open (F-m5 kept from round 1; F-m6, F-m7 and F-m8 new in round 2). Round 1's F-M1 and F-m1 to F-m4 are fixed.

Round 2 verdict. The round-1 Major is fixed. The drain applies quiet hours again when it claims a row and on every retry (`services/api/cotraining/app/outbox.py:254` and `:279`). It has tests on the fake and on Postgres, and the changes log records negative controls. The other round-1 Minors are fixed or were kept as options. The zero-context reviewer raised one REQUEST_CHANGES. I confirmed it, but downgraded it to Minor (F-m6). It is a residual case of round 1's F-m1, which was rated Minor on the same reachability grounds: it needs a host I/O error on a zone file, or a row written out of band, and no sender is wired before the WP4 gate. Plan coverage, the validation evidence, the D6 bounds and the task's two required negative controls all check out.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None open. Round 1's F-M1 (RT1, RT15) is fixed; see Re-review 2.

### Minor

- **F-m5 (RT19), kept from round 1:** Necessity option: production only ever passes `None` to `build_outbox_drainer`. See `services/api/cotraining/composition.py:101`. Confidence: 85/100. The implementer kept it, as round 1 allowed: it is plan Step 4.1.
- **F-m6 (RT22):** An `OSError` from `ZoneInfo` escapes the failed-pass guard. See `services/api/cotraining/app/outbox.py:157`. Confidence: 85/100.
  - Why: check #3 (convention) and the zero-context reviewer. `_read_payload` catches only `(ZoneInfoNotFoundError, ValueError)`. The project's own validator, `cotraining/http/fields.py:37`, also catches `OSError`. DECISIONS W4 decision 22 explains why: the catch is reachable, because `ZoneInfo` reads the host's zoneinfo first, and a file it cannot read raises `PermissionError` or `IsADirectoryError`.
  - What happens in the drain: `_deliver` raises (line 247), and the `except Exception` at line 190 sends the row to `_record_failure`. That function calls `_read_payload` again at line 238, outside any guard, so the error escapes `drain_once`. `drain_loop` logs it (`jobs/tick.py:50`). The row's attempts never grow, so the give-up at line 233 is never reached, and the row is claimed first on every beat. That is the head-of-line block decision 13 says it removes.
  - Recommended action: add `OSError` to the except tuple at line 157, with a loader test like the one W4 decision 22 describes. This is a fix-now item, not deferred. The status stays Complete because the sender is unwired and the trigger is rare. The integrator or the Expo slice should fix it before a `PushSender` is wired.
- **F-m7 (RT27):** The `drain_error` retry's move out of quiet hours has no test. See `services/api/cotraining/app/outbox.py:240`. Confidence: 90/100. Both raising-pass tests start at 11:00 local (`tests/app/test_outbox_drain.py:16`, `:396`, `:414`), and their backoff stays under 16 minutes. Deleting line 240 therefore fails no test, and none of NC-A to NC-G patches it. Add a raising-pass test near 22:00 local, with a negative control.
- **F-m8 (RT36):** Necessity option: `QuietPolicy.exempt` and the per-row `quiet` key have no producer until W16. See `services/api/cotraining/domain/quiet_hours.py:35`. Confidence: 85/100 that the claim holds. Keeping it is defensible: it is small and tested, and decision 12 needs the policy in the payload anyway. This is an option, not a verdict.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, a different tier from the implementer, opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

How I verified round 2:
- No member raised a BLOCK. I fact-checked every second-opinion claim against the code.
- The zero-context and second-opinion citations again used diff line numbers (for example `outbox.py:694`, and `quiet_hours.py:985` in a 79-line file). The new rows cite the real source lines.
- Rows RT1 to RT21 keep their round-1 fields. Only the status changed, to `fixed` where I read the fix in the round-2 tree:
  - RT1 and RT15: `outbox.py:254` and `:279`, with the tests at `tests/app/test_outbox_drain.py:290` and `:310`.
  - RT2: `outbox.py:187` to `:244`, with the tests at `:396` and `:414`.
  - RT4, RT12, RT16 and RT21: `jobs/heartbeat.py:67` and `jobs/tick.py:21`.
  - RT9: the changes log's NC-C, NC-D and NC-E.
  - RT10: `tests/test_tick.py:145`.
- One claim is dismissed. RT37: `ERROR_CODES` is pinned by `tests/app/test_outbox_drain.py:264`, and plan D-7 names the set.
- The row RT40 is the fidelity check's note that the top status block was stale. This rewrite deals with it.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:181 | A retry is rescheduled at now plus backoff with no quiet-hours check, and a late claim sends whenever claimed, so a push can go inside the recipient quiet window against AC-7.3
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:165 | A row whose processing raises rolls back, stays the oldest due row and is claimed first on every beat, starving every message behind it
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/tick.py:58 | The heartbeat is written only after a whole drain pass; with a slow real provider a pass can outlast the healthcheck, a point for the Expo slice
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/jobs/tick.py:21 | The tick imports the private heartbeat name _StopOnSignal under a public alias; expose a public name in heartbeat.py
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:90 | A render, zone or quiet-hour setting error inside enqueue_push rolls back the causing command itself, not only the notification
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/outbox.py:56 | Marking a row sent leaves last_error from an earlier retry in place, so a query on last_error alone miscounts failures
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:171 | A row is sent when any device accepts, and a user with no device is given up at once with no grace period; decision 4 states both
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/tick.py:20 | The tick now imports composition and its adapters at import time even on the idle path; harmless because one image serves all entrypoints
- RT9 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/domain/test_quiet_hours.py:43 | Quiet hours and the backoff and give-up rules have exact-value tests but no recorded negative control
- RT10 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/jobs/tick.py:74 | The run_tick branch with a drainer is never executed by a test; low risk while no sender exists
- RT11 | NOTE | confirmed | - | af-reviewer | test | - | The test lens files list was empty because the lens globs are platform specific; the services api tests were reviewed under the pinned lens instead
- RT12 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/jobs/tick.py:21 | The tick depends on the private heartbeat name _StopOnSignal; a rename there breaks the tick at import time
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/outbox.py:93 | An invalid stored zone name would roll back the whole command; the HTTP layer validates zones with the Timezone type, so this needs a row written another way
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/jobs/tick.py:20 | The tick needs the auth and JWT dependencies at import time; services api AGENTS.md says one image runs all four entrypoints, so this holds
- RT15 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/outbox.py:181 | A retry is scheduled at now plus backoff with no quiet-hours check; the same defect as RT1, filed under F-M1
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/jobs/tick.py:21 | The tick imports a module-private heartbeat name; expose it publicly
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/jobs/tick.py:58 | The heartbeat stays fresh while every drain fails, so only the log line shows a failing drain
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/outbox.py:56 | A row sent after retries keeps its last_error, so readers must check sent_at first
- RT19 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/composition.py:101 | necessity: build_outbox_drainer is only called with None in production, so its sender branch waits for the WP4 gate; keeping it is plan step 4.1
- RT20 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:316 | Documented deviation: the invalid token outcome was renamed unregistered to avoid secret-scan and S105 flags, recorded as decision 11
- RT21 | NOTE | fixed | - | af-crosscheck | fidelity | services/api/cotraining/jobs/tick.py:21 | The tick imports the private heartbeat name under an alias; a public name would be cleaner but is not required
- RT22 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:157 | The payload reader does not catch OSError from ZoneInfo, unlike http fields.py; the failure step reads the payload again unguarded, so such a row blocks every beat
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/outbox.py:77 | A payload that is not a JSON object raises inside claim_next, before any row id is known, so that row would also block every beat; needs an out-of-band write
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:262 | Sends to a user devices run one after another under the row lock with no timeout; the Expo adapter slice should add a per-send timeout
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:259 | A recipient with no device at claim time is given up at once with no retry; W16 triggers should know, as decision 4 states
- RT26 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:113 | build_outbox_drainer creates an engine that nothing disposes when the loop stops; matters only once a sender is wired
- RT27 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/outbox.py:240 | The drain_error retry move out of quiet hours is untested: both raising-pass tests run at 11:00 local, so deleting the line fails nothing
- RT28 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/outbox.py:229 | The failure step branch that returns skipped, when the row is held elsewhere or already settled, has no drainer test
- RT29 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_outbox_store.py:224 | On Postgres only claim by id is tested; the full failed-pass path as ct_jobs is covered on the fake only
- RT30 | NOTE | confirmed | - | af-reviewer | test | - | The test lens files list was empty again because the lens globs are platform specific; the services api tests were reviewed under the pinned lens
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/jobs/tick.py:47 | The drain loop runs until a signal, but the hosted tick is a 5-minute cron job with a 240 s replica timeout, so it is killed mid-pass; at-least-once covers it
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0004_notification_outbox.py:74 | The devices column grant to ct_jobs matches grants.py and the token query, and the downgrade revokes the same columns
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/outbox.py:113 | Enqueue loads the recipient zone inside the command transaction, so an unknown stored zone aborts the domain command; the drain side gives it up instead
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/outbox.py:79 | The dedupe key has no recurrence part, so a trigger that may repeat for one entity must put a period or occurrence id in entity_id
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/outbox.py:20 | Delivery is at least once and the push port carries no idempotency key; the Expo adapter should derive a message id from the outbox row id
- RT36 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/quiet_hours.py:35 | necessity: the exempt policy and the per-row quiet key have no producer until W16; small and tested, so keeping it is defensible
- RT37 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/outbox.py:61 | necessity: the fixed error-code set looked broader than needed; dismissed because a test pins the set and plan decision D-7 names it
- RT38 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/ports.py:438 | The plan named the dead-device outcome invalid_token and the code uses unregistered; decision 11 and the changes log record why
- RT39 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/outbox.py:203 | Round 2 adds quiet hours at claim and retry plus drain_error and malformed handling beyond the plan, recorded as W5 decisions 12 and 13
- RT40 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/reviews/2026-12-26/wp7-outbox-pushsender-review.md:13 | The review log top status still read the round-1 verdict; the lead rewrites it to the round-2 verdict

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The send still runs while the row lock and the transaction are open. See `services/api/cotraining/app/outbox.py:262-265`. Confidence: 60/100. DECISIONS W5 decision 4 tells the Expo slice to revisit it. RT24 records the missing per-send timeout.

## Documented Deviations (not findings)

From round 1, unchanged:
- `PushOutcome.invalid_token` became `unregistered` (DECISIONS W5 decision 11).
- `OutboxRecord` carries only the columns `ct_jobs` may read (the plan's grant choice D-6).
- The CHECK constraints are named `ck_*`, which mirrors 0003.
- The fall-back DST test uses 02:30.
- `no_device` gives up without incrementing `attempts`.
- `test_outbox_store.py` uses a fresh database per test.
- Six tests were added beyond the plan's list.

New in round 2:
- `heartbeat.py` now changes: `StopOnSignal` is public. The plan said the file stays unchanged, and the review recommended the change.
- The drain port gains `claim` and `mark_held`, and the payload gains `tz` and `quiet` (W5 decision 12 amends decision 3). Revision 0004 and its grants are unchanged.
- `DrainReport` gains `held`, and the tick's log line gains `held=`.
- A pass that raises is counted as a `drain_error` attempt in a fresh unit, and an unreadable payload is given up as `malformed` (W5 decision 13).

## Outstanding (not findings)

- Pending human verification: David reads DECISIONS W5 decisions 6 and 7 (the Expo adapter waits for the WP4 gate; `ct_jobs` reads push tokens).
- Pending human verification: David accepts the proposed numbers (22:00-07:00, 5 attempts, 60 s base, 3600 s cap, batch 50), in decisions 4 and 8.
- Pending human verification: David reads DECISIONS W5 decisions 12 and 13 (round 2).
- `delivery/cotraining/MIGRATION-PLAN.md` needs an entry for revision 0004. That file is in the platform repository, and writing it is the main session's job.
- F-m6 and F-m7 are small fixes inside this slice's files. Make them before a `PushSender` is wired: in a follow-up round, or in the Expo slice.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest -q -o addopts="" tests/app/test_outbox.py tests/app/test_outbox_drain.py tests/domain/test_quiet_hours.py tests/test_tick.py tests/test_settings.py`: pass, 146 passed.
- `uv run ruff check cotraining tests`: pass. `uv run mypy`: pass, no issues in 146 source files.
- Not re-run: `node scripts/check.mjs --full`, the Postgres suite and the negative controls. The changes log records:
  - round 2 with the 26 files staged: exit 0, 1502 passed, 0 skipped;
  - NC-A to NC-G and the task's NC-1 to NC-3, each failing, then restored to a 0-line diff;
  - a final `check.mjs --full`: exit 0.
- `git diff --cached --stat` in the worktree: 26 files, 2504 insertions, 44 deletions. That matches the changes log.
- Plan coverage: all 35 plan steps are `[x]` in the changes log's step table.
- Research commit = review commit (2a8fe8e), so citation drift is not possible.

## Re-review 2

Work list: round 1's F-M1 and F-m1 to F-m5.
- **F-M1:** fixed. `_deliver` holds a row claimed inside the window (`outbox.py:254-257`), and every retry's `send_after` goes through `release_at` (`:279`).
- **F-m1:** fixed. A pass that raises is recorded in a fresh unit (`:190-193`, `:220-244`). A residual case remains: an `OSError` from `ZoneInfo` (F-m6).
- **F-m2:** fixed. `StopOnSignal` is public.
- **F-m3:** fixed. Negative controls are recorded for quiet hours, the backoff and the give-up.
- **F-m4:** fixed. `tests/test_tick.py:145` runs `run_tick` with a drainer.
- **F-m5:** kept as an option.

New in this round: F-m6, F-m7 and F-m8 (Minor) and ten notes. No scope change goes beyond the rework list without a deviation entry in the changes log.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- The `ExpoPushSender` adapter waits for the WP4 gate. When it lands:
  - revisit the lock held during the send, and the per-pass heartbeat (RT3);
  - add a per-send timeout (RT24) and an idempotency key derived from the row id (RT35);
  - dispose the drain engine on stop (RT26);
  - fit the drain loop to the cron job's 240 s replica timeout (RT31).
- Later slices: trigger wiring, the per-trigger quiet policy and silent live snaps (W16, which should also read RT25 and RT34), and outbox erasure and retention. Source: DECISIONS W5 decisions 9 and 10.

### Discovered during review (new)

- F-m6: catch `OSError` in `_read_payload` (RT22). Optionally also coerce a payload that is not a mapping in `_record` (RT23). Severity: minor.
- F-m7: add a test for the `drain_error` retry near 22:00 local (RT27). Severity: minor.
- Clear `last_error` on send, or document that readers check `sent_at` first (RT6, RT18). Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
