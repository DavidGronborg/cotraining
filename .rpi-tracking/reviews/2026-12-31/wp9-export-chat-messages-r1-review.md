<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-export-chat-messages-r1 | agent: review:wp9-export-chat-messages-r1 -->
# Review: wp9-export-chat-messages round 1 (snap_moments in the export registry, robust controls, planned_minutes)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp9-export-chat-messages-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp9-export-chat-messages-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp9-export-chat-messages-r1-research.md`
**Reviewed at commit:** c34951fb5759bfe3067e985c086f80cc5ae60ee6 (HEAD, with the slice staged; branch run/wp9-export-chat-messages-r1, repository cotraining)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

The round answers the carried union review: RT1 (Critical, snap_moments with no registry entry) is fixed, RT2 (Minor, planned_minutes) is fixed, and RT3 needed no work. No migration, no grant change, nothing outside services/api, docs and the tracking directory. The three Minors are optional test hardening.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50-79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT3):** The coverage guard never checks that an excused table is absent from the export SQL — `services/api/tests/test_export_coverage.py:34` — Confidence: 85/100
  - Why: test lens. `export_gaps` checks that every EXPORTED name is a whole word of its group's SQL, but nothing checks the reverse for NOT_EXPORTED. Today no group reads snap_moments (one hit in export.py, the registry key), and ct_api holds INSERT only on it (`grants.py:592`), so a read would fail at runtime anyway. A one-line check plus a planted control would make the excuse self-enforcing.
  - Recommended action: optional; a later slice may add it.
- **F-m2 (RT5):** No DB test exports a call_out, the one nudge kind with a session_id — `services/api/tests/db/test_export_store.py:101` — Confidence: 80/100
  - Why: zero-context reviewer. The test inserts kind nudge with session_id None only. The SQL does select session_id (`export.py:119`), so the column is read, but the call_out shape is untested end to end. Round-0 code, still in this slice's diff.
  - Recommended action: optional; add a call_out row and assert session_id is present and both user ids absent.
- **F-m3 (RT10):** The snap_moments reason rests on a judgement for David — `services/api/cotraining/adapters/db/export.py:174` — Confidence: 90/100
  - Why: fidelity check. The reason says nothing in a row is the user's own before the moment job runs. That is a judgement the spec does not settle, and the entry is already marked VERIFY David with a named follow-up. No code action; it is David's call, listed under Outstanding.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Fact-checks. The zero-context REQUEST_CHANGES on other timeline_items kinds does not hold: the schema's CHECK allows only message and reaction (`alembic/versions/0014_pair_chat.py:66`), so the two chat queries read every kind a user can author; a new kind needs a migration that this guard's reviewers would see. The ORDER BY seq suggestion does not hold: seq is an identity column with a table-wide UNIQUE constraint (`0014_pair_chat.py:54`, `:62`), so the order is deterministic across pacts. The retraction note does not hold: the table has no deleted or retracted column (`0014_pair_chat.py:52-61`); only erasure nulls a body. The GROUPS note does not hold: `builder.py:28-29` lists chat and nudges, and `test_the_store_reads_every_builder_group` passed in my run. The test lens note on skipped DB tests is answered: I ran the export suites with COTRAINING_REQUIRE_DB=1 and all 17 passed with no skip. Second opinion B's necessity option on planned_minutes is dismissed: task item (3) asks for the union review's Minor, which is RT2, planned_minutes. The test lens's summary names rpi-review v1.1.13; the platform file and the lock say 1.0.8 | 1e94c1dec59a, which this log carries.

- RT1 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:107 | Claimed other timeline_items kinds escape the export; the schema CHECK allows only message and reaction, so both chat queries cover every kind
- RT2 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:108 | Claimed ORDER BY seq is not deterministic across pacts; seq is an identity column with a table-wide UNIQUE constraint, so the order is total
- RT3 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/test_export_coverage.py:34 | The guard does not check that an excused table is absent from every group SQL, so an excuse is not self-enforcing; optional planted control
- RT4 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_export_coverage.py:89 | Two controls plant gaps on real table names; moving one between the maps would make a control fail loudly, not pass silently
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_export_store.py:101 | No DB test exports a call_out, the one nudge kind that carries a session_id; the SQL reads the column but the shape is untested
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:119 | A sent call-out exports the partner session id, an opaque id; DECISIONS item 3 names it and its VERIFY covers it
- RT7 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/tests/test_export_coverage.py:70 | Claimed GROUPS may lack chat and nudges; builder.py lists both and the group test passed in the lead run
- RT8 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/export.py:107 | Claimed a retracted message could leak; timeline_items has no retracted or deleted column, only erasure nulls a body
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_export_store.py:61 | The planned_minutes assertion checks the key only, not the value the scenario wrote
- RT10 | SUGGEST | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/db/export.py:174 | The snap_moments reason is a judgement the spec does not settle; it is marked VERIFY David with a named follow-up, so no code action
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:1100 | Item 5 lists its excused tables in one long clause, and the last-five VERIFY depends on counting it right
- RT12 | NOTE | dismissed | - | af-reviewer | test | - | Claimed the db tests may have skipped in the fast check; the lead ran them with the database required and all 17 passed
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/test_export_coverage.py:84 | The planted helper subtracts the real tree gaps, so a control planting an existing gap would pass vacuously; the real tree has none
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/export.py:101 | A reaction ref_id can name the partner message id, an opaque id and not a user id; DECISIONS item 2 covers it
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:168 | snap_moments is excused and ct_api holds INSERT only on it, so an export read would be refused; consistent with the grant
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:114 | A received call-out session id and a reaction ref_id are opaque partner-side ids; DECISIONS items 2 and 3 record it
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/test_export_coverage.py:93 | The set difference hides a planted case that equals an existing real-tree gap; harmless while the real tree has none
- RT18 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/export.py:67 | necessity: planned_minutes was called outside the task; task item 3 asks for the union Minor, which is RT2 planned_minutes
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1100 | Item 5 still lists snap_moments among the excused tables and item 7 adds the round-1 reason; the two agree

