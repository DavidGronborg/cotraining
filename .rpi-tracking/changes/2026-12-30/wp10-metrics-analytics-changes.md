<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: implement:wp10-metrics-analytics -->
# Changes: wp10-metrics-analytics (Analytics port, no-op default, PostHog EU adapter switched off)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp10-metrics-analytics-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy` pause applies to the workflow's gates, not to phase pauses inside Implement)

Repository: the external repository `cotraining`, worktree `C:/dev/af-wt/wp10-metrics-analytics`, branch `run/wp10-metrics-analytics`, base `main` ea24027. All paths are relative to the worktree. I ran this unattended and had no `Agent` tool, so I did all the work in my own context. Skill texts were read in the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`): rpi-implement v1.0.4 fc18a1a671ed and rpi-conventions v1.1.13 67c025802547. Both match `SKILLS.lock.json`, and the preloaded rpi-conventions copy has the same header. fabrik-data did not run because there is no schema change.

## Summary

The slice adds an `Analytics` port to `cotraining.app` (`cotraining/app/analytics.py`), with:

- a closed `AnalyticsEvent` set and an `EventProperties` shape that holds only `mode` and `reproof`;
- the `Analytics` and `ConsentSource` Protocols;
- `NoConsentYet`, which always says no;
- `pseudonymise`, an HMAC-SHA256 hex of the user id;
- `AnalyticsRecorder`, which sends nothing without a pseudonym key and consent. It calls the sink off the event loop and never raises.

The adapters are in `cotraining/adapters/analytics/`:

- `NoopAnalytics`, the default;
- `PostHogEuAnalytics`, which builds the capture request for the EU host only, with `$process_person_profile: false`, and hands it to an injected transport. No transport exists, so nothing can send;
- `build_analytics`, which returns the no-op recorder with `NoConsentYet` and reads no environment variable unless it is given a transport. No caller gives one.

`CheckInService` records one product event after each committed manual-loop command: start, end, approve, dispute and rescue. Composition wires `build_analytics(clock, settings)`, which gives the no-op. `services/api/AGENTS.md` gains the boundary, environment and convention text, and `docs/DECISIONS.md` gains its W12b section. The change has no migration, no new dependency, no OpenAPI change, no mobile change and no `/admin` route.

## Changes

### Added

- `services/api/cotraining/app/analytics.py`: the `AnalyticsEvent` enum, `EventProperties` with its `NO_PROPERTIES` default, the `Analytics` and `ConsentSource` Protocols, `NoConsentYet`, `pseudonymise`, and `AnalyticsRecorder` with read-only `sink` and `consent` properties.
- `services/api/cotraining/adapters/analytics/__init__.py`: package docstring.
- `services/api/cotraining/adapters/analytics/noop.py`: `NoopAnalytics`.
- `services/api/cotraining/adapters/analytics/posthog.py`: `POSTHOG_EU_CAPTURE_URL`, `POSTHOG_DISTINCT_ID_MAX_CHARS`, `Transport` and `PostHogEuAnalytics`.
- `services/api/cotraining/adapters/analytics/config.py`: the two environment-variable name constants, and `build_analytics(clock, settings, transport=None)`.
- `services/api/tests/analytics/__init__.py`: empty package marker.
- `services/api/tests/analytics/test_recorder.py`: 11 tests covering consent, the pseudonym key, per-user consent, the off-loop call, a failing sink, a failing consent source, the pseudonym, the property mapping, the field set and the closed event set.
- `services/api/tests/analytics/test_posthog.py`: 5 tests covering the EU URL, the body shape, the property allow-list, the distinct-id limit and the absence of sockets.
- `services/api/tests/analytics/test_config.py`: 5 tests covering selection and the no-environment-read guarantee.
- `services/api/tests/app/test_checkin_analytics.py`: 12 tests, one per committed command variant, plus a refusal, the pseudonym of the actor, a failing sink and the default service without a recorder.

### Modified

- `services/api/cotraining/app/checkin/commands.py`:
  - imports from `cotraining.app.analytics`;
  - a module map `_ANALYTICS_EVENT` and a `MANUAL` properties constant;
  - `CheckInService.__init__` takes `analytics: AnalyticsRecorder | None = None`, and a new `_record` helper uses it;
  - the handlers of `start`, `end` and `dispute` now return `reproof` or the chosen `SessionEventKind` instead of `None`;
  - each of the five commands calls `_record` after `run_command`.
- `services/api/cotraining/composition.py`: one import, and `analytics=build_analytics(clock, settings)` on `CheckInService`.
- `services/api/tests/fakes.py`: imports `threading` and `AnalyticsEvent`; appends `RecordingAnalytics` and `GrantedConsent`.
- `services/api/tests/test_composition.py`: two imports, and `test_default_graph_records_no_analytics`.
- `services/api/tools/scan_allowlist.py`: one `ALLOWED_SITES` entry for `200` in `cotraining/adapters/analytics/posthog.py` (the provider's distinct-id limit, which equals three `Settings` defaults).
- `services/api/AGENTS.md`, in four places:
  - Boundaries: `Analytics` and `ConsentSource` join the `cotraining.app` port list, followed by one sentence;
  - a new `cotraining.adapters.analytics` bullet;
  - the environment section: one paragraph and a two-row table (`COTRAINING_POSTHOG_PROJECT_KEY`, `COTRAINING_ANALYTICS_PSEUDONYM_KEY`);
  - Conventions: an "Analytics" bullet.
- `docs/DECISIONS.md`: a new section "W12b decisions (slice wp10-metrics-analytics, 2026-12-30)" with items 1 to 7, after the W11b section and before "## David's decisions".

### Removed

- None.

## Validation

### Characterisation (before Phase 4)

- `uv run pytest tests/app/test_checkin_commands.py tests/app/test_rescue_commands.py tests/test_composition.py` (from `services/api`): pass, 41 passed. The same suites pass unchanged after Phases 4 and 5. In the focused run they pass alongside the new suites, and `test_composition.py` passes 10 tests, the 9 existing ones plus the new one.

### Phase 1 to 3: port, adapters, unit tests

- `uv run pytest -q tests/analytics`: pass, 21 passed.
- Negative control, Step 3.2: I made `NoConsentYet.has_analytics_consent` return `True`. `test_no_consent_yet_sends_nothing` FAILED, and the file was restored (sha256 equal before and after).
- Negative control, Step 3.3: I changed the URL constant's host to `us.i.posthog.com`. `test_posts_to_the_eu_capture_url_only` FAILED, and the file was restored (sha256 equal).

### Phase 4: manual-loop calls

- `uv run pytest -q tests/app/test_checkin_commands.py tests/app/test_rescue_commands.py`: pass, unchanged.
- `uv run pytest -q tests/app/test_checkin_analytics.py`: pass, 12 passed.
- Negative control, Step 4.5: I removed the `approve` `_record` call. `test_approve_records_verified` FAILED, and the file was restored (sha256 equal).
- The plan says to restore with `git checkout --`. Two of the files are new and untracked, and `commands.py` holds this slice's uncommitted edit, so `git checkout --` would have reverted the slice. Each file was copied to the session scratchpad instead, patched (the patch was checked to have changed the file's hash), tested and copied back, and the hash was compared with the original.

### Phase 5: wiring and docs

- `uv run pytest -q tests/test_composition.py`: pass, 10 passed.
- `git grep -n "W12b decisions (slice wp10-metrics-analytics" docs/DECISIONS.md`: one line (899).

### Phase 6: project-wide validation

- Step 6.1, `uv run pytest -q tests/analytics tests/app/test_checkin_analytics.py tests/app/test_checkin_commands.py tests/app/test_rescue_commands.py tests/test_composition.py tests/test_scan.py tests/test_layout.py`: pass, 141 passed.
- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` and `uv run python -m tools.scan`: all pass ("scan: clean").
- Step 6.2:
  - `git grep -nE "urllib|http\.client|httpx|requests|socket" -- services/api/cotraining/app/analytics.py services/api/cotraining/adapters/analytics` prints nothing (exit 1).
  - `git diff --stat main -- services/api/pyproject.toml services/api/uv.lock services/api/alembic infra scripts/spikes packages/contracts apps` prints nothing.
  - `git grep -n "posthog.com" -- services/api/cotraining` prints only the EU constant.
