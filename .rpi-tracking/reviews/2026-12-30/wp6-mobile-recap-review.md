<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: review:wp6-mobile-recap -->
# Review: wp6-mobile-recap (screen 20, share the recap as text, no snap)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp6-mobile-recap-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp6-mobile-recap-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp6-mobile-recap-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (slice staged, uncommitted, in worktree C:/dev/af-wt/wp6-mobile-recap of the external repository C:/dev/cotraining)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

The slice does what the task asks: it lists what W8 built of screen 20 (DECISIONS W12b decision 1), adds a Share recap key on a loaded closed recap that shares plain text through react-native `Share`, keeps forfeit text and any snap out by construction (`recapShare`), puts the copy in both catalogues marked for David's read, and names the image as follow-up `wp6-recap-image` because no view-to-image library is installed. No dependency, no services/, scripts/spikes/ or infra/ change.

One verification item stays open and is not the slice's to fix: `node scripts/check.mjs` exits 1 on its pytest DB leg only, from a cluster-wide role race (`ct_owner` password, SQLSTATE XX000) with sibling CoTraining runs on the shared localhost Postgres. I reproduced it in this review: a run started after 30 s with no `ct_test_*` database still met a sibling's database mid-run. It is carried under Outstanding (RT1, deferred `access-blocked`): the landing must run `check.mjs` while no other CoTraining DB test runs, as the ledger already does on main after each land.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- none

### Major

- none

### Minor

- **F-m1 (RT4):** The share text carries the partner's display name out of the app, and DECISIONS W12b decision 3 does not list it among what leaves the app — `apps/mobile/features/recap/RecapScreen.tsx:202` — Confidence: 90/100
  - Why: check #3 (convention, the slice's own DECISIONS claim what may leave the app). `nameOf(m)` resolves to `partner.display_name`; decision 3 names date, sessions, streak change and XP only. The share is user-initiated, so this is a documentation gap, not a data leak.
  - Recommended action: add the member display names to decision 3 (and the view.ts header comment), or use a neutral word for the partner; David may decide under the existing VERIFY.
- **F-m2 (RT8):** The screen test computes the expected date with the same formula as `dayText`, so a wrong date format cannot fail it — `apps/mobile/features/recap/RecapScreen.test.tsx:296` (mirrors `RecapScreen.tsx:128`) — Confidence: 90/100
  - Recommended action: assert a literal date string for the synthetic `WEEK` in en and da.
- **F-m3 (RT9):** The rejected-share case would likely still pass if the `.catch` at `RecapScreen.tsx:206` were removed — `apps/mobile/features/recap/RecapScreen.test.tsx:394` — Confidence: 80/100
  - Why: the recap stays rendered either way, and the mobile Jest config sets nothing that fails a test on a later unhandled rejection.
  - Recommended action: make the case observe the rejection being handled (for example a process `unhandledRejection` listener that fails the test).
- **F-m4 (RT10):** No screen case checks that the loading state has no share key, and the no-target branch of the share line (`recap.counted`) is tested only in `view.test.ts`, not in the message — `apps/mobile/features/recap/RecapScreen.test.tsx:221` — Confidence: 85/100
  - Recommended action: add both cases to the share describe.
- **F-m5 (RT15):** necessity option: `recapShare` and its two types copy fields `RecapView` already carries — `apps/mobile/features/recap/view.ts:98` — Confidence: 80/100
  - Why: the claim holds. It is an option, not a defect: the function is also the structural guard that keeps forfeits out, which DECISIONS W12b decision 3 and the negative controls rely on. The lead does not recommend removing it.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, implementer opus (assumed); partial only on the verification command, no requirement contradicted)
Second opinion A: ran
Second opinion B: ran
Lenses: test score 81 pinned always, ran; security dropped (score 0, no critical path). Budget 3, total 182.6.
Findings log: written

The lead verified every cited line in the worktree (RecapScreen.tsx:128, 150-186, 196-210, 257; view.ts:94-105; RecapScreen.test.tsx:221, 296, 394; lib/i18n/index.ts:21). No member raised a BLOCK. Every second-opinion claim was fact-checked against the code and held; none was dismissed. RT1 was re-verified by running `node scripts/check.mjs` (see Validation Re-run).

