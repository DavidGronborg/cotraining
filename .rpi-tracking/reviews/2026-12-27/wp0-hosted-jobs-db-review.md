<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: review:wp0-hosted-jobs-db -->
# Review: give the hosted tick job its database URL (wp0-hosted-jobs-db)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp0-hosted-jobs-db-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp0-hosted-jobs-db-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp0-hosted-jobs-db-research.md`
**Reviewed at commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp0-hosted-jobs-db of repo cotraining), round 2
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Round 2 closes the round-1 work list. F-M1 (RT1) and its twin F-m5 (RT6) are fixed: a test now pins each database URL to its own role and password, and an in-memory planted swap to the api role or password fails it. F-m1 (RT2), F-m2 (RT4) and F-m3 (RT5) are fixed too. `node scripts/check.mjs` exits 0 with the slice staged, and the task's negative control still fails as required. Three minor items stay open as optional hardening of the text-based verify rule (RT13, RT16, RT17). None of them can let a wrong deploy through silently: each would fail loudly at what-if or deploy time, or fail verify falsely.

Reviewer provenance: rpi-review 1.0.8 | 1e94c1dec59a and rpi-conventions 1.1.13 | 67c025802547. The preloaded copy and the project copy carry the same header, and both equal `SKILLS.lock.json`. I read the skill texts in the platform checkout C:/dev/AgentFabrikken/AgentFabrikken. The repo's own `CLAUDE.md` gave the verification command.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None. F-M1 (RT1) is fixed: see Re-review 2.

### Minor

- **F-m4 (RT13):** TICK-JOB is text-based — `infra/verify.mjs:234` — Confidence: 80/100. Unchanged from round 1. It matches the migrate-job rule's style, and no change is asked.
- **F-m6 (RT16):** Nothing checks that tickSecretRefs iterates tickSecretNames — `infra/main.bicep:451` (rule at `infra/verify.mjs:249`) — Confidence: 85/100. If someone changed the loop to `keyVaultSecretNames`, tickEnv's `secretRef: kvDbUrlJobs` would name a secret the job does not declare. Every TICK-JOB check and the bicep build would still pass. The failure would show at what-if or deploy, not silently in production. A one-line check, `for secretName in tickSecretNames` inside the `var tickSecretRefs` block, would close it. It is optional hardening and goes under follow-up work.
- **F-m7 (RT17):** topLevelBlock keeps column-0 comments and decorators in the preceding block — `infra/verify.mjs:229` — Confidence: 80/100. RT8 was a NOTE in round 1. Round 2's wider DB_ACCESS pattern (`database-url-`, `db-password-` and `COTRAINING_DB_PASSWORD_`) raises it to a minor item. A future comment after mediaJob, such as the Outputs banner at `infra/main.bicep:854-856` gaining one of those names, would make verify fail on a comment-only change. Such a failure is a false alarm, never a false pass.

## Re-review 2

Work list: round 1's F-M1 and F-m1 to F-m5 (the changes log's `## Rework 2` table). I checked each one against the staged tree.

- **F-M1 (RT1), fixed.** `scripts/hosting-secrets.test.mjs:178` `urlEntries` parses the `$urls` block at `scripts/hosting-secrets.ps1:168-172` and resolves `$ApiUrlName` and `$JobsUrlName`. The test after it asserts `database-url-jobs` → `ct_jobs` + `db-password-ct-jobs`, the api URL → `ct_api` + `db-password-ct-api`, and the admin URL. A planted test swaps the jobs user, the jobs password and the api user in memory, asserts that each patch applies (`split(...).length - 1 === 1`, `notEqual`), and sees each swap detected.
- **F-m5 (RT6), fixed.** F-M1's test closes it.
- **F-m1 (RT2), fixed.** `unguardedUrls` lists every `$urls` key missing from `$wanted` (`scripts/hosting-secrets.ps1:143`). The list is empty today. A planted drop of `$JobsUrlName` makes it report `['$JobsUrlName']`.
- **F-m2 (RT4), fixed.** `infra/verify.mjs:236` DB_ACCESS now also covers the api's and the migrate job's refs, names and env, every `kvDbUrl*` and `kvRole*` name, both secret-name prefixes and both env names. Planted cases cover api refs, api env, migrate refs and a role password. The rule comment at `:32-34` and W7 decision 4 in `docs/DECISIONS.md` now say what counts, and the code bears out what they say.
- **F-m3 (RT5), fixed.** The cases `tick job on the shared env` (the `env is not tickEnv` branch) and `media job given the tick env` now exist. The second uses `replaceLast`, which throws when its anchor is absent, so it mutates the media block and not the moment block.
- **F-m4 (RT13).** No change was asked, so it stays confirmed as a minor item.

