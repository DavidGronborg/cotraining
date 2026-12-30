<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: review:wp10-admin-metrics-crash -->
# Review: wp10-admin-metrics-crash (GET /v1/admin/metrics and a crash-reporting port)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp10-admin-metrics-crash-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp10-admin-metrics-crash-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp10-admin-metrics-crash-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp10-admin-metrics-crash, repository cotraining)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Round 2. The rework fixed all five open findings from round 1: F-M1, F-M2 and F-m1 to F-m3, which are RT1 and RT5 to RT8. The review re-ran the binding verification itself: `node scripts/check.mjs` exited 0 with the slice staged, all 18 steps ok and pytest 2163 passed. Two new minor findings remain. Both are options for the follow-up that adds a provider adapter or tightens the contract, and neither is a defect in what this slice ships. Round 1 left two VERIFY items open for David, and they are still open: Q-P8, and the survival and invite approximations.

Repository rules: the worktree's `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md` (cotraining repository). The platform's commands were not used (agent file, slice wf-external-repo).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- none

### Major

- none (round 1's F-M1 and F-M2 are fixed: see Re-review 2)

### Minor

- **F-m4 (RT22):** the crash port's report is synchronous and called inside the async middleware — `services/api/cotraining/http/crash.py:56` — Confidence: 85/100
  - The no-op makes this harmless today. The port docstring (`cotraining/app/ports.py:1256`) does not say that `report()` must not block, so a provider adapter written after Q-P8 could block the event loop during a crash. Recommended action: when the provider adapter lands, make the port async or document an enqueue-only contract. It goes with Q-P8's follow-up (DECISIONS W12b item 10).
- **F-m5 (RT23):** `basis` and `reason` are published as free strings — `services/api/cotraining/http/admin.py:173` — Confidence: 80/100
  - The closed vocabulary (`BASES`, `REASONS`) is enforced only by tests. The existing admin models also type their codes as `str` (`http/admin.py:47-57`), so this follows the file's convention. A `Literal` would make the OpenAPI contract itself closed. Recommended action: optional, for the next contract touch.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran on an empty file list; security dropped (no critical path)
Findings log: written

The fidelity check marked 11 requirements met. The lead spot-checked them: `require_admin` on the route (`http/admin.py:236`), the route in `ADMIN_ROUTES`, the no-op as the only adapter, no change under alembic or `tests/db/support.py`, and the DECISIONS W12b section (`docs/DECISIONS.md:899`).

The test lens member reviewed no file. Its `lensFiles` was empty because the lens globs in the platform's `wf-wave.js` do not match pytest names (RT26). The test lens is pinned, so the lead covered it from `### Lens: test`. Every AC-10.2 behaviour has a named test: route hiding, 503, the closed body, the crash event's five fields, a single report with the 500 unchanged, and the DB aggregates. Every round-2 fix has a negative control recorded in the changes log: F-M1, the four boundary comparisons, F-m2 in-suite and F-m3. Every DB test runs on localhost compose Postgres and uses synthetic UUIDs only. The lead found nothing new in the test lens.

The lead checked each second-opinion claim and each zero-context claim against the code. RT18, RT19, RT20, RT27, RT30 and RT31 did not hold and are listed as dismissed. Second opinion B's citation `metrics.py:209` pointed past the end of the file (125 lines), so it is corrected to the line it describes. Round 1's rows RT1 to RT17 are kept, and only their status changed.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:37 | rescue_rate denominator counts block-ended misses (missed_reason pact_ended), which are never rescuable and which the stats recap already excludes, so the rate is skewed low
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:40 | verify partner and auto counts are not filtered on both times as the timed sample is; verdict_source is set iff verified_at, so they differ only when ended_at is null
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/ports.py:316 | necessity: CrashReporter.report is synchronous on the event loop; a later network adapter must hand off to a thread or the port becomes async
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:85 | necessity: five aggregates under READ COMMITTED, no single snapshot; harmless for a beta admin read, REPEATABLE READ would make them consistent
- RT5 | REQUEST_CHANGES | fixed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-30/wp10-admin-metrics-crash-changes.md:84 | the binding check.mjs exit 0 with the slice staged has not passed in one run; two review re-runs also failed on shared-DB XX000 or an early pytest stop
- RT6 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_metrics_store.py:232 | survival and renewal use inclusive bounds but no DB case sits exactly on a boundary, so an off-by-one change would pass
- RT7 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/http/test_admin_metrics.py:126 | the closed-body string-leaf check has no negative control showing an id or name string would fail it
- RT8 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/http/__init__.py:110 | no test asserts the module-level app wires the production crash reporter into the middleware
- RT9 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/composition.py:208 | build_container wiring of the metrics service has no test, consistent with the erasure and exports wiring before it
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/http/crash.py:49 | the non-http scope pass-through is not tested directly; TestClient startup exercises lifespan
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/settings.py:185 | renewal window is a setting in hours (168), not the planned days key; documented in DECISIONS and equal to 7 days
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/http/crash.py:26 | route template relies on Starlette setting scope route after routing; without it the event carries route None and leaks nothing
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/metrics.py:50 | week-4 survival infers a pact end from the last member left_at, which holds only while Leave is the sole end path; DECISIONS item 4 says approximate
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/metrics.py:25 | metrics count whole tables all-time, uncached, on every admin call; fine at beta size
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/metrics.py:85 | the five aggregates run as separate statements at READ COMMITTED; numerators and denominators can come from slightly different instants
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/metrics.py:35 | rescued originals count in the sessions-per-week numerator; consistent with the basis text, but an admin may read it as verified only
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/settings.py:183 | necessity: the two windows could be module constants; an option only, settings keys match the repo convention for windows such as rescue_window_hours
- RT18 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:44 | partner and auto counts may exceed the median sample; dismissed: migration 0006 sets verdict_source iff verified_at, so a disputed session has none, and the no-ended_at gap is RT2
- RT19 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:36 | sessions-per-week numerator ignores week status; dismissed: pact_weeks allows only planning, locked, succeeded, failed, and sessions progress only in locked weeks
- RT20 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:59 | max left_at may overstate survival; dismissed: Leave ends the pact at once and is refused on an ended pact, so an ended pact has one left_at and max equals min
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:56 | a completed pact shorter than four weeks (lengths 1 to 12 allowed) counts as surviving week 4; stated in DECISIONS item 4, which David verifies
- RT22 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/crash.py:56 | the crash port report is synchronous inside the async middleware and its docstring does not forbid blocking; a provider adapter after Q-P8 must enqueue or the port becomes async
- RT23 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/admin.py:173 | basis and reason are typed as free strings in the published contract; the closed vocabulary lives only in tests, a Literal would close the contract itself
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/__init__.py:35 | the HTTP package imports the no-op adapter as the create_app fallback beside composition, two places pick the default; the module app path is under test
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/metrics.py:144 | five all-time aggregates per call with no window and no rate limit; DECISIONS item 10 names both as follow-ups, admin-only route
- RT26 | NOTE | confirmed | - | af-reviewer | test | - | the test lens globs in the platform wf-wave.js REVIEW_LENSES miss pytest names such as tests/test_x.py, so the lens reviewed no file in this slice; a platform fix slice
- RT27 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/crash.py:58 | a later Exception handler would bypass the middleware; dismissed: Starlette puts a 500 or Exception handler on the outermost ServerErrorMiddleware, so the exception still passes through
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/metrics.py:28 | the sessions-per-week denominator includes the still-running locked week, so the rate is approximate as the past-planning basis says
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/metrics.py:58 | an ended pact with no left_at counts as not survived; conservative, and Leave always sets one, so it does not arise today
- RT30 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/composition.py:107 | necessity: composition crash_reporter only returns the no-op; dismissed: it is the seam the task names for the adapter and is now pinned by a test (RT8)
- RT31 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/metrics.py:43 | necessity: BASES and REASONS serve only tests; dismissed: they are the closed vocabulary DECISIONS item 7 names, and the closed-body check and its negative control rest on them
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/metrics.py:44 | partner and auto counts include verified rescue rows, unlike the original-session counts; consistent with the timed sample and median, which include them too
- RT33 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/settings.py:185 | plan named a days window; the build uses hours (168) and adds verify_sample_count, both documented in DECISIONS item 3
- RT34 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/db/metrics.py:52 | week-4 survival is approximate and an issued invite counts as sent; both are VERIFY items for David in DECISIONS items 4 and 5

## Re-review 2

Work list: round 1's open findings F-M1, F-M2, F-m1, F-m2 and F-m3. Each was verified against the tree:

- F-M1 (RT1), fixed: the `missed` aggregate now has `AND missed_reason IS DISTINCT FROM 'pact_ended'` (`services/api/cotraining/adapters/db/metrics.py:40-41`). The DB case adds a `pact_ended` miss and asserts it is not a missed original (`services/api/tests/db/test_metrics_store.py:232`, `:239`). `BASIS_RESCUE` and DECISIONS item 3 name the exclusion. The changes log records the negative control.
- F-M2 (RT5), fixed: the review ran `node scripts/check.mjs` with the slice staged, and it exited 0 (see Validation Re-run).
- F-m1 (RT6), fixed: `test_survival_bounds_are_inclusive` and `test_renewal_bounds_are_inclusive` (`services/api/tests/db/test_metrics_store.py:268`, `:287`) put a case on each inclusive comparison and one a second past it.
- F-m2 (RT7), fixed: `test_the_closed_body_check_catches_an_id_or_a_name` (`services/api/tests/http/test_admin_metrics.py:134`).
- F-m3 (RT8), fixed: the module app is now `production_app()` (`services/api/cotraining/http/__init__.py:107-112`). `test_the_module_app_wires_the_production_reporter` (`services/api/tests/test_crash.py:133`) proves the reporter is passed through, using a sentinel.

Rework 2 changed only files that were already in the slice. No new file, no migration and no dependency (`git diff --cached --stat`: 24 files, as in round 1).

### Re-review 2 status

✅ Complete

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The verify breakdown can differ from the sample size only for a verified session with no `ended_at` — `services/api/cotraining/adapters/db/metrics.py:43` — Confidence: 60/100 — no DB constraint forbids it, and no domain path creates it (RT2).

## Documented Deviations (not findings)

- Renewal window in hours (`metrics_renewal_window_hours = 168`) instead of days. Rationale: a default of 7 made the LIT001 scan flag the UUID version literal (changes log, Additional or Deviating Changes).
- `verify_sample_count` added to the response. `MetricsService` takes `Settings`. The settings keys sit in their own W12b block. The import alias is `production_crash_reporter`. `npm ci --prefer-offline`. Rationale: as the changes log records.
- Rework 2: the module `app` is built by a new `production_app()` so the reporter wiring can be tested. Behaviour is unchanged (changes log, Rework 2, F-m3).

## Outstanding (not findings)

- Q-P8 (crash provider, region, consent basis), DECISIONS W12b item 9, VERIFY for David: pending human verification. Until he decides, AC-10.2's "crash reporting works" stays unmet by design.
- The survival approximation and "issued counts as sent", DECISIONS W12b items 4 and 5, VERIFY for David: pending human verification.
- Hosted use of the route needs the hosted `COTRAINING_ADMIN_SUBJECTS` wiring (an open RUNBOOK item). This slice deploys nothing.

## Validation Re-run (if performed)

Research commit equals the review commit (ea24027), so citations could not drift. Round 2 spot-checked these: `alembic/versions/0005_planning.py:60` (the pact_weeks statuses), `alembic/versions/0006_checkin.py:75-77` (verdict_source iff verified_at), `cotraining/domain/pact.py:349-356` and `:415` (Leave ends the pact, and Leave on an ended pact is terminal), `cotraining/settings.py:136-137` (lengths 1 to 12), and Starlette `applications.py:65-78` (the order of the middleware stack).

- `node scripts/check.mjs` (= --fast), slice staged, run once by the review in the worktree: **pass, exit 0**, "all 18 steps ok (--fast)". The steps: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (2163 passed in 423.52 s), scan, contracts, mobile lint, mobile typecheck, mobile test (1433 passed), web lint, web typecheck, web test and web build. No XX000 or lock error came up in this run. The DB tests ran against compose Postgres on localhost only.

## Follow-Up Work

### Deferred from scope (planned)

- A crash-provider adapter (SDK, DSN from Key Vault, off by default) after David decides Q-P8. Source: plan, named follow-up.
- Nudge conversion (needs push) and snap-set completion (needs snaps, WP4). Source: plan, both reported not available.

### Discovered during review (new)

- With the provider adapter, make crash reporting non-blocking (F-m4, RT22). Severity: minor.
- Close `basis` and `reason` in the contract with a `Literal` at the next contract touch (F-m5, RT23). Severity: minor.
- Platform: add pytest patterns (`**/test_*.py`, `**/tests/**`) to the test lens globs in `.claude/workflows/wf-wave.js` REVIEW_LENSES (RT26). Severity: note. This is a platform fix slice, not part of this slice.
- Landing: the parallel slice wp10-metrics-analytics edits the same shared files: ports, composition, settings, the key count in test_settings, AGENTS.md and DECISIONS. Keep both sides and add both slices' counts. Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
