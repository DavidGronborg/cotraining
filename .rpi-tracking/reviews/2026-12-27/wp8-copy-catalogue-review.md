<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: review:wp8-copy-catalogue -->
# Review: wp8-copy-catalogue (AC-8.6 catalogue completeness)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp8-copy-catalogue-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp8-copy-catalogue-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp8-copy-catalogue-research.md`
**Reviewed at commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6 (slice staged, not committed)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

Run unattended as the review lead, in worktree C:/dev/af-wt/wp8-copy-catalogue of the external repository C:/dev/cotraining. Skill texts read from the platform checkout: rpi-review 1.0.8 `1e94c1dec59a`, rpi-conventions 1.1.13 `67c025802547`, both equal to `SKILLS.lock.json`. Commands come from the worktree's `CLAUDE.md` (`node scripts/check.mjs`). No Agent tool: the five checks ran in this context.

Five checks:

1. Plan coverage: every plan step (1.1 to 5.5, plus the added 2.3a) is `[x]` in the changes log's Plan step status, each with a matching file or a recorded "nothing to change" (2.5, 3.2). No finding.
2. Research fidelity: research commit 58b2d7a equals HEAD, so no citation drift. The implementation follows the selected approach (TypeScript AST scan of literals and template heads, `ts.transpileModule` plus `node:vm` for web copy). Spot-checked `features/settings/SettingsScreen.tsx:37` and `features/pact/PactTermsScreen.tsx:48` (passes `partnerAgain`). No finding.
3. Convention compliance: tests sit beside the code, web test is plain `.mjs` with `node:test` per `apps/web/AGENTS.md`; lint is green in the check. No finding.
4. Validation evidence: check.mjs green with the slice staged, negative controls logged with their failure output and restores proved by sha1. Re-run by this review, below. No finding.
5. Scope discipline: three edits outside the stated ownership (`PactTermsScreen.test.tsx:96`, `scripts/check.mjs`, `apps/web/package.json`, plus `apps/web/AGENTS.md`), each with a deviation entry or DECISIONS item 5/6. No screen edited. No services/, packages/ or infra/ change. No finding.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1, RT5):** The rendered-literal detector only sees a string that is the whole JSX child or a copy attribute value; a literal in a conditional, a logical expression or a template literal child escapes — `apps/mobile/lib/i18n/catalogues.test.ts:121` — Confidence: 90/100
  - Why: check 4 coverage; the `JsxExpression` branch tests only `isStringNode(n.expression)`. DECISIONS item 3 names the prop/helper gap but not this one.
  - Recommended action: in a later slice, walk the branches of a `ConditionalExpression` and the operands of `&&`, `||`, `??` under a JSX child, with a negative control; or add the gap to DECISIONS item 3.
- **F-m2 (RT2, RT6):** A template head marks every key it prefixes as used; `settings.` from `SettingsScreen.tsx:37` covers every `settings.*` key, so a dead settings key passes — `apps/mobile/lib/i18n/catalogues.test.ts:176` — Confidence: 95/100
  - Why: check 4 coverage; confirmed by reading `SettingsScreen.tsx:37` and the `used()` predicate.
  - Recommended action: in a later slice, require the remainder after the head to be a single key segment, or count only heads that end in a dot.
- **F-m3 (RT7):** Rendered-literal scan covers `.tsx` only; an `Alert.alert` literal in a `.ts` hook under `features` would escape — `apps/mobile/lib/i18n/catalogues.test.ts:70` — Confidence: 85/100
  - Why: `renders` is true only for `.tsx` files; no such `.ts` call exists today.
  - Recommended action: run the `Alert.alert` branch over `.ts` files too.

- **F-m4 (RT9):** English `pactTerms.screenshot` repeats the partner name through a second placeholder; the wording is David's call — `apps/mobile/lib/i18n/en.ts:165` — Confidence: 90/100
  - Why: check 5; a copy choice made unattended, documented in DECISIONS item 6.
  - Recommended action: David confirms or picks the pronoun (which then needs a reasoned placeholder exception); listed under Outstanding.
- **F-m5 (RT16):** Any string literal equal to a key counts as use, so an unrelated identical literal could mask an unused key — `apps/mobile/lib/i18n/catalogues.test.ts:62` — Confidence: 80/100
  - Why: check 4 coverage; inherent to the literal scan, accepted in DECISIONS item 2. No instance on this tree.
  - Recommended action: none now; revisit if a dead key slips through.

