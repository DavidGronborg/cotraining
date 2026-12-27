<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: implement:wp8-copy-catalogue -->
# Changes: wp8-copy-catalogue (AC-8.6 catalogue completeness)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp8-copy-catalogue-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy `pause` is the workflow's gate setting, not a pause-per-phase request)

Run unattended from the platform checkout without the Agent tool: every step ran in this context. Commands come from the worktree's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`), never the platform's. Skill texts read from the platform: rpi-implement 1.0.4 `fc18a1a671ed`, rpi-conventions 1.1.13 `67c025802547`, both equal to `SKILLS.lock.json`. fabrik-data did not apply (no schema change).

## Summary

AC-8.6 is now a test on both sides. `apps/mobile/lib/i18n/catalogues.test.ts` keeps its key-parity and non-empty checks and adds four: identical placeholders per key, no unused key (decided from every string literal and template head in the app source, parsed with the TypeScript compiler API, so variable, template and plural keys count), no string literal rendered outside the catalogue in `app`, `components` and `features` (with an empty, reasoned `ALLOWED` list), and a guard that the walker found source. The new `apps/web/lib/copy.test.mjs` transpiles `copy.ts` and checks locales, key parity, non-empty leaves, three points and placeholders. Neither test names a key. The tests found two gaps, both fixed in the catalogues: `auth.loading` was unused (deleted from da and en), and the English `pactTerms.screenshot` lacked `{{partnerAgain}}` (the English now repeats the name, as the Danish does). The web test is wired into `scripts/check.mjs` and the web `npm test`; `docs/DECISIONS.md` has the W7 section.

## Changes

### Added

- `apps/web/lib/copy.test.mjs` — node:test parity test of `lib/copy.ts` (transpile with TypeScript, evaluate in `node:vm`): locales da/en, same leaf paths, non-empty leaves, three points, same placeholders

### Modified

- `apps/mobile/lib/i18n/catalogues.test.ts` — source walker (TypeScript AST) plus tests: same placeholders, source scanned, no unused key, no rendered literal outside the catalogue (`ALLOWED` list, empty)
- `apps/mobile/lib/i18n/da.ts` — removed the unused `auth.loading`
- `apps/mobile/lib/i18n/en.ts` — removed the unused `auth.loading`; `pactTerms.screenshot` uses `{{partnerAgain}}` in place of "them"
- `apps/mobile/features/pact/PactTermsScreen.test.tsx` — the one expected English screenshot sentence follows the catalogue change (see Additional or Deviating Changes)
- `apps/web/package.json` — `scripts.test` runs `lib/copy.test.mjs` too
- `scripts/check.mjs` — the `web test` step runs `lib/copy.test.mjs` too
- `apps/web/AGENTS.md` — the Tests row and the `npm test` comment name the copy test
- `docs/DECISIONS.md` — new `## W7 decisions (slice wp8-copy-catalogue, 2026-12-27)` after the wp5-manual-checkin-api section, before `## David's decisions`

### Removed

- None (two catalogue keys removed, listed above)

## Validation

### Phase 1: Install and baseline

- `npm ci` — pass (exit 0; audit notices only)
- `node scripts/check.mjs` (baseline, before any change) — pass, `check: all 18 steps ok (--fast)`; no red step

### Phase 2: Mobile catalogue test

- `node ../../node_modules/jest/bin/jest.js --ci lib/i18n/catalogues.test.ts` from `apps/mobile` (first run) — fail as intended: placeholders differ for `pactTerms.screenshot` (da `partner,partnerAgain`, en `partner`); unused key `auth.loading`; literal test passed with no finding
- same, plus `features/pact/PactTermsScreen.test.tsx`, after Step 2.4 — pass, 2 suites, 20 tests

### Phase 3: Web copy test

- `node --test apps/web/lib/copy.test.mjs` — pass, 5 tests; no gap found in `copy.ts`

### Phase 4: Decisions record

- `grep -n "^## " docs/DECISIONS.md` — `501:## W7 decisions (slice wp8-copy-catalogue, 2026-12-27)`, once, before `513:## David's decisions`

### Phase 5: Project-wide validation

- `git -C C:/dev/af-wt/wp8-copy-catalogue add -A -- apps docs scripts` (staged, not committed), then `node scripts/check.mjs` — pass, exit 0, `check: all 18 steps ok (--fast)`; mobile jest 719/719; `web test` output lists `copy has exactly the locales da and en, Danish first` and the other copy tests
- Negative control 1 (mobile): `nav.back` deleted from `en.ts` — `has the same keys in da and en` fails with `missingInEn: ["nav.back", …]`, 1 failed / 6 passed
- Negative control 1 (web): `inviteBusy` deleted from the `en` block of `copy.ts` — `da and en have the same keys` fails, `missingInEn: [ 'inviteBusy' ]`
- Negative control 2: `pact.weeks_one` in `da.ts` changed from `{{count}}` to `{{antal}}` — `has the same placeholders in da and en` fails naming `pact.weeks_one` and `antal`
- Negative control 3: `<Text>Hej</Text><View accessibilityLabel="Luk" />` added to `components/CameraLivePill.tsx:59` — the literal test fails with `components/CameraLivePill.tsx:59 Hej` and `components/CameraLivePill.tsx:59 Luk`
- Restores: each file copied back from a scratch copy taken before the controls; `sha1sum -c` OK for `en.ts`, `da.ts`, `copy.ts`, `CameraLivePill.tsx`; `git status` shows only the slice's files
- `grep -nE "'[a-z]+\.[a-z]+\.[a-zA-Z]+'" apps/mobile/lib/i18n/catalogues.test.ts` — no output (no key list in the test)