### Re-review 2 status

✅ Complete

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer: implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 39, pinned always, ran); security dropped (score 0, no critical path). As in round 1, the lead covered the secrets angle in checks #3 and #5. The staged diff names vault secrets and roles only, never a value.
Findings log: written

No member raised a BLOCK. I fact-checked every second-opinion claim against the code. Second opinion A said only the tick reads the URL among the jobs and that revision 0001 creates ct_jobs; both hold (`services/api/cotraining/adapters/db/config.py:10`, `services/api/alembic/versions/0001_domain_events.py:44`). Its grants come from revisions 0001 and 0004-0006. Second opinion B's round trip holds. Its necessity claim about DB_ACCESS is dismissed (RT24): the round-1 review asked for that guard (RT4), and W7 decision 4 rests on it. Rows RT1 to RT14 are round 1's, with only their status changed. Some round-2 member citations pointed at a blank or wrong line, so I recorded them at the line the claim rests on: RT15 at the test helper, not line 165; RT16 at the tickSecretRefs loop; RT21 at the parser line.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | test | scripts/hosting-secrets.test.mjs:153 | No test pins that database-url-jobs is composed as ct_jobs from db-password-ct-jobs; swapping to the api role keeps every test green
- RT2 | SUGGEST | fixed | - | af-reviewer | test | scripts/hosting-secrets.ps1:143 | No test checks that every URL name in the urls map is in the wanted list, so the soft-deleted guard could silently lose database-url-jobs
- RT3 | NOTE | confirmed | - | af-reviewer | test | scripts/hosting-secrets.test.mjs:158 | The kv-name count 8 to 9 is sound and the set equality doubles as a negative control; 12 of 12 pass, CRLF folded, no network
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | infra/verify.mjs:256 | The moment and media database check lists only tick names; api or migrate refs on those jobs would pass, against the rule comment and W7 decision 4
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | infra/verify.mjs:251 | No planted self-test for the env-is-not-tickEnv branch or for the media job branch; the moment case mutates only the first shared env
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/hosting-secrets.test.mjs:177 | Only the name set is tested; nothing checks the jobs URL pairs ct_jobs with db-password-ct-jobs (same gap as RT1)
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/hosting-secrets.ps1:171 | Pre-existing: overwriting db-password-ct-jobs after the first migrate recomposes the URL but the role keeps the old password; now the hosted tick would fail
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:223 | topLevelBlock counts comment and decorator lines before the next declaration into the previous block; no such comment exists today
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:145 | Docstring still says the hosted tick has no database login; outside the slice ownership, a documentation follow-up
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:716 | Between deploy and migrate the five-minute tick fails its database steps as ct_jobs; documented and expected
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:450 | tickSecretNames is a union, so a later duplicate of database-url-jobs in the extra names is de-duplicated and cannot break the deploy
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DEPLOY.md:27 | Order secrets, image, deploy, migrate is stated consistently in DEPLOY.md and the script hint; the pre-migrate failure mode is documented
- RT13 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | infra/verify.mjs:234 | TICK-JOB is text-based and misses a same-shape rename; acceptable and in the migrate-job rule style
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/verify.mjs:57 | The required count of three database URL secretRefs matches the three entries in main.bicep
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/hosting-secrets.test.mjs:178 | The test file grew well beyond the plan's one-line count change; the growth is the round-1 review's requested tests and stays within the script's own test
- RT16 | SUGGEST | confirmed | - | af-reviewer | zero-context | infra/main.bicep:451 | No check that tickSecretRefs iterates tickSecretNames; a loop over the shared names would leave the env pointing at an undeclared secret, caught only at what-if or deploy
- RT17 | SUGGEST | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:229 | topLevelBlock keeps trailing comments in the previous job block; with the wider name patterns a comment-only edit could make verify fail falsely on moment or media
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/AGENTS.md:5 | The doc says the hosted tick has the jobs URL since W7 in the present tense, while nothing is deployed until David runs the DEPLOY.md steps
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DEPLOY.md:33 | The no-failed-step check after migrate assumes ct_jobs holds every grant the tick needs; the grants come from earlier revisions and are unproven hosted
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | infra/main.bicep:450 | Confirmed correct: moment and media keep the shared refs and env, the tick gets its own, and each URL is composed as its own role from its own password
- RT21 | NOTE | confirmed | - | af-reviewer | test | scripts/hosting-secrets.test.mjs:186 | urlEntries skips a urls block line it cannot parse, so a fourth URL in another layout would escape the role check and the count of three
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:455 | The tick refs use the shared managed identity like the api; least privilege rests on the ct_jobs role, consistent with W4
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/verify.mjs:229 | A database reference reaching a job through a new indirect variable would not be caught by the block scan; acceptable for the current layout
- RT24 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | infra/verify.mjs:252 | necessity: the DB_ACCESS guard was called beyond the task; dismissed, the round-1 review asked for it and W7 decision 4 rests on it
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:450 | The tick env points at kvDbUrlJobs, the name the script writes, and the union de-duplicates a later duplicate name; same as RT11

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- `services/api/AGENTS.md` edits go slightly beyond the task's services/api ownership clause ("only if a job needs its settings key documented") — `services/api/AGENTS.md:5,24` — Confidence: 60/100 — the plan lists them under docs-ship-with-code, so they are planned, not scope creep.
- Present-tense wording of the hosted state in `services/api/AGENTS.md:5` (RT18) — Confidence: 55/100 — infra/main.bicep is the hosted configuration once deployed, so the sentence can be read either way.

