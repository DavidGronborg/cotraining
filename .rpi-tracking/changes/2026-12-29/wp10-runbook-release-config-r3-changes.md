<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: implement:wp10-runbook-release-config-r3 -->
# Changes: wp10-runbook-release-config rework round 3 (union review F-M1, F-m1)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp10-runbook-release-config-r3-plan.md`
**Implementation date:** 2026-12-29
**Cadence:** run-to-handoff (unattended, wf-wave, autonomy `pause`)

## Summary

Docs-only rework round 3 of slice wp10-runbook-release-config, fixing the wave W10b union review's F-M1 and F-m1 (`C:/dev/af-wt/w10b-union/.rpi-tracking/reviews/2026-12-28/wf-wave-wp9-report-block-admin-r2-union-review.md`). `docs/STORE-METADATA.md` no longer says reporting and blocking are missing: it describes what sibling slice wp9-report-block-admin builds in the same wave, citing that slice's W10 decision numbers (re-read from its staged tree `C:/dev/af-wt/wp9-report-block-admin-r3/docs/DECISIONS.md`, read only). Report and Block appear on the partner's profile and checked-in sessions. The admin review queue has a 24-hour target and legal holds. Snap and chat reports come after the WP4 gate. The doc also says what stays VERIFY (David). The privacy and data-safety rows name the new records, and the Danish listing uses "konsekvenser". `docs/RUNBOOK.md` adds the report queue and its 24-hour target to the on-call checks, a signal line, and two open items. `docs/DECISIONS.md` records the round as item 8 of the slice's own W10 section. Verification for this repository comes from its `CLAUDE.md`: `node scripts/check.mjs`.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-29/wp10-runbook-release-config-r3-changes.md`: this log

### Modified

- `docs/STORE-METADATA.md`: Danish listing "jeres indsats" becomes "jeres konsekvenser". The User-generated content bullet now describes the built reporting, blocking, admin queue (24-hour target), legal holds and the snap and chat reports after the WP4 gate, and ends with a VERIFY (David). The VERIFY row "Not built (WP9)" is replaced by one asking whether the built feature meets the stores' UGC rules (Before listing). A new VERIFY row asks whether reports, blocks and holds change a privacy or data-safety answer (Each submission). The Apple user-content row and the Play user-generated content row name reports, blocks and legal holds, with no Yes/No cell changed. A sentence after the Apple "Not collected" paragraph explains this. The deletion bullet now says `DELETE /me` does not yet erase those records.
- `docs/RUNBOOK.md`: the Signals list adds "a user report, which arrives only in the admin report queue". On-call basics gains a **Report queue** bullet (`/admin/reports`, screen 25, 24-hour target, `due_at`, overdue computed on read, nothing pushes David, admin sign-in via `COTRAINING_ADMIN_SUBJECTS` and a 15-minute token, 404 until the hosted wiring exists, close outcomes, legal holds, D6). The Weekly bullet adds "Daily once any real user exists: the report queue". Open items gain the hosted `COTRAINING_ADMIN_SUBJECTS` wiring and a waiting-report signal, queue paging and rate limits.
- `docs/DECISIONS.md`: item 8 is added after item 7 in `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)`. The diff has one added line and no removed or changed line (RT4).

### Removed

- None.

## Validation

### Phase 1-3: docs

- `grep -rn "no reporting or blocking\|Not built (WP9)\|indsats" docs/STORE-METADATA.md docs/RUNBOOK.md`: pass (no output, exit 1)
- `grep -c "Rework round 3 (union review" docs/DECISIONS.md`: pass (1)
- `git diff -- docs/DECISIONS.md`: pass (one `+` line, no `-` line)
- Line endings: the three docs stay CRLF throughout in the Windows tree (every line counted). Git stores LF.

### Phase 4: Project-wide validation

- `git -C C:/dev/af-wt/wp10-runbook-release-config-r3 add -A docs .rpi-tracking`, then `node scripts/check.mjs`, three runs. Run 1: **exit 1**, only `contracts` failed ("openapi-typescript is not installed: run `npm ci`"), because the fresh worktree had no `node_modules`; pytest 1866 passed. Then `npm ci` (exit 0), as `CLAUDE.md` says. Run 2: **exit 1**, only `mobile test` failed: `components/PactBand.test.tsx` StreakChip "draws %j with its words and its own mark" exceeded jest's 5000 ms timeout on the cold run (1367 of 1368 passed). That is the same cold-run timeout round 2 recorded, in a file this docs-only slice does not touch. `npm test -w @cotraining/mobile -- --ci PactBand` alone: 42 of 42. Run 3: **exit 0**, `check: all 18 steps ok (--fast)`, mobile 1368 of 1368, secret scan ok.
- Scope: `git diff --cached --name-only 94c4633`: pass. Outside `docs/` and `.rpi-tracking/` it lists only rounds 1-2's `CLAUDE.md`, `apps/mobile/AGENTS.md`, `apps/mobile/eas-submit.test.ts` and `apps/mobile/eas.json`; this round changed none of them.

### Manual verification (pending human)

- Every claim about wp9 matches wp9's staged W10 decisions (2-5, 7, 8, 10, 11, 13, 17, 18). How to verify: read the new STORE-METADATA and RUNBOOK lines beside `C:/dev/af-wt/wp9-report-block-admin-r3/docs/DECISIONS.md` W10 section. Status: **pending human verification**. The implementer re-read the section and found no mismatch.
- No other DECISIONS block changed. How to verify: read the `docs/DECISIONS.md` diff. Status: **pending human verification**.

## Rework 3

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (union RT1) | `docs/STORE-METADATA.md` | UGC bullet and VERIFY row describe the built Report and Block, the 24-hour admin queue, legal holds, snap and chat reports after the WP4 gate, and what stays VERIFY (David). The privacy and data-safety rows and the deletion bullet name the records. "konsekvenser" replaces "indsats" (task, main 557197c). |
| F-m1 (union RT2) | `docs/RUNBOOK.md` | On-call basics carry the report queue and its 24-hour target, with a daily check once real users exist. There is also a signal line and two open items. |
| Round record | `docs/DECISIONS.md` | Item 8 in the slice's own W10 section. |

## Plan step status

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `docs/STORE-METADATA.md` Danish listing line, "konsekvenser" |
| Step 1.2 | `[x]` | UGC bullet rewritten with wp9 decision numbers |
| Step 1.3 | `[x]` | VERIFY row replaced, "Before listing" kept |
| Step 1.4 | `[x]` | New VERIFY row after it, once |
| Step 1.5 | `[x]` | Apple user-content row extended; sentence after "Not collected" paragraph |
| Step 1.6 | `[x]` | Play user-generated content row extended |
| Step 1.7 | `[x]` | Deletion bullet clause |
| Step 2.1 | `[x]` | `docs/RUNBOOK.md` Report queue bullet after Crash reporting |
| Step 2.2 | `[x]` | Weekly bullet appended |
| Step 2.3 | `[x]` | Signals line added; the previous line's "." became ";" to keep the list's punctuation |
| Step 2.4 | `[x]` | Two open items |
| Step 3.1 | `[x]` | `docs/DECISIONS.md` item 8 |
| Step 4.1 | `[x]` | `check.mjs` exit 0 on its third run (after `npm ci`, then one cold jest timeout outside the slice) |
| Step 4.2 | `[x]` | scope check, see Validation |
| Step 4.3 | `[x]` | stale-claim grep prints nothing |
| Step 4.4 | `[x]` | no minor issue found; tables keep their column counts |

## Additional or Deviating Changes

- The plan's line numbers for the Apple and Play rows (124, 145) were 122 and 143 in this tree. The edits went to the named rows (`User content: other user content`, `App activity: other user-generated content`).
  - Reason: line drift; the row names are unambiguous.
  - Trace: Steps 1.5, 1.6
- In the Signals list, "a tester's report." became "a tester's report;" because a new item now follows it.
  - Reason: the list's own punctuation.
  - Trace: Step 2.3

## Blockers

None.

## Release Summary

Three docs changed (`docs/STORE-METADATA.md`, `docs/RUNBOOK.md`, `docs/DECISIONS.md`) plus this log. No code, config, test, `services/`, `apps/` or `scripts/spikes/` path changed this round. There was no deploy and no store, `az`, `gh`, `eas` or git remote call. The new text is correct only if wp9-report-block-admin lands in this same wave. If it does not, revert these lines to round 2's text (DECISIONS item 8 says so). Open for David: whether the built reporting meets Apple's and Play's UGC rules (before listing), whether reports, blocks and holds change a privacy or data-safety answer (each submission), and the hosted `COTRAINING_ADMIN_SUBJECTS` wiring.
