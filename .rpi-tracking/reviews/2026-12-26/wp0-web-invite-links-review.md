<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: review:wp0-web-invite-links -->
# Review: wp0-web-invite-links (the /i/{code} invite page)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp0-web-invite-links-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp0-web-invite-links-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp0-web-invite-links-research.md`
**Reviewed at commit:** 2a8fe8e87147f8764f4bb9d4341419688219e107 with the slice staged, uncommitted, in worktree C:/dev/af-wt/wp0-web-invite-links, branch run/wp0-web-invite-links
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

Ran unattended as the review lead (wf-wave, mode stage with a team). The repository is the external repository cotraining: its rules come from the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/web/AGENTS.md`, and the verification command `node scripts/check.mjs` from them and the task. Skill text read in the platform: rpi-review 1.0.8 (1e94c1dec59a) and rpi-conventions 1.1.13 (67c025802547), both equal to `SKILLS.lock.json`. No Agent tool: the five checks ran in my own context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** the language switch drops the invite code until the preview resolves — `apps/web/components/InvitePage.tsx:88` — Confidence: 90/100
  - Why: check 3 and the zero-context member. `switchHref` is computed at mount but stored only in the `setView` after `load()` settles (up to the 10 s timeout); until then the link falls back to `LOCALE_PATH[other]`, the other landing page.
  - Recommended action: set `switchHref` in its own state at mount, or before the fetch.
- **F-m2 (RT2):** the no-name row is a `dt` without a `dd` — `apps/web/components/InvitePage.tsx:115` — Confidence: 85/100
  - Why: check 3 and the zero-context member. HTML requires each `div` group in a `dl` to hold at least one `dt` followed by at least one `dd`; the changes log's deviation calls this valid markup, which it is not.
  - Recommended action: render `inviteNoName` as a paragraph before the list, or as a `dd` under the `inviteFrom` term.
- **F-m3 (RT3):** strict mode accepts a loopback http API base URL — `apps/web/lib/invite.mjs:165` — Confidence: 85/100
  - Why: the zero-context member; confirmed: `checkUrl` is called with `allowLoopbackHttp` true whatever `strict` is, so a deploy build can inline `http://localhost:…`, and the deployed page would always show unreachable.
  - Recommended action: pass `!strict` as `allowLoopbackHttp`, with a test.
- **F-m4 (RT4):** negative control 2 does not catch a component that renders the raw response body — `apps/web/scripts/verify-export.test.mjs:335` — Confidence: 85/100
  - Why: the test lens; reproduced: `previewFieldAccess` on a copy of the component that renders a stringified `body` returns no field. The control as the task states it (a page reading a non-contract field) bites, and `normalizePreview` stays the real barrier, so this is a hardening gap, not a failed control.
  - Recommended action: assert in the test that `res.json()` is read only as the argument of `normalizePreview`.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 131.5, pinned always) picked; security (score 0) dropped: no critical path
Findings log: written