- Step 6.3, slice staged with `git add -A -- services/api docs/DECISIONS.md` (17 files; staging only, nothing committed), then `node scripts/check.mjs`:
  - Run 1: every step up to and including scan was ok, and pytest passed 2169. The DB tests were skipped because Postgres on 127.0.0.1:4711 was unreachable. The contracts step then FAILED: "openapi-typescript is not installed: run `npm ci`". I ran `npm ci --offline` at the worktree root, as CLAUDE.md's install step says. It used the local cache only and changed no tracked file.
  - Runs 2 and 3: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format and mypy were all ok. pytest FAILED both times, with 12 failed and 35 errors, then 10 failed and 40 errors, all under `tests/db/`. Every failure carries the same error, `setting the password of role ct_owner failed (SQLSTATE XX000)`, raised in the DB fixture's role setup. A Postgres had come up on 4711 between runs 1 and 2, and a different set of DB files failed in each run. A lone `uv run pytest tests/db/test_uow.py` then passed (5 passed). See Blockers.
  - Final result: see "Final check" below.

### Final check

- `node scripts/check.mjs`, run 4 at about 04:26 with the slice staged: exit 1, and only the pytest step failed (34 failed, 2027 passed, 111 errors). All 145 failures and errors are in `tests/db/`; no test outside `tests/db/` failed. Besides the `ct_owner` password error, the log now shows `duplicate key value violates unique constraint "pg_authid_rolname_index"`, which means two sessions were creating the same role on the shared cluster at the same moment.
- Between runs 3 and 4, `uv run pytest -q tests/db` alone was retried in a loop. The 04:20 attempt failed with the same error, and the 04:25 attempt passed in full.
- Every other step of `check.mjs` passed in runs 2, 3 and 4: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format and mypy. Run 1, with Postgres unreachable and the DB tests skipped, passed pytest (2169), scan and every earlier step. Scan, contracts, the mobile steps and the web step did not run after pytest failed in runs 2 to 4. Contracts failed in run 1 only because `npm ci` had not been run; that was fixed before run 2.
- **The gate "`node scripts/check.mjs` exits 0 with the slice staged" has not been shown in one run.** See Blockers.

