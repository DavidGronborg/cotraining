<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-signin-live | agent: review:wp1-signin-live -->
# Review: wp1-signin-live (WP1 identity, the user part: a real sign-in on the TestFlight build)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp1-signin-live-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp1-signin-live-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp1-signin-live-research.md`
**Reviewed at commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5 (the slice staged, uncommitted, in C:/dev/af-wt/wp1-signin-live on run/wp1-signin-live; round 2, after rework round 2)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

Round 2. The rework closed every item on round 1's work list: F-M1 (the cold-start race), F-m1 to F-m6, each verified against the code and re-run. Four new minor items from the round-2 team are confirmed. None blocks the slice, and they are carried below as follow-up work. Apple, Google, the API sender, infra and docs still hold, and the fidelity check reads aligned. Before the merge, David's device test and hand steps remain under Outstanding.

## Findings

Reported findings carry confidence 80 or above. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None. Every plan step is marked `[x]` in the changes log's Plan step status table (Steps 1.1 to 6.3 plus the added 3.1a). `node scripts/check.mjs` passed with the slice staged after the rework (rework run 1, all 18 steps ok, exit 0, no retry needed).

### Major

None open. Round 1's F-M1 (RT1) is fixed. See Re-review 2.

### Minor

- **F-m7 (RT20):** The acs guards check only the https prefix of the link base, not the path — `services/api/cotraining/adapters/auth/config.py:172`, `infra/verify.mjs:232` — Confidence: 90/100. The app's parser accepts only `auth/magic-link` (`apps/mobile/lib/auth/magic-link.ts:15`), and the association claims only `/auth/*`. A base such as `https://<host>/` passes both guards, and its mailed links would never open the app, behind a 202. DEPLOY.md step 5 names the right value, and David's step 7 test to his own address would show the failure. Requiring the `/auth/magic-link` path in both checks closes it.
- **F-m8 (RT25):** The request screen's fallback failure branch has no test — `apps/mobile/features/auth/MagicLinkRequestScreen.tsx:45` — Confidence: 90/100. The tests (`MagicLinkRequestScreen.test.tsx:28-60`) cover ok, invalid address, 503 and network, but not an outcome that maps to `auth.error.failed`.
- **F-m9 (RT26):** No applied-and-reverted negative control for the FULL_NAME-only scope or the name prefill after the 16+ step — `apps/mobile/lib/auth/providers/apple.test.ts:60` — Confidence: 85/100. Named tests exist. The rework's control table (changes log, Validation, rework round 2) covers only the overwrite and the 50-character cap for the name.
- **F-m10 (RT30):** necessity: the association claims every `/auth/*` path, but the only mailed path is `/auth/magic-link` — `apps/web/scripts/write-association.mjs:73` — Confidence: 80/100. This is an option, not a verdict: a narrower component leaves any later `/auth` web page on the web. Today nothing else lives under `/auth`.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 430.5, pinned always) ran; security dropped (score 0, reason: no critical path), not pinned here, so the lead did not cover it as a lens; the secret handling and RT2 were still checked under the five checks
Findings log: written

