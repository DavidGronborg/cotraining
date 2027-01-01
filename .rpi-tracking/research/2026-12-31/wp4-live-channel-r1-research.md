<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-live-channel-r1 | agent: research:wp4-live-channel-r1 -->
# Research: wp4-live-channel-r1 (rework round 1 of the /v1/live channel, F-M4 / RT29)

**Commit:** e316212a355a1cd0230157395972a2a2e240cd0d (round 0's work staged on top, uncommitted)
**Branch:** run/wp4-live-channel-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-live-channel-r1)
**Date:** 2026-12-31

Round 0 built `/v1/live` (WP4, E4-6, cotraining-D12). Its review (`.rpi-tracking/reviews/2026-12-31/wp4-live-channel-review-carried.md`) reads Needs Rework with one open Major: F-M4 / RT29, access fails open after a listener gap. This round fixes it fail-closed, tests it (a re-check that raises included), confirms the in-wave fixes hold, takes the cheap SUGGEST items, rewrites one AGENTS.md line for D12 and the push slices, and records the round in one DECISIONS line. File:line citations below are to the staged tree in this worktree.

## Scope and Success Criteria

- Scope in: `services/api/cotraining/app/live/hub.py` (the gap path), `services/api/tests/app/test_live_hub.py` (new gap tests, a negative control), `services/api/AGENTS.md` (the D6 line at line 32, the "Live channel" Closing follows and Limits bullets), `docs/DECISIONS.md` (W14e item 11, one round-1 line). Out: `apps/`, `infra/`, `scripts/spikes/`, any migration, any dependency.
- Assumptions: (1) the review's finding is right only if confirmed in code (done below). (2) The two round-0 conflict resolutions the task names (DECISIONS both sections kept; test_settings counts 115) are already in the staged tree and need no work. (3) `check.mjs` flake class (XX000 on `ct_owner`, deadlock, jest timeout) is retried up to 12 times by the implementer, not here.
- Success criteria for this research:
  - The planner can write the hub change and its tests without re-investigating the gap path.
  - The selected approach reuses the existing fail-closed loop and is supported by cited code.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --repo <worktree>` exits 2 ("git grep in C:/dev/af-wt/wp4-live-channel exited 128"): it enumerates the round-0 worktree `wp4-live-channel`, which no longer exists (its union worktree `w14-wp4-live-channel-union` is listed `prunable`). Done by hand per the skill: `git log --all -S"class LiveHub"` finds no commit; `git -C C:/dev/cotraining grep LiveHub main` finds nothing; `git branch -a --list "*live-channel*"` shows only this slice's `run/wp4-live-channel-r1`; `git grep -l -e LiveHub -e ct_live` in wp1-signin-live, wp4-media-pipeline-r1, wp4-mobile-start-live, wp4-moment-job and w15-wp4-live-channel-r1-union finds nothing. Round 0's code exists only as this worktree's staged tree, so this is the same slice continued, not a duplicate. The platform STATUS for pipeline cotraining is outside this repo and was not searched.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the task rests on one claim: on a listener gap `_handle` only pushes `resync` and keeps every subscription. `hub.py:226-230` reads `if isinstance(item, _Gap): for conn in self.connections(): conn.push(RESYNC); return`, with no access read. The gap is raised by `PgListener._supervise` after a reconnect (`adapters/db/listen.py:97-110`, `on_gap()` at the end), and the hub wires it as `lambda: queue.put_nowait(_GAP)` (`hub.py:134`). The review's second claim, that the access signals are lost in the gap, follows from LISTEN/NOTIFY semantics (a notification committed while no session listens is not delivered; DECISIONS W14e item 11 states "notifications in the gap are lost by design"). The existing gap test asserts `resync` only (`tests/app/test_live_hub.py:349-355`).

## Research Questions

1. Does the gap path fail open today, and what exactly would it need to do to fail closed? Answered: yes (`hub.py:226-230`); it must run the per-connection re-check over every connection.
2. Can the existing re-check loop be reused? Answered: yes, `_recheck` (`hub.py:253-268`) already wraps `_recheck_one` (`hub.py:270-280`) per connection and closes with 1013 on an exception; only the connection set differs.
3. What order do re-check and `resync` take, and what happens to a closed connection's `resync`? Answered below.
4. How does a test lose a signal and then raise a gap on the fakes? Answered below.
5. Do the in-wave fixes hold (RT1/RT23, RT8, RT9) and are the cheap SUGGEST items in (RT2, RT24, RT10, RT12, RT13, RT20)? Answered below.
6. Are there other paths by which an access signal is lost or fails (the review's failure analysis asks for it)? Answered below.

## Selected Approach

On a listener gap, run the existing fail-closed re-check over every registered connection, then push `resync` to the connections still open.

**Rationale:** The re-check loop already has the exact semantics the finding asks for: `_recheck_one` closes an erased user with 4401 and drops each failing follow with `unsubscribed` (`hub.py:270-280`), and the loop closes with `CLOSE_UNAVAILABLE` and forgets the topics when a read raises, continuing with the other connections (`hub.py:261-268`). Reusing it keeps one fail-closed rule for every way an access signal can be missed, with no new close code or frame. The gap runs inside the worker under `self._serial` (`hub.py:220-221`), so it cannot interleave with a subscribe. `resync` goes after the re-check so a client that reads over HTTP on `resync` sees the already-dropped follows; `LiveConnection.push` is a no-op once `close` has set a code (`protocol.py:139-141`), so a connection closed by the re-check gets no stray frame and no ordering code is needed.

**Pattern reference:** `hub.py:253-268` (`_recheck`), whose connection collection is the only part to factor out: take an iterable of connections, `_recheck(signal)` builds it from the signal, the gap passes `self.connections()`.

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/app/live/hub.py`: split the per-connection loop of `_recheck` (lines 261-268) into a helper over a connection list; the gap branch of `_handle` (lines 227-230) calls it for `self.connections()` before the `RESYNC` push; update the module docstring bullet at line 17 ("a listener gap sends resync to every connection") to say the gap re-checks every connection first.
- `services/api/tests/app/test_live_hub.py`: new tests beside `test_a_listener_gap_sends_resync` (line 349), plus the unchanged existing gap test, which keeps passing (its connections hold no topics and its users are open).
- `services/api/AGENTS.md`: line 32 (the D6 line) rewritten; the "Closing follows" bullet (line ~127) and the Limits bullet's last sentence ("after a reconnect every socket gets `resync`") state the gap re-check.
- `docs/DECISIONS.md`: W14e item 11 (line 1167 region: "so the hub sends every socket `resync`") changed to match; one round-1 line in the W14e section.
- Tests to write (names are the planner's): (a) a block lost in a gap: subscribe both members to the pact, `world.bus.detach(world.source)`, `world.pacts.block(...)` (the signal never reaches the hub), `world.bus.attach(world.source)`, `world.source.drop()`; assert each client receives `unsubscribed` for the pact topic and then `resync`, `connection.topics == {}`, and `followers(...) == set()`. `FakeLiveBus.attach`/`detach` (`tests/fakes.py:1573-1578`) and `drop()` (`:1620-1623`) are the existing means; no fake change is needed. (b) an erasure lost in a gap: the erased user's socket closes 4401 (as `test_an_erasure_request_closes_the_users_sockets`, line 260) and the partner's socket gets `resync`. (c) a gap whose re-check raises: monkeypatch `world.access_rules.user_open` and `can_follow_pact` to raise (the parametrisation of line 273 reused), assert every connection closes `CLOSE_UNAVAILABLE`, topics are empty, and `dropped["recheck:ConnectionError"]` counts them, with a connection of an unrelated pact closed too (a gap names no one) and no `resync` reaching a closed socket. (d) a negative control: with the gap branch reverted to the resync-only body, tests (a) to (c) fail; record it in the changes log and restore with `git checkout --` semantics for a staged file (the file is staged, so restore from the index or a saved copy and verify by hash, as RT14 asks). The memory note "verify the verification step" applies: check the patch applied before trusting the control.

## Evidence

### Codebase

- `services/api/cotraining/app/live/hub.py:226-230` — `_handle`'s gap branch pushes `RESYNC` to `self.connections()` and returns; no access read, no topic change. This is F-M4 / RT29.
- `services/api/cotraining/app/live/hub.py:216-224` — `_work` runs every item under `self._serial` and counts an uncaught exception in `dropped`; so an exception escaping a gap re-check would leave later connections unchecked, which is why the per-connection try/except of `_recheck` must be the unit reused.
- `services/api/cotraining/app/live/hub.py:253-268` — `_recheck` collects connections by named user and by pact, then for each runs `_recheck_one` in a try/except that counts `recheck:<class>`, forgets the topics and closes `CLOSE_UNAVAILABLE`.
- `services/api/cotraining/app/live/hub.py:270-280` — `_recheck_one`: `user_open` false forgets topics and closes `CLOSE_AUTH`; otherwise each topic is re-read through `_pact_of` and dropped with `unsubscribed` when it fails.
- `services/api/cotraining/app/live/hub.py:134` — the source's gap callback puts `_GAP` on the queue; `hub.py:89-93` defines it.
- `services/api/cotraining/adapters/db/listen.py:97-110` — `_supervise` reopens the session, then calls `on_gap`; notifications committed between the loss and the reopen are gone.
- `services/api/cotraining/app/live/protocol.py:139-146` — `push` drops frames once a close code is set; `close` sets it once and enqueues the close.
- `services/api/cotraining/app/live/hub.py:188-209` and `:197` — `subscribe` asks `user_open` before `_pact_of` and again checks registration (RT24, fixed: the auth-to-register race).
- `services/api/tests/app/test_live_hub.py:349-355` — the round-0 gap test asserts `resync` only; `:273-296` and `:299-319` are the raising-recheck tests (RT1, RT23) the new gap test mirrors; `:322-337` is the RT24 test.
- `services/api/tests/app/live_support.py:57-79` — `LiveWorld` wires `world.bus`, `world.source`, `world.access_rules` and `world.live_hub`; `connect` and `subscribe` (`:163-189`) are the helpers.
- `services/api/tests/fakes.py:1558-1578`, `:1581-1623` — `FakeLiveBus.attach/detach` and `FakeNotificationSource.drop()`: detaching the source loses a signal on the fake bus; `drop()` calls `on_gap` on the source's loop.
- `services/api/AGENTS.md:32` — the D6 line says: lifts the build lock "for the live channel" only, and "an `ExpoPushSender`, an Expo SDK dependency or any HTTP client is" push I/O. After W14c (`wp7-expo-push-sender`, `cotraining.adapters.push.expo.ExpoPushSender`, in the Boundaries list on the same file) this contradicts the Boundaries bullet on `cotraining.adapters.push` and the DECISIONS "W14c decisions" (docs/DECISIONS.md:1121) and "W14b decisions" (:1136) sections. The rewrite states that cotraining-D12 (2026-12-31) lifts the build lock for push (W14c `wp7-expo-push-sender` server-side, W14b `wp7-push-client` mobile-side) and for the live channel alike, keeps the S-2 echo note (it echoes prefixed synthetic text, stores and logs nothing, shares no code with `/v1/live`), and keeps real users waiting for C1 to C4. Whether the task text "D12 lifts the build lock for push (W14c, W14b)" matches the wording of D12 itself was not re-read from `delivery/cotraining/decisions/2026-12-31-2.md` (platform repo, outside this worktree and the `writes` list); see Open Decisions.
- `docs/DECISIONS.md:1155-1175` — W14e section, 16 numbered items; item 11 (listener) is the one that changes; the section header is `## W14e decisions (slice wp4-live-channel, 2026-12-31)`, so the round-1 line is one more numbered item (17) or one trailing line.

### In-wave fixes (confirm they hold)

- RT1/RT23 (fail-closed re-check): `hub.py:261-268`; tests `test_live_hub.py:273-296` (parametrised over `user_open` and `can_follow_pact`, three connections, `dropped["recheck:ConnectionError"] == 3`) and `:299-319`. Run today: `uv run --directory services/api pytest -q tests/app/test_live_hub.py tests/http/test_live_uvicorn.py tests/app/test_events.py` passes in this worktree (`.` x72, no failure; the counted summary line was cut off by `tail`, the dots are all passes).
- RT8 (`ws_max_size` proven): `tests/http/test_live_uvicorn.py:114-120` asserts the library's close reason `frame exceeds limit of 2048 bytes`, and `:122-126` is the control at the 16 MiB library default whose close carries no reason. Passes.
- RT9 (reconnect test): `tests/db/test_live_notify.py:201-216` now kills the listener's backend by pid (`listener._driver.get_server_pid()`, `pg_terminate_backend`), not by query text. It is a DB test (needs the compose Postgres) and was not run in this research; the review ran it (8 passed).
- RT2/RT24 (the SUGGEST items, fixed in the tree): the per-connection loop and the `user_open` check at subscribe, `hub.py:197` and `:261-268`. RT10: `tests/app/test_events.py:285-` (`test_a_rollback_clears_the_pending_notifications`, with its docstring naming the fake's clear). RT20: `docs/spikes/S-2.md:81` already names the 2048 pass-through. RT12/RT13: `tests/http/test_live_idor.py:120-150` (the `_receives_nothing_but_the_victim_does` and `_quiet(attacker)` checks). RT14 (revert byte check) and RT11 are marked fixed in the review's findings log; a planner re-check is one `git diff --cached --stat` of `services/api/cotraining/app/live/access.py` against the review's recorded hash `7636da0d`. Nothing in the carried review leaves an open SUGGEST that is cheap and not yet done; the implementer confirms by reading each and adds only what is missing.

### Other paths by which an access signal is lost or fails (the review's failure analysis)

- A read error during a signal's re-check: covered (RT1/RT23, `hub.py:261-268`).
- A listener gap: this round (F-M4).
- A malformed or oversize payload: `decode` returns `None` and the hub counts `dropped["malformed"]` (`hub.py:231-233`); an access signal that cannot be decoded names no one, so no re-check is possible. The publisher is the app's own `publish` (`signals.split_for_payload` keeps each payload under 8000 bytes, DECISIONS W14e item 3), so this needs a writer other than our code. Recommend no change this round (see Open Decisions).
- A hub with no connections when the signal arrives: nothing to drop; a later socket authenticates and subscribes through the checked path (`hub.py:197-202`).
- The listener failing to start: the socket is refused with 1013 (`hub.py:134-137`), fail-closed.
- An exception from `access_open` during auth: not caught (RT33, a NOTE, filed in the review's Follow-Up Work); out of this round's task.
- Subscribe racing a signal: serialised by `self._serial` (`hub.py:192`, `:220`).

### External

- None. All claims are from the repository at the recorded state (no URLs).

### Conventions Observed

- Fail-closed access rule, one loop: `hub.py:261-268`; docstring `hub.py:11-16`.
- A hub test proves "nothing arrives" by the FIFO ping (`FakeSocket.quiet`, `live_support.py:131-135`), and "closed" by `socket.closed()` then `client.finished()` (`test_live_hub.py:262-266`).
- A negative control is recorded in the changes log and the patched file restored and byte-checked (RT14; memory "verify the verification step").
- The AGENTS.md "Live channel" bullets and DECISIONS W14e item 11 are updated with the code (CLAUDE.md non-negotiable 7); the review names both for item 11 and the Limits line.
- Gate: `node scripts/check.mjs` exits 0 with the slice staged; flake class: tests/db XX000 on `ct_owner`, deadlock or a jest timeout under load, retried up to 12 times with each retry noted (STAGE-INPUT `task`).

## Alternatives Evaluated

### Alternative A: Close every connection with 1013 on a gap

- Summary: the review's alternative: on a gap close every socket `CLOSE_UNAVAILABLE`, so each client reconnects and re-subscribes through the checked path (`subscribe`, `hub.py:188-209`).
- Pros: smallest diff; no database read in the gap path; trivially fail-closed.
- Cons: every client reconnects and re-authenticates on every listener drop, though almost no gap coincides with an access change; the reconnect storm lands on a database that just lost a session; it makes `resync` unreachable (a closed socket gets none), so the pull-path contract of DECISIONS W14e item 12 changes.
- Rejected because: the task states the fix as "re-check every connection's access from the database and drop or close what no longer holds; a failing re-check closes the socket", which the existing loop does with the least disturbance, and `resync` stays meaningful.

### Alternative B: Re-check only connections that hold topics

- Summary: skip connections with no topics on a gap.
- Pros: fewer reads.
- Cons: skips the `user_open` check for an erased user whose socket has no follows, so an erased user's idle socket stays open until its token expires or its next subscribe (RT24 covers that subscribe, not the idle socket). The task's rule is "closed when the user is erased".
- Rejected because: `_recheck_one` already starts with `user_open` (`hub.py:271`) and the cost is one read per connection per gap, bounded by `ws_max_connections_per_user` times the sockets of the replica.

### Alternative C: Fold the gap into `_recheck` by building a synthetic `AccessSignal` over all users and pacts

- Summary: construct an `AccessSignal` naming every connected user and every followed pact and call `_recheck`.
- Pros: no refactor of the loop.
- Cons: `AccessSignal` is a decoded wire type (`signals.py`), and building a fake one to carry "everyone" blurs it; the connection collection in `_recheck` (`hub.py:254-260`) would then do redundant work.
- Rejected because: factoring the per-connection loop is smaller and keeps `AccessSignal` meaning a payload.

## Open Decisions for the User

- Wording of the AGENTS.md D6 line — recommend: state that cotraining-D12 (2026-12-31) lifts the build lock for push (W14c `wp7-expo-push-sender`, W14b `wp7-push-client`) and for the live channel alike, that real users and any real send still wait for C1 to C4, and keep the S-2 echo note unchanged. The implementer should read `delivery/cotraining/decisions/2026-12-31-2.md` in the platform repo for D12's exact scope if reachable; this research did not (outside `writes` and the worktree), so if the decision text differs from the task's summary, the decision text wins and the line says what it says.
- Malformed access payloads — recommend leaving as a counted drop (publisher is app code, payloads are size-bounded); the alternative, a full re-check on any malformed payload, lets any role able to `NOTIFY ct_live` force a database read for every socket on every replica. David may want it as a hardening slice.
- RT16, RT26, RT40 (session end and block drop subscriptions and keep the socket open) and RT17 ("approve" means session verification) still await David's confirmation (review "Outstanding"); this round does not change them.

## Potential Next Research

- Bound the hub queue, take the subscribe access read out from under the serial lock (RT4, RT5, RT30), map an `access_open` exception during auth to 1013 (RT33), state whether a failed `pg_notify` may abort its command (RT31). Reason: all NOTE-level follow-ups in the carried review. Reference: review "Follow-Up Work".
- Root CLAUDE.md and AGENTS.md still carry the D6 wording (RT19). Reason: lags D12; integration or David, outside this slice's `writes` (root files not listed). Reference: review "Outstanding".
- Hosted verify of the listener across scale-out and a revision swap, now more relevant: each reset is a gap that triggers a full re-check. Reference: DECISIONS W14e item 16.
