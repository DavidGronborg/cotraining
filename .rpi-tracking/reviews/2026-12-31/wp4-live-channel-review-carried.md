<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-live-channel | agent: review:wp4-live-channel -->
# Review: wp4-live-channel (WP4, E4-6: the /v1/live WebSocket channel)

**Related plan:** .rpi-tracking/plans/2026-12-31/wp4-live-channel-plan.md
**Changes log:** .rpi-tracking/changes/2026-12-31/wp4-live-channel-changes.md
**Research:** .rpi-tracking/research/2026-12-31/wp4-live-channel-research.md
**Reviewed at commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5 (slice staged, uncommitted, with rework round 2; worktree C:/dev/af-wt/wp4-live-channel, repository cotraining)
**Review date:** 2026-12-31

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 0

Round 2. Every round-1 major and minor is fixed in the tree, and I checked each fix against the code and its test. One new major stands, raised by the zero-context reviewer and confirmed against the code. It is in the same family as round 1's F-M1: a listener gap sends only `resync`, so a block or erasure signal lost during the gap never drops a follow or closes a socket. The fix is small and local to hub.py, so the slice goes back to /rpi-implement for a third round.

## Findings

Reported findings carry confidence of at least 80. Lower-confidence observations (50 to 79) are in their own section below.

### Critical

None.

### Major

- **F-M4 (RT29):** Access fails open after a listener gap. Evidence: services/api/cotraining/app/live/hub.py:227-230, with services/api/cotraining/adapters/db/listen.py:97-110. Confidence: 90/100
  - Why: when the LISTEN session is lost, `PgListener._supervise` reconnects and then calls `on_gap`. Any notification committed while no session listened is gone, and that includes the internal access signals (`user_blocked`, `pact_ended`, `pact_completed`, `user_erasure_requested`). `_handle` answers a gap only by pushing `resync` to every connection, and every subscription stays as it was. So a blocked or departed person keeps following the pact, and a user whose erasure was requested keeps an open socket, receiving `session.state` frames until the next access signal that names them or until the token expires (`access_token_minutes`). This is the case DECISIONS W14e item 7 itself rules out: "keeping the follows until a later signal would let a blocked or erased person receive the pact's frames meanwhile". The task requires the socket to close when "the user is erased, or a block lands", and THREAT-MODEL T5 relies on that. A listener drop is the failure mode the slice designed for (DECISIONS item 11), so the gap path is realistic. The client reads over HTTP after `resync`, and those reads refuse correctly. But the socket's existing follows are never re-checked, and the channel still delivers. Round 1's gap test (test_live_hub.py:349) asserts `resync` only. Frames carry ids and states only, so what leaks is limited. It is still a fail-open on the access rule the slice exists to enforce.
  - Recommended action: in /rpi-implement, have the gap re-check every registered connection with the same fail-closed `_recheck_one` loop `_recheck` uses (it closes erased users with 4401, drops each follow that now fails, and closes with 1013 on a read error), then push `resync` to the connections still open. Alternatively, close every connection with 1013 on a gap, so each one reconnects and re-subscribes through the checked path. Add a hub test: subscribe both members of a pact, block (or request erasure) while the fake source is dropped so the signal is lost, call `drop()`, and assert `unsubscribed` (or a 4401 close) and no later frame. Add a negative control showing the test fails against today's `_handle`. Update DECISIONS W14e item 11 and the AGENTS.md "Live channel" limits line to match.

### Minor

None.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), so fidelity ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always, ran; its lensFiles was an empty list, so the member reviewed nothing in the slice, see RT34); security dropped (no critical path). I covered both myself in the lead checks: the test files of the rework (test_live_hub, test_events, test_live_idor, test_live_uvicorn, test_live_notify) against round 1's findings, and the security reading of this auth channel, where F-M4 sits.
Findings log: written

