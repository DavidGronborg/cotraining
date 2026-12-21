<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp0-ci-secretscan | agent: implement:wp0-ci-secretscan -->
# Changes: wp0-ci-secretscan (CI workflow and secret scan in the check chain)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp0-ci-secretscan-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended: af-implementer in wf-wave, nobody present)

Repository: external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp0-ci-secretscan`, branch `run/wp0-ci-secretscan` at 027ff3f. Commands from the worktree's `CLAUDE.md`. The rpi skills and `SKILLS.lock.json` were read in the platform checkout; the loaded `rpi-implement` header (1.0.4, fc18a1a671ed) equals the lock. `fabrik-data` was not run: no schema changes. The `Agent` tool is not available to this role, so all work ran in this agent's own context.

## Summary

Added a zero-dependency Node secret scanner (`scripts/secret-scan.mjs`) that scans the working-tree bytes of every tracked file and every staged blob. It prints only path, line, rule and a redacted shape, and fails on a finding or a stale allowlist entry. Its `node:test` suite plants synthetic fakes in temp git repositories: one tracked, one only in the index. Each fails the scan and passes once removed. `scripts/check.mjs` now starts with four steps: secret scan, scripts test (the scanner and ci.yml tests), `infra/verify.mjs --self-test` and `infra/verify.mjs`. Added `.github/workflows/ci.yml`, which runs `node scripts/check.mjs --full` on push and pull request. Its actions are pinned to commit SHAs resolved by `git ls-remote`. It installs Node 22, uv 0.13.3 and Bicep 0.43.8 and reads no secret. A structural Node test keeps those claims checked, because the workflow cannot run here (no remote). The decisions are recorded in `docs/DECISIONS.md` under W1b. CLAUDE.md, AGENTS.md and infra/AGENTS.md now name the new commands. Rework round 2 closed the review's seven findings: no allowlist entry can silence every rule in a file (the lockfile path entries are gone; a path entry must name its rules), checkout no longer persists the token, only pull-request runs cancel older runs, the structural test checks vars and permissions, the stale check is covered end to end, and check.mjs runs every scripts test.

## Changes

### Added

- `scripts/secret-scan.mjs` — the scanner: exported pure `rawFindings`, `scanText`, `allowedBy`, `redact`, `staleEntries`, the I/O `scanRepo`, and a CLI (`--root <dir>`); 9 rules, a reasoned allowlist (3 value entries after rework 2; a path entry must name its rules), binary and >2 MB skips, stale-entry check on this repository
- `scripts/secret-scan.test.mjs` — 12 tests after rework 2 (9 in round 1): one fake per rule flagged on its line, known-safe texts not flagged, the placeholder flagged without its entry, redaction, allowlist reasons, staleness, tracked and staged negative controls in temp repos, unknown flag exits 2; every fake is assembled at runtime from fragments
- `scripts/ci-workflow.test.mjs` — 7 structural tests of `ci.yml` after rework 2: triggers, the `--full` run line after the Bicep install, no `secrets.` or `vars.`, permissions exactly `contents: read`, checkout without persisted credentials, SHA-plus-tag pins, no tabs
- `.github/workflows/ci.yml` — the CI workflow
- `.rpi-tracking/changes/2026-12-21/wp0-ci-secretscan-changes.md` — this log

### Modified

- `scripts/check.mjs` — four new steps at the start of `FAST`; header comment lists them; the scripts-test step runs every `scripts/*.test.mjs` (rework 2)
- `docs/DECISIONS.md` — new section `## W1b decisions (slice wp0-ci-secretscan, 2026-12-21)`, items 1-9, before `## David's decisions`
- `CLAUDE.md` — `scripts/` structure row; `infra/` row; the `check.mjs` command line lists the new steps; three new command lines (secret scan, scripts tests, infra verify); a sentence on `ci.yml` and the Bicep CLI requirement
- `AGENTS.md` — the two `check.mjs` command lines
- `infra/AGENTS.md` — `check.mjs` now runs `verify.mjs --self-test` and `verify.mjs`

### Removed

- none

## Validation

### Phase 1: The scanner and its tests

- `node --test scripts/secret-scan.test.mjs` — pass (9/9). First run: 8/9, because the tracked control asserted `1 files` while the scanner counts the tracked file and its staged blob (2). The assertion now checks ` 0 findings`, which is the claim that matters.
- `node scripts/secret-scan.mjs` — first run: exit 1, 10 findings, all false positives, triaged in Step 3.2 below. Final: exit 0, `125 files, 0 findings`, no stale entry; five design PNGs over 2 MB named as skipped.

### Phase 2: CI workflow, check.mjs wiring, docs

- `node --test scripts/ci-workflow.test.mjs` — pass (5/5)
- `node scripts/check.mjs` — pass: `check: secret scan ok`, `check: scripts test ok`, `check: infra verify self-test ok`, `check: infra verify ok`, `check: all 14 steps ok (--fast)`
- `git grep -n "## W1b decisions" docs/DECISIONS.md` — one line (80)
- `git grep -n "secret-scan" CLAUDE.md AGENTS.md` — CLAUDE.md lines 26, 45, 46. AGENTS.md says "secret scan" in prose and refers to CLAUDE.md for the individual commands; `infra/AGENTS.md:35` names `verify.mjs`.

### Phase 3: Validation

- Step 3.1 `npm ci` — exit 0; `uv sync --project services/api` — exit 0
- Step 3.2 triage of the first scan (10 findings, every one a false positive; values never printed):
  - `infra/main.bicep` lines 208, 394, 446, 500 and 556: Bicep identifier references after a secret-named key (`administratorLoginPassword: pgAdminPassword`, `secrets: vaultSecretRefs`). Fixed in the rule: a bare value must contain a character outside letters, `_` and `.`.
  - `infra/main.bicep:56`: the public built-in role definition id of Key Vault Secrets User, assigned to `roleKeyVaultSecretsUser`. Added as a value allowlist entry with its reason.
  - four lines in the W1a infra plan and changes logs (`.rpi-tracking/`): they quote `infra/verify.mjs`'s synthetic self-test value `Planted-not-a-real-1`. Added as a value allowlist entry with its reason.
  - After triage: exit 0, 0 findings.
- Step 3.3 negative controls (the files are untracked, so they were restored from a scratchpad copy and confirmed byte-equal by `cmp`, not by `git checkout --`):
  - (a) `ci.yml` run line changed to `--fast` (1 line confirmed changed): `node --test scripts/ci-workflow.test.mjs` gave pass 4, fail 1. Restored, `cmp` equal.
  - (b) the `dev-only-not-a-secret` entry's match renamed (1 line confirmed changed): `node scripts/secret-scan.mjs` exited 1 with `infra/compose.yaml:63 generic-assignment POST…(40 chars)` and the renamed entry reported stale. Restored, `cmp` equal; the rescan gave 0 findings.
  - The planted-fake-secret control runs inside `scripts/secret-scan.test.mjs` in OS temp repositories (tracked: exit 1 naming `config/settings.txt:2 aws-access-key-id` without the value, then exit 0 after removal; staged only: exit 1 naming `notes.txt (staged):2 private-key`, then exit 0 after unstaging). No fake value entered the worktree, and the temp directories are removed in `after`.
- Step 3.4 `python -c "import sys,yaml; yaml.safe_load(...)" .github/workflows/ci.yml` — `ci.yml parses`; key check prints `['pull_request', 'push']`. **actionlint not available, not run** (not on PATH). `ci.yml` has not run: no remote (D6).
- Step 3.5 `node scripts/check.mjs` — exit 0, `all 14 steps ok (--fast)`; `node scripts/check.mjs --full` (Docker 29.10.1) — exit 0, `GET http://127.0.0.1:4710/health -> 200 {"status":"ok"}`, `all 15 steps ok (--full)`. The fast check was re-run green after the last edit (the rename below).
- Forbidden paths: `git status --porcelain -- apps/mobile infra/main.bicep infra/main.dev.bicepparam package.json package-lock.json services/api/uv.lock` prints nothing.
- Self-scan of every new or modified file with `scanText` (they are untracked or unstaged, so the CLI cannot see them yet): 0 findings for `scripts/secret-scan.mjs`, `scripts/secret-scan.test.mjs`, `scripts/ci-workflow.test.mjs`, `.github/workflows/ci.yml`, `scripts/check.mjs`, `docs/DECISIONS.md`, `CLAUDE.md`, `AGENTS.md`, `infra/AGENTS.md`, this slice's plan and research, and this log. The first self-scan flagged the scanner's own pattern constant (named like a secret key). It was renamed `NAME_PATTERN`.
- Extra, read-only: `gitleaks git --redact` (8.30.1, on the machine) over the 8 commits gave one finding, `generic-api-key` at `infra/main.bicep:56` in d600c35. That is the same public role id allowlisted above, a false positive. Recorded in DECISIONS item 4.

### Manual verification (pending human)

- ci.yml goes green on GitHub on the first push — How to verify: David adds a remote and pushes; the `ci` run's `check` job passes — Status: **pending human verification**
- ci.yml turns red on one failing test — How to verify: on a branch with a remote, break one pytest and push; the run fails — Status: **pending human verification**
- History holds no secret — How to verify: David runs `gitleaks git --redact` on `C:/dev/cotraining` before the first push (one run on 2026-12-21 found only the known role-id false positive) — Status: **pending human verification**
- Action SHAs are the releases they claim — How to verify: compare `3d3c42e5…` (checkout v7.0.1), `8fccf151…` (setup-node v7.2.0) and `36300bab…` (setup-uv v10.4.2) with the tags on github.com — Status: **pending human verification**

## Rework 2

Work list: the open findings of `.rpi-tracking/reviews/2026-12-21/wp0-ci-secretscan-review.md` (F-M1 and F-m1 to F-m6; run wf-wave-wp0-ci-secretscan, round 2, unattended). Every path changed below is one this slice wrote in round 1; no other dirty path was touched.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 | `scripts/secret-scan.mjs`, `scripts/secret-scan.test.mjs`, `docs/DECISIONS.md` | The two lockfile `path` entries are removed (both lockfiles still scan clean: `125 files, 0 findings`, no stale entry). `allowedBy` now lets a `path` entry cover only the rule ids in its `rules` list, and nothing without one; an optional `rules` list narrows a `value` entry too. A `path` entry is stale when it names no tracked file or suppressed nothing. New tests: a credential URL is flagged as `url-credentials` in `package-lock.json`, `services/api/uv.lock` and `other.json`; a scoped path entry covers only its rule, a bare one covers nothing; every `path` entry must carry a non-empty `rules` list of known rule ids. DECISIONS W1b item 3 updated. Mutation check: re-adding a `package-lock.json` entry scoped to `url-credentials` fails the new lockfile test. |
| F-m1 | `.github/workflows/ci.yml`, `scripts/ci-workflow.test.mjs`, `docs/DECISIONS.md` | `actions/checkout` runs `with: persist-credentials: false`; the structural test asserts it. |
| F-m2 | `scripts/ci-workflow.test.mjs` | The test now also fails on `vars.`, asserts that the top-level `permissions:` block is exactly `contents: read`, and that it is the only `permissions:` key (no job widens it). Header comment updated. |
| F-m3 | `scripts/secret-scan.mjs`, `scripts/secret-scan.test.mjs`, `docs/DECISIONS.md` | The "is this the scanner's own repository" check compares real paths (`realpathSync.native`, falling back to `resolve`) instead of string equality. New end-to-end test: a copy of the scanner inside a temp repo treats that repo as its own; with every value entry used it exits 0, and with one entry's line removed it exits 1 with `stale allowlist entry value` and 0 findings. Mutation check: forcing the stale check off fails that test. |
| F-m4 | `.github/workflows/ci.yml`, `docs/DECISIONS.md` | `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`: only a pull request's newer push cancels its older run; a `main` run always finishes. |
| F-m5 | `docs/DECISIONS.md`, `.github/workflows/ci.yml` | W1b item 4 says that in CI the staged half sees an empty index by design; a comment on the Check step says the same. |
| F-m6 | `scripts/check.mjs`, `CLAUDE.md`, `docs/DECISIONS.md` | The scripts-test step runs every `scripts/*.test.mjs`, listed with `readdirSync` when the check starts and sorted. CLAUDE.md's scripts-tests command line notes it. |

Hardening from the review's NOTE RT11, taken because the F-m3 test adds a third temp-repo control: the temp repositories set `commit.gpgsign false` and a `core.hooksPath` inside the temp directory, so a global signing or hooks setting cannot fail the controls.

Rework validation:

- `node --test scripts/secret-scan.test.mjs` — pass 12/12
- `node --test scripts/ci-workflow.test.mjs` — pass 7/7
- Mutations (scratchpad copy of `secret-scan.mjs`, restored and confirmed byte-equal with `cmp`; the file is untracked): stale check forced off gives fail 1 (the end-to-end stale test); a `package-lock.json` path entry scoped to `url-credentials` gives fail 2 (the lockfile test, and the end-to-end test because the new entry is stale). Restored: fail 0.
- `node scripts/secret-scan.mjs` — exit 0, `125 files, 0 findings`, no stale entry, the same five PNGs over 2 MB named
- PyYAML parse of `ci.yml` — parses; `on` keys `push`, `pull_request`; `concurrency.cancel-in-progress` is the expression; the checkout step carries `persist-credentials: False`. actionlint is still not on PATH and was not run.
- `node scripts/check.mjs` — exit 0, `all 14 steps ok (--fast)`, scripts test 19/19
- `node scripts/check.mjs --full` — exit 0, `GET http://127.0.0.1:4710/health -> 200 {"status":"ok"}`, `all 15 steps ok (--full)`

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `scripts/secret-scan.mjs` rules; generic rule widened to bare values (see Deviations) |
| Step 1.2 | `[x]` | allowlist: plan's 3 entries + 2 forced by Step 3.2, each with a reason |
| Step 1.3 | `[x]` | CLI; stale check limited to this repository's root (see Deviations) |
| Step 1.4 | `[x]` | `scripts/secret-scan.test.mjs`, 9 tests |
| Step 2.1 | `[x]` | `.github/workflows/ci.yml`, SHA-pinned (OD-1) |
| Step 2.2 | `[x]` | `scripts/ci-workflow.test.mjs`, pins all-SHA |
| Step 2.3 | `[x]` | `scripts/check.mjs` four steps |
| Step 2.4 | `[x]` | `docs/DECISIONS.md` W1b items 1-9 |
| Step 2.5 | `[x]` | `CLAUDE.md`, `AGENTS.md`, `infra/AGENTS.md` |
| Step 3.1 | `[x]` | npm ci, uv sync |
| Step 3.2 | `[x]` | 10 false positives triaged: 1 rule fix, 2 allowlist entries |
| Step 3.3 | `[x]` | controls (a) and (b) failed as expected; restored by copy + `cmp` |
| Step 3.4 | `[x]` | PyYAML parse ok; actionlint not available |
| Step 3.5 | `[x]` | fast 14/14, full 15/15 |
| Step 3.6 | `[x]` | test count assertion; scanner constant renamed |
| Step 3.7 | `[x]` | nothing beyond minor; no real secret found |
| Rework 2 (added) | `[x]` | F-M1, F-m1 to F-m6; see `## Rework 2` |

## Additional or Deviating Changes

- `generic-assignment` also matches bare (unquoted) values, not only quoted ones.
  - Reason: the placeholder appears bare (`POSTGRES_PASSWORD: dev-only-not-a-secret`), so a quoted-only rule would never match it. Its allowlist entry would then be permanently stale and fail the scan, and the plan's control (b), "exit 1 naming `infra/compose.yaml`", could not hold. A bare value counts only when it ends its line and holds a character outside letters, `_` and `.`, which leaves identifier references alone.
  - Trace: Steps 1.1, 1.2, 3.3 (b)
- Two allowlist entries beyond the plan's three: the value `Planted-not-a-real-1` and the Key Vault Secrets User role definition id.
  - Reason: Step 3.2 triage. The plan allows entries the tracked-tree run forces, each with a reason and listed in DECISIONS.
  - Trace: Step 1.2 / 3.2
- Stale-entry semantics: a `path` entry is stale when no tracked file has that path, and a `value` entry when it suppressed nothing. The check runs only when the scan's root is this repository. (Rework 2: a `path` entry is now also stale when it suppressed nothing, and the root comparison uses real paths.)
  - Reason: neither lockfile produces a finding today, so "matched nothing" would fail them at once. In a test's temp repository every entry is stale by construction, which would make the negative controls' "passes once removed" impossible.
  - Trace: Step 1.3
- The tracked-tree control asserts ` 0 findings` rather than `1 files, 0 findings`.
  - Reason: in the temp repository the file is both tracked and staged (no commit), so the scanner counts 2 files.
  - Trace: Step 1.4
- Step 3.3 restored files by scratchpad copy and `cmp`, not `git checkout --`.
  - Reason: `ci.yml` and `secret-scan.mjs` are untracked, so `git checkout --` cannot restore them.
  - Trace: Step 3.3
- `CLAUDE.md` `infra/` structure row: "Bicep and workflows from W1" became "Bicep and `verify.mjs` (W1a)", and a third command line was added for `node infra/verify.mjs`.
  - Reason: the docs ship with the code, and `check.mjs` now depends on `verify.mjs` and a Bicep CLI.
  - Trace: Step 2.5
- Extra read-only `gitleaks git --redact` run over history.
  - Reason: gitleaks 8.30.1 is installed on the machine, and the run gives the manual history criterion a first data point at no cost. Its JSON report went to the OS temp directory and was deleted.
  - Trace: OD-2

## Blockers

None.

## Release Summary

10 paths in the worktree (unchanged by rework 2, which edited only files of this slice): 5 added (`scripts/secret-scan.mjs`, `scripts/secret-scan.test.mjs`, `scripts/ci-workflow.test.mjs`, `.github/workflows/ci.yml`, this log) and 5 modified (`scripts/check.mjs`, `docs/DECISIONS.md`, `CLAUDE.md`, `AGENTS.md`, `infra/AGENTS.md`). The slice's plan and research were already present. No dependency, lockfile, `apps/mobile` or `infra/*.bicep` file changed. Nothing was pushed or deployed and no cloud call was made: the only network access was unauthenticated read-only `git ls-remote` on three public action repositories, to resolve the pins. The fast check now needs a Bicep CLI on the machine (`az bicep install`), because it runs `infra/verify.mjs`. `ci.yml` runs once David adds a remote and pushes. That push, the history scan before it and the SHA comparison are his (manual criteria above). Landing on a client repository is an A10 action that David accepts.