Round 1 rows RT1 to RT18 are kept as written in round 1, and only their status changed. Fact-check notes for round 2: several member citations were diff-output line numbers past the ends of their files: MagicLinkOpenScreen.tsx:482 (a 66-line file), config.py:425, settings.py:758, session.ts:1766, email_acs.py:548, +native-intent.ts:193, MagicLinkRequestScreen.tsx:455, apple.test.ts:522 and routes.test.tsx:723. Each claim was checked at the real line, and the rows below cite that line. Second opinion B's citation write-association.mjs:1 is corrected to line 73, where the component is. RT19 restates RT5 and is regraded to NOTE for the same reason: a remount on a same-route navigation was not run. No round-2 claim failed its fact-check, so no row is dismissed.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/app/_layout.tsx:33 | The magic-link route is open while the session loads; it verifies in parallel with bootstrap, so a stored session can be overwritten or mixed with the link account and its refresh family never revoked
- RT2 | REQUEST_CHANGES | deferred | contract-change | af-reviewer | zero-context | apps/mobile/lib/auth/magic-link.ts:44 | Any page can hand a signed-out user a link token for the attacker's account and the app verifies it without asking, a login CSRF; the full fix needs device binding or an account-naming confirm in the API
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/auth/email_acs.py:87 | The access key is base64-decoded only at send time, so a malformed key builds fine and every send fails behind the 202 instead of the promised 503
- RT4 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/email_acs.py:68 | parse_connection_string does not validate the access key as base64; same defect as RT3, seen from the parser
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/auth/MagicLinkOpenScreen.tsx:27 | The started ref verifies once per mount; a second link tapped while the failed screen is on top probably does not remount it, so the new token is not taken (likely, not proven)
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:155 | A misconfigured acs makes the whole container 503, every authed route included, while DEPLOY.md line 68 says every identity route; the doc understates the blast radius
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/identity/commands.py:330 | A failed send is visible only as a log warning; a metric or alert on send failures would surface a dead sender before real users arrive
- RT8 | SUGGEST | fixed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-31/wp1-signin-live-changes.md:110 | Recorded negative controls skip the mobile magic-link parser, native-intent routing and the Apple name prefill; the flag-off item is a test case, not a patch
- RT9 | SUGGEST | fixed | - | af-reviewer | test | apps/web/scripts/verify-export.test.mjs:248 | The source-rule test plants use client and location only; the searchParams branch never gets a failing case
- RT10 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/auth/MagicLinkOpenScreen.test.tsx:53 | The open screen maps three failure kinds; tests cover unauthorized and unavailable but not network
- RT11 | NOTE | fixed | - | af-reviewer | test | apps/mobile/features/auth/MagicLinkOpenScreen.tsx:28 | No test opens a held link at a cold start with a stored session; the gap behind RT1
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/welcome/magic-link.tsx:1 | Route names differ from the plan because of the router fallback-by-name-length rule; documented deviation, W14d decision 9
- RT13 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/auth/email_acs.py:35 | The ACS endpoint, body shape and api-version are unverified until the first real send; a recorded VERIFY item, sender off by default
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/email_acs.py:35 | Same VERIFY item as RT13 on the api-version, the emails send path and the 202; already listed in the docs
- RT15 | NOTE | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/config.py:38 | The default link base stays the custom scheme, so an acs send without magicLinkBaseUrl mails a non-tappable link; DEPLOY.md step 5 covers it
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/auth/config.py:38 | Nothing in code or infra verify refuses acs with the custom-scheme default link base; a verify rule would catch an unusable mail
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:332 | A failed send is swallowed behind the 202; documented in W14d decision 4
- RT18 | SUGGEST | fixed | - | af-reviewer | lead | apps/mobile/app/_layout.tsx:72 | The open route is guarded by signed-out only, not by the magic-link flag, so every build verifies any mailed or crafted link; gating it shrinks the RT2 exposure
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/auth/MagicLinkOpenScreen.tsx:27 | Round 2 restates RT5: the effect takes a token once per mount, so a second tap of a link after a network failure may not reach a reused screen, and the error state offers only Back
- RT20 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/auth/config.py:172 | With acs the link base is checked for the https prefix only, here and in infra verify; a base without the auth magic-link path passes and mails links the app never opens
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/settings.py:144 | With a real sender the per-client request budget is shared by every caller while forwardedAllowIps is empty, so one caller can use up the hour of magic-link mail; W14d decision 13 names the follow-up
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:321 | Backing out of screen 2 drops the pending Apple name, and Apple sends it only once, so the prefill W14d decision 2 promises can be lost; the user types a name instead
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/auth/email_acs.py:113 | The urllib transport returns an HTTPError status without closing it, and urlopen follows redirects on its own; neither matters for the documented 202
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app/+native-intent.ts:23 | With the app flag off the association still opens the app for a mailed link, which then lands on the first screen without a word; documented in W14d decision 14 and RELEASE-IOS step 12.4
- RT25 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/auth/MagicLinkRequestScreen.tsx:45 | The request screen fallback branch that shows the generic failure text has no test; ok, invalid address, 503 and network are covered
- RT26 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/auth/providers/apple.test.ts:60 | The full-name-only scope test and the prefill after the 16+ step have named tests but no recorded applied-and-reverted negative control
- RT27 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/auth/routes.test.tsx:237 | No route-level case takes a held link for a new address through the open screen to screen 2; the age retry is tested at session-store level only
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:154 | A misconfigured acs answers 503 on every route, Apple and Google sign-in included; documented W14d decision 7, the same blast radius as RT6
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/auth/email_acs.py:35 | The ACS path, api-version, 202 and string-to-sign match the documented scheme and stay VERIFY items until the first real send, as RT13
- RT30 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/web/scripts/write-association.mjs:73 | necessity: the association file claims every auth path for the app, but the only mailed path is the magic-link one; a narrower component would leave other auth pages on the web
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/identity/commands.py:293 | The round trip holds: an https base plus a urlsafe token fits the app token pattern and the association, and the 16+ retry keeps the link unconsumed
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/auth/email_acs.py:163 | ACS signing signs the path with its query and the endpoint host, with a UTC GMT date; endpoint, body and api-version stay VERIFY items as documented
- RT33 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:75 | The link route is gated by the magic-link flag, which the plan did not ask for; a documented rework-2 choice from round 1 F-m2, stated in RELEASE-IOS
- RT34 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:76 | The route names email-link and magic-link replace the plan names; a documented deviation with its reason, as RT12