## Five checks

1. **Plan coverage.** All 13 steps are `[x]` in the changes log's Plan step status, each with a matching file or command. No blocker.
2. **Research fidelity.** Research commit c34951f equals HEAD; no drift. The selected approach (NOT_EXPORTED with a VERIFY reason, set-difference controls, planned_minutes in the session SELECT, no migration) is what the diff does. Spot-checked citations: `erasure/model.py:146` (snap_moments in the map), `grants.py:592` (ct_api INSERT only), `grants.py:396-399` with `:116` (ct_api SELECT and UPDATE on planned_sessions, planned_minutes included), `0015_snap_moments.py:57` (the column). All resolve.
3. **Convention compliance.** services/api/AGENTS.md's rule that a new mapped table gets its export entry in the same slice is satisfied for snap_moments. ruff check, ruff format and mypy pass in my run.
4. **Validation evidence.** The changes log records characterisation (7 failed, 1 passed, matching the union review), the negative control (1 failed, 7 passed with the entry removed), and check.mjs exit 0. My re-run below confirms the Python side with the database required.
5. **Scope discipline.** Four files changed this round, all in the plan. Deviations are documented (characterisation ran after the edit, the last-five wording, the comment width). No change under apps, scripts/spikes or infra, no new dependency, no revision.

## Lower-confidence notes (below report threshold)

Confidence 50-79, surfaced for the record, not filed as findings. (Confidence under 50 is omitted.)

- The planned_minutes test asserts the key, not its value — `services/api/tests/db/test_export_store.py:61` — Confidence: 70/100 — a wrong column would fail only at SQL level; the column name is checked by Postgres, so a value check adds little (RT9).

## Documented Deviations (not findings)

- The characterisation run came after Step 1.1, reproduced by temporarily removing the entry — Rationale: the edit was made first by mistake; the result matches the union review (changes log, Additional or Deviating Changes).
- W12n item 5 says "the last five" instead of "the last four" — Rationale: keeps the item consistent with its own list.
- The section comment in test_export_coverage.py is padded to 100 columns — Rationale: ruff's line length.

## Outstanding (not findings)

- David accepts snap_moments as NOT_EXPORTED with the named follow-up, instead of exporting an ended session's moments now (export.py NOT_EXPORTED reason, W12n items 5 and 7) — pending human verification.
- David accepts planned_minutes as the user's own data in planning.json (W12n item 7) — pending human verification.
- The round-0 VERIFY items (W12n items 2, 3 and 5) still stand.
- Landing on main is David's (A10, client repository).

## Validation Re-run (if performed)

- `COTRAINING_REQUIRE_DB=1 uv run pytest tests/test_export_coverage.py tests/db/test_export_store.py tests/app/test_export_builder.py` (services/api) — pass, 17 passed, no skip.
- `grep -c snap_moments services/api/cotraining/adapters/db/export.py` — 1 (the registry key only; no group reads it).
- `node scripts/check.mjs` (fast) with the slice staged — secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (527 s under load), scan, contracts, mobile lint and mobile typecheck all ok; then my own 590 s timeout killed the run during mobile test (jest workers exit 143, the timeout's signal, not a test failure). The slice touches no mobile or web file. The implementer's full run exited 0 (changes log, Phase 4).

## Follow-Up Work

### Deferred from scope (planned)

- Export an ended session's snap moments without fire_at once the moment job writes them, through a read path for the export role (revision 0016 or later) — Source: plan Out of Scope, W12n item 5.
- A column-level export guard — Source: research Potential Next Research.

### Discovered during review (new)

- An excused-tables-absent check in the coverage guard (RT3) — Reason: makes an excuse self-enforcing, Severity: Minor.
- A call_out row in the export DB test (RT5) — Reason: the one nudge kind with a session_id is untested end to end, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
