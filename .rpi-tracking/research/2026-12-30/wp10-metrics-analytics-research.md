<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: research:wp10-metrics-analytics -->
# Research: wp10-metrics-analytics (Analytics port, no-op default, PostHog EU adapter switched off)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp10-metrics-analytics
**Repo:** cotraining (worktree `C:/dev/af-wt/wp10-metrics-analytics`)
**Date:** 2026-12-30

CoTraining WP10, AC-10.2 (part), pulled forward before the WP4 gate by cotraining-D10 (`delivery/cotraining/decisions/2026-12-30-1.md` in the platform) with the PostHog EU adapter switched off. The task is an `Analytics` port, a no-op default, a PostHog EU adapter that does nothing unless configured, and the product events of the existing manual check-in loop. No `/admin` route (sibling slice `wp10-admin-metrics-crash` owns `/admin/metrics`). Verification command: `node scripts/check.mjs` (CLAUDE.md "Commands"; the repo has its own CLAUDE.md, so the platform's commands are not used). Source documents: `delivery/cotraining/SPEC.md`, `design/ARCHITECTURE.md`, `design/PATTERNS.md`, `DATA-MAP.md`, `DPIA.md`, `RETENTION.md`, `SUB-PROCESSORS.md` in the platform repo `C:/dev/AgentFabrikken/AgentFabrikken` (cited as `platform:`).

## Scope and Success Criteria

- Scope in: the `Analytics` port (ARCHITECTURE 2.2 names it among the `cotraining.app` ports); a no-op adapter as the default; a PostHog EU adapter that is inert unless fully configured; a pseudonymiser; a consent gate that defaults to deny; analytics calls after the commit of the five manual-loop commands (start, end, approve, dispute, rescue); the slice's DECISIONS section and the `services/api/AGENTS.md` paragraph.
- Scope out: any `/admin` route; crash reporting (provider not chosen, Q-P8); snap, push and live events (named follow-ups, D6/D10); the mobile app (screen events need the consent screen, which is a UI decision); a consent store or screen (needs a migration and counsel's answer, Q15); a PostHog deletion call on erasure; any network transport.
- Assumptions (nobody can be asked; each is also in the result):
  1. Product events are emitted by the API/app layer from `CheckInService`, not by the mobile app. SPEC AC-10.2 says only "product events carry a pseudonymised user id and no media"; it names no event list. Event names are chosen here (closed set).
  2. Consent for analytics is unresolved in the spec (DATA-MAP:36 "OPEN: consent likely, ePrivacy (Q-P8)"; DPIA M21 "consent screen before PostHog events"). The safe reading is deny by default: nothing leaves until a consent source says yes, and none exists yet.
  3. "The existing HTTP client" does not exist at runtime (see Evidence), so the PostHog adapter is built over an injected transport callable and no network transport is wired.
- Success criteria for this research:
  - the planner can list every file without re-investigating the ports, the composition seam, the guards (`tools/scan.py`, `tests/test_composition.py`) or the PostHog request shape;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp10-metrics-analytics --term "Analytics port" --term posthog --term NoopAnalytics --repo C:/dev/af-wt/wp10-metrics-analytics` exited 1 with 80 hits: 1 pickaxe (c1bedd2, wp10-runbook-release-config, docs only: STORE-METADATA/RUNBOOK; related, not the same change), 5 HEAD files and 74 worktree files, every one a `.rpi-tracking` research, plan or changes note from wp9-policy-drafts or wp10-runbook-release-config that mentions PostHog or "Analytics port is W16" (related, unrelated to code). No branch or commit adds an Analytics port; `git -C C:/dev/cotraining branch -a --list '*analytics*'` shows only this slice's own branch; `git grep -i analytics -- services/api/cotraining apps/mobile/src apps/mobile/app` at HEAD returns nothing. No other open worktree (16 listed) holds code for it.
- Task kind: change - STAGE-INPUT `taskKind` is `change`; it adds a port to the existing check-in service.
- Premise: CONFIRMED - (1) the manual loop exists: `services/api/cotraining/app/checkin/commands.py:315-350` (`start`), `:352`, `:405`, `:453`, `:498-536` (`end`, `approve`, `dispute`, `rescue`), each through `run_command(...)`; (2) no Analytics port exists today: `services/api/cotraining/app/ports.py` class list (lines 26-1222) has no `Analytics`, and `git grep -i analytics services/api/cotraining` is empty; (3) the port is part of the accepted architecture: `platform:delivery/cotraining/design/ARCHITECTURE.md:79`, `design/PATTERNS.md:112`; (4) no runtime HTTP client: `services/api/pyproject.toml:6-16` lists no HTTP library (`httpx2` is in the dev group at line 21), and the only outbound fetch is PyJWT's `PyJWKClient` (`cotraining/adapters/auth/providers.py:63`); (5) the sibling owns `/admin/metrics`: `platform:delivery/cotraining/build/WAVE-PLAN.md:191`.

## Research Questions

1. Where do the port and its adapters belong, and what convention do existing ports follow?
2. Which events does AC-10.2 need from the manual loop, and where is the emission point that cannot emit for a rolled-back command?
3. What does "pseudonymised user id" mean in the spec, and how is it derived without a new table?
4. What does the spec say about consent, and what is the safe default?
5. Is there an HTTP client the adapter may use, and what is the PostHog EU request shape?
6. Which repository guards constrain the change (scan, composition, layout, OpenAPI, check.mjs)?
7. Is a migration needed?

## Selected Approach

**A port in `cotraining.app`, a deny-by-default recorder, a no-op adapter wired by default, and an inert PostHog adapter over an injected transport; the recorder is called by `CheckInService` after the command commits.**

**Rationale:** ARCHITECTURE:79 puts `Analytics` among the app-layer ports and PATTERNS:112 says product analytics go "through the `Analytics` port only: pseudonymised user id, event names, no media, no chat text". Ports in this repo are `Protocol`s in `cotraining/app/ports.py` with adapters under `cotraining/adapters/` and fakes in `tests/fakes.py` (ports.py:26, 474-481; fakes.py:1). The repository has no runtime HTTP client, so the adapter is built to the point where it produces the exact PostHog request and hands it to an injected `post(url, body)` callable; the real transport is a named follow-up. A recorder that checks a `ConsentSource` (default: no consent) before any call means that even a configured adapter sends nothing until consent exists, which the spec does not yet decide.

**Pattern reference:** `cotraining/adapters/auth/email_logging.py` (a default adapter that does the safe thing, wired in `composition.py:118`), `cotraining/adapters/blobs.py` (`NoBlobsYet`, wired in `composition.py:134`), `cotraining/adapters/auth/config.py:12-30` (env names as constants, read lazily), and the optional-collaborator wiring of `PlanningLiveSessions` (`composition.py:124-130`).

**Implementation impact (preview, not a plan; the plan lists every file):**

- `services/api/cotraining/app/analytics.py` (new): `AnalyticsEvent` (a closed `StrEnum`), `Analytics` (Protocol: `capture(event, distinct_id, properties)`), `ConsentSource` (Protocol: `has_analytics_consent(user_id) -> bool`), `NoConsentYet`, `AnalyticsRecorder` (consent check, pseudonymise, property allow-list, never raises into the command), `pseudonymise(key, user_id)` (HMAC-SHA256 hex).
- `services/api/cotraining/adapters/analytics/` (new package): `noop.py` (`NoopAnalytics`), `posthog.py` (`PostHogEuAnalytics`: fixed EU host constant, builds the single-event body, calls the injected transport, swallows and counts transport errors), `config.py` (env names, `build_analytics()` returning the no-op unless the project key, the pseudonym key and a transport are all present).
- `services/api/cotraining/app/checkin/commands.py`: `CheckInService.__init__` gains an optional `analytics: AnalyticsRecorder | None = None`; each of the five commands records one product event after `run_command` returns.
- `services/api/cotraining/composition.py`: `build_container` passes the recorder; importing the module still reads no environment variable and opens no socket.
- `services/api/tests/fakes.py`: a `RecordingAnalytics` fake; new tests under `services/api/tests/analytics/` and `services/api/tests/app/` (a plan item decides the exact names).
- `services/api/AGENTS.md` (new paragraph and port list) and `docs/DECISIONS.md` (the slice's section, "W12b decisions (slice wp10-metrics-analytics, 2026-12-30)").
- No migration, no OpenAPI change, no dependency (`pyproject.toml` and `uv.lock` untouched), no mobile change.

## Evidence

### Codebase

- `services/api/cotraining/app/ports.py:26-45` - `Clock`, `RandomSource` and `UnitOfWork` are `Protocol`s; the module docstring (lines 1-6) says adapters implement ports and tests use fakes. No `Analytics` class exists in the list at ports.py:26-1222.
- `services/api/cotraining/app/events.py:117-143` - `run_command` opens the unit of work, calls the handler, appends the one event, projects, commits; on any exception it rolls back and re-raises. It returns `(result, seq)` only, so analytics must be called by the caller after it returns, which is exactly "after commit".
- `services/api/cotraining/app/checkin/commands.py:315-350` - `start`: `await run_command(...)` then `return await self._planning.session(...)`. The handler sets `check_in_mode=MANUAL`, `snap_count=0` and the event kind `SESSION_STARTED` with `reproof` (lines 326-346). `end` (352), `approve` (405), `dispute` (453) and `rescue` (498-536) have the same shape. `end` can write `SESSION_SUBMITTED` or, when late, `SESSION_MISSED` (lines 384-393), so the recorder needs the event kind the handler chose: the handler can store it in a local and the method reads it after `run_command`.
- `services/api/cotraining/app/checkin/commands.py:276-292` - `CheckInService.__init__` takes keyword-only collaborators; adding one with a default keeps every existing test that builds it (`tests/app/checkin_support.py:31-37`) unchanged.
- `services/api/cotraining/domain/planned_session.py:83-90` - the `SessionEventKind` values (`session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`, `session_rescued`); `RESCUE_CLAIMED` is a separate constant imported from `app/checkin/rescue.py` (commands.py:35-41).
- `services/api/cotraining/composition.py:98-186` - `build_container` builds the services with `clock`, `ids`, `settings`; the module docstring (lines 1-10) and `tests/test_composition.py:28-93` require that importing reads no env var and opens no socket, so any new env read happens inside `build_*`, never at import.
- `services/api/cotraining/adapters/auth/config.py:12-30,47-52` - the pattern for env names (constants, `os.environ.get` in functions, secrets from Key Vault, "never a file, never a literal"); a short value is refused (`signing_key_min_bytes`).
- `services/api/cotraining/adapters/auth/providers.py:63` and `services/api/pyproject.toml:6-16,21` - the only outbound HTTP at runtime is `jwt.PyJWKClient`; `httpx2` is a dev dependency. There is no application HTTP client.
- `services/api/tools/scan.py:20-47,195-197` - the domain may not import clock or random modules (`CR001`..`CR003`), and a numeric literal equal to a `Settings` default is `LIT001` outside `settings.py`. The new code lives outside `cotraining/domain`, but any timeout or batch size should be a `Settings` field or a named non-colliding constant.
- `services/api/AGENTS.md` (Boundaries) - "`cotraining.app`: command handlers and the ports ..." and "D6: no camera, upload, queue consumption, push or WebSocket code ... The outbox and the `PushSender` port are not push I/O; ... any HTTP client is." The same rule applies to analytics: a port and a no-op are not network I/O, a real sender is.
- `services/api/tests/fakes.py:1` - "Test-only fakes for the application ports. Never imported by `cotraining`."; `FixedClock` and `SettableClock` live there (lines 52-75), so a `RecordingAnalytics` fits.
- `services/api/tests/test_layout.py:30-52` - layout test requires an `AGENTS.md` in each listed package dir; a new `cotraining/adapters/analytics/` package is a sub-package of `adapters` and needs none, but `services/api/AGENTS.md` must describe it (convention at DECISIONS W-sections).
- `docs/DECISIONS.md:832,891` - each slice adds a section titled "W<N> decisions (slice <slug>, <date>)"; "Taken unattended on the plan's recommendations; David may override any" is the standing wording for unattended choices.
- `docs/legal/privacy-policy.en.md:141,168,183,217` - analytics is listed as "OPEN: consent likely (Q15)", PostHog Cloud EU (Frankfurt), "Pending; needs a consent screen", retention 12 months PROPOSED. The slice must not contradict these drafts and does not edit them (counsel's drafts).
- `docs/STORE-METADATA.md:127,150,178` - store answers say analytics is "Not collected" in this build and "When analytics lands (W16)". With the adapter off and no consent source, the build still collects nothing, so those answers stay true; the DECISIONS section should say so.

### External

- WebFetch: https://posthog.com/docs/api/capture - EU Cloud host `https://eu.i.posthog.com`, POST only; single event path `/i/v0/e/` with required `api_key`, `event`, `distinct_id` and optional `properties` and `timestamp` (ISO 8601); batch path `/batch/` with `api_key` and a `batch` array; `distinct_id` is limited to 200 characters; `"$process_person_profile": false` in `properties` stores the event without a person profile (verified 2026-12-30). A pseudonymous per-user id is still personal data (DATA-MAP:36), so this flag reduces what PostHog stores but does not replace consent.
- Not verified today, so not claimed: PostHog's IP handling for server-side events and its person-deletion API (needed for RETENTION.md:25 "deleted on user deletion by the provider's delete API"). Both are named follow-ups.

### Conventions Observed

- A port is a `Protocol` in `app/ports.py` or a feature module, an adapter is under `cotraining/adapters/`, a fake is in `tests/fakes.py` - `ports.py:474-481` (`PushSender`), `adapters/blobs.py` (`NoBlobsYet`), `adapters/auth/email_logging.py`.
- A default adapter that does nothing is wired in `composition.py` until the real one is allowed - `NoBlobsYet` (composition.py:134), `PushSender` absent until the WP4 gate (composition.py:204-209).
- Events carry ids and enums, never names or free text - `app/events.py:51-56` (the `NewEvent` docstring), `commands.py:22-24`. The analytics properties follow the same rule.
- Env names are module constants and are read inside functions - `adapters/auth/config.py:12-30`.
- The slice's own `AGENTS.md` paragraph and DECISIONS section ship with the code (CLAUDE.md "Rules"; non-negotiable 7 of the platform).
- Test data is synthetic: `user-synthetic-a`, `user-synthetic-b` (`tests/app/checkin_support.py:1-8`).

## Alternatives Evaluated

### Alternative A: Call the recorder inside `run_command`

- Summary: add an after-commit hook to `run_command` so every command's event is mirrored to analytics.
- Pros: one place; covers every future command.
- Cons: changes the one transaction helper every command uses (`events.py:117`); needs a mapping from every event type to an analytics event; would emit for pacts, identity and erasure events, which the spec does not ask for in this slice.
- Rejected because: AC-10.2 here is limited to the manual loop (task); `run_command` is the AC-X2 seam and `tests/app/test_events.py` guards it. A service-level call keeps the change to one file's constructor.

### Alternative B: A real PostHog transport over `urllib.request`

- Summary: ship a stdlib `urllib` POST so the adapter can send when configured.
- Pros: the adapter is complete; stdlib, no new dependency.
- Cons: it is the first outbound HTTP sender in the API, a network path that runs when configured; the repo's rule treats "any HTTP client" as I/O to be gated (`services/api/AGENTS.md` D6 line); the task forbids network calls to PostHog in default paths and tests; consent and the transfer basis are open (Q15).
- Rejected because: the task says to use an existing client or else build the port and no-op and name the adapter as a follow-up; there is none (Evidence). The injected-transport design delivers everything except the wire.

### Alternative C: Port plus no-op only, no PostHog adapter at all

- Summary: the strictest reading of the task's fallback.
- Pros: smallest diff.
- Cons: D10 explicitly asks for "the PostHog EU adapter switched off", and the request shape, the EU-host rule and the no-personal-data property allow-list are the testable parts of AC-10.2.
- Rejected because: the adapter without a transport carries no network risk, and writing it now lets a later slice add only the transport.

### Alternative D: Emit from the mobile app

- Summary: add an analytics client in `apps/mobile`.
- Pros: screen events and funnels (BRIEF:392 "PostHog covers funnels and screen flow").
- Cons: needs the consent screen (DPIA M21), a native or JS SDK dependency (no network, no new dependency here), and `apps/mobile/AGENTS.md` locks new I/O.
- Rejected because: out of scope and blocked by the open consent decision; recorded as a follow-up.

## Open Decisions for the User

- **Analytics consent (VERIFY, David and counsel).** DATA-MAP:36 and DPIA M21 say a consent screen is needed before PostHog events; Q15 is unanswered. Recommendation: this slice ships deny-by-default (`NoConsentYet`), so nothing is sent even when the adapter is configured; the consent store (a column or table, so a migration), the screen and the real `ConsentSource` are one follow-up slice, taken after counsel answers Q15. Alternative: treat the beta pairs' sign-up as consent (not recommended: the policy drafts call the basis OPEN).
- **Pseudonym key and rotation (VERIFY, David).** Recommendation: `HMAC-SHA256(key, user_id)` hex with the key from `COTRAINING_ANALYTICS_PSEUDONYM_KEY` (Key Vault hosted, never a file); no key means no analytics. Rotating the key breaks the funnel history, and erasure (DATA-MAP/RETENTION:25) can recompute the id only while the key is kept; the PostHog delete call is a follow-up. Alternative: a random per-user id stored in a new column (needs a migration; rejected for this slice).
- **PostHog transport (follow-up, David).** Recommendation: a later slice adds a stdlib `urllib` transport behind the same callable, after the consent decision; it needs David's approval as the first outbound sender (the D6 HTTP-client line). The project key is David's hand step (Key Vault `COTRAINING_POSTHOG_PROJECT_KEY`), never in the repo.
- **Event names.** Recommendation: a closed set mirroring the manual loop, `session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`, `rescue_claimed`, with the properties `mode` (the check-in mode enum) and `reproof` (bool) only. No pact id, no session id, no label, no dispute text, no partner id. David can add properties; any id-like property is a new personal-data decision under AC-X12.
- **Person profiles.** Recommendation: send `"$process_person_profile": false` so PostHog stores no person profile for these server events (verified in the capture docs). Alternative: allow profiles for retention analysis (a David and counsel call, not made here).

## Potential Next Research

- Consent store and screen (migration, i18n copy, mobile) - Reason: DPIA M21, Q-P8/Q15. Reference: `platform:delivery/cotraining/DPIA.md:85`, `DATA-MAP.md:36`.
- PostHog transport and deletion call on erasure - Reason: RETENTION.md:25 requires deletion with the user; PostHog's person-deletion API and IP handling were not verified. Reference: `platform:delivery/cotraining/RETENTION.md:25`.
- Snap, push and live product events - Reason: they depend on WP4 (D6). Reference: `platform:delivery/cotraining/decisions/2026-12-30-1.md`.
- `/admin/metrics` reading `domain_events` for the first five Brief metrics - Reason: owned by sibling slice `wp10-admin-metrics-crash`; this slice leaves its tables and the Metrics table untouched. Reference: `platform:delivery/cotraining/BRIEF.md:392`, `build/WAVE-PLAN.md:191`.
- Mobile screen events behind the consent screen - Reason: BRIEF:392 "PostHog covers funnels and screen flow". Reference: `platform:delivery/cotraining/design/PATTERNS.md:112`.