Round 2 keeps the round-1 rows RT1 to RT28 as they were and changes only their status. I marked a row fixed only after reading the fixed code and its test. RT1 and RT23: hub.py:261-268, tests at test_live_hub.py:274 and 299. RT2: the same loop. RT8: test_live_uvicorn.py:121 and the control at 124. RT9: test_live_notify.py:207. RT10: test_events.py:285. RT11: test_live_notify.py:152-157. RT12 and RT14: a control run, with access.py's hash 7636da0d unchanged from the start. RT13: test_live_idor.py:146, 197 and 212. RT20: S-2.md:81. RT24: hub.py:197. The fidelity member's five NOTEs say the same and add no rows.

The new rows: several members cited lines that do not exist in the file (hub.py has 280 lines; the zero-context reviewer cited 713 and 678, second opinion B 430 and 477). The claims hold at the lines the rows below cite. I recorded the zero-context reviewer's SUGGEST on the serial lock as a NOTE (RT30), because it repeats RT4, which round 1 kept as a NOTE: at a handful of frames per hour per pact it is a latency risk, not a defect. The test lens's NOTE cites the platform's wf-wave.js, outside this repository, so its row carries no citation. I dismissed two claims after fact-checking them, with the reason in each row.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:211 | Access re-check fails open: an exception in the recheck is swallowed by the worker, so blocked or erased users keep their subscriptions and sockets
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:251 | The recheck aborts mid-loop on the first raising connection, and no test covers a failing access read during a block or erasure signal
- RT3 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/live/protocol.py:287 | Dismissed: the read loop awaits each dispatch before the next frame, so a ping after subscribe is an ordering barrier; no subscribed ack is needed
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:187 | subscribe holds the replica-wide serial lock across its DB reads, so one slow access query stalls fan-out and other subscribes on the replica
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:127 | The hub notification queue is unbounded; a stalled worker lets payloads accumulate in memory
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/listen.py:59 | The LISTEN connection is checked out of the API engine pool, taking one of its slots rather than being the extra connection of the 5 plus 1 budget
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/entrypoints.py:46 | uvicorn ws_max_size reads DEFAULTS while the protocol reads the container Settings; the two caps can diverge if settings stop being DEFAULTS
- RT8 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/http/test_live_uvicorn.py:101 | The 1009 assertion cannot tell the library cap from the app own size check, so the test passes without ws_max_size
- RT9 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/db/test_live_notify.py:206 | The reconnect test kills by query text LIKE LISTEN, but the probe runs SELECT 1 every second; under load nothing is killed and the test times out
- RT10 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/app/test_events.py:257 | The rolled-back test raises before publish runs, so nothing tests that the fake rollback clears pending notifications; the plan control was swapped silently
- RT11 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_live_notify.py:152 | The DB rollback test proves absence with a 0.5 s timeout only; commit a marker afterwards and assert it is the next payload
- RT12 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/http/test_live_idor.py:130 | The IDOR negative control replaced only can_follow_pact; the session path through can_see_session was never shown to fail
- RT13 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/http/test_live_idor.py:146 | Plan step 4.1 asks every IDOR caller to receive nothing after a victim command; only the outsider rows check it
- RT14 | NOTE | fixed | - | af-reviewer | test | services/api/tests/http/test_live_idor.py:1 | The IDOR control was reverted by an inverse edit with no byte check; access.py reads correctly now, but the revert itself is unverified
- RT15 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_live_signals.py:62 | The unmapped event list is partly hand-written, so a new event type is not checked; the table is closed, so the risk is low
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/live/hub.py:229 | Session end drops that session subscription and keeps the socket open; a plausible, documented reading of the task for David to confirm
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/live/signals.py:50 | The approve trigger maps to session verified, submitted and disputed; confirm that approve means session verification
- RT18 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/live/hub.py:60 | The 404 shape is an in-socket not_found error frame, not a handshake 404, as the research assumed and documented
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-live-channel-changes.md:167 | Root CLAUDE.md and AGENTS.md still say realtime is locked under D6, lagging cotraining-D12; an integration or David follow-up
- RT20 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:81 | The S-2 runbook still says entrypoints leaves ws_max_size at the 16 MiB default; the slice now passes 2048, so the sentence is stale
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/live/signals.py:55 | A verify that flips an original session to rescued frames only the rescue row; the original change reaches pact followers by the HTTP read
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/entrypoints.py:46 | ws_max_size comes from DEFAULTS, not runtime settings; the protocol own 1009 check would diverge if settings become environment-driven
- RT23 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/hub.py:251 | A DB error in one recheck aborts the rest of a block or erasure signal, and the worker only counts it, so later sockets keep stale follows
- RT24 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/protocol.py:188 | Race: auth checks access_open before register; an erasure signal in between finds no socket, and subscribe does not re-check user_open
- RT25 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/signals.py:128 | Dismissed: a session starts only in a locked week (checkin commands line 292), so no session frame exists for an unlocked partner session
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/hub.py:236 | Session end and block drop subscriptions and keep the socket open (DECISIONS W14e item 7); confirm the reading is intended
- RT27 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/protocol.py:274 | necessity: dismissed; moment.ack is a client frame in ARCHITECTURE 4 and the gated plan, and accepting it keeps a later client from a 1008 close
- RT28 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/signals.py:162 | necessity: dismissed; a plain size guard would raise inside the command and roll back the block itself, which the split avoids
- RT29 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:227 | Access fails open after a listener gap: the gap only pushes resync, so a block or erasure signal lost in the gap never drops follows or closes sockets
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/hub.py:192 | Same as RT4: subscribe holds the serial lock across its access reads, so one slow read delays fan-out and re-checks on the replica
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/events.py:167 | publish runs inside the command transaction, so a pg_notify error such as a full notify queue rolls back the domain command; worth a stated decision
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/entrypoints.py:46 | Same as RT7: ws_max_size reads DEFAULTS while the protocol reads the container Settings, so the two caps could diverge
- RT33 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/live/protocol.py:172 | An exception from access_open during auth is not caught, so the socket ends with a framework close rather than the documented 1013
- RT34 | NOTE | confirmed | - | af-reviewer | test | - | The pinned test lens globs in the platform wf-wave.js match no Python test file, so in an external repo the lens reviews nothing; a platform follow-up
- RT35 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/live/signals.py:127 | Dismissed as RT25: session events exist only in a locked week (checkin commands line 292), so no frame names an unlocked partner session
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/entrypoints.py:46 | Same as RT7 and RT22: the library cap reads DEFAULTS while the hub reads the container Settings
- RT37 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/listen.py:59 | Same as RT6: the LISTEN connection takes a slot of the API engine pool rather than being the extra listener of the budget
- RT38 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/protocol.py:293 | necessity: dismissed as RT27; moment.ack is a client frame in ARCHITECTURE 4 and the gated plan, and accepting it keeps a later client from a 1008 close
- RT39 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/hub.py:192 | Same as RT4: subscribe shares the fan-out lock across its database reads, acceptable at this scale
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/live/hub.py:246 | Same as RT16 and RT26: a terminal session.state drops the session follow and keeps the socket open, a documented reading

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. These are recorded, not filed as findings. Anything below 50 is omitted.

