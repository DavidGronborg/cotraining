<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-ci-secretscan | agent: review:wp0-ci-secretscan -->
# Review: wp0-ci-secretscan (CI workflow and secret scan in the check chain)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp0-ci-secretscan-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp0-ci-secretscan-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp0-ci-secretscan-research.md`
**Reviewed at commit:** 027ff3fdb338004eceba3bdaf015585dfea3eba3 (uncommitted slice changes in worktree C:/dev/af-wt/wp0-ci-secretscan, after rework round 2)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 6

Round 2. The rework closed every finding from round 1: F-M1 and F-m1 to F-m6 are each verified fixed against the code, and a re-run confirms it. The chain is green. The round-2 team raised no BLOCK and no REQUEST_CHANGES. Six Minor (SUGGEST) items are confirmed. They are small hardening and wording items, carried as fix-now follow-up for the next change that touches these files (see Follow-Up Work). Under the Severity definitions none of them is a critical or major finding, so none sends the slice back.

Run unattended (wf-wave, nobody present). The repository is the external repo C:/dev/cotraining; its CLAUDE.md and AGENTS.md give the commands. The rpi skills and SKILLS.lock.json were read in the platform checkout. The loaded headers equal the lock: rpi-review 1.0.8 1e94c1dec59a and rpi-conventions 1.1.11 e98bc35f780e (the preloaded personal copy and the project copy carry the same header). The Agent tool is not available to this role, so the five checks ran in this agent's own context.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None. F-M1 (RT1) from round 1 is fixed: the lockfile path entries are gone, a path entry now covers only the rule ids in its rules list (scripts/secret-scan.mjs:96), and a synthetic credential URL is flagged in package-lock.json (re-run probe, and scripts/secret-scan.test.mjs:80).

### Minor

Round 1's F-m1 to F-m6 (RT2, RT3, RT4, RT16, RT18, RT22) are fixed; see Re-review 2. Round 2's confirmed Minor findings:

- **F-m7 (RT25):** A value allowlist entry matches by containment, so a secret that merely contains an allowlisted value is suppressed — scripts/secret-scan.mjs:98 — Confidence: 95/100
  - Reproduced with a synthetic line: a quoted password value made of the placeholder plus a suffix gives 0 findings. Compare the captured value for equality instead.
- **F-m8 (RT26):** The bare-value branch of generic-assignment stops at a hash or comma, and misses letters-only values; only the letters-only case is documented — scripts/secret-scan.mjs:41 — Confidence: 90/100
  - Reproduced: a bare value with a hash in it, a comma-separated value and a letters-only value each give 0 findings. A heuristic scanner has false negatives; the fix is a test that records them on purpose, and a DECISIONS line.
- **F-m9 (RT27):** The concurrency comment and DECISIONS W1b item 5 say a main run always finishes; GitHub still replaces a pending run in the same group, so a middle push to main can be skipped — .github/workflows/ci.yml:20 — Confidence: 85/100
  - The running run does finish. The wording overstates it; reword, or add github.sha to the group key for push events.
- **F-m10 (RT33):** No test checks that check.mjs still runs the secret scan and the infra verify steps — scripts/ci-workflow.test.mjs:27 — Confidence: 90/100
  - grep finds no test reading scripts/check.mjs FAST. Removing either step leaves the scripts tests green.
- **F-m11 (RT34):** The ci.yml structural test does not assert the setup-node, setup-uv, npm ci and uv sync steps the task requires (round 1 RT13, raised again at SUGGEST) — scripts/ci-workflow.test.mjs:58 — Confidence: 90/100
- **F-m12 (RT45):** A staged file that is unchanged on disk is scanned twice, so one finding is reported twice (a necessity option, as RT7) — scripts/secret-scan.mjs:184 — Confidence: 90/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 181, pinned always, ran); security dropped (score 0, reason: no critical path). Because the slice is itself a secret-scanning control, the lead again read it through the security lens: no secret in any changed file (scan 0 findings; the probes and test fakes are assembled from fragments at runtime; output redacted), git spawned with argument arrays and no shell, checkout no longer persists the token. RT25 and RT26 are the security-lens findings.
Findings log: written

