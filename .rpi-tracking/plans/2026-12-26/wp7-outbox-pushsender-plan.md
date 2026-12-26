<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: plan:wp7-outbox-pushsender -->
# Implementation Plan: wp7-outbox-pushsender (transactional outbox, PushSender port, tick drain, quiet hours)

**Research:** `.rpi-tracking/research/2026-12-26/wp7-outbox-pushsender-research.md`
**Date:** 2026-12-26
**Task kind:** new - STAGE-INPUT `taskKind`; research Start Gates: no outbox code exists (already-shipped NO)
Recurrence verdict: DOWN - the class "a notification lost or sent twice because its cause and its message are written separately" goes down because the outbox row is written through the unit of work inside `run_command`'s one transaction, a UNIQUE `dedupe_key` with `ON CONFLICT DO NOTHING` makes a second enqueue a no-op, and fake-level plus database-level tests with two proven negative controls fail if either is removed

Repository: `C:/dev/cotraining` (worktree `C:/dev/af-wt/wp7-outbox-pushsender`, branch `run/wp7-outbox-pushsender`, base `2a8fe8e`). Paths below are relative to the worktree; `services/api/` is written in full. Rules: the worktree's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md`. Run unattended: every decision below is taken on the research's recommendation unless "Open Decisions" says otherwise, and is logged there.

## Overview

Add the `notification_outbox` table (alembic revision 0004), an `OutboxStore` projection port written inside `run_command`'s transaction with a recipient-scoped dedupe key, a `PushSender` port with a recording in-memory fake only, an `OutboxDrainer` that the tick job can run with exponential backoff and a give-up limit, and a pure `cotraining.domain.quiet_hours` function, with no push I/O (D6).

## Objectives

### User Requirements

- "the transactional outbox (E7-1): an outbox table written in the same transaction as the domain events that cause a notification, with a dedupe key so one cause yields one message" — Source: STAGE-INPUT `task`; SPEC E7-1, AC-7.1
- "the PushSender port and the tick job's retry step that drains the outbox with backoff and a give-up limit" — Source: STAGE-INPUT `task`
- "the pure quiet-hours function (a message due inside the recipient's quiet hours in their timezone is held until they end)" — Source: STAGE-INPUT `task`; SPEC AC-7.3
- "Use the landed push copy catalogue (cotraining.domain.push_copy) for message text where a trigger already exists" — Source: STAGE-INPUT `task`
- "D6 bound: no push I/O before the gate, so build the port and a recording in-memory fake only; no ExpoPushSender, no network call, no Expo SDK dependency; record in DECISIONS that the Expo adapter waits for the WP4 gate" — Source: STAGE-INPUT `task`
- "A new alembic revision after 0003 that follows the non-superuser admin pattern of revisions 0001 to 0003 (guarded schema CREATE grant around owner changes), with services/api/tests/db/test_migration_admin.py's head pin and table list moved to it" — Source: STAGE-INPUT `task`
- "a new `W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)` section in docs/DECISIONS.md"; update `services/api/AGENTS.md`; settings keys with the `test_settings.py` key count — Source: STAGE-INPUT `task` (file ownership)
- "Verification: `node scripts/check.mjs --full` exits 0 with this slice's files staged; negative controls: drop the dedupe key and see the one-cause-one-message test fail; write the outbox row outside the domain transaction and see the atomicity test fail; restore with git checkout --" — Source: STAGE-INPUT `task`
- Bounds: synthetic only (`example.test` names), no secrets, no cloud call, no git remote, no push, realtime or network I/O; do not edit `apps/` or `infra/` — Source: STAGE-INPUT `task`

### Derived Objectives

