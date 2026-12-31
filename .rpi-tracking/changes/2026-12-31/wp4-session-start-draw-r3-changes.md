<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-session-start-draw-r3 | agent: implement:wp4-session-start-draw-r3 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp4-session-start-draw-r3 | agent: implement:wp4-session-start-draw-r3 -->
# Changes: wp4-session-start-draw integration round 3

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-session-start-draw-r3-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave)
**Repository:** cotraining, worktree `C:/dev/af-wt/wp4-session-start-draw-r3`, branch `run/wp4-session-start-draw-r3`, base main 71619bb. The verification command is the one in the worktree's `CLAUDE.md` and the task: `node scripts/check.mjs` (= `--fast`).

## Summary

This round integrates round 1's staged moment draw at Start onto main 71619bb, which now also holds wp7 (0013, the trigger table and the `session_started` producer), pair chat (0014) and the DB-test role lock. The 12 conflicted files are resolved keep-both. Every hunk was an adjacent addition: main's nudges and chat members first, then round 1's `snap_moments` members. The contracts are regenerated rather than hand-merged. Revision 0015 now revises 0014 and `HEAD_REVISION` is 0015, with one alembic head. The snap-moments downgrade test reads 0015's parent from its file instead of the literal `0012`. One new test pins that a drawn Start writes one `session_started` event (mode `camera`) and one `session_started` outbox row for the partner, due at the Start, with no moment, `fire_at` or instant in it. Round 3 is item 13 of the slice's DECISIONS section. `node scripts/check.mjs` exits 0 with the slice staged (see Validation).

## Changes

### Added

- `services/api/tests/app/test_snap_moment_draw.py` — `test_a_drawn_start_enqueues_one_session_started_row_that_names_no_moment`: one event (mode `camera`) and one outbox row per drawn Start, `send_after` at the Start, and no instant, `fire_at` or `moment` in the row's payload or dedupe key (Step 3.1). The file itself was added in round 1.

### Modified

- `services/api/cotraining/app/checkin/commands.py` — import markers resolved: kept `POLICY` (wp7), `SessionTooShort`, `draw_moments` and `SecretInstant` (round 1); dropped `QuietPolicy`, which only its import referenced (open decision, as recommended).
- `services/api/cotraining/adapters/db/grants.py` — docstring keeps the 0013/0014 paragraph and the 0015 paragraph; the table dict keeps `partner_nudges`, `timeline_items` and `snap_moments`, each entry closed.
- `services/api/cotraining/adapters/db/uow.py` — docstring names `nudges`, `chat` and `snap_moments`; all three properties are on the SQL unit.
- `services/api/cotraining/app/ports.py` — protocol properties `nudges`, `chat` and `snap_moments`, each with its own `...`.
- `services/api/cotraining/app/events.py` — the wrapper forwards `nudges`, `chat` and `snap_moments`.
- `services/api/cotraining/app/erasure/model.py` — `PERSONAL_DATA_MAP` keeps `partner_nudges`, `timeline_items` and `snap_moments` (codes only, as round 0 decided).
- `services/api/cotraining/composition.py` — keeps both imports (`ChatService`, `SystemRandom`); ruff sorted them.
- `services/api/tests/fakes.py` — 9 hunks: the fake unit holds `nudges`, `chat` and `snap_moments` together (constructor, snapshot, commit, restore, properties); the docstring names all three; ruff sorted the import.
- `services/api/tests/db/support.py` — main's block (role lock `ROLE_LOCK_KEY`, `ROLE_LOCK_TIMEOUT`, `ROLES_USED_ELSEWHERE_SQL`) kept, with `HEAD_REVISION = "0015"`.
- `services/api/AGENTS.md` — main's Overview paragraph (wp7's trigger table, NotifyTick, nudges) kept, and round 1's added sentence ("Since W12a (`wp4-session-start-draw`, AC-4.6) a Start with `{"planned_minutes": n}` draws ...") appended. A word diff showed that sentence was the only text round 1 added.
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated with `npm run generate -w @cotraining/contracts`; they carry the pair-chat paths and the Start body `planned_minutes`.
- `services/api/alembic/versions/0015_snap_moments.py` — `down_revision = "0014"`; docstring `Revises: 0014`, "revisions 0001 to 0014", and the last paragraph records the round-3 re-point onto 0014 (fc3248e) on 0013 (67bdffe) on 0012.
- `services/api/tests/db/test_snap_moments_migration.py` — the downgrade test is renamed `test_downgrade_below_0015_relabels_camera_and_drops_the_moments`. It downgrades to `BELOW`, read from 0015's file (the `test_chat_migration.py` pattern), asserts `alembic_version == BELOW`, and checks that 0014's `ct_api` INSERT on `timeline_items` and 0012's `ct_jobs` UPDATE on `pacts.status` both survive.
- `docs/DECISIONS.md` — item 13 of "W12a decisions (slice wp4-session-start-draw, 2026-12-30)": the round-3 record.

### Removed

- None.

## Validation

### Phase 1: Resolve the conflict markers

