<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: review:wp4-mobile-live-client -->
# Review: wp4-mobile-live-client (mobile live socket client, partner live view, screen 15)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md`
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-mobile-live-client-changes.md`
**Research:** `.rpi-tracking/research/2027-01-01/wp4-mobile-live-client-research.md`
**Reviewed at commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (the slice staged in the worktree, uncommitted; round 2 reads the tree after rework round 2)
**Review date:** 2027-01-01

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Round 2. Worktree `C:/dev/af-wt/wp4-mobile-live-client` (repo cotraining, branch `run/wp4-mobile-live-client`). Skill texts read from the platform checkout: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.13 67c025802547 (preloaded and project copies carry the same header); both equal `SKILLS.lock.json`. The `Agent` tool is not available to this role agent, so all five checks ran in its own context. Rework round 2 fixed both majors and every round-1 minor, each verified against the code below. Three small confirmed suggestions remain; none is a defect in what the task asks, and they are carried as follow-up work.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None open. Round 1's F-M1 (RT1) and F-M2 (RT7) are fixed; see Re-review 2.

### Minor

- **F-m8 (RT26):** the backoff attempt counter's reset on `ready` has no test — `apps/mobile/features/live/client.ts:207` — Confidence: 85/100. Every reconnect test starts from attempt 0, so removing the reset passes the suite; a long session with repeated drops would then sit at the 30 s cap. Add lose, ready, lose again, expect the first delay.
- **F-m9 (RT33):** no week read follows the first `ready` — `apps/mobile/features/live/useLive.ts:86` with `client.ts:204` — Confidence: 80/100. A partner session that changes state between the screen's first REST answer and the `subscribe` is missed until the next frame or resync. A small window; a week invalidation on every `ready` would close it.
- **F-m10 (RT34):** necessity option: `follow`/`unfollow`, `MAX_TOPICS` and the session topic serve more than the one pact topic the hook follows — `apps/mobile/features/live/client.ts:99` — Confidence: 90/100. This is round 1's RT17 option again; W16b decision 11 took it (kept for the media slice, which follows a session topic). Set to SUGGEST by the lead: an option already decided, not a verdict.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 577.5, pinned always); security dropped (score 0, no critical path)
Findings log: written

Round 1 rows RT1 to RT19 keep their text; only their status moved. A row is `fixed` only where this round read the fix and its test (and, for RT1, re-ran a negative control). Round 2 rows start at RT20. No member raised a BLOCK. Every second-opinion claim was fact-checked against the code: one is dismissed (RT32; `services/api/cotraining/app/live/signals.py:200` matches the frame's keys exactly itself, and its header at line 9 says a later payload key can never reach a frame, so the client's exact-key match mirrors the server rather than risking it). Citations corrected to lines that exist: RT25 from view.ts:131 (24 lines) to view.ts:21, RT27 from PartnerLiveScreen.test.tsx:318 (237 lines) to the live case at 151, RT28 from useLive.test.tsx:319 (235 lines) to the signed-out case at 209, RT29 from source-guard.test.ts:28 to the image rule at 31, RT35 from useLive.ts:110 to resume at 108. RT34 is second opinion B's REQUEST_CHANGES necessity option, set to SUGGEST by the lead because decision 11 already took it (see F-m10). RT20, RT23, RT25 and RT31 restate round-1 notes RT4, RT6, RT5 and RT13 from the current lines.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/live/client.ts:174 | Any token rejection closes the channel for good, but authed also rejects on a transient refresh failure while the user stays signed in, so live updates end until remount
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/live/PartnerLiveScreen.tsx:59 | After a terminal close the screen shows no notice and never refreshes the REST snapshot, so a dead channel looks healthy
- RT3 | NOTE | fixed | - | af-reviewer | zero-context | apps/mobile/features/live/client.test.ts:236 | Only the session-ended token rejection is tested; no test covers a network or unavailable rejection while still signed in
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/useLive.ts:45 | No AppState handling: after the app returns from the background a reconnect can wait up to the 30 s backoff cap
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/view.ts:21 | A due session whose slot has started but is not yet live is left out of next, so the screen skips the current slot
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/client.ts:223 | With the device clock behind the server beyond the expiry margin the same refused token is sent again, and the second 4401 is terminal
- RT7 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/features/pact/routes.test.tsx:128 | The new partner route sits in the pact guard group but the route test has no entry and no AC-8.5 case that it does not exist without a pact
- RT8 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/live/PartnerLiveScreen.test.tsx:107 | The skeleton test passes while the pact is still loading, so it cannot catch a broken week-loading branch
- RT9 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/live/useLive.test.tsx:133 | No test rerenders the hook without a pact id and checks that the socket closed normally and no new one opens
- RT10 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/live/client.test.ts:53 | Only the source guard has a recorded negative control; the token-first, sign-out and terminal-close tests have none
- RT11 | NOTE | fixed | - | af-reviewer | test | apps/mobile/features/live/client.test.ts:172 | No test pins a token promise that settles after its socket was replaced; the generation guard handles it untested
- RT12 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/features/live/client.ts:211 | A terminal close ends the client for good while the hook keeps the stale week until remount, with no hint that updates stopped
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/live/client.ts:222 | A 4401 close reconnects at once with no backoff; bounded per ready, so a server that closes 4401 after each ready reconnects once per ready
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/live/useLive.ts:63 | The hosted checks (ingress idle timeout, a min-0 replica staying up) remain unmeasured and are not covered by the fake-socket tests
- RT15 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/live/client.ts:205 | The client pings every 25 s but never checks for the pong, so a half-open socket stays ready with stale data
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/live/client.ts:205 | An error frame on the pact subscription is dropped, so the screen stays ready with no updates and no fallback refetch
- RT17 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/live/client.ts:92 | necessity: unfollow, MAX_TOPICS and the unused frame variants are generality the shipped hook never uses; cut or keep for the media slice
- RT18 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/live/PartnerLiveScreen.tsx:83 | A non-active pact with a partner shows the idle line with no next slot and opens no socket, as the plan decided
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2027-01-01/wp4-mobile-live-client-changes.md:129 | The copy key live.training replaces the planned key, and the retry and back keys are reused; the changes log documents both
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/useLive.ts:52 | Nothing reacts to the app returning from the background; a socket that died silently is noticed only by the pong timeout, up to about 35 s later
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/useLive.ts:57 | When the live address cannot be built the hook opens no client and stays idle, so a misconfigured base URL gives no sign that live updates are off
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/useLive.ts:74 | A token rejection at sign-out closes the client before the cleanup runs, so one week read is asked for while the session ends; harmless
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/client.ts:235 | With the device clock well behind the server the same expired token is sent after a 4401, and the second 4401 stops the channel until Resume
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/source-guard.test.ts:21 | The comment stripping ignores string literals, so a comment marker inside a string hides the rest of the line from the guard; lenient only
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/live/view.ts:21 | The next slot takes only planned and due sessions still in the future, so a due session whose slot has opened is skipped
- RT26 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/live/client.ts:207 | No test covers the backoff attempt reset on ready; removing it passes every case and repeated drops would stay at the cap
- RT27 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/live/PartnerLiveScreen.test.tsx:151 | No screen test covers a live session with no start time, or a reconnecting or stopped notice over the week error state
- RT28 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/live/useLive.test.tsx:209 | The hook-level signed-out token case cannot tell the client close from the cleanup close; the client test is that rule's control
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/live/source-guard.test.ts:31 | The guard forbids image and media imports across the live feature, so the media slice that fills the snap seam must relax it in the same change
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/app/_layout.tsx:59 | The parallel dual-capture slice also edits the route layout, the catalogues and AGENTS.md; expect textual conflicts at landing
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/live/client.ts:227 | A 4401 close reconnects at once with no backoff, once per ready, matching the server's one reconnect per token lifetime
- RT32 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/features/live/frames.ts:58 | Exact key matching would drop every update if the server added a key; the server itself refuses any other key set, so the claim does not hold
- RT33 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/live/useLive.ts:86 | No week read follows the first ready, so a partner session changing between the first REST read and the subscribe is missed until the next frame
- RT34 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/live/client.ts:99 | necessity: follow, unfollow, MAX_TOPICS and the session topic serve multi-topic use the hook does not make; decision 11 keeps them for the media slice
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/live/useLive.ts:108 | Resume after a 4409 eviction can bounce between two devices if both users press it; manual only, so bounded

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- AppState reconnect latency after backgrounding — `apps/mobile/features/live/useLive.ts:52` — Confidence: 60/100 — with the pong timeout a dead socket is now noticed within about 35 s; a foreground resync would shorten it, untested on a device.
- The current due slot is skipped by `partnerView` — `apps/mobile/features/live/view.ts:21` — Confidence: 65/100 — whether UX-SPEC's "next slot" includes a started-but-not-live slot is a product question.
- Clock skew repeats a refused token — `apps/mobile/features/live/client.ts:235` — Confidence: 55/100 — needs the device clock behind by more than the expiry margin; Resume recovers.

## Documented Deviations (not findings)

- Socket and week read only in an active pact with a partner — Rationale: a session is live only in an active pact (DECISIONS W16b 2 and 5).
- `partnerView` takes epoch milliseconds — Rationale: the repo's clock helpers use ms.
- Copy key `live.training`, reuse of `retry` and `nav.back`, added `live.title` — Rationale: avoids `live.live`; `checkEachTest` requires a header.
- Danish error line reworded for names ending in s — Rationale: grammar; for David's read.
- The source guard does not name the plaintext store — Rationale: `lib/auth/no-async-storage.test.ts` refuses any file that names it.
- A generation counter ignores late callbacks of replaced sockets — Rationale: a repeated close scheduled a second reconnect.
- Extra AGENTS.md Overview sentence and `app/` row entry — Rationale: docs ship with the code.
- Rework 2: an `unsubscribed` of the pact's topic also ends the channel — Rationale: the same defect as F-m6.
- Rework 2: a Resume key beside the stopped notice — Rationale: without it the channel could come back only on remount (decision 10; two new copy keys for David's read).

## Outstanding (not findings)

- The da copy reads naturally, including round 2's `live.stopped` and `live.resume` — pending David's read (changes log, Manual verification).
- The partner sees the state change on a device within seconds against a local API with two synthetic testers — pending human verification.
- Hosted VERIFY items (ingress idle timeout against the 25 s ping, AC-4.13's 10 s p90) — belong to the WP4 gate.

## Validation Re-run (if performed)

- `npx jest features/live features/today features/pact/routes components/CameraLivePill.routes lib/i18n lib/auth/no-async-storage` in `apps/mobile` — pass (14 suites, 297 tests)
- `npx tsc --noEmit` in `apps/mobile` — pass (exit 0)
- `npm run lint -w @cotraining/mobile` — pass (exit 0, `--max-warnings 0`)
- Negative control for F-M1: in `client.ts` the signed-in branch of the token rejection was disabled (the patch asserted to apply), and `npx jest features/live/client` failed (1 failed, 26 passed); restored from a scratchpad copy, checked with `cmp` and `git diff --quiet` against the index, then 27 passed.
- `node scripts/check.mjs` — not re-run by this review; the changes log records rework round 2's run exiting 0 on the first try across all 18 steps with the slice staged (mobile test 138 suites, 2156 tests).

## Re-review 2

### Re-review 2 status

✅ Complete

Five checks on the reworked tree. Check #1 (plan coverage): every plan step and every rework row has an `[x]` in the changes log's `## Plan step status`, each with its files. Check #2 (research fidelity): HEAD is still the research commit bf2f5fb, so no citation drift; the rework stays inside the selected approach (the injected-socket client and the screen-scoped hook) and adds no new pattern; the server facts it leans on hold (`signals.py:42` and `:200` frame keys, the close codes in `services/api/AGENTS.md`). Check #3 (conventions): no literal copy, the new keys marked for David's read, AGENTS.md and DECISIONS (decisions 3 amended, 10, 11) updated with the code, CRLF folded in the source guard. Check #4 (validation): re-run above, all pass. Check #5 (scope): only `apps/mobile`, `docs` and `.rpi-tracking` changed; no package, lockfile, migration or server change; the round added no file.

