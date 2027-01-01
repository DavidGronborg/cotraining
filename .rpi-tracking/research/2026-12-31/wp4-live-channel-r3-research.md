<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-live-channel-r3 | agent: research:wp4-live-channel-r3 -->
# Research: wp4-live-channel-r3 (integration round 3 of the live channel, no-code re-review)

**Commit:** ac2c9df531e35a07ecc7fb55dcb70baf454ef7c5 (slice staged on top, nothing committed)
**Branch:** run/wp4-live-channel-r3
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-live-channel-r3)
**Date:** 2026-12-31

Round 2 of wp4-live-channel (W14e, E4-6, cotraining-D12) reviewed Complete (0 Critical, 0 Major, 2 Minor). Its rebase onto main ac2c9df (wp4-moment-job landed, b70cd39) conflicted, and the seal refused the hand resolution. Round 3 stages round 2's commit whole and has it reviewed again. This research checks the four conflict resolutions and the live-channel/moment-job collision question. It writes no code. The worktree has a CLAUDE.md; the verification command is `node scripts/check.mjs`, taken from the task.

## Scope and Success Criteria

- Scope: the four named resolutions (docs/DECISIONS.md, services/api/AGENTS.md, app/ports.py, tests/test_settings.py); collision of `/v1/live` with the moment job (pg_notify channel, outbox, tick); round 2's two Minors; the one-line round 3 record. Out: apps/, infra/, scripts/spikes/, any new dependency or migration.
- Assumptions: `--full` (docker compose postgres for tests/db) is not run here, because the task allows "if the script allows" and it starts a local container stack; `--fast` is the script's default. tests/db are covered by the earlier W15 rounds and by the lead's own run.
- Success criteria:
  - the planner (here: the implement/review stage) can start without re-investigating the resolutions;
  - the collision answer is supported by cited code.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-live-channel-r3 --term /v1/live --term live_hub --term wp4-live-channel --repo <worktree>` exited 1 with 70 hits: 0 commits, 0 branches, 15 head-file and 49 worktree-file hits. Every hit is a `.rpi-tracking` file of another slice (wp4-moment-job, wp4-mobile-start-live, wp7-expo-push-sender, wp1-signin-live) that names "wp4-live-channel" as a related slice; none is the live-channel code. The code is not on main: `git ls-tree -r main --name-only | grep -c app/live/` gives 0, and `git log main -S"LIVE_CHANNEL"` is empty. The same-slice worktrees (w15-wp4-live-channel-r3-union, the r2 worktree) are this slice's own rounds. Related, not the same change.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the task rests on four resolutions, each seen in the staged tree: (1) docs/DECISIONS.md has both `## W15b decisions (slice wp4-moment-job` (line 1196, with its rework and integration rounds at 1215 and 1221) and `## W14e decisions (slice wp4-live-channel` (line 1225); (2) services/api/AGENTS.md:5 carries the moment job's intro wording ("The moment job (W15b, `wp4-moment-job`) runs one pass per execution ...") followed by the "Since W14e (`wp4-live-channel`, E4-6, cotraining-D12) it serves the live channel `/v1/live`" sentence; (3) services/api/cotraining/app/ports.py:11 `from dataclasses import dataclass, field` and :15 `from typing import TYPE_CHECKING, Protocol, Self`; the Callable, Mapping and Sequence imports sit on the lines between, which I did not individually cite and `ruff` passes ("All checks passed!", check log line 250); (4) services/api/tests/test_settings.py counts the moment keys (lines 56-66) and live keys (line 139 on), and the suite passes. `git diff --cached --check` printed nothing (no whitespace damage).

## Research Questions

- Q1. Do the four resolutions hold, and does the tree check clean?
- Q2. Do the live channel and the moment job collide on a pg_notify channel, the outbox or the tick?
- Q3. Which of round 2's two Minors are cheap to fix?

## Selected Approach

No-code re-review round: keep round 2's staged tree as is, fix the two Minors only as DECISIONS/test-helper edits if the implement stage finds them cheap, and add the one-line round 3 record to the W14e DECISIONS section.

**Rationale:** the check is green on the staged tree (Q1), the two features share no resource (Q2), and both Minors are small (Q3). A code change would invalidate more than it fixes: round 2's reviewed lines must arrive byte for byte for the seal to hold.

**Pattern reference:** docs/DECISIONS.md:1215 and :1221 ("Rework round 1", "Integration round 2" sub-sections of W15b) show the one-line round record form.

**Implementation impact (preview, not a plan):**

