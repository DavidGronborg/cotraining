<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: review:wp10-metrics-analytics -->
# Review: wp10-metrics-analytics (Analytics port, no-op default, PostHog EU adapter switched off)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp10-metrics-analytics-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp10-metrics-analytics-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp10-metrics-analytics-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (HEAD of run/wp10-metrics-analytics, the slice staged, 17 files)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

The code does what the task, the plan and the research ask, and no finding needs rework. One item stays open before merge, listed under Outstanding: the task's gate, "node scripts/check.mjs exits 0 with the slice staged", has not been shown in a single run. It fails only in the pytest step and only under tests/db, on the DB fixture's role setup against the shared compose Postgres at 127.0.0.1:4711. I reproduced that failure on the base commit ea24027 without the slice, so the slice did not introduce it and changing the slice cannot fix it (see Validation Re-run).

Repository: the external repository cotraining, worktree C:/dev/af-wt/wp10-metrics-analytics. I read its CLAUDE.md rules through the plan and the changes log, and I took the verification command from it. The skill texts I read are in the platform: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.13 67c025802547. Both match SKILLS.lock.json, and the preloaded rpi-conventions copy has the same header. I ran unattended, with no Agent tool, so I did the five checks myself.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None. Plan step 6.3 is marked `[?]` in the changes log. Its blocker is documented there, and I reproduced it on the base commit, so it is listed under Outstanding and is not a finding (check 1, documented blocker; check 4, see Validation Re-run).

### Major

- None.

### Minor

- **F-m1 (RT4, RT15):** The recorder is awaited inline, with no bound on how long it takes. The module docstring and AGENTS.md say analytics never slows a command — `services/api/cotraining/app/analytics.py:149` (the `asyncio.to_thread` call) and `:15` (the docstring); callers at `services/api/cotraining/app/checkin/commands.py:374,430,481,526,569` — Confidence: 90/100
  - Why: zero-context and second opinion B both raised it, and I confirmed it against the code. The sink call runs off the event loop, but the command's response still waits for it. Today that costs nothing: with no pseudonym key the recorder returns at once, the consent source denies, and the sink is the no-op. Once a real transport or consent store lands, a slow call would delay every check-in response.
  - Recommended action: when the transport lands, bound the call (`asyncio.wait_for` with a `Settings` timeout) or move it to a background task. Until then, change the docstring to say "never fails a command". This can wait for the transport follow-up.
- **F-m2 (RT9):** The default-off wiring has no negative control — `services/api/tests/test_composition.py:198` — Confidence: 85/100
  - Why: test lens. The changes log records three negative controls: consent, the EU host and the approve hook. None of them shows that `test_default_graph_records_no_analytics` fails when composition wires a sending sink or `GrantedConsent`. The plan's Step 5.2 Success claims "wiring GrantedConsent in composition would fail it" but never shows it.
  - Recommended action: run a negative control for that test once (patch composition to use `GrantedConsent`, see it fail, restore), and record the result in a later changes log.
- **F-m3 (RT11):** The product-event lookup in `end` and `dispute` runs after the commit and outside the recorder's never-fail guard — `services/api/cotraining/app/checkin/commands.py:430` and `:526` — Confidence: 80/100
  - Why: test lens (as a NOTE), and I confirmed it. `_ANALYTICS_EVENT[kind.value]` is evaluated before `_record` is called. If a later handler returned an unmapped kind, the lookup would raise `KeyError` in a command whose event has already committed. Every current branch maps and is tested, so nothing fails today. I filed it as Minor because it contradicts the "never fails a command" invariant the slice claims.
  - Recommended action: in a later slice, use `.get()` and skip unmapped kinds, or type the handler result as the `AnalyticsEvent` itself.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, opus (assumed) implementer, check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Verification notes. No member raised a BLOCK. I checked every row against its cited line:

- The zero-context reviewer's line numbers for `analytics.py` (379, 246, 276) and `commands.py` (535) do not exist in the files, which have 152 and about 570 lines. Each claim holds at the line I cite in its row (`analytics.py:149`, `:45`; `commands.py:526`), so those rows carry the corrected citation.
- Dismissed: RT16. Second opinion B says `approve` (it wrote verify) records `mode=manual` although the verifier has no mode of its own. In this build every session reaches approval only through the manual start, which sets `check_in_mode=MANUAL` (commands.py:339-374). The property therefore describes the session's mode accurately and is not misleading.
- Deferred: RT1 and RT8, `outside-diff`: the gate fails only in tests/db, on base ea24027 as well. The fix lies in the shared DB-test environment or the tests/db fixtures' role setup, which this slice must not edit. That is the closest of the four deferral reasons. The fix is not five or more named files in this diff: it is outside the diff altogether.
- The security lens was dropped by the pick, not pinned, so I did not cover it as a lens. As lead I checked that no key, token or phc_-shaped literal is in the diff: test keys are built with `secrets` at test time. The secret scan passed in my re-run (1144 files, 0 findings).

