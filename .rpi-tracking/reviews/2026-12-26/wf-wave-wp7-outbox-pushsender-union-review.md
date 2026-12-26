<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: union-review:wp7-outbox-pushsender -->
# Review: union review of wave wf-wave-wp7-outbox-pushsender (three slices, wp7-outbox-pushsender, wp2-mobile-invite-terms-today, wp0-web-invite-links)

**Related plan:** `.rpi-tracking/plans/2026-12-26/SLUG-plan.md` in each slice worktree under C:/dev/af-wt, SLUG being the slice slug
**Changes log:** `.rpi-tracking/changes/2026-12-26/SLUG-changes.md` in each slice worktree
**Research:** `.rpi-tracking/research/2026-12-26/SLUG-research.md` in each slice worktree, each recording commit 2a8fe8e87147f8764f4bb9d4341419688219e107
**Reviewed at commit:** main 2a8fe8e87147f8764f4bb9d4341419688219e107, with each slice staged and uncommitted on its branch run/slug at that commit, repo cotraining (C:/dev/cotraining)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

All three slices sit on the same base, main 2a8fe8e, which is also the commit each research artefact records, and each slice review reads Complete (round 2 for wp7 and wp2, round 1 for wp0). This review looks only at what the slices share. The repository's rules come from `C:/dev/af-wt/w5-union/CLAUDE.md`, `AGENTS.md` and the per-app AGENTS.md files; the procedure from the platform's `.claude/skills/rpi-review/SKILL.md` (1.0.8, 1e94c1dec59a) and `rpi-conventions` (1.1.13, 67c025802547), both equal to `SKILLS.lock.json`. I ran unattended with no Agent tool, so every check ran in this context. Each slice was diffed with `git -C <slice worktree> diff --cached main`, because the slices are staged, not committed.

Integration points checked:

- **Shared files.** Only `docs/DECISIONS.md` is changed by more than one slice (all three). No code, test, config or lockfile overlaps: wp7 stays in `services/api/`, wp2 in `apps/mobile/`, wp0 in `apps/web/`.
- **DECISIONS.md merge.** On a scratch index (`GIT_INDEX_FILE` in the session scratchpad, no worktree touched), wp7 and wp2 apply cleanly over main, and wp0 then fails at `docs/DECISIONS.md:386`: wp2 and wp0 both insert their W5 section directly before `## David's decisions`. The integrator resolves it by keeping both blocks as they are. Docs are outside the seal's fingerprint, so this conflict does not refuse a seal.
- **Invite links, web against mobile.** The web page's open-in-app link is `cotraining://i/{code}` and its universal link `<origin>/i/{code}` (`apps/web/lib/invite.mjs:124-127`). The mobile parser takes both forms (`apps/mobile/lib/pact/invite-link.ts:10-33`), and the native intent maps them to `/invite/{code}` (`apps/mobile/app/+native-intent.ts:12-21`). The mobile share link is `https://<link domain>/i/{code}` or `cotraining://i/{code}` (`invite-link.ts:50-55`), which the web page's `parseInviteCode` reads. Both sides use the API's URL-safe alphabet; the web side also caps the code at 200 characters. The Apple association covers `/i/*` only (`apps/web/scripts/write-association.mjs:24`), so an `/en/i/` link stays in the browser as both slices intend. The round trip holds.
- **The mobile drift test against the outbox settings.** wp2's `apps/mobile/features/pact/rules.test.ts` reads `services/api/cotraining/settings.py` as text. wp7 adds six keys to that file and changes none. I ran the test's own regexes against wp7's `settings.py`: all five int defaults (2, 3, 90, 4, 100) and the weekly target range (1 to 6) still parse, and no new key name collides with a mirrored one.
- **Migration head.** Only wp7 adds a revision (0004) and re-pins the head in the db tests; no other slice touches `services/`.
- **Repo-wide checks.** `scripts/check.mjs` holds no check that reads `docs/DECISIONS.md` across sections (only `scripts/secret-scan.mjs` names the file, in its comments), so the union adds no cross-file check failure that a per-slice check could miss.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1): the web slice's W5 decision 6 says the mobile app has no invite link support, which wp2 adds in the same wave.** Evidence: `docs/DECISIONS.md:398` in the wp0 worktree ("The mobile app has no `i/{code}` route, `associatedDomains` or Android intent filter yet"), against wp2's W5 decisions 7 and 8 and `apps/mobile/app.config.ts:138` (`associatedDomains` from `COTRAINING_LINK_DOMAIN`) and `apps/mobile/app/+native-intent.ts:12`. Confidence: 90/100.
  - Why: check #3 (docs ship with the code). Each sentence was true on its own slice's tree; after the union the log contradicts itself. The Android intent filter part stays true.
  - Recommended action: when landing the second of wp0 and wp2, amend wp0's decision 6 to point at wp2's decisions 7 and 8 and keep only the Android part as open. A doc edit is outside the seal fingerprint, so it needs no new review round.
