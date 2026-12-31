<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-export-chat-messages-r1 | agent: research:wp9-export-chat-messages-r1 -->
# Research: wp9-export-chat-messages round 1 (snap_moments in the export coverage registry)

**Commit:** c34951fb5759bfe3067e985c086f80cc5ae60ee6
**Branch:** run/wp9-export-chat-messages-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp9-export-chat-messages-r1; round 0's work is staged, not committed, so `file:line` citations of `export.py` and `test_export_coverage.py` are of the staged tree)
**Date:** 2026-12-31

Round 0 of wp9-export-chat-messages added an export coverage guard (`tests/test_export_coverage.py`) and the registries `EXPORTED` and `NOT_EXPORTED`. Main since gained wp4-session-start-draw (dad4878), which put `snap_moments` in `PERSONAL_DATA_MAP`. The union review (`.rpi-tracking/reviews/2026-12-31/w12n-union-review-carried.md`) found 7 of 8 coverage tests failing on the merged tree (RT1, Critical), and a Minor (RT2: `planned_sessions.planned_minutes` is not exported). This round fixes both and hardens the negative controls. Tools: no Agent tool was available, so I ran the Locator, Analyzer and Pattern-finder lenses myself, in my own context.

## Scope and Success Criteria

- Scope in: an entry for `snap_moments` in `services/api/cotraining/adapters/db/export.py`; negative controls in `services/api/tests/test_export_coverage.py` that survive a new mapped table; RT2 (`planned_minutes`); one line for round 1 in the slice's DECISIONS section (`docs/DECISIONS.md`, W12n). Out: apps/, scripts/spikes/, infra/, any new dependency, the moment job, the snap capture.
- Assumptions: (1) the carried union review's account of main is right, and I re-read the cited lines; (2) RT3 (DECISIONS keep-both) is already done in the staged tree: both `## W12a decisions (slice wp4-session-start-draw...)` (docs/DECISIONS.md:1074) and `## W12n decisions` (:1092) are present; (3) W12n item 4 says `HEAD_REVISION` stays 0014, which reads stale on main (head 0015), so it needs a rewording; (4) no human can be asked, so the VERIFY items go to David.
- Success criteria for this research:
  - the planner can write the `snap_moments` entry and its reason without re-investigating the grants;
  - the planner can rewrite the negative controls without reading the guard again;
  - the choice between "not exported" and "exported after the session ends" is made, with the reason.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-export-chat-messages-r1 --repo C:/dev/af-wt/wp9-export-chat-messages-r1 --term snap_moments --term NOT_EXPORTED --term test_export_coverage` exited 1 with 164 hits: 0 commits, 0 branches, 12 pickaxe, 28 head-file, 124 worktree-file. I dispositioned them by source. The `snap_moments` hits are wp4-session-start-draw's own plans, research and reviews (related: the table's origin, not this change). The `NOT_EXPORTED` and `test_export_coverage` hits are wp4-session-start-draw-r3's union review and its copies in other worktrees (related: it reports the same RT1 as a finding; nobody has fixed it). Commit hits of the change: none. `grep snap_moments` in `export.py` returns nothing, and `git log --all -S` shows only dad4878's own commit for the table. No other branch carries a fix.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - (a) `PERSONAL_DATA_MAP` has `"snap_moments": {"delivery": _N, "status": _N, "missed_reason": _N}` at `services/api/cotraining/app/erasure/model.py:146`. (b) `EXPORTED` runs `export.py:135-151` and `NOT_EXPORTED` `export.py:152-168`; neither names `snap_moments`. (c) `export_gaps` reports `"<table>: not exported and no reason"` for such a table (`tests/test_export_coverage.py:31-33`), so `test_every_personal_data_table_is_exported_or_excused` (:64) fails. (d) The negative controls assert exact lists: `== [...]` at `test_export_coverage.py:80, 85, 90, 95, 100, 105`, and each one passes `EXPORTED`/`NOT_EXPORTED` or `PERSONAL_DATA_MAP` unchanged, so a mapped table with no entry adds a second gap and breaks all six. With the one entry missing, 7 of 8 tests fail, as the union review measured. (e) `planned_minutes` is not in the planning `session` SELECT (`export.py:66-68`).

## Research Questions

1. What does the spec's design say about reading moments, and which role can read `snap_moments` (so which export options exist)?
2. Does `snap_moments` hold the user's personal data once a session has ended?
3. How should the negative controls change so a new mapped table does not break them?
4. Is `planned_minutes` in scope, and what does exporting it take?
5. Does the slice need a migration?

## Selected Approach

`snap_moments` goes into `NOT_EXPORTED` with a reason and a `(VERIFY David)` mark; the negative controls compare against a baseline gap list instead of an exact list; `planned_minutes` joins the planning `session` SELECT; no migration.

**Rationale:**

- The export runs as `ct_api` (W12n item 4, docs/DECISIONS.md:1092+), and revision 0015 gives `ct_api` INSERT on `snap_moments` and nothing else (`services/api/alembic/versions/0015_snap_moments.py`, docstring: "`ct_api` gets INSERT on `snap_moments` and nothing else there, so the API ... cannot read a moment, its time or how many exist"). W12a item 8 (docs/DECISIONS.md, wp4-session-start-draw section) repeats it: the port `SnapMomentStore` has no read method. Exporting any column would need a migration (a SECURITY DEFINER function like `ct_export_events`, or a new grant) that undoes the secrecy invariant for the API role. That is a security-model change this slice should not make.
- What the table holds is not the user's data in a form worth exporting today. `PERSONAL_DATA_MAP` lists only three code columns (`delivery`, `status`, `missed_reason`) and the model comment says "codes only, no free text and no user key; a moment belongs to a session row" (`erasure/model.py:144-145`). The only user-linked columns are `planned_session_id` and `fire_at`. `fire_at` is the secret instant, which must stay unreadable before it triggers (0015 docstring; W12a item 8). Nothing writes `triggered_at`, `status` beyond `scheduled`, or `missed_reason` yet: the moment job is the idle stub and "the moment job, push at a moment, capture" are named follow-ups behind the WP4 gate (W12a item 11). Before the gate every row is synthetic (W12a item 10). So there is nothing of the user's own to hand back today.
- This is a decision the spec does not settle: AC-9.2's text on moments is silent, and W12a item 11 only names "`planned_minutes` and moments in the data export (wp9)" as a follow-up, without a verdict. I record NOT_EXPORTED with a VERIFY for David and a named follow-up: once the moment job exists, export `delivery`, `status`, `missed_reason` and `triggered_at` of a moment of an ENDED session, without `fire_at`, through a read path for that role (a migration then; revision 0016 on 0015 if a later slice does it).
- Negative controls: let `_baseline = _gaps()` (the real gaps, empty on a green tree) and assert the planted case's message is in the result, and that the result equals `baseline + [planted]` sorted. That says "the planted table is reported, and nothing else is added", without hard-coding the real tree's state. A fully robust shape is `set(_gaps(...)) - set(_baseline) == {message}`; the planner may pick between the two.
- `planned_minutes` is the owner's own value, `ct_api` can already read it (`planned_sessions` is `_api(...)` at `grants.py:396-399` with table-wide SELECT; the union review confirmed), and W12a item 11 gives it to wp9. It costs one column in one SELECT plus a builder/db test assertion. It needs no migration.

**Pattern reference:** `export.py:135-168` (the registry's entry and reason style: `"game_facts": "... (VERIFY David)"`, `"reports": "... (VERIFY David, named follow-up)"`), and `tests/test_export_coverage.py:64-105` (the guard and its controls).

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/adapters/db/export.py`: add `"snap_moments": "..."` to `NOT_EXPORTED`; add `planned_minutes` to the planning `session` SELECT (:66-68).
- `services/api/cotraining/app/export/builder.py`: check whether the `session` record's fields are listed (only `grep` for `session`; I did not find a field list, so the builder may pass rows through; the implementer must confirm), and the README text if it names the session fields.
- `services/api/tests/test_export_coverage.py`: rewrite controls at :78-105; add a test that every `NOT_EXPORTED` reason of a secret-bearing table keeps its VERIFY mark if wanted (optional).
- `services/api/tests/db/test_export_store.py`, `services/api/tests/app/test_export_builder.py`: assert `planned_minutes` in a session record.
- `docs/DECISIONS.md` W12n section: reword item 4 (head is 0015 on main, this slice adds no revision), add `snap_moments` to item 5's excused list, add one round-1 line, and VERIFY for David on the moments.
- `services/api/AGENTS.md` if it lists excused tables or session fields (check).