### Manual verification (pending human)

- The DECISIONS section and the AGENTS.md paragraph say what the code does, and they do not contradict `docs/legal/privacy-policy.en.md` or `docs/STORE-METADATA.md`. How to verify: read the W12b section beside privacy-policy lines 141, 168, 183 and 217 and STORE-METADATA lines 127, 150 and 178. Status: **pending human verification**.
- The consent default and the pseudonym scheme are acceptable. How to verify: David (and counsel, for Q15) reads DECISIONS W12b items 3 and 4, which are the plan's Open Decisions 1 and 2. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `cotraining/app/analytics.py`: `AnalyticsEvent`, `EventProperties` |
| Step 1.2 | `[x]` | same file: the `Analytics` and `ConsentSource` Protocols |
| Step 1.3 | `[x]` | same file: `NoConsentYet`, `pseudonymise` |
| Step 1.4 | `[x]` | same file: `AnalyticsRecorder`; `NO_PROPERTIES` default (B008); `sink` and `consent` properties (Step 5.2's preference) |
| Step 2.1 | `[x]` | `adapters/analytics/__init__.py`, `noop.py` |
| Step 2.2 | `[x]` | `adapters/analytics/posthog.py`; LIT001 reported, so an allow-list entry was added in `tools/scan_allowlist.py` |
| Step 2.3 | `[x]` | `adapters/analytics/config.py` |
| Step 3.1 | `[x]` | `tests/fakes.py`: `RecordingAnalytics`, `GrantedConsent` |
| Step 3.2 | `[x]` | `tests/analytics/__init__.py`, `test_recorder.py`; negative control red |
| Step 3.3 | `[x]` | `tests/analytics/test_posthog.py`; negative control red |
| Step 3.4 | `[x]` | `tests/analytics/test_config.py` |
| Step 4.1 | `[x]` | `commands.py`: `analytics` keyword, `_record`, `_ANALYTICS_EVENT` |
| Step 4.2 | `[x]` | `commands.py` `start` |
| Step 4.3 | `[x]` | `commands.py` `end`, `approve`, `dispute` |
| Step 4.4 | `[x]` | `commands.py` `rescue` |
| Step 4.5 | `[x]` | `tests/app/test_checkin_analytics.py`; negative control red |
| Step 5.1 | `[x]` | `composition.py` |
| Step 5.2 | `[x]` | `tests/test_composition.py::test_default_graph_records_no_analytics` (through the `sink` and `consent` properties) |
| Step 5.3 | `[x]` | `services/api/AGENTS.md` |
| Step 5.4 | `[x]` | `docs/DECISIONS.md` |
| Step 6.1 | `[x]` | 141 passed |
| Step 6.2 | `[x]` | both print nothing |
| Step 6.3 | `[?]` | slice staged; `check.mjs` red only on `tests/db/` because of concurrent use of the shared Postgres on 127.0.0.1:4711 (see Blockers) |
| Step 6.4 | `[x]` | E501 in a docstring, F401 in a test, mypy `func-returns-value` in a test, LIT001 allow-list entry |
| Step 6.5 | `[x]` | nothing beyond minor in the slice's own code; the DB-test environment issue is under Blockers |

## Additional or Deviating Changes

- `CheckInMode` is imported from `cotraining.domain.checkin`, not `cotraining.domain.planned_session`.
  - Reason: that is where it is defined (`domain/checkin.py:40`). The plan's read-only reference cited `planned_session.py:83-90`.
  - Trace: Step 1.1.
- `commands.py` gains a module constant `MANUAL = EventProperties(mode=CheckInMode.MANUAL)` as `_record`'s default. `analytics.py` gains `NO_PROPERTIES`.
  - Reason: ruff `B008` would object to a call in a default argument. The plan allowed a module-level default.
  - Trace: Steps 1.4 and 4.1.
- `services/api/tools/scan_allowlist.py` is touched. It is not in the plan's file list, but the plan names it as conditional.
  - Reason: `tools.scan` reported `LIT001 200 is a settings default` for `POSTHOG_DISTINCT_ID_MAX_CHARS`. The entry's reason says it is the provider's limit, not a rule.
  - Trace: Step 2.2 and Step 6.4.
- `tests/app/test_checkin_analytics.py` subclasses `CheckInWorld` as `AnalyticsWorld` with a `wire(sink)` method that rebuilds `world.checkin` with a recorder. This keeps the shared helpers (`submitted`, `missed_at_day_end`) working on the analytics-wired service.
  - Reason: the plan says "build a `CheckInService` from a `CheckInWorld`'s" collaborators. The helpers call `world.checkin`, so replacing that attribute is the smallest way to reuse them.
  - Trace: Step 4.5.
- `test_config.py` adds a fifth test, `test_with_only_the_project_key_it_stays_noop`.
  - Reason: it covers the other branch of the two-secret rule.
  - Trace: Step 3.4.
- `test_recorder.py` adds `test_event_properties_as_mapping`.
  - Reason: Step 1.1's success criterion needed a test that runs it.
  - Trace: Step 1.1.
- `services/api/AGENTS.md` Boundaries: the existing `cotraining.app` line is modified in place to add `Analytics` and `ConsentSource` to its port list and one sentence. All other AGENTS.md changes are added lines.
  - Reason: the plan asks for both edits on that line. Its Success line ("only added lines") cannot hold for an edit inside an existing list.
  - Trace: Step 5.3.
- The comment on `POSTHOG_DISTINCT_ID_MAX_CHARS` cites "PostHog's capture API reference, read 2026-12-30" in words, not by URL.
  - Reason: a `posthog.com/docs` URL would have printed a second, non-EU host in the plan's Falsifiable Verification `git grep -n "posthog.com"`.
  - Trace: Falsifiable Verification.
- `npm ci --offline` was run at the worktree root.
  - Reason: CLAUDE.md's install step. `check.mjs`'s contracts step needs `openapi-typescript`. It ran offline from the local cache, and `git status` shows no tracked change from it (`node_modules` is ignored).
  - Trace: Step 6.3.

## Blockers

- **`node scripts/check.mjs` did not exit 0, for a reason outside the slice.** The `tests/db/` suite fails intermittently with `setting the password of role ct_owner failed (SQLSTATE XX000)` and `duplicate key value violates unique constraint "pg_authid_rolname_index"`. Both come from the DB fixture's role setup, `ALTER ROLE` and `CREATE ROLE` on the cluster-wide roles of the one compose Postgres at 127.0.0.1:4711.
  - Each run failed a different set of files: run 2 had 12 failed and 35 errors, run 3 had 10 and 40, run 4 had 34 and 111.
  - A lone `tests/db` run passed at 04:25.
  - The slice has no migration and no DB code, and no test outside `tests/db/` failed.
  - The XX000 and `pg_authid` unique-violation errors are what two concurrent runs of the same fixture produce. The likeliest cause is another worktree's DB tests running against the same Postgres at the same time, probably the parallel sibling `wp10-admin-metrics-crash`. CoTraining allows one DB-test run at a time.
  - I could not confirm the other run: the process listing I tried was refused, so I stopped there.
  - Options:
    - (a) Rerun `node scripts/check.mjs` in this worktree, with the slice staged, once no other CoTraining DB-test run is active.
    - (b) Let `/wf-wave` run the two slices' checks one after the other, never at once.
    - (c) Accept the run-4 evidence. I do not recommend this, because the task names exit 0.
  - Recommended: (a), before review.
  - Nothing in the slice needs to change for this. Do not edit the DB fixtures to make it pass.

## Release Summary

- 17 files: 10 added and 7 modified (`commands.py`, `composition.py`, `tests/fakes.py`, `tests/test_composition.py`, `tools/scan_allowlist.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md`); about 965 lines added and 12 changed.
- No migration, no dependency, no OpenAPI or contract change, no mobile change, no infrastructure change and no `/admin` route.
- Nothing is sent. In the default graph the sink is `NoopAnalytics` and consent is `NoConsentYet`. Even with a transport and both secrets, `NoConsentYet` denies.
- Operator notes:
  - Two optional secrets, `COTRAINING_POSTHOG_PROJECT_KEY` and `COTRAINING_ANALYTICS_PSEUDONYM_KEY`, are documented. They are read only when a transport is given, which no build does yet, so nothing needs to be set in Key Vault or on Container Apps now.
  - The transport and the consent store are named follow-ups in DECISIONS W12b item 7, and the transport needs David's approval as the first outbound sender.
- Overlap with the sibling slice `wp10-admin-metrics-crash`: this slice adds blocks to `composition.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md`, `tests/fakes.py` and `tests/test_composition.py`. The union review should expect both slices' blocks in those files.