### Manual verification (pending human)

- Every `ALLOWED` entry is genuinely not user-facing copy — How to verify: read the array in `catalogues.test.ts` (it is empty) — Status: **pending human verification**
- New Danish keys read as natural Danish — How to verify: no Danish key was added; read the da diff (one deletion) — Status: **pending human verification**
- The English `pactTerms.screenshot` ("Only share what you'd be fine with {{partnerAgain}} keeping.") is acceptable copy — How to verify: read `en.ts` against UX-SPEC's "…fine with her keeping" — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci`; baseline check green, 18/18 |
| Step 2.1 | `[x]` | placeholder test in `catalogues.test.ts`; found `pactTerms.screenshot` |
| Step 2.2 | `[x]` | AST walker and unused-key test; found `auth.loading` |
| Step 2.3 | `[x]` | literal test with empty `ALLOWED`; found nothing on this tree |
| Step 2.4 | `[x]` | `da.ts`, `en.ts`; plus one line in `PactTermsScreen.test.tsx` (deviation) |
| Step 2.5 | `[x]` | nothing to move: Step 2.3 found no literal; no screen edited |
| Step 3.1 | `[x]` | `apps/web/lib/copy.test.mjs` |
| Step 3.2 | `[x]` | no gap found; `copy.ts` unchanged |
| Step 3.3 | `[x]` | `apps/web/package.json`, `scripts/check.mjs` |
| Step 3.4 | `[x]` | `apps/web/AGENTS.md` lines 26 and 46 |
| Step 4.1 | `[x]` | `docs/DECISIONS.md` W7 section |
| Step 5.1 | `[x]` | staged; `node scripts/check.mjs` exit 0 |
| Step 5.2 | `[x]` | mobile and web deleted-key controls fail as expected; restored |
| Step 5.3 | `[x]` | placeholder and JSX-literal controls fail as expected; restored |
| Step 5.4 | `[x]` | one inline fix: the web test's `module` variable renamed `mod` before lint (Next's no-assign-module-variable) |
| Step 5.5 | `[x]` | nothing beyond minor |
| Step 2.3a (added) | `[x]` | `scans the app source` test, see Additional or Deviating Changes |

## Additional or Deviating Changes

- `apps/mobile/features/pact/PactTermsScreen.test.tsx:96` expects "…fine with user-synthetic-b keeping." in place of "…fine with them keeping."
  - Reason: the placeholder fix in `en.ts` (Step 2.4) changes the rendered English sentence that this screen test asserts; without the one-line update the check is red. The file is a test, not a screen, and outside the stated file ownership; no other line changed.
  - Trace: Step 2.4
- Fixing the placeholder mismatch by making the English use `{{partnerAgain}}`, rather than an exception list in the test.
  - Reason: the task asks for identical placeholders and the negative control needs the strict check; the code already passes both names, and the Danish repeats the name too. David may prefer the pronoun; that would need a reasoned placeholder exception in the test.
  - Trace: Step 2.4
- Added test `scans the app source` (the walker found at least one `.tsx` file to scan for literals).
  - Reason: a walker that finds nothing (a moved directory) would leave the unused-key and literal tests vacuously green.
  - Trace: Step 2.3
- `scripts/check.mjs`'s web test argument list is now one entry per line (the line would exceed the file's width otherwise); content is the old two files plus `lib/copy.test.mjs`.
  - Reason: readability; no behaviour change beyond the added file.
  - Trace: Step 3.3
- No `delivery/<slug>/STATUS.json` update: the worktree is the external cotraining repository, which has no `delivery/` tree, and STAGE-INPUT `writes` does not name one.
  - Trace: out-of-band

## Blockers

None.

## Release Summary

Nine files: one new test (`apps/web/lib/copy.test.mjs`), the extended mobile catalogue test, two catalogue edits (`auth.loading` removed; English `pactTerms.screenshot` placeholder), one screen-test line, the web test wiring (`scripts/check.mjs`, `apps/web/package.json`), `apps/web/AGENTS.md` and the W7 section of `docs/DECISIONS.md`. No schema, service, package or infra change; no deployment step. Changes are staged in the worktree, not committed. After rebase onto later W7 mobile slices, a sibling that adds an unused key, a one-language placeholder or a JSX literal fails the check on its own tree; on a `docs/DECISIONS.md` conflict keep both W7 sections.