- RT1 | REQUEST_CHANGES | deferred | access-blocked | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp6-mobile-recap-changes.md:67 | check.mjs exit 0 unmet on the pytest DB leg only, a shared-Postgres ct_owner role race reproduced by the lead; needs a run with no sibling DB test
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/recap/RecapScreen.tsx:257 | The share key renders only in the loaded closed branch; loading, error, not-found and not-closed return earlier
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:905 | The shareable image is deferred as wp6-recap-image per the task fallback, so AC-6.5 image stays partly met until David accepts a library
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.tsx:202 | The share text carries the partner display name; DECISIONS W12b decision 3 does not list it among what leaves the app
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.tsx:206 | A rejected share is swallowed with no message; acceptable for a dismissed sheet, also hides a real platform error
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/view.ts:94 | The share omits missed and rescued and says N of M approved, matching the on-screen countedOf wording
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/da.ts:73 | The da and en share strings are drafted unattended and flagged VERIFY for David before release
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/recap/RecapScreen.test.tsx:296 | The expected date copies the dayText formula, so a wrong date format cannot fail the test; assert a literal
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/recap/RecapScreen.test.tsx:394 | The rejected-share case would still pass without the catch; make it fail when the rejection is unhandled
- RT10 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/recap/RecapScreen.test.tsx:221 | No case checks the loading state has no share key, and the no-target share line is untested on screen
- RT11 | NOTE | confirmed | - | af-reviewer | test | - | The existing recap tests were not run before the edits; only an import line changed in them, low risk
- RT12 | NOTE | confirmed | - | af-reviewer | test | - | check.mjs did not exit 0 on the shared Postgres; same item as RT1
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/recap/RecapScreen.tsx:206 | Share rejection swallowed silently, as the invite share does; no user feedback on failure
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/recap/RecapScreen.tsx:200 | The share text carries member display names, user-initiated; DECISIONS could state it beside the forfeit exclusion
- RT15 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/recap/view.ts:98 | necessity: recapShare copies fields RecapView already carries; an option, and it is also the structural forfeit guard
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/recap/RecapScreen.tsx:197 | necessity: the local counted helper repeats the branch the Member row uses; one shared helper would keep them in step
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/recap/RecapScreen.tsx:206 | Share rejection swallowed silently; acceptable for a dismissed sheet and covered by a test

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- The swallowed share rejection (RT5, RT13, RT17) — `apps/mobile/features/recap/RecapScreen.tsx:206` — Confidence: 60/100 — matches the invite share pattern (InviteEntryScreen.tsx:63); only a real platform error would go unseen.

## Documented Deviations (not findings)

- No separate characterisation run before the edits — Rationale: ordering slip during `npm ci`; the existing recap cases are unchanged and pass (from changes log, Additional or Deviating Changes).
- A local `counted` helper in `RecapScreen.tsx` instead of the plan's inline ternary — Rationale: readability, same keys and values.
- Plan case 2.4(e) split into two test cases — Rationale: unmounting mid-test broke later cases.

## Outstanding (not findings)

- **RT1: `node scripts/check.mjs` exit 0 is owed.** Plan Step 5.1 is `[?]` with a documented blocker. Every leg but pytest passed in the implementer's runs and in mine; the pytest failures are all the cluster-wide `ct_owner` role race on the shared Postgres (127.0.0.1:4711) with sibling CoTraining runs, and the slice touches no Python, migration or SQL. The main session runs `check.mjs` (or `--full` on main after the land, as the ledger records) while no other CoTraining DB test runs, before treating the slice as verified. A red that is not the role race is a new finding.
- Manual: David reads the da and en wording of `recap.share`, `recap.shareMember`, `recap.shareMessage` (DECISIONS W12b decision 5, VERIFY) and decides whether the forfeit belongs in the share (decision 3, VERIFY).
- Manual: on the next TestFlight build, the share sheet opens with the text and VoiceOver reads "Share recap, button".

## Validation Re-run (if performed)

- `npx jest features/recap lib/i18n` (apps/mobile) — pass, 5 suites, 63 of 63.
- `npm run lint -w @cotraining/mobile` — pass, zero warnings.
- `npm run typecheck -w @cotraining/mobile` — pass.
- `npm run check -w @cotraining/contracts` — pass (client current, type-checks).
- `npm test -w @cotraining/mobile` — pass, 92 suites, 1446 of 1446.
- `node scripts/check.mjs` (slice staged), started after 30 s with no `ct_test_*` database on the server — fail on pytest only (16 failed, 69 errors, 2050 passed, 352 s), every error `setting the password of role ct_owner failed (SQLSTATE XX000)` or a role error beside it; at its end a sibling's `ct_test_7d192ae0...` database was present. Secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format and mypy passed.
- Research commit equals the review commit (ea24027), so no stale-citation drift; research citations spot-checked: `RecapScreen.tsx` share import and `ActionButton` from `../auth/ui`, `lib/i18n/index.ts:21` escapeValue false.

## Follow-Up Work

### Deferred from scope (planned)

- `wp6-recap-image`: the shareable PNG, needs `react-native-view-shot` or Skia plus `expo-sharing`, a new dev build and David's acceptance of the dependency — Source: plan Out of Scope, DECISIONS W12b decision 2.
- The best snap on the recap, after the camera loop (D6) — Source: DECISIONS W12b decision 6.

### Discovered during review (new)

- Serialize CoTraining DB tests across worktrees (a lock, or a per-run role name) so `check.mjs` can go green while sibling slices run — Reason: the `ct_owner` race failed this slice's verification in five runs, Severity: Major for the wave process, outside this slice.
- Minors F-m1 to F-m4 can ride the next recap slice (`wp6-recap-image`) rather than a rework round of their own.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
