<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp5-rescue-api-r2 | agent: research:wp5-rescue-api-r2 -->
# Research: wp5-rescue-api-r2 (round 2: union F-C1, `WeekResponse.rescues` typed as required)

**Commit:** 9a0a9e628ef7e3985e5ba0020590f09f2a75dbd3 (round 1's diff staged on top, uncommitted)
**Branch:** run/wp5-rescue-api-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp5-rescue-api-r2)
**Date:** 2026-12-27

Round 1 added `rescues: list[SessionResponse] = []` to the week response. The generated client types it as required, so main's `week()` fixture in `apps/mobile/lib/testing/fixtures.ts` (a `WeekResponse` literal with no `rescues`) fails `mobile typecheck` with TS2741 (W7c union review F-C1, Critical). This research picks the smallest fix and records how to verify it. Round 1's behaviour is not to change.

## Scope and Success Criteria

- Scope in: make `rescues` optional in the generated client type, regenerate the contracts, add a new decision to the slice's W7 section, re-run round 1's negative controls and the F-C1 control. Out: any other behaviour of round 1; mobile code (wp5-manual-checkin-mobile builds `WeekResponse` literals in parallel).
- Assumptions: the staged round 1 tree is the baseline; `npm ci` at the root and `uv` are needed before checks (no `node_modules` in the worktree today); Docker is available for `--full`.
- Success criteria for this research:
  - the planner can edit one declaration and regenerate without re-investigating the cause;
  - the cause of the "required" typing is shown, not assumed.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp5-rescue-api-r2 --repo <worktree> --term "rescues: list" --term wp5-rescue-api --term 0007_rescue` exited 1 with 35 hits. All are the same slice's round 1 (other worktree `af-wt/wp5-rescue-api`, its tracking files, and commits that merely name the slice in their messages: 9a0a9e6 the W7c union review log, 9490a58, 2229f5a, 6d416a4, which are other slices of the same wave) or the union review that raised F-C1 (HEAD:.rpi-tracking/reviews/2026-12-27/wf-wave-wp0-hosted-jobs-db-union-review.md). Related, not the same change: round 1 itself (unmerged, staged here). No branch or commit makes `rescues` optional.
- Task kind: new - STAGE-INPUT `taskKind` (authoritative); the slice's round 1 is staged and unmerged, so no behaviour on main is being changed.
- Premise: N/A - new work. The facts the fix rests on were checked anyway: the model declares `rescues: list[SessionResponse] = []` at `services/api/cotraining/http/planning.py:157`; the schema carries `"default": []` for it (`packages/contracts/openapi.json:1355-1362`) and the generated type has no `?` (`packages/contracts/src/schema.d.ts:1175-1179`); the fixture literal has no `rescues` (`apps/mobile/lib/testing/fixtures.ts:161-174`), hence TS2741; `rescue_of` is `rescue_of?:` (`schema.d.ts:1078`) with no schema default (`openapi.json:1101-1112`).

## Research Questions

- Why does `rescues` come out required while `rescue_of` comes out optional? Answer: openapi-typescript treats a property that carries a schema `default` as always present (its default-non-nullable behaviour), whatever `required` says. `rescues` is absent from the model's `required` list but has `"default": []`; `rescue_of` has none. Evidence: the two excerpts above. Confirmed by running pydantic here (read-only, scratchpad script, `uv run --project services/api --frozen`): `list[S] = []` gives `{"default": [], ...}` and `Field(default_factory=list)` gives `{"items": ..., "title": ...}` with no `default`, and neither is in `required`.
- Can the fix live in the generated client type, as the task prefers? Yes, by changing the model declaration, not the generated files (they are generated and never edited by hand: `packages/contracts/AGENTS.md`, Boundaries).
- Does anything read `rescues` today that an optional type would break? No: `grep rescues apps/mobile` finds nothing, and decision 1 says "no app reads a week response yet" (`docs/DECISIONS.md:561`). Python-side behaviour is unchanged: the response still always carries the list (`planning.py:224` builds it for every week).

## Selected Approach

Declare the field `rescues: list[SessionResponse] = Field(default_factory=list)`, regenerate the contracts, and record the choice as decision 14 in the slice's W7 section.

**Rationale:** the schema loses `"default": []`, so the generator emits `rescues?: components["schemas"]["SessionResponse"][];`, the same shape `rescue_of` already has, and the main fixture and the parallel slice's literals type-check unchanged. The runtime response is identical (the route always sets the list, `planning.py:224`, and the default is still an empty list for a constructed model). No fixture or mobile file is touched, so file ownership stays as round 1.

**Pattern reference:** `rescue_of` at `services/api/cotraining/http/planning.py:127-130` and W7 decision 10 (`docs/DECISIONS.md:570`): optional in the contract so older clients and fixtures read a type unchanged. `Field` is already imported (`planning.py:19`).

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/http/planning.py:157` - the one declaration; the comment above it (lines 154-156) may say the schema carries no default on purpose.
- `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` - regenerated with `npm run generate -w @cotraining/contracts` (needs `npm ci` first); expect only the removal of the `default` lines and `@default []` and the `?`.
- `docs/DECISIONS.md` - add decision 14 to "W7 decisions (slice wp5-rescue-api, 2026-12-27)" (lines 557-573, after 13); decision 1's sentence at line 561, "the generated client types it as always present, which holds for every response", is now wrong and needs one amended clause pointing to decision 14. Keep the keep-both resolution of the rest of the file.
- `services/api/AGENTS.md` line 5: leave as is unless it states the field as required (not checked in depth; keep both edits).
- Tests: a contract test that `rescues` is not in the week schema's `required` and has no `default` would pin it; round 1's route tests (`tests/http/test_rescue_routes.py`) stay unchanged.

