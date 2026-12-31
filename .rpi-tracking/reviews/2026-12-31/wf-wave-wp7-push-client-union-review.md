<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-push-client | agent: union-review:wp7-push-client -->
# Review: union review of wave wf-wave-wp7-push-client (one slice, wp7-push-client)

**Related plan:** .rpi-tracking/plans/2026-12-31/wp7-push-client-plan.md (in worktree C:/dev/af-wt/wp7-push-client)
**Changes log:** .rpi-tracking/changes/2026-12-31/wp7-push-client-changes.md (in worktree C:/dev/af-wt/wp7-push-client)
**Research:** .rpi-tracking/research/2026-12-31/wp7-push-client-research.md (in worktree C:/dev/af-wt/wp7-push-client)
**Reviewed at commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5 (the slice's base and research commit; the slice is staged and uncommitted). Repository C:/dev/cotraining main is now e3202f6, two commits ahead
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

The wave holds one slice, wp7-push-client (W14b, the mobile push client), so no two wave slices can change a file in common. The integration question is the slice against main and against the other open slices of the same repository. Main moved since the slice's research: 2e4b732 landed wp7-expo-push-sender (W14c), the server half of the same push feature, with its union log e3202f6. That is the edge that matters, and it is where both minors are. The client and the landed sender agree on the part that routes a tap by kind: the sender puts `data.kind` = the trigger's value (outbox.py, `kind=trigger.value`), the same names `lib/push/triggers.ts` mirrors. They disagree on the rest of the contract the client's DECISIONS W14b item 8 writes for the sender (RT1). Nothing breaks: every gap falls back to the documented default (Expo's fallback channel on Android, no action button on iOS, Today for a tap whose id is missing).

Written unattended by af-reviewer in mode union-review. Rules read: the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`; the verification command is the slice's jest set, as the slice review ran it. Skill text read in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547, both equal to `SKILLS.lock.json`; the preloaded rpi-conventions copy carries the same header. No Agent tool: the work ran in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** the landed sender does not send the payload contract this slice writes for it — docs/DECISIONS.md:1132 in the slice, against services/api/cotraining/adapters/push/expo.py:142 on main — Confidence: 100/100. W14b item 8 asks the sender (named `wp7-expo-push-sender`) for `data: {kind, session_id?, week_start?}`, an Android `channelId` per item 6, an iOS `categoryId` per action, and `interruptionLevel: timeSensitive` for `snap_now`. The sender that landed in 2e4b732 sends `to`, `body`, `data: {kind}`, `priority` and `sound` only (main DECISIONS W14c item 6, line 1130). Effect once both are on main: on Android every push goes to Expo's fallback channel, so the client's three channels (`snap-now`, `reminders`, `nudges`) go unused; on iOS no category button and no time-sensitive `snap_now`; a tap on `session_finished`, `verification_pending`, `session_missed`, `rescue_expiring` or `week_closed` opens Today because the id is absent. Every one is the client's documented fallback, so the slice's goal stands. Deferred, reason contract-change: the fix is a sender change in `services/`, outside this diff, and the outbox record must carry the ids first.
- **F-m2 (RT2):** two statements in the slice become false when it lands on main — apps/mobile/lib/push/channels.ts:5 — Confidence: 95/100. channels.ts:5 says the sender names the channel and category per push (it does not, RT1), and DECISIONS W14b item 8 (line 1132) ends with "Today the outbox sends no data (PushMessage has none)": on main the sender now sends `data.kind`, so taps already open `/plan` and `/chat` by kind. Correcting either line while rebasing is an integration edit and would need another review round; fold the correction into the sender follow-up of RT1, or a docs-only re-review, as David prefers.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: union review, no team)
Fidelity: NOT_RUN (reason: union review, no team)
Second opinion A: NOT_RUN (reason: union review, no team)
Second opinion B: NOT_RUN (reason: union review, no team)
Lenses: none (union review)
Findings log: written

- RT1 | SUGGEST | deferred | contract-change | af-reviewer | lead | docs/DECISIONS.md:1132 | The landed Expo sender sends only kind in data and no channel, category, ids or interruption level, so the client contract in W14b item 8 is unmet and taps fall back
- RT2 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/lib/push/channels.ts:5 | After landing, channels.ts line 5 and W14b item 8 misstate the sender: it names no channel or category, and it now sends data kind, which the record says it does not
- RT3 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1121 | Rebasing onto main e3202f6 conflicts in DECISIONS, where W14c and W14b both add a section after W12n item 7; keep both sections whole so the seal reads rebased
- RT4 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/lib/auth/session.ts:28 | The open W14a slice wp1-signin-live conflicts with this one in session.ts, app.config.ts, mobile AGENTS and DECISIONS; adjacent additions only, so the second to land keeps both sides
- RT5 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1128 | The local unregister relies on the sender recording the device unregistered; W14c item 9 gives it up per row but keeps the device row, so a signed-out device stays until wp7-push-receipts
- RT6 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/AGENTS.md:56 | The slice review RT28, the root CLAUDE.md D6 line still locking push, is resolved by main: W14c amended that line for D12, consistent with mobile AGENTS line 56

## Lower-confidence notes (below report threshold)

- RT3, above: `git merge-tree` of the staged slice with main e3202f6 reports one conflict, `docs/DECISIONS.md`, where both slices insert a section after W12n item 7 and before `## David's decisions`. A resolution that keeps both sections byte for byte reads `rebased` to the seal; any other reads `integration-edit`. Confidence: 90/100 that it is textual only.
- RT4, above: `git merge-tree` of this slice's staged tree with wp1-signin-live's (C:/dev/af-wt/wp1-signin-live, wave W14a, outside this union) conflicts in `apps/mobile/lib/auth/session.ts` (line 28: one import each), `apps/mobile/app.config.ts` (lines 17, 112, 181: one env comment, one flag and one `extra` field each), `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`; `app/_layout.tsx`, `session.test.ts` and both catalogues merge cleanly. Every conflict is two adjacent additions. Landing order decides which slice pays; whichever is second must keep both sides as they are, or it is reviewed again. Confidence: 70/100 that a keep-both resolution also leaves the two flags' `extra` keys and the push history mark working together, which only a jest run on the merged tree shows.
- RT5, above: with W14c, Expo answers `DeviceNotRegistered` for the invalidated token and the drain gives that device up for the row, but the `devices` row is not deleted (W14c item 9, a migration it was not allowed). Nothing is delivered to the signed-out device; each later row for that user spends one message on it. Confidence: 85/100; filed as a note because it is the server's documented follow-up.

