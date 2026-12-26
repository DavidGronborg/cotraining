<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp3-planning-api | agent: review:wp8-pact-profile-settings-shell -->
# Review: Pact profile (21) and Settings (22) shell

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp8-pact-profile-settings-shell-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp8-pact-profile-settings-shell-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp8-pact-profile-settings-shell-research.md`
**Reviewed at commit:** 4f58fa1d8fae41fc7ed193d622f2bbcd90d45a3a (slice staged in the index, uncommitted; round 2 after rework)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 7 (none blocking; carried as follow-up)

Round 2. The rework fixed both round-1 majors. The start date is read as a calendar day and formatted in UTC, so it is the same day on every device. "Ends" now shows the pact's last day, not the exclusive end instant (W6 decision 11). The minor test-pinning items RT3 to RT7 are fixed and verified. `node scripts/check.mjs` was re-run by this review with the slice staged: 18 of 18 steps ok, mobile 54 suites and 715 tests. No member raised a BLOCK. The round-2 team raised only SUGGEST and NOTE items: test pins and shell-scope gaps. One is a cross-slice item: the policy pages do not exist in `apps/web` yet, and this slice may not edit `apps/web`. It is deferred, and it stays under Outstanding for David.

Run unattended: the repo is the external `C:/dev/cotraining` worktree, so its `CLAUDE.md` gave the verification command. The skill text and the platform scripts were read from the platform checkout. The STAGE-INPUT has `ui: false`, so no conditional skill ran.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- none

### Major

- none open. F-M1 (RT1) and F-M2 (RT2) from round 1 are fixed. Each fix was verified in the code and pinned by a test (see Re-review 2).

### Minor

- **F-m7 (RT20):** With the profile unread, both member rows say the weekly target is not set although the pact carries both targets — `apps/mobile/features/pact/PactProfileScreen.tsx:154` — Confidence: 85/100
- **F-m8 (RT21):** The profile-unread test pins the names only, not what the weekly-target rows show — `apps/mobile/features/pact/PactProfileScreen.test.tsx:145` — Confidence: 90/100
- **F-m9 (RT26):** The status cases do not assert that a paused or completed pact shows no band — `apps/mobile/features/pact/PactProfileScreen.test.tsx:174` — Confidence: 90/100
- **F-m10 (RT27):** The band is checked for presence only. Its placeholder state and week count are not pinned — `apps/mobile/features/pact/PactProfileScreen.test.tsx:116` — Confidence: 85/100
- **F-m11 (RT30):** The policy rows go live whenever a link domain is set, but `apps/web` has no privacy or terms page yet. Deferred `outside-diff`: the slice may not edit `apps/web` — `apps/mobile/features/settings/policy-links.ts:21` — Confidence: 90/100
- **F-m12 (RT35):** necessity: the ends_at fallback in `pactDays` is reached only for a pact with no `starts_on`. It is an option to drop it, not a defect — `apps/mobile/features/pact/PactProfileScreen.tsx:102` — Confidence: 80/100
- **F-m6 (RT8):** carried from round 1. necessity: the `/en` prefix and the not-published row have no spec source. They are recorded as W6 decision 6 for David — `apps/mobile/features/settings/policy-links.ts:20` — Confidence: 80/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 311.5, pinned always) ran; security dropped (no critical path)
Findings log: written

Lead notes on round 2. No member raised a BLOCK. Every second-opinion claim was checked against the code:

- SO-A's policy-link claim holds. `app.config.ts:91-92` sets `extra.linkDomain` from `COTRAINING_LINK_DOMAIN`, and `apps/web/app` holds only the home and invite routes.
- SO-A's and SO-B's streak and TanStack claims hold and repeat round-1 notes.
- SO-B's necessity claim holds. `pactDays` takes the ends_at fallback only when `starts_on` is null, and the API sets both together.
- No claim was dismissed.

Several citations pointed past the end of their file (diff-output offsets): zero-context `PactProfileScreen.tsx:180/204/236/248` and `SettingsScreen.tsx:469`, SO-A `SettingsScreen.tsx:274`, SO-B `policy-links.ts:400`. The lead re-cited them to the lines the summaries describe. Where a round-2 item repeats a round-1 row, it gets its own row that names the earlier one.

The rows RT1 to RT19 are kept from round 1, and only their status changed. Fixed: RT1, RT2, RT3, RT4, RT5, RT6, RT7 and RT15 (RT15 is the same gap as RT3). RT8 stays confirmed: it is an option for David, and the slice did not change it.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:68 | A date-only starts_on is parsed as UTC midnight and shown in the device zone, so the start reads one day early west of UTC
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:71 | ends_at is the exclusive local-midnight end instant, so Ends shows the day after the last training day, in the device zone not the pact zone
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.test.tsx:113 | The dates assertion is a loose regex, so a wrong start or end day passes; pin the formatted dates under a fixed zone
- RT4 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.test.tsx:115 | The band check accepts pact-band or streak-chip; the screen renders only PactBand, so pin pact-band
- RT5 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.test.tsx:152 | The stale-over-cache test pins neither the last-updated line nor a Retry press
- RT6 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/settings/SettingsScreen.test.tsx:178 | The policy-link screen test runs only with a da profile; the en path is covered only by the unit test
- RT7 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/settings/SettingsScreen.tsx:24 | asLocale falls back to da for an unknown locale while applyMe keeps the current language, so the chips can disagree with the UI
- RT8 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/settings/policy-links.ts:20 | necessity: the en path prefix and the not-published row are options chosen without a spec source; recorded as W6 decision 6 for David
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/settings/SettingsScreen.tsx:61 | Settings reads and saves me through the session store, not TanStack Query; documented as W6 decision 9
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/pact/PactProfileScreen.tsx:123 | The streak is the W5 placeholder band because the pact API serves none; StreakChip is unused; W6 decision 2
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/settings/SettingsScreen.tsx:135 | The Retry read has no unmount guard, unlike the effect that checks a live flag; harmless but inconsistent
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/settings/SettingsScreen.tsx:121 | Policy rows follow the saved profile locale, not the shown language, so they can differ while a language save is in flight or failed
- RT13 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:111 | With the profile unread no member is matched, so both rows say the weekly target is not set although the pact carries both
- RT14 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/settings/SettingsScreen.test.tsx:77 | The WP9 and WP7 control matches text and labels only; an icon-only or neutrally worded control would pass
- RT15 | NOTE | fixed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.test.tsx:113 | The loose dates regex would pass a start shown one day early in a negative-offset zone; same gap as RT3
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/settings/SettingsScreen.tsx:61 | Settings uses the session store over typed lib/api me instead of TanStack Query; consistent with the profile screen
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/pact/PactProfileScreen.tsx:123 | The streak is a hard-coded building placeholder; a gap against the task wording, documented
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/PactProfileScreen.tsx:123 | The streak is a placeholder band, not a real value; David should know it is not served yet
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/settings/SettingsScreen.tsx:131 | Settings uses session.loadMe and local state, not TanStack Query; a documented deviation that works
- RT20 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:154 | With me unread, sides returns neither mine nor partner, so both member rows say target not set although both are set; RT13 raised to SUGGEST
- RT21 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.test.tsx:145 | The profile-unread test pins the names only, not what the two weekly-target rows show, so a change there goes unnoticed
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:98 | With starts_on present the last day comes from length_weeks and ignores ends_at; matches the server today but would drift if ends_at ever moves
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:121 | The pact profile never calls loadMe, so the generic You and Partner labels stay until another screen reads the profile
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/settings/SettingsScreen.tsx:144 | The Retry read sets the failure without the live guard the effect uses; the same observation as RT11
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/PactProfileScreen.tsx:176 | A paused pact shows its status words but neither paused_until nor who asked for the pause, though the pact view serves both
- RT26 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.test.tsx:174 | The status cases check only the words; nothing asserts that a paused or completed pact shows no band
- RT27 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/pact/PactProfileScreen.test.tsx:116 | The band is checked for presence only; its building state and zero weeks are not pinned, so a made-up streak value would pass
- RT28 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/settings/SettingsScreen.test.tsx:77 | The WP9 and WP7 control matches text and labels only; the same known limit as RT14
- RT29 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/settings/SettingsScreen.test.tsx:113 | The offline state has no test of its Retry press; only the error state presses Retry, and both use the same read
- RT30 | SUGGEST | deferred | outside-diff | af-crosscheck | second-opinion-a | apps/mobile/features/settings/policy-links.ts:21 | Policy rows go live whenever a link domain is set, but apps/web has no privacy or terms page, so they would 404 until a web slice publishes them
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/pact/PactProfileScreen.tsx:166 | An active pact always shows the building zero-weeks band because the API serves no streak; documented as W6 decision 2
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/settings/SettingsScreen.tsx:79 | Settings saves through the session store, not a TanStack Query mutation; documented as W6 decision 9
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/PactProfileScreen.tsx:166 | The placeholder band reads as zero weeks until the server serves a streak state; documented
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/settings/policy-links.ts:21 | Nothing in the repo confirms the policy pages are published on the link-domain host; the same gap as RT30
- RT35 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/PactProfileScreen.tsx:102 | necessity: the ends_at fallback in pactDays is reached only without starts_on, which the API never sends beside ends_at; an option to drop it

## Re-review 2

### Re-review 2 status

✅ Complete

What this round verified against the code:

- RT1 is fixed. `parseDay` reads `starts_on` into calendar parts (`PactProfileScreen.tsx:70-73`). `formatDay` formats UTC midnight with `timeZone: 'UTC'` (`:106-108`). Pinned at `PactProfileScreen.test.tsx`: the test checks the parts and spies on `toLocaleDateString` for the UTC option.
- RT2 is fixed. The last day is the start plus `length_weeks` weeks less a day (`:98-100`). Without a start, it is the day before `ends_at` in `pact.timezone` (`:102`), and an unreadable zone or instant gives null. This is recorded as W6 decision 11. The test pins `Starter 7.12.2026 · Slutter 3.1.2027`.
- RT3 and RT15 are fixed: the exact pin above, plus an English dates case. RT4 is fixed: `pact-band` is pinned and `streak-chip` is absent. RT5 is fixed: the stale line regex, the Retry press, the refetch and the stale block cleared. RT6 is fixed: an English profile opens `/en/privacy` and `/en/terms` (`SettingsScreen.test.tsx:190`). RT7 is fixed: `asLocale(value, shown)` (`SettingsScreen.tsx:29-32`), with a unit case and a screen case.
- The negative control for the rework is recorded in the changes log. With the minus-one and the UTC option removed, 3 of 18 cases failed. The restore was confirmed with grep. In this review's run the file holds both fixes.
- Scope is unchanged. Rework touched only `PactProfileScreen.tsx`, `SettingsScreen.tsx`, their tests and `docs/DECISIONS.md`. Nothing changed in `services/`, `infra/`, `apps/web` or `packages/` (`git diff --cached --stat` is empty there).

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- React "not wrapped in act" warnings from `AccountBar` and `TopChrome` remain in `TopChrome.test.tsx` — `apps/mobile/features/auth/TopChrome.test.tsx` — Confidence: 55/100 — they are warnings, not failures, and the changes log records them.
- `features/pact/InviteEntryScreen.test.tsx` flaked once in the implementer's full chain — Confidence: 60/100 — the flake is pre-existing W5 code outside this diff. This review's round-1 and round-2 runs of the check were both green.

## Documented Deviations (not findings)

- Settings reads `me` through the session store, not TanStack Query — Rationale: one source for `me` and the app language (plan Open Decisions; W6 decision 9)
- Streak placeholder instead of a served streak; `StreakChip` unused — Rationale: `PactResponse` has no streak (research Evidence; W6 decision 2)
- The baseline check ran after the first edits had been moved aside — Rationale: the edits were written during `npm ci`. The base files were restored with `git checkout --` before the baseline ran.
- The `ended` and unknown statuses are tested on `statusKey()`, not on the rendered screen — Rationale: `currentPact` drops them, so neither reaches the screen
- `TopChrome.test.tsx` stubs `authed` and keeps `listPacts` pending — Rationale: the real `authed` signed the session out with no stored pair
- Extra copy keys (fact labels, i18next plurals) and the wording `targetNotSet` "Weekly target not set" — Rationale: UX-SPEC words never blank
- The device-zone reading is pinned on its two halves (calendar parts, UTC formatting), not by switching the zone — Rationale: jest cannot change the process zone in-process (changes log, Rework round 2)

## Outstanding (not findings)

- Both screens on a device in da and en, with the TopChrome clearance and the camera-live pill. A device in a zone west of UTC is worth a glance for the dates line — from changes log §Manual verification (pending human)
- The policy URL contract (W6 decision 6). The pages must be published in `apps/web` before `COTRAINING_LINK_DOMAIN` is set for a build that users see (RT30) — from changes log §Manual verification (pending human)

## Validation Re-run (if performed)

- `node scripts/check.mjs` in `C:/dev/af-wt/wp8-pact-profile-settings-shell` with the slice staged (round 2) — pass, exit 0, `check: all 18 steps ok (--fast)`, mobile `Test Suites: 54 passed`, `Tests: 715 passed`
- `git status --short` — every slice file is staged. The only untracked files are this review's tracking files.
- Check-by-check notes, round 2:
  - #1 Plan coverage: every step from 0.1 to 5.4 and the added Rework 2 row are `[x]` in the log, each with a matching file.
  - #2 Research fidelity: the rework stays in `PactProfileScreen` and follows the research patterns. The citations were spot-checked at 4f58fa1 in round 1 and still resolve.
  - #3 Conventions: no Modal, no digit in the new copy, and tokens are used. DECISIONS.md has decision 11.
  - #4 Validation: green, re-run here.
  - #5 Scope: unchanged.

## Follow-Up Work

### Deferred from scope (planned)

- Export, delete account (WP9) and push settings (WP7) — Source: plan §Out of Scope
- A served `streak_state` replacing the placeholder — Source: research §Potential Next Research
- Pact leave, pause and renew on `/pact`, with `paused_until` and who asked for the pause — Source: plan §Out of Scope
- Published policy pages and the link domain (RT30, deferred outside-diff) — Source: research Open Decision 1

### Discovered during review (new)

- Pin the band's absence for the paused and completed statuses, and its placeholder state (RT26, RT27) — Reason: test lens round 2, Severity: SUGGEST
- Show the members' targets when the profile is unread, or call `loadMe` on `/pact`, and pin the result (RT20, RT21, RT23) — Reason: zero-context and test lens, Severity: SUGGEST
- Strengthen the WP9/WP7 control with an import check (no export, delete or push call reachable from `features/settings`) — Reason: RT14, RT28, Severity: NOTE
- The InviteEntryScreen loading/error test race (first case) — Reason: changes log release summary, Severity: NOTE

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