## Evidence

### Codebase

- `services/api/cotraining/http/planning.py:127-130` - `rescue_of: UUID | None = None`, optional by design (W7c).
- `services/api/cotraining/http/planning.py:150-157` - `WeekResponse`; `rescues: list[SessionResponse] = []` at 157.
- `services/api/cotraining/http/planning.py:224` - `rescues=[session_response(r) for r in view.rescues]`, always set.
- `packages/contracts/openapi.json:1355-1362` - `rescues` with `"default": []`; `:1101-1112` - `rescue_of` with no default.
- `packages/contracts/src/schema.d.ts:1175-1179` vs `:1078` - required `rescues` versus optional `rescue_of`.
- `apps/mobile/lib/testing/fixtures.ts:161-174` - `week()` literal without `rescues`, typed `Schemas['WeekResponse']`.
- `packages/contracts/scripts/generate.mjs:14-45` and `check-stale.mjs:1-30` - one generate command; the stale check regenerates and byte-compares and then runs tsc, so a hand edit or a missed regeneration fails `check`.
- `scripts/check.mjs:1-14` - `--full` starts compose postgres, runs `--fast` (contracts, mobile typecheck, mobile test, copy-catalogue) and the compose smoke; it refuses to start when compose project `cotraining` is already running.
- `docs/DECISIONS.md:561, :570` - decisions 1 and 10 of the slice.

### External

- None. The openapi-typescript behaviour (a `default` makes a property non-optional) is inferred from the two generated outputs in this repo and the pydantic schema runs above, not from its documentation; the planner should rely on the regenerated diff, not on the claim.

### Conventions Observed

- Generated files are never edited by hand and are committed with the change (`packages/contracts/AGENTS.md`).
- Each W7 slice records unattended choices as numbered decisions in `docs/DECISIONS.md` (sections at lines 482, 501, 522, 533, 545, 557).
- Negative controls are restored with `git checkout --` (task text); round 1's staged tree means `git checkout --` on a staged-but-modified file restores the index copy, which is round 1's, as wanted.

## Alternatives Evaluated

### Alternative A: `rescues: [] ` fixture edit

- Summary: add `rescues: []` to `week()` in `apps/mobile/lib/testing/fixtures.ts`.
- Pros: one line; typed contract stays "always present".
- Cons: edits a file outside the slice's ownership; every parallel `WeekResponse` literal (wp5-manual-checkin-mobile) would hit the same TS2741 after merge.
- Rejected because: the task prefers the contract-side fix, and the contract-side fix is possible (see above). Kept as the fallback only.

### Alternative B: generator flag to make defaulted properties optional

- Summary: run openapi-typescript with its default-non-nullable option off.
- Pros: one flag.
- Cons: changes the typing of every defaulted field in the contract (for example `"default": false` at `openapi.json:8, :317, :848` and `"default": 4` at `:620`), which is round 1's scope and more; touches `generate.mjs`.
- Rejected because: wider than the one field and changes unrelated client types.

### Alternative C: `json_schema_extra` to delete the default

- Summary: strip the default in the schema by a hook.
- Rejected because: `Field(default_factory=list)` gives the same schema with no extra mechanism (shown by the pydantic run).

## Open Decisions for the User

- None blocking. Taken unattended on the task's stated preference: contract-side optional field (decision 14); fixture fallback not used. David may override.

## Potential Next Research

- Whether other `= []` or `= <literal>` response fields in the API are typed required for the same reason and could trip a client literal - Reason: the same generator rule applies to `"default": false` and `"default": 4` fields. Reference: `packages/contracts/openapi.json:8, :317, :620, :848, :1226, :1259`.