Lead fact-checks, round 2. No member raised a BLOCK. Earlier rows keep their text and change only status. RT1, RT2, RT3, RT4, RT16, RT18 and RT22 were verified fixed in the code and by the re-run (Re-review 2). RT11 is fixed: the temp repos set commit.gpgsign false and a local hooksPath (scripts/secret-scan.test.mjs:47-48). RT12 is fixed: the CLI stale path now has an end-to-end test (scripts/secret-scan.test.mjs:169). RT13 still holds and is raised again as RT34. Round-2 claims: RT25 and RT26 were reproduced with scanText on synthetic lines. RT27 matches GitHub's documented concurrency behaviour (one running and at most one pending run per group; a newer run replaces the pending one whatever cancel-in-progress says). RT33 holds because no scripts test reads check.mjs. RT45 holds because the staged pass at line 184 re-reads ACMR paths already read from the working tree. The fidelity NOTE cited ci.yml:62, but the file has 58 lines, so RT39 cites line 6, where the not-run statement is. The claim holds.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:67 | Path allowlist entries for the two lockfiles silence every rule in those files, not only the hash false positives their reason names; a URL with credentials in package-lock.json passes unflagged
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | .github/workflows/ci.yml:29 | actions/checkout keeps persist-credentials true, leaving the job token in the git config for the whole job; set it false since the job never pushes
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/ci-workflow.test.mjs:33 | The structural test checks only for secrets references, not vars references or that permissions stay read-only as the header claims
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:195 | The stale-allowlist exit runs only when root equals REPO_ROOT by string equality and no test exercises that CLI path end to end
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:41 | A letters-only bare value under a secret-named key passes while an all-digit count under a token-named key is flagged; documented trade-off with false negatives and positives
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:32 | url-credentials has no reference exemption, so a URL whose password part is an environment reference is flagged while generic-assignment lets references through
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:166 | A newly added staged file is scanned twice, as tracked and as staged, so one secret is reported and counted twice
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:160 | Files over 2 MB are skipped and listed without failing the scan; a large text file committed later would go unscanned
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/check.mjs:66 | infra verify in the fast chain makes a Bicep CLI a requirement for every slice verification; documented in CLAUDE.md and infra AGENTS.md
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | .github/workflows/ci.yml:29 | Action SHAs cannot be verified offline and the workflow never ran; push plus pull_request runs twice for a branch with an open PR
- RT11 | NOTE | fixed | - | af-reviewer | test | scripts/secret-scan.test.mjs:132 | The staged control commits in a temp repo without disabling commit signing or hooks; a global gpgsign or hooksPath would fail it for unrelated reasons
- RT12 | NOTE | fixed | - | af-reviewer | test | scripts/secret-scan.mjs:195 | Only the pure staleEntries function is tested; the CLI stale path was shown once by the manual control in the changes log
- RT13 | NOTE | confirmed | - | af-reviewer | test | scripts/ci-workflow.test.mjs:26 | The structural test does not assert the Node setup, uv setup, npm ci or uv sync steps the task requires
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .github/workflows/ci.yml:36 | The action, uv and Bicep pins cannot be checked from the worktree; a wrong tag or SHA shows only on the first remote run
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .github/workflows/ci.yml:49 | az bicep install puts the binary in the user azure bin directory, which infra verify looks in; the version tag is unverified
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | .github/workflows/ci.yml:20 | cancel-in-progress applies to every ref, so a newer push to main cancels the earlier main run; limit cancellation to pull request refs
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:137 | The scan relies on git ls-files and the cached diff in the checkout, which a default CI checkout supports, shallow clone included
- RT18 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | .github/workflows/ci.yml:29 | In CI the staged-diff half of the scan always sees an empty index; by design, and DECISIONS W1b should say so
- RT19 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:195 | A value entry could go stale if the logs quoting it were untracked; staleness failing the scan is the designed signal, not a defect
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | .github/workflows/ci.yml:49 | The Bicep lookup edge holds on paper; the first real CI run is the proof, listed under Outstanding
- RT21 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:41 | Claimed no positive test for a bare YAML value ending its line; the test file asserts exactly that case for the placeholder without its entry
- RT22 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | scripts/check.mjs:57 | necessity: the scripts-test step names its two test files, so a new scripts test is not run until the list is edited; a glob would avoid that
- RT23 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:151 | Five design PNGs over 2 MB are skipped and named in the output, a documented rule
- RT24 | NOTE | confirmed | - | af-crosscheck | fidelity | .github/workflows/ci.yml:4 | ci.yml has not run since there is no remote; the green-on-GitHub and red-on-failure criteria stay manual for David
- RT25 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:98 | A value allowlist entry matches by containment of the whole match, so a secret that contains an allowlisted value is suppressed; compare the captured value for equality
- RT26 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:41 | The bare-value branch stops at a hash or comma and misses letters-only values; only the letters-only gap is documented and no test pins the known false negatives
- RT27 | SUGGEST | confirmed | - | af-reviewer | zero-context | .github/workflows/ci.yml:20 | The comment and DECISIONS W1b item 5 say a main run always finishes, but a pending run in the group is still replaced by a newer one; the wording overstates it
- RT28 | NOTE | confirmed | - | af-reviewer | zero-context | .github/workflows/ci.yml:14 | Push has no branch filter and pull_request is set too, so a branch with an open PR runs the full check twice
- RT29 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:155 | The scan covers tracked files and staged blobs only, so a secret in a new file not yet added passes the local check; documented scope
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:178 | Files over 2 MB are skipped and listed with exit 0; a large text file would go unscanned without failing
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/check.mjs:27 | With no scripts test file left, the step would run node --test with no files, which discovers tests across the whole repository
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/secret-scan.mjs:214 | The stale check ties the Planted-not-a-real-1 entry to tracking logs; pruning them turns the fast check red for a reason unrelated to secrets
- RT33 | SUGGEST | confirmed | - | af-reviewer | test | scripts/ci-workflow.test.mjs:27 | No test checks that check.mjs FAST still holds the secret scan and infra verify steps; deleting either leaves every scripts test green
- RT34 | SUGGEST | confirmed | - | af-reviewer | test | scripts/ci-workflow.test.mjs:58 | The ci.yml structural test does not assert the setup-node and setup-uv steps before the check, which the task requires
- RT35 | NOTE | confirmed | - | af-reviewer | test | scripts/secret-scan.test.mjs:192 | Only the unknown-flag path of exit 2 is tested; a git failure such as a root that is not a repository has no test
- RT36 | NOTE | confirmed | - | af-reviewer | test | scripts/ci-workflow.test.mjs:54 | The persist-credentials check needs with and persist-credentials on the two lines right after checkout; another key first would fail it
- RT37 | NOTE | confirmed | - | af-reviewer | test | scripts/secret-scan.test.mjs:1 | The header says the file passes the scan it tests, but it is untracked, so the repository scan has not covered it yet
- RT38 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/secret-scan.mjs:155 | An untracked new file is not scanned until it is added; by design and documented in DECISIONS W1b item 4
- RT39 | NOTE | confirmed | - | af-crosscheck | fidelity | .github/workflows/ci.yml:6 | ci.yml has not run since there is no remote, and actionlint was not run; the Bicep install on the runner is unverified
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:155 | Tracked files plus staged blobs only; a secret in a new unstaged file is not seen until it is staged
- RT41 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:75 | Files over 2 MiB are skipped and printed but never fatal; acceptable now, revisit if large text files are tracked
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .github/workflows/ci.yml:31 | Action SHAs and the uv and Bicep versions cannot be verified offline; re-resolve at the first real CI run
- RT43 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:62 | The Planted-not-a-real-1 entry stays live only while the logs quoting it stay tracked; the stale check makes that visible, as intended
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | .github/workflows/ci.yml:53 | The CI Bicep install and the verify lookup in the azure bin directory hold by convention only; the first real CI run tests it
- RT45 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:184 | necessity: the staged pass re-scans files already read from the working tree, so a finding in an unchanged staged file is reported twice

