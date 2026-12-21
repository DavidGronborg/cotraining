<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: implement:wp2-event-store-roles-r3 -->
# Changes: wp2-event-store-roles round 3 (scan-clean tracking artefacts, allowlist entry)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-r3-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy "pause" governs the workflow's gates, not phase pauses inside Implement)

Text rule kept in this log: the old revision-0001 environment-variable prefix constant and the credential-URL placeholder are described, never reproduced.

## Summary

Round 3 is **blocked** on its main item. The only two live secret-scan findings on the staged tree are lines 24 and 53 of the round-2 research artefact, and every line the plan rewords (round-2 research 24, 44, 53, 57; round-1 plan 98; round-3 research 59) sits under `.rpi-tracking/research/**` or `.rpi-tracking/plans/**`, which this stage's STAGE-INPUT `forbid` list names. The plan's own fallback (Open Decisions: "at minimum r2 research 24 and 53") needs the same forbidden file. So Phase 1 and the entry deletion are not done; this stage took the part of the fallback it may take: the placeholder allowlist entry stays unchanged, and `docs/DECISIONS.md` gains W2 decision 16, recording why no `rules` list was added (F-m1, verified) and why the entry is kept until the quoting lines are reworded (F-m2). `services/api/AGENTS.md` and the tzdata pin were checked and left unchanged. `node scripts/check.mjs --full --keep-going` passes every step except the secret scan, which still reports the 2 findings in the round-2 research.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r3-changes.md` — this log.

### Modified

- `docs/DECISIONS.md` — W2 decision 16 added after decision 15: the entry format supports `rules` on a `value` entry, narrowing breaks the stale-entry test in `scripts/secret-scan.test.mjs` (not this slice's file); the entry is kept until a stage that may edit research and plan artefacts rewords the quoting lines, after which `staleEntries` forces its removal; describe-never-quote rule; AGENTS.md and tzdata checked and unchanged. Decision 15 left as it is: under the fallback its sentence about the added entry stays true.

### Removed

- None.

Staged, not changed: `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-r3-plan.md` and `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r3-research.md` (predecessor artefacts, staged with `git add` per the task's verification instruction so the scan reads them; their content is untouched).

## Validation

### Install

- `npm ci` — pass (exit 0).
- `uv sync --project services/api` — pass (installs `tzdata==2026.6` among the rest).

### Phase 1 and 2 probes

- In-memory probe (a script in the session temp directory importing `scripts/secret-scan.mjs`): the fourth `ALLOWLIST` entry narrowed to `rules: ['url-credentials']`, applied to the stale-entry test's fixture line (the entry's match quoted under a secret-named key) — one `generic-assignment` finding; with the entry as it is — none. Confirms research Q2 and the reason in decision 16.
- Negative control (plan Step 3.5): a line formed by string concatenation in the probe with the placeholder shape, scanned with the first three entries only — one `url-credentials` finding. The rule itself is intact.

### Phase 3: Project-wide validation

- `git add -A .rpi-tracking docs` — the r3 research, r3 plan, this log and the DECISIONS edit are staged; nothing committed.
- `node scripts/secret-scan.mjs` — **fail**, exit 1: `231 files, 2 findings`, both `generic-assignment` on `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md` lines 24 and 53 (the same two the research found; no new finding from this round's staged artefacts, no stale entry).
- `node scripts/check.mjs --full --keep-going` — exit 1, `1 step(s) failed`: the secret scan (above). Every other step ok: postgres up, scripts test (`fail 0`, including the stale-entry end-to-end test), infra verify self-test, infra verify (Bicep build, 0 findings), uv sync, ruff check, ruff format, mypy, pytest (`299 passed`, database tests required via `COTRAINING_REQUIRE_DB=1`), scan, contracts, mobile lint, mobile typecheck, mobile test (`170 passed`), compose smoke (`GET /health` 200, then down). So the rebased tree, including tzdata beside dom-time-rules, is green apart from the scan.
- `git grep` check for the placeholder (plan §Success Criteria) — not run as a pass criterion: the placeholder still occurs in the forbidden artefacts and in `scripts/secret-scan.mjs`, by design of the fallback.

### Manual verification (pending human)

- The reworded lines still say what they said, minus the literal — How to verify: not applicable this round (no line reworded; blocked) — Status: **pending human verification** once the rewording is done.
- `services/api/AGENTS.md` reads correctly for this slice and dom-moment-draw — How to verify: read its Overview (line 5) and the Boundaries and Commands sections. Implement read them: the Overview names `cotraining.domain.moment_draw` with "include" (non-exhaustive), Boundaries carry `cotraining.adapters.db` and `run_command`, Commands carry the alembic and database-test lines; no duplicate or contradicting text — Status: **pending human verification**.
- DECISIONS 15 and 16 record the choice and the reason `rules` was not added — How to verify: read `docs/DECISIONS.md` W2 — Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[?]` | r2 research lines 24, 53: path under `forbid` (`.rpi-tracking/research/**`); see Blockers |
| Step 1.2 | `[?]` | r2 research lines 44, 57: same |
| Step 1.3 | `[?]` | round-1 plan line 98: path under `forbid` (`.rpi-tracking/plans/**`) |
| Step 1.4 | `[?]` | r3 research line 59: path under `forbid`; with the entry kept the line is covered and scans clean |
| Step 2.1 | `[?]` | entry not deleted: it is still needed while Phase 1 is undone (deleting it adds `url-credentials` findings); fallback taken |
| Step 2.2 | `[x]` | fallback: decision 15 left unchanged, its sentence about the added entry stays true |
| Step 2.3 | `[x]` | `docs/DECISIONS.md` W2 decision 16, fallback wording (why no `rules`, why the entry stays for now) |
| Step 3.1 | `[x]` | `npm ci`, `uv sync`, staged `.rpi-tracking` and `docs`; no commit |
| Step 3.2 | `[?]` | scan: 2 findings, both in the forbidden r2 research; see Blockers |
| Step 3.3 | `[x]` | scanner and ci tests run inside `check.mjs` "scripts test": `fail 0` |
| Step 3.4 | `[?]` | `check.mjs --full --keep-going`: every step ok except the secret scan |
| Step 3.5 | `[x]` | negative control: one `url-credentials` finding without the entry |
| Step 3.6 | `[x]` | nothing minor to fix in writable files; the remaining failure is the blocker |
| Step 3.7 | `[x]` | this log, staged; describes, never quotes |

