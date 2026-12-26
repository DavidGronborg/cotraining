<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: research:wp7-outbox-pushsender -->
# Research: wp7-outbox-pushsender (transactional outbox, PushSender port, tick retry, quiet hours)

**Commit:** 2a8fe8e87147f8764f4bb9d4341419688219e107
**Branch:** run/wp7-outbox-pushsender
**Repo:** cotraining (worktree of C:/dev/cotraining)
**Date:** 2026-12-26

CoTraining W5 slice for E7-1 / AC-7.1: an outbox written in the same transaction as the domain event that causes a notification, with a dedupe key (one cause, one message); a `PushSender` port with a recording in-memory fake only (D6: no Expo adapter, no network); a tick-job step that drains the outbox with backoff and a give-up limit; a pure quiet-hours function; a new alembic revision 0004 following the non-superuser admin pattern. Files cited are relative to `services/api/` unless prefixed. Verification the slice must pass: `node scripts/check.mjs --full` (CLAUDE.md "Commands"; the repo has CLAUDE.md, so its commands are used).

## Scope and Success Criteria

- Scope in: `notification_outbox` table (revision 0004) and its grants; `OutboxStore` port with an in-unit-of-work write path; `PushSender` port plus `RecordingPushSender` fake (tests); a drain function (`app/outbox.py`) and its call from the tick job; pure `domain/quiet_hours.py`; new settings keys and `test_settings.py` count; grants matrix entry; `test_migration_admin.py` and `test_migration.py` head pin; `services/api/AGENTS.md`; `docs/DECISIONS.md` section `W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)` including that the Expo adapter waits for the WP4 gate.
- Scope out: `ExpoPushSender`, any network call, Expo SDK dependency (D6); trigger wiring, nudges, call-outs, recipient resolution for each trigger (W16 `wp7-triggers-nudges`, `domain/push_copy.py:11-13`); `apps/`, `infra/`; `packages/contracts` (no route changes, so no regenerated contract).
- Assumptions (nobody could be asked):
  1. No command in the codebase maps to a trigger of the push catalogue (commands are identity and pact only: `app/pact/commands.py`, event kinds in `AGENTS.md` "Pact commands"), so no existing command is changed to enqueue; the slice proves the write path with a synthetic cause in tests. "Use the push copy catalogue where a trigger already exists" is read as: the enqueue helper renders text with `push_copy.render`, wired to no command yet.
  2. Quiet-hours numbers (22:00 and 07:00, AC-7.3) are new settings keys; the scan (`tools/scan.py`, AGENTS.md "The scan") forbids a literal equal to a settings default outside `settings.py`.
  3. Hosted tick still has no database secret (W4 hosting decision 5, `docs/DECISIONS.md`), so the tick step must be inert without `COTRAINING_DATABASE_URL`.
  4. The check chain needs Docker/compose Postgres for `tests/db` (`COTRAINING_REQUIRE_DB=1` under `--full`, `tests/db/conftest.py` docstring).
