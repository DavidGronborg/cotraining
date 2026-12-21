<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-ci-secretscan | agent: plan:wp0-ci-secretscan -->
# Implementation Plan: wp0-ci-secretscan (CI workflow and secret scan in the check chain)

**Research:** `.rpi-tracking/research/2026-12-21/wp0-ci-secretscan-research.md`
**Date:** 2026-12-21
**Task kind:** new - no CI workflow and no repository-wide secret scan exist (research §Start Gates, STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - secret-shaped values committed unnoticed go down because an own scanner runs in every local check and on every push, failing the chain before a commit or merge lands

Repository: `C:/dev/cotraining` worktree `C:/dev/af-wt/wp0-ci-secretscan`, branch `run/wp0-ci-secretscan`, commit 027ff3f. Commands come from the worktree's `CLAUDE.md` (it has one). Start gates (research §Start Gates): already-shipped NO, task kind new, premise N/A; none blocks.

Unattended run: the plan was written by the af-planner role agent with nobody present; every choice research left open is decided below under Open Decisions with its recommendation, and the assumptions are logged there.

## Overview

Add one zero-dependency Node secret scanner (`scripts/secret-scan.mjs`) with a planted-fake-secret test, wire it and `node infra/verify.mjs` into `scripts/check.mjs`, and add `.github/workflows/ci.yml` that runs `node scripts/check.mjs --full` on push and pull request.

## Objectives

### User Requirements

- "Build .github/workflows/ci.yml that runs `node scripts/check.mjs --full` on push and pull request (set up Node and Python/uv as CLAUDE.md requires; the compose smoke needs Docker, which ubuntu runners have)" — Source: task (STAGE-INPUT `task`)
- "put a secret scan into the chain: a step in scripts/check.mjs that scans the tracked tree (and the staged diff) for secrets, with a test that plants a fake secret-shaped value in a temporary fixture and shows the scan fails, then passes once removed" — Source: task
- "Prefer a scanner that needs no new npm dependency ... if you choose a tool, pin its version and record the choice in docs/DECISIONS.md under a W1b heading" — Source: task
- "Call `node infra/verify.mjs` from check.mjs too (its secret-literal scan, W1a infra decision 7)" — Source: task; docs/DECISIONS.md W1a infra decision 7
- "Pin third-party GitHub Actions as the W1a infra decision 8 suggests where you can" — Source: task; docs/DECISIONS.md W1a infra decision 8
- "The scan must not flag the documented dev-only compose placeholder `dev-only-not-a-secret` or the known-safe test fixtures; any allowlist entry carries a reason." — Source: task
- Bounds (D6): no git remote, ci.yml validated locally by a parse (and actionlint if available) and said so; no secrets in any file, no deployment, no cloud call; do not edit `apps/mobile` or `infra/*.bicep`; synthetic names only — Source: task
- AC-0.2 "CI runs lint, types and tests on each push and turns red on one failing test; the same commands run locally (E0-2)" and AC-X9 "a secret scan runs in CI and is green" — Source: delivery/cotraining/SPEC.md:112, :120

### Derived Objectives

- One scanner for local and CI, so the rule set cannot disagree between them — Derived from: research §Selected Approach, §Alternative A (AC-0.2 "the same commands run locally")
- The scanner never prints a matched value, only path, line, rule id and a redacted shape — Derived from: AC-X9 "no secret in CI logs"; research §Implementation impact
- The repository holds no secret-shaped literal, including the scanner's own test: fakes are assembled at runtime from fragments — Derived from: research §Implementation impact; CLAUDE.md "No secrets"
- Allowlist entries carry a reason and a stale entry fails a test — Derived from: task; docs/DECISIONS.md W0 decision 4 (the `scan_allowlist.py` precedent); `Repeat threshold: 3`
- CI installs the Bicep CLI before `check.mjs`, because `infra/verify.mjs` fails without one — Derived from: research §Evidence `infra/verify.mjs:236-248`
- A structural test of `ci.yml` keeps the "runs check.mjs --full on push and pull request" claim checked in the chain, since ci.yml cannot run here — Derived from: task bounds (no remote); research §Open Decisions (actionlint absent, no YAML parser in Node)

## Root Cause and Fix

N/A - new work, not a bug: no CI workflow and no repository-wide secret scan exist yet (research §Start Gates).

## Context

### Files this plan touches

- `scripts/secret-scan.mjs` — add: the scanner (exported pure functions and a CLI)
- `scripts/secret-scan.test.mjs` — add: `node:test` tests, including the planted-fake-secret negative control in a temp git repo
- `scripts/ci-workflow.test.mjs` — add: structural test of `.github/workflows/ci.yml`
- `.github/workflows/ci.yml` — add: the CI workflow
- `scripts/check.mjs` — modify: four new steps, header comment
- `docs/DECISIONS.md` — modify: new `## W1b decisions (slice \`wp0-ci-secretscan\`, 2026-12-21)` heading before `## David's decisions`
- `CLAUDE.md` — modify: the two `check.mjs` command lines (:38-39), the `scripts/` structure row (:26), new command lines for the scanner
- `AGENTS.md` — modify: the two `check.mjs` lines (:40-41)
- `infra/AGENTS.md` — modify: note under Commands that `scripts/check.mjs` now runs `verify.mjs` and `--self-test`
- `infra/verify.mjs` — read-only reference (CLI contract, `--self-test`, `resolveBicep`)
- `infra/compose.yaml` — read-only reference (the `dev-only-not-a-secret` placeholder)
- `.github/workflows/deploy.yml` — read-only reference (style, `az bicep install`)
- `services/api/tests/test_scan.py`, `services/api/tools/scan_allowlist.py` — read-only reference (allowlist-with-reason and stale-entry pattern)
- `package-lock.json`, `services/api/uv.lock` — read-only; skipped by the scanner, not changed

Not touched: `apps/mobile/**`, `infra/*.bicep`, `infra/main.dev.bicepparam`, `package.json`, any lockfile.

### Standards to follow

- `CLAUDE.md` (worktree) — commands, "No secrets", synthetic data, LF line endings (fold `\r\n` before comparing text), `Repeat threshold: 3`
- `AGENTS.md` (root) and `infra/AGENTS.md` — read before editing; infra file's allowlist rule ("an entry needs a justification in docs/DECISIONS.md")
- `scripts/check.mjs:1-13` conventions — zero dependencies, root resolved from the file, constant argument lists, no shell, `node <script>` via `process.execPath`
- `infra/verify.mjs:147-198` — exported pure functions plus CLI guard; negative controls on in-memory or temp inputs, never the real tree
- `docs/DECISIONS.md` — numbered decisions under a dated slice heading, one-line intro "Taken unattended on the plan's recommendation; David may override any of them."

### External dependencies

- Node built-ins only (`node:test`, `node:assert`, `node:child_process`, `node:fs`, `node:os`, `node:path`) — Node 22.13+ (root `engines`); build machine 24.11.1
- `git` on PATH (already required by the repository)
- Bicep CLI 0.43.8 (W1a infra decision 11) — local: `~/.azure/bin/bicep.exe` (present); CI: `az bicep install --version v0.43.8`
- GitHub Actions: `actions/checkout`, `actions/setup-node`, `astral-sh/setup-uv` — versions per Open Decision OD-1
- Local YAML parse: the machine's Python with PyYAML 6.0.3 (`python -c "import yaml"` works here); not added to any lockfile, used only for the one-off validation
- actionlint: not on PATH; not installed by this slice (Open Decision OD-3)

## Adjacent Code

- `services/api/tools/scan.py` (step `scan` in check.mjs) — AST clock/random guard and literal scan of the domain package; a different job, does not change (research §Alternative C)
- `infra/verify.mjs:31-47, :69-85` — secret-literal rules for `main.dev.bicepparam` only; does not change, now called from check.mjs; the new scanner's rules do not duplicate its GUID rule
- `packages/contracts/scripts/check-stale.mjs` (step `contracts`) — the existing `spawnStep(process.execPath, [script], ROOT)` shape the new steps mirror; does not change
- `.github/workflows/deploy.yml` — the existing workflow; does not change (pinning it to SHAs is left to David, Out of Scope), but it is tracked and so is scanned (its `${{ secrets.PG_ADMIN_PASSWORD }}` reference is not a literal and the generic rule excludes `${`-values)
- `services/api/tests/test_layout.py:12-26` — lists required paths including `scripts/check.mjs`; does not change (adding `ci.yml` there is not required by any AC)

## Simplest Version Considered

The smallest change: a `ci.yml` running `check.mjs --full`, and a check.mjs step that greps `git ls-files` for a few token prefixes. This plan adds: (1) the staged-diff scan the task names; (2) a reasoned allowlist with a stale-entry check, because the documented placeholder must pass and W0 decision 4 set that pattern; (3) redacted output, because AC-X9 covers CI logs; (4) `infra/verify.mjs --self-test` beside `verify.mjs`, so the infra scan's negative controls run in the chain at near-zero cost; (5) a structural `ci.yml` test, because the workflow cannot run here and its claims would otherwise be unchecked. Each traces to a requirement above; nothing else is added.

## Implementation Checklist

### [ ] Phase 1: The scanner and its tests

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `scripts/secret-scan.mjs` with exported pure `scanText(relPath, text)` returning `[{ path, line, rule }]`, after folding `\r\n` to `\n`, using exactly these rules (ids in backticks; implement each as one regular expression):
  - `aws-access-key-id`: `\b(AKIA|ASIA)[A-Z0-9]{16}\b`
  - `private-key`: `-----BEGIN (RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY( BLOCK)?-----`
  - `github-token`: `\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b` or `\bgithub_pat_[A-Za-z0-9_]{60,}`
  - `slack-token`: `\bxox[abprs]-[A-Za-z0-9-]{10,}`
  - `api-secret-key`: `\bsk-(ant-)?[A-Za-z0-9_-]{20,}`
  - `azure-account-key`: `AccountKey=[A-Za-z0-9+/=]{40,}`
  - `jwt`: `\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}`
  - `url-credentials`: `[a-z][a-z0-9+.-]*://[^\s:/@'"]+:[^\s@/'"]{3,}@`
  - `generic-assignment` (case-insensitive): a key containing `password|passwd|pwd|secret|token|api[_-]?key|client[_-]?secret`, then `\s*[:=]\s*`, then a quoted value of 8+ characters with no whitespace that does not start with `$` (so `${{ secrets.X }}` and `${VAR}` references pass)
  - Why: research §Selected Approach (own zero-dependency scanner); user requirement "scans ... for secrets"
  - Success: the module imports with no dependency outside `node:`; `scanText` is pure (no I/O)
  - Validation: `node --test scripts/secret-scan.test.mjs` (Step 1.4)
- [ ] Step 1.2: In the same file, add `ALLOWLIST` — an array of `{ kind: 'value' | 'path', match, reason }` — with exactly these initial entries, and drop a finding when an entry matches it (a `value` entry matches when the matched text contains `match`; a `path` entry when the relative path equals `match`):
  - `{ kind: 'value', match: 'dev-only-not-a-secret', reason: 'Local compose Postgres placeholder, not a secret (docs/DECISIONS.md W0 decision 8, CLAUDE.md "No secrets")' }`
  - `{ kind: 'path', match: 'package-lock.json', reason: 'npm integrity hashes (sha512 base64), not credentials' }`
  - `{ kind: 'path', match: 'services/api/uv.lock', reason: 'uv package hashes, not credentials' }`
  - Files containing a NUL byte in their first 8000 bytes are skipped as binary (a rule, not an allowlist entry); files over 2 MB are skipped and named in the output.
  - Any further entry the tracked-tree run in Step 3.2 forces is added only with a `reason` and listed in DECISIONS (Step 2.3); a fix to an over-broad rule is preferred to an entry.
  - Why: user requirement "must not flag ... `dev-only-not-a-secret` or the known-safe test fixtures; any allowlist entry carries a reason"; research §Evidence (lockfiles false-positive; placeholder appears in several files, so allowlist by value)
  - Success: every entry has a non-empty `reason`
  - Validation: `node --test scripts/secret-scan.test.mjs`
- [ ] Step 1.3: In the same file, add the CLI (run only when the file is the entry point, mirroring `infra/verify.mjs`'s guard): flag `--root <dir>` (default: repository root resolved from the file); spawn `git` directly with constant argument lists, no shell: `git -C <root> ls-files -z` (scan the working-tree bytes of each tracked file that exists) and `git -C <root> diff --cached --name-only -z --diff-filter=ACMR` (scan each staged blob via `git -C <root> show :<path>`, reported as `<path> (staged)`). Also report allowlist entries that matched nothing in the tracked tree as `secret-scan: stale allowlist entry <kind> <match>` and fail. Output per finding: `secret-scan: <path>:<line> <rule> <redacted>` where `<redacted>` is the first 4 characters of the match followed by `…(<length> chars)`; never the full value. Exit 0 with `secret-scan: <n> files, 0 findings`; exit 1 on any finding or stale entry; exit 2 on a git error or unknown flag.
  - Why: user requirement "scans the tracked tree (and the staged diff)"; derived objective (no value in logs, stale-entry check)
  - Success: `node scripts/secret-scan.mjs` on the worktree exits 0 (after Step 3.2's triage) and prints the file count
  - Validation: `node scripts/secret-scan.mjs; echo $?`
- [ ] Step 1.4: Add `scripts/secret-scan.test.mjs` (`node:test`), every fake value built at runtime from fragments (for example `'AK' + 'IA' + 'SYNTHETIC'.padEnd(16, '0')` and `'-----BEGIN ' + 'PRIVATE KEY-----'`) so the file itself holds no secret-shaped literal. Tests:
  1. `scanText` flags one sample per rule id and returns the right rule and line;
  2. `scanText` does not flag `POSTGRES_PASSWORD: dev-only-not-a-secret`, `password: "${{ secrets.PG_ADMIN_PASSWORD }}"`, or a sha512 integrity string in `package-lock.json`;
  3. every `ALLOWLIST` entry has a non-empty `reason`;
  4. negative control, tracked tree: in `mkdtemp(os.tmpdir())`, `git init`, set a synthetic local identity (`user-synthetic-a`, `user-synthetic-a@example.invalid`), write `config/settings.txt` holding a planted AWS-shaped fake, `git add`; spawn the CLI with `--root <tmp>` and assert exit 1 and that stdout names `config/settings.txt` and `aws-access-key-id` and does not contain the full fake value; then remove the value from the file, `git add`, run again and assert exit 0;
  5. negative control, staged diff: in a fresh temp repo, commit a clean file, then stage a version containing a planted private-key header, then restore the clean bytes in the working tree (so only the index holds it); assert exit 1 with `(staged)` in the output; unstage (`git reset -q`) and assert exit 0;
  6. the temp directory is removed in `after`/`finally` (`rm(..., { recursive: true, force: true })`).
  - Why: user requirement "a test that plants a fake secret-shaped value in a temporary fixture and shows the scan fails, then passes once removed"; research §Conventions (negative controls in temp dirs, `test_scan.py:1-30`)
  - Success: all tests pass; no file outside the OS temp dir is created
  - Validation: `node --test scripts/secret-scan.test.mjs`

### [ ] Phase 2: CI workflow, check.mjs wiring, docs

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `.github/workflows/ci.yml`, header comment in deploy.yml's style (what it runs, that it holds no secret and calls no cloud, that the repository has no remote so it has not yet run, and the pinning state). Content:
  - `name: ci`; `on: push` (all branches) and `pull_request`; `permissions: contents: read`; `concurrency: { group: ci-${{ github.ref }}, cancel-in-progress: true }`
  - one job `check`, `runs-on: ubuntu-latest`, `timeout-minutes: 30`, steps in order: checkout; setup-node with `node-version: '22'` and `cache: npm`; setup-uv with the `version` input pinned to the `uv --version` the build machine reports; `npm ci`; `uv sync --project services/api --frozen`; `az bicep install --version v0.43.8`; `node scripts/check.mjs --full`
  - no `secrets.` reference and no `env` carrying a credential
  - action references per OD-1
  - Why: user requirement "ci.yml that runs `node scripts/check.mjs --full` on push and pull request"; research §Evidence (`resolveBicep` needs Bicep; deploy.yml installs it); CLAUDE.md:33-36 (toolchain, install commands)
  - Success: file exists; `python -c "import sys,yaml; d=yaml.safe_load(open(sys.argv[1])); print(sorted(d[True] if True in d else d['on']))" .github/workflows/ci.yml` prints `['pull_request', 'push']` (PyYAML reads the bare key `on` as `True`)
  - Validation: the command in Success (manual local parse, Step 3.4)
- [ ] Step 2.2: Add `scripts/ci-workflow.test.mjs` (`node:test`, text-level, `\r\n` folded): asserts `ci.yml` exists; has a top-level `on:` block naming `push` and `pull_request`; contains a `run:` line equal to `node scripts/check.mjs --full`; installs Bicep before that line; contains no `secrets.`; every `uses:` line is either `@<40-hex>` with a trailing `# vX.Y.Z` comment or `@v<major>` — matching whichever OD-1 outcome Step 2.1 took (the test pins the outcome: all SHA or all tag); no line contains a tab character (YAML forbids tabs for indentation).
  - Why: derived objective (ci.yml cannot run here; keep its claims checked); AC-0.2
  - Success: test passes; it fails when the `run:` line is changed to `--fast` (Step 3.3)
  - Validation: `node --test scripts/ci-workflow.test.mjs`
- [ ] Step 2.3: Modify `scripts/check.mjs`: insert at the start of `FAST`, before `['uv sync', ...]`, four steps with the existing `spawnStep(process.execPath, [...], ROOT)` shape:
  - `['secret scan', spawnStep(process.execPath, [join(ROOT, 'scripts', 'secret-scan.mjs')], ROOT)]`
  - `['scripts test', spawnStep(process.execPath, ['--test', join(ROOT, 'scripts', 'secret-scan.test.mjs'), join(ROOT, 'scripts', 'ci-workflow.test.mjs')], ROOT)]`
  - `['infra verify self-test', spawnStep(process.execPath, [join(ROOT, 'infra', 'verify.mjs'), '--self-test'], ROOT)]`
  - `['infra verify', spawnStep(process.execPath, [join(ROOT, 'infra', 'verify.mjs')], ROOT)]`
  Update the header comment's `--fast` description to list them ("secret scan, scripts test, infra verify self-test, infra verify, lint, ..."). Keep everything else unchanged.
  - Why: user requirements "a step in scripts/check.mjs", "Call `node infra/verify.mjs` from check.mjs"; research §Evidence `check.mjs:52-63`; secret scan first so a leak fails fast before the slow steps
  - Success: `node scripts/check.mjs` prints `check: secret scan ok`, `check: scripts test ok`, `check: infra verify self-test ok`, `check: infra verify ok` and `check: all 14 steps ok (--fast)`
  - Validation: `node scripts/check.mjs`
- [ ] Step 2.4: Modify `docs/DECISIONS.md`: add `## W1b decisions (slice \`wp0-ci-secretscan\`, 2026-12-21)` after the W1a infra section and before `## David's decisions`, with the unattended intro line and numbered decisions: (1) own zero-dependency scanner `scripts/secret-scan.mjs`, no tool pinned, gitleaks not used in the chain and why (one rule set local and CI, AC-0.2); (2) the rule ids; (3) the allowlist entries and each reason, the binary and size skips, the stale-entry rule; (4) scope is tracked tree plus staged diff, history not scanned by the chain: David runs a one-off history scan before the first push (gitleaks 8.30.1 is installed on the build machine: `gitleaks git`) (OD-2); (5) the action pinning outcome (OD-1), replacing W1a infra decision 8 for `ci.yml` only; (6) `check.mjs` now runs `infra/verify.mjs` and `--self-test` (closes the "not wired" note of W1a infra decision 7); (7) CI installs Bicep 0.43.8 by `az bicep install --version v0.43.8` and uv at the pinned version; (8) ci.yml validated by a local PyYAML parse and a structural Node test; actionlint not run (OD-3); ci.yml has not run (no remote); (9) `npm audit`/`pip-audit` (THREAT-MODEL T14) not in this slice.
  - Why: user requirement "record the choice in docs/DECISIONS.md under a W1b heading"; CLAUDE.md Rule docs ship with code
  - Success: the heading exists once; `git grep -n "## W1b decisions" docs/DECISIONS.md` prints one line
  - Validation: `git -C C:/dev/af-wt/wp0-ci-secretscan grep -n "## W1b decisions" docs/DECISIONS.md`
- [ ] Step 2.5: Modify `CLAUDE.md`: the `scripts/check.mjs` structure row (:26) becomes `scripts/` — "`check.mjs`, the one verification entry point; `secret-scan.mjs`, the secret scan; their tests"; the two command lines (:38-39) list the new steps; add `node scripts/secret-scan.mjs` (secret scan: tracked tree + staged diff, AC-X9) and `node --test scripts/secret-scan.test.mjs scripts/ci-workflow.test.mjs` to the command block; add one sentence after the block that `.github/workflows/ci.yml` runs `node scripts/check.mjs --full` on push and pull request once a remote exists. Modify `AGENTS.md` (:40-41) the same way for its two lines. Modify `infra/AGENTS.md`: after "`node scripts/check.mjs --full` runs the same smoke test." add that `node scripts/check.mjs` also runs `verify.mjs --self-test` and `verify.mjs`, so a missing Bicep CLI fails the check.
  - Why: CLAUDE.md "Docs ... ship with the code" (platform rule 7, repo AGENTS convention); research §Implementation impact
  - Success: `git grep -n "secret-scan" CLAUDE.md AGENTS.md` and `git grep -n "verify.mjs" infra/AGENTS.md` show the new lines
  - Validation: `git -C C:/dev/af-wt/wp0-ci-secretscan grep -n "secret-scan" CLAUDE.md AGENTS.md`

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Install per CLAUDE.md in the fresh worktree: `npm ci` (root) and `uv sync --project services/api`.
  - Why: task "The worktree is fresh: install what CLAUDE.md says"
  - Success: both exit 0
  - Validation: the two commands
- [ ] Step 3.2: Run `node scripts/secret-scan.mjs` on the worktree. For each finding: fix the rule if it is over-broad (preferred), or add an `ALLOWLIST` entry with a reason and list it in DECISIONS (Step 2.4 item 3). Never edit `apps/mobile` or `infra/*.bicep` to silence a finding; a real secret found there stops the slice (report it, do not print it).
  - Why: research §Evidence (tracked tree has no secret-shaped match today; confirm)
  - Success: exit 0, `0 findings`, no stale entry
  - Validation: `node scripts/secret-scan.mjs`
- [ ] Step 3.3: Negative controls beyond the test suite, each restored with `git -C C:/dev/af-wt/wp0-ci-secretscan checkout -- <file>` and confirmed by `git diff --stat` empty for that file: (a) change the `ci.yml` run line to `--fast`, run `node --test scripts/ci-workflow.test.mjs`, expect a failure, restore; (b) remove the `dev-only-not-a-secret` allowlist entry, run `node scripts/secret-scan.mjs`, expect exit 1 naming `infra/compose.yaml`, restore. Record outputs in the changes log. (The planted-fake-secret control runs inside Step 1.4's test in a temp repo, so no fake ever enters the worktree.)
  - Why: task Verification "the planted-fake-secret negative control fails the scan and is then removed"; memory rule "verify the verification step" applies to the platform, mirrored here
  - Success: each control fails as expected and the file is restored
  - Validation: the commands named
- [ ] Step 3.4: Parse ci.yml locally: `python -c "import sys,yaml; yaml.safe_load(open(sys.argv[1], encoding='utf-8')); print('ci.yml parses')" .github/workflows/ci.yml`, plus the Step 2.1 key check. Run `actionlint` only if it is on PATH (it is not today); otherwise write "actionlint not available, not run" in the changes log.
  - Why: task bounds "validate its YAML locally (parse it, and run actionlint if available) and say so"
  - Success: prints `ci.yml parses` and `['pull_request', 'push']`
  - Validation: the commands named
- [ ] Step 3.5: Run `node scripts/check.mjs` and `node scripts/check.mjs --full` (Docker Desktop must be running for the compose smoke).
  - Why: task Verification
  - Success: both exit 0; the output lists `secret scan ok`, `scripts test ok`, `infra verify self-test ok`, `infra verify ok`; `--full` ends `check: all 15 steps ok (--full)`
  - Validation: `node scripts/check.mjs; node scripts/check.mjs --full`
- [ ] Step 3.6: Fix minor issues inline (a lint or format nit in the new scripts, an off-by-one step count in docs).
- [ ] Step 3.7: Anything beyond minor (a real secret found, `verify.mjs` failing for reasons outside this slice, the compose smoke failing on main too): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The fast chain is green with the new steps — Command: `node scripts/check.mjs` — Traces to: task Verification; AC-0.2
- The full chain is green with the new steps — Command: `node scripts/check.mjs --full` — Traces to: task Verification
- The scanner is green on the tracked tree and staged diff — Command: `node scripts/secret-scan.mjs` — Traces to: AC-X9; user requirement "scans the tracked tree (and the staged diff)"
- The planted fake fails the scan and passes once removed, tracked and staged — Command: `node --test scripts/secret-scan.test.mjs` — Traces to: user requirement "plants a fake secret-shaped value"
- ci.yml's structure holds — Command: `node --test scripts/ci-workflow.test.mjs` — Traces to: user requirement ci.yml on push and pull request
- ci.yml parses as YAML — Command: `python -c "import sys,yaml; yaml.safe_load(open(sys.argv[1], encoding='utf-8')); print('ci.yml parses')" .github/workflows/ci.yml` — Traces to: task bounds
- No forbidden path changed — Command: `git -C C:/dev/af-wt/wp0-ci-secretscan status --porcelain -- apps/mobile infra/main.bicep infra/main.dev.bicepparam package.json package-lock.json services/api/uv.lock` prints nothing — Traces to: task bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- ci.yml goes green on GitHub on the first push — How to verify: David adds a remote and pushes; the `ci` run's `check` job passes — Traces to: AC-0.2, AC-X9 (cannot run here: no remote, D6)
- ci.yml turns red on one failing test — How to verify: on a branch with a remote, break one pytest and push; the run fails — Traces to: AC-0.2
- History holds no secret — How to verify: David runs `gitleaks git` once on `C:/dev/cotraining` before the first push — Traces to: AC-X9 "its history" (OD-2)
- Action SHAs, if pinned, are the release they claim — How to verify: compare each SHA with the tag on github.com — Traces to: W1a infra decision 8 (OD-1)

## Testing

No behaviour to characterise: both scripts and the workflow are new; the existing ten check steps keep their order and arguments, and Step 3.5 shows they still pass. Suites: `node --test` on `scripts/secret-scan.test.mjs` (per-rule positives, allowlist negatives, reasons present, tracked and staged negative controls in temp git repos) and `scripts/ci-workflow.test.mjs` (structure); both run inside `check.mjs` as `scripts test`. Negative controls: the planted fake in a temp repo (inside the test), the ci.yml `--fast` mutation and the removed placeholder allowlist entry (Step 3.3), each restored by `git checkout --`. `infra/verify.mjs --self-test` adds the infra scan's own negative controls to the chain.

Why it was not caught: N/A - new work, no defect

## Falsifiable Verification

- The chain fails when a secret-shaped value is tracked. Fails when: Step 1.4 test 4 reports exit 0 with the planted AWS-shaped fake tracked in the temp repo.
- The chain fails when a secret-shaped value is only staged. Fails when: Step 1.4 test 5 reports exit 0 with the private-key header present only in the index.
- The scan passes once the value is removed. Fails when: test 4 or 5 reports exit 1 after removal or unstaging.
- The scanner never prints the value. Fails when: test 4's stdout contains the full planted value.
- The placeholder passes only through its reasoned allowlist entry. Fails when: Step 3.3 (b) exits 0 after the entry is removed, or `node scripts/secret-scan.mjs` exits 1 on `infra/compose.yaml` with the entry present.
- check.mjs runs the scan and both infra verify calls. Fails when: `node scripts/check.mjs` output lacks any of `check: secret scan ok`, `check: scripts test ok`, `check: infra verify self-test ok`, `check: infra verify ok`.
- ci.yml runs `check.mjs --full` on push and pull request. Fails when: `node --test scripts/ci-workflow.test.mjs` passes with the run line mutated to `--fast` (Step 3.3 (a)), or the PyYAML key check prints anything other than `['pull_request', 'push']`.
- No secret entered the repository through this slice. Fails when: `node scripts/secret-scan.mjs` reports a finding in any file this slice added.

## Bug Class and Guard

N/A - new work, not a bug fix; the scanner is itself the mechanical guard for the "secret committed" class AC-X9 names.

## Risks

- Generic rule false positives in tests or docs — Mitigation: Step 3.2 triage, rule fix preferred, any allowlist entry reasoned and listed in DECISIONS; stale entries fail.
- A wrong action SHA breaks CI silently — Mitigation: OD-1 pins only SHAs resolved from the action's own repository; otherwise major tags, recorded.
- Bicep or uv install differs on the runner — Mitigation: pinned `az bicep install --version v0.43.8` and pinned uv; `verify.mjs` names the CLI it used; marked unverified until the first push (Manual criteria).
- `--full` on Windows needs Docker Desktop running — Mitigation: Step 3.5 notes it; a smoke failure that also fails on `main` is reported, not fixed here (Step 3.7).
- The scanner's own test file trips the scan — Mitigation: fakes are built from fragments at runtime (Step 1.4); Step 3.2 runs the scan over the new files.
- `wp0-web-static` runs in the same wave and may touch `scripts/check.mjs` — Mitigation: WAVE-PLAN W1b says it leaves `check.mjs` to this slice; the edit is an insertion at the start of `FAST`, a small rebase surface.

## Open Decisions (resolve before implementing)

Unattended: each is decided on its recommendation; the implementer acts on it and records it in DECISIONS (Step 2.4). David may override at the plan gate.

- OD-1 Action pinning — Recommended: resolve each action's latest release tag commit with a read-only, unauthenticated `git ls-remote --tags https://github.com/<owner>/<repo>` (public repository metadata: no credential, no cloud resource, no client element) and pin `uses:` to that 40-hex SHA with a `# vX.Y.Z` comment, for `actions/checkout`, `actions/setup-node` and `astral-sh/setup-uv`. If the session refuses network access or the command fails, keep major tags (`@v4`, `@v4`, `@v6` or whatever major the tag list shows; if none can be read, the majors already in deploy.yml for checkout and the documented current major for the others) and record "SHAs not pinned: no network; David pins before the first push". Do not write a SHA from memory. `deploy.yml` stays as is. Impact if deferred: CI runs on mutable tags (W1a infra decision 8's known gap).
- OD-2 History scan — Recommended: the chain scans tracked tree and staged diff only, as tasked; David runs `gitleaks git` once before the first push (Manual criterion), recorded in DECISIONS. Impact if deferred: AC-X9's "history" stays a manual check until a remote exists.
- OD-3 ci.yml validation — Recommended: local PyYAML 6.0.3 parse (machine Python, nothing added to a lockfile) plus the structural Node test in the chain; no actionlint download (it would be a new unpinned binary). Impact if deferred: expression or schema errors actionlint would catch surface on the first push.
- OD-4 Scanner choice (research Selected Approach) — Recommended: one own Node scanner, no gitleaks in the chain; no new npm or Python dependency. Impact if deferred: none; it is the task's stated preference.

## Out of Scope

- `apps/mobile/**`, `infra/*.bicep`, `infra/main.dev.bicepparam` — Reason: task bounds.
- Pinning `deploy.yml`'s actions to SHAs — Reason: not this slice's file; deploy is manual and David's (W1a infra decision 8 names him or this slice; this slice limits itself to `ci.yml` to keep the deploy path untouched).
- Scanning git history in the chain — Reason: OD-2; the task names tracked tree and staged diff.
- `npm audit`, `pip-audit`, SBOM (THREAT-MODEL T14) — Reason: named controls, not in this slice's task.
- Adding a remote, pushing, running CI, any deploy or cloud call — Reason: D6; David's actions.
- A pre-commit hook — Reason: not asked; the chain and CI are the enforcement points.
- `apps/web` steps in check.mjs — Reason: `wp0-web-static` owns them.