- The ping-after-subscribe ordering barrier (see RT3) is real but not documented for the client. Evidence: services/api/AGENTS.md:123. Confidence: 60/100. A mobile slice could otherwise order its REST read wrongly. One sentence in the Live channel section would settle it.
- A session.state frame on the pact topic goes to every follower of the pact. That is the intended topic model, and frames carry ids and states only. Evidence: signals.py:128. Confidence: 50/100
- A failing pg_notify aborts the command it rides on (RT31). Evidence: events.py:167, signals.py:182-186. Confidence: 60/100. Payloads are small and split under 8000 bytes, so only a stalled listener filling the Postgres notify queue triggers it. A stated decision (abort, or catch and count) would settle it.

## Documented Deviations (not findings)

- `_HandlerView.notify` refuses with EventCountError instead of being absent. Rationale: mypy strict needs the protocol method. This mirrors append, commit and rollback.
- `verify_with_expiry` is not declared on a port. An `Authenticate` callable keeps the app layer free of adapters. Rationale: no access-token port exists.
- `rescue_claimed` maps to `due`, and `session_became_due` publishes nothing. Rationale: the new rescue row is due at once, and becoming due is outside the task's start, end and approve list.
- `split_for_payload` was added. Rationale: a pg_notify over 8000 bytes would roll back the block command.
- `entrypoints.py` reads `DEFAULTS.ws_max_frame_bytes`. The world attribute is `live_hub`. `subscribe` and the worker share one lock. `unsubscribe` always answers. A malformed id answers not_found.
- Cancellation handling: the shutdown awaits with `asyncio.wait`, and `serve` shields its unregister. Rationale: found and fixed by check run 1.
- Rework round 2 (changes log "Rework 2"): in the IDOR rows after a block, a leave or an unlocked week, the victim frame is put on the bus directly, because no session can start there. The module docstring says so.

