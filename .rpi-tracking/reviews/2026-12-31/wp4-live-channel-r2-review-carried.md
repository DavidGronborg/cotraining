<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-live-channel-r2 | agent: review:wp4-live-channel-r2 -->
# Review: wp4-live-channel-r2 (rework round 2 of the live channel)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-r2-research.md`
**Reviewed at commit:** 9d8cb16d86e63f5e49c59c197b3bf423848cb837 with the slice staged (worktree C:/dev/af-wt/wp4-live-channel-r2, repo cotraining, branch run/wp4-live-channel-r2)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Round 2 closes every item the task names. The D6 line states D12's full scope and keeps main's push-switch sentence and the S-2 echo note. The scan test's allowed arm uses the real ACCESS_TOKEN_ENV line and is proven both ways. The interleaving test waits on a contention event, not on `_waiters`. F-m1, F-m2, F-m3 and the fail-closed gap re-check still hold. The lead re-ran `node scripts/check.mjs` with the slice staged: exit 0 on the first run, no retry. The two Minors are documentation and dead-code items. They do not block the merge.

Ran unattended in `/wf-wave` as the review lead (team posture). No Agent tool: every check ran in this agent's context. Skill headers loaded: rpi-review v1.0.8 `1e94c1dec59a` and rpi-conventions v1.1.13 `67c025802547` (project copy and preloaded copy), both equal to `SKILLS.lock.json`. The worktree has a CLAUDE.md, and the verification command comes from it and from the task: `node scripts/check.mjs`.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT5):** DECISIONS item 17 ("Round 1") credits round 1 with round 2's work and names the wrong test file. Evidence: `docs/DECISIONS.md:1216`. Confidence: 90/100
  - Why: check 3 (convention: docs ship accurate with the code). Item 17 says the D6 line states D12's full scope and that the round-1 entry was dropped at the W15i rebase. Both happened in round 2, and item 18 records them as round 2. Its last clause makes `secret-scan.test.mjs` the subject of "adds tests for the subscribe and access-signal interleaving and the listener restart (F-m1, F-m2)". Those tests are in `services/api/tests/app/test_live_hub.py` (`test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow`, `test_the_listener_restarts_for_a_connection_after_the_last_one_left`). Plan Step 1.2 asked for this wording, so the plan carried the error.
  - Recommended action: in item 17, keep round 1's own content (the gap re-check, its tests, the in-wave fixes, F-m1 and F-m2 in `test_live_hub.py`). Move the D6 and allowlist clauses to item 18 or drop them there.
- **F-m2 (RT10):** The `quoted` helper in the scan's temp-repo negative control now serves no entry. Evidence: `scripts/secret-scan.test.mjs:193`. Confidence: 95/100
  - Why: check 5 (necessity). Round 1 added the helper for its own entry, `"COTRAINING_EXPO_ACCESS_TOKEN"`, which started with a quote. That entry was dropped at the rebase. Every value entry left in `scripts/secret-scan.mjs:59-93` starts unquoted, so the `startsWith('"')` branch never runs. It is harmless: the suite passes 13 of 13.
  - Recommended action: a necessity option, not a verdict. Restore main's one-line map (`git show HEAD:scripts/secret-scan.test.mjs`, line 176), or reword the comment to say the helper is defensive.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer; check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 10, pinned always, ran); security dropped (score 0, no critical path)
Findings log: written

No member raised a BLOCK. The lead fact-checked every second-opinion claim against the cited code. RT16's citation is corrected from `services/api/AGENTS.md:19` to `:32`, where the D6 line is; the claim holds there. RT5's citation is corrected from `docs/DECISIONS.md:1213` to `:1216` (item 17) and RT8's from `:1207` to `:1214` (item 15). RT1 cites item 18 at `:1217`, not `:1218`, which is blank.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1217 | Item 18 claims hold; the lead ran check.mjs with the slice staged and it exited 0, all 18 steps, pytest 2873 passed, no retry
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_live_hub.py:322 | No test has one named connection raise while another named one re-checks and is dropped normally; the all-raise test does prove the loop goes on past a raise; carried RT9 follow-up
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_live_hub.py:155 | The bad-token arm overwrites the last three signature characters; the jti is random, so about one run in 65536 the token stays valid and the test fails; rare, a round-1 line
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_live_hub.py:386 | The interleaving test swaps the hub's private serial attribute; a rename fails loudly in monkeypatch, and the plan accepts the coupling
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1216 | Item 17 credits round 1 with the W15i rebase and the D6 rewrite, which are round 2 work, and names the scan test as adding the interleaving and restart tests, which live in test_live_hub.py
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.test.mjs:193 | The wrapped ACCESS_TOKEN_ENV line nests quotes and is still suppressed as one finding per entry; the suite passes 13 of 13 in the lead run
- RT7 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/tests/app/test_live_hub.py:583 | Dismissed: FAST sets the rate window to 60 seconds in live_support.py:32, so 21 pings cannot roll the window over on a loaded machine
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1214 | The unbounded outgoing queue per connection is documented in item 15 and carried as RT6; revisit the bound when snap, moment or chat frames land
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_live_hub.py:163 | No test shows a refused subscribe counts against the rate limit; session_became_due is covered by the publishes-nothing test in test_live_signals.py; a round-1 gap
- RT10 | SUGGEST | confirmed | - | af-reviewer | test | scripts/secret-scan.test.mjs:193 | necessity: the quoted helper serves no entry now that the round-1 quoted entry is gone; restore main's one-line map or call the helper defensive
- RT11 | NOTE | confirmed | - | af-reviewer | test | scripts/secret-scan.test.mjs:124 | Verified: the allowed arm uses ACCESS_TOKEN_ENV, the control removes exactly one entry and the line is then found, and four value shapes are found
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.test.mjs:125 | F-M1 and RT20 hold: main's narrow entry at secret-scan.mjs:93 allows the constant line only, and a value assigned to the variable is still found
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/app/test_live_hub.py:376 | RT4 and RT17 hold: the test swaps the serial lock at hub.py:111 for a subclass with a contention event and polls no private lock state
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/app/test_live_hub.py:107 | RT5 holds: the listener restarts after the last socket left, starts reads 2, and a later signal reaches the new socket
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:1210 | RT13 and the gap re-check hold: item 11 states the serial-lock cost, and the fail-closed 1013 close is stated and tested
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/AGENTS.md:32 | RT16 holds: the D6 line names all six WP4 items D12 lifts, keeps the push-switch sentence and says the S-2 echo shares no code with the live channel
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/app/test_live_hub.py:404 | Any later acquire would set the cleared event, but only the worker contends at that point, and the final calls check makes the test sound
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:1217 | Item 18 does not mention negative controls; the changes log records both, applied and restored, which is where the record belongs
- RT19 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.test.mjs:124 | Dismissed: necessity: the finding itself asks for no change, and the loop over four value shapes is cheap and needed

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, recorded here and not filed as findings. Confidence below 50 is left out.

