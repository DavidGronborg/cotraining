<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: review:wp4b-pair-chat-api -->
# Review: wp4b-pair-chat-api (private pair chat API, text and reactions, plain HTTP)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4b-pair-chat-api-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp4b-pair-chat-api-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp4b-pair-chat-api of C:/dev/cotraining, branch run/wp4b-pair-chat-api)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 7

No critical or major finding. Every plan step is marked `[x]` in the changes log with a matching file; the two added steps (3.4, 6.6) and the `page`-not-`list` rename are documented deviations. The seven minor findings are polish (a cursor docstring claim, the request model's raw-length cap, open string types in the contract, three test-strength suggestions); none changes behaviour that the task or AC-4.14 asks for. Repository rules were taken from the worktree's `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`; the skill texts and `SKILLS.lock.json` from the platform (rpi-review 1.0.8 `1e94c1dec59a`, rpi-conventions 1.1.13 `67c025802547`, both equal to the lock).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** The cursor is plain base64url of `v1:<seq>` over one global identity, so a member who decodes it reads the table-wide item count; the docstring and DECISIONS item 6 ("no count is exposed") claim otherwise — `services/api/cotraining/domain/chat.py:10`, `:58`; `docs/DECISIONS.md:908` — Confidence: 95/100
  - Why: zero-context reviewer; I verified `encode_cursor` and the `GENERATED ALWAYS AS IDENTITY` column (`alembic/versions/0014_pair_chat.py:54`). Regraded from REQUEST_CHANGES to SUGGEST: the design follows research's Selected Approach, the value is an aggregate with no personal data and no real users exist; what is wrong is the claim.
  - Recommended action: correct the docstring and DECISIONS item 6 (base64 is encoding, not opacity), or sign the cursor / use a per-pact ordinal in a follow-up.
- **F-m2 (RT2, RT16):** The request model caps the raw text at `DEFAULTS.chat_message_max_chars` before stripping, while the service caps the stripped text at the runtime setting — `services/api/cotraining/http/chat.py:58` — Confidence: 90/100
  - Why: zero-context and second opinion B; verified against `app/chat/commands.py:129`. Padded text that is within the limit after stripping gets pydantic's generic 422, and a raised setting is ignored at HTTP. It follows the existing `http/fields.py` pattern the plan cited, so it is minor.
  - Recommended action: keep `min_length` only (or a generous outer bound) and let the service enforce the limit, or reword the module docstring.
- **F-m3 (RT6):** `TimelineItemResponse.kind` and `.reaction` are typed `str`, so the generated contract publishes open strings for two closed lists — `services/api/cotraining/http/chat.py:82`, `:87` — Confidence: 90/100
  - Recommended action: type them as `TimelineKind` and `ReactionCode | None`, regenerate the contracts.
- **F-m4 (RT8, RT9):** The block 404 is proven on three hardcoded routes; only `require_member` is enumerated for pact routes, so a future pact timeline route without the block check passes every guard — `services/api/tests/http/test_pact_membership.py:52`, `services/api/tests/http/test_chat_routes.py:129` — Confidence: 85/100
  - Recommended action: enumerate the `/v1/pacts/{pact_id}/timeline` routes from OpenAPI in the block test, as `test_timeline_membership.py` does for item routes.
- **F-m5 (RT10):** No recorded negative control for the block check (`blocked_between`), the task's core rule; the parametrised block tests would go red without it, but no run proves that — `services/api/cotraining/app/chat/commands.py:96` — Confidence: 85/100
  - Recommended action: disable the check once, record the red run in the changes log, restore with `git checkout --` after staging is preserved.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). The security lens was not pinned, so the lead did not cover it; the lead read the grants, erasure and access paths in the five checks and found nothing.
Findings log: written

