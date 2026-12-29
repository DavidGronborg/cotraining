<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: research:wp9-report-block-admin -->
# Research: wp9-report-block-admin (reports, blocks, admin claim, legal_hold, screens 23 and 25)

**Commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14
**Branch:** run/wp9-report-block-admin
**Repo:** cotraining (worktree C:/dev/af-wt/wp9-report-block-admin)
**Date:** 2026-12-28

CoTraining BUILD wave W10, pulled forward from W17 by cotraining-D9. The slice builds AC-9.1 for the surfaces that exist before the WP4 gate: a member's profile (the pact partner) and the manual check-in (a submitted session). Reports land in an admin queue with a 24-hour review target; blocking the partner ends the pact silently and ends a live session; the admin claim and `legal_hold` follow ARCHITECTURE 6. Migration is 0009. Snaps and chat messages do not exist (D6): the report target is an extensible kind, and they are named as a follow-up. Platform record read: SPEC.md AC-9.1 (line 220) and Data model (lines 295-308), ARCHITECTURE.md 3.5 and 5-6, UX-SPEC.md 5, 8 and the screen table (lines 112-114, 187-206), THREAT-MODEL T2, T13, C5, RETENTION.md line 21, WAVE-PLAN.md line 182, decision cotraining-D9.

## Scope and Success Criteria

- Scope in:
  - Migration 0009: `reports`, `blocks`, `legal_holds` tables, grants, one widening of a CHECK (live session end, see Open Decisions).
  - API: `POST /v1/reports`, `POST /v1/pacts/{pact_id}/block`, admin sign-in with an admin claim, `GET /v1/admin/reports`, `GET /v1/admin/reports/{id}`, close and legal-hold routes under `/v1/admin`.
  - Domain and app: report and block commands through `run_command`, the admin claim in the token service, settings keys.
  - Mobile: screen 23 (report and block, inline, no Modal) on the pact profile (screen 21) and the verify view (screen 17); screen 25 (admin queue, hidden route); da and en catalogue; a11y helper in each test.
  - Contract regeneration, `services/api/AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` entries.
- Scope out: snap and chat targets, `report_media_viewed` and any media viewer (no `media_assets` table exists), media retention job, erasure of reports (wp9-erasure-export-retention), illegal-content runbook (counsel), push, realtime, any deploy. Q10 hide-incoming (AC-9.6) builds nothing.
- Assumptions (nobody could be asked):
  1. The profile surface is the pact partner's row on screen 21 (`PactProfileScreen`); there is no other-user profile screen.
  2. "Session" targets are manual check-in sessions the caller may see (`can_see_session`), i.e. the partner's submitted session on the verify view.
  3. Migration 0009 will be the only revision in this slice; the sibling slice that takes 0010 is independent.
  4. The admin allow-list is an environment variable of provider subjects (no secret value in any file).