## Evidence

### Codebase

- `services/api/cotraining/app/erasure/model.py:143-147` - `snap_moments` entry and its comment: codes only, no user key.
- `services/api/cotraining/adapters/db/export.py:135-151` - `EXPORTED`, no `snap_moments`; `:152-168` - `NOT_EXPORTED`, no `snap_moments`; `:171-179` - `EXPORT_READS`.
- `services/api/cotraining/adapters/db/export.py:63-69` - planning `session` SELECT lists columns explicitly and omits `planned_minutes`.
- `services/api/tests/test_export_coverage.py:22-46` - `export_gaps`; `:49-61` - `_gaps` helper with `tables`, `exported`, `excused` overrides; `:78-105` - six exact-list controls; `:64-68` - the real-tree guard.
- `services/api/alembic/versions/0015_snap_moments.py` (docstring lines 1-40) - grant matrix: `ct_api` INSERT only, `ct_jobs` SELECT, `ct_readonly` all but `fire_at`, `ct_erasure` none; `ct_api`/`ct_jobs` UPDATE `planned_sessions.planned_minutes`. `down_revision = "0014"`.
- `services/api/cotraining/adapters/db/grants.py:396-399` - `planned_sessions` for `ct_api` is `_api(update=..., delete=True)`; the table's SELECT is table-wide.
- `docs/DECISIONS.md:1074-1090` - W12a wp4-session-start-draw: item 8 (`fire_at` unreadable by the API), item 11 (names moments and `planned_minutes` in the export as wp9's follow-up); `docs/DECISIONS.md:1092+` - W12n: item 4 says `HEAD_REVISION` stays 0014 (stale on main), item 5 lists the excused tables.
- Round 0 review and the union review: `.rpi-tracking/reviews/2026-12-31/w12n-union-review-carried.md` (RT1 BLOCK, RT2 SUGGEST, RT3 NOTE). RT3 is already resolved in the staged tree (both DECISIONS sections present).

### External

- None needed.

### Conventions Observed

- An excused table carries a reason, and a not-yet-settled one ends with `(VERIFY David)` - `export.py:159-160, 164-167`.
- A slice that adds a mapped table adds its entry in the same slice - `export.py:131-134`.
- Decisions are numbered, with a round line, in the slice's DECISIONS section - `docs/DECISIONS.md:1089, 1090` (round lines of wp4-session-start-draw).

## Alternatives Evaluated

### Alternative A: export `snap_moments` columns of ended sessions

- Summary: add an `EXPORTED` entry, a group read of `delivery`, `status`, `missed_reason`, `triggered_at`, joined to the user's ended sessions, without `fire_at`.
- Pros: answers W12a item 11 in full; the user later sees their own moments.
- Cons: `ct_api` cannot SELECT the table, so it needs a migration (0016): a SECURITY DEFINER function or a grant, which weakens the invariant that the API cannot read a moment; every row is synthetic and no job writes beyond `scheduled`, so the export would be empty or hold only `scheduled` rows; "open session" filtering adds a rule that nothing yet tests.
- Rejected because: 0015's grants (docstring) and W12a item 8 make the API role unable to read it, and the benefit is nil before the moment job exists. It stays the named follow-up.

### Alternative B: leave the exact-list controls and add the entry only

- Summary: fix RT1 by the entry alone.
- Pros: smallest diff.
- Cons: the next mapped table breaks all six controls again, which is what RT1 showed (`test_export_coverage.py:80-105`).
- Rejected because: the task asks for controls robust to new tables.

### Alternative C: defer `planned_minutes` to a follow-up note

- Summary: record RT2 as open in DECISIONS.
- Pros: no change to the export shape.
- Cons: the value is the user's own, readable, and W12a item 11 assigns it to this wp; leaving it out is a known gap in the export that must land before real users (AC-9).
- Rejected because: the cost is one column and two assertions; the planner may still choose C if the builder has a closed field list that needs a contract change.

## Open Decisions for the User

- Moments in the export - recommendation: NOT_EXPORTED now, with the reason above and a named follow-up in the moment-job slice (export an ended session's moments without `fire_at`, through a new read path, revision 0016 or later). Alternative: Alternative A, which needs a grant change on a secrecy-critical table. VERIFY David; the spec does not settle it.
- `planned_minutes` - recommendation: export it in the planning `session` record this round (the user's own length for their Start); if David prefers not, remove one column.
- Partner's-side data remains as round 0 decided (W12n items 2 and 3 stay VERIFY).

## Potential Next Research

- The moment job's export read path - Reason: once moments get a `triggered_at` and a `status` beyond `scheduled`, they hold behaviour data of the user. Reference: W12a item 11.
- A column-level export guard - Reason: the per-table guard cannot see a new column of an exported table (union review RT2, follow-up). Reference: `w12n-union-review-carried.md`.