None of the five is a defect on this tree: each is a coverage edge of a test that is green and whose negative controls fail as intended. They are carried as follow-up rather than a rework round.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test 119.5 (pinned always), picked; security 0 dropped (no critical path)
Findings log: written

No member raised a BLOCK. Second-opinion claims fact-checked: A's integration claims (TypeScript 5.9.3 resolves, web test wired in both places, PactTermsScreen passes partnerAgain) hold; B's round-trip claims hold; B's necessity option is dismissed (the task asks for a reasoned allow list and parallel slices rely on it, DECISIONS item 7). The zero-context reviewer's list of template heads in today's source is incomplete (it misses `settings.` and `camera.state.`), but its finding stands and the lens row RT6 is its concrete instance.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/catalogues.test.ts:121 | Rendered-literal check misses literals inside conditional, logical or template-literal JSX children
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/catalogues.test.ts:176 | Any template head that prefixes a key marks it used, so a short head can mask many unused keys
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:165 | English screenshot line repeats the partner name instead of a pronoun; copy wording is for David to confirm
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/lib/copy.test.mjs:23 | The vm context has no require, so an import added to copy.ts would fail with an unclear ReferenceError
- RT5 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/i18n/catalogues.test.ts:121 | A literal in a ternary or template literal child is not flagged by the literal detector
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/i18n/catalogues.test.ts:176 | The settings head from SettingsScreen line 37 marks every settings key as used, so a dead settings key passes
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/i18n/catalogues.test.ts:70 | Only tsx files are scanned for rendered literals; an Alert.alert literal in a ts hook would escape
- RT8 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/pact/PactTermsScreen.test.tsx:96 | The nameless-partner English screenshot line has no assertion; the Danish one is checked by prefix only
- RT9 | SUGGEST | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/i18n/en.ts:165 | English screenshot copy now repeats the partner name through a second placeholder; wording is David's call
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/pact/PactTermsScreen.test.tsx:96 | One screen-test line edited outside the stated ownership; needed and documented
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/check.mjs:106 | Web test wiring in check.mjs and package.json goes beyond the stated ownership; needed and documented
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/i18n/catalogues.test.ts:100 | Copy passed through other props or helpers is not caught; DECISIONS item 3 says so
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/i18n/catalogues.test.ts:149 | Any literal anywhere in the scanned source equal to a key counts as use; low risk of masking an unused key
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:511 | The English pactTerms screenshot wording change is flagged for David to confirm
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/i18n/en.ts:165 | Screen passes both partner values, so the English placeholder round trip holds
- RT16 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/i18n/catalogues.test.ts:62 | An unrelated literal equal to a key masks an unused key; rare, accepted trade-off
- RT17 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/i18n/catalogues.test.ts:139 | necessity: the empty ALLOWED list and its reason check could go; dismissed, the task asks for a reasoned allow list

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- copy.ts gaining an import would throw an unclear ReferenceError in the vm context (RT4) — `apps/web/lib/copy.test.mjs:23` — Confidence: 55/100 — hypothetical; the file header says it has no imports.

## Documented Deviations (not findings)

- `PactTermsScreen.test.tsx:96` follows the English catalogue change — Rationale: the placeholder fix changes the asserted sentence (changes log §Additional or Deviating Changes).
- English uses `{{partnerAgain}}` instead of a placeholder exception — Rationale: strict check and the code already passes both names.
- Added test `scans the app source` — Rationale: guards against a vacuously green walker.
- `scripts/check.mjs` argument list reformatted one per line — Rationale: line width.

## Outstanding (not findings)

- Manual: every `ALLOWED` entry is genuinely not user-facing copy (the list is empty) — pending human verification.
- Manual: Danish wording of new keys (none added; one deletion) — pending human verification.
- Manual: English `pactTerms.screenshot` wording ("…fine with {{partnerAgain}} keeping.") against UX-SPEC's "…fine with her keeping" — David's copy decision.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (worktree root, slice staged) — pass, `check: all 18 steps ok (--fast)`
- Negative control: `pact.weeks_one` in `da.ts` changed from `{{count}}` to `{{antal}}`, then `jest --ci lib/i18n/catalogues.test.ts` — fails as intended, 1 failed / 6 passed; restored with `git checkout -- lib/i18n/da.ts`, blob hash ed12ded equals the staged one

## Follow-Up Work

### Deferred from scope (planned)

- None.

### Discovered during review (new)

- Tighten the catalogue test's coverage edges (F-m1, F-m2, F-m3, F-m5) — Reason: the team found them as coverage gaps, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