## Outstanding (not findings)

- The channel on the hosted dev environment with synthetic testers is pending human verification: the ingress idle timeout, the listener across scale-out and a revision swap, the B1ms `max_connections`, and ws-survives-2h. Nothing was deployed.
- The full W14e DECISIONS section is left to David's read. I read items 7, 10 and 11 against hub.py, test_live_uvicorn.py and listen.py; item 11 changes with F-M4.
- Two readings need David's confirmation: session end and block drop subscriptions rather than closing the socket (RT16, RT26, RT40), and "approve" means session verification (RT17).
- The root CLAUDE.md and AGENTS.md D6 wording lags cotraining-D12 (RT19). This is for the integration or for David.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest -q` over test_live_signals, test_live_hub, test_events, test_live, test_live_idor, test_live_uvicorn, test_websocket_routes, test_jwt_tokens, test_entrypoints and test_settings: pass (317, no failure).
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest -q tests/db/test_live_notify.py`: pass (8).
- `node scripts/check.mjs`: not re-run (about 12 to 29 minutes, with the parallel wave on the same Postgres cluster). The changes log records rework run 3 as passing: `check: all 18 steps ok (--fast)`, 2735 passed, after two retries on the task's tests/db ct_owner flake class (test_migration and test_migration_admin, outside this slice's files).

## Follow-Up Work

### Deferred from scope (planned)

- Snap and moment frames. Source: plan Out of Scope (wp4-media-pipeline and the moment job add rows).
- A global per-user connection count across replicas, and `GET /v1/home`. Source: research Potential Next Research.

### Discovered during review (new)

- Bound the hub queue, or measure it (RT5). Reason: an unbounded queue behind a stalled worker. Severity: NOTE
- Take the subscribe access read out from under the serial lock, or bound it with a timeout (RT4, RT30, RT39). Reason: one slow query stalls the replica's fan-out. Severity: NOTE
- State whether a failed pg_notify may abort its command (RT31). Severity: NOTE
- Map an exception from access_open during auth to 1013 (RT33). Severity: NOTE
- Widen the platform's test lens globs to Python tests (RT34), in a platform slice. Severity: NOTE

## Re-review 2

Round 1's three majors and seven minors are all fixed. Plan coverage: every step is marked `[x]` in the changes log, and the rework table maps each finding to its files. Research fidelity: the rework stays inside the selected approach. Conventions: ruff, format and mypy pass per the changes log. Validation: the live tests pass on my re-run, and check.mjs passed in the rework's third run. Scope: no path under apps/, infra/, scripts/spikes/, alembic or the lock changed (fidelity member, and the round-1 bounds check). One new major, F-M4 (RT29), stands.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

Round 1's causes: F-M1, an access re-check that failed open when its database read raised; F-M2, a 1009 test that could not tell the library's cap from the app's; F-M3, a reconnect test that found its target by query text. Round 2's cause: F-M4, an access re-check that never runs when the listener drops, so a lost block or erasure signal leaves the follows in place. F-M4 is not the same defect as F-M1, but it is the same class: the "closing follows" rule (T5) fails open on a path where the access signal does not reach the hub in usable form. The two test findings did not recur. A third round should check every path by which an access signal can be lost or fail (a read error, a listener gap, a malformed or split payload) against the fail-closed rule, not only the path a reviewer named.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-live-channel` (it reads this review log as its work list).
