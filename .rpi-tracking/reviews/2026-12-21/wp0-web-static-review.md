<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: review:wp0-web-static -->
# Review: wp0-web-static (Next.js static export for apps/web)

**Related plan:** .rpi-tracking/plans/2026-12-21/wp0-web-static-plan.md
**Changes log:** .rpi-tracking/changes/2026-12-21/wp0-web-static-changes.md
**Research:** .rpi-tracking/research/2026-12-21/wp0-web-static-research.md
**Reviewed at commit:** 4440ada24763377be1ebf872aafde8188deaa174 (base; the slice is staged, not committed)
**Review date:** 2026-12-21
**Repository:** cotraining, worktree C:/dev/af-wt/wp0-web-static, branch run/wp0-web-static

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 10

No confirmed BLOCK or REQUEST_CHANGES finding. The ten minors are hardening of the export check and its tests, and two hreflang points that matter only once the site has its real domain. They are listed for a follow-up slice or for W5 and do not block landing. The binding check was re-run by the lead and passes 18 of 18.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** The export check's link-source pattern rejects any absolute link href, including navigational rel=alternate and rel=canonical — apps/web/scripts/verify-export.mjs:34 — Confidence: 85/100
  - Why: zero-context reviewer; the pattern has no rel filter. Next emits absolute alternates once metadataBase is set, so the check would fail the build the day the real domain is configured. Latent today (no metadataBase).
  - Recommended action: count only resource rels (stylesheet, preload, modulepreload, icon, prefetch, preconnect, dns-prefetch) as sources, with a test for each side.
- **F-m2 (RT2):** hreflang alternates are relative and there is no x-default — apps/web/app/(da)/layout.tsx:13 (also apps/web/app/(en)/layout.tsx:12) — Confidence: 85/100
  - Why: zero-context reviewer; confirmed in the built out/index.html, which carries rel=alternate hrefLang=da href=/ and hrefLang=en href=/en/. Search engines expect fully qualified URLs. Fixing it needs metadataBase, which depends on F-m1.
  - Recommended action: with the real domain, set metadataBase and an x-default, after F-m1.
- **F-m3 (RT8):** No negative test for an invalid-JSON or wrongly shaped association file, or a missing root Apple copy — apps/web/scripts/verify-export.test.mjs:56 — Confidence: 90/100
  - Why: test lens; the only association negative is a missing assetlinks.json. The shape checks at verify-export.mjs:84-98 never fail in a test.
- **F-m4 (RT9):** The embedded-source and CSS url() patterns have no negative control — apps/web/scripts/verify-export.test.mjs:66 — Confidence: 90/100
  - Why: test lens; tests cover script src, protocol-relative stylesheet, CSS import and fetch only (verify-export.test.mjs:66-83).
- **F-m5 (RT10):** The invite page's lang check is never exercised by a negative test — apps/web/scripts/verify-export.test.mjs:61 — Confidence: 85/100
  - Why: test lens; the wrong-lang test targets en/index.html only.
- **F-m6 (RT11):** Strict mode is tested only through buildAssociation, not through the CLI flag or COTRAINING_WEB_STRICT — apps/web/scripts/write-association.test.mjs:47 — Confidence: 85/100
  - Why: test lens; the CLI path at write-association.mjs:97-108 is the one David's deploy uses and has no end-to-end test.
- **F-m7 (RT12):** The file round-trip test sets only the Apple ids; Android package and fingerprint on disk are not asserted — apps/web/scripts/write-association.test.mjs:69 — Confidence: 85/100
  - Why: test lens; confirmed by reading the test.
- **F-m8 (RT16):** The third-party scan misses a script element whose src is assigned in inline JS — apps/web/scripts/verify-export.mjs:33 — Confidence: 80/100
  - Why: second opinion A; the patterns match markup and call syntax only. The current output has none, so this is a gap in the guard, not a present leak.
