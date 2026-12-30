<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r4 | agent: implement:wp4b-pair-chat-api-r4 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r4 | agent: implement:wp4b-pair-chat-api-r4 -->
# Changes: wp4b-pair-chat-api-r4 (integration round 4: the pair chat onto main daa305f, behind wp7)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4b-pair-chat-api-r4-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy `pause` names no per-phase verification, and nobody is present)

Worktree `C:/dev/af-wt/wp4b-pair-chat-api-r4` (repo cotraining, branch `run/wp4b-pair-chat-api-r4`, main daa305f). Rules: the worktree's `CLAUDE.md` and `services/api/AGENTS.md`; verification `node scripts/check.mjs` from both that `CLAUDE.md` and the task. The Agent tool is not available to this role, so every step ran in this context. `fabrik-data` ran because the slice's revision 0014 changes its `down_revision` (a migration-chain change); the migration itself (expand only, one table, refusing downgrade with rows) is unchanged since round 0's review.

## Summary

The round-1 pair chat, staged with conflict markers against wp7-triggers-nudges, is resolved keep-both in all ten files (wp7's nudges first, the chat second; no line of either side dropped). Revision 0014 now revises 0013 and `HEAD_REVISION` is `"0014"`: `alembic heads` prints one head. Grants are unchanged and disjoint (0012 `pacts`/`pact_members`, 0013 `partner_nudges`, 0014 `timeline_items`). Erasure's `PERSONAL_DATA_MAP` holds both `partner_nudges` (pseudonyms) and `timeline_items` (body cleared). The `chat_message` and `reaction` triggers stay unwired (named follow-ups). `docs/DECISIONS.md` re-bases item 11 on 0013, marks the export gap "must land before any real user" (AC-9.3), and records round 4 in one line; `services/api/AGENTS.md` lists `chat` on `SqlUnitOfWork`. The contracts regenerate byte-identical.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-r4-changes.md` — this log

### Modified

- `services/api/cotraining/adapters/db/grants.py` — markers resolved: the docstring's 0013 paragraph then the 0014 paragraph; the matrix closes `partner_nudges` with its own `},` and then holds the whole `timeline_items` entry
- `services/api/cotraining/adapters/db/uow.py` — markers resolved: the docstring names `nudges` and `chat`; both properties (`nudges` -> `SqlNudgeStore`, `chat` -> `SqlChatStore`)
- `services/api/cotraining/app/erasure/model.py` — markers resolved: `PERSONAL_DATA_MAP` has the `partner_nudges` entry, then the `timeline_items` entry, comments kept
- `services/api/cotraining/app/events.py` — marker resolved: both `nudges` and `chat` properties on the event-recording unit
- `services/api/cotraining/app/ports.py` — marker resolved: both `nudges` and `chat` members on the unit-of-work port, each with its own `...` body
- `services/api/cotraining/composition.py` — marker resolved: `nudges: NudgeService` and `chat: ChatService` on `Container` (both build lines were already auto-merged)
- `services/api/tests/db/support.py` — marker resolved to `HEAD_REVISION = "0014"`
- `services/api/tests/fakes.py` — seven markers resolved: docstring names `nudges` and `chat`; constructor arguments, saved snapshots, properties, `__aenter__` snapshots, commit resets and rollback restores for both
- `services/api/tests/http/conftest.py` — markers resolved into two complete helpers `_nudges` and `_chat` (the shared body tail duplicated) and both `nudges=` and `chat=` `Container` kwargs
- `services/api/tests/http/test_pact_membership.py` — marker resolved: the nudge route and the two timeline routes in the membership enumeration
- `services/api/alembic/versions/0014_pair_chat.py` — `Revises: 0013`, `down_revision = "0013"`; docstring says nothing of 0001 to 0013 is touched and the revision sits on 0013 (67bdffe), 0015 re-points when it lands later. Upgrade, downgrade, `_GRANTS`, `_REVOKES` unchanged
- `services/api/tests/db/test_chat_migration.py` — `_below_chat` docstring says "0013 after round 4"; logic unchanged
- `docs/DECISIONS.md` — item 11 re-based on 0013; item 13's export follow-up marked "accepted follow-up, round-0 RT14; **must land before any real user**" (AC-9.3); new `### Integration round 4 (main daa305f, 2026-12-30)` with one line
- `services/api/AGENTS.md` — the `cotraining.adapters.db` bullet lists `chat` (`SqlChatStore`, revision 0014) beside `nudges`

### Removed

- none

## Validation

### Phase 1: Resolve the conflict markers

