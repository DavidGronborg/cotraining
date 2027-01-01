<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-live-channel-r1 | agent: review:wp4-live-channel-r1 -->
# Review: wp4-live-channel-r1 (rework round 1, the listener gap fails closed)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-live-channel-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-r1-research.md`
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d with the slice staged (worktree C:/dev/af-wt/wp4-live-channel-r1, branch run/wp4-live-channel-r1, repository cotraining)
**Review date:** 2026-12-31

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 2

This is review round 2. Round 1's findings are fixed and verified: the secret-scan entry is narrowed (F-M1), the interleaving test and the listener-restart test exist (F-m1, F-m2), and DECISIONS item 11 states the gap re-check's cost (F-m3). One new Major stands, in docs. The rewritten services/api AGENTS.md D6 line now says that D12 lifts the build lock only for push and the live channel. Main's line, and decision record cotraining-D12, also lift it for camera, upload, media and the moment job. The rewrite also drops main's sentence about the push sender switch. The fix is one line, so rework stays in `/rpi-implement`.

Ran unattended inside `/wf-wave`. The Agent tool was not available, so the five checks ran in this agent's own context. The build, test and lint commands come from the worktree's `CLAUDE.md`. The rpi skills and `SKILLS.lock.json` were read in the platform repository. Skill headers loaded: rpi-review v1.0.8 `1e94c1dec59a` and rpi-conventions v1.1.13 `67c025802547`. The project copy and the preloaded copy are the same, and both match the lock.

## Findings

Reported findings have confidence 80 or higher. Observations at 50 to 79 go in their own section below.

### Critical

None.

### Major

- **F-M2 (RT16):** The AGENTS.md D6 line misstates cotraining-D12. Evidence: `services/api/AGENTS.md:32`; base `e316212:services/api/AGENTS.md:32`; platform `delivery/cotraining/decisions/2026-12-31-2.md` (decision line). Confidence: 100/100
  - Why: Check 3 (conventions: docs ship with the code, and the spec is the source of truth) and check 5 (scope). The new line opens with "no camera, upload, queue consumption or push code before C1 to C4 close". It then says D12 lifts the lock for "push delivery ... and the live channel ... alike". So camera, upload, media and the moment job now read as still locked. D12's decision lifts the build lock for "camera, upload, media processing, the moment job, push delivery and the live channel". Main's line (base) named all six. The rewrite also drops main's last sentence: the push sender is `cotraining.adapters.push`, behind `COTRAINING_PUSH_SENDER` (off by default), with no Expo SDK dependency. The parallel slices wp4-media-pipeline-r1 and wp4-moment-job build under this very lift, and an agent that reads this line would treat their code as locked. The round 1 lead read this line and missed the regression. The zero-context reviewer caught it this round.
  - Recommended action: `/rpi-implement`. Rewrite line 32 so D12 lifts the build lock for building and testing camera, upload, media processing, the moment job, push delivery (W14c, W14b) and the live channel. Keep that real users wait for C1 to C4 (THREAT-MODEL 5A). Keep the S-2 echo note. Restore main's push-switch sentence. Correct the "D6 line" wording in DECISIONS item 17 and the changes log to match.

### Minor

- **F-m4 (RT20):** The positive arm of the new secret-scan test checks nothing. Evidence: `scripts/secret-scan.test.mjs:127`. Confidence: 100/100. The constant key `EXPO_ACCESS_ENV` holds no secret-named word. The lead probed `scanText` and got 0 findings with the entry and 0 without it. The plan's real line, `ACCESS_TOKEN_ENV = "..."`, gives 0 with the entry and 1 without it. Use that key, so the test fails if the entry is removed. The negative half, the four assignment shapes, is sound.
- **F-m5 (RT17):** The interleaving test polls `asyncio.Lock`'s private `_waiters`. Evidence: `services/api/tests/app/test_live_hub.py:390-393`. Confidence: 85/100. That attribute is a CPython internal and can change in another Python version. A hook in the worker path, such as an event set by the fake source or the access stub when the signal is taken, would be a sturdier signal. The test does still fail without the lock (changes log, Rework 2 negative control).

## Re-review 2

### Re-review 2 status

⚠️ Needs Rework

Round 1's work list, verified:

- F-M1 (RT1, RT2): fixed. `scripts/secret-scan.mjs:91-97`: the entry's match is `"COTRAINING_EXPO_ACCESS_TOKEN"` with its quotes. The new test asserts that four assignment shapes are still found. The test lens re-ran them against the old bare-name entry and got 0 findings, so the test pins the fix. `node scripts/secret-scan.mjs` reports 0 findings.
- F-m1 (RT4): fixed. `test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow` (`test_live_hub.py:362`). The negative control (lock replaced by `if True:`) is recorded in the changes log. Its use of `_waiters` is F-m5.
- F-m2 (RT5): fixed. `test_the_listener_restarts_for_a_connection_after_the_last_one_left` (`test_live_hub.py:106`) asserts `starts == 2` and that a signal is delivered.
- F-m3 (RT13): fixed. DECISIONS item 11 (`docs/DECISIONS.md:1169`) now states the cost: one `user_open` read per open socket plus one read per followed topic, under the serial lock, with a batched read named as the follow-up.

The carried Major F-M4/RT29 holds. `hub.py:227-233`: the gap runs `_recheck_all` over every connection before `RESYNC`. `_recheck_all` (`hub.py:262-270`) closes 1013 on any exception and moves on to the next connection. The gap tests and the raising re-check tests pass.

New this round: F-M2 (RT16), F-m4 (RT20), F-m5 (RT17).

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 7.5, pinned always), ran. Dropped: security (score 0, no critical path). Because security was dropped, the lead covered the secret-scan entry under check 3 again: it is narrowed, and the probes confirm it.
Findings log: written

The lead fact-checked every second-opinion claim. The dismissed ones are listed below. No BLOCK was raised. The fidelity check marked the AGENTS.md requirement met. The lead overrode that on the evidence above (RT16): the line states D12 for push and live, as the task asked, but it drops the rest of D12's scope that main's line carried.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:91 | The new value allowlist entry matches by substring, so any generic-assignment finding that contains the variable name passes, a real token assigned to it included; the lead reproduced 0 findings with it and 1 without
- RT2 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:91 | Same as RT1: the entry lets a real token committed to the Expo access token variable in any file pass the scan; narrow it to the quoted constant or a path entry
- RT3 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:91 | Dismissed: the entry is not narrow enough; a synthetic value assigned to the variable passes the scan with the entry and is found without it
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:194 | No test interleaves a subscribe paused in its access read with a queued access signal for that pact, the invariant the serial lock exists for
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:158 | No hub test reconnects after the listener stopped on the last leave and checks that a fresh start and worker deliver signals to the new connection
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:134 | The hub queue is unbounded and the worker holds the serial lock across access reads; same as the carried review RT4 and RT5, a follow-up
- RT7 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:136 | Dismissed: the listener start opens through _open, which closes its connection on any failure (listen.py:65), so a failed start leaves nothing open
- RT8 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:232 | Dismissed: push is a no-op once a close code is set (protocol.py:139), so a socket the re-check closed gets no resync
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_live_hub.py:405 | The gap path has no mixed-outcome test where one re-check raises and the other connections keep their follows and get resync
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_live_hub.py:273 | No failure test makes session_pact raise for a session-only follower; the code path is shared, so the risk is low
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:91 | The allowlist entry is outside the named scope and recorded as a deviation; its defect is RT1
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/live/hub.py:231 | The gap re-check runs under the serial lock, as the plan accepts; malformed payloads still skip a re-check, per the plan Open Decisions
- RT13 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/live/hub.py:255 | A gap re-check holds the serial lock across a read per connection and topic; the plan says DECISIONS item 11 notes the cost, and it does not
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/live/hub.py:233 | Checked: the re-check runs first, a failing read closes 1013, and resync no-ops on the closed sockets; the gap failure test covers it
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/hub.py:271 | A gap re-checks connections one at a time under the lock, which delays subscribes on a large replica; acceptable at the D12 synthetic-tester scale
- RT16 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/AGENTS.md:32 | The D6 rewrite names only push and live as lifted by D12, so camera, upload, media and the moment job read as still locked, and main's push switch sentence is lost; D12 lifts all six
- RT17 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_live_hub.py:390 | The interleaving test polls the private asyncio.Lock attribute _waiters, a CPython internal; a hook in the fake source or the access stub would be a sturdier signal
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:232 | Resync after a gap goes to every connection, closed ones included; it relies on push being a no-op once a close code is set, which protocol.py:139 guarantees
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:199 | Subscribe checks a held topic and the cap before user_open, so an erased user at the cap gets limit, not a close; unreachable in practice, as the erasure signal closes the socket
- RT20 | SUGGEST | confirmed | - | af-reviewer | test | scripts/secret-scan.test.mjs:127 | The positive arm is vacuous: its key holds no secret word, so it gives 0 findings with or without the entry (lead probed); the plan line key ACCESS_TOKEN_ENV gives 1 without it
- RT21 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/live/hub.py:232 | After a gap re-check, resync goes to every connection and relies on push being a no-op on a closed socket; the failing-case test asserts no resync before the close
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:91 | The allowlist entry is narrow and recorded in DECISIONS item 17, though it lies outside the live-channel scope
- RT23 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/live/hub.py:227 | Dismissed: the cost of the sequential gap re-check under the serial lock is already stated in DECISIONS item 11, with a batched read as the follow-up (RT13 fixed)
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/live/hub.py:268 | The fail-closed except catches Exception only, so a cancellation mid re-check skips the rest; benign, since the worker is cancelled only when the last connection unregisters
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:91 | The narrowed entry matches the quoted name with its quotes under generic-assignment only; an assignment to the variable is still found
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/hub.py:276 | A gap re-checks every socket one by one under the serial lock and stalls fan-out meanwhile; fine at tester scale, batching is a later option
- RT27 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:1 | Dismissed: necessity: the entry is needed, since main's scan is red on the landed push-sender plan and check.mjs fails without it; it is documented and tested
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/hub.py:215 | The gap is handled after the reconnect re-issued LISTEN, so a signal between the new LISTEN and the re-check is covered by both paths; the order is correct

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. Recorded here, not filed as findings. Anything below 50 is left out.