- The outbox write is a projection write through `uow.outbox`, never a second event, so "exactly one event per command" (AC-X2) still holds — Derived from: research §Evidence "Transaction" (`app/events.py:55-61,92-112`)
- The dedupe key includes the recipient (`<trigger>:<entity_id>:<recipient_id>`), so Both-recipient triggers reach both partners — Derived from: research §Evidence "Dedupe", §Alternative D
- Quiet hours are resolved at enqueue into `send_after`; the drainer needs no `users` access — Derived from: research §Selected Approach, §Alternative C
- `ct_jobs` gets column-narrow grants: outbox SELECT/UPDATE of delivery columns and `devices (user_id, expo_push_token)` SELECT; `ct_readonly` never reads `payload` — Derived from: research §Evidence "Grants"
- The tick job runs the drain only when a `PushSender` is injected; none exists in production in this slice, so the hosted tick stays an idle heartbeat (W4 hosting decision 5: no database secret) — Derived from: research §Open Decisions "Tick activation", §Alternative E
- Every new number lives in `settings.py`; no new literal that the scan (`tools/scan.py`) would flag, and no edit to `tools/` (outside this slice's file ownership) — Derived from: research §Evidence "Settings"; planner check: a new default `7` would flag `cotraining/adapters/auth/ids.py:17` (`_VERSION = 7`)
- Every test that pins head `"0003"` moves to `"0004"` — Derived from: research §Evidence "Migration"; planner grep: `tests/db/test_identity_migration.py:203`, `tests/db/test_pact_migration.py:126` also pin it

## Root Cause and Fix

N/A - task kind new: no defect; an outbox does not exist yet (research Start Gates).

## Context

### Files this plan touches

Added:

- `services/api/alembic/versions/0004_notification_outbox.py` — add: the table, index, ownership and grants
- `services/api/cotraining/domain/quiet_hours.py` — add: pure `QuietPolicy`, `release_at`
- `services/api/cotraining/app/outbox.py` — add: `dedupe_key`, `retry_delay`, `enqueue_push`, `OutboxDrainer`, `DrainReport`
- `services/api/cotraining/adapters/db/outbox.py` — add: `SqlOutboxStore` (in-transaction insert), `SqlOutboxDrainUnit` (claim/mark in its own transaction)
- `services/api/tests/domain/test_quiet_hours.py` — add
- `services/api/tests/app/test_outbox.py` — add: enqueue, dedupe, atomicity on fakes
- `services/api/tests/app/test_outbox_drain.py` — add: drain, backoff, give-up on fakes
- `services/api/tests/test_tick.py` — add: tick loop with and without a drainer
- `services/api/tests/db/test_outbox_migration.py` — add: revision 0004 up/down, constraints, grants by role
- `services/api/tests/db/test_outbox_store.py` — add: dedupe, atomicity, drain, SKIP LOCKED as `ct_api`/`ct_jobs`

Modified:

- `services/api/cotraining/settings.py` — modify: six new keys
- `services/api/cotraining/app/ports.py` — modify: `OutboxMessage`, `OutboxRecord`, `OutboxStore`, `OutboxDrainUnit`, `PushMessage`, `PushOutcome`, `PushSender`; `UnitOfWork.outbox`
- `services/api/cotraining/app/events.py` — modify: `_HandlerView.outbox`, module docstring
- `services/api/cotraining/adapters/db/uow.py` — modify: `outbox` property, docstring
- `services/api/cotraining/adapters/db/grants.py` — modify: `notification_outbox` entry, `devices` gains `JOBS`, docstring
- `services/api/cotraining/jobs/tick.py` — modify: `run_tick`, the drain loop; docstring
- `services/api/cotraining/composition.py` — modify: `build_outbox_drainer`
- `services/api/tests/fakes.py` — modify: `InMemoryOutboxStore`, `InMemoryOutboxDrainUnit`, `RecordingPushSender`; `FakeUnitOfWork` gains `outbox` and its snapshot/restore
- `services/api/tests/test_settings.py` — modify: six `EXPECTED` entries, count 74 to 80
- `services/api/tests/db/test_migration_admin.py` — modify: head pin `0003` to `0004` (lines 111, 130), `OUTBOX_TABLES` in both table loops (115, 134), a `0004-without-schema-create` `STRIPPED` case, docstring
- `services/api/tests/db/test_migration.py` — modify: head pin line 115 and docstring line 3
- `services/api/tests/db/test_identity_migration.py` — modify: head pin line 203 and its comment
- `services/api/tests/db/test_pact_migration.py` — modify: head pin line 126 (only if it asserts head after `upgrade(head)`; if it asserts 0003 after an explicit `upgrade(..., "0003")`, leave it)
- `services/api/AGENTS.md` — modify: Boundaries, Migrations paragraph, an "Outbox" section
- `docs/DECISIONS.md` — modify: new section `## W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)` inserted before `## W4 decisions (slice wp1-identity-hosting, 2026-12-26)` (newest first, as the file orders them)

Read-only references:

- `services/api/alembic/versions/0003_pacts.py` — the admin pattern (`_SCHEMA_CREATE_GRANT`/`_REVOKE` at 114-130, upgrade 132-142, downgrade 144+)
- `services/api/cotraining/domain/push_copy.py` — `Trigger`, `Lang`, `render` (434)
- `services/api/cotraining/domain/zone_time.py` — `require_aware` (28), `local_to_utc` (40), `local_date` (46)
- `services/api/cotraining/jobs/heartbeat.py` — `run_idle`, `run_job`, `write_heartbeat`, `heartbeat_path`
- `services/api/tests/db/support.py`, `tests/db/conftest.py`, `tests/db/test_pact_store.py`, `tests/db/test_uow.py` — db test rig to mirror
- `services/api/tests/app/identity_support.py` — how synthetic devices and push tokens are built without tripping the secret scan
- `services/api/tools/scan.py`, `tools/scan_allowlist.py` — the literal rule (allowed anywhere: 0, 1, -1)
- `services/api/tests/test_entrypoints.py`, `tests/test_composition.py`, `tests/db/test_grants.py` — must keep passing unchanged

### Standards to follow

- `CLAUDE.md` (worktree) "Rules": no secrets, synthetic data only, D6 bounds, AC-X12 stop list; LF line endings, text-parsing tests fold `\r\n`
- `services/api/AGENTS.md` "Boundaries": domain pure (no clock, random, I/O); SQLAlchemy only under `cotraining.adapters`; jobs may read the wall clock; every state change through `run_command`
- `services/api/AGENTS.md` "The scan": an int literal equal to a settings default is allowed only in `settings.py` (0, 1, -1 anywhere). Every module this slice adds under `cotraining/` uses no other numeric literal: build hour/minute times with `timedelta`, never `60`, `2`, `24`
- `services/api/AGENTS.md` "Migrations": revisions are frozen literal history, never import `cotraining` (`tests/test_alembic_revisions.py`); `grants.py` mirrors the head (`tests/db/test_grants.py`)
- Secret scan `generic-assignment`: never assign a long string literal to a name containing `token`, `secret` or `password` in tests; build synthetic push tokens the way `tests/app/identity_support.py` does
- The port + SQL adapter + in-memory fake + grants + revision pattern of `PactStore` (`app/ports.py:268-313`, `adapters/db/pacts.py`, `tests/fakes.py:197-294`)

### External dependencies

- None added. Python 3.12 via `uv`, SQLAlchemy async + asyncpg, PostgreSQL 16 in compose (all already locked in `services/api/uv.lock`). No Expo SDK, no HTTP client, no network (D6; research §External: nothing consulted).
- Environment for verification: `uv sync --project services/api` and `npm ci` from the worktree root (fresh worktree), Docker with Compose for `--full`, a Bicep CLI for `infra/verify.mjs` (CLAUDE.md "Commands").

## Adjacent Code

- `services/api/cotraining/app/events.py:92-112` `run_command` — opens the one unit of work, appends the one event, commits or rolls back. Does not change: the outbox joins as a forwarded projection, so its write rolls back with the event for free.
- `services/api/cotraining/app/events.py:40-77` `_HandlerView` — forwards `identity` and `pacts`; changes: gains `outbox`, nothing else (append/commit/rollback stay refused).
- `services/api/cotraining/adapters/db/uow.py:50-58` — `identity`/`pacts` built per access over `self.connection`; changes: `outbox` the same way.
- `services/api/tests/fakes.py:306-376` `FakeUnitOfWork` — snapshot on enter, restore on rollback; changes: the outbox store joins the snapshot/restore (this is what the fake-level atomicity test relies on).
- `services/api/cotraining/adapters/db/grants.py` `devices` entry (95+) — today `API` and `READONLY` only; changes: `JOBS` gets `SELECT (user_id, expo_push_token)`. `READONLY` still never reads `expo_push_token`.
- `services/api/cotraining/app/identity/commands.py` device registration — writes `devices`; does not change (the drain only reads tokens).
- `services/api/cotraining/domain/push_copy.py:434` `render` — called by `enqueue_push`; does not change. DECISIONS W15 item 1 left "the outbox and quiet hours" to W16 `notify`; this slice takes them (WAVE-PLAN W5 line 82), recorded in DECISIONS; the module name `notify` stays free for W16's trigger wiring.
- `services/api/cotraining/jobs/heartbeat.py` `run_job`/`run_idle` — tick's idle path; does not change: `run_tick` reuses `write_heartbeat`/`heartbeat_path` for the drain loop and calls `run_job` when there is no drainer.
- `services/api/cotraining/jobs/moment.py`, `media.py` — sibling jobs; do not change.
- `services/api/tests/db/test_grants.py` — compares catalogs to `GRANTS` after `upgrade head`; does not change, and fails unless `grants.py` and 0004 agree.
- `packages/contracts/` — no route changes, so the generated contract does not change.

## Simplest Version Considered

The smallest change meeting the requirements: the table plus an `insert` through the unit of work with a UNIQUE key, a `PushSender` protocol with a recording fake, a drain function, a quiet-hours function, the revision and its pins. This plan adds three things beyond that, each because a requirement or bound needs it: (1) a separate `OutboxDrainUnit` port with per-row transactions and `FOR UPDATE SKIP LOCKED`, because the tick runs every 5 minutes and overlapping runs must not double-send (AC-7.1 "sends once"); (2) column-narrow `ct_jobs` grants on `devices`, because the drain must read push tokens and `ct_jobs` reads nothing there today; (3) `run_tick` with an injected drainer plus `build_outbox_drainer` returning `None` without a sender, because the task asks for "the tick job's retry step" while D6 forbids a production sender. It does not add an Expo adapter, a logging sender, trigger wiring, erasure or retention.

## Implementation Checklist

### [ ] Phase 0: Environment

<!-- parallelizable: false -->

- [ ] Step 0.1: Install dependencies in the fresh worktree: `uv sync --project services/api` and `npm ci` from `C:/dev/af-wt/wp7-outbox-pushsender`
  - Why: STAGE-INPUT `task` "The worktree is fresh: install what CLAUDE.md says before running checks"; CLAUDE.md "Commands"
  - Success: both exit 0; `uv run --directory services/api pytest -q` passes on the untouched tree (baseline count recorded in the changes log)
  - Validation: `uv run --directory services/api pytest -q`

### [ ] Phase 1: Settings and the pure quiet-hours function

<!-- parallelizable: false -->

- [ ] Step 1.1: Add six keys to `Settings` in `services/api/cotraining/settings.py` under a `# Outbox (W5, wp7-outbox-pushsender)` comment: `quiet_hours_start_minute: int = 1320` (22:00, minutes after local midnight), `quiet_hours_end_minute: int = 420` (07:00), `outbox_max_attempts: int = 5`, `outbox_backoff_base_seconds: int = 60`, `outbox_backoff_cap_seconds: int = 3600`, `outbox_drain_batch: int = 50`
  - Why: research §Evidence "Quiet hours"/"Drain"/"Settings" (AC-7.3 22:00-07:00; numbers only in settings, AC-X1). Minutes, not hours: a default `7` would make `cotraining/adapters/auth/ids.py:17` `_VERSION = 7` a LIT001 finding, and `tools/scan_allowlist.py` is outside this slice's file ownership (Open Decisions D-1)
  - Success: `Settings()` has the six attributes with those defaults
  - Validation: `uv run --directory services/api python -m tools.scan` prints `scan: clean`
- [ ] Step 1.2: Add the six entries to `EXPECTED` in `services/api/tests/test_settings.py` (after the pact block, comment `# Outbox (W5, wp7-outbox-pushsender)`) and change the count to `80` with the comment `# 39 spec keys + 14 game keys + 13 identity keys + job_heartbeat_seconds + 7 pact keys + 6 outbox keys`
  - Why: user requirement "settings keys with the test_settings.py key count"
  - Success: `test_exactly_the_expected_keys` and the parametrised type/default tests pass
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q`
- [ ] Step 1.3: Create `services/api/cotraining/domain/quiet_hours.py`: `class QuietPolicy(StrEnum)` with `hold` and `exempt`; `def release_at(due: datetime, tz: tzinfo, *, start_minute: int, end_minute: int, policy: QuietPolicy) -> datetime`. Rules: `require_aware(due, "due")` (naive raises `ValueError`); a minute outside `[0, minutes per day)` raises `ValueError` (minutes per day computed as `timedelta(days=1) // timedelta(minutes=1)`, no literal); `exempt` or `start_minute == end_minute` returns `due` unchanged (as UTC); otherwise take the local wall time of `due` in `tz` as minutes after local midnight (via `timedelta` arithmetic, no `60` literal); the window is start-inclusive, end-exclusive, and spans midnight when `start_minute > end_minute`; outside the window return `due`; inside, return `local_to_utc(release_day, end_time, tz)` where `release_day` is the next local date when the local minute is `>= start_minute` in a midnight-spanning window and the same local date otherwise, and `end_time` is `(datetime.min + timedelta(minutes=end_minute)).time()`. Module docstring cites AC-7.3, A11, T22 and says the per-trigger policy table (snap-now never held, live snap silent) is W16's
  - Why: user requirement "the pure quiet-hours function"; research §Evidence "Quiet hours" contract; `domain/zone_time.py:28,40`
  - Success: the module imports no clock, random or I/O module; the scan stays clean
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 1.4: Add `services/api/tests/domain/test_quiet_hours.py`: parametrised cases in `ZoneInfo("Europe/Copenhagen")` with the default minutes for local 21:59 (unchanged), 22:00 (to next day 07:00), 23:59 (next day 07:00), 00:00 (same day 07:00), 06:59 (same day 07:00), 07:00 (unchanged); `exempt` at 23:00 unchanged; a same-day window (start 600, end 720) at 11:00 to 12:00 same day; `start == end` unchanged; DST: due 2026-03-28 23:00 local releases at 2026-03-29 05:00Z (07:00 CEST), due at the fall-back overlap 2026-10-25 01:30 for both folds releases at 2026-10-25 06:00Z (07:00 CET); a naive `due` and a minute of 1440 or -1 raise `ValueError`; a recipient in `America/New_York` with a UTC due instant held by their local time, not Copenhagen's
  - Why: research §Evidence "Quiet hours" test cases; AC-7.3 "in their timezone"
  - Success: every case passes
  - Validation: `uv run --directory services/api pytest tests/domain/test_quiet_hours.py -q`

### [ ] Phase 2: Ports, the enqueue path and the drainer (app layer and fakes)

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/cotraining/app/ports.py` add, after the pact section: frozen dataclasses `OutboxMessage` (`id: UUID`, `user_id: UUID`, `kind: str`, `payload: Mapping[str, str]` — text only, key `body`, `send_after: datetime`, `dedupe_key: str`, `created_at: datetime`) and `OutboxRecord` (the same plus `sent_at: datetime | None`, `attempts: int`, `last_error: str | None`, `given_up_at: datetime | None`); `class OutboxStore(Protocol)` with `async def insert(self, message: OutboxMessage) -> bool` (True when written, False when the dedupe key already exists); `class OutboxDrainUnit(Protocol)` (async context manager; `claim_next(at) -> OutboxRecord | None` — the oldest due row not sent and not given up, locked, skipping rows another unit holds; `push_tokens(user_id) -> Sequence[str]`; `mark_sent(record_id, at, attempts)`; `mark_retry(record_id, attempts, send_after, error)`; `mark_given_up(record_id, at, attempts, error)`; `commit()`; leaving without commit rolls back); `PushMessage` (`token: str`, `kind: str`, `body: str`; `__repr__` that omits the token and body); `class PushOutcome(StrEnum)`: `delivered`, `retryable`, `invalid_token`; `class PushSender(Protocol)`: `async def send(self, message: PushMessage) -> PushOutcome`. Add `def outbox(self) -> OutboxStore` as a property on `UnitOfWork` next to `pacts`
  - Why: research §Selected Approach, §Evidence "Transaction"/"Drain"; user requirement "the PushSender port"
  - Success: mypy strict passes on the module
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: In `services/api/cotraining/app/events.py` add the `outbox` property to `_HandlerView` (forwarding `self._uow.outbox`, like `pacts`), import `OutboxStore`, and add "``outbox``, W5" to the module docstring's list of projection ports
  - Why: research §Evidence "Transaction" (`events.py:55-61`)
  - Success: a handler can call `uow.outbox.insert` inside `run_command`; `append`/`commit`/`rollback` stay refused
  - Validation: `uv run --directory services/api pytest tests/app/test_events.py -q`
- [ ] Step 2.3: Create `services/api/cotraining/app/outbox.py`: `def dedupe_key(trigger: Trigger, entity_id: UUID, recipient_id: UUID) -> str` returning `f"{trigger.value}:{entity_id}:{recipient_id}"`; `def retry_delay(attempts: int, settings: Settings) -> timedelta` returning `min(base * (1 << attempts), cap)` seconds (attempts counted before this failure; no `2` literal); `async def enqueue_push(uow: UnitOfWork, *, message_id: UUID, trigger: Trigger, entity_id: UUID, recipient: UserRecord, lang: Lang, variant_index: int, partner_first_name: str, due_at: datetime, policy: QuietPolicy, now: datetime, settings: Settings) -> bool` that renders the body with `push_copy.render(trigger, lang, variant_index, partner_first_name)`, computes `send_after = quiet_hours.release_at(due_at, ZoneInfo(recipient.timezone), start_minute=…, end_minute=…, policy=policy)`, builds an `OutboxMessage` with `dedupe_key=dedupe_key(trigger, entity_id, recipient.id)` and returns `await uow.outbox.insert(message)`; `@dataclass DrainReport(sent: int, retried: int, given_up: int)`; `class OutboxDrainer(unit_factory: Callable[[], OutboxDrainUnit], sender: PushSender, clock: Clock, settings: Settings)` with `async def drain_once(self) -> DrainReport`: up to `outbox_drain_batch` times open a unit, `claim_next(clock.now())`, stop when `None`; no tokens → `mark_given_up(..., error="no_device")`; else send one `PushMessage` per token, catching any exception from the sender as `retryable` (error code `sender_error`, never the exception text); any `delivered` → `mark_sent`; all `invalid_token` → `mark_given_up(error="invalid_token")`; otherwise `attempts + 1`, and at `>= outbox_max_attempts` `mark_given_up(error="retry_limit")`, else `mark_retry(send_after=now + retry_delay(record.attempts, settings), error="retryable")`; commit each unit. Module docstring: at-least-once delivery, quiet hours resolved at enqueue, no trigger is wired yet (W16), D6
  - Why: user requirements (dedupe, copy catalogue, backoff, give-up limit); research §Evidence "Dedupe", "Drain"; Open Decisions D-2, D-3
  - Success: the module imports no SQLAlchemy and no network library; the scan stays clean
  - Validation: `uv run --directory services/api python -m tools.scan`; `uv run --directory services/api mypy`
- [ ] Step 2.4: In `services/api/tests/fakes.py` add `OutboxTables` + `InMemoryOutboxStore` (rows keyed by id plus a dedupe-key index; `insert` returns False on a duplicate key; `snapshot`/`restore` like `InMemoryPactStore`; a `devices` mapping `user_id -> list[str]` for tokens); `InMemoryOutboxDrainUnit` over a shared `InMemoryOutboxStore` (claim = oldest due row by `(send_after, id)` with `sent_at is None and given_up_at is None`, held in a shared `claimed` set until the unit exits so two open units claim disjoint rows; writes applied on `commit`, discarded otherwise); `RecordingPushSender` (records each `PushMessage` in order; `script: list[PushOutcome | Exception]` consumed per send, default `delivered`). `FakeUnitOfWork` gains an `outbox: InMemoryOutboxStore | None = None` argument, an `outbox` property, and snapshot/restore of it in `__aenter__`/`commit`/`rollback` beside identity and pacts; update its docstring
  - Why: research §Evidence "Tests" (fake level); the `PactStore` fake pattern
  - Success: existing tests using `FakeUnitOfWork` pass unchanged (new argument is keyword with a default)
  - Validation: `uv run --directory services/api pytest tests/app -q`
- [ ] Step 2.5: Add `services/api/tests/app/test_outbox.py` (fakes): `test_dedupe_key_names_trigger_entity_and_recipient`; `test_one_cause_yields_one_message` — two `run_command` calls for the same `(trigger, entity_id, recipient)` each enqueue, then a drain with `RecordingPushSender`: two events committed, one outbox row, one send, second enqueue returned False; `test_both_partners_get_their_own_message` (Both trigger, two recipients → two rows); `test_committed_command_writes_one_event_and_one_row`; `test_rolled_back_command_leaves_no_row_and_no_event` — handler enqueues then raises; `test_body_comes_from_the_push_copy_catalogue` (equals `push_copy.render(...)`, payload has only `body`); `test_quiet_hours_set_send_after` (due 23:00 local → `send_after` 07:00 next day local; `exempt` keeps due). Synthetic users `user-synthetic-a`/`-b`, `@example.test` addresses
  - Why: user requirement "one cause yields one message", "same transaction"; research §Evidence "Tests" (1), (2)
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox.py -q`
- [ ] Step 2.6: Add `services/api/tests/app/test_outbox_drain.py` (fakes, `SettableClock`): success marks `sent_at` and sends one message per device token; a row not yet due is not sent; retryable → `attempts == 1`, `send_after == now + 60 s`, and the next drain before then sends nothing; successive failures follow 60, 120, 240, 480 s capped at `outbox_backoff_cap_seconds` (`retry_delay` table test including a cap case); give-up after `outbox_max_attempts` with `last_error == "retry_limit"`, never picked again; no device → given up `no_device` with zero sends; all `invalid_token` → given up `invalid_token`; a sender exception → retry with `last_error == "sender_error"` and the exception text stored nowhere; mixed delivered + retryable → sent; batch limit: `outbox_drain_batch + 1` due rows → one drain sends `outbox_drain_batch`; `repr(PushMessage)` contains neither token nor body
  - Why: user requirement "backoff and a give-up limit"; research §Evidence "Drain", "Tests" (3), (5)
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox_drain.py -q`

### [ ] Phase 3: Revision 0004, the SQL adapters and the grant matrix

<!-- parallelizable: false -->

- [ ] Step 3.1: Create `services/api/alembic/versions/0004_notification_outbox.py` (`revision = "0004"`, `down_revision = "0003"`, Create Date 2026-12-26, no `cotraining` import). Docstring in 0003's form: expand only; one new table and its grants; a column grant on `devices` for `ct_jobs`; `ct_readonly` reads every outbox column except `payload`; frozen history; the non-superuser admin note citing W4 hosting round 2 decisions 14 and 15; a new revision because 0001-0003 may now be applied hosted (W4 decision 13). Table `notification_outbox`: `id uuid PRIMARY KEY`, `user_id uuid NOT NULL REFERENCES users(id)` (match `devices`' FK `ON DELETE` choice in 0002), `kind text NOT NULL`, `payload jsonb NOT NULL`, `send_after timestamptz NOT NULL`, `sent_at timestamptz NULL`, `attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0)`, `last_error text NULL`, `given_up_at timestamptz NULL`, `created_at timestamptz NOT NULL`, `dedupe_key text NOT NULL`, `CONSTRAINT notification_outbox_dedupe_key_key UNIQUE (dedupe_key)`, `CHECK (sent_at IS NULL OR given_up_at IS NULL)`; partial index `notification_outbox_due_idx ON notification_outbox (send_after, id) WHERE sent_at IS NULL AND given_up_at IS NULL`. Upgrade order as `0003_pacts.py:132-142`: create, `op.execute(_SCHEMA_CREATE_GRANT)` (literal copy of 0003's guarded block), `ALTER TABLE notification_outbox OWNER TO ct_owner`, `REVOKE ALL ON notification_outbox FROM PUBLIC`, `op.execute(_SCHEMA_CREATE_REVOKE)`, then grants: `ct_api` `SELECT, INSERT` on the table; `ct_jobs` `SELECT (id, user_id, kind, payload, send_after, sent_at, attempts, last_error, given_up_at)` and `UPDATE (sent_at, attempts, send_after, last_error, given_up_at)`; `ct_readonly` `SELECT` on every column except `payload`; `ct_jobs` `SELECT (user_id, expo_push_token) ON devices`. Downgrade: `REVOKE SELECT (user_id, expo_push_token) ON devices FROM ct_jobs`, `DROP TABLE IF EXISTS notification_outbox`
  - Why: user requirement "A new alembic revision after 0003 that follows the non-superuser admin pattern"; research §Evidence "Table", "Grants", "Migration"; ARCHITECTURE `notification_outbox` (`dedupe_key unique`)
  - Success: `uv run --directory services/api pytest tests/test_alembic_revisions.py -q` passes; `0004` is the single head
  - Validation: `uv run --directory services/api pytest tests/test_alembic_revisions.py -q`
- [ ] Step 3.2: In `services/api/cotraining/adapters/db/grants.py` add the `notification_outbox` entry mirroring 0004 exactly (`API: RoleGrant(table_privileges={"SELECT","INSERT"})`, `JOBS` column SELECT/UPDATE as above, `READONLY: _readonly(<every column but payload>)`), add `JOBS: RoleGrant(column_privileges={"SELECT": frozenset({"user_id", "expo_push_token"})})` to `devices`, and extend the module docstring with the outbox paragraph
  - Why: research §Evidence "Grants" (`tests/db/test_grants.py` compares catalogs to `GRANTS`)
  - Success: `tests/db/test_grants.py` passes after `upgrade head` (Phase 6 runs it with Postgres)
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.3: Create `services/api/cotraining/adapters/db/outbox.py`: `SqlOutboxStore(connection: AsyncConnection)` whose `insert` runs `INSERT INTO notification_outbox (id, user_id, kind, payload, send_after, created_at, dedupe_key) VALUES (...) ON CONFLICT (dedupe_key) DO NOTHING RETURNING id` with typed `bindparam`s (as `uow.py:23-31`) on `self._connection` and returns whether a row came back; `SqlOutboxDrainUnit(engine: AsyncEngine)` implementing `OutboxDrainUnit`: its own connection and transaction (`__aenter__`/`__aexit__` as `SqlUnitOfWork`), `claim_next` = `SELECT <jobs columns> FROM notification_outbox WHERE sent_at IS NULL AND given_up_at IS NULL AND send_after <= :at ORDER BY send_after, id LIMIT 1 FOR UPDATE SKIP LOCKED`, `push_tokens` = `SELECT expo_push_token FROM devices WHERE user_id = :user_id ORDER BY expo_push_token`, the three `UPDATE ... WHERE id = :id` marks, `commit`. Docstring: runs as `ct_jobs`; the drain's writes are delivery bookkeeping, not domain state, so they write no `domain_events` row (Open Decisions D-4)
  - Why: research §Evidence "Dedupe" (SQL shape), "Drain" (SKIP LOCKED); the `adapters/db/pacts.py` pattern
  - Success: mypy strict passes; SQLAlchemy stays under `cotraining.adapters`
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.4: In `services/api/cotraining/adapters/db/uow.py` add `@property def outbox(self) -> SqlOutboxStore: return SqlOutboxStore(self.connection)` after `pacts`, and name `outbox` in the module docstring
  - Why: research §Evidence "Transaction" (`uow.py:50-58`)
  - Success: `SqlUnitOfWork` satisfies the widened `UnitOfWork` protocol (mypy)
  - Validation: `uv run --directory services/api mypy`

### [ ] Phase 4: Tick job and composition

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/cotraining/composition.py` add `def build_outbox_drainer(sender: PushSender | None, settings: Settings = DEFAULTS) -> OutboxDrainer | None`: returns `None` when `sender is None`, before reading any environment variable or creating an engine; otherwise builds an engine with `create_engine_from_env()`, `SqlOutboxDrainUnit`, `SystemClock()` and returns an `OutboxDrainer`. Docstring: no production `PushSender` exists until the WP4 gate (D6), so production passes `None`; never a seeded random source (T7)
  - Why: research §Evidence "Composition", §Alternative E; Open Decisions D-5
  - Success: `tests/test_composition.py` passes unchanged (import reads no environment, no socket)
  - Validation: `uv run --directory services/api pytest tests/test_composition.py -q`