- **F-m9 (RT18):** The /i/* rewrite also catches Next's RSC payload requests for the real path — apps/web/public/staticwebapp.config.json:4 — Confidence: 80/100
  - Why: second opinion B and zero-context (RT4); the export does emit out/i/placeholder/index.txt and __next files, so client navigation or a prefetch to /i/code would get HTML. No internal link targets /i/ today.
  - Recommended action: W5 tests a non-placeholder code in a browser and either avoids client navigation into /i/ or excludes payload files from the rewrite.
- **F-m10 (RT19):** verify-export checks the /i/* rewrite but not the two content-type header routes for the Apple file — apps/web/scripts/verify-export.mjs:102 — Confidence: 90/100
  - Why: second opinion B; dropping the header routes would pass the check, and iOS needs the extensionless file served as JSON.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, implementer opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 89.5, pinned always); security dropped (score 0, no critical path)
Findings log: written

The lead re-verified each member finding against the tree. Several zero-context citations pointed past the end of their file (they were offsets into a concatenated listing); the rows below carry the corrected line. Second opinion A's lockfile claim was fact-checked and dismissed: a package-set comparison of the base and staged lockfiles shows 0 packages removed, 88 added and 11 version changes (all typescript-eslint 8.76.0 to 8.77.0 plus one nested minimatch); the text diff only looks like removals because entries moved. Second opinion B's necessity option (remove the root Apple copy) holds as a fact, since the root path is a legacy lookup, but a necessity finding is an option, not a verdict: the copy is a documented choice (docs/DECISIONS.md W3 decision 3), costs one file and no risk, and the lead records it as a NOTE for David rather than as rework. The pinned test lens ran, and the security lens was dropped by the pick; the lead covered secrets by hand (synthetic ids only in tests, the secret scan passed on the staged diff, and the grep for a real Team id or fingerprint shape in the changes log is consistent with the tree).

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/web/scripts/verify-export.mjs:34 | Link-source pattern rejects any absolute link href, so navigational alternates would fail the build once metadataBase is set
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/web/app/(da)/layout.tsx:13 | hreflang alternates are relative paths with no x-default, so search engines likely ignore them
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/scripts/verify-export.mjs:69 | The default 404.html has no lang attribute and English-only text, and the export check does not look at it
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/public/staticwebapp.config.json:4 | The /i/* rewrite also catches RSC payload requests; W5 must avoid client navigation into /i/ or exclude payload files
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/scripts/verify-export.mjs:84 | Association shape check accepts empty id lists and the placeholder package; an optional strict mode would close the gap
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/scripts/write-association.mjs:26 | App id pattern accepts a trailing dot, and the fingerprint pattern rejects lower-case hex that tooling often prints
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/check.mjs:82 | Every fast check now runs next build and depends on the next bin path dist/bin/next
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | apps/web/scripts/verify-export.test.mjs:56 | No negative test for invalid JSON, a wrong association shape, or a missing root Apple copy
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | apps/web/scripts/verify-export.test.mjs:66 | Embedded-source and CSS url patterns have no negative control
- RT10 | SUGGEST | confirmed | - | af-reviewer | test | apps/web/scripts/verify-export.test.mjs:61 | The invite page lang check is never exercised by a negative test
- RT11 | SUGGEST | confirmed | - | af-reviewer | test | apps/web/scripts/write-association.test.mjs:47 | Strict mode is not tested through the CLI flag or the environment variable the deploy uses
- RT12 | SUGGEST | confirmed | - | af-reviewer | test | apps/web/scripts/write-association.test.mjs:69 | The file round-trip test does not assert the Android package and fingerprint written to disk
- RT13 | NOTE | confirmed | - | af-reviewer | test | apps/web/package.json:8 | The web test file list is duplicated in package.json and check.mjs, so a new test file can be skipped by one
- RT14 | NOTE | confirmed | - | af-reviewer | test | apps/web/scripts/write-association.test.mjs:87 | The missing-directory test uses a fixed temp path that a stale directory could make fail
- RT15 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | package-lock.json:1 | Claim that the lockfile removes mobile entries; a package-set comparison shows 0 removed
- RT16 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/web/scripts/verify-export.mjs:33 | Third-party scan misses a script src assigned in inline JS; current output has none
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/web/public/staticwebapp.config.json:4 | Rewrite target repeats the site.ts literal; verify-export catches drift, and rewrite-not-redirect is a deploy check
- RT18 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/web/public/staticwebapp.config.json:4 | Rewritten invite path may get HTML for RSC payload requests; W5 should test a real code in a browser
- RT19 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/web/scripts/verify-export.mjs:102 | Export check does not verify the content-type header routes for the Apple file
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/web/scripts/write-association.mjs:52 | A non-strict build ships placeholder ids; the deploy step must run strict
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/web/scripts/write-association.mjs:92 | necessity: the root Apple copy is a legacy lookup path; an option for David, kept as documented W3 decision 3
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/web/public/staticwebapp.config.json:3 | Rewrite and Apple content-type behaviour on Static Web Apps is unverified until the first deploy
- RT23 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:191 | Root CLAUDE.md and AGENTS.md still describe apps/web as empty; outside slice ownership, for the main session

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. Surfaced for the record, not filed as findings.

- Static Web Apps content type for the extensionless Apple file — apps/web/public/staticwebapp.config.json:8 — Confidence: 60/100 — the route header override is not stated in the host's documentation; only a deploy settles it (W3 decision 6).
- Association JSON shapes are from knowledge, not a read source — apps/web/scripts/write-association.mjs:70 — Confidence: 55/100 — the shapes match the commonly documented forms, and research lists reading Apple's and Google's documentation before W5.

## Lead checks

1. **Plan coverage.** All 28 plan steps carry [x] in the changes log's Plan step status, each with a matching file or command. No blocker. No finding.
2. **Research fidelity.** Commit unchanged since research (HEAD 4440ada2 equals the research commit), so no stale-citation drift. The implementation follows the Selected Approach: App Router static export, two root layouts for da and en, one pre-rendered invite shell with an SWA rewrite, a zero-dependency post-build association writer from COTRAINING_ variables with a strict mode (pattern apps/mobile/app.config.ts), and a webBin twin of mobileBin in check.mjs. Spot-checked citations: scripts/check.mjs mobileBin and FAST list, package.json workspaces, .github/workflows/ci.yml runs check.mjs --full. The three deviations are documented (below). No finding.
3. **Convention compliance.** Zero-dependency scripts, no shell, root resolved from the file, constant argument lists; LF tsconfig; AGENTS.md has Overview, Stack, Boundaries, Commands, Conventions plus Configuration; DECISIONS section follows the per-slice format and is insertions only. Lint passes with zero warnings. No finding.
4. **Validation evidence.** Re-run by the lead (below): 18 of 18 steps ok. Negative controls recorded in the changes log for an injected third-party script and a missing English page. No finding.
5. **Scope discipline.** The staged change touches only the owned paths: apps/web, root package.json and lockfile, scripts/check.mjs (web steps and an optional env argument on spawnStep, existing calls unchanged), docs/DECISIONS.md. No apps/mobile, services, ci.yml or root CLAUDE.md edit. No hosting, cloud call, git remote, analytics or third-party script. No finding.

## Documented Deviations (not findings)

- verify-export applies each source pattern only to the file types it can load from, with CSS patterns case-sensitive and CSS-only — Rationale: a bundled URL polyfill feature test tripped the broad pattern; scoping avoids a growing host allowlist (changes log, Additional or Deviating Changes).
- tsconfig.json committed in the form Next 16.5.3 writes, folded to LF — Rationale: plan Step 4.5, so a build leaves the tree clean.
- uv sync ran with npm ci in Step 1.1 — Rationale: the fresh worktree needed the Python environment for characterisation.
- typescript-eslint re-resolved 8.76.0 to 8.77.0 — Rationale: install side effect, recorded in W3 decision 4; mobile steps pass unchanged (confirmed in the lead's re-run).
- webBuild passes WEB_ENV to the association writer and verifier, so an exported COTRAINING_WEB_STRICT makes the check's build strict — Rationale: changes log; the check never sets it.

## Outstanding (not findings)

- Manual: Danish and English copy reads naturally and claims nothing the product does not do — pending human verification (changes log).
- Manual: on first deploy, the Apple file is served as application/json with no redirect, and /i/anything shows the placeholder — pending David's deploy (W3 decision 6).
- Manual: no real Team id or fingerprint in any committed file or tracking artefact — pending human review of the staged diff; the lead's reading found synthetic values only.
- node scripts/check.mjs --full not run in the worktree (shared compose project and port across parallel worktrees, W2 decision 10); run it on main after the land.
- Root CLAUDE.md and AGENTS.md updates for the web commands, for the main session on landing (W3 decision 10).

## Validation Re-run (if performed)

- node scripts/check.mjs (fast, in C:/dev/af-wt/wp0-web-static with the slice staged) — pass, exit 0, all 18 steps ok, including web lint, web typecheck, web test, and web build. The build listed routes /, /_not-found, /en and /i/placeholder; write-association wrote 3 files; verify-export ok.
- Lockfile package-set comparison of base 4440ada against the staged package-lock.json — 0 removed, 88 added, 11 changed.
- Built output inspected: out/index.html has lang da, out/404.html has no lang attribute, out/i/placeholder/ holds index.html, index.txt and __next payload files.

## Follow-Up Work

### Deferred from scope (planned)

- The real invite handler and GET /invites/code — Source: plan Out of Scope (W5 wp0-web-invite-links).
- Mobile associated domains and Android intent filters — Source: research Potential Next Research.
- Reading Apple's and Google's association-file documentation before W5 — Source: plan Out of Scope.

### Discovered during review (new)

- Harden verify-export: resource-rel filter for link hrefs, header-route check, optional strict mode for deploys, and the missing negative tests (F-m1, F-m3 to F-m8, F-m10) — Reason: team findings, Severity: minor.
- With the real domain: metadataBase, absolute hreflang and x-default (F-m2), and a localized not-found page (RT3) — Reason: zero-context review, Severity: minor.
- W5 browser test of a non-placeholder invite code and the RSC payload rewrite (F-m9) — Reason: second opinion B, Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