## Documented Deviations (not findings)

- The slice's declared list and its tree differ: `apps/mobile/lib/api/me.ts` (the registerDevice comment, slice review RT15) and `apps/mobile/lib/push/triggers.ts` with its test (deviation 3) are changed but not declared; `PushLifecycle.tsx`, `SettingsScreen.tsx`, `AGENTS.md` and `DECISIONS.md` differ from the declared names in case only. Both additions are logged in the changes log.
- The slice leaves the root CLAUDE.md alone (deviation 10); main's W14c edit now carries the D12 line (RT6).

## Outstanding (not findings)

- The manual criteria of the slice review stand: a push on David's iPhone and Android device with a tap opening its screen (App ID capabilities, APNs key and FCM credentials are David's), and David's read of the new `push` copy in both catalogues.
- Landing on the client repository C:/dev/cotraining is an A10 action David accepts first.

## Validation Re-run (if performed)

- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp7-push-client --slug wp7-push-client` (from the platform) — HOLDS review deb5fd832fc7
- `npx jest lib/push lib/auth/session lib/auth/sign-out-hooks app.config.push features/settings` (apps/mobile in the slice worktree) — pass, 13 suites, 200 tests. Main's two commits change only `services/`, `infra/`, `docs/` and `CLAUDE.md`, and the two mobile tests that read server text read `push_copy.py`, which main did not change, so the result carries to the rebased tree.
- `git merge-tree --write-tree` of the staged slice with main e3202f6 — one conflict, `docs/DECISIONS.md` (RT3)
- `git merge-tree --write-tree` of the staged slice with wp1-signin-live's staged tree — four conflicts, all adjacent additions (RT4)

## Follow-Up Work

### Deferred from scope (planned)

- The sender carries the client contract: `channelId`, `categoryId`, `session_id`, `week_start` and `interruptionLevel` for `snap_now` (RT1), after the outbox record holds the ids — Source: W14b item 8; a `services/` slice.

### Discovered during review (new)

- Correct channels.ts line 5 and the last sentence of W14b item 8 in that sender slice, or in a docs-only round — Reason: RT2, Severity: minor
- Land wp7-push-client and wp1-signin-live one after the other and keep both sides in their shared files — Reason: RT4, Severity: note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
