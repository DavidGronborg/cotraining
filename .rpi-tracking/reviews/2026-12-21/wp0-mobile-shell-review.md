<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: review:wp0-mobile-shell -->
# Review: wp0-mobile-shell (CoTraining W1a: Expo dev-build shell and TestFlight track)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp0-mobile-shell-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp0-mobile-shell-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp0-mobile-shell-research.md`
**Reviewed at commit:** a979753e880c549ae4fc044909fd6bc64908a1ee (uncommitted working tree on branch run/wp0-mobile-shell, repository cotraining)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

The shell does what the task asked: an Expo SDK 58 development build (expo-dev-client) with expo-router, TanStack Query, Zustand and i18next (da default, en), a typed GET /health call over the contracts type with ok and error states, a config-driven base URL, a strict app.config.ts for EAS builds, three eas.json profiles, docs/RELEASE-IOS.md, and the mobile steps in scripts/check.mjs. I re-ran the check, the iOS export, the config pickup and the negative control myself (below); all hold. The four minor findings are hardening and can go in a later slice; none blocks the merge.

Commands came from the cotraining repository's CLAUDE.md and AGENTS.md (node scripts/check.mjs), never the platform's. The predecessor path `.rpi-tracking/research/2026-12-21/wp0-mobile-shell-research.md` named relative to the platform does not exist there; the same file in the worktree was read.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT2, RT14):** apps/mobile imports @cotraining/contracts but its package.json does not declare it; it resolves only through the root workspace hoist — `apps/mobile/package.json:12`, `apps/mobile/lib/api/health.ts:3` — Confidence: 95/100
  - Why: checks #3 and the team. The import is type-only, so the bundle never needs it at runtime, but typecheck depends on hoisting. Recommended action: add `"@cotraining/contracts": "*"` to devDependencies (or dependencies) in a later slice.
- **F-m2 (RT3):** the health fetch has no timeout or abort signal, so an unreachable host can hold the loading text for the OS TCP timeout — `apps/mobile/lib/api/health.ts:35` — Confidence: 90/100
  - Why: confirmed by reading: fetch is called with no signal, and the queryFn does not pass the TanStack signal. Recommended action: pass the query signal plus a short AbortSignal.timeout.
- **F-m3 (RT11):** the QueryClient keeps the default three retries with backoff, so a dead API shows the loading state for several seconds before the error state — `apps/mobile/app/_layout.tsx:7` — Confidence: 90/100
  - Why: `new QueryClient()` with no default options. Recommended action: retry 0 or 1 for the health query.
- **F-m4 (RT8):** no test drives a missing apiBaseUrl (ConfigurationError thrown inside the queryFn) to the error state — `apps/mobile/features/home/HomeScreen.test.tsx:15` — Confidence: 85/100
  - Why: the config module is mocked to always return a URL. The path works by construction (TanStack turns a throw into isError), but nothing pins it.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, other tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 157.5, pinned always) ran; security dropped (score 0, no critical path), covered by the lead in a spot-check: no credential, key or token pattern in apps/mobile or docs/RELEASE-IOS.md, no git remote, no camera, push or realtime code outside the D6 guard test
Findings log: written

No member raised a BLOCK. Every second-opinion claim was fact-checked against the code: RT15 failed and is dismissed. RT1, from the zero-context reviewer, is dismissed because the default it objects to is what the task asked for.

- RT1 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | apps/mobile/app.config.ts:37 | A strict build defaults the API to localhost; the task asked for that default, no hosted API exists, and RELEASE-IOS.md steps 8 and 9 document the error state and the https fix
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/package.json:12 | apps/mobile imports the contracts package without declaring it; it resolves only through the workspace hoist
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/api/health.ts:35 | The health fetch has no timeout or abort signal, so an unreachable host can hold the loading state for the OS TCP timeout
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/home/HomeScreen.tsx:17 | A missing apiBaseUrl shows the same unreachable-server text as a network failure, so a misconfiguration would read as an outage
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | package.json:9 | Root engines is at least 22.13 while Expo 58 refuses Node 23 and 24.0 to 24.2; a range mirroring Expo would fail earlier
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app.config.ts:66 | usesNonExemptEncryption false is an export-compliance declaration in David's name; DECISIONS item 10 leaves it to him before the first submit
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/tsconfig.json:6 | The types include pattern is already covered by the ts glob; redundant and harmless
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/home/HomeScreen.test.tsx:15 | No test shows a missing apiBaseUrl ending in the error state with its retry button
- RT9 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/i18n/catalogues.test.ts:24 | Catalogue parity cannot catch a key used on screen but missing from both catalogues, such as the language label
- RT10 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/app.config.test.ts:55 | The refusal tests never pass a whitespace-only id, so dropping the trim in the config would go unnoticed
- RT11 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/app/_layout.tsx:7 | The QueryClient keeps the default three retries with backoff, delaying the error state for a dead API
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/app.config.ts:24 | The localhost default cannot be reached from a physical iPhone; RELEASE-IOS.md says so and gives the variable to set
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/eas.json:3 | The strict check relies on EAS applying profile env when it evaluates the config; only David's first eas build can confirm it
- RT14 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/package.json:12 | Same as RT2: the contracts import relies on the root hoist rather than a declared workspace dependency
- RT15 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/app.config.ts:26 | Asks the docs to explain the localhost default on a device; RELEASE-IOS.md steps 8 and 9 already do, so nothing is missing
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | package.json:9 | The engines bump reaches every workspace; it is recorded as W1a decision 4 and CLAUDE.md now says Node 22.13 or later
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app.config.ts:66 | The export-compliance declaration waits for David's confirmation, as the plan and DECISIONS item 10 say
- RT18 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app.config.ts:68 | The dev-client config plugin is not listed; autolinking should cover it, but only an EAS development build confirms it

