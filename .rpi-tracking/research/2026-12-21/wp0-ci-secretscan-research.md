<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-ci-secretscan | agent: research:wp0-ci-secretscan -->
# Research: wp0-ci-secretscan (CI workflow and secret scan in the check chain)

**Commit:** 027ff3fdb338004eceba3bdaf015585dfea3eba3
**Branch:** run/wp0-ci-secretscan
**Repo:** cotraining (worktree of C:/dev/cotraining)
**Date:** 2026-12-21

CoTraining BUILD wave W1b (decision cotraining-D6). The slice adds `.github/workflows/ci.yml` that runs `node scripts/check.mjs --full`, puts a secret scan and `node infra/verify.mjs` into `scripts/check.mjs`, and proves the scan with a planted fake secret. Researched so the plan can choose a scanner and a file layout without re-investigating. The delivery record's `THREAT-MODEL.md` is at `delivery/cotraining/THREAT-MODEL.md`, not under `design/`. Repo build commands come from the repo's CLAUDE.md (it has one).

## Scope and Success Criteria

- Scope in: `.github/workflows/ci.yml`; a secret scan step in `scripts/check.mjs` (tracked tree plus staged diff); a test with a planted fake secret; a call to `node infra/verify.mjs` from `check.mjs`; SHA-pinning of third-party actions where possible; a W1b heading in `docs/DECISIONS.md`; doc updates (CLAUDE.md command line, AGENTS.md files).
- Scope out: `apps/mobile`, `infra/*.bicep`, any deploy, any cloud call, any git remote, history scan (no remote; see Open Decisions), `wp0-web-static`.
- Assumptions: (1) `ci.yml` cannot run here (no remote, CLAUDE.md:7); validation is a local YAML parse plus actionlint if obtainable (not on PATH today). (2) "Staged diff" means `git diff --cached`; in CI it is empty and the tracked-tree scan covers it. (3) Action SHAs cannot be looked up offline (W1a decision 8, docs/DECISIONS.md:62); see Open Decisions.
- Success criteria for this research:
  - the planner can begin work without re-investigating the check.mjs structure, the infra verify contract or the allowlist candidates;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp0-ci-secretscan --repo <worktree> --term secretscan --term gitleaks --term ci.yml` exited 1 with 64 hits, all dispositioned unrelated or related: the pickaxe hits (739d8fd, d600c35, f958906, f2746a7, a979753) and the head-file and worktree-file hits are W0 and W1a tracking docs that name `wp0-ci-secretscan` as a later slice or note that `ci.yml` and the scan are deferred (docs/DECISIONS.md:62, :44-area W1a text); no commit, branch or worktree holds a `ci.yml` or a secret scan. `git ls-files` shows only `.github/workflows/deploy.yml`; `scripts/` holds only `check.mjs`; the `run/wp1b-union` worktree is at the same commit 027ff3f with no `ci.yml`.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; nothing like it exists (the W1a infra scan is Bicep-parameter-only, see Evidence).
- Premise: N/A - new work; the facts it depends on (check.mjs has no scan and no verify call, `infra/verify.mjs` exists and exits non-zero on failure) are recorded under Evidence.

## Research Questions

- Q1. What is `scripts/check.mjs`'s structure, and where do the secret scan and `infra/verify.mjs` fit?
- Q2. What does `infra/verify.mjs` need to run in CI (Bicep CLI) and what is its contract?
- Q3. What must the scan not flag (allowlist), and does the tracked tree hold anything the scan would flag today?
- Q4. Which scanner: own Node script, gitleaks, or both?
- Q5. What does the CI job need (Node, Python/uv, Docker, npm ci, Bicep) and how is it pinned and validated without a remote?
- Q6. How is the negative control tested with the toolchain the chain already runs?

## Selected Approach

One own zero-dependency Node scanner, `scripts/secret-scan.mjs`, used locally and in CI, called from `check.mjs` as a step before the slow steps, with a Node `node:test` test file that plants a fake secret in a temporary directory; `infra/verify.mjs` added as its own step; `ci.yml` runs `node scripts/check.mjs --full`.

**Rationale:** `check.mjs` is a zero-dependency list of `[name, step]` pairs with a spawn helper (scripts/check.mjs:7-13, :52-63), and the W1a infra verifier is already the "own scanner with an in-memory self-test" pattern (infra/verify.mjs:147-198). A second tool would add a binary to pin on the runner and a different rule set locally, while AC-X9 asks only that a scan runs in CI and is green (SPEC.md:112). The tracked tree has no secret-shaped match today (Evidence), so the own ruleset can start strict. gitleaks 8.30.1 is installed on this machine (PATH) but not on GitHub runners without an action or download, and nothing pins it.

**Pattern reference:** `infra/verify.mjs:147-198` (`--self-test` on in-memory texts, exported pure functions, `ROOT` resolved from the file, no shell) and `services/api/tests/test_scan.py:1-30` (planted files live in a temp dir, never in the real tree).

**Implementation impact (preview, not a plan):**

- `scripts/secret-scan.mjs` (new): exported pure `scanText(path, text)`, `scanFiles`, a CLI that scans `git ls-files` and `git diff --cached`, exit 1 on a finding, never prints the matched value (prints path, line, rule id, and a redacted shape), allowlist entries each with a `reason`.
- `scripts/secret-scan.test.mjs` (new): `node --test`; plants a fake value in `mkdtemp`, shows fail, removes it, shows pass; also a fixture in a temp git repo for the tracked and staged paths.
- `scripts/check.mjs`: add steps `secret scan` (node script), `secret-scan test` (`node --test scripts/`), `infra verify` (`node infra/verify.mjs`); update the header comment and the `--fast` description.
- `.github/workflows/ci.yml` (new); `docs/DECISIONS.md` W1b heading; `CLAUDE.md` and `AGENTS.md` command lines and the `scripts` row; `infra/AGENTS.md` note that check.mjs now calls verify.mjs.
- Fake values in the test are assembled at runtime from fragments so the repository holds no secret-shaped literal (the scan scans its own test file).

## Evidence

### Codebase

- scripts/check.mjs:1-13 - header lists the flags (`--fast`, `--full`, `--keep-going`); "Zero dependencies"; every argument list a constant; Node scripts run as `node <script>`, never through a shell.
- scripts/check.mjs:19-23, :31-41 - `ROOT` resolved from the file; unknown flag exits 2; `spawnStep(cmd, argv, cwd)` returns a function that yields `status === 0`.
- scripts/check.mjs:52-63 - `FAST` array of ten steps; the `contracts` step already uses `spawnStep(process.execPath, [script], ROOT)`: the shape a `secret scan` and `infra verify` step take.
- scripts/check.mjs:65-80 - compose smoke only under `--full`; `up -d --build --wait --wait-timeout 180`, `down -v` in `finally`.
- scripts/check.mjs:82-103 - the loop prints `check: <name> ok|FAIL`, stops at the first failure unless `--keep-going`; the final line counts `steps.length`.
- infra/verify.mjs:1-22 - header: offline, no cloud call; `--self-test`, `--inputs`; build steps fail on any linter warning not in `ALLOWED_WARNINGS`.
- infra/verify.mjs:236-248 (`resolveBicep`) - tries `bicep` on PATH, then `~/.azure/bin/bicep`, then `az bicep`; with none it prints `no Bicep CLI found` and counts a failure. So CI must install Bicep before `check.mjs` (deploy.yml does `az bicep install` at .github/workflows/deploy.yml, step "Install the Bicep CLI"; ubuntu-latest has `az`, which puts the binary at `~/.azure/bin/bicep`, matching the candidate path).
- infra/verify.mjs:31-47, :69-85 - the secret-literal rules (secret-like param names, GUID literals) cover only `main.dev.bicepparam`; they scan no other file. The generic scan is therefore new work, and the two do not overlap.
- docs/DECISIONS.md:60-62 (W1a decision 7) - "not wired into `scripts/check.mjs` (owned by `wp0-ci-secretscan`, which may call it)"; decision 8 - actions pinned by major tag, "`wp0-ci-secretscan` or David may pin to SHAs".
- .github/workflows/deploy.yml - `actions/checkout@v4`, `azure/login@v2`, `permissions` minimal, `concurrency` block, a long header comment: the style `ci.yml` mirrors.
- infra/compose.yaml:9, :63 - the one credential `POSTGRES_PASSWORD: dev-only-not-a-secret`. The string also appears in AGENTS.md, CLAUDE.md, docs/DECISIONS.md, infra/AGENTS.md and the tracking docs (git grep), so the allowlist is by value, with that reason, not by file.
- package.json (root) - engines `node >=22.13`; the only script is `check`. No test runner at the root: Node's built-in `node --test` needs no dependency (this machine has Node v24.11.1).
- services/api/pyproject.toml:5 - `requires-python >=3.12,<3.13`; uv installs it (CLAUDE.md:33, :36).
- .gitattributes - `* text=auto eol=lf`; scripts that compare text fold `\r\n` (CLAUDE.md:80).
- .gitignore - `node_modules/`, `.venv/`, `.tmp/` ignored; `git ls-files` is therefore the right file list (119 non-art files tracked, 190 entries all mode 100644, no symlinks).
- Read-only run today: `git grep -E` for AWS key ids, PEM private-key headers, GitHub/Slack token prefixes returns nothing; `git ls-files | grep -i "\.env\|\.pem\|\.p8\|\.key"` returns nothing; a generic `(password|secret|token|api_key) = '<6+ chars>'` grep outside lockfiles and tracking returns only documented placeholder text. Lockfiles (`package-lock.json`, `services/api/uv.lock`) hold integrity hashes and must be skipped or they false-positive.

### External

- Local `gitleaks version`: 8.30.1 is on PATH here (read-only run today). Not used by the selected approach; the CI download URL and checksum were not verified (no network research done), so no external claim is made about it.
- No other external source consulted. GitHub Actions SHA values are not known offline and are not claimed.

### Conventions Observed

- Zero-dependency Node scripts at the root, exported pure functions plus a CLI guard - scripts/check.mjs:1-13, infra/verify.mjs:1-30.
- Negative controls on in-memory or temp-dir inputs, never the real tree - infra/verify.mjs:147-198, services/api/tests/test_scan.py:1-30.
- Allowlist entries carry a justification - infra/verify.mjs:50-52 (`ALLOWED_WARNINGS` with decision reference), services/api `tools/scan_allowlist.py` (imported at test_scan.py:16).
- Decisions numbered under a dated slice heading in docs/DECISIONS.md:17, :32, :54.
- Actions pinned by major tag today; comments at the top of workflows explain the manual-trigger reasoning - .github/workflows/deploy.yml:1-15.

## Alternatives Evaluated

### Alternative A: gitleaks pinned binary in CI, own scanner locally

- Summary: CI downloads gitleaks at a pinned version; `check.mjs` runs an own light scanner locally.
- Pros: mature ruleset and history scan in CI.
- Cons: two rule sets that can disagree; a downloaded binary needs a checksum that cannot be verified offline; CI-only coverage is not testable here.
- Rejected because: AC-0.2 requires "the same commands run locally"; SPEC.md:120; a CI-only scanner is not in the chain `check.mjs` runs and cannot be exercised by the negative control here.

### Alternative B: gitleaks only, wired into check.mjs

- Summary: `check.mjs` spawns `gitleaks dir` / `git`.
- Pros: one tool.
- Cons: a new external prerequisite on every developer machine and runner; Python/Node-only toolchain in CLAUDE.md:33 gains a Go binary; version drift between machines.
- Rejected because: CLAUDE.md:33 names the toolchain (Python 3.12 via uv, Node 22.13+, Docker); adding a binary changes it.

### Alternative C: a Python scanner in `services/api/tools`

- Summary: extend `tools/scan.py`.
- Pros: reuses the existing scan and pytest pattern.
- Cons: it is scoped to the domain package and runs under `uv`; the scan must cover the whole tree including the JS and YAML.
- Rejected because: `tools/scan.py:1-12` is an `ast` walk of the domain, a different job.

## Open Decisions for the User

- Action pinning - options: (a) keep major tags with a DECISIONS note that SHAs need lookup on a networked machine; (b) pin to SHAs I cannot verify offline. Recommendation: (a) for any action whose SHA is not known with certainty, and pin only what can be verified; a wrong SHA breaks CI silently. Record the gap and who closes it (David, with a remote).
- History scan - AC-X9 says "history". With no remote, a one-off `git log -p` scan is possible locally; recommendation: the chain scans tracked tree and staged diff only (as tasked), and David runs a one-off history scan (`gitleaks git`, installed locally) before the first push. Record in DECISIONS.
- actionlint is not on PATH. Recommendation: validate YAML by a Node parse in the test (no new dependency: a minimal structural check on the file text, since Node has no YAML parser) or via `uv run --with pyyaml` (an ephemeral, unpinned download; avoid unless David allows). The plan should choose; recommendation is a `python -c "import yaml"` check through the already-locked environment only if `pyyaml` is in `uv.lock`, else a structural check in the Node test.
- CI cost and Docker: `--full` builds the image on each push; acceptable on a free runner. No spend.

## Potential Next Research

- Bicep CLI on the runner - Reason: `infra/verify.mjs` needs it before `check.mjs`; confirm `az bicep install` path on ubuntu-latest once a remote exists. Reference: infra/verify.mjs:236-248, deploy.yml "Install the Bicep CLI".
- `npm audit` and `pip-audit` steps (THREAT-MODEL T14) - Reason: named controls, not in this slice's task. Reference: delivery/cotraining/THREAT-MODEL.md:62.