## Documented Deviations (not findings)

- `tickJobProblems` also refuses the literal `database-url-jobs` in moment and media, and adds the case `tickSecretNames without the jobs URL`. Rationale: it covers a literal the token list would miss and gives the names rule a self-test (changes log §Additional or Deviating Changes).
- `topLevelBlock` ends a block at any top-level declaration keyword, not only `resource`/`var`. Rationale: a block followed by an output or module would otherwise run on.
- The `infra/AGENTS.md` verify comment and the script's closing hint name the tick job. Rationale: docs ship with the code (plan Step 2.4).
- Rework 2: the media-job planted cases use a `replaceLast` helper rather than a second synthetic template. Rationale: one helper keeps each case to one line (changes log, trace F-m3).

## Outstanding (not findings)

- The hosted tick runs its database steps after David's DEPLOY.md steps (changes log §Manual verification (pending human)).
- The what-if lists only the tick's new reference and env entry (changes log §Manual verification (pending human)).
- Landing: `main` has a `wp3-mobile-plan` W7 section before `## David's decisions` in `docs/DECISIONS.md`, and the rebase may conflict there. Keep both sections unchanged (changes log §Release Summary). On the client repository the merge is an A10 action that David accepts.

## Validation Re-run (if performed)

- Check #1, plan coverage: all 24 plan steps and both rework rows are `[x]` in the changes log's `## Plan step status`, each with a matching file. Pass.
- Check #2, research fidelity: the research commit 58b2d7a equals the worktree HEAD, so there is no citation drift. The round-2 edits stay inside the Selected Approach.
- Check #3, conventions: the new parsers fold CRLF (`infra/verify.mjs` tickJobProblems; `scripts/hosting-secrets.test.mjs` urlEntries and unguardedUrls). There is no network call and no secret value.
- Check #5, scope: round 2 touched only `scripts/hosting-secrets.test.mjs`, `infra/verify.mjs` and `docs/DECISIONS.md`, all inside the slice's ownership. There is nothing in `apps/` or `services/api/cotraining/`. The cost fields are unchanged.
- `node infra/verify.mjs`: pass (`tick job database wiring ok (0 problem(s))`, `all checks ok`).
- `node infra/verify.mjs --self-test`: pass (exit 0, no failing case; the new cases include `media job given the migrate refs`, `moment job given a role password` and `no tick job` 6/6).
- `node --test scripts/hosting-secrets.test.mjs`: pass (16/16, PowerShell parse included).
- `node scripts/check.mjs` (slice staged): pass, exit 0, `check: all 18 steps ok (--fast)`.
- Negative control, on a scratch copy of `infra/` outside the worktree, so the worktree was not edited: I removed the tick's `COTRAINING_DATABASE_URL` entry from `tickEnv` and asserted that the patch applied (79 characters removed). `node infra/verify.mjs` exited 1 with `WIRING missing secretRef for COTRAINING_DATABASE_URL` and `TICK-JOB tickEnv has no COTRAINING_DATABASE_URL secretRef kvDbUrlJobs`. It fails as required. I deleted the scratch copy, and `git status` shows only the staged slice.

## Follow-Up Work

### Deferred from scope (planned)

- A tick that runs once and exits rather than holding connections for a 240 s execution. Source: W7 wp0-hosted-jobs-db decision 5.

### Discovered during review (new)

- Update the `build_planning_tick` docstring that still cites W4 hosting decision 5. Reason: RT9, outside this slice's ownership. Severity: NOTE.
- Document `-Overwrite db-password-ct-jobs` after the first migrate, or make the script refuse it. Reason: RT7, pre-existing for the api too, now reaches the hosted tick. Severity: NOTE.
- Harden TICK-JOB: check the tickSecretRefs loop source, and end a block at a column-0 comment or decorator. Reason: RT16 and RT17. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