- [ ] Step 4.2: In `services/api/cotraining/jobs/tick.py` add `async def drain_loop(drainer: OutboxDrainer, settings: Settings, path: Path, *, sleep: Callable[[float], Awaitable[None]] = asyncio.sleep, stop: Callable[[], bool], wall: Callable[[], float] = time.time, log: Callable[[str], None]) -> int` (each beat: `await drainer.drain_once()`, log only the three counts, on an exception log only `type(exc).__name__` and continue, `write_heartbeat(path, wall())`, sleep `job_heartbeat_seconds`; return beats) and `def run_tick(settings: Settings, drainer: OutboxDrainer | None) -> int` (with `None`: log `tick: outbox drain off: no push sender before the WP4 gate (D6)` and `return run_job("tick", settings)`; otherwise `asyncio.run(drain_loop(...))` with `_StopOnSignal`). `main()` becomes `return run_tick(DEFAULTS, build_outbox_drainer(None))`. Update the docstring (W5: the outbox drain step, off until a sender exists)
  - Why: user requirement "the tick job's retry step that drains the outbox"; research §Open Decisions "Tick activation"; W4 hosting decision 5
  - Success: `python -m cotraining.jobs.tick` behaves as before in production (idle heartbeat); `tests/test_entrypoints.py` passes
  - Validation: `uv run --directory services/api pytest tests/test_entrypoints.py tests/test_heartbeat.py -q`