Round-1 fixes, each read in the code:

- F-M1 (RT1, RT3): `client.ts:181-186` ends the channel only when `signedIn()` is false and otherwise drops and backs off; `useLive.ts:70` reads the session's live status. Tested at `client.test.ts:260` and `useLive.test.tsx:190`; negative control re-run by this review.
- F-M2 (RT7): `routes.test.tsx` maps `partner` and has "/partner does not exist" under AC-8.5, asserting the invite path, no live header, no `partner-` test id and no week read.
- F-m1 (RT2, RT12): a close the hook did not ask for reads the week again (`useLive.ts:74`), and `stopped` shows "Live updates have stopped." with Resume (`PartnerLiveScreen.tsx:47-51`); tested at `PartnerLiveScreen.test.tsx:188`.
- F-m2 (RT8): the pact's skeleton is `partner-loading-pact` (`PartnerLiveScreen.tsx:71`), and each skeleton has its own case (tests 108 and 116).
- F-m3 (RT9): `useLive.test.tsx:147` rerenders without a pact and checks a 1000 close and no new socket.
- F-m4 (RT10): controls C1 to C7 are recorded in the changes log; this review re-ran C3's equivalent.
- F-m5 (RT15): `client.ts:280-287` starts a 10 s pong timer per ping and drops the socket when it fires; tested at `client.test.ts:284`.
- F-m6 (RT16): `useLive.ts:78-81` closes the client on an `error` frame or an `unsubscribed` of the pact's topic; tested in the hook suite, with an `unsubscribed` of another topic left alone (`useLive.test.tsx:183`).
- F-m7 (RT17): kept, as the review allowed; decision 11 records it.
- RT11: `client.test.ts:303`.

Round 2's confirmed suggestions (RT26, RT33, RT34) are small and outside what the task requires: a missing test for a line that reads correctly, a narrow race at first subscribe, and an option already decided. They do not hold the slice; they are listed as follow-up work.

## Follow-Up Work

### Deferred from scope (planned)

- Snap images on screen 15 through the `features/live/snaps.ts` seam — Source: plan Out of Scope (the media pipeline slice). That slice must relax the source guard's media rule (RT29).
- Report and Block sheet (screen 23) on screen 15 — Source: research Potential Next Research.

### Discovered during review (new)

- AppState-aware resync for the live hook — Reason: RT4, RT20, Severity: minor.
- A test for the backoff reset on `ready` — Reason: RT26, Severity: minor.
- A week read on the first `ready` — Reason: RT33, Severity: minor.
- A visible sign when the live address cannot be built — Reason: RT21, Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
