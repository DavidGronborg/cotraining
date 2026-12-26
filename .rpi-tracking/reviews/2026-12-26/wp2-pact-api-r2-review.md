<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-pact-api-r2 | agent: review:wp2-pact-api-r2 -->
# Review: wp2-pact-api round 2 (revision 0003 runs as the hosted admin)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp2-pact-api-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp2-pact-api-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp2-pact-api-r2-research.md`
**Reviewed at commit:** 4fb8694d11d6e20719e1383a575ce1146f243a01 plus the staged slice files (worktree C:/dev/af-wt/wp2-pact-api-r2, branch run/wp2-pact-api-r2, repo cotraining)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

The repo's rules come from its own `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`. Its verification command is `node scripts/check.mjs --full`. The research commit equals HEAD (4fb8694), so citations have not drifted. All three task requirements are met. Revision 0003 has the guarded grant and revoke, and I checked that the constants are byte-identical to 0002's. The admin test is pinned to 0003, covers the pact tables and has a fourth stripped control. The W4 references are qualified by slice. Both round-1 minors are fixed and recorded as pact-api decisions 16 and 17. The two minors below are cheap follow-ups and do not block the merge.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** DEPLOY.md cites "W4 hosting decisions 10 and 14", but decision 14 is a hosting round 2 decision. The slice's own convention (DECISIONS.md:331) says those are cited as "W4 hosting round 2 decision N". — `docs/DEPLOY.md:35` — Confidence: 90/100
  - Why: check 3 (convention compliance), raised by the zero-context reviewer, and I confirmed it against the hosting section: decision 14, "Two walls, two guarded grants", comes after the Round 2 heading. The reference is still unambiguous, because the hosting list numbers on without a break, so this is a style mismatch with the slice's own rule. A reader cannot actually look up the wrong decision.
  - Recommended action: write "W4 hosting decision 10 and W4 hosting round 2 decision 14". It is a one-line docs edit and can ride with any later slice.
- **F-m2 (RT12, also RT2, RT4):** The two-invite race test overlaps the accepts with a fixed `asyncio.sleep(0.05)` and never asserts that they overlapped. On a loaded machine its negative control (removing `FOR UPDATE`) could pass without anyone noticing. — `services/api/tests/db/test_pact_events.py:235` — Confidence: 80/100
  - Why: check 4/test lens, raised independently by three members. I read the code: `lock_pact` comes before `members()` (`commands.py:281-282`), and only the hold inside `members()` widens the window. With the lock in place the test is deterministic: the second accept waits and then sees a full pact. Without the lock, it fails only if the second accept reads the members inside the 50 ms window. The changes log records that the control failed as expected once.
  - Recommended action: replace the sleep with an `asyncio.Event` handshake, so the first accept holds until the second has started its read.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); the fidelity check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

None of the members raised a BLOCK. I fact-checked every second-opinion claim. RT11 is dismissed. The code it calls unneeded is the round-1 review's first recommended fix for F-m1 (its RT3), which the task asked for when it is cheap and safe. Pact-api decision 16 already offers David the text-only alternative. The other second-opinion claims hold against the cited lines.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DEPLOY.md:35 | Hosting decision 14 is a round 2 decision, but the line cites it without the round 2 qualifier that the slice's own reference convention prescribes
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_pact_events.py:235 | The race overlap rests on a fixed 50 ms sleep, so the FOR UPDATE control is a weak proof under load, though the test is a sound regression guard
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:331 | The AGENTS.md W3 references are a different wave and need no qualifier; every W4 reference this diff touches is qualified
- RT4 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_pact_events.py:235 | The race test never asserts that the two accepts overlapped; an asyncio Event barrier would make it deterministic
- RT5 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_pact_commands.py:232 | The plan-lock start test covers only a CET Sunday; no case has a DST-change week or another zone
- RT6 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/pact/commands.py:317 | The F-m1 fix moves the start a week later for activations at or after the Sunday lock; it is recorded as pact-api decision 16 and David may reverse it
- RT7 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/AGENTS.md:50 | The file is outside the named ownership; the edit is docs-only reference qualification, taken as open decision O1
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:331 | Older unqualified references in infra, revisions 0001 and 0002 and round-1 comments are covered by a convention paragraph rather than requalified
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0003_pacts.py:20 | Revision 0003 is edited in place, which is sound only while no hosted database has been migrated
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/test_migration_admin.py:165 | The 0003 strip case keeps the revoke line, which is harmless because the upgrade fails before it runs
- RT11 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:324 | necessity: the plan-lock loop changes the start date of a pact activated after the Sunday lock; decision 16 offers the text correction instead
- RT12 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/db/test_pact_events.py:243 | The race test relies on a fixed sleep for overlap; on a slow runner it could pass without the lock; consider an asyncio Event handshake
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:331 | Unqualified W4 references in code comments are resolved only by the one convention paragraph; consistent but easy to misread

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The plan-lock start test has no DST-week or non-CET case (RT5). — `services/api/tests/app/test_pact_commands.py:232` — Confidence: 55/100 — `plan_lock_at` goes through `local_to_utc`, which other tests already exercise across DST.