## Lower-confidence notes (below report threshold)

None beyond the NOTE rows above.

## Documented Deviations (not findings)

- generic-assignment also matches bare values that end their line and contain a non-identifier character — Rationale: the compose placeholder is bare, so a quoted-only rule would leave its allowlist entry stale for good (changes log, Additional or Deviating Changes).
- Two allowlist entries beyond the plan's three (the verify self-test value and the Key Vault Secrets User role id) — Rationale: forced by the Step 3.2 triage, each with a reason in the code and in DECISIONS. After rework 2 the two lockfile path entries are gone, leaving three value entries.
- Stale-entry semantics: a path entry is stale when no tracked file has the path or it suppressed nothing, and the check runs only on this repository's root, compared by real path — Rationale: the temp-repo controls would otherwise always fail.
- The tracked control asserts 0 findings rather than a file count — Rationale: the temp file is both tracked and staged.
- Restore by scratchpad copy and cmp rather than git checkout — Rationale: the files were untracked.
- Read-only gitleaks history run — Rationale: a first data point for the manual history criterion.

## Outstanding (not findings)

- ci.yml goes green on GitHub on the first push — manual, pending David (no remote, D6).
- ci.yml turns red on one failing test — manual, pending David.
- History holds no secret (gitleaks before the first push) — manual, pending David.
- Action SHAs match the tags they claim — manual, pending David.
- Landing on C:/dev/cotraining is an A10 action David accepts.

