<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r2 | agent: review:wp4-spike-s2-hosted-r2 -->
# Review: Spike S-2 rework round 2 (fix the round-1 review's last pass)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp4-spike-s2-hosted-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp4-spike-s2-hosted-r2-research.md`
**Reviewed at commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 with round 1, round 2 and its second pass staged, worktree C:/dev/af-wt/wp4-spike-s2-hosted-r2, branch run/wp4-spike-s2-hosted-r2
**Review date:** 2026-12-27

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 3

This is the second review round of this run. The second pass fixed all seven findings of the first round (F-M1 to F-M3, F-m1 to F-m4). I read each fix in the code. The 56 harness tests pass, and the changes log records a negative control for each fix that fails without it. Every item of the round-2 task still holds. One new major stands, in a path no earlier pass raised: the `jobs` command keeps every 2 s execution-list answer whole in the raw file, and runbook step 13 commits that file (RT20). The fix is one `keep` argument in this slice's own file.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below. The first round's F-M1 to F-M3 and F-m1 to F-m4 are fixed (see Re-review 2) and are not repeated here.

### Critical

None.

### Major

- **F-M4 (RT20):** the raw file of a `jobs` run grows to tens of MB, and step 13 commits it. Evidence: `scripts/spikes/s2/measure.mjs:185` (every answer pushed whole), `measure.mjs:347` (the execution list, unfiltered), `measure.mjs:371` (polled every 2 s), `docs/spikes/S-2.md:58` (commit `S-2-*.json`, which matches `-raw.json`). Confidence: 85/100.
  - Why (check 5 and the zero-context reviewer's finding, verified): `listExecutions` calls `az containerapp job execution list` with no `--query`, and `settle` pushes each answer whole into `raw`. A trial polls about 45 times in its 90 s lead. The job's history grows by one execution a trial. The harness's own sample `samples/executions-moment.json` is 21.8 KB for 50 executions, about 437 bytes each. Fifty trials then keep about 45 × 437 B × (1 + … + 50) ≈ 25 MB with an empty history to start with, and up to about 100 MB when the job already holds a long history. The raw file is written pretty-printed and committed by step 13. That bloats the client repository for good, and a file near 100 MB is refused by GitHub's push limit, which costs a 3.5 h run its record. The offline tests use one or two trials and never see it.
  - Recommended action: `/rpi-implement`. Pass a `keep` to the execution-list call that records only the parsed fields (`parseExecutions`: name, startTime and status), or the last list per trial. Add a test that a multi-trial `jobs` run's raw file stays below a stated size or holds no `properties` of an execution list, with a negative control.

### Minor

- **F-m5 (RT21):** a pull of a minute or more is never timed. Evidence: `scripts/spikes/s2/lib.mjs:262`. Confidence: 80/100. `DURATION` reads only a plain figure in s or ms. The kubelet writes the duration as a Go duration, so a pull of 62.5 s reads `in 1m2.5s`, which the pattern cannot match. The slowest pulls then count as `unparsed` and drop out of the `pull-time` p90 and max. The row is report-only and shows the unparsed count, so nothing reads pass on it. Parse the `h`, `m`, `s` and `ms` parts, with a test.
- **F-m6 (RT22):** Ctrl-C in the middle of a trial turns that trial into a failed one. Evidence: `scripts/spikes/s2/measure.mjs:362` (the match loop ends on the press), `measure.mjs:381` (the trial is pushed with no execution and no error), against `lib.mjs:392` (no execution reads `fail`). Confidence: 85/100. An interrupted run then reads `fail` on `job-moment-lead` and `verdict` exits 1, for a trial that was never measured. It errs toward fail, never pass. Mark the cut trial `interrupted` and leave it out of the rows, with a test.
- **F-m7 (RT25):** the final-probe test would pass a regression to not-measured. Evidence: `scripts/spikes/s2/s2.test.mjs:895`. Confidence: 85/100. It asserts only that `ws-survives-2h` is not `pass` and ignores the exit code. The code reads a missed final echo as `fail`. Assert `fail` and exit 1, as the sibling test at `s2.test.mjs:730` does.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 541, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Round 2. The rows RT1 to RT19 keep their first-round text; only the status of a fixed row changed. I verified each fix in the code: RT1 at `measure.mjs:645`, RT2 at `lib.mjs:503-511`, RT3 at `measure.mjs:263` with calls at `:341` and `:517`, RT4 at `measure.mjs:589-592`, RT5, RT12 and RT13 at `measure.mjs:274-288` and `:741`, RT10 at `s2.test.mjs:879`, RT15 at `infra/verify.mjs:236-243`. All 56 tests pass, and `node infra/verify.mjs` passes on the committed `main.bicep`. No member raised a BLOCK this round. I fact-checked every new claim. RT29 failed its check: the test at `s2.test.mjs:357` reads `settings.py` and asserts the 10800 literal, so the two constants are tied by a test, not only by a comment. I lowered RT23 from SUGGEST to NOTE: it errs toward a high pulls-per-execution, so it can fail the allowance but never pass it falsely, and it shares its root with RT16.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:620 | The pulls KQL filters Log_s with has pull; KQL has matches whole terms, so the Pulling image and Successfully pulled image lines never match and the hosted query returns no pull rows
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:503 | With executions above 0 and no measured-job pulls, pulls per execution is 0 and pull-allowance reads pass once its inputs are given; no pull rows should read not-measured
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:485 | Only preflight refuses minReplicas other than 0; ws and jobs ignore it, so a min-1 api can read ws-survives-2h pass on a question that no longer applies
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:543 | The idle loop reuses a socket whose probe got no echo but saw no close, so later idle periods read not echoed whatever a fresh socket would do; the runbook says it reconnects
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:719 | onInterrupt uses process.once and logs nothing; Ctrl-C waits out the current sleep, and a second press kills the process with no results file written
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:371 | Cleanup stops every running execution of the job started since the put, a non-spike one too; runbook precondition 4 covers it, the code does not
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:639 | The pulls command leaves its query file in the results directory and runbook step 13 deletes it by hand; a finally could remove it
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:496 | The pull count takes pulled rows when any exist, else pulling rows; executions that log only Pulling inside the window are undercounted
- RT9 | NOTE | dismissed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:504 | Claimed a misleading jobs-in note at 0 executions; the note appears only when executions is null, so 0 executions reads not-measured with no note
- RT10 | REQUEST_CHANGES | fixed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:683 | The hold final probe is untested: with the final echo check at measure.mjs:593 made always true all 49 tests still pass; the lead reran this control
- RT11 | NOTE | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:698 | The changes log records no negative control for the clock.sleep open-timeout fallback test; the lens showed in a scratch copy that it can fail
- RT12 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:553 | Ctrl-C in the idle phase is noticed only after the current sleep of up to 900 s and one more probe; same root as RT5
- RT13 | NOTE | fixed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:525 | The zero-replica wait polls every 30 s, so Ctrl-C there takes up to 30 s; it still opens no socket
- RT14 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/lib.mjs:546 | Claimed the email shape catches an image digest; the shape needs a dot after the domain label and a sha256 digest has none
- RT15 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | infra/verify.mjs:238 | necessity: spikeS2EntryGuarded checks the exact line layout of main.bicep, so a harmless reformat fails verify; it fails closed, an option rather than a defect
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:454 | An execution that starts after a trial gave up matching is not in the denominator while its pulls count, so pulls per execution can read high
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/measure.mjs:596 | A final-probe miss on an open socket records echo-missed and no hold-end; the hold-end gating is correct in code
- RT18 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/spikes/S-2.md:58 | The runbook at-sign grep over the results files may flag a non-email value; it errs toward refusing a commit
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/measure.mjs:191 | The async az runner is never run by a test and no az call is allowed here; the changes log lists it as pending the first hosted run
- RT20 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:185 | Every az answer is kept whole in raw, each 2 s execution-list poll too; a 50-trial jobs run writes a raw file of tens of MB, which runbook step 13 commits
- RT21 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:262 | DURATION reads only a plain s or ms figure; a Go-style pull duration of a minute or more reads unparsed and drops out of the pull-time p90 and max
- RT22 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:352 | A trial cut by Ctrl-C before its match is pushed with no execution and no error, so it counts as failed and an interrupted run reads fail on job-moment-lead
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:417 | Cleanup stops extra executions since the put but never records them, so they miss the pulls-per-execution denominator; errs high, same root as RT16
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:212 | The guard check needs one guarded entry anywhere in the template, and the duplicate count matches one exact spacing only, so a second entry spaced otherwise escapes it
- RT25 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:895 | The final-probe test asserts only that the hold row is not pass and ignores the exit code, so a regression to not-measured passes; assert fail and exit 1
- RT26 | NOTE | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:740 | The clock.sleep fallback test checks only that clock.timeout is absent, not that the fake clock advanced; no negative control is recorded for it
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:58 | A pull line that names an image by digest keeps its at sign in the raw file and trips the step 13 grep; the deploy uses tags, so a false alarm at worst
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/verify.mjs:243 | necessity: the guard pattern refuses braces and brackets inside the env entry, so a future nested value would fail verify on a correct template
- RT29 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:17 | Claimed the hold cap and the route cap are tied only by a comment; the test at s2.test.mjs:357 reads settings.py and asserts the route cap literal
- RT30 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/measure.mjs:218 | The subscription name is recorded as it is; an email-shaped name is redacted, other personal text in a name would pass, and the step 13 grep catches emails only
- RT31 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/s2.test.mjs:1 | The fidelity member did not rerun the task's negative controls or the full check; the changes log records both and the lead reran the harness tests

## Re-review 2

The work list was the first round's three majors and four minors. Each is fixed:

- F-M1 (RT1): `PULL_FILTER` is `| where Log_s contains 'pull'` (`measure.mjs:645`). A test emulates KQL `has` and `contains` over the sample lines (`s2.test.mjs:400-405`).
- F-M2 (RT2): with executions known and no measured-job pull row, `pullsPerExecution` is null and `pull-allowance` reads `not-measured` with a note (`lib.mjs:503-511`).
- F-M3 (RT10): a full 7200 s hold whose final probe alone is silent ends in `echo-missed` with `beat: 'final'` and no `hold-end` (`s2.test.mjs:879`). F-m7 asks to tighten its last assertion.
- F-m1 (RT3): `requireMinZero` runs in `jobs` and `ws` (`measure.mjs:341`, `:517`).
- F-m2 (RT4): an idle probe with no echo closes its socket, and the next period reconnects (`measure.mjs:589-592`).
- F-m3 (RT5, RT12, and the note RT13): `interruption` logs every press, keeps its listener through `onSigint`'s `process.on`, and ends every wait at the press (`measure.mjs:274-288`, `:741`).
- F-m4 (RT15): `spikeS2EntryGuarded` matches tokens over comment-stripped, whitespace-folded text and refuses a condition on the right of `||` or `&&` (`infra/verify.mjs:236-243`).

The round-2 task's items still hold: M1 (`measure.mjs:218` narrows `az account show` to its name; redact and assertClean carry the email shape), M2 (`lib.mjs:494` filters to the measured jobs), the seven minors, and decision 14 and 15 in the W8 section of `docs/DECISIONS.md`. So do the four earlier-pass majors, each pinned by a named test that passes. The fidelity check reads aligned, and I agree.

The one new major (RT20) is outside every earlier work list. I confirmed it from the code and the harness's own sample size, as F-M4 describes.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

Round 1 of this run stopped on three majors: the pulls KQL could never match a real pull line (RT1), an empty pull answer could read the allowance as pass (RT2), and the hold's final probe had no test (RT10). Round 2 fixed all three and the four minors. It stops on one new major, RT20: the raw file of a `jobs` run is unbounded and committed. It is not the same cause. The first round's causes were false readings of the measurement (a query that finds nothing, a verdict that passes on nothing, an untested probe). This one is the size of the record the harness keeps. What the rounds share is the reach of the offline tests: they run one or two trials and feed parsed rows straight in, so neither the live query nor the volume of a real run is ever exercised. A third round should add a multi-trial size test beside the fix.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The 25 to 100 MB size of RT20 is an estimate from the sample's bytes per execution and the 2 s poll over a 90 s lead. The real history length of `caj-cotraining-moment` and the start latency move it. Evidence: `scripts/spikes/s2/samples/executions-moment.json`. Confidence: 70/100 on the upper bound. The finding stands at 85 on any bound: a committed file of 25 MB of repeated lists is already a defect.

## Documented Deviations (not findings)

- The `pulls` raw record shows `--analytics-query`'s value as `<query-file>`. Rationale: step 13's at-sign check, and the local path (changes log §Additional or Deviating Changes).
- This round's edits, the second pass's too, are staged on top of round 1's, so a control can be restored with `git checkout --`. Rationale: control restore and the staged secret scan.
- `FORBIDDEN` holds named shapes, and the password shape is named `passwd`. Rationale: a refused file records the shape's name and must pass the same check.
- `scrubForbidden`, `ECHO_TIMEOUT_SECONDS` and `onSigint` are exported, the bounded `matchTrial` call uses `insertionTime`, and the fake account answer carries the placeholder id. Rationale: each is given in the changes log.
- F-m4 was an option and was taken. Rationale: the line rule failed closed on any reformat (changes log).
- No `STATUS.json` was written. Rationale: the external repository has no `delivery/`, and STAGE-INPUT names none.

## Outstanding (not findings)

- The manual criteria in the changes log are pending human verification: runbook step 13, the hold cap and the refused-write text, decisions 14 and 15, the pulls KQL's `contains` on the first hosted run, Ctrl-C on the real process, and `azRunnerAsync` on the first hosted run. I read the text items in the files, and they are present as described. David certifies them.
- The `websockets` dependency (RT40, RT46 of round 1) is still deferred and is David's decision.

## Validation Re-run (if performed)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 56 of 56.
- `node infra/verify.mjs`: pass ("spike S-2 flag ok", "all checks ok"). `node infra/verify.mjs --self-test`: pass.
- `node scripts/secret-scan.mjs`: pass, 902 files, 0 findings.
- `uv run --frozen --offline --directory services/api pytest -q tests/http/test_spike_s2.py tests/test_settings.py`: pass.
- `git diff --cached --stat d5c9e20 -- apps packages`: empty, so `apps/` and `packages/` are untouched. Unstaged diff: empty.
- `node scripts/check.mjs` was not re-run. It runs the shared Postgres and the full mobile and web suites. The changes log records exit 0, all 18 steps ok, with the second pass staged.
- I ran no negative control of my own this round. The changes log records fifteen, each applied, checked as a change, run and restored.

## Follow-Up Work

### Deferred from scope (planned)

- The `websockets` dependency, a passphrase on the spike route (RT21 of round 1) and matching pulls to measured trials by execution name. Source: plan §Out of Scope.

### Discovered during review (new)

- RT6, RT7, RT8, RT16, RT23, RT24, RT26, RT27, RT28 and RT30 (notes). Reason: robustness of the hosted run and of the verify guard. Severity: note.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-spike-s2-hosted-r2` (it reads this review log as its work list).
