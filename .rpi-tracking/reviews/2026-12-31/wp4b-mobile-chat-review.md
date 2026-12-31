<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4b-mobile-chat | agent: review:wp4b-mobile-chat -->
# Review: wp4b-mobile-chat (screen 16, the private pair chat, text and reactions)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4b-mobile-chat-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4b-mobile-chat-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4b-mobile-chat-research.md`
**Reviewed at commit:** c34951fb5759bfe3067e985c086f80cc5ae60ee6 (the slice is staged, uncommitted, in worktree C:/dev/af-wt/wp4b-mobile-chat)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Round 2. The rework round closed both Major findings (RT12, RT13) and seven of the round-1 Minor findings. I checked each fix against the code and its test. One small test-hygiene item is still open (RT35, F-m1): the second iOS test opens its `try` too late. It does not block landing. The fidelity check reads aligned again. No member raised a BLOCK.

Rules read: the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`. This is an external repository, and its verification command is `node scripts/check.mjs`. I read the skill text in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547. Both match `SKILLS.lock.json`, and the preloaded copy of rpi-conventions has the same header. This role has no Agent tool, so I ran the five checks myself.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) are in their own section below.

### Critical

None.

### Major

None. The round-1 Major findings are fixed (see Re-review 2).

### Minor

- **F-m1 (RT35):** The iOS "Sent" test opens its `try` only after render, typing and the Send press — `apps/mobile/features/chat/ChatScreen.test.tsx:417` — Confidence: 90/100. If any of those three steps fails, `Platform.OS` and the announce spy leak into later tests. The jest config has no `restoreMocks`. The changes log says both iOS tests restore in `finally`. The first one does (`:225` to `:242`). This one only half does. Fix: move the `try` up to directly after the spy is created, as in the test at `:220`. The fix is test-only, two lines, in one file. It is a follow-up for the next touch of the file, since any edit before landing makes the review seal stale.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 587.5, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Round 2. The round-1 rows RT1 to RT26 are kept byte for byte, and only their status changed: a row reads fixed where I checked the fix in this round's tree. RT27 onward are this round's rows. No member raised a BLOCK.

I fact-checked every second-opinion claim and found none that the code fails to bear out, so this round dismisses nothing. Where a member's line number did not point at the code it describes, the row gives the corrected line: Composer.tsx:302 is line 31 in a 58-line file, DECISIONS.md:1105 is line 1102, view.ts:48 and :53 are line 54, and queries.ts:36 is line 31.

Some rows are lowered on confidence, with the impact unchanged:

- Rows RT29 and RT30 come from the zero-context reviewer's two SUGGEST claims. I lowered them to NOTE: they hold, but only a NUL character or a leading byte-order mark reaches them, and nobody types either on a phone keyboard. That puts them at confidence 50.
- Rows RT41 and RT42 are second opinion B's necessity options. I keep them at NOTE because no behaviour depends on either.
- Row RT40 is deferred, reason contract-change. Its fix needs a client idempotency key on the API, and `services/` is outside this slice's bounds.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/chat/ChatLink.tsx:27 | The Today entry is a Pressable with a router push rather than TextLink, a documented deviation; role, label and the 44 pt box match
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | - | The composer clears on hand-off to the pending bubble rather than after the API accepts; documented, and the failed text survives in the bubble for Retry
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | - | Retry after a lost response can duplicate a message because the API has no idempotency key; an accepted residual in DECISIONS W13a item 7
- RT4 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | apps/mobile/lib/api/chat.ts:64 | The guard matches the contract: actor_id is a non-null UUID for every kind (chat.py:83, schema.d.ts:1923), so an item of another shape would be a contract change
- RT5 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/features/chat/queries.ts:33 | Focus or reconnect refetch: the app wires no focusManager or onlineManager (lib/query-client.ts is a default client), and the source guard forbids the option name
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/chat/ChatScreen.tsx:194 | A failed Earlier messages load shows the refresh error, and its Retry refetches the loaded pages instead of the earlier one
- RT7 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/chat/ChatScreen.tsx:93 | A 404 on a send or reaction switches to the unavailable view, which drops pending texts silently, and gone is never cleared
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/ChatScreen.tsx:105 | Retry re-posts with no idempotency key, the same residual as RT3, recorded in DECISIONS W13a
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/queries.ts:44 | Invalidation after a write refetches every loaded page in sequence, and the Sending bubble waits for all of them
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | - | The safety heading Reports about name also covers the Block panel; a copy note for the read David still owes
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/rules.ts:19 | JS trim and Python strip remove different whitespace sets, so a text made only of separator controls passes the client and gets a 422
- RT12 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.tsx:93 | A block mid-chat is untested: no ChatScreen test rejects a send with 404 and checks the unavailable view, no composer and no word of a block
- RT13 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.tsx:117 | The reaction error branches for 409 chat_closed and 404 are untested; only the 500 path is covered
- RT14 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/chat/no-realtime.test.ts:50 | The source guard negative control proves only the first two forbidden patterns can match; add a positive sample per pattern
- RT15 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/chat/queries.test.tsx:75 | Asserting refetchOnWindowFocus is undefined proves only that the option is unset, which TanStack reads as true
- RT16 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.test.tsx:235 | The Platform.OS replacement and the announce spy are restored at the end of the body, so a failed assertion leaks them into later tests
- RT17 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.test.tsx:407 | Block is only asserted present; no test shows that its Done ends the chat route
- RT18 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/chat/rules.test.ts:64 | No test pins the astral-character case of sendableText, which counts UTF-16 units by design
- RT19 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.test.tsx:259 | Only active and completed pacts are rendered; pending and paused have no case showing the composer and Block
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/chat/ChatScreen.tsx:72 | The closed and gone flags are never cleared for the life of the screen; conservative, and the API has no reopen path
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/chat.ts:65 | The item guard matches TimelineItemResponse, which always sends body, ref_id and reaction as nullable fields
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/chat/rules.ts:11 | No test guards the page size of 50 against the API default; harmless, because the app asks for it explicitly
- RT23 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/chat/ChatScreen.tsx:88 | When a send succeeds and the refetch after it fails, the pending bubble is dropped and the message is missing until the next good read
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/chat/view.ts:41 | Round trip checked: page order, oldest first within a page, and reactions folded by ref_id across pages match the API
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/chat.ts:137 | Round trip checked: the 409 detail reaches ApiError.code (http.ts:57-59) and maps to closed; a 404 maps to not-found and gives no reason
- RT26 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/features/chat/rules.ts:8 | necessity: dismissed, because the client limit drives the characters-left and too-long copy (Composer.tsx:28 and 48), which a 422 cannot replace
- RT27 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/chat/ChatScreen.tsx:198 | Read-only follows the pact status or a 409 seen in this screen; a completed pact gets the closed line and no composer, as the plan says
- RT28 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1102 | Retry after a lost response can duplicate a message with no idempotency key; the plan accepted it and DECISIONS W13a item 7 records it
- RT29 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/rules.ts:18 | The client rule is looser than normalise_text: a NUL, or a leading byte-order mark JS trim drops and Python strip keeps, passes and gets a 422; rare, lowered from SUGGEST
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/ChatScreen.tsx:107 | A send refused with 422 is marked Not sent with Retry, which the API refuses again; reachable only through the RT29 edge, lowered from SUGGEST
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/Composer.tsx:31 | Send is guarded by the busy prop, which updates on the next render, so two taps in one frame could post the same text twice; rare
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/ChatScreen.tsx:68 | With the session me not loaded, sides gives no partner and alone false, so messages read as the partner's and the safety group is hidden until me loads
- RT33 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/queries.ts:25 | Each write invalidates the infinite query, which refetches every loaded page in turn with no maxPages; the cost RT9 names
- RT34 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/chat/ChatScreen.tsx:155 | The safety heading Reports about the partner also holds the Block panel; a copy point for the read David owes, as RT10
- RT35 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.test.tsx:417 | The iOS Sent test opens its try only after render and send, so a failure there leaks Platform.OS and the announce spy; the first iOS test restores correctly
- RT36 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.test.tsx:324 | The no-unsent-text assertion cannot fail on end() keeping its lists, since the unavailable view draws no bubbles; it proves the view, not the clearing
- RT37 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/chat/ChatScreen.test.tsx:310 | The round-2 negative controls reverted code for four tests only; the new 404 send and 409 or 404 reaction cases discriminate by reading but have no recorded control run
- RT38 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/chat/view.ts:54 | A reaction whose message sits on an unloaded older page is dropped until Earlier messages loads it, so counts on old messages can read low; documented
- RT39 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/chat/queries.ts:31 | The page limit of 50 counts messages and reactions alike on the server page, so a reaction-heavy page shows few messages; Earlier messages still pages back
- RT40 | SUGGEST | deferred | contract-change | af-crosscheck | second-opinion-b | apps/mobile/features/chat/ChatScreen.tsx:97 | A send that fails ambiguously after the server stored it is marked Not sent, and Retry posts it again with no idempotency key, so it can show twice
- RT41 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/chat.ts:40 | necessity: ChatOther is kept only for page order and nothing reads it, so the type and its branch could go; an option, lowered from REQUEST_CHANGES
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/chat.ts:42 | necessity: ChatPage.newer is parsed and validated but nothing reads it while the polling form is unused; an option, lowered from SUGGEST
- RT43 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/chat/view.ts:54 | Cross-layer view of RT38: counts on loaded messages stay right, and a reaction on an unloaded message waits for Earlier messages

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, listed for the record and not filed as findings. Items below 50 are left out.

- The client's send rule is looser than the API's (`apps/mobile/features/chat/rules.ts:18`, `services/api/cotraining/domain/chat.py:96`). Confidence: 50/100, because it is rare in practice. `normalise_text` refuses a NUL character. A leading U+FEFF is dropped by JS `trim` but kept by Python `strip`, so the comment's claim that a text the client allows is never refused for its length is wrong for that one character. A send that hits either case gets a 422 and shows Retry, which is refused again (RT29, RT30). A cheap fix is to refuse NUL in `sendableText` and offer only Discard on `invalid`.
- Rows RT31, RT32, RT33 and RT36 to RT39: these hold against the code, but their impact is low.

## Documented Deviations (not findings)

- ChatLink is a Pressable with a router push, not TextLink. Rationale: the Today test mocks expo-router without Link (changes log, Additional or Deviating Changes).
- The composer clears when it hands the text to the bubble, so a second Send cannot post twice. Rationale: given in the changes log.
- The send mutation has `gcTime: 0`, so the text leaves the mutation cache. Rationale: the plan's derived objective that no chat text sits in any cache.
- Copy keys beyond the plan's list (`bubble`, `reactError`, plural `charsLeft`, and in round 2 `earlierError`), and no Retry once the chat has ended. Rationale: given in the changes log.
- The report-target pattern in `no-realtime.test.ts` is narrowed. Rationale: the bubble's testID matched the plan's literal pattern.
- Round 2 added a `sent` list in component state, drawn as the newest page (F-m7), and `end()`, which drops unsent bubbles on a 404 (F-m2). Both are recorded in DECISIONS W13a items 5 and 7.

## Outstanding (not findings)

- David's read of the Danish and English `chat.*` copy, now including `chat.earlierError`. RT10 and RT34 add the safety heading to that read.
- VoiceOver and largest-text checks on a device. These are David's. They are not in this slice, and no eas call was made.
- Out of band, recorded in DECISIONS W13a item 12: `useLeaveBlockedPact` does not forget the chat query after a block.

## Validation Re-run (if performed)

- `node scripts/check.mjs`, with the slice staged, run by this review: pass, exit 0 on the first run with no retry. All 18 steps were ok (--fast): pytest 2542 passed, mobile test 106 suites and 1670 tests, lint, typecheck, contracts and the web steps. No jest timeout and no XX000 from the parallel wp9-export-chat-messages run.
- The changes log records, for round 2, `node scripts/check.mjs` exit 0 on the first run, with mobile tests at 106 suites and 1670 tests. It also records typecheck and lint passing, and four negative controls that failed as expected.

The five checks:

1. Plan coverage: the changes log marks all 32 plan steps `[x]`, plus the added Rework 2 row, and each has a matching file.
2. Research fidelity: the research commit equals HEAD (c34951f), so no citation can have drifted. The selected approach still holds: one infinite query, a hand-guarded API module, a Today link, and inline Report and Block.
3. Conventions: the copy comes from the catalogue, in both languages, and marked for David's read (`da.ts:562`, `en.ts:558`). Tokens come from `theme`. There is no hitSlop, numberOfLines, Animated or Modal, the source guard enforces that, and the keys are 44 pt. No new dependency.
4. Validation: green. Each round-1 coverage gap now has a test that discriminates: the 404 send at `:310`, the 409 and 404 reactions at `:327` and `:339`, the Earlier error at `:245`, the accepted-but-unread send at `:426`, Block's Done at `:504`, and focus and reconnect in `queries.test.tsx:86`.
5. Scope: the staged paths are under `apps/mobile`, plus `docs/DECISIONS.md` and the tracking directory. Nothing is under `services/`, `scripts/spikes/`, `infra/` or `packages/`, and no lockfile changed.

## Re-review 2

I re-verified each round-1 finding against the round-2 tree:

- F-M1 (RT12), fixed. `ChatScreen.test.tsx:310` rejects a send with 404 and asserts four things: `chat-unavailable` shows, there is no input, composer, Block key or thread, no text matches block or blok, and the unsent text is gone.
- F-M2 (RT13), fixed. `:327` covers a 409 `chat_closed` on a reaction: closed, thread readable, no reaction error. `:339` covers a 404 on a reaction: unavailable, nothing about a block. The code path is `ChatScreen.tsx:128-132`.
- F-m1 (RT6), fixed. `isFetchNextPageError` keeps the stale row hidden and shows `chat-earlier-error` beside the Earlier key (`ChatScreen.tsx:197`, `:209`, `:224`). The test is at `:245`.
- F-m2 (RT7), fixed. `end()` clears both lists (`ChatScreen.tsx:91-95`), and DECISIONS item 5 records it.
- F-m3 (RT14), fixed. There are `SAMPLES` for every pattern and `ALLOWED` forms (`no-realtime.test.ts:50-76`).
- F-m4 (RT15), fixed. Both options are set to false by name (`queries.ts:36-37`). They are asserted false, and the test toggles focus and network (`queries.test.tsx:76-96`).
- F-m5 (RT16), fixed for the cited test (`:220-242`). The second iOS test half repeats the pattern: RT35.
- F-m6 (RT17), fixed. `:504` shows that Done calls `router.replace('/')` and reads the pacts list again.
- F-m7 (RT23), fixed. The `sent` list is drawn as the newest page (`ChatScreen.tsx:100`, `:196`), and the test is at `:426`.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- Snaps in chat, nudges in chat, system items, replies, an unread mark and live updates. These are behind the gate (D6, DECISIONS W13a item 12).
- `wp9-report-chat-message`, which makes a message a report target. A client idempotency key for sends (RT3, RT28, RT40, deferred contract-change).

### Discovered during review (new)

- Row RT35: move the `try` up in the iOS Sent test. Reason: a failing setup step leaks the iOS platform into later tests. Severity: Minor.
- Rows RT29 and RT30: refuse NUL in `sendableText` and offer only Discard on a 422. Reason: the client's rule is looser than the API's. Severity: NOTE.
- Rows RT9 and RT33: refetching every loaded page after each write grows with history. A `maxPages` setting would bound it. Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (David's copy read and the device checks). RT35 is a follow-up for the next touch of the test file: an edit before landing would stale the review seal.
