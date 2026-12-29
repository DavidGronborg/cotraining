<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: review:wp9-report-block-admin -->
# Review: wp9-report-block-admin (reports, blocks, admin claim, legal_hold, screens 23 and 25)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-report-block-admin-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp9-report-block-admin-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp9-report-block-admin-research.md`
**Reviewed at commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14 (the slice staged, uncommitted, in worktree C:/dev/af-wt/wp9-report-block-admin, branch run/wp9-report-block-admin; round 2 reads the tree after Rework 2)
**Review date:** 2026-12-28

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 2
- Minor: 11

Round 2. Every round-1 finding is closed: the admin token now ends with the member session (F-M1, three tests and a negative control), block then report works at the service, the HTTP route and the profile screen (F-M2), and nine of the eleven Minors are fixed with tests; F-m5 stays the documented deviation. The round-2 team found two new Major defects, both in how a block meets a second pact between the same two people: renew() can put a blocked pair back into one pact (F-M3), and a block ends only the pact it was raised in (F-M4). Both are small and in Implement's reach.

Verification source: this is the external repository C:/dev/cotraining (worktree above); its CLAUDE.md names the commands (uv sync, npm ci, node scripts/check.mjs). The platform's commands were not used.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50-79) go in their own section below.

### Critical

None.

### Major