- Success criteria for this research:
  - The planner can write the table, grants, ports, drain algorithm and quiet-hours contract without re-investigating.
  - Both negative controls (drop the dedupe key; write the row outside the domain transaction) have a named test shape that fails under each.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp7-outbox-pushsender --term PushSender --term notification_outbox --term outbox --repo <worktree>` exited 0 with hits only of two kinds: (a) pickaxe/commit hits on `3c2f631` wp7-trigger-copy (push copy only; its docstring says "no sending ... the outbox belong to W16", `domain/push_copy.py:11-13`) and `739d8fd` wp0-skeleton (a port name), and `7bc22d6`/W3/W2 commits and tracking files that mention "outbox" in prose (design notes) - related, not the same change; (b) tracking-file hits of those same slices. `git branch -a --list "*outbox*"` shows only this branch; `git worktree list` shows no other worktree on this slice (w5-union is detached at the same commit). `git grep -i -e outbox -e PushSender` in source finds no code: `ls` of `cotraining/` shows no outbox module and `alembic/versions` holds only 0001 to 0003.
- Task kind: new - STAGE-INPUT `taskKind`; nothing like an outbox exists in code.
- Premise: N/A - new work; no existing behaviour is claimed. (Facts the plan leans on are cited under Evidence.)

## Research Questions

1. What is the table shape, and what do ARCHITECTURE and the existing revisions fix? (Answered: Evidence "Table".)
2. How does a handler write an outbox row in the command's transaction without breaking "exactly one event per command"? (Answered: "Transaction".)
3. Which roles need which grants, given that `ct_jobs` has only `domain_events` grants today? (Answered: "Grants".)
4. How should dedupe work, and what key format? (Answered: "Dedupe".)
5. What is the drain algorithm: selection, backoff, give-up, concurrency, and what happens with no device? (Answered: "Drain".)
6. What is the quiet-hours contract (AC-7.3), as a pure function? (Answered: "Quiet hours".)
7. How is the revision, its test pins and the admin pattern updated? (Answered: "Migration".)
8. What do the tests look like (fake store, db tests, negative controls)? (Answered: "Tests".)

## Selected Approach

**Outbox as a unit-of-work projection port (`uow.outbox`), drained by a pure-ish `OutboxDrainer` in `cotraining.app.outbox`, called by the tick job; quiet hours resolved at enqueue time by a pure domain function.**

**Rationale:** The unit of work already forwards projection ports (`identity`, `pacts`) over the one connection, and `run_command` commits them with the single event (`app/events.py:1-11,56-66`; `adapters/db/uow.py:50-58`). Adding `outbox` the same way gives atomicity (AC-X2 style) for free and keeps the "one event per command" rule untouched, because the outbox row is a projection write, not an event. Computing `send_after` at enqueue (quiet hours applied in the recipient's timezone, which `ct_api` can read from `users.timezone`) means the drainer needs no `users` access and `ct_jobs` stays narrow. `ARCHITECTURE` already names the table `notification_outbox` with `dedupe_key unique` (`design/ARCHITECTURE.md:263-271`, platform delivery record).

**Pattern reference:** `adapters/db/pacts.py` + `app/ports.py` `PactStore` (port, SQL adapter, in-memory fake in `tests/fakes.py:306-345`, grants in `adapters/db/grants.py`, revision `alembic/versions/0003_pacts.py`).

**Implementation impact (preview, not a plan):**

- `alembic/versions/0004_notification_outbox.py` (new; literals only; guarded schema CREATE grant like `0003_pacts.py:96-114`).
- `cotraining/app/ports.py`: `OutboxMessage`/`OutboxRecord` dataclasses, `OutboxStore` protocol, `PushSender` protocol, `PushResult`; `UnitOfWork.outbox`.
- `cotraining/app/events.py`: `_HandlerView.outbox` forward.
- `cotraining/app/outbox.py` (new): `enqueue_push` helper (builds dedupe key, renders copy, applies quiet hours), `OutboxDrainer.drain_once`, backoff function.
- `cotraining/domain/quiet_hours.py` (new, pure).
- `cotraining/adapters/db/outbox.py` (new `SqlOutboxStore`), `uow.py` (`outbox` property), `grants.py` (new entry).
- `cotraining/jobs/tick.py`, `cotraining/composition.py` (tick wiring; no `ExpoPushSender`), `settings.py`.
- `tests/fakes.py` (`InMemoryOutboxStore`, `RecordingPushSender`), new tests, `tests/test_settings.py`, `tests/db/test_migration.py:115`, `tests/db/test_migration_admin.py`.
- `AGENTS.md` of `services/api`, `docs/DECISIONS.md`.

## Evidence

### Codebase

Table
- Platform `delivery/cotraining/design/ARCHITECTURE.md:263-271` - `notification_outbox { id uuid, user_id uuid, kind text, payload jsonb "text only", send_after timestamptz, sent_at timestamptz, dedupe_key text "unique" }`; ER line 205 `users ||--o{ notification_outbox : receives`. The wave plan names the slice (`build/WAVE-PLAN.md:82`, "Outbox table, dedupe, `PushSender`/`ExpoPushSender`, tick retry, quiet-hours function"; the task text overrides the Expo part: port and fake only).
- The retry needs columns the architecture lacks: `attempts integer`, `last_error text` (a code, never a token or body), `given_up_at timestamptz`. `send_after` doubles as the next-attempt time. Recommended extra: `created_at`, `priority`/`bypass_quiet` is NOT stored (resolved at enqueue).
- `domain_events` is not touched; its append-only trigger (`AGENTS.md` last bullet) stays.

Transaction
- `app/events.py:92-112` - `run_command` opens one unit of work, runs the handler, appends the one event, commits; any exception rolls back (`events.py:110-112`). `_HandlerView` forwards `identity` and `pacts` only (`events.py:55-61`) and refuses `append`/`commit`/`rollback` (`events.py:70-77`). The outbox joins as a third forwarded property.
- `adapters/db/uow.py:50-58` - `identity` and `pacts` are built per access over `self.connection`; same shape for `outbox`.
- `tests/fakes.py:306-381` - `FakeUnitOfWork` snapshots stores on enter and restores on rollback; the in-memory outbox joins that snapshot/restore (this is what lets the fake prove atomicity).

Grants
- `adapters/db/grants.py:46-55,57-69` - `domain_events` is the only table where `JOBS` has an entry (`_EVENT_WRITER`); identity and pact tables give `ct_jobs` nothing (`0003_pacts.py:89-91` comment). So `ct_jobs` today cannot read `devices`. Drain needs: on `notification_outbox`, `SELECT, UPDATE (sent_at, attempts, send_after, last_error, given_up_at)`; on `devices`, `SELECT (id, user_id, expo_push_token)`; recommended also `ct_jobs INSERT` on the outbox (a tick step such as plan-not-set will enqueue later; W6 `wp3-planning-api` depends on this slice, `WAVE-PLAN.md:91`). `ct_api`: `SELECT, INSERT` on the outbox (it enqueues in the command's transaction) and no UPDATE/DELETE. `ct_readonly`: every column except `payload` (push text holds a partner's first name). `ct_erasure`: nothing now (ADR-05 erasure of outbox rows is a note for Potential Next Research).
- `tests/db/test_grants.py:1-8` - compares catalogs to `GRANTS` after `upgrade head`; a table without an entry fails, so `grants.py` and revision 0004 change together.
- Device rows hold the push token: `app/ports.py` `DeviceRecord.expo_push_token`; `IdentityStore.list_devices(user_id)` (ports.py). The drainer needs only a read on tokens; a new narrow `OutboxStore.devices_for(user_id)` (or a `DeviceDirectory` port) avoids giving the drain the identity store.

Dedupe
- Architecture `ARCHITECTURE.md:152`: `dedupe_key = snap_now:<moment_id>`; AC-7.1 "the same trigger for the same entity sends once"; AC-7.6 once per moment. Two partners can both receive the same trigger for one entity (Both-recipient triggers, `push_copy.py:42-61`), so a key without the recipient would drop the second partner's push. Recommend `f"{trigger}:{entity_id}:{recipient_id}"` built by one pure function; the table keeps `UNIQUE (dedupe_key)`, matching the architecture.
- SQL shape: `INSERT ... ON CONFLICT (dedupe_key) DO NOTHING RETURNING id`; the store returns `True` when inserted, `False` on a duplicate. A duplicate is not an error: the command's event is still written once.
- Negative control 1: the test-only variant that omits the key (a unique violation absent, `ON CONFLICT` removed, or a random key) must fail "one cause yields one message" (call the enqueue twice for one cause; expect one row and one send).

Drain
- No scheduler exists: `jobs/tick.py:1-17` is `run_job("tick", DEFAULTS)` idle heartbeat loop; `jobs/heartbeat.py` `run_idle`/`run_job` read the wall clock (jobs may, domain may not: `AGENTS.md` Boundaries). W4 hosting decision 5 (`docs/DECISIONS.md`, "The event jobs get no database secret") says the slice that gives a job database work adds its URL secret: the step is code-only and activates only when `COTRAINING_DATABASE_URL` is set; `infra/` is out of scope (David's).
- Algorithm (recommended): select rows where `sent_at IS NULL AND given_up_at IS NULL AND send_after <= now`, `ORDER BY send_after, id`, `LIMIT drain_batch_size`, `FOR UPDATE SKIP LOCKED`, in one transaction per row (claim, send via the port, then mark `sent_at` or record failure). `SKIP LOCKED` makes two overlapping ticks (cron every 5 minutes, ARCHITECTURE 2.3) safe. Outcomes of a `PushSender.send(token, message)`: `delivered`, `retryable` (provider/network), `invalid_token` (device gone: drop from consideration, row sent as `no_device`/given up, not retried). With zero devices: mark `given_up_at` with `last_error='no_device'`.
- Backoff: `delay = min(base * 2**attempts, cap)`, `send_after = now + delay`, `attempts += 1`; at `attempts >= outbox_max_attempts` set `given_up_at`. A pure `retry_delay(attempts, settings)` in the domain or app module; numbers in settings (proposed keys: `outbox_max_attempts=5`, `outbox_backoff_base_seconds=60`, `outbox_backoff_cap_seconds=3600`, `outbox_drain_batch=50`).
- Delivery semantics: at-least-once (a crash between send and `sent_at` re-sends once); stated in DECISIONS. Expo's own idempotency is not assumed (no Expo call is verified in this slice, D6).
- The D6 bound is `AGENTS.md` last-but-two Boundaries bullet "D6: no camera, upload, queue consumption, push or WebSocket code before C1 to C4 close": the port and fake are not push I/O; `ExpoPushSender` is `adapters.push` in the architecture (`ARCHITECTURE.md:83`) and is not created.

Quiet hours
- `domain/zone_time.py:1-59` - pure helpers take a `tzinfo`; `local_to_utc(day, at, tz)` (fold 0, gap maps forward) and `local_date`. They are enough to build the function with no tz database read; the caller resolves `ZoneInfo(user.timezone)`.
- AC-7.3 (platform `SPEC.md:199`): scheduled pushes in 22:00 to 07:00 local move to 07:00; partner nudges held to 07:00; snap-now, proof-to-verify, session-missed cannot be switched off and snap-now is never held; a partner live snap in quiet hours is delivered silently, not held. A11 `SPEC.md:386`. T22 (`THREAT-MODEL.md:89`).
- Contract (recommended): `quiet_hours.release_at(due_utc, tz, window)` returns `due_utc` when outside the window, else the next local window end (07:00) as an aware UTC instant; window start inclusive, end exclusive; the window spans midnight (22:00 to 07:00) so the test cases are: 21:59, 22:00, 23:59, 00:00, 06:59, 07:00; DST gap/overlap days (Europe/Copenhagen 2026-03-29 and 2026-10-25) via `local_to_utc`; a naive datetime raises `ValueError` (`zone_time.require_aware`). A separate `delivery_mode(trigger)` table (held / never held / silent) belongs to W16 wiring; in this slice the function takes a `policy` argument (`hold`, `exempt`) so the outbox can store the already-resolved `send_after`. Silent delivery is a payload flag (`sound: false`) only for the later adapter; not built now.
- Settings: `quiet_hours_start_hour=22`, `quiet_hours_end_hour=7` (new keys; the scan allows a number only in `settings.py`).

Migration
- `alembic/versions/0003_pacts.py:96-114` - literal `_SCHEMA_CREATE_GRANT`/`_REVOKE` `DO $$ ... IF NOT (SELECT rolsuper ...)` blocks; upgrade order: create tables, grant CREATE, `ALTER TABLE ... OWNER TO ct_owner` + `REVOKE ALL ... FROM PUBLIC` per table, revoke CREATE, then grants (`0003_pacts.py:117-125`). Downgrade `DROP TABLE IF EXISTS` reversed (`0003_pacts.py:128-130`). The revision header documents the admin facts (`0003_pacts.py:15-22`); 0004 copies the pattern and is a NEW revision, not an edit (W4 decision 13: in-place edits were allowed only because nothing hosted had applied 0001 to 0003; once applied, a new revision is required). It needs `down_revision = "0003"`, no import from `cotraining` (guarded by `tests/test_alembic_revisions.py`, AGENTS.md "Migrations").
- 0004 also needs a column-level grant on `devices` for `ct_jobs` (the table is owned by `ct_owner` since 0002); grants only, no ownership change, so no schema CREATE needed for that statement, but the new table's ownership change needs the guarded grant.
- Pins to move: `tests/db/test_migration_admin.py:111,130` (`[("0003",)]` to `("0004",)`), the table loops at `:115,:134` (add `OUTBOX_TABLES = ("notification_outbox",)`), the `STRIPPED` list (`:150-170`) gains `0004-without-schema-create` using `_strip` (`:174-181`); `tests/db/test_migration.py:115` (`"0003"`), its docstring line 3; `tests/test_layout.py` ADR check is unaffected. `tests/db/test_migration_admin.py:4-9` docstring names revisions 0001 to 0003.
- `tests/db/support.py` has helpers (`TestDb`, `upgrade`, `downgrade`, `url_for`) used by `test_pact_migration.py`; a new `tests/db/test_outbox_migration.py` mirrors that file.

Settings
- `tests/test_settings.py:104-108` - exactly the expected keys and `len(names) == 74` with a composition comment; the new keys (proposed 6: `quiet_hours_start_hour`, `quiet_hours_end_hour`, `outbox_max_attempts`, `outbox_backoff_base_seconds`, `outbox_backoff_cap_seconds`, `outbox_drain_batch`) take it to 80 and add EXPECTED entries (`tests/test_settings.py:~95-100`).
- `settings.py:63` `nudges_per_day`, `callout_after_minutes` already exist; no quiet-hours key exists (grep of `quiet` in `settings.py` is empty).

Composition
- `composition.py:49-88` builds `Container` for the HTTP graph only; wiring the sender into it is not needed for HTTP. The tick job builds its own graph (engine, `SqlUnitOfWork`, `SystemClock`, a recording/log-only sender). Production sender: until the WP4 gate a `NullPushSender`-style adapter would be a second fake in production code; recommended instead that the tick step refuses to run (logs "push sender not configured") when no sender is injected, so nothing can send. `tests/test_composition.py` must still pass (never a seeded random source, T7).

### External

- None. No Expo SDK, API or URL was consulted: D6 forbids it and no claim here depends on Expo behaviour. (verified 2026-12-26)

### Conventions Observed

- Port + SQL adapter + in-memory fake + grants entry + revision per table - `app/ports.py` `PactStore`, `adapters/db/pacts.py`, `tests/fakes.py:306-345`, `adapters/db/grants.py:123-153`, `0003_pacts.py`.
- Revisions are frozen literal history; `tests/test_alembic_revisions.py` guards imports; grants mirrored in `grants.py`, compared by `tests/db/test_grants.py`.
- Numbers only in `settings.py` (`tools/scan.py`, AGENTS.md "The scan"); new keys move the `test_settings.py` count.
- Time and randomness injected; domain pure (`domain/zone_time.py` takes `tzinfo`, no tz read).
- One event per command, proven on fakes and on the database as `ct_api` (AGENTS.md "One event per command"); a new command adds a row to both - here the outbox write gets the same twin tests.
- Synthetic names only (`example.test`, `user-synthetic-a`); secret-scan `generic-assignment` forbids long literals assigned to names containing `token`, `secret`, `password` (AGENTS.md "Identity tests"): the fake push token in tests must be built from a call or neutral name.
- Line endings LF; text-parsing tests fold `\r\n` (CLAUDE.md Rules).

Tests
- Fake level: `InMemoryOutboxStore` joins `FakeUnitOfWork` snapshot/restore. Tests: (1) one cause enqueued twice gives one row and one send (negative control 1: remove dedupe from the store/key builder and see it fail); (2) atomicity: a handler that enqueues then raises leaves no outbox row and no event; a command that commits leaves exactly one event and one row; negative control 2: a variant that writes the row through a separate unit of work (outside `run_command`'s transaction) makes the "rolled back command leaves no row" test fail; (3) drain: success marks `sent_at`; retryable failure sets `send_after = now + delay`, `attempts+1`; give-up at the limit; `invalid_token`/no device given up with a code; a row not yet due is not sent; a given-up row is never picked again; (4) quiet hours table; (5) `RecordingPushSender` records `(token, message)` in order and can be told to fail N times.
- DB level (`tests/db`, compose Postgres, as `ct_api` and `ct_jobs`): unique violation absent via `ON CONFLICT`; row written in the command's transaction commits and rolls back with the event; `ct_jobs` can update only its columns and cannot read `payload` of nothing else; `ct_readonly` cannot read `payload`; `SKIP LOCKED` concurrency (two sessions claim disjoint rows).
- Negative-control restore instruction: `git checkout --` the touched file (memory note: verify the control's patch applied; a silent no-op passes).

### Sibling sites

Not applicable (task kind new).

## Alternatives Evaluated

### Alternative A: Outbox row written by the HTTP handler or job after `run_command`

- Summary: command commits the event; a second step inserts the outbox row.
- Pros: no change to `UnitOfWork` or `_HandlerView`.
- Cons: crash between the two loses the notification; the exact failure E7-1 exists to prevent.
- Rejected because: AC-7.1 and the task require "same transaction"; `run_command` already provides the transaction (`events.py:92-112`).

### Alternative B: Outbox row derived from the `domain_events` row (a relay that scans events)

- Summary: no outbox table; the tick scans new events and decides pushes.
- Pros: atomic by construction; one write.
- Cons: `ct_jobs` cannot read `domain_events` columns beyond `seq` (`grants.py:46-55`); payloads carry ids only so text and recipients need re-derivation; no `sent_at`/retry state; events are append-only so state cannot live there; contradicts ARCHITECTURE's explicit `notification_outbox` table.
- Rejected because: the architecture and wave plan name the table; the append-only trigger forbids per-event delivery state.

### Alternative C: Apply quiet hours in the drainer

- Summary: the drain reads each recipient's timezone and holds due rows.
- Pros: one place for the policy at send time; follows a user's later timezone change.
- Cons: `ct_jobs` would need `SELECT` on `users.timezone`; the policy (hold vs exempt) would need the trigger kind inside the drain; harder to test as a pure function of row data.
- Rejected because: resolving at enqueue keeps the drain narrow; trade-off (a timezone change after enqueue is ignored) is recorded as an open decision below.

### Alternative D: Unique key `(trigger, entity_id)` without recipient

- Summary: exactly as the AC wording reads.
- Rejected because: Both-recipient triggers (`push_copy.py:42-61`) would deliver to one partner only; the recipient belongs in the key, which still satisfies "one cause, one message per recipient".

### Alternative E: Ship a `LoggingPushSender` for production tick

- Summary: wire a log-only sender so tick can run end to end.
- Rejected because: it would mark rows sent without a push, silently dropping notifications once real users arrive; the fake stays in tests, and the tick step does nothing without an injected sender. Needs David only if he wants it.

## Open Decisions for the User

- Tick activation - recommended: the drain step is built and tested but the tick loop calls it only when `COTRAINING_DATABASE_URL` is set and a sender is injected (never in this slice, since no production sender exists); the infra secret for tick stays David's later change (`infra/` out of scope). Alternative: leave `tick.py` untouched and expose the step only as a function. Taken as recommended unattended.
- Quiet hours at enqueue vs at send - recommended enqueue (Alternative C rejected); consequence: a timezone change after enqueue does not re-time a queued push. Taken as recommended.
- `ct_jobs` grants widening - recommended `SELECT (id, user_id, expo_push_token)` on `devices` and `INSERT` on the outbox, column-narrow, no other identity table. This is a new access of push tokens by a job role; not a new category of personal data (tokens are already stored), so not an AC-X12 stop, but worth David seeing in DECISIONS.
- Outbox `payload` holds rendered push text containing the partner's first name - same personal-data category as `users.display_name`; recommended `ct_readonly` has no access to `payload`, and erasure of outbox rows is deferred (Potential Next Research). Not an AC-X12 stop (no new category).
- Setting names and values (22/7, 5 attempts, 60 s base, 3600 s cap, batch 50) are proposals; David may override.
- Delivery semantics at-least-once, stated rather than asked.

## Potential Next Research

- ExpoPushSender adapter - Reason: waits for the WP4 gate (C1 to C4 closed, S-1 to S-3 passed, D6); verify Expo's receipts/ticket API and per-request limits then. Reference: `docs/DECISIONS.md` (to be recorded), `ARCHITECTURE.md:83`.
- Erasure of outbox rows (ADR-05, `ct_erasure` grants and `PERSONAL_KEYS`) - Reason: payload carries a partner's first name. Reference: `AGENTS.md` last bullet, `design/ARCHITECTURE.md` roles table.
- Silent delivery and snap-now exemption policy per trigger - Reason: AC-7.3 and A11 belong to W16 `wp7-triggers-nudges`. Reference: `WAVE-PLAN.md:174`.
- Outbox retention/cleanup of sent rows - Reason: unbounded growth; DATA-MAP/RETENTION. Reference: platform `RETENTION.md`.
- Wiring the tick Container Apps job to the database secret - Reason: `infra/` is David's. Reference: W4 hosting decision 5.