- docs/DECISIONS.md: one line, "Integration round 3 (W15k, wp4-live-channel-r3)", in the W14e section after item 18 (line 1225 section). Optional: fix item 17 per F-m1 (below).
- scripts/secret-scan.test.mjs `quoted` helper (F-m2): optional, a necessity cleanup.

## Evidence

### Codebase

- services/api/cotraining/app/live/signals.py:35 - `LIVE_CHANNEL = "ct_live"`, the one pg_notify channel; `grep -rn "LIVE_CHANNEL *="` finds no other definition. The moment job defines no channel: grep for `pg_notify|.notify(|NotificationSource|publish(` in services/api/cotraining lists only listen.py, uow.py, events.py, live/hub.py, live/signals.py and ports.py; nothing under app/moment.
- services/api/cotraining/app/live/signals.py:59-60 and :66 - `MAPPED_TYPES` is the closed table of event types that notify: session status events, pact endings, `user_blocked`, `user_erasure_requested`. Moment events are not in it, so a moment fire publishes nothing on `ct_live`.
- services/api/cotraining/app/moment/service.py:305 and :334 - the moment job writes through `run_command` (events.py), the same path as the live publish; so a moment command's own event would be published only if its type were mapped, and none is. events.py:141-143 refuses a handler's `notify`, so the moment handlers cannot notify either.
- services/api/cotraining/app/moment/service.py:57 and :231-237 - the moment job uses the outbox (`enqueue_push`, `OutboxDrainer`) for `snap_now`; the live channel never touches the outbox (no `outbox` in app/live or listen.py). Different tables, different callers.
- services/api/cotraining/app/moment/wake.py:1-15 - the moment job hangs off the tick as a rate-limited doorbell; the live listener (adapters/db/listen.py:34-65) is one LISTEN connection per API replica started by the hub, and the tick has no hub. The tick does not run the live code; the live code does not run in the tick.
- services/api/cotraining/entrypoints.py:17-21 - roles `api`, `tick`, `moment`, `media`; the live channel is served by `api` only.
- Check run today, tree staged: `node scripts/check.mjs` (default `--fast`) exited 0: "check: all 18 steps ok (--fast)", ruff "All checks passed!", "2955 passed in 541.79s", web build ok, 130 jest suites passed. No retry was needed. Log: C:/Users/astma/AppData/Local/Temp/claude/check-r3.log.
- docs/DECISIONS.md:1225 onward - W14e section with items to 18; item 18 is round 2. Round 3 goes after it.

### External

None.

### Conventions Observed

- One-line round records under the slice's DECISIONS section - docs/DECISIONS.md:1215, :1221.
- Moment and live both go through `run_command` and one `UnitOfWork` port - events.py, moment/service.py:305.

## Alternatives Evaluated

### Alternative A: redo the rebase by hand, resolving again

- Summary: re-resolve the four conflicts line by line.
- Pros: none over the staged tree.
- Cons: that is what the seal refused; it needs another review anyway.
- Rejected because: the task says round 2's rebased commit applies cleanly and is staged whole.

### Alternative B: run `--full` including tests/db now

- Summary: start the compose postgres and run tests/db.
- Pros: exercises `tests/db/test_live_notify.py` against a real database.
- Cons: starts a local container stack; the task allows it only "if the script allows" and wants retries for known flake modes.
- Rejected because: nothing in the resolutions touches SQL or migrations; I record it as not run and leave it to the review lead.

## Open Decisions for the User

- None blocking. Recommendation: fix F-m1 (below) and add the round 3 line; leave F-m2 unless cheap.

Round 2's Minors, as carried at .rpi-tracking/reviews/2026-12-31/wp4-live-channel-r2-review-carried.md:

- F-m1 (docs/DECISIONS.md:1216, item 17): credits round 1 with round 2's work and names `secret-scan.test.mjs` for tests that live in services/api/tests/app/test_live_hub.py. Cheap: reword two clauses in one line. Do it.
- F-m2 (scripts/secret-scan.test.mjs:193): the `quoted` helper's `startsWith('"')` branch is dead. Cheap but touches a file outside the conflict set; a reword of the comment is the smallest fix. Optional; scripts/spikes is untouched either way.

## Potential Next Research

- The hosted VERIFY items (ingress idle timeout against `ws_idle_seconds`, B1ms `max_connections` with the extra listener) - Reason: need the hosted environment. Reference: docs/DECISIONS.md W14e item 16.
- A live-channel signal for moment fire (`snap_now`) - Reason: today no frame announces a moment; adding one means widening the closed `MAPPED_TYPES`. Reference: signals.py:66.
- `--full` run with tests/db on this tree - Reason: not run in this stage. Reference: scripts/check.mjs:150.
