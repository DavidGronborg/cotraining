<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: plan:wp10-metrics-analytics -->
# Implementation Plan: wp10-metrics-analytics (Analytics port, no-op default, PostHog EU adapter switched off)

**Research:** `.rpi-tracking/research/2026-12-30/wp10-metrics-analytics-research.md`
**Date:** 2026-12-30
**Task kind:** change - adds an `Analytics` port and its callers to the existing check-in service (STAGE-INPUT `taskKind`, research Start Gates)
Recurrence verdict: DOWN - the class "product analytics that carry personal data or leave without consent" goes down because a closed event enum, a typed property dataclass with no free-form field, HMAC pseudonymisation and a deny-by-default consent gate are enforced by tests that fail any new id-like property or any send without consent

Repository: the external repository `cotraining`, worktree `C:/dev/af-wt/wp10-metrics-analytics`, branch `run/wp10-metrics-analytics`, base `main` ea24027. Its rules are its own `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` (Repeat threshold: 3, CLAUDE.md:85). Verification is that repository's `node scripts/check.mjs`, never the platform's chain.

Running unattended: nobody could be asked; every assumption is logged under Open Decisions and in the result. No `Agent` tool was available, so the planner read the code itself (the research's citations were spot-checked: `commands.py:276-536`, `composition.py:98-186`, `tests/test_composition.py:28-93`, `services/api/AGENTS.md` Boundaries and Conventions, `tools/scan.py:20-47`, `tests/test_settings.py`).

## Overview

Add an `Analytics` port in `cotraining.app` with a deny-by-default `AnalyticsRecorder`, a no-op adapter wired by default, an inert PostHog EU adapter over an injected transport (no network transport is written), and one product event after the commit of each of the five manual-loop commands of `CheckInService`.

## Objectives

### User Requirements

- "an Analytics port with a no-op adapter as the default and a PostHog EU adapter that is switched off unless configured (no key in the repo, EU host only, no personal data in event properties: pseudonymous ids only ... consent per the spec, VERIFY where unclear)" — Source: STAGE-INPUT `task`; cotraining-D10 (`delivery/cotraining/decisions/2026-12-30-1.md`, platform)
- "Emit the product events AC-10.2 needs from the existing manual loop at the API or app layer the spec names; snap, push and live events are named follow-ups." — Source: STAGE-INPUT `task`; SPEC AC-10.2 "product events carry a pseudonymised user id and no media"
- "No /admin route here (wp10-admin-metrics-crash runs in parallel and owns /admin/metrics)." — Source: STAGE-INPUT `task`
- "If the PostHog adapter would need a new dependency, implement it over the existing HTTP client if there is one, otherwise build the port and the no-op only and name the adapter as a follow-up." — Source: STAGE-INPUT `task`; research Evidence: there is no runtime HTTP client (`services/api/pyproject.toml:6-16`)
- "Add the slice's own DECISIONS section." — Source: STAGE-INPUT `task`
- "Migrations: none expected"; "No new dependency"; D6 bounds (no network call to PostHog or any third party in default paths or tests; synthetic data only; no secrets or keys) — Source: STAGE-INPUT `task`
- "node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT `task`

### Derived Objectives

- The recorder sends nothing unless consent says yes; the only `ConsentSource` in this slice, `NoConsentYet`, always says no — Derived from: research Assumption 2, Open Decision "Analytics consent"; DATA-MAP:36, DPIA M21
- The distinct id is `HMAC-SHA256(pseudonym key, str(user_id))` hex; no key means no analytics — Derived from: research Open Decision "Pseudonym key and rotation"; PATTERNS:112
- The PostHog adapter is built to the exact request (EU host constant `https://eu.i.posthog.com/i/v0/e/`, body `api_key`, `event`, `distinct_id`, `properties` with `"$process_person_profile": false`, `timestamp`) and hands it to an injected `post(url, body)` callable; no transport exists, so the production graph can never build it — Derived from: research Selected Approach, Alternative B and C, External (PostHog capture docs)
- Analytics never fails or slows a command: it runs after `run_command` returns, off the event loop (`asyncio.to_thread`), and any exception from the sink or consent source is logged by type name and swallowed — Derived from: research Evidence `events.py:117-143`; `services/api/AGENTS.md` Conventions "A port call that may block on the network runs off the event loop"
- Importing `cotraining.composition` still reads no environment variable and opens no socket; the default graph reads no new environment variable either — Derived from: research Evidence `composition.py:1-10`, `tests/test_composition.py:28-93`
- `services/api/AGENTS.md` and `docs/DECISIONS.md` ship with the code — Derived from: research Conventions Observed; platform non-negotiable 7

## Root Cause and Fix

N/A - this is a change, not a bug: no defect is being removed.

## Context

### Files this plan touches

All paths are relative to the worktree `C:/dev/af-wt/wp10-metrics-analytics`.

Added:

- `services/api/cotraining/app/analytics.py` — add: `AnalyticsEvent` (closed `StrEnum`), `EventProperties` (frozen dataclass), `Analytics` and `ConsentSource` (Protocols), `NoConsentYet`, `pseudonymise`, `AnalyticsRecorder`
- `services/api/cotraining/adapters/analytics/__init__.py` — add: package docstring only
- `services/api/cotraining/adapters/analytics/noop.py` — add: `NoopAnalytics`
- `services/api/cotraining/adapters/analytics/posthog.py` — add: `POSTHOG_EU_CAPTURE_URL`, `Transport` type, `PostHogEuAnalytics`
- `services/api/cotraining/adapters/analytics/config.py` — add: env name constants, `build_analytics(clock, settings, transport=None)`
- `services/api/tests/analytics/__init__.py` — add: empty package marker (as `tests/auth/__init__.py`)
- `services/api/tests/analytics/test_recorder.py` — add: recorder, consent, pseudonym and thread tests
- `services/api/tests/analytics/test_posthog.py` — add: request-shape and no-personal-data tests on a recording transport
- `services/api/tests/analytics/test_config.py` — add: `build_analytics` selection and no-env-read tests
- `services/api/tests/app/test_checkin_analytics.py` — add: one event per committed manual-loop command, none for a refusal

Modified:

- `services/api/cotraining/app/checkin/commands.py` — modify: `CheckInService.__init__` (lines 279-292) gains `analytics: AnalyticsRecorder | None = None`; `start`, `end`, `approve`, `dispute`, `rescue` (lines 315-536) record after `run_command`
- `services/api/cotraining/composition.py` — modify: `build_container` (lines 98-186) passes `analytics=build_analytics(clock, settings)` to `CheckInService`; one import
- `services/api/tests/fakes.py` — modify: append `RecordingAnalytics` and `GrantedConsent`
- `services/api/tests/test_composition.py` — modify: append one test that the configured graph's check-in recorder is the no-op with `NoConsentYet`
- `services/api/AGENTS.md` — modify: Boundaries (`cotraining.app` port list, a `cotraining.adapters.analytics` bullet), the environment table (two rows), Conventions (an "Analytics" bullet)
- `docs/DECISIONS.md` — modify: new section "W12b decisions (slice wp10-metrics-analytics, 2026-12-30)" after the W11b section (line 891) and before "## David's decisions" (line 899)

Read-only references:

- `services/api/cotraining/app/events.py:117-143` (`run_command`), `services/api/cotraining/app/ports.py` (Protocol convention, `Clock`), `services/api/cotraining/domain/planned_session.py:83-90` (`SessionEventKind`, `CheckInMode`), `services/api/cotraining/app/checkin/rescue.py:42` (`RESCUE_CLAIMED`)
- `services/api/cotraining/adapters/auth/config.py:12-30,60-70` (env-name constants, key length check against `settings.signing_key_min_bytes`), `services/api/cotraining/adapters/blobs.py` (`NoBlobsYet`)
- `services/api/tests/app/checkin_support.py` (`CheckInWorld`, synthetic users), `services/api/tests/app/test_checkin_commands.py` (fixtures `world`, `pair`, `ready`; helpers `first_session`, `locked_week`, `submitted`), `services/api/tests/auth/test_config.py` (env test pattern)
- `services/api/tools/scan.py`, `services/api/tools/scan_allowlist.py`, `services/api/tests/test_layout.py`, `services/api/tests/test_settings.py` (no new `Settings` field: the settings list is pinned to BRIEF/SPEC/TECH-SPEC)
- `docs/legal/privacy-policy.en.md:141,168,183,217`, `docs/STORE-METADATA.md:127,150,178` (not edited; must stay true)
- `scripts/check.mjs` (the verification entry point)

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (repository root) — every change; `node scripts/check.mjs` is the one verification command
- `services/api/AGENTS.md` Boundaries — ports in `cotraining.app`, adapters under `cotraining.adapters`, fakes in `tests/fakes.py`; D6: "any HTTP client is" push-class I/O, so no transport is written
- `services/api/AGENTS.md` Conventions — the scan (no number literal equal to a `Settings` default outside `settings.py`; numbers come from `Settings`), "Identity tests build every key and token at test time" (never a string literal of 8+ characters assigned to a name containing `token`, `secret` or `password`), "A port call that may block on the network runs off the event loop" with a test proving another thread, fixtures use synthetic names only
- `docs/DECISIONS.md` — section title "W<N> decisions (slice <slug>, <date>)" and "Taken unattended on the plan's recommendations; David may override any"
- `services/api/cotraining/adapters/auth/config.py` — env names are module constants, read only inside functions; secrets come from Key Vault, "never a file, never a literal"

### External dependencies

- None added. Python standard library only: `hmac`, `hashlib`, `json`, `asyncio`, `logging`, `enum.StrEnum`, `dataclasses`. `pyproject.toml` and `uv.lock` stay unchanged.
- PostHog capture API (not called): EU host `https://eu.i.posthog.com`, path `/i/v0/e/`, fields `api_key`, `event`, `distinct_id`, `properties`, `timestamp`; `distinct_id` at most 200 characters; `"$process_person_profile": false` — https://posthog.com/docs/api/capture (research External, verified 2026-12-30).

## Adjacent Code

- `services/api/cotraining/app/events.py:117-143` (`run_command`) — writes the one domain event and commits; unchanged (research Alternative A rejected). Analytics is called by the caller after it returns, so a rolled-back command records nothing.
- `services/api/cotraining/app/checkin/tick.py` (`CheckInTick`) — writes the tick's auto-end, verify-timeout and missed events for the same sessions; unchanged: the task names the manual loop's commands, and tick events are machine transitions, not user actions. Named follow-up.
- `services/api/cotraining/app/planning/`, `app/pact/`, `app/identity/`, `app/erasure/` — other commands with domain events; unchanged (scope is the manual loop).
- `services/api/tests/app/checkin_support.py:31-37` — builds `CheckInService` without `analytics`; unchanged, because the new keyword defaults to `None` (no recorder, nothing recorded). The new test builds its own service from the world's collaborators.
- `services/api/cotraining/adapters/auth/config.py:66` — the HS256 key length check reads `settings.signing_key_min_bytes`; the pseudonym key reuses that field (same HMAC-SHA256 primitive), so no new `Settings` field and no `LIT001` literal.
- `services/api/cotraining/app/erasure/` and `docs/DECISIONS.md:848` — erasure already names "the analytics provider's delete call" as a follow-up; unchanged, since nothing is sent and nothing is stored locally by this slice.
- Sibling slice `wp10-admin-metrics-crash` (worktree `C:/dev/af-wt/wp10-admin-metrics-crash`, same base) — owns `/admin/metrics` and may touch `composition.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md`, `tests/fakes.py` and `tests/test_composition.py`. This plan adds blocks to those files and changes no line the sibling needs; the overlap is listed in `editedFiles` so `/wf-wave` serialises or the union review sees it.

## Simplest Version Considered

The smallest change that meets the task's fallback is the port, the no-op adapter and the five calls (research Alternative C). This plan adds three things to it, each a requirement: (1) the PostHog EU adapter as a request builder over an injected transport, because cotraining-D10 asks for "the PostHog EU adapter switched off" and the EU-host and no-personal-data rules are only testable on a real request shape; it opens no socket, because no transport is written; (2) the consent gate (`ConsentSource`, `NoConsentYet`), because the spec leaves consent open (DATA-MAP:36, DPIA M21) and the task says "consent per the spec, VERIFY where unclear", so deny is the only safe default; (3) the pseudonymiser, because AC-10.2 requires a pseudonymised user id. A consent store, a screen and a real transport are left out (Out of Scope).

## Implementation Checklist

### [ ] Phase 1: The port and the recorder

<!-- parallelizable: false -->

- [ ] Step 1.1: Create `services/api/cotraining/app/analytics.py` with a module docstring citing ARCHITECTURE 2.2, PATTERNS:112, AC-10.2 and this slice; `AnalyticsEvent(StrEnum)` with exactly `SESSION_STARTED = "session_started"`, `SESSION_SUBMITTED = "session_submitted"`, `SESSION_VERIFIED = "session_verified"`, `SESSION_DISPUTED = "session_disputed"`, `SESSION_MISSED = "session_missed"`, `RESCUE_CLAIMED = "rescue_claimed"`; and `EventProperties`, a `@dataclass(frozen=True, slots=True)` with only `mode: CheckInMode | None = None` and `reproof: bool | None = None` and a method `as_mapping() -> dict[str, str | bool]` that leaves out `None` fields and writes `mode` as its `.value`.
  - Why: research Open Decision "Event names" (closed set; properties `mode` and `reproof` only); user requirement "no personal data in event properties"
  - Success: the module imports; `EventProperties(mode=CheckInMode.MANUAL, reproof=True).as_mapping() == {"mode": "manual", "reproof": True}`; `EventProperties().as_mapping() == {}`
  - Validation: `uv run pytest tests/analytics/test_recorder.py` (from `services/api`, after Step 3.1)
- [ ] Step 1.2: In the same file add `class Analytics(Protocol)` with one sync method `capture(self, event: AnalyticsEvent, distinct_id: str, properties: Mapping[str, str | bool], at: datetime) -> None` (docstring: "may block on the network; the recorder calls it off the event loop"), and `class ConsentSource(Protocol)` with `async def has_analytics_consent(self, user_id: UUID) -> bool`.
  - Why: research Selected Approach; ports are `Protocol`s (`app/ports.py:26-45`)
  - Success: both Protocols exist; `mypy`/type step of `scripts/check.mjs` passes
  - Validation: `node scripts/check.mjs` (types step)
- [ ] Step 1.3: In the same file add `class NoConsentYet` whose `has_analytics_consent` always returns `False` (docstring: Q15/Q-P8 open, DPIA M21; the real source is the consent-store follow-up), and `def pseudonymise(key: bytes, user_id: UUID) -> str` returning `hmac.new(key, str(user_id).encode(), hashlib.sha256).hexdigest()`.
  - Why: research Open Decisions "Analytics consent" and "Pseudonym key and rotation"
  - Success: `NoConsentYet().has_analytics_consent(any)` is `False`; `pseudonymise` is deterministic for one key, differs across keys, is 64 hex characters and does not contain `str(user_id)`
  - Validation: `uv run pytest tests/analytics/test_recorder.py`
- [ ] Step 1.4: In the same file add `class AnalyticsRecorder` with keyword-only `__init__(self, *, sink: Analytics, consent: ConsentSource, pseudonym_key: bytes | None, clock: Clock)` and `async def record(self, event: AnalyticsEvent, user_id: UUID, properties: EventProperties = EventProperties()) -> None` that, in order: returns when `pseudonym_key is None`; awaits `consent.has_analytics_consent(user_id)` and returns unless it is `True`; computes `pseudonymise(...)`; reads `clock.now()`; runs `await asyncio.to_thread(sink.capture, event, distinct_id, properties.as_mapping(), at)`. The whole body is inside `try/except Exception as exc:` that logs `_log.warning("analytics dropped: %s", type(exc).__name__)` and returns (comment: "analytics never fails a command"; never log the user id, the distinct id or the properties). Use a module-level default instance for the `properties` default, not a call in the signature, if ruff `B008` objects.
  - Why: derived objectives "sends nothing unless consent says yes", "never fails or slows a command"; `services/api/AGENTS.md` "A port call that may block on the network runs off the event loop"
  - Success: with `NoConsentYet` or no key the sink is never called; with `GrantedConsent` it is called once, on a thread other than the test's; a raising sink or consent source makes `record` return `None` and logs only the exception's type name
  - Validation: `uv run pytest tests/analytics/test_recorder.py`

### [ ] Phase 2: The adapters

<!-- parallelizable: false -->

- [ ] Step 2.1: Create `services/api/cotraining/adapters/analytics/__init__.py` (docstring: the analytics adapters; nothing here opens a socket; the transport is a follow-up) and `services/api/cotraining/adapters/analytics/noop.py` with `class NoopAnalytics` whose `capture` does nothing (docstring: the default, as `NoBlobsYet`).
  - Why: research Selected Approach, pattern `adapters/blobs.py`
  - Success: `NoopAnalytics().capture(...)` returns `None` and has no side effect
  - Validation: `uv run pytest tests/analytics/test_config.py`
- [ ] Step 2.2: Create `services/api/cotraining/adapters/analytics/posthog.py` with `POSTHOG_EU_CAPTURE_URL = "https://eu.i.posthog.com/i/v0/e/"` (the only host; no host variable exists), `Transport = Callable[[str, bytes], None]`, and `class PostHogEuAnalytics` with `__init__(self, *, project_key: str, transport: Transport)` and `capture(...)` that builds `{"api_key": project_key, "event": event.value, "distinct_id": distinct_id, "properties": {**properties, "$process_person_profile": False}, "timestamp": at.isoformat()}`, serialises it with `json.dumps(..., separators=(",", ":")).encode()` and calls `transport(POSTHOG_EU_CAPTURE_URL, body)`. It refuses (raises `ValueError`) a `distinct_id` longer than the API's 200-character limit; name that number as a module constant `POSTHOG_DISTINCT_ID_MAX_CHARS` and, if `tools/scan.py` reports it as `LIT001`, add one `ALLOWED_SITES` entry in `tools/scan_allowlist.py` with its reason (then that file joins the touched list: say so in the changes log). The adapter does not swallow transport errors; the recorder does (Step 1.4). Docstring: no transport exists in this repository; a later slice adds one after the consent decision and David's approval of the first outbound sender (D6 HTTP-client line).
  - Why: research Selected Approach, External; user requirement "EU host only", "no key in the repo"
  - Success: on a recording transport, one call with the EU URL and a body whose keys are exactly `api_key`, `event`, `distinct_id`, `properties`, `timestamp` and whose `properties` holds only the allow-listed keys plus `$process_person_profile: false`
  - Validation: `uv run pytest tests/analytics/test_posthog.py`
- [ ] Step 2.3: Create `services/api/cotraining/adapters/analytics/config.py` with `POSTHOG_PROJECT_KEY_ENV = "COTRAINING_POSTHOG_PROJECT_KEY"` and `ANALYTICS_PSEUDONYM_KEY_ENV = "COTRAINING_ANALYTICS_PSEUDONYM_KEY"` (both secrets, Key Vault hosted, never a file or literal), and `def build_analytics(clock: Clock, settings: Settings, transport: Transport | None = None) -> AnalyticsRecorder`. When `transport is None` (production today) it reads no environment variable and returns `AnalyticsRecorder(sink=NoopAnalytics(), consent=NoConsentYet(), pseudonym_key=None, clock=clock)`. With a transport it reads both variables inside the function; if either is unset or the pseudonym key encodes to fewer than `settings.signing_key_min_bytes` bytes it returns the same no-op recorder and logs the variable name (never the value) at info; otherwise it returns a recorder over `PostHogEuAnalytics` with `NoConsentYet()` (consent stays deny until the consent-store follow-up replaces it).
  - Why: research Selected Approach (`config.py`), Open Decision "Pseudonym key and rotation"; derived objective "the default graph reads no new environment variable"; pattern `adapters/auth/config.py:12-30,66`
  - Success: `build_analytics(clock, DEFAULTS)` returns a recorder whose sink is `NoopAnalytics` and reads no `COTRAINING_*` variable; with a transport and both variables set it returns a PostHog-backed recorder that still sends nothing (consent deny)
  - Validation: `uv run pytest tests/analytics/test_config.py`

### [ ] Phase 3: Fakes and unit tests for the port and adapters

<!-- parallelizable: false -->

- [ ] Step 3.1: Append to `services/api/tests/fakes.py`: `class RecordingAnalytics` (an `Analytics` that appends `(event, distinct_id, dict(properties), at, threading.get_ident())` to `self.calls`, and raises when constructed with `fail=True`) and `class GrantedConsent` (`has_analytics_consent` returns `True` for every id, or only for the ids in an optional `granted` set).
  - Why: research Conventions "a fake is in `tests/fakes.py`"
  - Success: both import from `tests.fakes`; `tests/fakes.py` still imports nothing that `cotraining` imports back
  - Validation: `uv run pytest tests/analytics`
- [ ] Step 3.2: Create `services/api/tests/analytics/__init__.py` (empty) and `services/api/tests/analytics/test_recorder.py` with: `test_no_consent_yet_sends_nothing`; `test_no_pseudonym_key_sends_nothing`; `test_granted_consent_sends_one_pseudonymous_event` (distinct id equals `pseudonymise(key, user)`, does not contain the UUID text, timestamp is the `FixedClock` time); `test_consent_is_per_user` (granted for `user-synthetic-a`'s id only); `test_capture_runs_off_the_event_loop` (the recorded thread id differs from `threading.get_ident()` in the test); `test_a_failing_sink_never_raises` and `test_a_failing_consent_source_never_raises` (with `caplog`: the log holds the exception type name and no UUID or distinct id); `test_pseudonymise_is_keyed_and_stable`; `test_event_properties_hold_no_free_form_field` (`dataclasses.fields(EventProperties)` names are exactly `{"mode", "reproof"}`: the guard a new id-like property must pass through review); `test_event_names_are_the_closed_manual_loop_set`. Keys are built at test time with `secrets.token_bytes(DEFAULTS.signing_key_min_bytes)` assigned to a neutral name (`pseudonym_material`); user ids are `uuid.uuid5` of the synthetic names, as the existing support modules do, or the world's ids.
  - Why: derived objectives (consent gate, pseudonymisation, off-loop, never fails); `services/api/AGENTS.md` Conventions (keys at test time, synthetic names)
  - Success: all tests pass; temporarily changing `NoConsentYet` to return `True` makes `test_no_consent_yet_sends_nothing` fail (negative control, restored with `git checkout --`)
  - Validation: `uv run pytest tests/analytics/test_recorder.py`
- [ ] Step 3.3: Create `services/api/tests/analytics/test_posthog.py` with: `test_posts_to_the_eu_capture_url_only` (the transport saw exactly `POSTHOG_EU_CAPTURE_URL`, which starts with `https://eu.i.posthog.com/`); `test_body_shape` (keys exactly `api_key`, `event`, `distinct_id`, `properties`, `timestamp`; `timestamp` is ISO 8601 of the given time); `test_properties_carry_no_personal_data` (for each `AnalyticsEvent` and each `EventProperties` combination, `properties` keys are a subset of `{"mode", "reproof", "$process_person_profile"}` and `$process_person_profile` is `False`); `test_distinct_id_over_the_limit_is_refused`; `test_no_socket_is_opened` (monkeypatch `socket.socket.connect` and `socket.create_connection` to raise, as `tests/test_composition.py` does, then capture through a recording transport). The project key is `secrets.token_urlsafe(...)` under a neutral name; no `phc_`-shaped literal.
  - Why: user requirements "EU host only", "no personal data in event properties", "no network call ... in tests"; research External
  - Success: all tests pass; changing the URL constant's host to `us.i.posthog.com` makes `test_posts_to_the_eu_capture_url_only` fail (negative control, restored)
  - Validation: `uv run pytest tests/analytics/test_posthog.py`
- [ ] Step 3.4: Create `services/api/tests/analytics/test_config.py` (pattern `tests/auth/test_config.py`) with: `test_without_a_transport_the_recorder_is_the_noop_and_reads_no_environment` (wrap `os.environ` as the composition probe does, or monkeypatch `os.environ.get`, and assert no `COTRAINING_` read); `test_with_a_transport_but_no_keys_it_stays_noop`; `test_a_short_pseudonym_key_stays_noop` (a key of `signing_key_min_bytes - 1` bytes); `test_fully_configured_is_posthog_but_consent_still_denies` (sink is `PostHogEuAnalytics`, consent is `NoConsentYet`, and a `record` call leaves the recording transport empty). Env values are set with `monkeypatch.setenv` from `secrets` calls; every test starts with `monkeypatch.delenv` for both names.
  - Why: research Selected Approach (`build_analytics` returns the no-op unless all three are present); user requirement "switched off unless configured"
  - Success: all tests pass
  - Validation: `uv run pytest tests/analytics/test_config.py`

### [ ] Phase 4: The manual-loop calls

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/cotraining/app/checkin/commands.py`, import `AnalyticsEvent`, `AnalyticsRecorder`, `EventProperties` from `cotraining.app.analytics`; add the keyword-only parameter `analytics: AnalyticsRecorder | None = None` to `CheckInService.__init__` (after `planning`, line 286) stored as `self._analytics`; add a private `async def _record(self, event: AnalyticsEvent, user_id: UUID, properties: EventProperties = ...) -> None` that returns at once when `self._analytics is None`, else awaits `self._analytics.record(...)`; and a module constant `_ANALYTICS_EVENT: dict[str, AnalyticsEvent]` mapping `SessionEventKind.SESSION_SUBMITTED.value`, `SESSION_MISSED.value`, `SESSION_DISPUTED.value` to their `AnalyticsEvent`.
  - Why: research Evidence `commands.py:276-292` (keyword-only collaborators; a default keeps `checkin_support.py:31-37` unchanged)
  - Success: existing `tests/app/test_checkin_commands.py` and `tests/app/test_rescue_commands.py` pass unchanged
  - Validation: `uv run pytest tests/app/test_checkin_commands.py tests/app/test_rescue_commands.py`
- [ ] Step 4.2: In `start` (lines 315-350) change the handler's result from `None` to `reproof` (`tuple[bool, NewEvent]`), read it as `reproof, _ = await run_command(...)`, then `await self._record(AnalyticsEvent.SESSION_STARTED, user_id, EventProperties(mode=CheckInMode.MANUAL, reproof=reproof))` before `return await self._planning.session(...)`.
  - Why: research Evidence `commands.py:315-350`, Open Decision "Event names"
  - Success: a committed start records one `session_started` with `{"mode": "manual", "reproof": False}` (`True` on a re-proof of a disputed session)
  - Validation: `uv run pytest tests/app/test_checkin_analytics.py`
- [ ] Step 4.3: In `end` (lines 352-401) and `dispute` (lines 453-494) change each handler's result from `None` to the `SessionEventKind` it chose (`tuple[SessionEventKind, NewEvent]`: `SESSION_SUBMITTED` or `SESSION_MISSED` in `end`, `SESSION_MISSED` or `SESSION_DISPUTED` in `dispute`), read it from `run_command`, and record `_ANALYTICS_EVENT[kind.value]` with `EventProperties(mode=CheckInMode.MANUAL)`. In `approve` (lines 405-449) record `AnalyticsEvent.SESSION_VERIFIED` with `EventProperties(mode=CheckInMode.MANUAL)` after `run_command`. The dispute reason, the session id, the pact id and the partner id are never passed.
  - Why: research Evidence `commands.py:384-393` (end chooses the kind), Open Decision "Event names" (no pact id, session id, dispute text or partner id)
  - Success: each committed command records exactly one event named for the domain event it wrote
  - Validation: `uv run pytest tests/app/test_checkin_analytics.py`
- [ ] Step 4.4: In `rescue` (lines 498-536), after `rescue_id, _ = await run_command(...)`, record `AnalyticsEvent.RESCUE_CLAIMED` with `EventProperties()` for the claiming `user_id`.
  - Why: research Scope (five manual-loop commands, rescue included), `app/checkin/rescue.py:42`
  - Success: a committed claim records one `rescue_claimed` with `{}` properties
  - Validation: `uv run pytest tests/app/test_checkin_analytics.py`
- [ ] Step 4.5: Create `services/api/tests/app/test_checkin_analytics.py` (docstring: AC-10.2 part, this slice; nothing is sent: the sink is a recording fake). Build a `CheckInService` from a `CheckInWorld`'s `uow`, `clock`, `ids`, `settings`, `planning` with `analytics=AnalyticsRecorder(sink=RecordingAnalytics(), consent=GrantedConsent(), pseudonym_key=<test-time bytes>, clock=world.clock)`, reusing `locked_week`, `first_session`, `submitted` from `tests.app.checkin_support` and the rescue helpers from `tests.app.rescue_support` as the existing tests do. Tests: `test_start_records_session_started`; `test_reproof_start_records_reproof_true`; `test_end_records_submitted`; `test_early_end_records_missed`; `test_approve_records_verified`; `test_dispute_records_disputed`; `test_second_dispute_records_missed`; `test_rescue_records_rescue_claimed`; `test_a_refused_command_records_nothing` (the owner approving, `PlanningConflict`); `test_the_distinct_id_is_the_pseudonym_of_the_actor`; `test_a_failing_sink_keeps_the_command_and_its_event` (a raising `RecordingAnalytics`: the command returns its `SessionView` and `world.events` grew by one); `test_without_a_recorder_nothing_is_recorded` (the world's own `checkin`).
  - Why: user requirement "Emit the product events AC-10.2 needs from the existing manual loop"; derived objective "never fails a command"; research Evidence `events.py:117-143` (after commit)
  - Success: all pass; removing the `_record` call from `approve` makes `test_approve_records_verified` fail (negative control, restored with `git checkout --`)
  - Validation: `uv run pytest tests/app/test_checkin_analytics.py`

### [ ] Phase 5: Wiring and docs

<!-- parallelizable: false -->

- [ ] Step 5.1: In `services/api/cotraining/composition.py`, import `build_analytics` from `cotraining.adapters.analytics.config` and pass `analytics=build_analytics(clock, settings)` to the `CheckInService(...)` call in `build_container` (lines 140-146), with a one-line comment: "No transport before the consent decision (cotraining-D10): the no-op, and consent denies."
  - Why: research Selected Approach (`composition.py`), pattern `NoBlobsYet` (composition.py:134)
  - Success: `tests/test_composition.py::test_import_reads_no_environment_and_opens_no_socket` and `test_configured_graph_builds_without_connecting` pass unchanged
  - Validation: `uv run pytest tests/test_composition.py`
- [ ] Step 5.2: Append to `services/api/tests/test_composition.py` `test_default_graph_records_no_analytics`: with the same env as `test_configured_graph_builds_without_connecting` and sockets refused, build the container and assert `container.checkin._analytics` has a `NoopAnalytics` sink and a `NoConsentYet` consent (read the private attributes with a `# noqa: SLF001` and a reason, or expose read-only properties `sink`/`consent` on `AnalyticsRecorder` and use those; prefer the properties).
  - Why: derived objective "the production graph can never build" a sending adapter
  - Success: the test passes; wiring `GrantedConsent` in composition would fail it
  - Validation: `uv run pytest tests/test_composition.py`
- [ ] Step 5.3: Edit `services/api/AGENTS.md`: in Boundaries add `Analytics`, `ConsentSource` to the `cotraining.app` port list with one sentence ("`cotraining.app.analytics` holds the `Analytics` port, the deny-by-default `AnalyticsRecorder` and `NoConsentYet`; `CheckInService` records one product event after each committed manual-loop command"); add a bullet `cotraining.adapters.analytics`: `NoopAnalytics` (the default), `PostHogEuAnalytics` (EU host only, a request builder over an injected transport; no transport exists, D6 HTTP-client line), `config.build_analytics`; add two rows to the environment table (`COTRAINING_POSTHOG_PROJECT_KEY`, `COTRAINING_ANALYTICS_PSEUDONYM_KEY`: **secret**, optional, read only when a transport is given, which no build does yet; the pseudonym key at least `signing_key_min_bytes` bytes); add a Conventions bullet "**Analytics**" (closed `AnalyticsEvent` set, `EventProperties` is the only property shape and holds no id or free text, a new property is a personal-data decision under AC-X12, consent denies until the consent-store follow-up, analytics never fails a command; DECISIONS "W12b decisions (slice wp10-metrics-analytics)").
  - Why: research Conventions ("the slice's own AGENTS.md paragraph ... ship with the code"); platform non-negotiable 7
  - Success: `git diff services/api/AGENTS.md` shows only added lines in those three places
  - Validation: `(manual verification)` of the diff; `uv run pytest tests/test_layout.py`
- [ ] Step 5.4: Add `## W12b decisions (slice wp10-metrics-analytics, 2026-12-30)` to `docs/DECISIONS.md` after the W11b section and before `## David's decisions`, opening "Taken unattended on the plan's recommendations; David may override any." Numbered items: 1 the port, recorder and no-op (ARCHITECTURE 2.2, PATTERNS:112); 2 events emitted by the API's `CheckInService` after commit, the closed set and properties (`mode`, `reproof` only), no pact, session or partner id and no dispute text; 3 consent denies by default (`NoConsentYet`; DATA-MAP:36, DPIA M21, Q15/Q-P8: VERIFY with counsel), so this build sends nothing and `docs/STORE-METADATA.md` "Not collected" stays true; 4 pseudonym `HMAC-SHA256(key, user id)`, key from `COTRAINING_ANALYTICS_PSEUDONYM_KEY` (Key Vault, never a file), no key means no analytics; rotation breaks funnel history; the id is still personal data (DATA-MAP:36); 5 the PostHog adapter is EU-only, sends `$process_person_profile: false`, and is a request builder over an injected transport because the API has no HTTP client (D6 HTTP-client line); 6 no migration, no dependency, no OpenAPI change, no mobile change, no `/admin` route (sibling `wp10-admin-metrics-crash`); 7 named follow-ups: the transport (David approves the first outbound sender; the project key is his Key Vault step), the consent store and screen (migration, i18n, mobile), PostHog person deletion on erasure (RETENTION.md:25; API unverified), PostHog IP handling (unverified), snap, push and live events (WP4, D6), tick events, mobile screen events.
  - Why: user requirement "Add the slice's own DECISIONS section"; research Open Decisions
  - Success: the section exists once, under that exact title, in that position
  - Validation: `git grep -n "W12b decisions (slice wp10-metrics-analytics" docs/DECISIONS.md` prints one line

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run the focused suites from `services/api`: `uv run pytest tests/analytics tests/app/test_checkin_analytics.py tests/app/test_checkin_commands.py tests/app/test_rescue_commands.py tests/test_composition.py tests/test_scan.py tests/test_layout.py`.
  - Success: exit 0
- [ ] Step 6.2: Prove no network path: `git -C C:/dev/af-wt/wp10-metrics-analytics grep -nE "urllib|http\.client|httpx|requests|socket" -- services/api/cotraining/app/analytics.py services/api/cotraining/adapters/analytics` prints nothing, and `git -C C:/dev/af-wt/wp10-metrics-analytics diff --stat main -- services/api/pyproject.toml services/api/uv.lock services/api/alembic infra scripts/spikes packages/contracts apps` prints nothing.
  - Success: both print nothing
- [ ] Step 6.3: Stage the slice (`git -C C:/dev/af-wt/wp10-metrics-analytics add -A -- services/api docs/DECISIONS.md`; staging is not committing) and run `node scripts/check.mjs` from the worktree root.
  - Commands: `node scripts/check.mjs`
  - Success: exit 0 (secret scan of the staged diff, lint, format, types, tests, scan, contracts, mobile and web steps)
- [ ] Step 6.4: Fix minor issues inline (ruff lint or format, mypy annotations, a scan allow-list entry for the distinct-id limit if `LIT001` reports it).
- [ ] Step 6.5: For anything beyond minor (a guard that refuses the design, a test that needs a changed fixture, a migration): stop, document it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement "node scripts/check.mjs exits 0 with the slice staged"
- Nothing is sent without consent, and consent denies by default — Command: `uv run pytest tests/analytics/test_recorder.py tests/analytics/test_config.py` (from `services/api`) — Traces to: research Open Decision "Analytics consent"
- The PostHog request is EU-only and carries no personal data beyond the pseudonym — Command: `uv run pytest tests/analytics/test_posthog.py` — Traces to: user requirement "EU host only, no personal data in event properties"
- Each of the five manual-loop commands records exactly one event after commit; a refused command records none; a failing sink fails no command — Command: `uv run pytest tests/app/test_checkin_analytics.py` — Traces to: user requirement "Emit the product events AC-10.2 needs from the existing manual loop"
- The production graph imports with no env read and no socket, and wires the no-op with `NoConsentYet` — Command: `uv run pytest tests/test_composition.py` — Traces to: research Evidence `composition.py:1-10`
- No dependency, migration, contract, infra, spike or mobile change — Command: `git -C C:/dev/af-wt/wp10-metrics-analytics diff --stat main -- services/api/pyproject.toml services/api/uv.lock services/api/alembic infra scripts/spikes packages/contracts apps` prints nothing — Traces to: STAGE-INPUT bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The DECISIONS section and the AGENTS.md paragraph say what the code does and do not contradict `docs/legal/privacy-policy.en.md` or `docs/STORE-METADATA.md` — How to verify: read the W12b section beside privacy-policy lines 141, 168, 183, 217 and STORE-METADATA lines 127, 150, 178 — Traces to: research Evidence `docs/legal`, `docs/STORE-METADATA.md`
- The consent default and the pseudonym scheme are acceptable — How to verify: David (and counsel for Q15) reads Open Decisions 1 and 2 below — Traces to: task "consent per the spec, VERIFY where unclear"

## Testing

Characterisation first: before Phase 4 changes `commands.py`, run `uv run pytest tests/app/test_checkin_commands.py tests/app/test_rescue_commands.py tests/test_composition.py` and record the pass count in the changes log; the same suites must pass unchanged after Phase 4 and 5 (existing behaviour to preserve: every command's event, refusal and outbox behaviour, and the import/no-socket guarantee). The new suites are `tests/analytics/test_recorder.py`, `tests/analytics/test_posthog.py`, `tests/analytics/test_config.py` and `tests/app/test_checkin_analytics.py`, all on fakes, synthetic ids and test-time keys, with no socket. Negative controls, each patched, observed red and restored with `git checkout --` (never a temp-copy restore): `NoConsentYet` returning `True` (Step 3.2), a US host in the URL constant (Step 3.3), the `approve` record call removed (Step 4.5). The full gate is `node scripts/check.mjs` with the slice staged.

Why it was not caught: N/A - a change, not a bug.

## Falsifiable Verification

- With the default graph, no analytics call reaches any sink that could send. Fails when: `tests/test_composition.py::test_default_graph_records_no_analytics` reports a sink other than `NoopAnalytics` or a consent other than `NoConsentYet`.
- No event is captured without consent, even when the PostHog adapter is fully configured. Fails when: `test_fully_configured_is_posthog_but_consent_still_denies` finds a call on the recording transport.
- The PostHog request goes only to the EU host. Fails when: `test_posts_to_the_eu_capture_url_only` sees a URL not starting with `https://eu.i.posthog.com/`, or `git grep -n "posthog.com" services/api/cotraining` prints any other host.
- Event properties carry no personal data. Fails when: `test_properties_carry_no_personal_data` finds a key outside `{"mode", "reproof", "$process_person_profile"}`, or `test_event_properties_hold_no_free_form_field` finds a field other than `mode` and `reproof`.
- The distinct id is a pseudonym, never the user id. Fails when: `test_the_distinct_id_is_the_pseudonym_of_the_actor` finds the UUID text in the captured distinct id.
- Each manual-loop command records exactly one event after commit and a refused one records none. Fails when: any of the ten command tests in `tests/app/test_checkin_analytics.py` counts zero or two captures, or `test_a_refused_command_records_nothing` counts one.
- Analytics never fails a command. Fails when: `test_a_failing_sink_keeps_the_command_and_its_event` sees an exception or no new domain event.
- The capture runs off the event loop. Fails when: `test_capture_runs_off_the_event_loop` records the test's own thread id.
- No network, dependency or migration enters the slice. Fails when: Step 6.2's `git grep` or `git diff --stat` prints a line.

## Bug Class and Guard

N/A - this is a change, not a bug fix; there is no defect class to count. The tests in Falsifiable Verification guard the new invariants.

## Risks

- The sibling slice `wp10-admin-metrics-crash` edits the same files (`composition.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md`, possibly `tests/fakes.py`, `tests/test_composition.py`) — Mitigation: this plan only adds blocks and one keyword argument, all listed in `editedFiles`, so `/wf-wave` serialises the slices or the union review sees both; a rebase that keeps both sides as they were holds the seal (`rebased`).
- `tools/scan.py` reports the 200-character limit as `LIT001` if it equals a `Settings` default — Mitigation: Step 2.2 names it a constant and adds one `ALLOWED_SITES` entry with its reason only if the scan reports it.
- The secret scan flags a key-shaped test value — Mitigation: keys and project keys are built with `secrets` at test time under neutral names; no `phc_`-shaped literal (`services/api/AGENTS.md` Conventions).
- Changing the handler result types in `start`, `end`, `dispute` alters private code the db tests also run (`tests/db/test_checkin_events.py`) — Mitigation: the returned value is only read by the method; the event, rows and outbox are unchanged; the db tests skip without the compose Postgres in `--fast` and the characterisation run (Testing) proves the fakes path.
- Ruff objects to `except Exception` (`BLE001`) or a call in a default argument (`B008`) — Mitigation: the repository already uses `except Exception` with a reason comment (`app/erasure/tick.py:118`); use a module-level default `EventProperties` instance.
- A later slice treats "PostHog adapter exists" as "analytics is on" — Mitigation: DECISIONS item 3 and the AGENTS.md bullet say consent denies and no transport exists; `test_default_graph_records_no_analytics` fails if the wiring changes.

## Open Decisions (resolve before implementing)

- **Analytics consent (VERIFY, David and counsel, Q15/Q-P8).** The spec leaves consent open (DATA-MAP:36 "OPEN: consent likely, ePrivacy"; DPIA M21 "consent screen before PostHog events"). — Recommended: deny by default (`NoConsentYet`) in this slice, so nothing is sent even when configured; the consent store (a migration), screen and real `ConsentSource` are one follow-up after counsel answers. Impact if deferred: none for this slice, which sends nothing; analytics stays dark until decided.
- **Pseudonym scheme and key (VERIFY, David).** — Recommended: `HMAC-SHA256(key, user id)` hex, key `COTRAINING_ANALYTICS_PSEUDONYM_KEY` from Key Vault, at least `signing_key_min_bytes` bytes, no key means no analytics; reuse of the HS256 length rule avoids a new `Settings` field the settings test pins to BRIEF/SPEC/TECH-SPEC. Impact if deferred: a later change of scheme breaks funnel continuity, which is cheap now because nothing has been sent.
- **Event names and properties.** — Recommended: the closed set `session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`, `rescue_claimed`, with `mode` and `reproof` only (assumption: AC-10.2 names no list; the API layer emits them, research Assumption 1). Impact if deferred: none; a new property is a separate personal-data decision.
- **Person profiles.** — Recommended: `"$process_person_profile": false` on every event. Impact if deferred: none while nothing is sent.
- **PostHog transport (follow-up, David).** — Recommended: a later slice adds a stdlib transport behind `Transport`, after the consent decision, as the API's first outbound sender (D6 HTTP-client line, David approves); the project key is his Key Vault step. Impact if deferred: the adapter stays inert, which is what cotraining-D10 asked for.

## Out of Scope

- Any `/admin` route or `/admin/metrics` — Reason: owned by sibling slice `wp10-admin-metrics-crash` (task; WAVE-PLAN:191).
- A network transport to PostHog or any HTTP client — Reason: the API has no runtime HTTP client and the task forbids a new dependency and any third-party call in default paths or tests; D6 treats any HTTP client as gated I/O.
- A consent store, consent screen or real `ConsentSource` — Reason: needs a migration (task: "stop and say why" if one is needed; it is not needed for this slice) and counsel's answer to Q15.
- Snap, push and live product events — Reason: WP4, D6 (task: named follow-ups).
- Tick events (`CheckInTick` auto-end, verify timeout, missed) — Reason: machine transitions, not the manual loop's user commands; a follow-up if David wants them.
- Mobile analytics and screen events — Reason: needs the consent screen and an SDK dependency (research Alternative D).
- PostHog person deletion on erasure and IP handling — Reason: provider APIs not verified (research External); nothing is sent, so nothing needs deleting yet.
- Crash reporting — Reason: provider not chosen (Q-P8); not this slice.
- `docs/legal/*`, `docs/STORE-METADATA.md`, `docs/RUNBOOK.md` — Reason: counsel's drafts are not edited; store answers stay true because nothing is collected; no hosted job sets the new variables, so the runbook gains them with the transport slice.
- `scripts/spikes/`, `infra/`, `packages/contracts` (no route or response model changes) — Reason: task bounds.