- **F-m2 (RT2): three sections now number W5 decisions from 1, and code cites them as plain W5 decision N.** Evidence: `apps/mobile/lib/pact/invite-link.ts:2` cites "W5 decision 7", which is the mobile link domain in wp2's section, the Expo adapter in wp7's and the get-the-app link in wp0's. wp7's code carries more than thirty such citations (for example `services/api/cotraining/settings.py:145`, though that block's header names wp7). Confidence: 85/100.
  - Why: check #3. The W4 sections had the same shape and later citations qualify them (W4 pact-api decision 4, W4 hosting decision 5), so the convention already exists; this wave makes the unqualified form ambiguous for the first time in W5.
  - Recommended action: a follow-up doc pass qualifies the citations (W5 outbox, W5 mobile invite, W5 web invite decision N), or each W5 section's heading says which short name its citations use. Not a landing blocker: each citation sits in the subtree of the slice whose section it means.

## Review team

Posture: union
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:398 | The web slice decision says the mobile app has no invite link handling or associated domains, which the mobile slice in this wave adds; the joined log contradicts itself
- RT2 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/lib/pact/invite-link.ts:2 | Three W5 sections each number decisions from 1, and code cites plain W5 decision N, which after the union names three different decisions
- RT3 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:386 | The mobile and web slices both insert their W5 section before the David decisions heading; the second to land keeps both blocks unchanged when it rebases
- RT4 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/lib/pact/invite-link.ts:13 | A pasted English web invite address with the en prefix is not read as an invite by the mobile code field; rare, since every shared link uses the plain path

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The DECISIONS.md rebase conflict (RT3) — `docs/DECISIONS.md:386` — Confidence: 70/100 — certain to occur, but harmless when both blocks are kept; listed so the integrator expects it.
- English invite links pasted into the app (RT4) — `apps/mobile/lib/pact/invite-link.ts:13` — Confidence: 60/100 — `codeFromPath` wants exactly two segments, so `https://host/en/i/{code}` returns null; a user gets one only by copying the English web page's address bar, since the page itself shows the `/i/{code}` universal link.

## Documented Deviations (not findings)

- None at the union level. Each slice's deviations (wp7's public `StopOnSignal` in `jobs/heartbeat.py`, wp2's `lib/query-client.ts`, both outside the declared lists) are recorded in that slice's changes log and accepted in its review.

## Outstanding (not findings)

- The slice reviews' own open minors stay in their logs and findings files and are not filed again here (wp7 F-m5 to F-m8, wp2 F-m7 to F-m10, wp0 F-m1 to F-m4).
- wp0 decision 10: CORS on the API for the web origin is David's decision; until then the live invite page shows unreachable.
- Landing is David's: cotraining is a client-type repository, and the fast-forward of main is an A10 action he accepts.

## Validation Re-run (if performed)

- `git apply --cached` of the three staged diffs, in order, onto a scratch index of main — wp7 and wp2 apply, wp0 fails only at `docs/DECISIONS.md:386` (the expected keep-both conflict).
- The drift test's regexes from `apps/mobile/features/pact/rules.test.ts:13-24`, run with node against wp7's `services/api/cotraining/settings.py` — pass (all six mirrored defaults parse).
- Not re-run: each slice's `node scripts/check.mjs` (each slice review records a green run on its own tree). No combined tree was built, because this stage may not write outside its review and findings paths.

## Follow-Up Work

### Deferred from scope (planned)

- Android intent filter and the association file's live check — Source: wp0 decision 6 and wp2 decision 7.

### Discovered during review (new)

- Qualify the W5 decision citations by slice (RT2) — Reason: three W5 sections in one file, Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