## Re-review 2

Work list from round 1: F-M1 and F-m1 to F-m6. Each item was verified against the code and its test:

- **F-M1 (RT1, RT11): fixed.** `MagicLinkOpenScreen.tsx:29-46` returns while `status === 'loading'`, takes the held token only once the status settles `signed-out`, and clears it unverified on any other settled status. `_layout.tsx:101-106` (`useDropMagicLinkWhenSignedIn`) clears a held link while signed in, which covers the case where the route goes away before the screen's effect runs. `routes.test.tsx` covers a cold start with a stored session and a held link (never verified, session kept, token cleared) and one without a stored session (verified once, after bootstrap). The changes log records four negative controls, all red. The age-required path stays correct: after `age-needed`, `started.current` keeps the effect from verifying a second time.
- **F-m1 (RT3, RT4): fixed.** `email_acs.py:75-80` decodes the access key with `validate=True` and refuses an empty decode. Four refusal cases and one composition case have controls.
- **F-m2 (RT18): fixed.** `_layout.tsx:75` guards the route on `magicLinkEnabled() && signedOut`, and `+native-intent.ts:23` maps a link to `/` and holds nothing while the flag is off. DEPLOY.md step 7 was reordered to match.
- **F-m3 (RT16, and the RT15 note): fixed.** `config.py:172` refuses `acs` without an https base (503), and `infra/verify.mjs:232` adds the rule with three self-test cases. The path itself is still unchecked: that is RT20 (F-m7).
- **F-m4 (RT8): fixed.** Applied-and-reverted controls are recorded for the parser (3), native-intent (2) and the Apple name (2).
- **F-m5 (RT9): fixed.** The `searchParams` branch fails for three planted page bodies.
- **F-m6 (RT10): fixed.** The `network` outcome is tested.

The rework touched 20 paths, all already in the diff. Nothing changed outside the work list, and no new dependency, migration or contract change came in. RT2 stays deferred (contract-change). The NOTE rows were not on the work list and stay as they were.

### Re-review 2 status

✅ Complete

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- A second link does not reach a failed open screen (RT5, RT19) — `apps/mobile/features/auth/MagicLinkOpenScreen.tsx:27` — Confidence: 70/100 — remount on a same-route navigation was not run. Subscribing to the holder instead of reading it once would remove the doubt, and a retry button would help too.
- The DEPLOY.md 503 sentence understates the blast radius (RT6, RT28) — `docs/DEPLOY.md:68` — Confidence: 75/100 — the behaviour matches the existing JWT-key path. Only the wording is off.
- The Apple name can be lost by backing out of screen 2 (RT22) — `apps/mobile/lib/auth/session.ts:321` — Confidence: 75/100 — real but rare, and the profile screen still takes a typed name.

## Documented Deviations (not findings)

