<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: review:wp2-pact-api -->
# Review: wp2-pact-api (the pact API, W4)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp2-pact-api-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp2-pact-api-changes.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp2-pact-api-research.md`
**Reviewed at commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563 (slice staged, uncommitted)
**Review date:** 2026-12-22

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Repository: the external repository C:/dev/cotraining, worktree C:/dev/af-wt/wp2-pact-api, branch run/wp2-pact-api. Every path below is relative to that worktree. Its rules come from its own CLAUDE.md, AGENTS.md and services/api/AGENTS.md. The verification command is the repo's `node scripts/check.mjs --full`, which the task names. The rpi-review skill text (v1.0.8, 1e94c1dec59a) and rpi-conventions (v1.1.13, 67c025802547) were read from the platform's `.claude/skills`. Both match `SKILLS.lock.json`, and the preloaded rpi-conventions copy has the same header. The Agent tool was not available, so I ran the five checks myself rather than delegating them.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT3):** A pact activated on Sunday after 20:00 local time starts the next day, so its first plan lock has already passed. W4 decision 8 says that lock is "still ahead". — `services/api/cotraining/app/pact/commands.py:322` — Confidence: 90/100
  - Why: check 2/3, from the zero-context reviewer, and I confirmed it. `starts_on = week_start_date(now, zone) + 1 week` is the next local Monday. The plan for week W locks at the last `plan_lock` before W's Monday (DECISIONS W2 time-rules decision 2; `settings.py` `plan_lock` Sunday 20:00; `domain/planning_rules.py:45`). At Sunday 21:00, starts_on is the next morning, and its lock passed an hour earlier. No test covers a Sunday-evening activation. Nothing reads these columns before W6, so the effect today is that a recorded decision is wrong.
  - Recommended action: before W6 reads `starts_on`, either compute it as the first Monday whose `plan_lock_at` is still ahead of `now`, or correct decision 8 so it states the exception. Add a test at Sunday 20:00 plus one minute.
- **F-m2 (RT4):** The third-member guard across two outstanding invites has no database test. Only the same code is raced. — `services/api/tests/app/test_pact_commands.py:158`, `services/api/tests/db/test_pact_store.py:141` — Confidence: 85/100
  - Why: test coverage, from the zero-context reviewer, and I confirmed it. The single-use accept of one code is raced under two connections. Two different codes of one pact are proven only in sequence on the fakes. I read the code and think it is correct: `lock_pact` takes `FOR UPDATE` at commands.py:280, and under READ COMMITTED the members query that follows sees the first accept once it commits. But the guard depends on that row lock, and no test would catch the lock being removed.
  - Recommended action: add a `test_pact_store`/`test_pact_events` case that runs `asyncio.gather` on accepts of two codes by two users and expects exactly one success and one `pact_members` row added.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, which was opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 0, pinned always), ran; security dropped (score 0, no critical path)
Findings log: written

The fidelity verdict was aligned, and each of its ten requirement rows cites a line that I spot-checked (pacts.py:134, invites.py:54, commands.py:272, :301, :362, :390, test_pact_membership.py:112). No member raised a BLOCK. I fact-checked every second-opinion claim against the code. Two are dismissed (RT15, RT18), with the reason in the row.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/pact/commands.py:427 | expire_pauses and complete_due are commands only; no tick job calls them yet, so AC-2.4 auto-end is not scheduled in this slice (W4 decision 9)
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/pact/commands.py:67 | The live-session probe is a stub that always answers false until sessions exist (W6, W8), so the live-session refusal is wired but not exercised in production
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:322 | Activation on Sunday after 20:00 local starts the next Monday whose plan lock already passed, against W4 decision 8; no test covers it
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_pact_commands.py:158 | The third-member guard across two outstanding invites rests on the pact row lock but is proven only sequentially on fakes; no database race of two codes
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:385 | Leave on a completed pact is refused terminal_state, and list keeps every non-left membership, so completed pacts stay in GET /v1/pacts
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/invites.py:31 | The invite code path cap reuses device_field_max_chars instead of a key of its own; harmless at 200 chars but couples two rules
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:418 | Renew by one member enrols the partner in a new pending pact without their action; consent is still asked at signing
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/deps.py:65 | Malformed JSON is answered 422 before the membership dependency runs; this reveals nothing about the pact, but W4 decision 5 says a non-member never sees a 422
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:199 | create raises PactNotFound when the caller user row is missing, so POST /v1/pacts can answer 404, which its declared responses do not list
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_pact_membership.py:85 | The AC-X7 leak probe covers a never-member and an unknown id; a member who has left is checked only on GET in the route tests
- RT11 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_pact_commands.py:206 | The service sign test refuses only the upper bound plus one; the service lower-bound guard has no test of its own
- RT12 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_pact_events.py:129 | The complete and renew database cases share the module database with earlier cases and rely on a flush helper, so they are coupled by order
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/invites.py:62 | The preview limiter keys on the client host and counts per process; uvicorn proxy headers are configured at entrypoints.py:42, and per-replica counting is W4 decision 4
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/pact/commands.py:364 | consent_pause reads the live-session probe before the transaction and lock; no effect while the probe is a stub, move it inside when W6 wires a real one
- RT15 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/invites.py:62 | Claimed every caller may share one proxy bucket; dismissed, entrypoints.py:42-43 runs uvicorn with proxy_headers and forwarded_allow_ips, and per-replica is decision 4
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:373 | pact_paused stores paused_until as an empty string when it is None; consent always sets it today, but omitting the key would replay more cleanly
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:364 | Same as RT14 from the cross-layer view: the probe runs outside the unit of work, so a session starting in between is not seen once W6 wires it
- RT18 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:427 | necessity: claimed the due commands are unneeded; dismissed, plan step 2.2 names them and AC-2.4 needs the auto-end, recorded as W4 decision 9

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- W4 decision 5 says a non-member never sees a 422, but a malformed JSON body is answered 422 before dependencies run (RT8) — `services/api/cotraining/http/deps.py:65` — Confidence: 60/100 — the wording is imprecise, but nothing leaks, because the answer does not depend on the pact.