- Mixed-outcome re-check test (RT2) — `services/api/tests/app/test_live_hub.py:322` — Confidence: 70/100 — real, but the parametrised all-raise test at `:296` already fails if the loop stops after a raise. The open case is a non-raising named connection after a raising one. It is round 1's code and the carried RT9 follow-up.
- Bad-token flake (RT3) — `services/api/tests/app/test_live_hub.py:155` — Confidence: 55/100 — the jti comes from `secrets.token_hex()` (`jwt_tokens.py:70`), so the signature is random. The chance is about 1 in 65536 per run. The fix is to change one character to a value different from the original.
- Refused subscribe against the rate limit (RT9) — `services/api/tests/app/test_live_hub.py:163` — Confidence: 60/100 — decision 5 states it and no test pins it. It is round 1's scope.

## Documented Deviations (not findings)

- `_ContendedLock.acquire` returns `Literal[True]` rather than the plan's `bool` — Rationale: mypy strict rejects narrowing the override's return type away from typeshed's (changes log, Additional or Deviating Changes).
- Tracking text names the token variable and the constant line but never writes a value assigned to it — Rationale: repo rule (changes log, Additional or Deviating Changes).

## Outstanding (not findings)

- The D6 line matches D12's scope: the changes log leaves it pending human verification. The lead read `services/api/AGENTS.md:32` against `delivery/cotraining/decisions/2026-12-31-2.md` (the decision line) in the platform repo, and the six items, the hosted dev environment, David's devices and THREAT-MODEL 5A all match. David may still reword it.
- The landed D6 line agrees with the parallel slices' wording (wp4-media-pipeline-r2, wp4-moment-job-r1): for the union review, after they land.
- Carried items waiting for David (from research, Open Decisions): session end and block keep the socket open, "approve" means verification, and the root CLAUDE.md and AGENTS.md D6 text.

## Validation Re-run (if performed)

- `node --test scripts/secret-scan.test.mjs`: pass (13 of 13).
- `uv run --offline pytest tests/app/test_live_hub.py -q` (in services/api): pass.
- `grep -rn --include=*.py _waiters services/api/tests`: nothing.
- `git diff HEAD --stat -- scripts/secret-scan.mjs`: empty. Main's allowlist entry at `scripts/secret-scan.mjs:93` is kept unchanged.
- `node scripts/check.mjs` with the slice staged: **pass**, exit 0, `check: all 18 steps ok (--fast)`, pytest 2873 passed, mobile 2017 passed, web lint, typecheck, test and build ok. It took 10 min 36 s and ran once, with no retry.
- Plan coverage: every step 1.1 to 3.4 is `[x]` in the changes log's Plan step status, each with a matching file or command. Research fidelity: spot-checked `scripts/secret-scan.mjs:93`, `hub.py:111` (`self._serial = asyncio.Lock()`), `live_support.py:32` and `docs/DECISIONS.md:1210`. All resolve, and HEAD equals the research commit. Scope: round 2 changed only the four planned files plus its tracking files. Nothing under `apps/`, `infra/`, `scripts/spikes/`, no lockfile, no migration and no hub change.

## Follow-Up Work

### Deferred from scope (planned)

- Batched access read for the gap re-check, a bounded hub queue, and a subscribe read outside the serial lock — Source: research, Potential Next Research (RT6, RT15, RT26).
- Hosted VERIFY of the listener across scale-out — Source: DECISIONS W14e item 16.
- A mixed-outcome re-check test and a raising `session_pact` test — Source: research, Potential Next Research (RT9, RT10).

### Discovered during review (new)

- Make the bad-token arm deterministic (RT3) — Reason: a random jti gives a rare false failure. Severity: Minor (lower confidence).
- A test that a refused subscribe counts against the rate limit (RT9) — Reason: decision 5 states it untested. Severity: Minor (lower confidence).

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