The fidelity verdict is aligned and every requirement row was spot-checked against its cited line. No member raised a BLOCK, so none needed re-verification. Every second-opinion claim was fact-checked: the missing CORS on the API (`git grep -i cors` over `services/` finds nothing), the preview fields and statuses (`openapi.json` holds 200, 404, 422, 429 and 503, and the two schemas' property names equal `PREVIEW_FIELDS` and `TERMS_FIELDS`), the mobile app having no `i/{code}` route (`apps/mobile/app/` holds `_layout`, `index`, `profile`, `welcome`) and the scheme `cotraining` (`apps/mobile/app.config.ts:118`) all hold. Second opinion B's two necessity options are dismissed: plan Step 2.2 asks for the language switch, which keeps W3 decision 1's explicit switch, and plan Step 3.3 makes `previewFieldAccess` the task's second negative control itself, so neither is code the change does not need. Three member citations pointed past the end of their file (`InvitePage.tsx:229`, `InvitePage.tsx:272`) or at a doc comment (`invite.mjs:51`); their rows below cite the line the claim is about.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/web/components/InvitePage.tsx:88 | The language switch link points to the other landing page, without the invite code, until the preview resolves
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/web/components/InvitePage.tsx:115 | The no-name row puts a dt without a dd in the dl, which is invalid list markup
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/web/lib/invite.mjs:165 | Strict mode still accepts an http loopback API base URL, so a deploy build could inline localhost
- RT4 | SUGGEST | confirmed | - | af-reviewer | test | apps/web/scripts/verify-export.test.mjs:335 | Negative control 2 does not catch a component that renders the raw response body instead of normalised fields
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/components/InvitePage.tsx:57 | No test renders InvitePage or checks its fetch options, so a regression in credentials, referrer or cache goes unseen
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/scripts/verify-export.mjs:215 | The field-access scan matches only identifiers named preview or terms; an alias passes, normalizePreview stays the barrier
- RT7 | NOTE | deferred | contract-change | af-reviewer | zero-context | docs/DECISIONS.md:402 | The API sends no CORS headers, so the deployed page shows unreachable until a services slice adds an allow-list
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | apps/web/lib/invite.mjs:126 | The universal link always uses the Danish path, so an English reader tapping it lands on the Danish page
- RT9 | NOTE | confirmed | - | af-reviewer | test | apps/web/components/InvitePage.tsx:49 | The state mapping in load has no test for a missing URL, a malformed body, a fetch error or a timeout
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/web/lib/invite.mjs:124 | The app scheme link has no matching route in the mobile app yet, recorded for a later mobile slice
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/web/lib/invite.mjs:101 | Expired and unknown codes share one invalid state because the API returns one 404, consistent with the contract
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/web/scripts/verify-export.mjs:171 | The first-party fetch exemption is exercised only by synthetic tests, since the real bundle fetches a variable URL
- RT13 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/web/components/InvitePage.tsx:100 | necessity: the language switch is not required by the task; dismissed, plan step 2.2 asks for it
- RT14 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/web/scripts/verify-export.mjs:210 | necessity: the field-access scan duplicates normalizePreview; dismissed, it is the task's second negative control

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The live preview cannot work until the API allows the site's origin (CORS) — `docs/DECISIONS.md:402` — Confidence: 70/100 — real and observed, but outside this slice's ownership and recorded as open decision 10 for David; carried as RT7.

## Documented Deviations (not findings)

- Copy key `inviteLinkLabel` added and the reliability label states its 0 to 100 scale — Rationale: readability and SPEC AC-6.2 (changes log §Additional or Deviating Changes).
- Open-in-app and universal links shown in every state with a parsed code, including invalid — Rationale: plan Step 2.2 read literally.
- The fetch rule moved from `SOURCE_PATTERNS` to a global `FETCH_PATTERN` with the host captured — Rationale: the first-party exemption of Step 3.1 (f); the problem text is unchanged.
- The credential URLs in the `readWebConfig` tests are built at run time — Rationale: the repository's secret scan flags a literal `user:pass@host`.

## Outstanding (not findings)

- The page shows each state correctly in a browser — pending human verification (changes log §Manual verification).
- The Apple and Google association shapes against the vendors' documentation, and the SWA's rewrites and headers — pending, at David's first deploy (W3 decision 6, W5 decision 11).
- Danish and English copy reads naturally — pending David's read of `apps/web/lib/copy.ts`.
- CORS on the API — David's open decision 10; a `services/` slice.

## Validation Re-run (if performed)

- `node scripts/check.mjs` in the worktree, slice staged — pass: exit 0, `check: all 18 steps ok (--fast)`, web build printed `verify-export: ok` with both invite shells pre-rendered.
- Negative control 1 on a scratch copy of the real `out/`: the `/i/*` component replaced by `/x/*` in both Apple files — `verifyExport` reports `lacks the /i/* component in applinks.details[0].components` for each path; the unmodified copy gives no problem.
- Negative control 2: `previewFieldAccess` on the real component gives no field, on a copy reading `preview.inviter_email` gives `inviter_email`; on a copy rendering a stringified raw body it gives nothing (F-m4).
- `git grep` for a hard-coded domain, app id, store or TestFlight address under `apps/web` (tests excluded) — no line. `git ls-files apps/web/out` — empty. Staged paths outside `apps/web/` and `docs/DECISIONS.md` — none; the only untracked files are the three tracking artefacts.

Five checks: plan coverage holds (every step `[x]` in the changes log's `## Plan step status`, each with its file); research fidelity holds (the selected approach of a shared `.mjs` module, two static routes and build-time configuration was followed, the pattern of a pure problem-returning check tested on a synthetic tree was mirrored, and the review commit equals the research commit, so no citation drifted; spot-checked `openapi.json:1206`, `app.config.ts:118`, `write-association.mjs` `INVITE_COMPONENT`); conventions hold apart from F-m1 to F-m3 (lint and typecheck are clean); validation ran and passed; scope holds (apps/web and one new DECISIONS section only).

## Follow-Up Work

### Deferred from scope (planned)

- API CORS allow-list from configuration — Source: plan §Out of Scope, research Open Decision 1.
- The mobile `cotraining://i/{code}` route, associated domains and intent filters — Source: plan §Out of Scope.
- A Content-Security-Policy generator and a Smart App Banner — Source: plan §Out of Scope.

### Discovered during review (new)

- Root `CLAUDE.md` still calls `/i/{code}` a placeholder in its structure table — Reason: outside the slice's ownership, named in the changes log for the main session at land, Severity: Minor.
- A render test for `InvitePage`, or `load()` moved into `lib/invite.mjs` with `fetch` injected — Reason: RT5 and RT9, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
