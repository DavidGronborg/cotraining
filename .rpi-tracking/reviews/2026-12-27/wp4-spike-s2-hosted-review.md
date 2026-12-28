<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted | agent: review:wp4-spike-s2-hosted -->
# Review: Spike S-2 (E4-0) measurement harness and runbook

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp4-spike-s2-hosted-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp4-spike-s2-hosted-research.md`
**Reviewed at commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 (the slice is staged, uncommitted, in worktree C:/dev/af-wt/wp4-spike-s2-hosted; round 2, after Rework 2)
**Review date:** 2026-12-27

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 2
- Minor: 7

Round 2. All thirteen confirmed findings of round 1 (F-M1 to F-M4, F-m1 to F-m9) are fixed, and I verified each one against the code and the tests: the harness tests pass 40 of 40, and infra verify, its self-test and the API spike tests are green. Two new Major findings stand, both in the harness, and both are cheap and local. First, the raw results file that runbook step 13 commits records the full answer of `az account show`. In a real login that answer carries the signed-in identity's email address under `user.name`, and neither `redact` nor `assertClean` removes it, so personal data would land in the repository. Second, the pulls row counts the tick job's pulls (every 5 minutes, about 50 in the jobs window) in its numerator but not in its denominator, so `pull-allowance` can read fail when the real figure passes. The `websockets` dependency is still missing. It is deferred (access-blocked: it needs a network call this slice may not make), and David decides it (changes log, Blockers). The default is fix now, so the work goes back to `/rpi-implement`.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

- **F-M5 (RT31):** The committed raw file can hold the signed-in user's email — `scripts/spikes/s2/measure.mjs:180` — Confidence: 90/100
  - Why: check 5, from the zero-context reviewer, re-read against the code. The `az` wrapper pushes every parsed answer into `raw`. `resolveTarget` calls `az account show -o json` (`measure.mjs:204`), and `writeResults` writes `raw` as `-raw.json` (`measure.mjs:251`). For a user login, az's answer includes `user.name`, which is the account's email address, and for a service principal it is the app id. `redact` (`lib.mjs:525`) replaces GUIDs, the storage name, the api host and pop receipts, and `assertClean` (`lib.mjs:543`) refuses tokens and keys, not emails. Runbook step 13 (`docs/spikes/S-2.md:58`) commits `docs/spikes/results/S-2-*.json`, which matches the raw file. The fake az in the tests answers `{ name }` only (`s2.test.mjs:363`), so no test sees this. CLAUDE.md treats personal data as never committed.
  - Recommended action: record only the fields the harness reads (`name` of the account), or drop the `account show` answer from `raw`. Add an email pattern to `redact` or to `assertClean`, and a fake `account show` that carries a synthetic `user.name` (for example `someone@example.invalid`), with a test asserting that the raw file does not contain it.
- **F-M6 (RT32):** The tick job's pulls inflate pulls per execution — `scripts/spikes/s2/lib.mjs:474` — Confidence: 85/100
  - Why: check 5, from the zero-context reviewer, re-read against the code. `jobPulls` takes every row that has a `JobName_s`. `pullQuery` (`measure.mjs:548`) includes `caj-cotraining-tick`, which `infra/main.bicep:736` schedules `*/5 * * * *`. The denominator, `executionsFromJobsResults` (`lib.mjs:450`), counts only the moment and media executions in the jobs results files. Over the 4 to 5 hour window of runbook steps 5 and 6, about 50 tick executions add their pulls to the numerator only, which raises `projectedGb` and can turn `pull-allowance` to fail on its own. This came in with the round-1 fix for RT7, which excluded the api's pulls but not the tick's.
  - Recommended action: count only the pulls of the jobs that the jobs results files name (moment and media), or match pulls to the execution names in those files. Add a sample row for a tick pull and a test asserting that it does not count.

### Minor

- **F-m10 (RT33):** The spike env guard checks that the condition text exists, not that it guards the entry — `infra/verify.mjs:226` — Confidence: 85/100. Moving the `COTRAINING_SPIKE_S2` entry into an unconditional array while some `spikeS2 == 'on'` text remains would still pass. Tie the match to the conditional block and add a self-test row for an entry outside it. (The member cited line 249; the rule is at line 226. Same observation as RT20.)
- **F-m11 (RT34):** A synchronous az call blocks the event loop during the hold — `scripts/spikes/s2/measure.mjs:605` — Confidence: 80/100. `azRunner` uses `spawnSync`, and the hold loop calls `replicas('hold')` every `--sample-every` seconds. While it runs, the client answers no ping and runs no timer, so a slow `az containerapp replica list` (above uvicorn's 20 s ping timeout) could be recorded as an ingress drop. Use an async spawn during the ws command, or sample replicas between beats with a time budget.
- **F-m12 (RT35):** `--hold 10800` always ends in the route's own duration cap — `scripts/spikes/s2/lib.mjs:13` — Confidence: 85/100. `MAX_HOLD_SECONDS` equals `spike_s2_connection_max_seconds` (`settings.py:164`), and the server's timer starts before the harness's, so the final probe arrives after the 1000 close. Cap the hold below the route's cap, with a margin. The default 7200 is unaffected.
- **F-m13 (RT36):** Ctrl-C does not skip the cold and hold phases — `scripts/spikes/s2/measure.mjs:476` — Confidence: 85/100. An interrupt during the wait for 0 replicas ends the wait, but the cold socket and the hold socket still open and a near-zero hold is written. Skip them when `interrupted` is set, as the idle loop does.
- **F-m14 (RT43):** The real open-timeout path is untested — `scripts/spikes/s2/s2.test.mjs:349` — Confidence: 85/100. The fake clock has `timeout`, `realDeps` has none, so a hosted run uses the `clock.sleep` fallback (`measure.mjs:405`), which no test exercises. Drop `timeout` from one fake run, or give `realDeps` the same method.
- **F-m15 (RT44):** The not-matched-twice assertion passes on null — `scripts/spikes/s2/s2.test.mjs:111` — Confidence: 80/100. `notEqual(undefined, first.name)` holds when `matchTrial` returns null. Assert the intended value.
- **F-m16 (RT51):** A refused write loses the whole run's measurements — `scripts/spikes/s2/measure.mjs:250` — Confidence: 80/100. `assertClean` throws before either file is written, for example on the word `password` in a raw az answer, so a multi-hour run ends with nothing. Write the results file before the raw one, or write a refusal note with the matched pattern and keep the measurements.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, other tier than the implementer, which is opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 362.5, pinned always) picked; security dropped (score 0, no critical path). The security lens was not pinned. The lead checked redaction in passing, which is where RT31 sits.
Findings log: written

Round 2 keeps rows RT1 to RT30 from round 1 byte for byte, changing only their status: the thirteen confirmed findings of round 1 and the NOTE rows RT18, RT19, RT24 and RT25 are fixed, each verified against the code. No member raised a BLOCK. The fidelity verdict is partial for one requirement, the `websockets` dependency, which is deferred as access-blocked (RT40, RT46). Four second-opinion claims failed their fact-check and are dismissed: RT47 (runbook step 10 removes the variable itself and step 12 checks it, so nothing relies on the redeploy resetting the env), RT48 (the entrypoint calls `uvicorn.run` without workers, so one process serves a replica), RT54 (folding the fires row would decide David's open question 2) and RT55 (the task asks for the Bicep parameter).

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:456 | Hold loop sends a heartbeat every 25 s but never awaits an echo and runs no final probe, so a silently dropped socket still reads held 7200 s and ws-survives-2h can pass
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:281 | An az error inside a jobs trial propagates after cleanup, so writeResults never runs and every completed trial is lost; runbook line 59 and DECISIONS item 8 claim otherwise
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:304 | Cleanup and matchTrial accept only executions started at or after visible minus 2 s, so an execution started at put time is neither matched nor stopped
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:181 | ws-idle fail path untested: every recorded ws trace echoes on all idle rows; add a trace with a dropped idle probe and assert ws-idle reads fail
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:433 | The idle phase ignores the open result; echo then sends on a CONNECTING socket, which throws and ends the ws run with no results file
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/http/spike_s2.py:53 | Connection cap checked before the awaited accept and counted after it, so concurrent handshakes can exceed spike_s2_connections_max
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:411 | pullsPerExecution counts executions only from pull rows, so it is about 1 by construction and cannot show cached starts; api replica pulls count as executions too
- RT8 | SUGGEST | fixed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:415 | mkdtemp directories at lines 415, 429, 437 and 483 are never removed, and lines 476 and 498 remove theirs outside a finally
- RT9 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:80 | az monitor log-analytics query needs the log-analytics extension, which may prompt to install and hang unattended; add it to the preconditions or preflight
- RT10 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:479 | The pulls KQL projects JobName_s and ExecutionName_s, unverified for jobs offline; a wrong column fails the whole query; list it under VERIFY
- RT11 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:89 | A real client sees HTTP 403, not 1008, when the flag is off; fix the wording and record the failed-open error so flag-off, missing library and ingress failure differ
- RT12 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:265 | The trial assumes the azure-queue scaler ignores a delayed message; list it under VERIFY and report an execution that starts before visible as its own case
- RT13 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:337 | job-moment-fires is implied by job-moment-lead under the proposed combination and cannot fail alone; say so in the row note for open question 2
- RT14 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/spike.py:21 | necessity: a separate adapter module for one env check; dismissed because research selected the dev_signin adapter pattern
- RT15 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/samples/results-pass.json:1 | necessity: bulky recorded samples could be generated; dismissed because the task asks for recorded synthetic samples
- RT16 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:1 | necessity: pulls and verdict commands could be dropped; dismissed because the runbook and the GHCR question need them
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:337 | Fires lateness is latency minus 90 s and lead already fails above 90 s, so fires adds no information when lead passes; the open question 2 proposal
- RT18 | NOTE | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:491 | The pulls command leaves a .s2-pulls KQL dotfile in docs/spikes/results, which step 13 may commit; it holds no secret
- RT19 | NOTE | fixed | - | af-reviewer | zero-context | services/api/cotraining/http/spike_s2.py:50 | Closing before accept gives a real client an HTTP 403 handshake rejection, not a 1008 close frame
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:226 | spikeS2Problems checks that the condition text appears somewhere in main.bicep, not that it guards the env entry
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/spike_s2.py:49 | While the flag is on, the unauthenticated route lets anyone hold all 4 sockets for 3 h; documented as open question 4
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/spikes/S-2.md:39 | websockets is not in uv.lock, so the hosted ws rows cannot pass until a follow-up slice locks it; named as precondition 5 and open question 5
- RT23 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/spikes/S-2.md:14 | How 90 s and 15 s combine is a proposal, since the record gives no rule; listed as open question 2
- RT24 | NOTE | fixed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:222 | The deepEqual of recomputed verdicts against the results file own verdicts is self-referential; an explicit assertion on the failing row would pin it
- RT25 | NOTE | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/spike_s2.py:4 | The module docstring says 1008 before the handshake; on the wire it is an HTTP 403, though the refusal itself holds
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:770 | The moment job KEDA rule may count delayed messages depending on scaler version; a start before visible needs its own interpretation
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:36 | Precondition 5 correctly flags the missing websockets dependency; a known gate, not a defect of this diff
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/spike_s2.py:49 | A WebSocket route is not in the OpenAPI schema, so no contract regeneration is needed; the counter is per process and the cap per replica, as documented
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:63 | The ws part is not runnable until a separate websockets slice lands; David should see this as a gate
- RT30 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:649 | A plain uv sync during step 2.1 probably reached PyPI once, against the no-network bound; disclosed and reverted, nothing remains in the slice; David notes it
- RT31 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:180 | The raw file records the az account show answer, whose user.name is the signed-in email; redact and assertClean let it through and runbook step 13 commits it
- RT32 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:474 | Pulls per execution counts the tick job pulls in the numerator but only moment and media executions in the denominator, so pull-allowance can read fail falsely
- RT33 | SUGGEST | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:226 | The spike env guard checks that the condition text appears anywhere in main.bicep, not that it guards the env entry; add a self-test row for an entry outside it
- RT34 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:605 | azRunner is synchronous, so a slow replica list during the hold blocks pings and timers and could read as an ingress drop
- RT35 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:13 | The harness hold cap equals the route duration cap, so a hold of 10800 s always ends in the route close before the final probe
- RT36 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:476 | Ctrl-C during the zero-replica wait still opens the cold and hold sockets and writes a near-zero hold
- RT37 | NOTE | confirmed | - | af-reviewer | zero-context | docs/spikes/S-2.md:74 | The hosted echo route cannot accept an upgrade until a WebSocket library is in the image; documented as precondition 5
- RT38 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:649 | The decision record discloses a probable single PyPI read during the lock attempt; reverted; same as RT30
- RT39 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:233 | A leftover execution of the previous trial that starts after the next put is counted as an early start of the wrong trial
- RT40 | REQUEST_CHANGES | deferred | access-blocked | af-crosscheck | fidelity | docs/DECISIONS.md:649 | The websockets dependency is not added, so the hosted route cannot serve a WebSocket; locking it needs a network call this slice may not make; David decides
- RT41 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-changes.md:208 | A plain uv sync probably made one PyPI read against the no-network bound; disclosed and reverted
- RT42 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/spikes/S-2.md:25 | How the 90 s lead and the 15 s tolerance combine is a proposal left to David as open question 2
- RT43 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:349 | The fake clock has timeout and realDeps has none, so the open-timeout fallback that hosted runs use is untested
- RT44 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:111 | The notEqual check also passes when matchTrial returns null; assert the intended value
- RT45 | NOTE | confirmed | - | af-reviewer | test | - | About 55 s2-test temp directories from round 1 remain in the OS temp directory; machine state, not a defect of the current file
- RT46 | REQUEST_CHANGES | deferred | access-blocked | af-crosscheck | second-opinion-a | services/api/pyproject.toml:8 | uvicorn is declared without a WebSocket library, so the hosted route refuses the upgrade; same gap as RT40, needs a network-holding slice
- RT47 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:60 | Claim that the redeploy is relied on to reset the env; dismissed because step 10 removes the variable directly and step 12 checks it
- RT48 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/spike_s2.py:57 | Claim that the per-process cap assumes one worker; dismissed because the entrypoint runs uvicorn.run without workers, one process per replica
- RT49 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:219 | The preflight reads the flag from containers[0], an az output shape on the VERIFY list
- RT50 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/check.mjs:34 | Test discovery now scans scripts/spikes for test files; a spike directory without one is skipped
- RT51 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:250 | assertClean throws before either results file is written, so one refused match loses a multi-hour run
- RT52 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:39 | Every ws row reads fail or not-measured until the WebSocket library lands; the runbook says so
- RT53 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:450 | Redaction of GUIDs could merge GUID-shaped execution names in the denominator; the usual names are safe
- RT54 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:14 | necessity: fold job-moment-fires into job-moment-lead; dismissed because the row reports the record stated count and folding it decides open question 2
- RT55 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | infra/main.bicep:97 | necessity: the spikeS2 parameter is never set on in a committed file; dismissed because the task asks for the flag as a parameter defaulting off

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The scaler's treatment of invisible messages decides whether early starts happen in practice — `infra/main.bicep:770` — Confidence: 70/100. Round 2 now records and stops them either way.
- Whether a blocked event loop exceeds uvicorn's 20 s ping timeout depends on az's latency on the session's machine — `scripts/spikes/s2/measure.mjs:605` — Confidence: 60/100. RT34 is filed for the mechanism, which the code shows.

## Documented Deviations (not findings)

- `matchTrial` takes a `notAfter` bound so that an unmatched trial does not shift later matches. Rationale: in the changes log, Additional or Deviating Changes.
- `verify.mjs` has six spike self-test rows rather than five, one for a duplicated env entry.
- The falsifiable line "az bicep build output contains COTRAINING_SPIKE_S2" does not hold as written: ARM resolves the condition at deploy time. The textual rule and its self-test rows are the guard.
- The Bicep description wording changed (a BCP237 apostrophe), and the KQL is passed as an `@file` because cmd.exe would read its pipes.
- The plan chose an always-mounted route with refusal, and the implementation follows the plan.
- Rework 2: a single missed heartbeat echo (10 s) ends the hold as a drop, and `resolveTarget` makes one more read-only az call (`az extension list`). Both are recorded in the changes log.
- `delivery/<slug>/STATUS.json` is not written: the worktree is the cotraining repository, which has no delivery folder.

## Outstanding (not findings)

- Step 2.1 is `[?]` with a documented blocker: `websockets==15.0.1` could not be locked offline (RT40, RT46, deferred access-blocked). David decides between options (a), (b) and (c) in the changes log's Blockers.
- Manual criteria, pending human verification: the runbook run end to end, the az command shapes and RBAC roles, and David's open questions 1 to 5. The quoted thresholds were checked in round 1 against `design/ARCH-EVALUATION.md:151`, `design/ARCHITECTURE.md:94` and `COST.md:41`.
- The probable single PyPI request during Step 2.1 (RT30, RT38, RT41) is disclosed. It crossed a D6 bound, so David should know.

## Validation Re-run (if performed)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass (40 of 40)
- `node infra/verify.mjs`: pass (`all checks ok`)
- `node infra/verify.mjs --self-test`: pass (every row ok)
- `uv run --frozen --offline pytest -q tests/http/test_spike_s2.py tests/test_settings.py` (in services/api): pass
- The full `node scripts/check.mjs` was not re-run here. The changes log records all 18 steps ok with the slice staged after Rework 2, and a negative control for each round-1 Major and for F-m2, each seen failing and restored.

## Follow-Up Work

### Deferred from scope (planned)

- The `websockets` (or `wsproto`) dependency, as its own slice with network. Source: changes log Blockers, runbook precondition 5.
- An optional passphrase on the spike route. Source: runbook open question 4.

### Discovered during review (new)

- Leftover `s2-test-*` directories in the OS temp directory from round 1 (RT45): machine cleanup, not a slice change. Severity: note.

## Re-review 2

Round 1 found four Major and nine Minor findings. Rework 2 fixed all of them: RT1 (each heartbeat awaits its echo, and a final probe precedes `hold-end`), RT2 (a per-trial catch, and results still written), RT3 and RT12 (cleanup from `insertionTime`, early starts recorded), RT4 (`ws-trace-idle-dropped.json` and its test), RT5 (`open-failed`), RT6 (the counter raised before `accept`, with a concurrency test), RT7 (the denominator from the jobs results files), RT8 (no temp directories), RT9 (the log-analytics extension in preflight), RT10 (`column_ifexists`), RT11 (the HTTP 403 wording), RT13 (the row note). The review team's second round raised two new Major findings (RT31, RT32) and seven Minor ones, listed above.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

- Round 1 causes: harness paths that could make a hosted run read wrong or lose its data (a hold passing on a silent socket, an az error losing every trial, early starts neither matched nor stopped) and a missing negative control for the idle drop.
- Round 2 causes: personal data reaching a committed file through the raw az record (RT31), and the tick job's pulls counted against moment and media executions only (RT32).
- Same or different: different. No round-1 finding recurs. RT32 sits in the code the RT7 fix changed: that fix excluded the api's pulls but not the tick's, so it is a gap in a fix rather than the same defect. RT31 is new: no round-1 reviewer looked at what the raw record holds for `az account show`. Both fixes are local to `scripts/spikes/s2/` and its tests.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-spike-s2-hosted` (it reads this review log as its work list).
