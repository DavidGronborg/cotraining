<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: research:wp10-runbook-release-config-r3 -->
# Research: wp10-runbook-release-config rework round 3 (union review F-M1, F-m1)

**Commit:** 94c463362d05d55a3d019372e365e1318696575c
**Branch:** run/wp10-runbook-release-config-r3
**Repo:** cotraining
**Date:** 2026-12-29

Round 3 of slice wp10-runbook-release-config. The wave's union review (`C:/dev/af-wt/w10b-union/.rpi-tracking/reviews/2026-12-28/wf-wave-wp9-report-block-admin-r2-union-review.md`) found that wp10's store and operations docs contradict the sibling slice wp9-report-block-admin, which builds reporting and blocking. This research records exactly what wp9 builds (read from its staged tree `C:/dev/af-wt/wp9-report-block-admin-r3`, read only) and which lines of wp10's docs change. Docs only: no `services/`, `apps/` code or `scripts/spikes/` edit. Line numbers cite the wp10 worktree (rounds 1 and 2 staged on 94c4633) unless a path says wp9.

## Scope and Success Criteria

- Scope in: `docs/STORE-METADATA.md` (F-M1: the UGC line 159, the VERIFY row 182, the privacy and data-safety answers for the new records, the Danish forfeit word at line 39), `docs/RUNBOOK.md` (F-m1: the report queue in the on-call checks and open items), and the slice's section `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)` in `docs/DECISIONS.md` (783-793) with a rework round 3 entry. Out: any code, `eas.json`, `RELEASE-*.md`, wp9's own files, deploys, store or `az`/`gh`/`eas` calls.
- Assumptions:
  - wp9-report-block-admin-r3 lands in this same wave (the union review says: if it does not, the current text stands). The docs describe the merged tree and name wp9 as their source.
  - The sibling's staged tree is the description of record; it may change in its own round. Every claim below cites its `DECISIONS.md` W10 decision numbers so the implementer can re-check them.
  - Under D6 only synthetic accounts exist, so no report has been filed; the docs say so.