- Route names `welcome/email-link` and `welcome/magic-link` instead of the plan's `welcome/email` and `welcome/link` — Rationale: expo-router's fallback sorts unguarded routes by name length (DECISIONS W14d decision 9).
- `welcome/magic-link` in its own `Stack.Protected` block — Rationale: leaves the shared signed-out block untouched for the parallel wp7-push-client slice.
- `ios.usesAppleSignIn` added (Step 3.1a) — Rationale: the task names the capability in the app config.
- `PendingSignIn` union beside `PendingCredential` — Rationale: the admin sign-in must never get the email arm.
- Rework 2: with the flag off, native-intent maps a link to `/` and holds nothing. F-m3 is fixed in the API as well as in infra verify. A link never replaces an existing session (W14d decision 14). Each is explained in the changes log.
- `auth.provider.email`, the copy with no minutes, one test file for the parser and the holder, the verify-export source rule, the `test_settings.py` and `CameraLivePill.routes.test.tsx` edits, the DEPLOY.md rewording for the secret scan, and the stale dev-sign-in sentences replaced: each is explained in the changes log.

Research fidelity: the review-time HEAD equals the research commit (232603f), so citations have not drifted. The rework follows the existing pattern: `usePendingInviteRedirect` for the layout hook, and the existing `AuthNotConfigured` to 503 path for the new config refusals. Convention compliance: ruff, mypy, scan and the secret scan ran in check.mjs. No secret or real address is in the diff; synthetic `example.test` values only. Scope: no deploy, cloud, git-remote or login call, no `scripts/spikes/` edit, no migration and no new dependency. The edits to shared files are additive.

## Outstanding (not findings)

- Sign in with Apple on a TestFlight build against the hosted dev API with David's own Apple ID: 16+, name prefilled, sign-out, sign-in again, account deletion. From the changes log, Manual verification (pending human). It needs a new native build and a deploy, both David's.
- The hosted API accepts the native token's audience (the bundle id). Pending the same device test.
- Google sign-in on iOS after David creates the client id (RELEASE-IOS.md step 12.2), then RT20 and RT40 on device. These are the spec's test ids, not this log's rows. Pending.
- A real magic-link mail arrives and opens the app (DEPLOY.md Email sender steps 1 to 7). Pending. This includes the ACS availability and price checks, and the app's `EXPO_PUBLIC_MAGIC_LINK=on` build before the link is tapped.
- The ACS send endpoint, body shape and api-version are current. Pending David's first real send.
- The sub-processor entry (O-P2) in the platform before any real address is sent. David's.

## Validation Re-run (if performed)

- `npx jest features/auth features/pact/native-intent lib/auth components/CameraLivePill app.config` (apps/mobile, lead, round 2): pass, 26 suites, 448 tests.
- `uv run pytest -q tests/auth tests/test_composition.py tests/app/test_identity_commands.py tests/test_settings.py` (services/api, lead, round 2): pass, exit 0.
- `node infra/verify.mjs --self-test` (lead, round 2): pass, exit 0.
- The lead did not re-run the full `node scripts/check.mjs`. The changes log records rework run 1 green with the slice staged (all 18 steps ok, pytest 2593 passed, no retry), and only the changes log changed after it.

## Follow-Up Work

### Deferred from scope (planned)

- Apple's own `AppleAuthenticationButton` look. Source: research, Potential Next Research.
- Android sign-in. Source: research, Potential Next Research.
- A shared magic-link rate-limit store and the ingress hop address (RT21). Source: research, Potential Next Research, and W14d decision 13.
- Account linking across providers by verified email. Source: research, Potential Next Research (David's decision).

### Discovered during review (new)

- RT2: bind a magic link to the device that asked for it, or confirm the account before consuming it. Reason: login CSRF through a handed-over link. It needs a contract change in packages/contracts. Severity: Major (deferred, contract-change). It should land before the sender is turned on for anyone but David.
- F-m7 (RT20): require the `/auth/magic-link` path of the link base in `email_sender_config` and `infra/verify.mjs`. Reason: a wrong path passes every guard. Severity: Minor. Do this before the sender is switched on.
- F-m8 (RT25), F-m9 (RT26): the missing request-screen fallback test and the two missing negative controls. Severity: Minor.
- F-m10 (RT30): narrow the association component to `/auth/magic-link` if no other `/auth` page is planned. Severity: Minor (necessity option).
- RT7: a metric or alert on magic-link send failures. Reason: a dead sender is otherwise visible only in logs. Severity: note.
- RT5, RT19: subscribe the open screen to the held token and give its error state a retry. Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