Every member's finding was fact-checked against its cited line; none was dismissed. No member raised a BLOCK. RT1 is regraded from REQUEST_CHANGES to SUGGEST (reason under F-m1). RT16 duplicates RT2 from another reviewer. RT17 cites line 157; the pre-check it means is at line 152, and the claim holds.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/chat.py:10 | Cursor is plain base64url of a global seq, so a member reads the table-wide item count; docstring and DECISIONS item 6 claim no count is exposed (regraded from REQUEST_CHANGES)
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/chat.py:58 | Request model caps raw text at the default before stripping; padded text gets the generic 422 and a raised setting is ignored at the HTTP layer
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:908 | The late-commit residual cannot occur while every writer takes the pact row lock before insert; the record could say so
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/chat/commands.py:207 | A before page returns newer as its own newest item, so polling from it refetches items the client has
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/chat.py:90 | A zero or negative limit is clamped to one instead of refused, and the contract publishes no limit range
- RT6 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/chat.py:82 | Response kind and reaction are typed as plain strings, so the contract exposes open strings for two closed lists
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/chat/commands.py:170 | The repeat-reaction lookup runs in a fresh unit of work without the access check; only a block in that gap is affected
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/http/test_pact_membership.py:52 | Pact chat routes are enumerated only for require_member; the block 404 is proven on three hardcoded routes
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/http/test_chat_routes.py:129 | Enumerate the pact timeline routes from OpenAPI in the block test, as the item-route test does
- RT10 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/chat/commands.py:96 | No recorded negative control for the block check; disable it once and record the red run
- RT11 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_chat_commands.py:297 | The lock-order test asserts only that lock_pact ran; the fake does not record trust reads, so order is unchecked
- RT12 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_timeline_membership.py:25 | Imports private helpers from test_pact_membership, so a rename there breaks this test
- RT13 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_chat_routes.py:82 | Bad-message cases assert only the 422 status, never the invalid_message detail
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/export.py:1 | The data export has no chat entry; DECISIONS item 13 names it as a follow-up
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/chat/commands.py:96 | Partner is the first non-caller member row, left rows included; correct for a two-member pact
- RT16 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/chat.py:58 | Same as RT2: raw length capped before stripping, a non-default setting ignored at HTTP
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/chat/commands.py:157 | necessity: the find_reaction pre-check is redundant with ON CONFLICT plus the fallback lookup; the plan asked for it
- RT18 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/chat/commands.py:154 | The read is named page, not list as planned; a documented deviation
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0014_pair_chat.py:86 | The erasure grant reads actor_id and kind, not id and actor_id as research said; plan Open Decision 9 explains it

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The NOTE rows RT3, RT4, RT5, RT7, RT11 to RT15 and RT17 to RT19 above — Confidence: 60–75/100 — real, but rare in practice or already recorded; listed in the team section rather than repeated here.

## Documented Deviations (not findings)

- `app/events.py` `_HandlerView.chat` (added Step 3.4) — Rationale: handlers see only the stores the view forwards; the plan's file list missed it.
- `tests/http/conftest.py` `_chat` and `chat=` (added Step 6.6) — Rationale: `Container.chat` is required, and `container_for` builds every test app.
- `ChatService.page` instead of `list` — Rationale: a method named `list` shadows the builtin in later annotations under mypy.
- `tests/db/test_chat_migration.py` reads the revision below the chat from its file — Rationale: the landing order re-points `down_revision`.
- `uq_timeline_items_seq` as a named UNIQUE constraint instead of an inline UNIQUE — same effect.
- The erasure negative control restored from a scratch copy rather than `git checkout --` (the edit was staged, uncommitted) — Rationale: `checkout --` would have dropped the slice's own edit; the count was re-checked.

## Outstanding (not findings)

- The DECISIONS section reads as the slice's decisions and names every follow-up — pending human verification (David), from changes log §Manual verification. The review checked that item 13 names every Out of Scope item of the plan.
- The reaction code list (`thumbs_up`, `strong`, `clap`, `heart`) is acceptable — pending David or the design owner (DECISIONS item 7, VERIFY).
- Landing: `down_revision` re-points from 0010 at landing, and the contracts are regenerated after each rebase (plan Open Decision 8). A merge, push or tag on this client-pipeline repository is an A10 action David accepts first.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest -q tests/domain/test_chat.py tests/app/test_chat_commands.py tests/app/test_erasure_tick.py tests/app/test_stats_mapper.py tests/http/test_chat_routes.py tests/http/test_timeline_membership.py tests/http/test_pact_membership.py tests/db/test_chat_migration.py tests/db/test_chat_store.py tests/db/test_grants.py tests/db/test_erasure_coverage.py` — pass (190 passed, DB tests included, compose Postgres; no XX000 this run)
- `git diff --cached --stat ea24027 -- apps scripts/spikes infra services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` — empty (no forbidden path, no new dependency)
- `grep -rn '"0014"' services/api/tests` — only `tests/db/support.py:41`
- Not re-run: `node scripts/check.mjs` (18 steps, mobile and web included). The changes log records exit 0, "all 18 steps ok (--fast)", on its third run with the slice staged; the two failed runs were the shared-Postgres XX000 and a jest timeout in untouched `apps/` code. The targeted re-run above covers every file the slice touched under `services/api`.

## Follow-Up Work

### Deferred from scope (planned)

- `wp9-report-chat-message` (chat message as a report target), chat snaps and `media_asset_id`, nudges, system items, replies, the realtime `chat.item` channel, push for chat (`wp7-triggers-nudges`), chat in the data export, chat retention after a pact ends, a send rate limit, a client idempotency key — Source: plan §Out of Scope; DECISIONS item 13

### Discovered during review (new)

- Correct the cursor claim, or sign the cursor (F-m1) — Reason: the encoding is decodable, Severity: Minor
- Enumerate the pact timeline routes in the block test and record a negative control for the block check (F-m4, F-m5) — Reason: the recurrence guard covers membership, not the block, Severity: Minor
- Closed enums in the contract and the HTTP length cap (F-m2, F-m3) — Reason: contract precision for the mobile client, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