RT18 was cited at app.config.ts:79, past the end of the 76-line file; the lead moved the citation to the plugins line it is about. RT6 and RT17 are the same observation from two members.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings.

- A TestFlight build made today always shows the error state — `apps/mobile/app.config.ts:37` — Confidence: 70/100 — intended by the task and documented, but once a hosted API exists, strict production builds should refuse a missing or non-https EXPO_PUBLIC_API_BASE_URL (Follow-Up).
- `apps/mobile/node_modules` exists beside the root one — Confidence: 55/100 — git-ignored, and the changes log shows a single react; I did not inventory what npm nested there.

## Documented Deviations (not findings)

- react-dom 19.3.0 as a direct dependency and the lockfile react dedupe — Rationale: npm had hoisted a second react (changes log, Additional or Deviating Changes; W1a decision 15). Verified indirectly: the check, the tests and the export pass.
- expo installed with npm install -w before npx expo install — Rationale: npx expo install needs expo present (decision 15).
- ESLint 9 instead of 10 — Rationale: what eslint-config-expo 58 pairs with (decision 14).
- i18next createInstance instead of the default export — Rationale: the Expo lint rule (decision 16).
- apps/mobile/app.json deleted — Rationale: app.config.ts is the config; a static file beside it would merge silently.
- DECISIONS W1a has 17 items, not 13 — Rationale: four decisions taken during implementation.

## Outstanding (not findings)

- The app runs as a development build, not Expo Go — pending David's eas build (changes log, Manual verification).
- RELEASE-IOS.md takes David from nothing to TestFlight internal testing — pending David following steps 1 to 8.
- eas.json profile env is applied when eas-cli evaluates app.config.ts — pending David's first eas build.
- The home screen reads well in Danish and English on a device — pending David.
- Export compliance (usesNonExemptEncryption false, W1a decision 10) — pending David's decision before the first eas submit.
- Landing order: this slice changes the root package.json, package-lock.json and scripts/check.mjs, which W1b slices also change; cut W1b from main after this lands (WAVE-PLAN change 7).

Plan coverage: every plan step, 1.1 to 6.7 plus the added 1.2a, is marked done in the changes log's Plan step status with a matching file or evidence line. Research fidelity: the selected approach (SDK 58 workspace, typed fetch over the contracts type, config-time guard keyed on a profile variable, steps appended to FAST without a shell) is what was built; the cited patterns (scripts/check.mjs FAST and spawnStep, check-stale.mjs bin resolution) are followed. Research commit equals the review base commit, so no citation drift. Scope: every changed path is in the plan; nothing from Out of Scope (eas runs, camera, push, realtime, web app, CI, remote, platform edits) appears.

## Validation Re-run (if performed)

Run by the reviewer in C:/dev/af-wt/wp0-mobile-shell, 2026-12-21, synthetic ids only:

- `node scripts/check.mjs` — pass: all 10 steps ok (--fast), mobile lint, mobile typecheck and mobile test included; Test Suites 6 passed, Tests 79 passed
- `npx expo export --platform ios --output-dir <session scratchpad>` in apps/mobile — pass (exit 0); written outside the worktree, nothing left behind
- `COTRAINING_IOS_BUNDLE_ID=dk.example.synthetic.cotraining COTRAINING_EAS_PROJECT_ID=00000000-0000-4000-8000-000000000000 npx expo config --type public` — pass (exit 0): bundleIdentifier dk.example.synthetic.cotraining, extra.eas.projectId the synthetic UUID, apiBaseUrl http://localhost:4710
- Negative control: `COTRAINING_BUILD_PROFILE=production` with the bundle id unset — exit 1, message "cotraining app.config: COTRAINING_IOS_BUNDLE_ID is not set (open item O1) for build profile "production". See docs/RELEASE-IOS.md"; restored (variable set again) — exit 0, bundle id back. Environment per command only; no file touched
- Spot scan of apps/mobile and docs/RELEASE-IOS.md for credential, key, camera, notification and WebSocket patterns — only the D6 guard's own negative assertions in app.config.test.ts:93-94; `git remote -v` prints nothing

## Follow-Up Work

### Deferred from scope (planned)

- Hosted API and pointing the app at it — Source: plan Out of Scope.
- Device-language detection, design tokens, art-direction icon, store metadata — Source: plan Out of Scope.
- npm audit's 22 moderate advisories in the Expo toolchain's dev dependencies, and the W1 secret-scan step — Source: changes log Release Summary.

### Discovered during review (new)

- Declare @cotraining/contracts in apps/mobile/package.json (F-m1) — Reason: dependency graph explicit, Severity: Minor.
- Health query timeout, abort signal and retry 0 or 1 (F-m2, F-m3) — Reason: an unreachable host shows loading too long, Severity: Minor.
- A HomeScreen test for the ConfigurationError path, a whitespace-only id case in app.config.test.ts, and a test that every t() key used on the home screen exists (F-m4, RT9, RT10) — Reason: tests pin behaviour that today holds only by construction, Severity: Minor.
- Once a hosted API exists: make strict preview and production builds refuse a missing or non-https EXPO_PUBLIC_API_BASE_URL, and narrow root engines to Expo's range (RT1, RT5) — Reason: a store build should never ship pointing at localhost, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
