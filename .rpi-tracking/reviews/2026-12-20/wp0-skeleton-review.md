<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-skeleton | agent: review:wp0-skeleton -->
# Review: wp0-skeleton (CoTraining BUILD wave W0)

**Related plan:** `.rpi-tracking/plans/2026-12-20/wp0-skeleton-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-20/wp0-skeleton-changes.md`
**Research:** `.rpi-tracking/research/2026-12-20/wp0-skeleton-research.md`
**Reviewed at commit:** d1a69040164f1691ab68be776f874fa86116020e (worktree C:/dev/af-wt/wp0-skeleton, branch run/wp0-skeleton, all slice files untracked)
**Review date:** 2026-12-20

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 7

This repository is the external repository C:/dev/cotraining and had no CLAUDE.md before this slice, so the verification commands came from the task text (STAGE-INPUT `task`), as the agent file says. The slice creates the CLAUDE.md that later slices will read. All work ran in this context: this stage has no Agent tool. Nothing in the worktree was edited apart from this log, the findings log and the seal.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None. Every plan step has an `[x]` row in the changes log's Plan step status table (Steps 1.1 to 9.7). Validation ran and passed, and I re-ran it (see Validation Re-run).

### Major

None. In particular, the test lens filed RT1 as REQUEST_CHANGES. I re-graded it to SUGGEST: see RT1 below.

### Minor

- **F-m1 (RT1):** The stale-client check (AC-X6) has no permanent automated negative control — packages/contracts/scripts/check-stale.mjs:29 — Confidence: 90/100
  - Why: the test lens raised it. The check-stale logic is right, and Step 9.4 shows it failing on a stale client and passing after one generate, restored by hash (changes log lines 187-200). But nothing in `check.mjs` would notice if it regressed to always passing. The plan's Testing section chose a one-off control on purpose, and the control does show the check can fail, so the lens rule ("a named test and a negative control") is met. I re-graded the finding from REQUEST_CHANGES to SUGGEST.
  - Recommended action: in W1 (`wp0-ci-secretscan`, which wires this check into CI), add a test that runs `check-stale.mjs` against a planted stale copy and asserts exit 1.
- **F-m2 (RT2):** The clock/random guard misses reflective and re-exported reads — services/api/tools/scan.py:147 — Confidence: 100/100
  - Why: zero-context raised it. I confirmed it in a scratch tree outside the worktree: `getattr(datetime.datetime, "now")()` in a planted domain file gave `scan: clean`, exit 0. The guard resolves only aliases imported in the file itself. It catches accidental use, not deliberate evasion. AC-X4 says "or equivalents".
  - Recommended action: also report `getattr` calls whose first argument resolves to a banned module or type, and any import of a non-domain `cotraining` module from the domain.
- **F-m3 (RT3):** The root AGENTS.md says `tools/scan.py` enforces more than it does — AGENTS.md:32 — Confidence: 85/100
  - Why: zero-context raised it. The line says the domain "does no I/O and imports no framework" and then "`tools/scan.py` enforces both". The scan checks only clock/random reads and numeric literals; it has no framework-import or I/O ban. `services/api/AGENTS.md:49` describes the scan accurately.
  - Recommended action: reword AGENTS.md:32 to name exactly what the scan enforces, or add a framework/I/O import ban for the domain to the scan.
- **F-m4 (RT4):** No planted test case for the getattr form or for an alias of `importlib.import_module` — services/api/tools/scan.py:147 — Confidence: 90/100 (test lens; this is the test side of F-m2).
- **F-m5 (RT5):** The scan CLI `main()` exit code is never tested — services/api/tools/scan.py:202 — Confidence: 95/100
  - Why: the test lens raised it, and a grep of `tests/test_scan.py` confirms it: the tests call the scan functions directly, while `check.mjs` relies on the exit code. I ran the CLI myself on a planted scratch tree: it exits 1 and names three findings, so it works today. It is just not guarded.
- **F-m6 (RT6):** `test_a_negative_default_is_reported` passes for the wrong reason — services/api/tests/test_scan.py:100 — Confidence: 90/100
  - Why: the test lens raised it. Python's parser reads `-90` as a minus sign applied to the constant `90`, so the test passes because `90` (media_retention_days) is a default. No negative default exists, so the `-1` entry in `ALLOWED_VALUES` can never match. Rename the test or drop it.
