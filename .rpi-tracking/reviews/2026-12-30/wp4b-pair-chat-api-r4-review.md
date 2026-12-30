<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r4 | agent: review:wp4b-pair-chat-api-r4 -->
# Review: wp4b-pair-chat-api-r4 (integration round 4 of the pair chat onto main daa305f, behind wp7)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4b-pair-chat-api-r4-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-r4-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp4b-pair-chat-api-r4-research.md`
**Reviewed at commit:** daa305f827cf5904af782f6724886baa88ca553a (the slice staged on top, uncommitted)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Worktree `C:/dev/af-wt/wp4b-pair-chat-api-r4` (repo cotraining, branch `run/wp4b-pair-chat-api-r4`). Rules applied: the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. Skills read in the platform: rpi-review v1.0.8 (1e94c1dec59a) and rpi-conventions v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`; the preloaded rpi-conventions copy carries the same header.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- none

### Major

- none

### Minor

- **F-m1 (RT2):** the in-memory erasure store clears chat bodies only when a chat store is passed in or set after construction — `services/api/tests/fakes.py:1635-1637` — Confidence: 80/100
  - Why: zero-context reviewer; verified. `FakeUnitOfWork` passes `chat=self._chat`, but `tests/app/test_erasure_tick.py:534` has to set `erasure_store.chat` by hand, and a future erasure world that forgets it gets a fake erasure that leaves bodies in place. The database path is covered (`tests/db/test_chat_store.py:244-261`), so this is test hygiene, not a defect in the product. The code dates from round 0, not this round.
  - Recommended action: optional polish in a later round: make `chat` required on `InMemoryErasureStore`, or have the erasure world build it.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); fidelity ran because the script scheduled it)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran, no findings (its lensFiles list was empty; it read the test and migration files of the diff anyway); security dropped (no critical path). Budget 5, total 650.1.
Findings log: written

No member raised a BLOCK. Every second-opinion claim was fact-checked against the cited line (all hold). One zero-context SUGGEST is dismissed: the database test it asks for exists in `tests/db/test_chat_store.py:244-261`.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-r4-changes.md:75 | The check exit 0 comes from the changes log, run 4 after three logged concurrent-run failures; the lead re-ran ruff, mypy, 1781 non-DB tests and 52 DB tests green
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/fakes.py:1637 | The in-memory erasure store clears chat bodies only when a chat store is wired in; a new erasure world that forgets it would leave bodies in the fake silently
- RT3 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/tests/db/test_chat_migration.py:162 | Asked for a test that another member's body survives the erasure statement; test_chat_store.py:253 already asserts the partners' bodies are kept
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1052 | Integration round 1 item 2 says 0014 now revises 0012; it is history, superseded by item 11 and round 4, but reads as the present state
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1038 | The accepted polling residual is stated more broadly than needed: both chat writes lock the pact row first, so seq order equals commit order within one pact
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1045 | The data export still omits the user's own chat messages; marked must land before any real user, and should be tracked as a release blocker for a real-user launch
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0014_pair_chat.py:132 | The composite key keeps a reaction in its pact but not on a message; only the service answers 404 for a reaction on a reaction, as documented
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1 | The platform record for cotraining-D10 is cited, not edited, as the plan assumed; the main session may add a line there
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/test_nudge_migration.py:116 | The nudge downgrade tests now pass through 0014 first on an empty table; the lead ran test_nudge_migration green
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/chat.py:176 | The reaction route sits under the timeline item, not the pact, so pact membership lists two chat routes; test_timeline_membership covers the third
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/erasure.py:137 | The erasure body clear matches the personal data map entry and the ct_erasure grants in 0014 and grants.py
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:1043 | Item 13 marks the export gap as must land before any real user, as the task asked

## Lower-confidence notes (below report threshold)

- none beyond the NOTE rows above.

## Five checks

1. **Plan coverage.** Every plan step (1.1 to 4.5) is `[x]` in the changes log's `## Plan step status`, each with a matching file or a read-only note. No finding.
2. **Research fidelity.** The keep-both resolution follows the round-1 pattern research selected (wp7's nudges first, the chat second). Verified in the diff from daa305f: `grants.py` (docstring 0013 then 0014 paragraph; `partner_nudges` closed, then `timeline_items`), `uow.py` (both properties), `app/erasure/model.py:138-143` (both map entries), `app/events.py`, `composition.py:84-85`, `tests/http/conftest.py:101-124`, `tests/http/test_pact_membership.py:52-56`. Research citations spot-checked: `notify.py:136-137` (both triggers `Timing.unwired`, untouched), `0014_pair_chat.py:44` (now `"0013"`), `tests/db/support.py:41`, `adapters/db/erasure.py:137`. The commit equals the research commit, so no drift. No finding.
3. **Convention compliance.** `ruff check` and `mypy` pass (lead re-run). Frozen history holds: 0013 is not edited. Docs ship with the code (`services/api/AGENTS.md`, `docs/DECISIONS.md`). No finding.
4. **Validation evidence.** `node scripts/check.mjs` exit 0 on run 4 (the changes log, with three failed runs whose every error carries the concurrent W12j signature, logged with times). The lead re-ran a subset (below). No conflict marker remains (`git grep` exit 1). `alembic heads` prints one head, `0014`. No finding.
5. **Scope discipline.** No change under `apps/`, `scripts/spikes/` or `infra/`; no new dependency (`npm ci` installed the lockfile unchanged, a documented deviation); no push, realtime or outbox wiring. No finding.

## Documented Deviations (not findings)

- `npm ci` at the worktree root before regenerating the contracts — Rationale: a fresh worktree has no `node_modules`; the lockfile is unchanged (changes log, Additional or Deviating Changes).
- The platform record `delivery/cotraining/decisions/2026-12-30-1.md` is cited, not edited — Rationale: outside the worktree; plan Open Decision 3.

## Outstanding (not findings)

- Manual check that each keep-both resolution preserves both sides' intent — from changes log, Manual verification (pending human). The lead read all ten resolved diffs against daa305f and found nothing dropped from either side; the human check stays David's.

## Validation Re-run (if performed)

- `git grep -nE '^(<<<<<<<|=======$|>>>>>>>)' -- services packages docs` — no output (exit 1)
- `uv run --directory services/api alembic heads` — `0014 (head)`, one head
- `uv run --directory services/api ruff check .` — pass
- `uv run --directory services/api mypy .` — pass (316 source files)
- `uv run --directory services/api pytest tests/app tests/http tests/domain` — pass, 1781 passed
- `uv run --directory services/api pytest tests/db/test_chat_migration.py tests/db/test_nudge_migration.py tests/db/test_grants.py tests/db/test_erasure_coverage.py tests/db/test_chat_store.py` — pass, 52 passed (started with 0 `ct_test_*` databases in cotraining-postgres-1; no retry needed)
- The full `node scripts/check.mjs` was not re-run by the lead, to stay off the shared Postgres while W12j runs; its exit 0 is the changes log's run 4.

## Follow-Up Work

### Deferred from scope (planned)

- The user's own chat messages in the data export (AC-9.3) — must land before any real user. Source: DECISIONS item 13, round-0 RT14.
- Push for a chat message and nudges in chat (wp7's unwired `chat_message` and `reaction` triggers) — Source: DECISIONS item 13, plan Out of Scope.
- `wp9-report-chat-message` (AC-9.1 for chat) — Source: DECISIONS item 12.

### Discovered during review (new)

- Make the chat store required on `InMemoryErasureStore` (RT2) — Reason: a fake erasure world can silently skip the body clear, Severity: Minor.
- Tighten the wording of DECISIONS items 6 (polling residual, RT5) and Integration round 1 item 2 (RT4) — Reason: they read broader or more current than the code, Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