- RT1 | REQUEST_CHANGES | deferred | outside-diff | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp10-metrics-analytics-changes.md:109 | The gate check.mjs exit 0 was never shown in one run; red only in tests/db role setup, which also fails on base ea24027
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/checkin/commands.py:371 | Plan step 4.1 describes a defaulted properties argument; the code uses a module-level MANUAL default, which is compatible
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/checkin/commands.py:481 | approve records SESSION_VERIFIED after run_command as planned, with no ids or free text passed
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/analytics.py:149 | record awaits the sink inline with no timeout, so a slow future transport would delay every check-in response despite the never-slows docstring
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:526 | session_missed carries the owner pseudonym on an early end and the partner pseudonym on a second dispute; a per-user funnel mixes roles
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/analytics.py:45 | Tick-driven misses record no product event, so session_missed undercounts until the named tick follow-up lands
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_checkin_analytics.py:163 | The failing-sink command test does not assert the warning log content; test_recorder covers it at recorder level
- RT8 | REQUEST_CHANGES | deferred | outside-diff | af-reviewer | test | .rpi-tracking/changes/2026-12-30/wp10-metrics-analytics-changes.md:109 | Step 6.3 gate not passed in one run; red only in tests/db on the shared Postgres, reproduced on base ea24027
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/test_composition.py:198 | The default-off wiring test has no recorded negative control; only consent, the EU host and the approve hook were shown red
- RT10 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/analytics/test_config.py:67 | The no-environment-read guard intercepts os.environ.get only; an indexing read would pass unnoticed
- RT11 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/checkin/commands.py:430 | The event-map lookup runs after commit outside the never-fail guard; an unmapped kind added later would fail a committed command
- RT12 | NOTE | confirmed | - | af-reviewer | test | - | The tests/db suites share one compose Postgres on port 4711 across worktrees; this predates the slice and is why the gate is red
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/tick.py:199 | Tick-originated missed and submitted transitions emit no analytics event; DECISIONS W12b item 7 names this follow-up
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/analytics/config.py:39 | build_analytics reads the secret variables only when a transport is passed, which composition never does
- RT15 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/analytics.py:150 | A hanging consent check or sink blocks the command response; bound it or fire and forget once a real store or transport exists
- RT16 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:481 | approve records mode manual; dismissed: every session reaching approval in this build was started manually, so the property is accurate
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/analytics/config.py:42 | The PostHog path is exercised only by tests; enabling analytics must change composition and the consent source together
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/analytics/posthog.py:48 | Pseudonymous distinct id, no person profile and the EU-only host fit the spec; a timestamp is sent but no ids or free text
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/analytics/posthog.py:1 | necessity: the adapter is a request builder with no transport; keeping it follows cotraining-D10 and research Alternative C, a choice not a defect
- RT20 | NOTE | confirmed | - | af-reviewer | lead | - | tests/db role setup fails intermittently on base ea24027 too (4 failed, 12 errors, same ct_owner XX000 error); a follow-up for the DB-test environment
- RT21 | NOTE | confirmed | - | af-reviewer | lead | - | Mobile jest PactBand StreakChip case timed out at 5 s under load in my re-run and passed alone twice; the slice changes no mobile file

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The cause of the tests/db failure — no file:line — Confidence: 60/100 — I sampled pg_stat_activity during my runs and saw at most one session beside my own. The `pg_authid_rolname_index` unique violation still points to two sessions creating the cluster-wide roles at once. Another short-lived run, or two connections inside one run, may cause it. I could not list processes: that command was refused.

## Documented Deviations (not findings)

- `CheckInMode` is imported from `cotraining.domain.checkin`, not `planned_session` — Rationale: that is where it is defined (from changes log §Additional or Deviating Changes).
- The module default `MANUAL` and `NO_PROPERTIES` replace a call in a default argument — Rationale: ruff B008; the plan allowed it.
- `services/api/tools/scan_allowlist.py` gains one ALLOWED_SITES entry for 200 in posthog.py — Rationale: LIT001; the plan named it as conditional.
- The `AnalyticsWorld` subclass in the check-in analytics tests, plus two extra tests (`test_with_only_the_project_key_it_stays_noop`, `test_event_properties_as_mapping`) — Rationale: these reuse the shared helpers and cover the extra branch and criterion.
- The AGENTS.md Boundaries line is edited in place rather than only added to — Rationale: the plan asks for both edits on that line.
- The PostHog limit comment cites the docs in words, not by URL — Rationale: this keeps the falsifiable `git grep posthog.com` to the EU constant.
- `npm ci --offline` was run at the worktree root — Rationale: CLAUDE.md's install step; it changed no tracked file.
- The negative controls were restored from scratchpad copies with hash checks, not with `git checkout --` — Rationale: the files are untracked or hold the slice's uncommitted edit, so `git checkout --` would have reverted the slice.