- **F-M3 (RT29):** renew() re-forms a blocked pair — services/api/cotraining/app/pact/commands.py:487-532 — Confidence: 90/100
  - Why: zero-context reviewer, fact-checked by the lead. renew() copies every current member of a completed pact into a new pending pact and never calls uow.trust.blocked_between; the only block check is in accept_invite (line 297-299). The server does not hold a user to one pact (DECISIONS W5 decision 9 and W4 decision 13: open for David), so a pair can hold a completed, unrenewed pact P0 while a second pact P1 runs. After A blocks B in P1, B renews P0 and gets a pending pact whose members are A and B, which W10 decision 7 and the module docstring (line 13) say cannot happen. No test covers renew after a block.
  - Recommended action: /rpi-implement: refuse renew when any two current members are blocked_between (answer as the domain's partner_left or another code that does not disclose the block), with a service test and a negative control.
- **F-M4 (RT30):** A block ends only the pact it was raised in — services/api/cotraining/app/pact/commands.py:408-457 — Confidence: 85/100
  - Why: zero-context reviewer, fact-checked by the lead. block() ends the pact in the route and writes a blocks row for the pair, but any other pending, active or paused pact the two share keeps running: B still sees A's sessions there and the usual pushes continue. The blocks row and blocked_between are pair-level (adapters/db/trust.py:78-81), and decision 7 treats a block as a relation between two people, so a per-pact end contradicts the slice's own model. AC-9.1 (SPEC.md:220) names one pact only because one pact is the usual case.
  - Recommended action: /rpi-implement, one of: (a) end every running pact the pair shares in the same transaction, each live session with pact_ended, still one user_blocked event (list the pact ids in the payload); or (b) record a W10 decision that a block is per pact and test that the other pact survives. Option (a) matches decision 7. Either needs a two-pact test.

### Minor

- **F-m5 (RT6, RT42):** The admin queue is unbounded — services/api/cotraining/adapters/db/trust.py:55 — Confidence: 90/100. Documented deviation (W10 decision 10); kept so the paging follow-up is not lost.
- **F-m12 (RT31):** A Start that read the pact as active before a block commits can commit a live session after the block, which nothing then ends — services/api/cotraining/app/pact/commands.py:435 — Confidence: 80/100. Start locks the week and reads the pact unlocked (checkin/commands.py:252-271); the block locks the pact, not the week. Narrow window.
- **F-m13 (RT32):** place_hold does not check the report's status, so a hold can be placed from a closed report; intended or not, say so in a docstring and a test — services/api/cotraining/app/trust/commands.py:261 — Confidence: 85/100.
- **F-m14 (RT33):** A duplicate report that loses its race after the first report closed answers 404, which mobile reads as gone, though the comment says the caller may report again — services/api/cotraining/app/trust/commands.py:173 — Confidence: 85/100.
- **F-m15 (RT36):** The Google admin sign-in path is never rendered or pressed in a screen test — apps/mobile/features/admin/AdminReportsScreen.test.tsx:31 — Confidence: 95/100.
- **F-m16 (RT37):** The 404-from-a-command case does not assert the admin token is null, which its title claims — apps/mobile/features/admin/AdminReportsScreen.test.tsx:183 — Confidence: 95/100.
- **F-m17 (RT38):** No press on the disabled Close asserts closeReport is not called — apps/mobile/features/admin/AdminReportsScreen.test.tsx:153 — Confidence: 90/100.
- **F-m18 (RT39):** The F-M1 cases set the module-level admin store with no afterEach clear, so one failure can leak the token into later cases — apps/mobile/lib/auth/session.test.ts:388 — Confidence: 90/100.
- **F-m19 (RT45):** A session report after a block answers 404 (the planning pact lists current members only), while the profile report after a block works; no test pins the difference — services/api/cotraining/app/trust/commands.py:88 — Confidence: 85/100. The lead set this at Minor: the profile report covers the person, and the mobile flow offers only the profile path after a block.
- **F-m20 (RT46):** A legal hold is written and shown as on hold, but nothing reads it yet; name it in the erasure slice's follow-up so it is not mistaken for an enforced freeze — services/api/cotraining/app/trust/commands.py:261 — Confidence: 90/100. Planned out of scope; the changes log names retention as a follow-up but not the hold read.
- **F-m21 (RT47):** A second report on the same open target with a different reason returns the first receipt and drops the new reason — services/api/cotraining/app/trust/commands.py:142 — Confidence: 85/100. Decision 3 records the receipt; it does not say the reason is dropped.

## Re-review 2

Round 2 read the Rework 2 section of the changes log, the round-1 work list, and the code each fix names; it re-ran the API service and route tests and the mobile suites the fixes touch (below). Round-1 statuses changed in place in the Review team section: RT1, RT2, RT4, RT5, RT9, RT10, RT11, RT12, RT20, RT21, RT23, RT24, RT25, RT27 and RT28 are fixed; RT6 stays confirmed (documented deviation); the NOTE rows stand.

Fixes verified against the code:

- F-M1: apps/mobile/lib/auth/session.ts:330-336 subscribes to the member store and clears the admin session on every step out of signed-in; session.test.ts:370-395 covers sign-out, a refused refresh and staying signed in; negative control m1 recorded.
- F-M2: services/api/cotraining/app/trust/commands.py:69-85 resolves a profile target through the reporter's own blocks row (find_block, one direction); BlockPanel keeps the pact until Done; tests at the service, route and profile screen; negative controls a1 and m2 recorded.
- F-m1: the recap test test_the_recap_does_not_count_a_session_a_block_ended_as_missed exists; control a2 recorded.
- F-m4: test_two_reports_on_one_target_share_its_hold exists (tests/app/test_trust_commands.py:237).

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

Round 1 failed on F-M1 (the in-memory admin token was never cleared on member sign-out) and F-M2 (a block ended the blocker's membership, so the profile report resolved through memberships alone closed). Round 2 fails on F-M3 and F-M4: a block is enforced only on accept_invite and only on the one pact it was raised in, while renew() and a second shared pact go around it.

The causes are not the same. F-M1 is fixed and has no successor. F-M2 and the round-2 Majors share a root: the block was built as a Leave of one pact, and each review found another path where the pair-level relation is not consulted. Rework 2 fixed the report path it was pointed at and did not sweep the other pact paths (renew, a second running pact). The third round should check every place a pact is formed or kept running for the pair, not only the named lines.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: round 2, test (score 440.5, pinned always) ran; security dropped (score 0, reason: no critical path). Round 1, test (score 371.5, pinned always) ran; security dropped (score 0, reason: no critical path). The lead read the admin claim, require_admin, the token split and the secret-scan entry itself; nothing security-relevant beyond F-M1 and the NOTE rows was found.
Findings log: written

The fidelity verdict is aligned with every requirement met; the lead spot-checked its evidence lines (http/admin.py, pact/commands.py block, deps.py require_admin, 0009 downgrade guard) and agrees. Second-opinion claims were fact-checked against the code before counting: all held. Second opinion A's dismissal of a rescue on a pact_ended session holds (checkin/commands.py:306 calls require_open, which refuses a pact that is not active).

Round 2 fact-check: the fidelity verdict is aligned, but it did not test renew or a second shared pact; the lead confirmed RT29 and RT30 against pact/commands.py and the DECISIONS lines that leave one pact per user unenforced. Second opinion B's NOTE that blocked_between may be one-directional is dismissed: the query checks both directions (adapters/db/trust.py:78-81). Its necessity row on the secret-scan entry is dismissed: the changes log already documents the entry, which matches a research-log citation, not a fixture, so it cannot move into the tests. Its REQUEST_CHANGES on a session report after a block holds, but the lead filed it as SUGGEST (F-m19): the profile report covers the person. No member raised a BLOCK.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/lib/auth/admin-session.ts:3 | The admin token is never cleared on member sign-out although the comment and AGENTS.md say so; the next member on the device can use the admin queue for up to 15 minutes
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:73 | After blocking, the blocker can no longer report the blocked partner: the profile target resolves through current memberships only
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/grants.py:401 | Nothing reads legal_holds yet, so a hold freezes nothing until the retention slice; planned out of scope, the On hold label promises more than it does today
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:295 | A hold is keyed on the target, so two reports on one target share it; documented as decision 11 but no two-report test covers it
- RT5 | NOTE | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:280 | The week recap counts a session ended by a block as missed for the blocked partner
- RT6 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/trust.py:55 | The admin queue reads every report ever filed with no limit; documented deviation, paging named as a follow-up
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/deps.py:110 | require_admin trusts the adm claim alone, so removing a subject from the allow-list does not revoke a token already issued within its 15 minutes
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:164 | A duplicate that loses its race after the open report closed answers not-found, though a retry would succeed
- RT9 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/admin/AdminReportsScreen.tsx:186 | The admin command-error line and the 409 conflict path have no screen test
- RT10 | SUGGEST | fixed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-28/wp9-report-block-admin-changes.md:145 | All five negative controls patch API code; none proves a mobile test can fail
- RT11 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.tsx:40 | BLOCKABLE lists pending, active and paused, but no test shows Block on a paused pact with a partner
- RT12 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.test.tsx:352 | The partner-who-left case asserts only that report-open is absent, never block-open or the safety container
- RT13 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/report/BlockPanel.test.tsx:71 | The busy guard against a double press is not asserted for Block, Report or the admin commands
- RT14 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/auth/routes.test.tsx:137 | Linked from nowhere is asserted only by the admin title being absent on Today
- RT15 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/admin/AdminReportsScreen.test.tsx:31 | Google is mocked as not configured in every case, and a cancelled Apple admin sign-in is untested
- RT16 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/verify/VerifyScreen.test.tsx:357 | The verify cases check only that Report is present or absent, not the target kind and id the panel files
- RT17 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_admin_routes.py:139 | Three admin routes pass the member-token probe only because a random report id is not found; the structural check guards them
- RT18 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:45 | The admin screen sits under the signed-in guard and is reachable by deep link only, as designed
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-28/wp9-report-block-admin-changes.md:204 | Documented deviations carry reasons; the integrator resolves the head-assertion lines against the 0010 sibling
- RT20 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/session.ts:305 | Member signOut does not clear the in-memory admin token, which stays usable by the next member on the device
- RT21 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/trust/commands.py:76 | After a block the blocker's later report on that partner answers 404, and the BlockPanel offers no report step first
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/commands.py:301 | A blocked partner cannot claim a rescue of the pact_ended session: require_open refuses a pact that is not active
- RT23 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:85 | Block then report is impossible: the profile report needs a current membership and the ended pact leaves the mobile profile; allow it or record the decision
- RT24 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/admin.ts:105 | adminErrorKind maps every 404 to signed-out, while the module header says a 404 naming a gone report differs
- RT25 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:278 | Releasing a hold from report A releases a hold placed from report B on the same target; not visible in the UI
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:84 | A narrow secret-scan allowlist entry for a file and line citation in the research log; rewording the citation would avoid it
- RT27 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/admin.ts:63 | necessity: getReport has no non-test caller in the mobile app; the client wrapper could be dropped
- RT28 | SUGGEST | fixed | - | af-reviewer | lead | services/api/cotraining/app/stats/service.py:248 | week_recap has no closed-week guard, so the plan premise that a blocked pact week is never recapped is off and the partner sees the ended session as missed
- RT29 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:487 | renew copies the members of a completed pact into a new pending pact without a blocked_between check, so a blocked pair sharing an unrenewed pact is put back together
- RT30 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:408 | block ends only the pact in the route; another running pact the pair shares keeps going, though the block row and blocked_between are pair-level
- RT31 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:435 | A Start that read the pact as active before the block committed can commit a live session after it, and nothing then ends that session
- RT32 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:295 | place_hold does not check the report status, so a hold can be placed from a closed report; say whether that is intended and test it
- RT33 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:173 | A duplicate report losing its race after the first closed answers 404, which mobile reads as gone, though the comment says the caller may report again
- RT34 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/deps.py:96 | Revoking an admin works by token expiry only; worth one line in the decisions or the runbook
- RT35 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:249 | admin_sign_in has no rate limit, unlike the other sign-in paths; low risk since each attempt needs a valid provider ID token
- RT36 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/admin/AdminReportsScreen.test.tsx:31 | Google is mocked as not configured in every case, so the Google admin sign-in path is never rendered or pressed
- RT37 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/admin/AdminReportsScreen.test.tsx:183 | The 404-from-a-command case asserts only the sign-in view, never that the admin token is null as its title claims
- RT38 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/admin/AdminReportsScreen.test.tsx:153 | No press on the disabled Close asserts that closeReport is not called
- RT39 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/auth/session.test.ts:388 | The new admin-token cases set the module-level store with no afterEach clear, so one failure can leak the token into later cases
- RT40 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/trust/commands.py:150 | The admin queue has no limit; documented deviation, paging is a follow-up
- RT41 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0009_reports_blocks.py:131 | 0009 keeps down_revision 0008; the sibling 0010 is re-pointed by the integrator and the head assertions are a hand merge, both documented
- RT42 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/trust.py:55 | The admin queue query has no limit and the queue loads every active hold per call; fine before real users, paging is a follow-up
- RT43 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/secret-scan.mjs:84 | The narrow allowlist entry stops covering its text if the research log wording changes
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/pact/commands.py:294 | accept_invite answers a blocked pair as a bad code, so the block is not disclosed
- RT45 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:88 | A session report after a block answers 404 while a profile report works; no test pins the difference; lead set Minor, the profile report covers the person
- RT46 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:261 | A legal hold is written and shown but nothing reads it yet; name the hold read in the erasure follow-up so it is not mistaken for a freeze
- RT47 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/trust/commands.py:142 | A second open report with a different reason returns the first receipt and drops the new reason
- RT48 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:429 | blocked_between may be one-directional, letting the blocked person re-invite the blocker; the query checks both directions
- RT49 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/secret-scan.mjs:1 | necessity: the secret-scan allow entry could move into test files; it matches a research-log citation, not a fixture, and the changes log documents it

## Lower-confidence notes (below report threshold)

Confidence 50-79 — surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- The On hold label on the admin queue reads as a freeze that does not act until the retention slice reads legal_holds — services/api/cotraining/adapters/db/grants.py:401 — Confidence: 70/100 — the spec places the retention job later; whether the label needs a hint is a copy call.
- An admin token is not revoked when its subject leaves the allow-list — services/api/cotraining/http/deps.py:110 — Confidence: 60/100 — the 15-minute lifetime likely makes this acceptable; nothing records it as a decision.

## Documented Deviations (not findings)

- tests/test_openapi_auth.py expects 404, not 401, under /v1/admin/ (HIDDEN_PREFIX) — Rationale: ARCHITECTURE 6 wins over the generic AC-X8 401 check for the hidden admin surface.
- Head assertions in eight migration test modules move to 0009 (added Step 2.5) — Rationale: every revision test asserts the head; the 0010 sibling moves the same lines and the integrator resolves the merge.
- scripts/secret-scan.mjs gains one narrow value allowlist entry — Rationale: a file and line citation in the research log matched generic-assignment; the second hit was fixed by renaming.
- The admin queue is unbounded — Rationale: no data before real users; paging is a follow-up (W10 decision 10).
- A session report needs a check-in (started_at set), and the report service applies the visibility rule itself — Rationale: the task names a submitted session; the PlanningService helper is private.
- Admin calls bypass the member session's authed — Rationale: admin routes refuse a member token by design; apps/mobile/AGENTS.md records the exception.
- Admin sign-in answers 404, not 503, when the provider is not configured — Rationale: the admin surface is not revealed.
- Rework 2: getReport removed from the mobile client (F-m3) and adminErrorKind kept, with the comment and a test saying a gone report and a missing claim share one 404 (F-m2) — Rationale: changes log Rework 2.

## Outstanding (not findings)

- The da report reasons, the da block confirmation and the new block.done and block.finish copy read naturally — pending human verification (David and counsel, UX-SPEC C2).
- The negative controls are recorded with failing test names (five in Phase 7, five more in Rework 2) — pending human verification; the lead read both lists and they are present with test names.
- COTRAINING_ADMIN_SUBJECTS carries no value in any file — pending human verification.
- The block-then-report flow on a device (done line, Report beside it, Done to Today) — pending human verification.
- Integrator: migration 0010 of the sibling slice must point down_revision at 0009 when it lands second, and the head assertions are a hand merge.

## Validation Re-run (if performed)

- Round 2: `uv run --directory services/api pytest tests/app tests/http/test_report_routes.py tests/http/test_admin_routes.py` — pass, 312 passed in 64 s.
- Round 2: `npm test -w @cotraining/mobile -- lib/auth features/report features/pact/PactProfileScreen features/admin lib/api/admin` — pass, 17 suites, 158 tests.
- Round 1: the API non-db suites (1598 passed) and 16 mobile suites (220 tests) — pass.
- Not re-run: tests/db and the full node scripts/check.mjs (the shared compose Postgres serves other slices of the wave); the changes log records the round-2 check.mjs exit 0 with the slice staged (pytest 1951 passed, mobile 1422 tests).

## Follow-Up Work

### Deferred from scope (planned)

- Snap and chat-message report targets, report_media_viewed and the 5-minute media URL — Source: plan Out of Scope (after the WP4 gate).
- Retention and erasure of reports, blocks and holds, and the retention job reading legal_holds — Source: plan Out of Scope (wp9-erasure-export-retention).
- Hosted COTRAINING_ADMIN_SUBJECTS wiring in infra and Key Vault — Source: plan Out of Scope (David).
- Paging the admin queue, a rate limit on POST /v1/reports, unblock — Source: plan Out of Scope.

### Discovered during review (new)

- Whether a user may hold more than one running pact is still open for David (W5 decision 9); F-M3 and F-M4 exist because it is unenforced — Reason: round-2 zero-context review, Severity: Major (as F-M3, F-M4).
- A rate limit on admin sign-in, in line with the other sign-in routes (RT35) — Reason: zero-context review, Severity: NOTE.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp9-report-block-admin` (it reads this review log as its work list).
