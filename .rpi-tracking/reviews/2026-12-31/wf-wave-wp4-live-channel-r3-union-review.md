<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-live-channel-r3 | agent: union-review:wp4-live-channel-r3 -->
# Review: wf-wave-wp4-live-channel-r3 union review (one slice, wp4-live-channel-r3, against main ac2c9df)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-r3-plan.md` in the slice worktree C:/dev/af-wt/wp4-live-channel-r3
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r3-changes.md` in the slice worktree
**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-r3-research.md` in the slice worktree
**Slice review:** `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-r3-review.md` in the slice worktree, Complete, 0 critical, 0 major, 1 minor
**Reviewed at commit:** ac2c9df531e35a07ecc7fb55dcb70baf454ef7c5, the research commit and main, with the slice staged in the index and nothing committed; the working tree equals the index outside the tracking directory
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, so the union review looks for integration defects between the slice and main ac2c9df, which carries the landed moment job (wp4-moment-job, b70cd39). I found none. The slice touches the files main's moment job also touches (app/events.py, app/ports.py, adapters/db/uow.py, composition.py, entrypoints.py, settings.py, tests/test_settings.py, services/api/AGENTS.md, docs/DECISIONS.md), and each shared edit is additive and holds against main. Targeted tests on the integrated tree pass: 377 pytest tests covering live, events, settings, entrypoints and moment, and 13 of 13 scan tests.

Ran unattended in `/wf-wave` mode union-review. I have no Agent tool, so all work ran in this agent's context. Skill headers loaded from the platform: rpi-review v1.0.8 `1e94c1dec59a` and rpi-conventions v1.1.13 `67c025802547`, the same header as the preloaded copy. Both equal the platform's `SKILLS.lock.json`. The slice worktree is a worktree of C:/dev/cotraining and has a CLAUDE.md and an AGENTS.md. Its verification command is `node scripts/check.mjs`. I did not run the whole command: the slice lead ran it with the slice staged on 2027-01-01 and it exited 0. I ran the integration-relevant subset, listed below.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None from the union. The slice review's own Minor (RT1, the wording of DECISIONS item 19) stays with that review. It is not an integration defect.

## Review team

Posture: union
Findings log: written

The union review had no team members. It has one row, my own, a NOTE.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/db/test_live_notify.py:4 | The database suite, with the pg_notify grant check for ct_api and ct_jobs, has not run on the integrated tree because Docker is down; round 2 ran it, and main adds no migration

## Lower-confidence notes (below report threshold)

- tests/db did not run on the tree that holds both the live channel and the moment job (`--full` refused, Docker daemon down) — services/api/tests/db/test_live_notify.py:4 — Confidence: 60/100 — both features write through SqlUnitOfWork, but the moment job's events are not mapped, so it never calls notify. Main adds no migration (W15b decision 4). A database-level clash is unlikely, but this tree has not proven that.
- STAGE-INPUT declares the slice path `docs/decisions.md`, and the file is `docs/DECISIONS.md` — Confidence: 50/100 — this is harmless on Windows's case-insensitive file system. A case-sensitive comparison of declared paths would miss it. It is workflow metadata, not slice code.

## Integration checks (the union)

- run_command now calls `publish(uow, event)` after `project` (services/api/cotraining/app/events.py:167). The moment job writes through run_command (app/moment/service.py:305, :334) with `SqlUnitOfWork` (composition.py), which now has `notify` (adapters/db/uow.py:156). `publish` calls `notify` only for signals that `signals_for` returns. `MAPPED_TYPES` (app/live/signals.py:66) holds session status kinds, pact endings, `user_blocked` and `user_erasure_requested`, and no `MOMENT_TRIGGERED` or `MOMENT_MISSED` (moment/service.py:79-80). So a moment command publishes nothing on `ct_live` and adds no statement to the moment transaction. Holds.
- The handler view refuses `notify` (events.py:141-143). The moment handlers call no `notify`. Holds.
- The moment role builds `build_moment_pass` (jobs/moment.py:25), not `build_container`. It never builds the LiveHub, and it never constructs a PgListener, which connects only in `_open` (adapters/db/listen.py:58). The `api` role alone serves `/v1/live`. Holds.
- The outbox: the live code's only "outbox" is protocol.py's per-connection in-memory frame queue. It never calls `enqueue_push` or `OutboxDrainer`. Holds.
- The settings count: main's 119, plus 7 live keys, gives 126 (tests/test_settings.py:190). The ws_* keys do not clash by name with main's moment keys. Holds.
- The ports.py import union (`Callable, Mapping, Sequence`) and the `UnitOfWork.notify` protocol member: mypy passed in the lead's check, so no main-side UnitOfWork implementation or fake lacks `notify`. Holds.
- The openapi.json change is one `info.description` line. The contracts step passed in the lead's check. Holds.
- docs/DECISIONS.md: both sections stand, W15b from line 1196 and W14e from line 1225, with items 17 to 19 inside W14e before `## David's decisions`. services/api/AGENTS.md keeps main's intro and adds the `/v1/live` sentence. Holds.

## Documented Deviations (not findings)

- `--full` fell back to `--fast` because the Docker daemon is down. The slice plan allowed this fallback (Step 4.2), and the slice review records it.

## Outstanding (not findings)

- `node scripts/check.mjs --full` (tests/db against the compose postgres) has not run on this tree. It is optional before landing: start Docker Desktop and run it in C:/dev/af-wt/wp4-live-channel-r3.
- The slice review's two manual criteria are still pending David: the item 17 to 19 credits, and the hosted collision answer.
- Landing the slice into C:/dev/cotraining (commit, rebase check, fast-forward) is a client-repository merge. It is David's A10 action.

## Validation Re-run (if performed)

- `uv run --frozen pytest` on tests/app/test_live_hub.py, test_live_signals.py, test_events.py, test_moment_service.py, test_moment_wake.py, test_snap_moment_draw.py, tests/test_settings.py, tests/test_entrypoints.py, tests/http/test_live.py, test_live_idor.py and test_websocket_routes.py, in the slice worktree: pass, "377 passed in 11.71s".
- `node --test scripts/secret-scan.test.mjs`: pass, 13 tests, 13 pass, 0 fail.
- `git diff ac2c9df` against `git diff --cached ac2c9df`, outside the tracking directory: the same 34 files. Nothing is unstaged.

## Follow-Up Work

### Deferred from scope (planned)

- A live frame for the moment fire — Source: slice research, Potential Next Research.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