## Additional or Deviating Changes

- Took the plan's fallback (research Alternative B) instead of the selected approach, and only the part of it within this stage's paths.
  - Reason: STAGE-INPUT `forbid` names `.rpi-tracking/research/**` and `.rpi-tracking/plans/**`; every line to reword is there. The plan's Open Decisions anticipated a stage that may not edit them.
  - Trace: plan §Open Decisions, Steps 1.1 to 2.3.
- `delivery/<slug>/STATUS.json` not written: this is a worktree of the external repository, which has no `delivery/` tree; telemetry went through `fabrikken_emit_event` instead.
  - Trace: out-of-band (agent procedure step 6).

## Blockers

- **F-C1 / F-M1 still open: the committed-plus-staged tree fails `node scripts/secret-scan.mjs` with 2 `generic-assignment` findings, lines 24 and 53 of `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md`.** This implement stage may not write that path (STAGE-INPUT `forbid: .rpi-tracking/research/**`), and the task item 1 that assigns the rewording conflicts with that list. Options: (a) the main session (or a stage whose `writes` include the tracking artefacts) rewords r2 research lines 24 and 53 as plan Step 1.1 says, and, to finish the selected approach, also lines 44 and 57, round-1 plan line 98 and r3 research line 59 (Steps 1.2 to 1.4), then deletes the fourth `ALLOWLIST` entry (Step 2.1) and updates decisions 15 and 16 to say the entry was dropped; (b) the same rewording of lines 24 and 53 only, keeping the entry and decision 16 as written now (the fallback, F-m2 accepted as a minor); (c) rerun this implement stage with the research and plan prior-round artefacts removed from `forbid`. Recommended: (b) as the smallest change that turns the scan green, then (a) as a follow-up if David wants the scanner at its pre-round-2 strength. Whoever rewords must describe the constant (revision 0001's former module-private environment-variable prefix constant, whose name held the password word, valued at the environment-variable name stem) with no `=` or `:` after a secret-named identifier.

### Conformance rerun (same run, same date)

- The workflow reran this stage with the one cause "af-implementer reported ok=false". STAGE-INPUT `forbid` is unchanged (it still names `.rpi-tracking/research/**` and `.rpi-tracking/plans/**`), so the blocker above still holds and this rerun cannot clear it without writing a forbidden path. Re-verified: `node scripts/secret-scan.mjs` on the staged tree, `234 files, 2 findings`, the same two r2 research lines, exit 1; no other file changed since the first pass.
- An option this stage could take inside its own paths and did not take: a `path` allowlist entry in `scripts/secret-scan.mjs` for the r2 research file, narrowed to `generic-assignment` (the format supports it, `allowedBy`). W2 decision 15 rejected path entries, and the review asked for rewording, so taking it would be inventing a different approach; it is listed as option (d) for the decider: smallest change, but it silences every `generic-assignment` match in that one frozen tracking file.

## Release Summary

Not complete: one file changed (`docs/DECISIONS.md`, decision 16) plus this log; no source, schema or dependency change in round 3. No migration, no cloud call, no remote. The slice stays unmergeable until the two r2 research lines are reworded, because `check.mjs` (and so `--full` on main) fails on the secret scan.
