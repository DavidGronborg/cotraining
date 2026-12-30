<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: union-review:wp10-admin-metrics-crash -->
# Review: union of wave wf-wave-wp10-admin-metrics-crash (wp10-admin-metrics-crash, wp10-metrics-analytics, wp6-mobile-recap)

**Related plan:** each slice's own plan, under its worktree at .rpi-tracking/plans/2026-12-30
**Changes log:** each slice's own changes log, under its worktree at .rpi-tracking/changes/2026-12-30
**Research:** each slice's own research, under its worktree at .rpi-tracking/research/2026-12-30; all three record commit ea24027a1d2db131fb7b5aa926c95891bb849308
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 in all three slice worktrees, each slice's change staged on it (branches run/wp10-admin-metrics-crash, run/wp10-metrics-analytics, run/wp6-mobile-recap)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The three slices integrate. Merged in a scratch copy of the base, they conflict only in docs/DECISIONS.md, where all three insert their W12b section at the same place; keeping all three sections resolves it. The union passes ruff check, ruff format, mypy (272 files), the clock/random and literal scan, and pytest outside tests/db (1918 passed). The OpenAPI schema regenerated from the union equals the one the admin slice commits, so the analytics slice changes no contract. The mobile slice touches nothing the two API slices touch except docs/DECISIONS.md.

Repository rules: the cotraining repository's CLAUDE.md and services/api/AGENTS.md, read in the slice worktrees; the platform's commands were not used. Skill texts read in the platform: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.13 67c025802547, both equal to SKILLS.lock.json; the preloaded rpi-conventions copy carries the same header. This union review ran unattended with no Agent tool, so every check ran in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** docs/DECISIONS.md takes a conflict on the second and third land. All three slices insert their section after base line 898, before the heading of David's decisions, so git reports a content conflict on each merge after the first — docs/DECISIONS.md:899 — Confidence: 100/100
  - Why: union check. A scratch merge of the three staged diffs onto ea24027 conflicted twice here and nowhere else. services/api/AGENTS.md (both API slices) and services/api/cotraining/composition.py (both API slices) merged automatically, in disjoint hunks.
  - Recommended action: at landing, keep every section as written, in land order, with one blank line before each section heading. The seal leaves docs out of its fingerprint, so this resolution does not read as an integration edit. No rework of any slice.

## Review team

Posture: union
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:899 | Three slices insert their W12b decisions section at the same line, so the second and third land conflict; keep every section in land order with a blank line before each heading

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. Confidence under 50 is omitted.

- Two homes for sibling ports — services/api/cotraining/app/analytics.py and services/api/cotraining/app/ports.py — Confidence: 60/100 — the analytics slice declares its Analytics and ConsentSource Protocols in app/analytics.py, while the admin slice adds CrashReporter and the metrics reader port to app/ports.py, where every other port lives. services/api/AGENTS.md says only that cotraining.app holds the ports, not which module, so this is drift between siblings rather than a rule broken.
- An unqualified cross-reference after the union — services/api/cotraining/composition.py:109 (union line; the admin slice's line 108) — Confidence: 55/100 — the docstring cites W12b decisions 8 and 9, and the AGENTS.md metrics row cites DECISIONS W12b decisions without the slice, while the union holds three sections so titled. Only the admin section has items 8 and 9, and the AGENTS.md row names its slice, so a reader still finds it.
- The admin slice's ports list in services/api/AGENTS.md:22 names the analytics slice's Analytics and ConsentSource after the union but not CrashReporter — Confidence: 50/100 — the list was never complete (it ends with an ellipsis).

## Documented Deviations (not findings)

- None at the union level. Each slice's own review records its deviations.

## Outstanding (not findings)

- The pytest DB leg (tests/db) was not run on the union. The shared compose Postgres at 127.0.0.1:4711 fails on a cluster-wide ct_owner role race whenever another CoTraining DB test runs (both API slice reviews reproduced it, one on the base without its slice), and one DB-test run at a time is the rule. Neither API slice changes the schema (head stays 0010), and only the admin slice reads tables through a new adapter, so no DB interaction between the slices was found. The full node scripts/check.mjs runs on main after each land, while no other DB test runs.
- The mobile steps (lint, typecheck, jest) were not run on the union. The union's apps/mobile tree equals the wp6-mobile-recap slice's, which its own review ran green (1446 of 1446); the only other change the mobile typecheck reads is the admin slice's additive packages/contracts/src/schema.d.ts.
- Every VERIFY item the slices' own reviews carry stays open for David: Q-P8 and the survival and invite approximations (admin), consent basis and pseudonym (analytics), the forfeit exclusion and the Danish wording (mobile).

## Validation Re-run (if performed)

Method: git archive of ea24027 into the session scratchpad, initialised as a throwaway repository; each slice's staged diff (git diff --cached --binary against ea24027, tracking directory excluded) applied on its own branch; admin merged first, then analytics, then mobile; the two docs/DECISIONS.md conflicts resolved by keeping both sides. Nothing was written to any slice's worktree or to the cotraining repository.

- uv sync --frozen --offline (services/api) — pass
- uv run ruff check — pass, all checks passed
- uv run ruff format --check — pass, 284 files already formatted
- uv run mypy — pass, no issues in 272 source files
- uv run python -m tools.scan — pass, clean
- uv run pytest --ignore=tests/db — pass, 1918 passed in 93 s
- uv run python -m cotraining.http.openapi --out (union) compared with packages/contracts/openapi.json, CRLF folded — identical; the union's src/schema.d.ts is byte-identical to the admin slice's

## Follow-Up Work

### Deferred from scope (planned)

- Each slice's named follow-ups stand as its own DECISIONS section lists them (crash provider after Q-P8, the analytics transport and consent store, the recap image).

### Discovered during review (new)

- One home for app-layer ports: decide whether Analytics and ConsentSource move to app/ports.py or whether services/api/AGENTS.md names app/analytics.py as a second home — Reason: the two W12b telemetry slices chose different modules, Severity: Minor (below threshold)

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