## Validation Re-run (if performed)

- `node scripts/secret-scan.mjs` (worktree) — pass: exit 0, 125 files, 0 findings, no stale entry, 5 large PNGs skipped and named
- `node --test scripts/secret-scan.test.mjs scripts/ci-workflow.test.mjs` — pass: 19/19
- `node scripts/check.mjs` — pass: all 14 steps ok (--fast), with secret scan, scripts test, infra verify self-test and infra verify included
- `node scripts/check.mjs --full` — not re-run by the review (Docker compose smoke on fixed ports, which other worktrees may hold). The changes log records exit 0, 15/15, after rework 2
- PyYAML parse of ci.yml — parses; on keys pull_request and push; cancel-in-progress is the pull_request expression. actionlint is not available here, as the changes log says
- Synthetic probes with scanText: a credential URL is flagged in package-lock.json (F-M1 fixed); the RT25 and RT26 shapes give 0 findings (confirmed)
- `git status --porcelain` on apps/mobile, infra bicep files, package.json and the lockfiles — empty

## Re-review 2

### Re-review 2 status

✅ Complete

Round-1 findings, each checked against the code:

- F-M1 (RT1) fixed — scripts/secret-scan.mjs:96 limits a path entry to its rules list; the lockfile entries are removed (lines 53-54); tests at scripts/secret-scan.test.mjs:80, 102 and 113; probe confirms.
- F-m1 (RT2) fixed — .github/workflows/ci.yml:33 sets persist-credentials false; asserted at scripts/ci-workflow.test.mjs:51.
- F-m2 (RT3) fixed — scripts/ci-workflow.test.mjs:34-49 rejects vars references and asserts permissions are exactly contents read, with no job-level override.
- F-m3 (RT4) fixed — scripts/secret-scan.mjs:124 compares real paths; end-to-end stale test at scripts/secret-scan.test.mjs:169.
- F-m4 (RT16) fixed — .github/workflows/ci.yml:23 cancels only pull_request runs. Its comment overstates the guarantee (new RT27).
- F-m5 (RT18) fixed — DECISIONS W1b item 4 and the comment at .github/workflows/ci.yml:55-56.
- F-m6 (RT22) fixed — scripts/check.mjs:27 lists every scripts test with readdirSync.

The five checks, round 2:

1. Plan coverage: every plan step and the added Rework 2 row are `[x]` in the changes log, each with matching files. No finding.
2. Research fidelity: the review commit equals the research commit (027ff3f), so no citation drift. Rework 2 stays within the selected approach. No finding.
3. Conventions: CLAUDE.md notes the scripts-tests glob; LF folded before splitting (secret-scan.mjs:77, ci-workflow.test.mjs:12). No finding.
4. Validation evidence: the rework validation is recorded with output and mutation checks, and the review re-ran the fast chain green. Manual criteria stay pending, not faked. No finding.
5. Scope: Rework 2 edited only this slice's files; no change under apps/mobile, the infra bicep files or the lockfiles. No finding.

## Follow-Up Work

### Deferred from scope (planned)

- SHA pins for deploy.yml — Source: plan Out of Scope
- npm audit, pip-audit, SBOM (THREAT-MODEL T14) — Source: plan Out of Scope
- History scan in the chain — Source: plan Out of Scope (OD-2)

### Discovered during review (new)

- Value allowlist entries: match the captured value for equality, not containment (RT25) — Reason: a secret containing the placeholder is suppressed. Severity: minor
- Pin the generic-assignment false negatives in tests and DECISIONS, and consider allowing a hash with no whitespace before it (RT26) — Reason: undocumented gaps. Severity: minor
- Reword the concurrency comment and DECISIONS W1b item 5, or key push runs by sha (RT27) — Reason: the wording overstates. Severity: minor
- A test that check.mjs FAST holds the secret scan and infra verify steps, and one that ci.yml sets up Node and uv (RT33, RT34) — Reason: the wiring is not protected. Severity: minor
- De-duplicate a staged file that is unchanged on disk (RT45, RT7) — Reason: double reporting. Severity: minor
- Consider failing, not only listing, a skipped file over 2 MB that is not binary (RT8, RT30) — Reason: a large text file would go unscanned. Severity: note
- Guard the empty SCRIPT_TESTS list in check.mjs (RT31) — Reason: node --test with no files discovers tests repo-wide. Severity: note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
