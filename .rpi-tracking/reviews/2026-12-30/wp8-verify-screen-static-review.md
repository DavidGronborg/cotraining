<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: review:wp8-verify-screen-static -->
# Review: wp8-verify-screen-static (the partner's verify screen, static form)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp8-verify-screen-static-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp8-verify-screen-static-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (slice staged, uncommitted; round 2 tree)
**Review date:** 2026-12-30

## Overall Status

🚫 Blocked

- Critical: 0
- Major: 1
- Minor: 5

Round 2. The code is ready: every round-1 Major (RT1 to RT4) and the Minors RT5 to RT9 are fixed and verified on this tree, and no member raised a BLOCK. What blocks is the task's verification bar: `node scripts/check.mjs` with the slice staged exited 1 in the implementer's two runs and in both of my re-runs, every time on pytest only, in `services/api/tests/db/`, with `setting the password of role ct_owner failed` (SQLSTATE XX000, a concurrent `ALTER ROLE` on the cluster-wide role). The slice changes nothing under `services/`, `infra/`, `scripts/` or `packages/`, and the failure count moves from run to run (4/3, 17/57, 3/8, 28/24 failed/errors), which points to other wave slices running their DB tests against the same local Postgres at the same time. A rework round cannot fix that; a person has to re-run `check.mjs` when no other slice runs DB tests (one DB-test run at a time), or accept the per-step record. So the status is Blocked, not Needs Rework.

External repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp8-verify-screen-static`, branch `run/wp8-verify-screen-static`. Commands from the worktree's `CLAUDE.md`. Ran unattended as the review lead; no subagent is available to this role, so the five checks were done in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- None.

### Major

- **F-M5 (RT26):** The task's verification, `node scripts/check.mjs` exit 0 with the slice staged, has not been met — `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md:96` — Confidence: 100/100
  - Why: check 4 and the test lens. Reproduced twice by the lead this round: exit 1, `check: pytest FAIL`, only DB tests, all on the `ct_owner` password step that migration 0001 runs against a cluster-wide role. Every other step passed in the runs that reached them, and the mobile steps (`check.mjs` stops at pytest) pass when run directly: eslint exit 0, tsc exit 0, jest 94 suites and 1476 tests, 0 failed.
  - Recommended action: not an implement fix. David (or the main session) re-runs `node scripts/check.mjs` in this worktree with no other slice's DB tests running, then a review stage seals the tree; or David accepts the per-step record. This is the changes log's Blockers entry, option (a).

### Minor

- **F-m6 (RT27):** On a manual session the empty copy names the pact's random snap range and "ended with 0", which can read as the owner's failure — `apps/mobile/lib/i18n/en.ts:416` — Confidence: 85/100. A copy question for David's read (DECISIONS W12b item 9), Danish at `da.ts:419`.
- **F-m7 (RT28):** "The session still counts: you decide" can read as a contradiction — `apps/mobile/lib/i18n/en.ts:418` — Confidence: 80/100. Copy question, same read list; it repeats round-1 note RT15 as a suggestion.
- **F-m8 (RT29):** The source-guard scanner opens a string on any bare quote, so an apostrophe in JSX text would make it keep a later comment and fail the guard by mistake — `apps/mobile/features/verify/SnapSet.test.tsx:203` — Confidence: 85/100. Fails closed, not open; neither scanned file has such a quote today.
- **F-m9 (RT33):** necessity option: the optional slots argument of snapAreaOf is only passed by tests — `apps/mobile/features/verify/snaps.ts:36` — Confidence: 80/100.
- **F-m5 (RT10):** necessity option carried from round 1, not taken by the implementer, as its option status allows — `apps/mobile/features/verify/snaps.ts:12` — Confidence: 80/100.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 195, pinned always) picked; security dropped (score 0, no critical path)
Findings log: written

Round 2. No member raised a BLOCK. Round-1 rows keep their text and change only their status: RT1 to RT9 and RT13, RT19 and RT22 are fixed, each verified on this tree (RT1: `VerifyScreen.tsx:230` passes `own`, `SnapSet.tsx` uses `emptyOwn` and `missedOwn`; RT2: owner cases at `VerifyScreen.test.tsx:143` and in `SnapSet.test.tsx`, recorded failing before the fix; RT3 and RT4: the changes log records each planted image host, source prop, danger colour and screen-17 Image failing at its own check line, then reverted with cmp identical, and the test lens accepted it; RT5: `FORBIDDEN` at `SnapSet.test.tsx:221`; RT6: the scanner at `SnapSet.test.tsx:193`; RT7 and RT8: the 0 of 2 or 3 wording is gone; RT9, RT13, RT19, RT22: `fixtures.ts` has no feature import and no cast). RT14 still holds: the snap area renders on a decided session with the partner's decide clause. Every second-opinion claim this round was fact-checked: SO-A found nothing; SO-B's three claims hold (`snaps.ts:36`, `fixtures.ts:153`, `SnapSet.tsx:73`). None dismissed. The zero-context reviewer cited `en.ts:235` and `en.ts:237`, diff positions; RT27 and RT28 cite the actual lines 416 and 418.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/verify/VerifyScreen.tsx:230 | The snap area renders on the owner's own session with copy that ends in you decide, right under the line saying the partner decides
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/verify/VerifyScreen.test.tsx:127 | No test checks the snap area copy on the owner's own session, so the owner-view regression passes the suite
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/features/verify/SnapSet.test.tsx:67 | The render-level D6 controls (image host, source prop, danger colour) have no recorded failing run; only the source guard was planted
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/features/verify/VerifyScreen.test.tsx:151 | The screen-level loads-no-image host walk was never shown to catch a planted Image on screen 17
- RT5 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/verify/SnapSet.test.tsx:158 | The source guard misses ImageBackground and network names other than fetch such as XMLHttpRequest or axios
- RT6 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/verify/SnapSet.test.tsx:155 | The comment stripper also strips a double slash inside a string literal, which could hide a forbidden token later on that line
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:416 | The empty copy 0 of 2 or 3 reads like a choice rather than a per-session range, in English and Danish
- RT8 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/i18n/en.ts:416 | The empty copy reads awkwardly and puts the pact snap range in a sentence about a manual session
- RT9 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/testing/fixtures.ts:7 | The shared fixtures file imports a type from a feature module; a lib or contracts level type would keep lib independent
- RT10 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/verify/snaps.ts:12 | necessity: the snap-level reasons not_reached and capture_failed come from no current contract and stay speculative until the proof read lands
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/i18n/da.ts:420 | The plan named one missed key; the diff splits it into one and other plural forms, logged as deviation 2
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/verify/VerifyScreen.tsx:230 | The snap area renders for the owner as well as the partner, read-only and as the plan placed it
- RT13 | NOTE | fixed | - | af-crosscheck | fidelity | apps/mobile/lib/testing/fixtures.ts:153 | The snapSlot fixture casts the merged result, which hides odd override combinations; fixture-only
- RT14 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:416 | The empty state still says you decide on an already decided session; carried over from the old lead, not new
- RT15 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:417 | The missed line says the session still counts and then leaves the verdict to the partner; a copy question for David
- RT16 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/da.ts:420 | Misset and blev misset read as anglicisms in Danish; already on the decision 9 read list for David
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/snaps.ts:42 | The area allocates one slot per snap count with no upper bound; clamping to the pact maximum would be a cheap guard
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/SnapSet.test.tsx:158 | The guard allows any import under lib api planning, so a later runtime fetch import from it would pass
- RT19 | NOTE | fixed | - | af-reviewer | zero-context | apps/mobile/lib/testing/fixtures.ts:7 | The test library now depends on a feature module by a type-only import, inverting the usual direction
- RT20 | NOTE | confirmed | - | af-reviewer | test | - | Characterisation ran after the first edits were drafted and set aside; the 48-test baseline is credible but the order departs from characterise-first
- RT21 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/verify/snaps.test.ts:37 | A snap count of 1 with 4 given slots passes silently; no test pins whether that mismatch is intended
- RT22 | NOTE | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/testing/fixtures.ts:7 | First lib-to-feature import in the fixtures file; type-only, so no runtime cycle
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/verify/snaps.ts:42 | A positive snap count renders that many could-not-load slots; unreachable before capture opens, as DECISIONS item 4 says
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/verify/snaps.ts:36 | The optional slots argument is passed only by tests, so production reaches only the count path
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/verify/SnapSet.tsx:41 | necessity: the missed branch is reachable only from synthetic fixtures in this slice, which the task asked for
- RT26 | REQUEST_CHANGES | confirmed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md:96 | The verification check exited 1 again in two lead re-runs, only on DB tests at the shared ct_owner role; the slice changes no services path
- RT27 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:416 | On a manual session the empty copy says the owner ended with 0 of a random range, which may read as a failure; copy for David to read
- RT28 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:418 | The missed copy says the session still counts and then asks the partner to decide, which can read as a contradiction
- RT29 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/SnapSet.test.tsx:203 | The guard scanner opens a string on any bare quote, so an apostrophe in JSX text could keep a later comment and fail the guard by mistake
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/snaps.ts:36 | With slots passed in, the area ignores snap_count and does not check that the slot count matches it
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/verify/VerifyScreen.test.tsx:182 | The test name still says no snaps although the lead no longer carries those words; its checks still hold
- RT32 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/verify/VerifyScreen.test.tsx:170 | The screen-level no-image control checks host types only; the source prop check lives only in the component test
- RT33 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/verify/snaps.ts:36 | necessity: the optional slots argument of snapAreaOf is only passed by tests and fixtures today and stays speculative until a proof read exists
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/testing/fixtures.ts:153 | necessity: the synthetic slot type duplicates the feature type by hand; drift is caught only where a test passes it to snapAreaOf
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/verify/SnapSet.tsx:73 | The empty copy shows a count of 0, so a manual session with a positive snap count takes the unavailable path; consistent with the spec
- RT36 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:910 | Round 2 added owner keys and plural forms beyond the plan, each documented in DECISIONS items 3, 6 and 9
- RT37 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/i18n/da.ts:416 | The Danish verify copy is the implementer's draft and still awaits David's read

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence under 50 is omitted.)

- The striped plate's look and VoiceOver phrasing at the largest text size — `apps/mobile/features/verify/SnapSet.tsx:60` — Confidence: 60/100 — jest has no layout engine; this is the device check the changes log leaves to David (E8-6).

## Documented Deviations (not findings)

- Characterisation after drafting, with the drafts set aside and restored byte for byte — Rationale: `npm ci` was still installing (changes log deviation 1).
- `verify.snaps.missed` as `_one` and `_other` — Rationale: the single string was ungrammatical for two or more (deviation 2).
- Host-type walk instead of `UNSAFE_queryAllByType` — Rationale: RNTL 14.1.1 dropped the `UNSAFE_*` queries (deviation 3).
- 11 DECISIONS entries instead of 10 — Rationale: the never-red plate is a decision a later slice must find (deviation 4).
- `snapSlot({ kind: 'unavailable' })` without a stray reason, and the guard's `lib/api` rule — Rationale: deviations 5 and 6.
- Owner keys `emptyOwn`, `missedOwn_one`, `missedOwn_other` — Rationale: round-1 F-M1's recommended fix (deviation 7).

## Outstanding (not findings)

- `node scripts/check.mjs` exit 0 with the slice staged — changes log Blockers: re-run with no other slice's DB tests running (F-M5).
- Danish copy of `verify.lead` and `verify.snaps.*`, including round 2's owner keys — pending David's read (DECISIONS W12b item 9).
- Plate look and VoiceOver reading on a device (E8-6) — pending human verification.

## Validation Re-run (if performed)

- Five checks: plan coverage complete (every step `[x]` in the log's Plan step status, each with its file, plus the rework row); research commit ea24027 equals the review commit, no citation drift; conventions hold (tokens, Views, no icon library, `checkEachTest({ header: false })`, CRLF folded in the source guard); scope: 14 staged paths, none under `services/`, `scripts/`, `infra/` or `packages/`, no manifest or lockfile.
- `node scripts/check.mjs` (lead run 1) — fail, exit 1: secret scan to mypy ok, pytest 3 failed, 2125 passed, 8 errors, all in `tests/db/` on the `ct_owner` password step.
- `node scripts/check.mjs` (lead run 2) — fail, exit 1: pytest 28 failed, 2087 passed, 24 errors, the same cause.
- `npx eslint . --max-warnings 0` (apps/mobile) — pass.
- `npx tsc --noEmit -p tsconfig.json` (apps/mobile) — pass.
- `npx jest --ci` (apps/mobile) — pass, 94 suites, 1476 tests.

## Follow-Up Work

### Deferred from scope (planned)

- The snap viewer, the 5-minute media URL and the proof read contract, re-proof, and the live screen 17 — Source: plan Out of Scope and DECISIONS W12b item 11.
- The sticky Approve and Dispute bar and the loader's skeleton and retry states — Source: DECISIONS W12b items 7 and 8.

### Discovered during review (new)

- The local DB tests share the cluster-wide `ct_owner` role, so parallel slices' pytest runs collide — Reason: four red `check.mjs` runs on a slice that changes no service code, Severity: Major for the wave, not this slice. Worth a cotraining slice that gives each test run its own role name, or a lock on DB-test runs.

## Re-review 2

Round 2 reviewed the tree after rework round 2. The code findings are closed; the only blocking item is the environment's DB-test contention, which keeps the task's single verification command red.

### Re-review 2 status

🚫 Blocked

## Failure analysis

- Round 1 cause: the code. The owner's own session told the owner to decide (RT1), nothing tested that view (RT2), and the render-level D6 controls were never shown to fail (RT3, RT4). At round 1 `check.mjs` had exited 0.
- Round 2 cause: the environment. The code findings are fixed; `check.mjs` exits 1 only on DB tests that fail on the shared Postgres role while other wave slices run theirs.
- Same cause? No. Round 1 was a defect in the slice, routed to `/rpi-implement`; round 2 is not in the slice, and another implement round would not change it, so it goes to a person.

## Iteration Path

- 🚫 Blocked → escalate to user with the blockers list from the changes log.