- `grep -rn '^<<<<<<<\|^=======$\|^>>>>>>>' services packages docs` before — markers only in the ten named files (2+2+1+1+1+1+1+7+2+1 hunks), as research cites
- Resolution by a scratch script (per-hunk rule: concatenate ours then theirs; grants hunk 2 adds the `},` that closes `partner_nudges`; uow/events/fakes property hunks add the second `@property`; ports adds the first member's `...`; conftest duplicates the shared body tail; support.py takes theirs; the two docstring hunks merged by hand)
- same grep after — no output (exit 1)
- `uv run --directory services/api ruff check .` — pass; `ruff format --check .` — pass (317 files); `mypy .` — pass (316 source files)

### Phase 2: Re-point the migration

- `uv run --directory services/api alembic heads` — pass: `0014 (head)`, one head
- Grants check (Step 2.3, read): 0012 `_GRANTS` on `pacts` and `pact_members` only; 0013 on `partner_nudges` only; 0014 on `timeline_items` only; the `grants.py` matrix holds both new entries with the privileges the revisions grant

### Phase 3: Integration verdicts and the decision record

- `git diff --stat -- services/api/cotraining/domain/notify.py services/api/cotraining/app/notify` — empty (triggers stay unwired)
- `grep -n 'must land before any real user\|Integration round 4\|0014 sits on' docs/DECISIONS.md` — lines 1043, 1045, 1055, 1057
- `grep -n SqlChatStore services/api/AGENTS.md` — line 29 and the chat bullet

### Phase 4: Project-wide validation

- `npm run generate -w @cotraining/contracts` — first run failed: `openapi-typescript is not installed: run npm ci at the repository root` (a fresh worktree has no `node_modules`). Ran `npm ci` (lockfile install, no dependency change; `package-lock.json` unchanged), then generate — pass; `git diff --stat -- packages/contracts` empty: the routes did not change this round
- `node scripts/check.mjs` with the slice staged — pass on the 4th run (exit 0, `all 18 steps ok (--fast)`; pytest 2487 passed, mobile 1545 passed; 22:58-23:08 UTC). Runs 1 to 3 failed only in `tests/db/` during a window of the run (26-31 % of pytest), every error the concurrent-run signature: `setting the password of role ct_owner failed (SQLSTATE XX000)` and `duplicate key value violates unique constraint "pg_authid_rolname_index"`; no failure outside `tests/db/`. Retries logged below (Step 4.3)

#### Concurrent-run retries (W12j dev-db-test-role-lock on the shared compose Postgres)

| Run | Start (UTC) | Result | Cause | Wait before next |
|---|---|---|---|---|
| 1 | 22:08 (0 `ct_test_*` at start) | exit 1: 31 failed, 59 errors, all `tests/db/` | XX000 on `ct_owner`, duplicate `pg_authid` key; 3 foreign `ct_test_*` databases named in DETAIL lines | polled: 0 at 22:17 |
| 2 | 22:17 | exit 1: 22 failed, 59 errors, all `tests/db/` | 374 XX000 lines, 3 `pg_authid` duplicates | polled 22:26-22:42: a foreign `ct_test_*` database present 22:26-22:31 and 22:33-22:38, 0 from 22:39 |
| 3 | 22:43 | exit 1: 20 failed, 54 errors, all `tests/db/` | 347 XX000 lines (a foreign run started again during it) | polled every ~10 s: a foreign database 22:53-22:57, gone 22:57:55; started at once |
| 4 | 22:58 | exit 0 | none | none |

### Manual verification (pending human)

- Each keep-both resolution preserves both sides' intent (no wp7 line dropped, no chat line dropped) — How to verify: `git diff main -- <file>` for the ten files against the round-1 changes log and wp7's commit 67bdffe — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | grep listed the ten files only |
| Step 1.2 | `[x]` | `grants.py` |
| Step 1.3 | `[x]` | `uow.py`; both imports present |
| Step 1.4 | `[x]` | `erasure/model.py` |
| Step 1.5 | `[x]` | `events.py`, `ports.py` |
| Step 1.6 | `[x]` | `composition.py`; build lines already present |
| Step 1.7 | `[x]` | `tests/db/support.py` |
| Step 1.8 | `[x]` | `tests/fakes.py` |
| Step 1.9 | `[x]` | `tests/http/conftest.py` |
| Step 1.10 | `[x]` | `tests/http/test_pact_membership.py` |
| Step 1.11 | `[x]` | grep empty |
| Step 2.1 | `[x]` | `0014_pair_chat.py`; one head |
| Step 2.2 | `[x]` | `test_chat_migration.py` docstring only |
| Step 2.3 | `[x]` | read only; disjoint |
| Step 3.1 | `[x]` | no edit to notify |
| Step 3.2 | `[x]` | DECISIONS item 11 |
| Step 3.3 | `[x]` | DECISIONS item 13 |
| Step 3.4 | `[x]` | DECISIONS round-4 heading and line |
| Step 3.5 | `[x]` | `services/api/AGENTS.md:29` |
| Step 4.1 | `[x]` | contracts byte-identical after `npm ci` |
| Step 4.2 | `[x]` | `node scripts/check.mjs` |
| Step 4.3 | `[x]` | three retries, each a concurrent run (see Phase 4 table) |
| Step 4.4 | `[x]` | no minor fixes were needed |
| Step 4.5 | `[x]` | no Major found |

## Additional or Deviating Changes

- `npm ci` at the worktree root before regenerating the contracts
  - Reason: the generator and the mobile steps of `check.mjs` need the locked `node_modules`, which a fresh worktree lacks; it installs the lockfile, adds no dependency and leaves `package-lock.json` unchanged
  - Trace: Step 4.1
- The platform file `delivery/cotraining/decisions/2026-12-30-1.md` is cited in the round-4 line, not edited
  - Reason: it lies outside this worktree; the plan's Open Decision 3 assumed the existing cotraining-D10 record is cited
  - Trace: Step 3.4

## Blockers

- none: every plan step is `[x]`. The three failed `check.mjs` runs were the concurrent W12j run on the shared compose Postgres (see the Phase 4 retry table), not the slice; run 4 exited 0.

## Release Summary

16 files in the slice's round-4 delta (10 conflict resolutions, the 0014 re-point and its test docstring, DECISIONS, AGENTS.md, this log; contracts regenerated unchanged). Migration chain: 0012 -> 0013 (wp7, landed) -> 0014 (this slice), one head; 0015 (wp4-session-start-draw) must re-point onto 0014 when it lands. No deploy, no production migration: the revision is expand only and is applied only to localhost compose Postgres in tests. Open follow-up that must land before any real user: the user's own chat messages in the data export (AC-9.3, DECISIONS item 13).