- **F-m7 (RT7):** The worker healthcheck hard-codes the heartbeat path and max age — infra/compose.yaml:30 — Confidence: 85/100
  - Why: second opinion B raised it, citing line 67. The claim is about line 30, and I corrected the citation. `--path /tmp/heartbeat` ignores `COTRAINING_HEARTBEAT_FILE` (heartbeat.py:25), and `--max-age 30` is not derived from `job_heartbeat_seconds`. Dropping `--path` lets the check use the same `heartbeat_path()` the job writes to.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). I covered the security points myself: no secret is present (the only credential is the documented placeholder at infra/compose.yaml:63), the Azurite key appears nowhere, and no git remote exists (changes log Step 9.5).
Findings log: written

No member raised a BLOCK. I checked every second-opinion claim against the code. I corrected four member citations that did not point at their claim: B compose.yaml:67 to :30, B scan.py:225 to :28, B scan_allowlist.py:444 to scan.py:192, and zero-context scan_allowlist.py:240 to :13. I also corrected two fidelity citations: check.mjs:44 to :49, and compose.yaml:57 to :63.

- RT1 | SUGGEST | confirmed | - | af-reviewer | test | packages/contracts/scripts/check-stale.mjs:29 | AC-X6 stale-client check has only a one-off negative control (Step 9.4); a regression to always-pass would go unnoticed; re-graded from REQUEST_CHANGES since the plan chose a one-off control
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tools/scan.py:147 | The clock guard resolves only in-file aliases; a getattr read of datetime now or a re-exported time module escapes it (verified on a scratch tree, exit 0)
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | AGENTS.md:32 | Root AGENTS.md says the scan enforces no I/O and no framework import in the domain; the scan checks only clock, random and literals
- RT4 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tools/scan.py:147 | No planted case for the getattr form or an aliased importlib import_module; the getattr form escapes the guard today
- RT5 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tools/scan.py:202 | The scan CLI main and its exit code are never exercised by a test, though check.mjs relies on that exit code
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/test_scan.py:100 | test_a_negative_default_is_reported passes because 90 is a default; minus 90 parses as a unary op over 90, so no negative default is tested
- RT7 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | infra/compose.yaml:30 | Worker healthcheck hard-codes the heartbeat path and max age 30, so a change to COTRAINING_HEARTBEAT_FILE or the beat interval would not carry over
- RT8 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/tools/scan.py:213 | Claimed conflict with DECISIONS decision 1 does not hold: that decision claims both roots only for the clock guard; the literal scan scope is stated as cotraining in decision 4
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tools/scan_allowlist.py:13 | Value 1 is allowed everywhere but is also the default of four settings keys; a hard-coded 1 for those rules passes; documented trade-off
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/heartbeat.py:40 | is_fresh treats a heartbeat dated in the future as fresh indefinitely; a lower bound of zero on the age would close it
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | infra/compose.yaml:15 | Four services share one build section and image tag; it works (the recorded full run is green) but building once in api is the usual pattern
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/worker/Dockerfile:27 | uv sync installs the project editable by default, so the runtime depends on the source copy beside the venv; no-editable would decouple it
- RT13 | NOTE | confirmed | - | af-reviewer | test | scripts/check.mjs:69 | AC-0.1 compose health runs only under full, not the default fast check; the changes log records one passing full run
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/check.mjs:49 | The contracts step spawns check-stale directly rather than the npm script; documented deviation, equivalent behaviour
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | infra/compose.yaml:63 | The Postgres password is a documented dev-only placeholder on loopback; W1 secret scan must exempt it
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/check.mjs:43 | check.mjs runs uv sync but never npm ci; the contracts step fails with an install message without node_modules; CLAUDE.md documents npm ci
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tools/scan.py:31 | The guard covers the listed clock and random names only, not indirect reads such as an event loop time; acceptable for W0
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tools/scan.py:28 | necessity: the bare domain root beside cotraining domain is speculative for the AC-X4 wording; harmless, could go once SPEC is aligned
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tools/scan.py:192 | necessity: the literal scan only catches values equal to a settings default; a rule with no settings key escapes by design; worth documenting

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The literal scan covers only `services/api/cotraining/`, while SPEC AC-X1 says it scans `services/` — services/api/tools/scan.py:213 — Confidence: 60/100 — tools, tests and the Dockerfile carry no rules; DECISIONS decision 4 states the narrower scope, so this is a wording gap rather than a defect.