## Outstanding (not findings)

- **The gate "node scripts/check.mjs exits 0 with the slice staged" (plan Step 6.3, `[?]`)** — from changes log §Blockers. It must be shown green in one run before the slice is merged, when the shared compose Postgres gives a clean tests/db run. If it cannot be, David decides whether to accept the per-step evidence below, since the base fails the same way. RT1, RT8 and RT20 carry it.
- Manual: the DECISIONS W12b section and the AGENTS.md paragraph are consistent with `docs/legal/privacy-policy.en.md` (141, 168, 183, 217) and `docs/STORE-METADATA.md` (127, 150, 178) — pending human verification. I read the W12b section and found nothing that contradicts the research's account of those lines. I did not certify it.
- Manual: David (and counsel, for Q15) accepts the deny-by-default consent and the HMAC pseudonym scheme (DECISIONS W12b items 3 and 4) — pending human verification.

## Validation Re-run (if performed)

Run in the worktree with the slice staged (17 files, 965 insertions, 12 deletions). Before starting I checked that the shared Postgres had no other client session.

- `node scripts/check.mjs` (03:51 to 03:57 UTC) — fail, exit 1. Only the pytest step failed: 29 failed, 2085 passed, 57 errors. All 86 FAILED or ERROR lines are under tests/db/, with `setting the password of role ct_owner failed (SQLSTATE XX000)` and `duplicate key value violates unique constraint "pg_authid_rolname_index"`. Every earlier step passed: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format and mypy.
- `uv run --frozen pytest --ignore=tests/db` (services/api) — pass, no failure.
- `uv run --frozen ruff check` — pass; `ruff format --check` — pass (273 files); `mypy` — pass (261 source files); `python -m tools.scan` — pass ("scan: clean").
- `node scripts/secret-scan.mjs` — pass (1144 files, 0 findings); `node packages/contracts/scripts/check-stale.mjs` — pass ("committed client is current and type-checks").
- The steps after pytest, run separately with the same bins and arguments as check.mjs: mobile lint, mobile typecheck, web lint, web typecheck, web test and web build — pass. Mobile test failed on one timeout (`components/PactBand.test.tsx`, StreakChip building weeks 3: 1 failed, 1432 passed). Run alone twice, that suite passed (42 of 42 each time). The slice changes no mobile file.
- `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db`, slice, three runs — fail each time, with a different set of files each time and the same role-setup errors. `tests/db/test_checkin_events.py`, which runs the changed `CheckInService` against real Postgres, passed in full in two of the three runs; in the third it had two fixture ERRORs with the same role-setup error (and one in the check.mjs run).
- `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db` at **base ea24027** (`git archive` into the session scratchpad, uv sync offline) — first run pass, second run fail (4 failed, 256 passed, 12 errors), with the same ct_owner XX000 error 80 times, including one ERROR in `tests/db/test_checkin_events.py`. The tests/db failure is therefore pre-existing and environmental, not caused by this slice.

## Follow-Up Work

### Deferred from scope (planned)

- The PostHog transport (David approves the first outbound sender; the project key is his Key Vault step) — Source: plan §Out of Scope, DECISIONS W12b item 7.
- The consent store, consent screen and a real ConsentSource (a migration, i18n and mobile) once counsel answers Q15 — Source: plan §Out of Scope.
- Tick events, then snap, push and live events, mobile screen events, PostHog person deletion on erasure, and IP handling — Source: plan §Out of Scope, research §Potential Next Research.

### Discovered during review (new)

- The tests/db role-setup flake on the shared compose Postgres (ct_owner `ALTER ROLE` XX000, `pg_authid` unique violation). It reproduces on main ea24027 and keeps every CoTraining slice's check.mjs from exiting 0 — Reason: found in the validation re-run. Severity: Major for the factory's gate, outside this slice.
- When the transport lands: bound the recorder call, look up the product event safely, and run the default-off negative control (F-m1, F-m3, F-m2) — Reason: review team. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