- Success criteria:
  - The planner can write each edit from the table in Selected Approach without re-reading wp9.
  - After the edit no line of `STORE-METADATA.md` or `RUNBOOK.md` says reporting or blocking is not built, and `node scripts/check.mjs` exits 0 with the slice staged.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` (platform) crashed (exit 128) on a stale worktree path (`wp9-erasure-export-retention-r2`, "prunable"), so the search was repeated by hand as the skill allows: `git log --all -i -F --grep=wp10-runbook-release-config` hits only this slice's own branches `run/wp10-runbook-release-config`, `-r2`, `-r3` (rounds 1 and 2, same change, unmerged); `git ls-tree main docs/STORE-METADATA.md docs/RUNBOOK.md` prints nothing, so main holds neither doc; `git log --all --grep="Report and Block"` finds no commit. Round 3's own edit exists nowhere.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the review's claims hold at this commit: `docs/STORE-METADATA.md:159` says "There is no reporting or blocking yet (WP9)"; `docs/STORE-METADATA.md:182` is the row "Reporting and blocking required for user-generated content | Not built (WP9) | AC-9.4 | Before listing"; `docs/RUNBOOK.md:68-75` (On-call basics) lists no report queue (grep for report, admin, queue finds only "a tester's report" at line 42 and crash reporting at 72, 82); wp9 builds the feature (`C:/dev/af-wt/wp9-report-block-admin-r3/docs/DECISIONS.md:783-813`, `services/api/cotraining/settings.py:167` `report_review_hours: int = 24`, `apps/mobile/features/report/` and `features/admin/AdminReportsScreen.tsx` staged). The forfeit-word claim also holds: main 557197c is the base of this worktree, `docs/DECISIONS.md:770` (wp8-forfeit-word decision 1) makes "Konsekvens" the Danish word, `apps/mobile/lib/i18n/da.ts:68` (wp9 tree, same main) has `forfeits: 'Konsekvenser'`, and `docs/STORE-METADATA.md:39` still says "jeres indsats".

## Research Questions

1. What exactly does wp9 build, so the store and runbook docs can state it truthfully? (answered in Evidence, Codebase)
2. Which lines of wp10's docs are wrong or silent once wp9 lands? (STORE-METADATA 39, 159, 182, the privacy and data-safety sections; RUNBOOK 68-82)
3. Do reports, blocks and legal holds change a privacy-label or data-safety answer? (the record does not settle it: see Open Decisions)
4. Does the metadata use the old Danish forfeit word? (yes, line 39 only; the other docs have no Danish forfeit word)
5. What does the DECISIONS entry look like? (item 8 in the existing section, same pattern as the round 2 item 7)

## Selected Approach

Rewrite the stale lines in place, add one new row group for the new records, add the queue to the runbook, and record rework round 3 as item 8 of the slice's existing W10 decisions section. Docs only.

**Rationale:** the union review's recommended actions are exactly docs edits in the wp10 slice (union review F-M1, F-m1). The facts to state are all in wp9's DECISIONS W10 decisions, so nothing needs inventing; what the record does not settle (whether a store counts the new records as another data type, whether a store requires more than this) stays VERIFY (David), as wp10's own convention does (`docs/STORE-METADATA.md:7-9`, the VERIFY table).

**Pattern reference:** round 2's treatment of a changed fact: `docs/DECISIONS.md:792` item 7 (a short list of what changed and where) and the "In this build" / "Planned" two-column rule (`docs/DECISIONS.md:789` item 4, `docs/STORE-METADATA.md:8`).

**Implementation impact (preview, not a plan):**

| File | Line (wp10 tree) | Change |
| --- | --- | --- |
| `docs/STORE-METADATA.md` | 39 | Danish "jeres indsats" becomes "jeres konsekvenser" (the app's recap heading is "Konsekvenser", `da.ts:68`; decision 1 of wp8-forfeit-word, `DECISIONS.md:770`). English "forfeits" (line 71) stays. |
| `docs/STORE-METADATA.md` | 159 (UGC bullet) | Replace "There is no reporting or blocking yet (WP9)" with what this build has: Report on the partner's profile and on a partner's checked-in session; Block on the profile while the pact can still end (pending, active, paused); report reasons are a closed code list (harassment, unsafe, other), never free text; reports land in a hidden admin queue with a 24-hour review target; a legal hold can freeze a report's target. Reports on snaps and chat messages arrive after the WP4 gate with those features. What stays open: VERIFY (David) whether the stores want more than this before listing beyond internal testing (for example a visible in-app contact route, or a published review process). |
| `docs/STORE-METADATA.md` | 182 (VERIFY row) | Replace "Not built (WP9)" with: built for profile and sessions (AC-9.1, wp9-report-block-admin); snap and chat reports follow the WP4 gate; David decides whether this satisfies Apple's and Play's UGC rules before listing beyond internal testing. Source column: `AC-9.1`, `AC-9.4`, `docs/DECISIONS.md` W10 decisions of wp9. Keep the "Before listing" date. Add one row: "Whether reports, blocks and legal holds change a privacy or data-safety answer | Not settled | This doc | Each submission". |
| `docs/STORE-METADATA.md` | Apple table 121-133, Play table 142-151, text after each | Add, under the existing "User content: other user content" row and Play's "App activity: other user-generated content" row, the new records in the "What it is" or note: a report (reporter id, target kind and id, pact id, reason code, status, outcome, timestamps), a block (blocker, blocked person, pact), a legal hold (subject, placed, released). Both rows already say Yes, linked to the user, no tracking, app functionality, so the *type* of answer does not change; say that, and mark whether a store wants these as a separate type VERIFY (David). State that a reported person is not told who reported or that they were reported, and a blocked person is not told (wp9 decisions 5 and 7). |
| `docs/STORE-METADATA.md` | 153 (Deletion request) | The sentence names `wp9-erasure-export-retention` (account deletion). Add one clause: reports, blocks and holds are not erased by `DELETE /me` yet; their retention and erasure belong to `wp9-erasure-export-retention` (wp9 follow-ups, `DECISIONS.md:813`), VERIFY (David). |
| `docs/RUNBOOK.md` | 68-75 (On-call basics) | Add a bullet: **Report queue:** the admin review queue (`/admin/reports`, screen 25; hidden, linked from nowhere) has a 24-hour review target; `due_at` is the filing time plus 24 hours and "overdue" is computed when the queue is read; **nothing pushes David**, so the target is met only if he opens it, at least daily while any real user exists. It needs the admin sign-in (Apple or Google token whose subject is in `COTRAINING_ADMIN_SUBJECTS`; the admin token lives 15 minutes, no refresh); until that setting is wired in the hosted environment every admin sign-in answers 404 and the queue cannot be opened. Under D6 only synthetic accounts exist, so nothing is filed: low impact today. Closing a report needs an outcome (no action, action taken); a legal hold on a report's target is placed and released from the same queue. Also change the "Weekly" bullet or add "Daily once real users exist: the report queue". |
| `docs/RUNBOOK.md` | 77-82 (Open items) | Add: the hosted `COTRAINING_ADMIN_SUBJECTS` wiring (Key Vault value, `infra/`; wp9 left `infra/` untouched, decision 8); a way to know a report is waiting (nothing pushes today, paging of the queue and a rate limit on `POST /v1/reports` are wp9 follow-ups). In the Signals section (before line 60) add "a tester's report" stays as is, and name that a user report arrives only in the queue. |
| `docs/DECISIONS.md` | after item 7 (line 792) in the slice's W10 section | Item 8: rework round 3 (union review of wave W10b, F-M1 and F-m1; branch `run/wp10-runbook-release-config-r3`): what changed in STORE-METADATA and RUNBOOK, the assumption that wp9 lands in this wave, what stays VERIFY (David), the Danish word change; docs only. Keep it inside the slice's own section so the shared `## David's decisions` heading and the sibling's section stay untouched (union review RT4). |