- Success criteria for this research:
  - The planner can start without re-investigating the data model, the roles and grants, the token service, the pact leave path, the live-session path or the mobile conventions.
  - One approach is selected with cited evidence; the genuinely open points are listed as decisions.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-report-block-admin --term legal_hold --term report-block --term report_media_viewed --repo C:/dev/af-wt/wp9-report-block-admin` exit 0, 0 hits in commits, pickaxe, branches, head files and 6 worktrees. A broader run with the term `reports` hit only unrelated prose (tracking notes and commits mentioning "reports" as a word). `git branch -a` shows no report or block branch; sibling worktrees wp9-erasure-export-retention and wp10-runbook-release-config are other slices.
- Task kind: new - STAGE-INPUT taskKind is `new`; no `reports`, `blocks`, `legal_hold` or admin code exists under services/api or apps/mobile (grep at 313dd99 finds only comments on the "admin login" of migrations and `dev_signin.py:13` "never an admin claim").
- Premise: N/A - new work; there is no existing behaviour to confirm. Facts the build leans on are cited under Evidence.

## Research Questions

1. What exists to attach a report to (profile, session, snap, chat message, media asset)? Which tables exist at 0008?
2. How does a pact end today, and what does a block add (leave path, live-session handling, silence)?
3. How is an admin claim added to the HS256 access-token service, and what gates admin sign-in?
4. Which roles and grants must the new tables follow, and which tests enumerate them?
5. Which mobile surfaces carry report and block, given that `Modal` and a media viewer are forbidden or absent?
6. Which tests and inventories change (settings count, OpenAPI auth list, membership enumeration, contract)?

## Selected Approach

**Admin-claim token plus three expand-only tables, the block as a leave-with-a-block-row, and an extensible `target_kind` on reports.**

1. **Migration 0009** (revision `0009`, down `0008`, frozen-history literals, expand only, owned by `ct_owner`):
   - `reports` (id, reporter_id, target_kind CHECK IN ('profile','session') now, extensible by a later revision, target_id uuid, pact_id uuid NULL, reason CHECK over a closed code list, created_at, due_at = created_at + `report_review_hours`, status CHECK IN ('open','closed'), closed_at, closed_by, outcome code), no free text column at all (privacy: THREAT-MODEL T13, DATA-MAP line 31).
   - `blocks` (blocker_id, blocked_id, pact_id, created_at, primary key (blocker_id, blocked_id)).
   - `legal_holds` (id, report_id FK, subject_kind, subject_id, placed_by, placed_at, released_at NULL): the freeze ARCHITECTURE 6 describes ("suspends the 90-day expiry for that asset, and the freeze is an event"). It is keyed by subject, not by an asset column, because `media_assets` does not exist yet; the later retention job reads it by `subject_id`.
   - `ck_planned_sessions_missed_reason` widened with `'pact_ended'` if Decision 1 is taken as recommended; the downgrade refuses while a row uses it (0008 pattern).
   - Grants: `ct_api` SELECT and INSERT on `reports` and `blocks`, UPDATE only (status, closed_at, closed_by, outcome) on `reports`, SELECT and INSERT and UPDATE (released_at) on `legal_holds`; no DELETE anywhere; `ct_jobs` and `ct_erasure` nothing (erasure of reports belongs to wp9-erasure-export-retention); `ct_readonly` SELECT on the three tables. `grants.py` declares the same matrix; `tests/db/test_grants.py` compares them.
2. **Admin claim.** `AccessTokenService` gains `issue_admin(user_id)` (claim `adm: true`, lifetime `admin_token_minutes` = 15, no refresh pair) and `verify_admin`, which returns the user id only when the claim is present. `POST /v1/auth/admin/sign-in` verifies the Apple or Google ID token through the existing `ProviderTokenVerifier`, then requires the provider subject in the allow-list (`COTRAINING_ADMIN_SUBJECTS`, `provider:subject` pairs) and an existing user; any miss answers 404 like every admin route. All `/v1/admin/*` routes depend on one `require_admin` dependency that answers 404 without the claim (ARCHITECTURE 6; PATTERNS line 62), and a test enumerates the `/v1/admin` routes from the OpenAPI schema (the `require_member` enumeration pattern).
3. **Report command** (`ReportService.file`): one `run_command`, one `report_filed` event with ids only. The target must be reachable by the reporter: `profile` means the other current member of a pact the reporter is a member of; `session` means `can_see_session`. Anything else is 404 with the shared body (AC-X7). A duplicate open report by the same reporter on the same target is idempotent (unique index). Event payload carries ids and the reason code, never free text.
4. **Block command** (`BlockService.block`, `POST /v1/pacts/{pact_id}/block`, behind `require_member`): one `run_command` that decides `Leave` through the landed pact state machine (`cotraining/domain/pact.py:349-356`), sets the blocker's `left_at` as `PactService._transition` does (`cotraining/app/pact/commands.py:339-358`), inserts the `blocks` row, ends any `live` session of the pact (Decision 1) and writes one `user_blocked` event. No outbox row is enqueued, so the partner gets no push: silence per AC-9.1 and ARCHITECTURE 3.5. The partner reads an ended pact exactly as after a leave (W4 decision 10, docs/DECISIONS.md line 363).
5. **Admin queue.** `GET /v1/admin/reports` lists metadata only (id, target_kind, reason, status, created_at, due_at, overdue flag, a `legal_hold` flag), oldest due first; `POST /v1/admin/reports/{id}/close` and `.../legal-hold` (place, release) each write one event (`report_closed`, `legal_hold_placed`, `legal_hold_released`). The 24-hour target is `due_at` and the overdue flag, computed on read from the injected clock; no job and no push.
6. **Mobile.** `features/report/` holds an inline `ReportPanel` (screen 23: reasons as radio-style rows, one confirm "Report", the consequence stated, no free text, no Modal) and `BlockPanel` ("Block Mette? This ends your pact and your streak. Mette isn't told why."), mounted on `PactProfileScreen` and `VerifyScreen`; `features/admin/AdminReportsScreen` (screen 25) at a hidden `/admin/reports` route, shown only when an admin token is held, listing metadata with Close and Hold. Strings in da and en under new blocks; a copy-key parity test already exists.

**Rationale:** The block reuses the landed Leave rule, the sibling-tested membership path and `run_command`'s one-event rule, so the new surface is a table, a command and a token claim rather than a second pact transition. The report has no free text and no media, which fits THREAT-MODEL T13 and keeps this slice inside D6. `legal_holds` keyed by subject is the smallest honest form of ARCHITECTURE 6 while `media_assets` does not exist.

**Pattern reference:** migration shape `services/api/alembic/versions/0008_game_projections.py:1-223` (expand only, literal grants, refusing downgrade); command shape `cotraining/app/pact/commands.py:339-358`; membership dependency `cotraining/http/deps.py:81-99`; token service `cotraining/adapters/auth/jwt_tokens.py:41-117`.

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0009_reports_blocks.py` (new); `cotraining/adapters/db/grants.py`, `tests/db/test_grants.py` expectations, a `tests/db/test_reports_migration.py`.
- `cotraining/domain/` (report and block rules, pure), `cotraining/app/report/` and `cotraining/app/block/` (or one `trust` package), ports in `cotraining/app/ports.py`, a store in `cotraining/adapters/db/`, wiring in `composition.py` and `uow.py`.
- `cotraining/adapters/auth/jwt_tokens.py` and `config.py` (admin claim, allow-list), `cotraining/http/` new `reports.py`, `admin.py`, `deps.py` (`require_admin`), `auth.py` (admin sign-in).
- `cotraining/settings.py` (new keys, AC-X1), `tests/test_settings.py` (key count 88 changes), `tests/test_openapi_auth.py` (public list: admin sign-in), `packages/contracts` regenerated.
- `cotraining/domain/planned_session.py`, `cotraining/domain/game_facts.py` and `cotraining/app/checkin/` only for Decision 1.
- `apps/mobile/features/report/`, `features/admin/`, `app/admin/`, `lib/api/report.ts`, `lib/api/admin.ts`, `lib/i18n/da.ts` and `en.ts`, `lib/testing/fixtures`, `app/_layout.tsx` (guards), the two host screens and their tests.
- Docs: `services/api/AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`.

## Evidence

### Codebase

- `services/api/alembic/versions/` holds 0001 to 0008 only; `grep -rn -i "media\|timeline" alembic/versions` returns nothing: `media_assets`, `snaps`, `timeline_items` do not exist at 313dd99. So `legal_hold` has no asset to attach to, and snap and chat targets cannot be built (D6, SPEC Data model lines 297-304).
- `alembic/versions/0008_game_projections.py:1-48` — the expand-only pattern: literal role names, a refusing downgrade, the non-superuser admin CREATE-on-public dance, `grants.py` declaring the same matrix; `tests/test_alembic_revisions.py:21-37` fails any revision importing `cotraining`.
- `cotraining/adapters/db/grants.py:1-60` — per-table, per-column role matrix; a table without an entry fails `tests/db/test_grants.py`; ARCHITECTURE section 5 role table: `ct_api` CRUD, `ct_jobs`, `ct_erasure` (domain_events only), `ct_readonly` everything except `fire_at` and media paths.
- `cotraining/domain/pact.py:349-356` — `_leave`: any member, state `ENDED`, event `PactEnded`; allowed from pending, active, paused (`:387-401`). `cotraining/app/pact/commands.py:339-358` — `_transition` writes the pact columns, sets the leaver's `left_at`, one event; `:390-393` `leave` carries no reason. docs/DECISIONS.md line 363 (W4 decision 10): the leaver gets 404 at once, the partner still reads the ended pact, an ended pact is not renewed (`partner_left`).
- `cotraining/app/checkin/commands.py:539-548` — `PlanningLiveSessions`: a pact is live while a session of its weeks is `live`. `cotraining/app/checkin/commands.py:253-258` — `require_open` demands an `active` pact, so after a block no end, approve or dispute is reachable on that pact's sessions: a `live` session of an ended pact would stay `live`. `cotraining/app/checkin/tick.py:166-176` — `end_overdue` auto-ends live sessions after `session_max_hours`, with no pact-status filter shown in `_due_sessions` call; `tick.py:381-382` — week close raises `PACT_NOT_ACTIVE` for an ended pact.
- `cotraining/domain/planned_session.py:61` `SessionMissedReason`; `alembic/versions/0006_checkin.py:70-72` — `ck_planned_sessions_missed_reason` allows only `below_minimum`, `day_ended`, `disputed_again`, `dispute_expired`; `cotraining/domain/game_facts.py` and docs/DECISIONS.md line 209 (decision 13): a `session_missed` fact counts against reliability, no reason read in `domain/reliability.py` (grep for "reason" in reliability.py and game_facts.py returns nothing).
- `cotraining/adapters/auth/jwt_tokens.py:41-117` — HS256 service; `issue(user_id)` builds claims `sub, iat, exp, jti, iss, aud`; `verify` returns the user id; time from the injected clock; required-claims list at `:25`. No admin claim exists; `adapters/auth/dev_signin.py:13` says the dev sign-in never issues one.
- `cotraining/app/identity/commands.py:203-240` — `sign_in_with_provider`: verifier call through `asyncio.to_thread`, then `_sign_in_or_up` issues a token pair with `self._access.issue`; `cotraining/app/ports.py:730-737` — `AccessTokenIssuer` protocol (`lifetime_seconds`, `issue`).
- `cotraining/http/deps.py:55-99` — `current_user` (401), `require_member` (404 with one body for missing or not a member), `require_session_member`; `tests/http/test_pact_membership.py` and `tests/http/test_session_membership.py` enumerate routes from the OpenAPI schema; `tests/test_openapi_auth.py:26-100` — `PUBLIC` list with a reason per route and a secured-operation check.
- `cotraining/settings.py:119-122` — `access_token_minutes = 15`; `tests/test_settings.py:125` — `assert len(names) == 88`: the key count changes with new keys, and the sibling slices change it too (a merge conflict the integrator resolves by hand, as docs/DECISIONS.md line 211 records).
- `services/api/AGENTS.md` (Boundaries) — every state change goes through `run_command` with exactly one `domain_events` row (AC-X2); a new command adds a fake test and a database twin; payloads carry ids, never text or names; no camera, upload, push or realtime code (D6); `cotraining.app` imports no SQLAlchemy.
- `apps/mobile/AGENTS.md` (Conventions) — `Modal` only in `components/LiveAwareModal.tsx` (guard test `components/modal-guard.test.ts`), so "sheet" is built inline; no raw colours, tokens only; a bearer call through `useSession` `authed`; every control labelled with a 44 pt target; each screen test calls `checkEachTest` and the helpers of `lib/testing/a11y.ts`; both catalogues share keys (`en` typed as `typeof da`); no hand-written API types (generated `@cotraining/contracts`).
- `apps/mobile/features/pact/PactProfileScreen.tsx:1-13` — screen 21 is read-only and has no pact actions; `features/verify/VerifyScreen.tsx` is screen 17 for a manual session; `features/settings/SettingsScreen.test.tsx:261-263` — the WP9 and WP7 negative control: no export, delete-account or push control renders (this slice must not add report or admin controls to Settings).

### External

- None needed: no new dependency, no external service, no URL consulted.

### Conventions Observed

- Expand-only revision with literal grants and a refusing downgrade — 0006 to 0008 (`alembic/versions/0008_game_projections.py:1-48`).
- One event per command, ids only in the payload, `NewEvent` built by a `_event` helper — `cotraining/app/pact/commands.py:76`, `cotraining/app/identity/commands.py:76`.
- A refusal raises a `*Conflict(code)` (409) or `*NotFound` (404) inside the handler — docs/DECISIONS.md lines 354-358 and the AGENTS.md "Pact commands" and "Planning" paragraphs.
- Membership-gated routes answer 404 with one body — `cotraining/http/deps.py:81-99`.
- Closed copy: Report, Block, Close are fixed domain actions; destructive actions name the action, state the consequence and never auto-focus the destroy choice — UX-SPEC lines 198-215.
- Design for blocking: "Block Mette? This ends your pact and your streak. Mette isn't told why." — UX-SPEC line 198 (decided); the report reasons and illegal-content path are counsel's (UX-SPEC line 194, marked [C1]).

## Alternatives Evaluated

### Alternative A: `legal_hold` as a boolean column on `reports`

- Summary: three columns (`legal_hold`, `held_at`, `held_by`) on the report row.
- Pros: one table fewer; trivial to read in the queue.
- Cons: a hold belongs to an asset or subject, not to a report; two reports on one asset need two flags; a release leaves no history; the retention job would join through reports.
- Rejected because: ARCHITECTURE 6 says the hold suspends expiry "for that asset" and "the freeze is an event"; a subject-keyed table lets the retention job (wp9-erasure-export-retention, later) check by `subject_id` without knowing reports.

### Alternative B: block as its own pact transition (`PactBlocked`) in the pact state machine

- Summary: add a command and event kind to `domain/pact.py`.
- Pros: the history says "blocked" in the pact aggregate.
- Cons: widens a landed, reviewed state machine and its replay and projection hooks for no behaviour `Leave` lacks.
- Rejected because: `_leave` already yields `ENDED` from every state a block can occur in (`domain/pact.py:387-401`), and the `blocks` row and the `user_blocked` event carry the distinction.

### Alternative C: block ends the live session by reusing `End` (submitted or `missed below_minimum`)

- Summary: call the existing end path on the live session.
- Pros: no schema change to `planned_sessions`.
- Cons: `End` leaves a `submitted` session that nobody can verify (the pact is not active, `require_open` refuses approve), or books `below_minimum`, which counts as a miss against the blocker's reliability.
- Rejected because: both outcomes are untrue; see Decision 1.

### Alternative D: admin as a role in a table, with a normal refresh token

- Summary: `users.is_admin`, ordinary sign-in.
- Pros: no token change.
- Cons: contradicts ARCHITECTURE 6 (15-minute token, no refresh, allow-listed subject, claim only after sign-in) and T13 (admin routes separate from member auth).
- Rejected because: the architecture is accepted and binding.

### Alternative E: also build snap and chat target kinds now

- Rejected because: D6 and cotraining-D9 forbid snap and chat code before the gate; `snaps`, `media_assets`, `timeline_items` have no table. The `target_kind` CHECK is widened by the later revision.

## Open Decisions for the User

1. **What happens to a live session when a block ends the pact?** Options: (a) add a missed reason `pact_ended` (widen `ck_planned_sessions_missed_reason`), end the session as `missed` with it, and make the fact mapper skip that reason so nobody's reliability or XP changes; (b) end it as `missed below_minimum` (counts as a miss, untrue); (c) leave it `live` (AC-9.1 says it ends). Recommendation: (a). It needs a small domain command (`EndPact`) and one mapper rule, both with characterisation tests; it is the only change to landed domain code.
2. **Does a block also stop the same two people from forming a new pact?** SPEC AC-9.1 says only that the pact ends. Without a refusal at invite accept, the blocked partner can invite the blocker again. Recommendation: refuse `accept_invite` between a blocked pair with the same 404 body as a bad code, so the block is not disclosed. If David wants it out of this slice, it becomes a follow-up; the `blocks` table supports it either way.
3. **Report reasons.** UX-SPEC line 194 lists "A stranger is in it", "Private place", "Something else", written for snaps and marked counsel's (C2). For a profile or a manual session, "A stranger is in it" does not apply. Recommendation: ship a closed code list (`harassment`, `unsafe`, `other`) with da and en copy marked "awaits David's and counsel's read", no free text, and widen later.
4. **Admin allow-list format and who may sign in.** Recommendation: `COTRAINING_ADMIN_SUBJECTS` as `apple:<sub>,google:<sub>`, empty means admin sign-in answers 404; the value is David's and goes in Key Vault, never a file. The hosted wiring (`infra/`) is not edited by this slice; adding the variable to Bicep is a follow-up.
5. **Review target as a flag only.** The 24-hour target is shown as `due_at` and an overdue flag in the queue; nothing pushes David (D6, no push). Recommendation: accept; a reminder belongs to a later notifications slice.

## Potential Next Research

- Snap and chat report targets plus `report_media_viewed` and a 5-minute media URL for the admin — Reason: needs `snaps`, `media_assets`, `timeline_items` (WP4, WP7). Reference: ARCHITECTURE 6 lines 288-293, SPEC AC-4.14.
- Retention of reports and blocks (12 months after closing, PROPOSED) and erasure of a reporter's reports — Reason: RETENTION.md line 21 and DATA-MAP line 31 leave it open; belongs to wp9-erasure-export-retention (`ct_erasure`). Reference: ARCHITECTURE 7.
- Hosted admin sign-in wiring (the allow-list variable, a Key Vault secret) — Reason: `infra/` is out of this slice. Reference: `infra/verify.mjs` secret rules.
- The illegal-content runbook and C2 counsel conditions — Reason: counsel's, and gates real users, not this slice. Reference: THREAT-MODEL T2, C2.
- Verification: the plan must record negative controls, for example a blocked partner's pact still active fails a test, a report without its queue entry fails, `admin` route without the claim answers 404 not 401 or 403, and a live session left `live` after a block fails.