## Documented Deviations (not findings)

- The admin-test docstring says only 0001 grants wall 1 and that 0001 to 0003 grant wall 2. The plan said "Revisions 0001, 0002 and 0003 grant both". Rationale: accuracy; plan Step 2.3 itself notes this (from changes log §Additional or Deviating Changes).
- The F-m2 test also asserts that exactly one new `domain_events` row is written. Rationale: AC-X2 costs one line (changes log).
- Open decisions taken unattended on the plan's recommendations. O1 edits `services/api/AGENTS.md` (docs only). O2 fixes F-m1 in code, recorded as pact-api decision 16. O3 leaves `infra/` and the round-1 comment references to the convention paragraph (changes log).

## Outstanding (not findings)

- Manual check, constants byte-identical to 0002: I diffed both DO blocks of `0002_identity.py` against `0003_pacts.py`, and they are identical. Closed by this review.
- Manual check, the DECISIONS reference note and round-2 block read correctly and renumber nothing: I read them, and pact-api round 2 continues at 15 after 14. David still reads the text himself.
- The hosted behaviour stays unproven until David's first `mode: migrate` (docs/DEPLOY.md; D6). That step is David's.
- Choice for David: pact-api decision 16 (code fix) or the text correction of decision 8. Nothing reads `starts_on` before W6.

## Validation Re-run (if performed)

- Constants diff, `0002_identity.py` against `0003_pacts.py` (`_SCHEMA_CREATE_GRANT`, `_SCHEMA_CREATE_REVOKE`): identical
- `docker compose -f infra/compose.yaml up -d --wait postgres` (localhost 4711, synthetic data), then `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_migration_admin.py tests/db/test_migration.py tests/db/test_grants.py tests/db/test_pact_events.py tests/db/test_pact_store.py tests/app/test_pact_commands.py tests/http/test_pact_membership.py`: pass, 93 tests with no failure. These include the four stripped controls (`0003-without-schema-create` is the permanent form of the task's negative control) and the enumerator test of `test_pact_membership.py`.
- `pytest tests/db/test_migration_admin.py tests/db/test_pact_events.py -k "admin or raced or without"`: pass (7)
- `uv run --directory services/api ruff check`: pass
- `uv run --directory services/api mypy`: pass (137 source files)
- I did not re-run `node scripts/check.mjs --full`. The changes log records exit 0 with 20 steps ok and the slice files staged. It also records the manual 0003 negative control and the 404 enumerator control, each failing first and then restored with `git checkout --`. The tree I tested matches the staged files that log describes. Afterwards I stopped postgres with `docker compose down`.

## Follow-Up Work

### Deferred from scope (planned)

- `infra/main.bicep` references at lines 60, 411 and 615 stay unqualified (infra is forbidden this round). Source: plan §Out of Scope.
- Tick wiring of `expire_pauses` and `complete_due` (pact-api decision 9, W6). Source: research §Potential Next Research.
- The remaining round-1 NOTEs stay recorded in `.rpi-tracking/findings/2026-12-22/wp2-pact-api.jsonl`. Source: plan §Out of Scope.

### Discovered during review (new)

- Qualify DEPLOY.md:35 as "W4 hosting round 2 decision 14" (F-m1). Reason: the slice's own convention. Severity: Minor
- Make the race test's overlap deterministic with an asyncio Event (F-m2). Reason: the negative control depends on timing. Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