## Documented Deviations (not findings)

- A seventh settings key, `pact_members = 2`, so the count is 74 — Rationale: the literal scan refuses 2 in code, and the allowlist is outside the slice (changes log deviation 1, W4 decision 11).
- `due_pacts` on the port; the due commands read the clock rather than take a `now` argument; `PactMemberTaken` and `LiveSessionProbe` are in `ports.py` (deviation 2).
- The preview rate limiter is in the service, mirroring `request_magic_link` (deviation 3).
- The AC-X7 enumerator adds a structural check, because the handler's re-check under the lock would hide a missing dependency from a status-only test (deviation 4). I confirmed this with my own negative control (below).
- Eight member routes, not nine: the plan's own list has eight (deviation 5).
- Leave answers 204 (deviation 8); `pact_paused` carries `paused_until` (deviation 9).
- The fabrik-data ERD and MIGRATION-PLAN are not written in the platform, because the task forbids platform edits. The data facts are in the 0003 docstring and W4 decision 12 (deviation 12).

## Outstanding (not findings)

- Manual: confirm that no file outside the ownership list changed. My check: the staged set is the 32 files of the team's diffstat, plus the three untracked tracking artefacts. None is under `services/api/cotraining/domain/`, `services/api/tests/domain/`, `services/api/tests/http/test_fields.py`, `apps/` or `infra/`. A person still signs this off.
- Manual: read the W4 decisions section against the plan's Open Decisions. Every number in it is a proposal for David.
- Manual: confirm that no event payload carries forfeit text, a display name or an invite code. The `_event` calls in commands.py carry only ids, `length_weeks`, `weekly_target`, `paused_until` and `new_pact_id`, and `test_no_payload_carries_forfeit_text_a_name_or_a_code` asserts it.
- Handoff to David (W4 decision 14): a hosted migration step for 0003; a shared rate-limit store or a single replica; the tick wiring of `expire_pauses` and `complete_due`. On this client repository, the land itself is an A10 action for David.

## Validation Re-run (if performed)

- `node scripts/check.mjs --full` (in the worktree, slice staged): pass, exit 0, `check: all 20 steps ok (--full)`. Pytest 1403 passed, 0 skipped, with the database required; mobile 206 passed; the compose smoke passed and was taken down with `down -v`. No cotraining compose project was running beforehand.
- Negative control: I deleted `dependencies=[Depends(require_member)],` from the `POST /{pact_id}/leave` route (`services/api/cotraining/http/pacts.py:277`). `git diff --stat` showed 1 deletion, so the patch applied. `uv run --directory services/api pytest tests/http/test_pact_membership.py` then failed as expected: `test_route_answers_404_to_a_non_member[POST /v1/pacts/{pact_id}/leave]` and `test_enumeration_flags_a_route_without_the_member_check`. I restored the file with `git checkout --` from the index. The diff was then empty, and the file passed again (11 passed).
- Research commit e4b5a90 equals HEAD, so there is no citation drift. I spot-checked these research citations and they resolve: `app/events.py` run_command, `http/deps.py` current_user, `domain/zone_time.py:61` week_start_date, `domain/planning_rules.py:45` plan_lock_at.

## Follow-Up Work

### Deferred from scope (planned)

- Tick job wiring of `expire_pauses` and `complete_due` — Source: plan §Out of Scope (Open Decision 6)
- `PATCH /pacts/{id}/terms`, the `/i/{code}` web page, planning and pact weeks — Source: plan §Out of Scope, W4 decision 13

### Discovered during review (new)

- Correct the Sunday-evening start rule or decision 8 before W6 reads `starts_on` (F-m1) — Reason: the start rule and the plan lock disagree, Severity: Minor
- Database race test for two codes of one pact (F-m2) — Reason: the third-member guard depends on the row lock, Severity: Minor
- Move the live-session probe inside the unit of work when W6 wires a real probe (RT14, RT17) — Reason: a check-then-act window, Severity: Note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