## Documented Deviations (not findings)

- The test client is `httpx2` instead of `httpx`. Rationale: Starlette deprecates httpx in its test client (changes log, Additional or Deviating Changes).
- `typescript` is pinned to 5.9.3, not 7.1.2. Rationale: the `openapi-typescript` peer range is `^5.x`, and this is the plan's Open Decision 9 fallback.
- `check.mjs` spawns `check-stale.mjs` directly. Rationale: no shell and no `npm_execpath` dependency.
- Root commands use `uv run --directory services/api`. Rationale: pytest config and `tools` resolve from the cwd.
- The scan adds CR003 (dynamic import) and treats a bare function reference as a use. Rationale: AC-X4's "or equivalents".
- Extra tests (`test_check_cli_fresh`, `test_the_roles_are_exactly_four`) and Dockerfile env hardening. Rationale: small hardening within the steps' intent.
- Step 9.3 also ran `--keep-going`. Rationale: plain `check.mjs` stops at ruff before the scan step.

Research fidelity: the selected approach (AST scans run by pytest and `check.mjs`, idle heartbeat workers, workspaces, Dockerfile in `services/worker/` with the root as build context) is what was built. The review-time commit equals the research commit `d1a6904`, so there is no citation drift. I checked ADR statuses against TECH-SPEC:64,72,78,84,90 and found all five identical. I checked CLAUDE.md:78 (`Repeat threshold: 3`) and the ports at CLAUDE.md:60-61.

## Outstanding (not findings)

These are manual criteria from the changes log that are still pending human verification. The review cannot certify them on David's behalf:

- ADR 0001-0005 are faithful transcriptions. I checked the statuses; the full text still needs a reading.
- No file holds a secret, real personal data or a real name. Spot-checked: the only credential is the placeholder, and the fixtures use synthetic names.
- Each command in CLAUDE.md's Commands block works as the operating manual. I re-ran `node scripts/check.mjs` only.
- David accepts the plan's Open Decisions (`docs/DECISIONS.md` W0 decisions).
- On landing, run `--full` on cotraining `main` (WAVE-PLAN). Landing is David's action.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (worktree root) — pass: `check: all 7 steps ok (--fast)`, 133 tests passed, ruff, format and mypy (28 files) clean, scan clean, contracts current and type-checking.
- `uv run --frozen python -m tools.scan --root <scratch tree a>` with a planted `datetime.now()`, `import random` and `X = 120` — exit 1, three findings (CR001, CR002, LIT001). This is a negative control, run outside the worktree.
- `uv run --frozen python -m tools.scan --root <scratch tree b>` with a planted `getattr(datetime.datetime, "now")()` — exit 0. This confirms RT2.
- `git status --short --ignored` was the same before and after the re-runs, so the worktree is unchanged.
- I did not re-run the compose smoke (`--full`) or the stale-client negative control. Both are recorded in the changes log with their outputs.

## Follow-Up Work

### Deferred from scope (planned)

- CI `ci.yml` calling `--full`, and the secret scan, which must allow the compose placeholder. Source: plan Out of Scope, W1 `wp0-ci-secretscan`.
- Aligning the SPEC AC-X4 path wording and the BRIEF layout with ARCHITECTURE. Source: research Potential Next Research.

### Discovered during review (new)

- Harden the guard against getattr and re-exported clock or random reads, and fix the root AGENTS.md:32 overclaim (RT2, RT3, RT4). Reason: deliberate-evasion gaps. Severity: Minor.
- Add a permanent stale-client negative control, a scan CLI exit-code test, and a renamed or removed negative-default test (RT1, RT5, RT6). Reason: guards that check.mjs relies on are not themselves guarded. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