- `git grep -n '^<<<<<<<\|^=======$\|^>>>>>>>' -- . ':!*.png'` (before) — the 12 named files, with the hunk counts from the research.
- `uv run ruff check .` — 3 I001 import-order findings in `composition.py`, `tests/fakes.py` and `tests/db/test_snap_moments_migration.py`, fixed with `--fix`; then pass.
- `uv run ruff format --check .` — 1 file reformatted (the downgrade test), then pass: 326 files formatted.
- `uv run --directory services/api mypy` — pass: no issues in 310 source files.
- `npm run generate -w @cotraining/contracts` — the first attempt failed (openapi-typescript not installed). After `npm ci` it passed and wrote both files.
- `npm run check -w @cotraining/contracts` — pass: "committed client is current and type-checks".
- `git grep -n '^<<<<<<<\|^>>>>>>>' -- . ':!*.png'` (after) — prints nothing.

### Phase 2: Migration chain

- `uv run alembic heads` — `0015 (head)`, the only head.
- `tests/db/test_snap_moments_migration.py`, `tests/db/test_grants.py` — pass inside check.mjs's pytest step.

### Phase 3: Start and wp7 agreement

- `uv run pytest tests/app/test_snap_moment_draw.py tests/app/test_checkin_analytics.py tests/app/test_checkin_commands.py -q` — pass (50 tests).
- `grep -rn fire_at cotraining/app cotraining/http cotraining/adapters/db/outbox* cotraining/adapters/db/snap_moments.py` — hits only in `ports.py` (the type and docs), `commands.py:378` (builds a `SecretInstant`) and the snap-moments store's INSERT. There is no log call in `commands.py`, `snap_moments.py` or `system_random.py`, and no event or outbox payload builder reads it.
- The only `session_started` producer in `cotraining/` is Start's `push(... Trigger.session_started ...)` (`commands.py:432`). wp7's `NotifyTick` does not produce it.

### Phase 5: Project-wide validation

- `node scripts/check.mjs` (slice staged with `git add -u` plus the round-3 plan and research) — exit 0 on the first run, no retry (2026-12-30T23:43:08Z to 23:55:01Z UTC): "check: all 18 steps ok (--fast)"; pytest 2542 passed in 575.99s (tests/db included, no XX000, pg_authid or deadlock failure); mobile test 1545 passed in 99 suites; contracts current; web build ok. Before the run, `docker exec cotraining-postgres-1 psql -U cotraining -d cotraining` (localhost container) listed no `ct_test_*` database. `docs/DECISIONS.md` item 13 and this log were added after the run, as documentation only; the secret scan was rerun over them (below).

### Manual verification (pending human)

- AGENTS.md's merged paragraph keeps both slices' facts — How to verify: read line 5 of `services/api/AGENTS.md` against `git show 71619bb:services/api/AGENTS.md` and round 1's line — Status: **pending human verification**
- No `fire_at` in a log statement — How to verify: read the Phase 3 grep hits above — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | markers in exactly the 12 named files |
| Step 1.2 | `[x]` | `commands.py`: `QuietPolicy` dropped (unused) |
| Step 1.3 | `[x]` | `grants.py`: both docstring paragraphs, three table entries |
| Step 1.4 | `[x]` | `uow.py` |
| Step 1.5 | `[x]` | `ports.py` |
| Step 1.6 | `[x]` | `erasure/model.py`, `events.py`, `composition.py` |
| Step 1.7 | `[x]` | `tests/fakes.py`, 9 hunks |
| Step 1.8 | `[x]` | `tests/db/support.py`: lock kept, `HEAD_REVISION = "0015"` |
| Step 1.9 | `[x]` | `services/api/AGENTS.md` |
| Step 1.10 | `[x]` | contracts regenerated after `npm ci` (see Additional) |
| Step 2.1 | `[x]` | `0015_snap_moments.py` on 0014 |
| Step 2.2 | `[x]` | `test_snap_moments_migration.py` reads the parent from the file |
| Step 2.3 | `[x]` | `test_grants.py` passes in check.mjs |
| Step 3.1 | `[x]` | one outbox-row test added to `test_snap_moment_draw.py` |
| Step 3.2 | `[x]` | grep clean |
| Step 4.1 | `[x]` | DECISIONS item 13 |
| Step 5.1 | `[x]` | no marker |
| Step 5.2 | `[x]` | check.mjs, see Validation |
| Step 5.3 | `[x]` | ruff import order and format fixed |
| Step 5.4 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- `npm ci` at the worktree root.
  - Reason: the worktree had no `node_modules`, and both the contracts generator and `scripts/check.mjs` need the locked install. It is the same step round 1 took. No dependency was added and `package-lock.json` is unchanged.
  - Trace: Step 1.10.
- The planned negative control for Step 2.2 (temporarily setting `down_revision` back to "0012", or hard-coding "0013") was not run as a scratch-copy pytest.
  - Reason: `BELOW` is computed from the revision file at import, so that control proves only that the test follows the file, which reading it already shows. A scratch tree would need its own Postgres database beside the shared one.
  - Trace: plan §Testing. Left for Review to judge.
- `uv run ruff check --fix` also re-sorted the imports of `composition.py` and `tests/fakes.py`. This is formatting only.
  - Trace: Step 5.3.

## Blockers

None.

## Release Summary

There are 31 changed paths against main 71619bb outside `.rpi-tracking/` (round 1's work plus this round's resolution). Migration 0015 is expand-only on 0014: one nullable column, a widened CHECK, one table and grants. Its downgrade is the stated recovery path (camera sessions are relabelled manual and their moments are lost; every such row is synthetic before the WP4 gate). It needs no maintenance window, and it is never auto-applied. No deploy, no remote and no new dependency. The next step is review (`/rpi-review wp4-session-start-draw-r3`), then the union review and landing, which are David's A10 actions on the client repository.