- [ ] Step 4.3: Add `services/api/tests/test_tick.py`: `run_tick` with `None` calls `run_job` (monkeypatched) and logs the off line; `drain_loop` with a fake drainer (stop after 3 beats, async no-op sleep) calls `drain_once` three times, writes the heartbeat file under `tmp_path`, and keeps going after a drainer exception, logging only the class name; `build_outbox_drainer(None)` returns `None` with `COTRAINING_DATABASE_URL` unset and does not call `create_engine_from_env` (monkeypatched to raise)
  - Why: research §Open Decisions "Tick activation"; D6
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/test_tick.py -q`

### [ ] Phase 5: Database tests and head pins

<!-- parallelizable: false -->

- [ ] Step 5.1: Move the head pins to `"0004"`: `services/api/tests/db/test_migration_admin.py:111` and `:130` (`[("0004",)]`); add `OUTBOX_TABLES = ("notification_outbox",)` beside `PACT_TABLES` (line 45) and use it in both loops (115, 134); add a `STRIPPED` case `pytest.param("0004_notification_outbox.py", "    op.execute(_SCHEMA_CREATE_GRANT)\n", "permission denied for schema public", id="0004-without-schema-create")`; docstring lines 4-9 name revisions 0001 to 0004. `services/api/tests/db/test_migration.py:115` and its docstring line 3; `services/api/tests/db/test_identity_migration.py:203` and the comment at 202 ("The head is the outbox revision now (W5)"); `services/api/tests/db/test_pact_migration.py:126` only if that assertion follows an `upgrade(head)` (read lines 110-126 first)
  - Why: user requirement "test_migration_admin.py's head pin and table list moved to it"; research §Evidence "Migration"
  - Success: `grep -rn '"0003"' services/api/tests` shows only assertions taken after an explicit upgrade to 0003 or a downgrade to it
  - Validation: `grep -rn "\"0003\"\|(\"0003\",)" services/api/tests`
- [ ] Step 5.2: Add `services/api/tests/db/test_outbox_migration.py` (mirror `test_pact_migration.py`): upgrade to 0004 creates `notification_outbox` owned by `ct_owner`; a duplicate `dedupe_key` raises a unique violation; `sent_at` and `given_up_at` both set violates the check; downgrade to 0003 drops the table and `ct_jobs` can no longer read `devices.expo_push_token`; as `ct_readonly`, selecting `payload` is `INSUFFICIENT_PRIVILEGE`; as `ct_jobs`, `DELETE` and an `UPDATE` of `payload` are refused, and selecting `devices.email`-adjacent columns other than `user_id, expo_push_token` is refused; as `ct_api`, `UPDATE` is refused
  - Why: research §Evidence "Grants", "Tests" (DB level)
  - Success: passes with Postgres; skips with reason without it (fails under `COTRAINING_REQUIRE_DB=1`)
  - Validation: `node scripts/check.mjs --full` (Phase 6)
- [ ] Step 5.3: Add `services/api/tests/db/test_outbox_store.py` (rig as `test_pact_store.py`/`test_uow.py`, engines as `ct_api` and `ct_jobs`, synthetic user and device rows inserted by the superuser): `test_one_cause_yields_one_message` — two `run_command`s with the same cause as `ct_api`: two `domain_events` rows, one outbox row, then `OutboxDrainer` with `SqlOutboxDrainUnit` as `ct_jobs` and `RecordingPushSender` sends once; `test_rolled_back_command_leaves_no_outbox_row` — handler enqueues then raises: zero outbox rows, zero events; `test_committed_command_writes_event_and_row_together`; `test_drain_marks_sent_and_retries_with_backoff` as `ct_jobs`; `test_two_drain_units_claim_disjoint_rows` — two open `SqlOutboxDrainUnit`s claim different rows (SKIP LOCKED), the second gets `None` when only one row is due
  - Why: user requirement (dedupe, same transaction) proven on the database as `ct_api`, the AGENTS.md "One event per command" twin-test convention; research §Evidence "Tests" (DB level)
  - Success: passes under `node scripts/check.mjs --full`
  - Validation: `node scripts/check.mjs --full` (Phase 6)

### [ ] Phase 6: Documentation

<!-- parallelizable: false -->

- [ ] Step 6.1: Update `services/api/AGENTS.md`: Boundaries `cotraining.app` names `OutboxStore`, `OutboxDrainUnit`, `PushSender` (port only, the recording fake in `tests/fakes.py`; no adapter before the WP4 gate) and `cotraining.app.outbox`; `cotraining.domain` names `quiet_hours`; `cotraining.adapters.db` names `uow.outbox` and `SqlOutboxDrainUnit`; `cotraining.jobs.tick` names the drain step (off without a sender); the Migrations paragraph (line 50) says revisions 0001 to 0004 grant `ct_owner` CREATE only for ownership changes; add an "Outbox" section under Conventions: enqueue only through `uow.outbox` inside `run_command`, dedupe key format, quiet hours at enqueue, at-least-once delivery, error codes (`no_device`, `invalid_token`, `retryable`, `sender_error`, `retry_limit`), and that a new trigger adds a fake test and a db twin
  - Why: user requirement (file ownership: `services/api/AGENTS.md`); CLAUDE.md non-negotiable 7 (docs ship with the code)
  - Success: every module and port added is named; no stale "0001, 0002 and 0003" claim remains
  - Validation: `grep -n "0001, 0002 and 0003\|outbox" services/api/AGENTS.md`
- [ ] Step 6.2: Insert `## W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)` in `docs/DECISIONS.md` before the W4 hosting section, with the opening line in the file's form ("Taken unattended on the plan's recommendation; David may override any of them, and every number below is a proposal. Synthetic data only; no cloud call, no remote, no push I/O, no realtime (D6).") and numbered decisions: 1 the outbox is a unit-of-work projection written in the command's transaction, no second event; 2 dedupe key `<trigger>:<entity_id>:<recipient_id>`, UNIQUE, `ON CONFLICT DO NOTHING`; 3 quiet hours resolved at enqueue in the recipient's timezone (a later timezone change does not re-time a queued push), the per-trigger policy table is W16's; 4 drain: per-row transaction, `FOR UPDATE SKIP LOCKED`, backoff `min(base * 2^attempts, cap)`, give-up at `outbox_max_attempts`, error codes, at-least-once; 5 the drain's bookkeeping writes no domain event; 6 grants (`ct_jobs` reads push tokens and the outbox's delivery columns; `ct_readonly` never reads `payload`; no `ct_jobs` INSERT and no `ct_erasure` grant yet); 7 **the Expo adapter (`ExpoPushSender`) waits for the WP4 gate (C1 to C4 closed, S-1 to S-3 passed, D6)**; until then production wires no sender and the tick drain is off; no logging sender (it would mark rows sent without a push); 8 quiet-hours settings in minutes after local midnight, and why; 9 this slice takes the outbox and quiet hours from the W16 scope DECISIONS W15 item 1 named, W16 keeps trigger wiring and `notify`; 10 left for later: outbox erasure (ADR-05, payload holds a partner's first name), retention of sent rows, the tick's database secret (`infra/`, David's)
  - Why: user requirements ("a new W5 decisions section", "record in DECISIONS that the Expo adapter waits for the WP4 gate"); research §Open Decisions, §Potential Next Research
  - Success: the section exists with that exact heading and decision 7
  - Validation: `grep -n "^## W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)" docs/DECISIONS.md`