- The mixed-outcome gap case (RT9) and a raising `session_pact` (RT10) are still untested. Evidence: `services/api/tests/app/test_live_hub.py:405`. Confidence: 60/100. The changes log, Rework 2, records them as not taken. Both run through the same `_recheck_all` loop, which other tests cover.

## Documented Deviations (not findings)

- The `scripts/secret-scan.mjs` allowlist entry. Rationale: main's scan has been red since wp7-expo-push-sender landed, and the plan file it fails on is read-only after its gate (changes log, Additional or Deviating Changes). Round 2 narrowed the entry to the quoted name.
- Step 2.2 asserts `a.socket.sent.empty()` after the close instead of reading frames. Rationale: a closed fake socket refuses sends, so the two checks are equivalent.

## Outstanding (not findings)

- Manual: the AGENTS.md D6 line matches D12's scope. This is pending human verification and blocked by F-M2 until the line is rewritten.
- Manual: the negative controls are genuine (changes log Phase 2 and Rework 2). This is pending human verification.
- Carried from round 0 and unchanged by this round: RT16, RT26 and RT40 of the carried review (session end and block keep the socket open), RT17 ("approve" means verification), and RT19 (the root CLAUDE.md and AGENTS.md D6 text). These wait for David.

## Validation Re-run (if performed)

- `uv run pytest -q tests/app/test_live_hub.py` (in services/api): pass, 58 tests.
- `node --test scripts/secret-scan.test.mjs`: pass, 13/13.
- `node scripts/secret-scan.mjs`: pass, 1473 files, 0 findings.
- `scanText` probe (scratchpad script, nothing written to the worktree): `EXPO_ACCESS_ENV = "<name>"` gives 0 findings with the entry and 0 without it. `ACCESS_TOKEN_ENV = "<name>"` gives 0 with it and 1 without it. This is F-m4.
- `node scripts/check.mjs`: not re-run by the lead. A full run takes 10 to 19 minutes against a database shared with four parallel slices. The implementer's Rework 2 run passed with exit 0 (18 steps; pytest 2805 passed; jest 116 suites, 1819 tests), per the changes log.
- Check 1, plan coverage: every plan step is `[x]` in the changes log's Plan step status, and Rework 2 lists a row for each round 1 finding.
- Check 2, research fidelity: the research commit e316212 equals the review commit. `hub.py:227-233` and `hub.py:262-270` still implement the selected approach. The citation `protocol.py:139` (push guard) was spot-checked.
- Check 3, conventions: F-M2 (docs), F-m5 (test robustness).
- Check 5, scope: no path under `apps/`, `infra/` or `scripts/spikes/`, no migration and no dependency in the diff (`team.files` and the changes log's Bounds).

## Follow-Up Work

### Deferred from scope (planned)

- Bound the hub queue and take the subscribe read out from under the serial lock (carried review RT4, RT5, RT30). Source: plan Out of Scope.
- Re-check on a malformed access payload. Source: plan Open Decisions.
- Hosted VERIFY of the listener across scale-out (DECISIONS W14e item 16). Source: research Potential Next Research.

### Discovered during review (new)

- A batched access read for the gap re-check, if replicas grow past the synthetic-tester scale. Reason: RT15, RT26, and DECISIONS item 11. Severity: Minor.
- Parallel slices wp4-media-pipeline-r1 and wp4-moment-job may edit the same D6 line. Reason: RT16. The union review should compare the landed text with D12. Severity: Minor.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-live-channel-r1` (it reads this review log as its work list).
