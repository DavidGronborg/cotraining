<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: research:wp2-event-store-roles-r2 -->
# Research: wp2-event-store-roles round 2 (clear the secret-scan hit, add tzdata)

**Commit:** fee94a15907907d6ec8be688ace089e903666dae
**Branch:** run/wp2-event-store-roles-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp2-event-store-roles-r2)
**Date:** 2026-12-21

Round 2 of slice wp2-event-store-roles fixes two findings of the W2 union review (F-C1 critical, F-m4 minor). The worktree is main plus the committed round-1 work. The repo's CLAUDE.md names the checks (`node scripts/check.mjs --full`, `uv sync --project services/api`, `npm ci`); no AGENTS.md was read beyond what the task lists, and the platform repository is not edited. All commands below ran read-only today in the worktree.

## Scope and Success Criteria

- Scope in: (1) make `node scripts/secret-scan.mjs` exit 0 on the committed tree; (2) add `tzdata` (pinned) to `services/api/pyproject.toml` and `services/api/uv.lock`, and record it under `## W2 decisions (slice wp2-event-store-roles, 2026-12-21)` in `docs/DECISIONS.md`. Out: everything else, `services/api/cotraining/domain/`, and anything touching a remote, a secret or the cloud.
- Assumptions: the scan reads tracked files and staged blobs only (`scripts/secret-scan.mjs:2`), so a judgement needs the work committed or staged. Pinning style follows round 1: exact `==` for runtime dependencies (`docs/DECISIONS.md:99`).
- Success criteria for this research:
  - the planner can begin without re-investigating which lines fail the scan;
  - the fix for each hit is selected with evidence, and the one hit the task did not name is surfaced.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --slug wp2-event-store-roles-r2 --repo <worktree> --term tzdata --term _ENV_PREFIX` exited 1 with 23 hits, all dispositioned. The `tzdata` pickaxe and worktree-file hits are sibling slices (dom-moment-draw, dom-time-rules, the union worktree) mentioning tzdata in their commits and tracking logs; none adds it to a manifest (`grep -c tzdata` on `services/api/pyproject.toml` and `uv.lock` gives 0 in wp2-union, dom-time-rules-r2 and main). The `_ENV_PREFIX` pickaxe hits are this slice's own round 1 (fee94a1, 0242380), where `roles.py:23` defines `_ENV_PREFIX`. No branch or worktree carries the round-2 change.
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - (a) the scan fails today: `node scripts/secret-scan.mjs` printed `services/api/alembic/versions/0001_domain_events.py:38 generic-assignment` and `167 files, 2 findings`, exit 1; (b) line 38 assigns the module-private environment-variable prefix constant (its name holds the password word; its value is the environment-variable name stem, marked `noqa: S105`), a variable-name prefix and no secret; (c) `tzdata` is absent from `services/api/pyproject.toml:7-13` (dependencies) and from `uv.lock` (grep returns nothing); (d) no code resolves a zone key yet (union review F-m4: no `ZoneInfo(` under `cotraining/`). One correction to the task text: the scan finds a second hit, below.

## Research Questions

1. Which lines fail the scan on the committed tree, and why?
2. How can the 0001 constant be written so the rule does not match, without weakening the scan?
3. What does adding `tzdata` take, and which version resolves?
4. What else must be true for `check.mjs --full` to exit 0?

## Selected Approach

Rename the constant in revision 0001 to `_ENV_PREFIX` (the name `roles.py` already uses), drop the now-needless `noqa: S105`; reword the one plan line that quotes URL syntax; add `tzdata==2026.6` and re-lock; add DECISIONS W2 decision 14.

**Rationale:** The `generic-assignment` rule needs a name containing `password` (and the other secret words) directly before `=` (`scripts/secret-scan.mjs:21,41`). The same value under a name without those words does not match: `scanText` on `_ENV_PREFIX = "COTRAINING_DB_PASSWORD_"` and on `_ROLE_ENV_PREFIX = "COTRAINING_DB_PASSWORD_"` returned `[]`, while the round-1 line returned one `generic-assignment` finding (verified today). That keeps the scan at full strength, the task's stated preference, and matches `roles.py:23`. A path-or-value allowlist entry would also need a reason and a stale check (`secret-scan.mjs:12-13,56`), and the value `COTRAINING_DB_PASSWORD_` is the real variable-name stem the scanner should keep flagging elsewhere.

**Pattern reference:** `services/api/cotraining/adapters/db/roles.py:23` (`_ENV_PREFIX = "COTRAINING_DB_PASSWORD_"`).

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0001_domain_events.py:38` rename to `_ENV_PREFIX`; `:93` (`_password_env`) uses it. Keep a plain comment (`# a variable-name prefix, no secret`); the comment may say "password" safely because the rule needs `=` or `:` right after the name. The `# noqa: S105` goes (ruff S105 keys on the name; the new name does not trigger it; `RUF` is not selected, `pyproject.toml:46`, so a leftover noqa would not fail, but it is dead). Revisions stay frozen: this is a rename inside the file, not a behaviour change, and `tests/test_alembic_revisions.py` guards imports only (DECISIONS W2 decision 8).
- `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md:98`: reword the text `scheme://user:pass@` (second hit, see Evidence).
- `services/api/pyproject.toml`: add `"tzdata==2026.6"` to `dependencies`; `services/api/uv.lock`: regenerate with `uv lock --project services/api` (uv 0.13.3 is installed; `uv lock --check` currently passes, 38 packages), then confirm only tzdata is added (`tzdata` as a package, plus the `cotraining` dependency list and `requires-dist`).
- `docs/DECISIONS.md`: new item 14 under the W2 section (ends at line 113 before `## David's decisions`): `tzdata==2026.6`, why (IANA keys on any platform, notably Windows; dom-time-rules decision 1 and union F-m4), and that this slice owns the manifest files.

## Evidence

### Codebase

- `scripts/secret-scan.mjs:21` — `NAME_PATTERN` is `[A-Za-z0-9_.-]*(?:password|passwd|pwd|secret|token|api[_-]?key|client[_-]?secret)[A-Za-z0-9_.-]*`.
- `scripts/secret-scan.mjs:38-44` — the `generic-assignment` rule: name, optional quote, `[:=]`, then a quoted literal of 8+ characters without whitespace (or a bare value). Revision 0001's prefix constant assignment fits it.
- `scripts/secret-scan.mjs:56-72` — `ALLOWLIST` holds three value entries, each with a reason; `staleEntries` (`:119-121`) fails an entry that suppresses nothing.
- `services/api/alembic/versions/0001_domain_events.py:38` — the hit; `:93` — the only use (`return _PASSWORD_ENV_PREFIX + role.upper()`); `:14` docstring mentions `COTRAINING_DB_PASSWORD_<ROLE>` (no `=`, no match).
- `services/api/cotraining/adapters/db/roles.py:23` — `_ENV_PREFIX = "COTRAINING_DB_PASSWORD_"`, same value, no finding in today's scan.
- Second hit, not in the task: `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md:98` triggers `url-credentials` (`secret-scan.mjs:32`) on the literal `scheme://user:pass@` that the bullet quotes while explaining that DSNs are never written that way. It is a tracked file committed in round 1 (fee94a1). The union review reported 1 finding for this slice; this tree reports 2, so the plan line is a finding of this tree today (output: `167 files, 2 findings`, exit 1).
- `services/api/pyproject.toml:7-13` — runtime dependencies, exact pins for the persistence stack; `:15-22` dev group. `requires-python = ">=3.12,<3.13"` (`:5`).
- `services/api/uv.lock:1-3` — `revision = 5`, `requires-python = "==3.12.*"`; the `cotraining` package block at `:130-160` lists `dependencies` and `requires-dist` and gains `tzdata` there.
- `docs/DECISIONS.md:94-113` — the W2 section, 13 decisions; decision 2 (`:99`) says only this slice changes `pyproject.toml` and `uv.lock`.
- Union review, `C:/dev/af-wt/wp2-union/.rpi-tracking/reviews/2026-12-21/wf-wave-wp2-event-store-roles-union-review.md:29-31` (F-C1) and `:48-50` (F-m4): the findings this round answers; `:107` notes untracked files escape the scan.

### External

- `uv pip compile` of `tzdata` for Python 3.12 (run today, read-only, PyPI index as `uv sync` itself uses): resolves `tzdata==2026.6`. No docs URL cited. The pin value is an input to the plan and re-verified by the lock regeneration.

### Conventions Observed

- Exact `==` pins with a numbered decision in DECISIONS.md — `pyproject.toml:9-11`, `DECISIONS.md:99`.
- A secret-looking name is avoided rather than allowlisted — `roles.py:23` versus `0001:38`; the allowlist holds three entries, each for a genuine public or placeholder value (`secret-scan.mjs:57-72`).
- Docker note: `docker compose ls` showed no `cotraining` project running, so `check.mjs --full`'s guard (DECISIONS W2 decision 10) will not refuse; other projects (hum-hollow, akada, lampeshop) are on other ports. `--full` still needs Docker and `az bicep` (CLAUDE.md "infra/verify.mjs needs the Bicep CLI").

## Alternatives Evaluated

### Alternative A: allowlist entry for the 0001 line

- Summary: add `{kind: 'value', match: 'COTRAINING_DB_PASSWORD_', rules: ['generic-assignment'], reason: ...}`.
- Pros: no code change in the migration.
- Cons: edits `scripts/secret-scan.mjs`, which this slice does not own (task: ownership as round 1; `check.mjs` only); a value entry would silence that string wherever it is assigned; adds a stale-check dependency.
- Rejected because: the task prefers rewriting the constant, and the rename is proven to clear the rule (scanText check above).

### Alternative B: build the name at run time (`"COTRAINING_DB_" + "PASSWORD_"`)

- Summary: split the literal so no rule matches.
- Pros: keeps the constant's name.
- Cons: reads as scanner evasion; the literal is no longer greppable; `_PASSWORD_ENV_PREFIX` as a name would still match if its value were 8+ characters in any quoted form.
- Rejected because: the name, not the value, trips the rule, so renaming is the plain fix and mirrors `roles.py:23`.

### Alternative C: path allowlist for the plan file (second hit)

- Summary: allow `url-credentials` for the plan path.
- Pros: leaves the round-1 plan untouched.
- Cons: edits `secret-scan.mjs` (not owned); a path entry is stale-checked and adds a permanent exception for a prose sentence.
- Rejected because: rewording one line of prose is smaller. The cost is that a plan is read-only after its gate; the edit is a documented exception (see Open Decisions).

### Alternative D: `tzdata>=2026.6`

- Summary: a lower bound instead of a pin.
- Rejected because: the task asks for a pinned dependency, and the persistence dependencies are exact (`pyproject.toml:9-11`).

## Open Decisions for the User

- The second scan hit (`plan.md:98`): recommend rewording that line in the round-1 plan (smallest change that keeps the scan strict) and logging the edit in the round-2 changes log; the alternative is an allowlist entry in `scripts/secret-scan.mjs`, a file outside this slice's ownership. The task said to change nothing else unless the check fails; the scan is step 1 of `check.mjs`, so it does fail without this.
- Seal effect: `.rpi-tracking/` is left out of the review seal (rpi-conventions, "Merging a reviewed slice"), so the plan edit does not void a seal; `0001`, `pyproject.toml`, `uv.lock` and `DECISIONS.md` are sealed paths and will be reviewed again anyway in round 2.

## Potential Next Research

- Per-worktree compose projects and ports — Reason: two `--full` runs collide (DECISIONS W2 decision 10, still open). Reference: `docs/DECISIONS.md` W2 decision 10.
- A verification step that scans with new files intent-to-add (`git add -N`) — Reason: round-1 evidence of `0 findings` covered tracked files only. Reference: union review follow-up, line 107.