## Evidence

### Codebase

- `docs/STORE-METADATA.md:159` - "There is no reporting or blocking yet (WP9): VERIFY (David) whether the stores require it before the build is listed beyond internal testing." Stale once wp9 lands.
- `docs/STORE-METADATA.md:182` - VERIFY row "Reporting and blocking required for user-generated content | Not built (WP9) | AC-9.4 | Before listing". Stale.
- `docs/STORE-METADATA.md:121-144` - the privacy and data-safety tables: "User content: other user content" (Pact and terms, weekly plan, reschedules, approvals and dispute reasons, rescues) and Play's "App activity: other user-generated content" list no report, block or hold.
- `docs/STORE-METADATA.md:153` - the deletion bullet names slice `wp9-erasure-export-retention`, "not landed when this was written".
- `docs/STORE-METADATA.md:39` - Danish listing text "XP og jeres indsats".
- `docs/RUNBOOK.md:68-75` - On-call: David alone; no alerting; crash reporting none yet; weekly checks (health, tick history, cost, decommission date). No report queue.
- `docs/RUNBOOK.md:77-82` - open items: Play first upload, restore drill, metric alerts, crash provider, cold start. No admin allow-list item.
- `docs/DECISIONS.md:783-793` - the slice's section: items 1 to 7, item 7 is round 2; `## David's decisions` follows at 795.
- wp9 `docs/DECISIONS.md:783` - scope: AC-9.1 for the surfaces before the WP4 gate; migration 0009; screens 23 (inline Report and Block) and 25 (hidden admin queue).
- wp9 `docs/DECISIONS.md:787-788` - a report targets `profile` or `session`; `snap` and `chat_message` come after the WP4 gate; reasons `harassment`, `unsafe`, `other`; a report carries a reason code and never free text; copy awaits David's and counsel's read.
- wp9 `docs/DECISIONS.md:789` - what a member may report: the pact partner's profile, or a partner's checked-in session; a blocked person's profile and sessions stay reportable; never one's own; a duplicate on the same open target and reason is idempotent.
- wp9 `docs/DECISIONS.md:790` and `services/api/cotraining/settings.py:167` - `due_at = created_at + report_review_hours` (24); `overdue` computed when read; "Nothing pushes David".
- wp9 `docs/DECISIONS.md:791-793` - block is pair-level, ends the pact silently and any live session (counted against nobody), the partner is never pushed or told; a blocked pair cannot form or renew a pact; unblocking is out of scope (a follow-up).
- wp9 `docs/DECISIONS.md:794-796` - admin claim: `POST /v1/auth/admin/sign-in` with an Apple or Google ID token, subject in `COTRAINING_ADMIN_SUBJECTS`, JWT with `adm: true`, 15 minutes, no refresh; unset or blank means 404; every `/v1/admin` route answers 404 without the claim; the allow-list value goes in Key Vault and the hosted wiring is a follow-up (`infra/` untouched).
- wp9 `docs/DECISIONS.md:796-797` - the queue shows metadata only (kind, id, pact id, reason, status, filed, due, overdue, on hold, closed, outcome); close needs an outcome (`no_action`, `action_taken`); `legal_holds` keyed by report target, place and release are events, at most one active hold per subject.
- wp9 `docs/DECISIONS.md:798` - migration 0009 expand-only and reversible; three tables; no DELETE for `ct_api`.
- wp9 `docs/DECISIONS.md:799` - mobile: Report and Block inline on the pact profile's partner row (Block only while pending, active, paused), Report on a partner's checked-in session in the verify view, screen 25 at `/admin/reports`, linked from nowhere.
- wp9 `docs/DECISIONS.md:813` - follow-ups: snap and chat-message targets after the WP4 gate; retention and erasure of reports, blocks and holds (`wp9-erasure-export-retention`, whose `-r2` owns migration 0010); hosted `COTRAINING_ADMIN_SUBJECTS`; admin queue paging; a rate limit on `POST /v1/reports` and the admin sign-in; unblock.
- wp9 staged files exist: `apps/mobile/features/report/{BlockPanel,ReportPanel}.tsx`, `apps/mobile/features/admin/AdminReportsScreen.tsx`, `apps/mobile/app/admin/reports.tsx`.
- `docs/DECISIONS.md:770` - wp8-forfeit-word decision 1: "Konsekvens" replaces "Indsats" as the Danish forfeit word, English keeps "forfeit"; the legal drafts' "Pengeindsatser" stays (real-money stakes). `git show 557197c` is the commit. In the wp9 tree `apps/mobile/lib/i18n/da.ts:68,71,190,191,202` use Konsekvens/Konsekvenser.
- `.rpi-tracking/reviews/2026-12-28/` union review RT1 (F-M1), RT2 (F-m1), RT4 (keep every DECISIONS block byte for byte).

### External

- None. No store policy was fetched: what Apple and Play require for user-generated content is a VERIFY (David) item, as the record already treats it, and this research makes no claim about it.

### Conventions Observed

- Two columns, "In this build" and "Planned", and a VERIFY (David) table for every fact the record does not settle - `docs/STORE-METADATA.md:7-9`, 164-190.
- A rework round is one numbered item in the slice's own W10 decisions section, naming the review and what changed - `docs/DECISIONS.md:792`.
- Runbook states what is not built plainly ("none yet", "an open item") rather than promising - `docs/RUNBOOK.md:70-72`.
- Provenance line on every `.rpi-tracking` artefact; the slice's own tracking files stay in the slice.

## Alternatives Evaluated

### Alternative A: leave the docs and let wp9 edit them

- Summary: the sibling slice would change STORE-METADATA and RUNBOOK.
- Pros: one author per fact.
- Cons: the files belong to wp10 and do not exist on main, so wp9 cannot edit them; wp9 rework round 3 is closed against its own review.
- Rejected because: the union review assigns both fixes to the wp10 slice (F-M1 and F-m1 Recommended action) and the task says so.

### Alternative B: remove the statement and say nothing about reporting

- Summary: drop line 159 and the VERIFY row.
- Pros: nothing to go stale.
- Cons: the metadata exists to answer David's submission questions; reporting and blocking is a store requirement he must decide (the row exists for that reason, `docs/STORE-METADATA.md:182`).
- Rejected because: it hides an open item instead of stating it.

### Alternative C: write the privacy answers as changed (a new data type)

- Summary: add rows such as "Other user content: reports" with Yes.
- Pros: cautious.
- Cons: the record does not say a store counts a report as a separate type; a report is a reason code, ids and timestamps attached to the user id, which the existing user-content rows already cover (both already Yes, linked, no tracking).
- Rejected because: asserting either answer is a claim nobody can cite; round 2 marked the same kind of doubt VERIFY (David) (`docs/DECISIONS.md:792`). Approach: say the existing answer holds on the record, name the new records, and mark the question VERIFY (David).

## Open Decisions for the User

- Do reports, blocks and legal holds change a privacy-label or data-safety answer? - Recommend: the existing user-content rows stay Yes (linked, no tracking, app functionality); the docs name the records and mark the question VERIFY (David) at each submission. David and counsel decide.
- Does the build's reporting satisfy Apple's and Play's user-generated content rules before listing beyond internal testing? - Recommend: state what exists (Report and Block on profile and sessions, the 24-hour queue) and keep it VERIFY (David) with decide-by "Before listing". The record does not settle what the stores require, and none was fetched.
- How often does David open the report queue while real users exist? - Recommend: daily once any real user exists, because nothing pushes and the target is 24 hours; before that, only when a tester reports. The runbook records it as a recommendation, David may change it. Alerting on an unreviewed report is an open item.
- The report reason copy and the block confirmation wording await David's and counsel's read (wp9 decision 2, UX-SPEC C2). Not this slice's decision; named in the metadata only as pending.

## Potential Next Research

- The hosted `COTRAINING_ADMIN_SUBJECTS` wiring in `infra/` and Key Vault - Reason: the runbook can name the queue but the hosted admin sign-in answers 404 until it is wired. Reference: wp9 `docs/DECISIONS.md:794,813`.
- A push or alert when a report nears its due time - Reason: nothing pushes David and the target rests on a manual look. Reference: wp9 decision 4, union review RT2.
- Store UGC requirements read from Apple's and Google's current policy pages with a verification date - Reason: this research makes no store-policy claim. Reference: `docs/STORE-METADATA.md:182`.
- Retention, erasure and export of reports, blocks and holds - Reason: `DELETE /me` and the privacy answers depend on it. Reference: wp9 `docs/DECISIONS.md:813` (`wp9-erasure-export-retention`).