### [ ] Phase 7: Validation and negative controls

<!-- parallelizable: false -->

- [ ] Step 7.1: Run the fast checks first: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest -q`, `uv run --directory services/api python -m tools.scan`, `node scripts/secret-scan.mjs`
  - Why: CLAUDE.md "Commands"
  - Success: each exits 0
  - Validation: the commands themselves
- [ ] Step 7.2: Stage this slice's files (`git -C C:/dev/af-wt/wp7-outbox-pushsender add services/api docs/DECISIONS.md`; never commit) and run `node scripts/check.mjs --full` from the worktree root
  - Why: user requirement "`node scripts/check.mjs --full` exits 0 with this slice's files staged"
  - Success: exit 0, final line `check: all <n> steps ok (--full)`; the db tests ran (not skipped)
  - Validation: `node scripts/check.mjs --full`
- [ ] Step 7.3: Negative control 1 (dedupe): in `services/api/cotraining/app/outbox.py` `enqueue_push`, replace `dedupe_key=dedupe_key(trigger, entity_id, recipient.id)` with `dedupe_key=str(message_id)`; confirm with `git diff --stat` that the patch applied; run `uv run --directory services/api pytest tests/app/test_outbox.py::test_one_cause_yields_one_message -q` and, with Postgres up (`docker compose -f infra/compose.yaml up -d postgres --wait`, `COTRAINING_REQUIRE_DB=1`), `tests/db/test_outbox_store.py::test_one_cause_yields_one_message`; both must fail (two rows, two sends); restore with `git checkout -- services/api/cotraining/app/outbox.py` (it restores from the index, which holds the version staged in Step 7.2; never patch before staging) and confirm `git diff -- services/api/cotraining/app/outbox.py` prints nothing; record the failing output lines in the changes log
  - Why: user requirement "drop the dedupe key and see the one-cause-one-message test fail"
  - Success: both tests fail under the patch, pass after the restore
  - Validation: the two pytest commands
- [ ] Step 7.4: Negative control 2 (atomicity): in `services/api/cotraining/adapters/db/outbox.py` `SqlOutboxStore.insert`, write the row on a separate, self-committing connection (`async with self._connection.engine.begin() as other: result = await other.execute(...)`) instead of `self._connection`; confirm the patch applied (`git diff --stat`); run `tests/db/test_outbox_store.py::test_rolled_back_command_leaves_no_outbox_row` with Postgres and `COTRAINING_REQUIRE_DB=1`: it must fail (one row survives the rollback), while `test_committed_command_writes_event_and_row_together` still passes; also patch `tests/fakes.py` `FakeUnitOfWork` to leave the outbox out of snapshot/restore and see `tests/app/test_outbox.py::test_rolled_back_command_leaves_no_row_and_no_event` fail; restore both with `git checkout -- <file>` and confirm; record the outputs; then `docker compose -f infra/compose.yaml down -v` if this step started the stack
  - Why: user requirement "write the outbox row outside the domain transaction and see the atomicity test fail"
  - Success: the atomicity tests fail under the patches and pass after the restore
  - Validation: the pytest commands above
- [ ] Step 7.5: Rerun `node scripts/check.mjs --full` after the restores; fix minor issues inline (lint, format, an obvious type error); for anything beyond minor, stop, document it in the changes log and hand back to Review
  - Why: rpi-plan rule 3 (last phase is validation); memory "verify the verification step" (a restore can silently fail)
  - Success: exit 0; `git -C C:/dev/af-wt/wp7-outbox-pushsender status --short` lists only files in "Files this plan touches" plus `.rpi-tracking/`
  - Validation: `node scripts/check.mjs --full`; `git -C C:/dev/af-wt/wp7-outbox-pushsender status --short`

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full verification chain is green with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: user requirement "Verification"
- One cause yields one message on fakes and on Postgres — Command: `uv run --directory services/api pytest tests/app/test_outbox.py tests/db/test_outbox_store.py -q` (Postgres up, `COTRAINING_REQUIRE_DB=1`) — Traces to: E7-1, AC-7.1
- A rolled-back command leaves no outbox row and no event — Command: same as above — Traces to: user requirement "same transaction"
- Drain retries with backoff and gives up at the limit — Command: `uv run --directory services/api pytest tests/app/test_outbox_drain.py -q` — Traces to: user requirement "backoff and a give-up limit"
- Quiet hours hold a due message to the window end in the recipient's timezone, DST included — Command: `uv run --directory services/api pytest tests/domain/test_quiet_hours.py -q` — Traces to: AC-7.3
- Head is 0004 everywhere and the non-superuser admin path upgrades, reruns and downgrades; stripping 0004's schema CREATE grant fails — Command: `uv run --directory services/api pytest tests/db/test_migration_admin.py tests/db/test_migration.py tests/db/test_grants.py -q` (Postgres) — Traces to: user requirement "new alembic revision ... admin pattern"
- Settings has exactly 80 keys — Command: `uv run --directory services/api pytest tests/test_settings.py -q` — Traces to: user requirement "settings keys with the test_settings.py key count"
- No numeric literal or clock read escapes the scan — Command: `uv run --directory services/api python -m tools.scan` — Traces to: AC-X1, AC-X4
- Both negative controls fail as described and the tree is restored — Command: Steps 7.3 and 7.4 — Traces to: user requirement "negative controls"
- No Expo SDK or network library is added — Command: `git -C C:/dev/af-wt/wp7-outbox-pushsender diff --cached --stat -- services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` prints nothing — Traces to: D6

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The DECISIONS section states the Expo adapter waits for the WP4 gate, and the grant widening (`ct_jobs` reads push tokens) is acceptable to David — How to verify: read `docs/DECISIONS.md` "W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)" decisions 6 and 7 — Traces to: user requirement "record in DECISIONS"; research §Open Decisions
- The proposed numbers (22:00-07:00, 5 attempts, 60 s base, 3600 s cap, batch 50) are acceptable — How to verify: David reads DECISIONS decisions 4 and 8 — Traces to: research §Open Decisions "Setting names and values"

## Testing

Characterisation first: before any change, run `uv run --directory services/api pytest -q` on the untouched tree (Step 0.1) and record the count; the existing suites (`tests/app/test_events.py`, `tests/db/test_uow.py`, `tests/test_composition.py`, `tests/test_entrypoints.py`, `tests/test_heartbeat.py`, `tests/db/test_grants.py`) are the characterisation of the behaviour this slice must preserve (one event per command, import without configuration, the tick's idle heartbeat) and must pass unchanged except for the head pins. New suites: `tests/domain/test_quiet_hours.py` (pure table tests), `tests/app/test_outbox.py` and `tests/app/test_outbox_drain.py` (fakes), `tests/test_tick.py` (loop and wiring), `tests/db/test_outbox_migration.py` and `tests/db/test_outbox_store.py` (Postgres as `ct_api`/`ct_jobs`/`ct_readonly`). Negative controls: Step 7.3 (dedupe key dropped → one-cause-one-message fails at both levels) and Step 7.4 (row written on a separate committing connection, and the fake's snapshot skipped → the atomicity tests fail), each patch confirmed applied with `git diff --stat` before the run and restored with `git checkout --` after.

Why it was not caught: N/A - task kind new, no existing behaviour missed a defect

## Falsifiable Verification

- An outbox row is written in the same transaction as its command's event. Fails when: `test_rolled_back_command_leaves_no_outbox_row` reports a row count of 1 after the handler raised, or passes under the Step 7.4 patch (the control is then decoration)
- One cause yields one message per recipient. Fails when: `test_one_cause_yields_one_message` shows two outbox rows or two recorded sends, or passes under the Step 7.3 patch
- Both partners of a Both trigger get one message each. Fails when: `test_both_partners_get_their_own_message` shows one row
- The drain backs off and gives up. Fails when: after a retryable failure `send_after` is not `now + 60 s`, a row is sent before it is due, or a row is still claimed after `outbox_max_attempts` failures
- Two concurrent drains never claim the same row. Fails when: `test_two_drain_units_claim_disjoint_rows` sees the same id from both units
- A message due in quiet hours is held to the window end in the recipient's timezone. Fails when: any `test_quiet_hours.py` case returns an instant other than the tabled one, including the DST days
- The hosted tick still sends nothing and needs no secret. Fails when: `build_outbox_drainer(None)` returns a drainer or calls `create_engine_from_env`, or `python -m cotraining.jobs.tick` logs anything but the off line and the idle heartbeat
- The revision works for a non-superuser admin. Fails when: `test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner` reads a head other than `0004`, `notification_outbox` is not owned by `ct_owner`, or the `0004-without-schema-create` strip case upgrades without `permission denied for schema public`
- `ct_readonly` never reads push text and `ct_jobs` reads only push tokens on `devices`. Fails when: `test_outbox_migration.py` reads `payload` as `ct_readonly` or another `devices` column as `ct_jobs` without `INSUFFICIENT_PRIVILEGE`, or `tests/db/test_grants.py` reports a mismatch
- No push I/O exists. Fails when: `git grep -n -i "expo\|httpx\|aiohttp\|requests" -- services/api/cotraining` shows a new sender or network import added by this slice

## Bug Class and Guard

N/A - task kind new: no defect class is being fixed; the outbox's own guards are the dedupe and atomicity tests above.

## Risks

- A new settings default collides with an existing literal and fails the scan (found: `7` vs `adapters/auth/ids.py:17`) — Mitigation: quiet-hours keys in minutes (1320, 420; grep found no such literal in `cotraining/` or `tools/`); `3600` has no literal either; run the scan in Step 1.1 before anything else
- New modules trip LIT001 with `60`, `2` or `24` — Mitigation: the standards line above; `timedelta` arithmetic and `1 << attempts`; scan run in Steps 1.3 and 2.3
- `SELECT ... FOR UPDATE` as `ct_jobs` needs an UPDATE privilege on the table — Mitigation: the column UPDATE grant satisfies PostgreSQL's requirement; `test_drain_marks_sent_and_retries_with_backoff` runs as `ct_jobs`
- `RETURNING id` as `ct_api` needs SELECT on `id` — Mitigation: `ct_api` holds table SELECT
- The sender runs while the row lock and transaction are open; a slow real sender would hold locks — Mitigation: acceptable with the fake; recorded for the Expo slice in DECISIONS decision 4
- At-least-once: a crash between send and `mark_sent` re-sends once — Mitigation: stated in DECISIONS; Expo-side idempotency is the adapter slice's question
- Synthetic push tokens trip the secret scan's `generic-assignment` rule — Mitigation: build them as `tests/app/identity_support.py` does; `node scripts/secret-scan.mjs` in Step 7.1
- A negative-control patch silently no-ops, or a restore leaves the wrong content — Mitigation: `git diff --stat` before each run, `git checkout -- <file>` restore (index holds the staged good version), `git diff` empty after; full rerun in Step 7.5
- `check.mjs --full` refuses when another compose project `cotraining` runs (another wave slice's `--full`) — Mitigation: run it alone; on refusal wait and retry, never `down -v` a stack this run did not start
- `infra/verify.mjs` fails without a Bicep CLI — Mitigation: environment issue, not a slice defect; report it in the changes log rather than edit `infra/`
- The outbox `payload` holds a partner's first name, and no erasure path exists yet — Mitigation: same personal-data category as `users.display_name` (not an AC-X12 stop); `ct_readonly` excluded; erasure recorded as deferred in DECISIONS decision 10; no trigger writes rows yet, so no real data lands before it is built

## Open Decisions (resolve before implementing)

Taken unattended on these recommendations (nobody could be asked); the plan gate may override any.

- D-1 Quiet-hours settings unit — Recommended: minutes after local midnight (`quiet_hours_start_minute=1320`, `quiet_hours_end_minute=420`), deviating from research's `_hour` keys (22, 7) because a default of 7 makes `adapters/auth/ids.py:17` a scan finding and the allowlist (`tools/scan_allowlist.py`) is outside the slice's file ownership. Impact if deferred: hour keys need a `tools/` edit approved first
- D-2 Dedupe key includes the recipient — Recommended: `<trigger>:<entity_id>:<recipient_id>` (research §Alternative D). Impact if deferred: Both triggers would reach one partner
- D-3 Quiet hours at enqueue, not at send — Recommended: enqueue (research §Alternative C); a timezone change after enqueue does not re-time a queued push. Impact if deferred: the drain would need `users.timezone` access and the trigger policy
- D-4 The drain's delivery bookkeeping (`sent_at`, `attempts`, `given_up_at`) writes no `domain_events` row and does not go through `run_command` — Recommended: yes; it is delivery state, not domain state, and an event per attempt would flood the append-only log; recorded in DECISIONS decision 5 and AGENTS.md. Research did not address this. Impact if deferred: a reviewer may read it as a breach of "every state change runs through `run_command`"
- D-5 Tick activation — Recommended: `run_tick` runs the drain only with an injected sender; production passes `None` (no `ExpoPushSender`, no logging sender) so the hosted tick stays idle and needs no database secret (research §Open Decisions, §Alternative E). Impact if deferred: none for D6
- D-6 `ct_jobs` grant widening — Recommended: `SELECT (user_id, expo_push_token)` on `devices` plus outbox SELECT/UPDATE of its columns; no `ct_jobs` INSERT on the outbox yet (narrower than research's recommendation: no reader in this slice, the RT10 "grants with no reader" precedent; the W6 slice that enqueues from tick adds it in its own revision). Impact if deferred: none now; one more revision later
- D-7 Error codes stored in `last_error` — Recommended: the fixed set `no_device`, `invalid_token`, `retryable`, `sender_error`, `retry_limit`; never exception text, a token or a body. Impact if deferred: a later adapter could leak provider text into the table
- D-8 Numbers (5 attempts, 60 s base, 3600 s cap, batch 50, 22:00-07:00) — Recommended: as proposed; David may override in settings. Impact if deferred: none

## Out of Scope

- `ExpoPushSender`, any Expo SDK dependency, any HTTP client or network call — Reason: D6; waits for the WP4 gate (recorded in DECISIONS)
- A logging or null production sender — Reason: it would mark rows sent without a push (research §Alternative E)
- Wiring any command or tick step to enqueue (triggers, nudges, call-outs, recipient resolution, the per-trigger quiet policy table, silent delivery) — Reason: W16 `wp7-triggers-nudges`; no landed command maps to a trigger (research Assumption 1)
- Erasure of outbox rows (`ct_erasure`, `PERSONAL_KEYS`) and retention/cleanup of sent rows — Reason: research §Potential Next Research; recorded in DECISIONS decision 10
- The tick job's database secret and any `infra/` change — Reason: `infra/` is excluded by the task; W4 hosting decision 5 makes it David's
- `apps/`, `packages/contracts`, `tools/` — Reason: no route changes; `apps/` excluded; `tools/` outside file ownership (D-1)
- Committing, pushing, merging — Reason: the main session owns commits; the repository has no remote and pushing is David's
