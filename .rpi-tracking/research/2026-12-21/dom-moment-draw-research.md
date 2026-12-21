<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: research:dom-moment-draw -->
# Research: dom-moment-draw (the pure AC-4.6 moment draw)

**Commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4
**Branch:** run/dom-moment-draw
**Repo:** cotraining (worktree C:/dev/af-wt/dom-moment-draw of C:/dev/cotraining)
**Date:** 2026-12-21

CoTraining BUILD wave W2, slice `dom-moment-draw` (decision cotraining-D6). The slice adds the pure function that, at session Start, draws how many snap moments a session gets and the instant (`fire_at`) of each, per SPEC AC-4.6, and settles the W0 exemplar `snap_window.py` (W0 decision 10). This research fixes the algorithm, the module shape, how the literal scan and the purity guard constrain the code, and what happens to `snap_window.py`. No code is written here. The repository has a CLAUDE.md and AGENTS.md files, so verification is `node scripts/check.mjs` (CLAUDE.md "Commands"). I ran `uv sync --project services/api`, then `pytest` (133 passed) and `python -m tools.scan` (clean) in the fresh worktree as the baseline.

## Scope and Success Criteria

- Scope in: one new module under `services/api/cotraining/domain/`; its tests under `services/api/tests/domain/`; the fate of `snap_window.py` and `tests/domain/test_snap_window.py`; a `W2 decisions (slice dom-moment-draw, 2026-12-21)` section in `docs/DECISIONS.md`; AGENTS.md text that names `snap_window` (see Evidence).
- Scope out: `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs`, anything outside `services/api`; the Start route, `fire_at` column, `Scheduler` port, queue and job (`wp4-session-start-draw`, depends on this slice per WAVE-PLAN:108); the end-of-session missed counting of AC-4.12 (wiring, later); the AC-4.6 response-exposure test (route enumeration, belongs to the Start route).
- Assumptions (nobody can be asked):
  1. "Pure half" of AC-4.6 (WAVE-PLAN:54) means the draw, the count rule and the refusal rule, not the route tests.
  2. Refusal is a domain exception; the Start route (later) maps it to an HTTP error.
  3. The random source is the existing `RandomSource` protocol with `randbelow(n)` (`cotraining/app/ports.py:19-26`), used structurally; the domain does not import `cotraining.app`.
  4. `planned_minutes` is a whole number of minutes (SPEC 6A `planned_minutes`); `fire_at` has one-second granularity (TECH-SPEC ADR-01: "second-level precision").
  5. The moment must lie inside `[started_at + margin, started_at + planned_minutes - margin]`, both ends inclusive; AC-4.6 says "at least" for both margins and for the gap, so equality is allowed.
- Success criteria for this research:
  - The planner can write the failing tests and the module without re-investigating the scan, the ports or the settings.
  - The draw algorithm is selected with its feasibility and uniformity argument.
  - The `snap_window.py` decision is made with a reason.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dom-moment-draw --term dom-moment-draw --term draw_moments --term moment_draw --repo C:/dev/af-wt/dom-moment-draw` exited 1 with 15 hits. All are the slice's name in the W0 plan and research (`.rpi-tracking/plans/2026-12-20/wp0-skeleton-plan.md`, `.../research/2026-12-20/wp0-skeleton-research.md`, at HEAD, in `C:/dev/cotraining` and in five sibling worktrees) and the commit 739d8fd `wp0-skeleton`: related (W0 named this slice as a later one), none is the same change. A `git grep draw -- services/api` finds no draw code (only `app/ports.py:3,26` prose and `jobs/moment.py:1`). The sibling worktrees are other W2 slices at the same HEAD 50b18a6.
- Task kind: new - STAGE-INPUT `taskKind`; nothing draws moments yet.
- Premise: N/A - new work. The one side premise, that `snap_window.py` is the W0 exemplar to absorb or delete, is confirmed: `docs/DECISIONS.md:30` (W0 decision 10) and `cotraining/domain/snap_window.py:3`.

## Research Questions

- Q1. What exactly does AC-4.6 require, and which settings feed it? Answer: Evidence "Spec".
- Q2. What do the purity guard, the literal scan and the test fakes allow? Answer: Evidence "Constraints".
- Q3. Which algorithm draws the count and the moments so that margins, gap and count hold for every input, and when is a session refused? Answer: Selected Approach.
- Q4. Absorb or delete `snap_window.py`? Answer: Selected Approach, "snap_window".
- Q5. What else mentions `snap_window` and must change with it? Answer: Evidence "snap_window references".

## Selected Approach

**Draw the count, clamp it to what fits, then draw the moments as a uniform "sorted points on a shrunken line, shifted by i times the gap" selection, in integer seconds, in a new module `services/api/cotraining/domain/moment_draw.py`. Absorb `snap_window.py` into the new module's sibling concern by keeping its two functions, moved unchanged into a module named for the snap-moment lifecycle (see below), and delete `snap_window.py`.**

Algorithm (all arithmetic on `timedelta` and on integer seconds obtained as `delta // timedelta(seconds=1)`, so no literal such as 60 or 2 appears):

1. Validate: `started_at` timezone-aware (same `_require_aware` rule as `snap_window.py:14-16`); `planned_minutes` positive; `snaps_per_session_min >= 1` and `<= snaps_per_session_max`; margin and gap not negative. A violation raises `ValueError` (a caller bug, not a refusal).
2. `span = planned - margin - margin` in seconds (written as two subtractions, because the literal `2` equals `snaps_per_session_min` and the scan would flag `2 * margin`). `gap` in seconds. If `span < 0`, nothing fits: refuse.
3. `fit = span // gap + 1` is the most moments that fit with inclusive ends (k moments need `(k-1)*gap <= span`). A zero gap is a settings error and raises `ValueError`; a gap of 0 would make `fit` unbounded. If `fit < snaps_per_session_min`: refuse with a domain exception (`SessionTooShort`) carrying only counts, never an instant.
4. Count: `wanted = min + randbelow(max - min + 1)` (uniform over the configured range), then `count = min(wanted, fit)`. This is the literal reading of "a count from min to max ... a session too short to fit its count draws fewer".
5. Moments: with `slack = span - (count - 1) * gap`, draw `count` integers `u_i = randbelow(slack + 1)`, sort them, and set `offset_i = u_i + i * gap` for `i = 0..count-1`. This maps every ordered choice of k values in `[0, slack]` one-to-one onto every valid k-subset of `[0, span]` with spacing at least `gap`, so the draw is uniform over all valid placements for that count (the standard shift bijection). Gap and both margins hold by construction: `offset_{i+1} - offset_i = (u_{i+1} - u_i) + gap >= gap`, the first offset is at least 0 and the last is at most `slack + (count-1)*gap = span`.
6. `fire_at_i = started_at + margin + offset_i`. Return a tuple of `datetime` (sorted, `seq = index + 1` by the caller) in a small frozen dataclass or a bare tuple; return the tuple's length as the drawn count (AC-4.12 `missed_count` is "moments drawn minus snaps captured", SPEC:166).

**Rationale:** The shift construction proves the three AC-4.6 invariants without rejection sampling, so the draw always terminates after exactly `count` `randbelow` calls plus one for the count; a rejection loop would make the number of random calls data-dependent and the 10 000-draw test slow in the hard cases. Integer seconds satisfy ADR-01's second-level precision (TECH-SPEC:66-67) and keep the draw reproducible under a seeded source. Drawing then clamping matches the spec sentence rather than inventing a different distribution (see Open Decisions).

**Pattern reference:** `cotraining/domain/snap_window.py:1-31` (pure functions, `Settings` as the last argument, `_require_aware`, ValueError for naive datetimes) and its test `tests/domain/test_snap_window.py:1-52` (module docstring "written before the domain code", synthetic instants, `SETTINGS = Settings()`, `tests.fakes`).

**snap_window:** absorb. Reasons: (a) `window_end` / `in_window` implement the capture window of AC-4.7, which WP4 and `dom-state-machines` (`snap_moments.window_ends_at`, SPEC:300) will need; deleting a tested, scan-clean rule only to re-write it later has no gain; (b) nothing outside its own test imports it (the grep below), so moving it is safe. Move both functions byte for byte, with their seven tests, into the new module's family: the planner chooses between (i) one module `moment_draw.py` holding the draw and the window helpers, or (ii) `snap_moments.py` for the window helpers beside `moment_draw.py` for the draw. Research recommends (i): one module for "snap moment timing", one test file, fewer files, and the import path `cotraining.domain.snap_window` disappears. Delete `snap_window.py` and `tests/domain/test_snap_window.py` after the tests move. `domain/__init__.py` re-exports nothing (it is a docstring only, `domain/__init__.py:1-7`), so it needs no change and the file-ownership allowance to edit it is unused. State "absorbed into moment_draw.py" in the W2 decisions.

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/domain/moment_draw.py` (new): `draw_moments(...)`, `SessionTooShort`, plus the moved `window_end`, `in_window`, `_require_aware`.
- `services/api/tests/domain/test_moment_draw.py` (new): written first and run red; the moved window tests join it.
- `services/api/cotraining/domain/snap_window.py` and `services/api/tests/domain/test_snap_window.py`: deleted.
- `services/api/AGENTS.md:7`-ish text: the Overview says "has one exemplar domain function" (services/api/AGENTS.md "Overview"); update it to name the draw. This is inside `services/api`, so it is in scope as docs that ship with the code.
- `docs/DECISIONS.md`: add `## W2 decisions (slice dom-moment-draw, 2026-12-21)`; W0 decision 10 stays as history, the new section says which way it went. `docs/DECISIONS.md` is outside `services/api`; the task asks for the edit explicitly, so it is the one allowed exception (STAGE-INPUT task text).
- No change to `settings.py`, `scan_allowlist.py` (no stale `snap_window` entry exists: `tools/scan_allowlist.py` lists only `cotraining/http/openapi.py`), `pyproject.toml`, `uv.lock`, `check.mjs`.
- Tests (planner to specify): seeded `SeededRandom` (`tests/fakes.py:20-27`), 10 000 draws over a spread of `(planned_minutes)` values, assert per draw: count in `[min, min(max, fit)]`, every `fire_at` at least margin after `started_at` and at least margin before `started_at + planned`, consecutive differences at least gap, strictly sorted, tz-aware; plus: all counts in `[min, max]` appear over the draws for a long session; a session exactly at the refusal boundary (span = (min-1)*gap) draws exactly `min` moments pinned at the ends; one second below it is refused; a session that fits only `min` of a wider max draws fewer than max; `planned_minutes` of 0, negative, a naive `started_at`, `min > max`, zero gap raise `ValueError`; the default 15-minute minimum session (`session_min_minutes`, `settings.py:76`) fits exactly 2 moments with default settings (span 5, gap 5, fit 2), and a 14-minute session is refused: that is a useful characterisation of how the defaults interact. Determinism: the same seed gives the same draw. Negative control: change the gap rule (for example `i * gap` to `i * (gap - 1)` seconds' worth, or drop the shift) and show the gap assertion fails, then restore with `git checkout --`.

## Evidence

### Spec

- `delivery/cotraining/SPEC.md:160` (AC-4.6) — at Start the server draws with the injected random source: count from `snaps_per_session_min` to `snaps_per_session_max`; each moment at least `snap_edge_margin_minutes` after `started_at` and at least that before `started_at + planned_minutes`; at least `snap_min_gap_minutes` apart; a seeded 10 000-draw test asserts count, margins and gap; a too-short session draws fewer; one that cannot fit `snaps_per_session_min` is refused at Start; no route, field or log line exposes a moment's time before it triggers.
- `SPEC.md:166` (AC-4.12) — untriggered moments at end are counted missed (`not_reached`); `missed_count` = moments drawn minus snaps captured. Consequence for this slice: the draw returns exactly the moments it drew, so the drawn count is `len(result)`; nothing here counts misses.
- `SPEC.md:300` — `snap_moments` has `seq` and `fire_at` ("the drawn instant; server-only until triggered, ADR-01"); `planned_sessions` gains `started_at`, `planned_minutes` (`SPEC.md:297-ish` table).
- `SPEC.md` 6A settings, mirrored in code: `snaps_per_session_min` 2, `snaps_per_session_max` 3, `snap_edge_margin_minutes` 5, `snap_min_gap_minutes` 5 (`cotraining/settings.py:68-72`), `session_min_minutes` 15 (`settings.py:76`).
- `design/TECH-SPEC.md:66` (ADR-01) — "At Start the API draws the moments (pure function, CSPRNG) and stores `fire_at` ... `fire_at` replaces SPEC 6A's `drawn_offset_s` (same secret, stored as an instant)." So the draw's output is instants, not offsets. Line 68: AC-4.6 and AC-4.7 tests confirm it.
- `build/WAVE-PLAN.md:54` — W2 row: "Moment draw with a seeded source over 10 000 draws; pure, no WP4 I/O", WP4 AC-4.6 (pure half), parallel-safe; `:108` — `wp4-session-start-draw` depends on this slice (wiring, `fire_at` column, `Scheduler` port).

### Constraints

- `cotraining/app/ports.py:19-26` — `RandomSource.randbelow(n)` is "a uniformly drawn integer in `[0, n)`"; the production graph wires a CSPRNG and must never wire a seeded source (`ports.py:3-6`, T7). The domain receives a source as an argument and must not import `cotraining.app` (AGENTS.md "Boundaries": the domain "receives `now` and draws as plain arguments"; `services/api/AGENTS.md` module boundaries). To type the parameter without importing the app layer, declare a local structural `Protocol` with `randbelow` in the domain module, or import under `TYPE_CHECKING`; the planner picks one. `tests/fakes.py:20-27` `SeededRandom` already satisfies it.
- `tools/scan.py:30-31,38-53` — the guard bans `random`, `secrets`, `time`, `numpy.random`, `datetime.datetime.now` and similar under `cotraining/domain`. `randbelow` on an injected object is not a banned name. A shuffle or `random.sample` would be banned; the shift construction needs only `randbelow` and `sorted`.
- `tools/scan.py:187-211` and `settings.py:119-121` — the literal scan flags any int or float literal under `cotraining/` equal to any number in the default settings (flattened, including nested ranges and tuples), except `0`, `1`, `-1` (`tools/scan_allowlist.py:14-18`). The flagged set therefore includes 2, 3, 5, 15, 24, 25, 50, 60, 90, 120, 1500 and others (`settings.py:62-97`). Consequence for the module: no `2 * margin`, no `* 60`; use `timedelta(minutes=...)`, `timedelta(seconds=1)`, `margin + margin`, and let the settings carry every rule number. Tests are outside `cotraining/`, so the scan does not apply to them (scan root is `api_root / "cotraining"`, `scan.py:233-238`), but the 10 000 is a test parameter, not a rule.
- `tools/scan_allowlist.py:21-23` — a stale `ALLOWED_SITES` entry fails `tests/test_scan.py`; none refers to `snap_window`, so nothing to remove.
- `pyproject.toml` — ruff rules E,F,W,I,B,UP,S, line length 100; mypy strict over `cotraining`, `tools`, `tests`; no runtime dependency beyond fastapi and uvicorn, and none is needed (stdlib `datetime` only; `datetime` import is allowed, only its clock reads are banned).
- `services/api/AGENTS.md` "Conventions" — test first for domain logic; the red run is recorded in the changes log (root AGENTS.md "Conventions").
- Baseline today: `pytest` 133 passed, `python -m tools.scan` clean (run 2026-12-21 in this worktree).

### snap_window references

- Only `cotraining/domain/snap_window.py` and `tests/domain/test_snap_window.py:9` import it. `settings.py:71` and `tests/test_settings.py:34,85` mention `snap_window_seconds`, the setting, not the module, and stay. `docs/DECISIONS.md:30` names it (W0 decision 10). `services/api/AGENTS.md` Overview says "has one exemplar domain function". The five sibling W2 worktrees hold unchanged copies of the file (checked with grep in each), and none edits it: their ownership lists do not name it, so deleting it here causes no merge conflict beyond git seeing an unmodified file deleted.
- `cotraining/jobs/moment.py:1` — the moment job shell mentions ADR-01; it does not call the draw (D6: no WP4 I/O).

### Conventions Observed

- Pure functions take `Settings` last and validate timezone awareness with a `ValueError` — `cotraining/domain/snap_window.py:14-16,19-28`.
- Domain tests use a module-level `SETTINGS = Settings()` and synthetic instants — `tests/domain/test_snap_window.py:13-17`; a changed setting is passed as `Settings(snap_window_seconds=30)` (`:24-25`), which the new tests mirror for margin, gap and min/max.
- Decisions are listed under `## <Wave> decisions (slice <slug>, <date>)` with numbered items "Taken unattended on the plan's recommendation; David may override any of them." — `docs/DECISIONS.md:22-24,50-52,84-86`.
- Every `docs/DECISIONS.md` W-section states nothing was deployed when relevant; for this slice: no I/O, no cloud, no remote (D6).

### External

- None. Pure stdlib arithmetic; no URL claims are made.

## Alternatives Evaluated

### Alternative A: Rejection sampling

- Summary: draw `count` uniform instants in the span, sort, and redraw until all gaps are at least `gap`.
- Pros: obviously uniform over valid sets; no bijection to explain.
- Cons: the number of `randbelow` calls is unbounded and grows sharply when `(count-1)*gap` approaches `span` (at the refusal boundary the only valid set is a single point, so acceptance probability is near zero); a seeded test at boundary sessions could loop for long or need an arbitrary retry cap, which is a new literal.
- Rejected because: the shift construction gives the same distribution in a fixed number of calls and proves the invariants by arithmetic (Selected Approach, step 5).

### Alternative B: Sequential draw with a growing lower bound

- Summary: draw the first moment, then the next at least `gap` later, and so on, reserving room for the remaining moments.
- Pros: easy to read; no sort.
- Cons: not uniform over placements (early moments cluster toward the start unless the reserved room is weighted); the bias would be a silent property of "random" moments that a player could learn.
- Rejected because: AC-4.6's point is unpredictability to the client (`SPEC.md:160`); a non-uniform draw weakens it for no gain, and the shift construction is equally short.

### Alternative C: Uniform count over `[min, fit_max]` instead of draw-then-clamp

- Summary: when the session cannot fit `max`, draw the count uniformly from the counts that fit.
- Pros: every feasible count is equally likely in every session.
- Cons: for a session that fits 2 but not 3, both readings give 2; the readings differ only when `max - min >= 2` or fit sits strictly between, which the defaults (2 to 3) never produce, so the choice is invisible today. With draw-then-clamp, a short session yields `min` more often than the long-session distribution would.
- Rejected because: the spec sentence says "draws fewer" than its count (`SPEC.md:160`), which reads as clamp; with the default settings the two are identical. Flagged as an open decision for completeness, with no impact now.

### Alternative D: Delete `snap_window.py` outright

- Summary: remove the exemplar and its test; the window rule is rewritten when WP4 needs it.
- Pros: the smallest domain package; matches the W0 wording "absorbs or deletes".
- Cons: throws away tested code that `snap_moments.window_ends_at` (SPEC:300) and AC-4.7 will need; the later slice re-creates it.
- Rejected because: absorbing costs one file move and keeps seven tests green; deletion loses them. Reversible either way.

### Alternative E: Keep `snap_window.py` untouched and add `moment_draw.py` beside it

- Summary: leave the exemplar in place.
- Pros: zero churn; no risk to siblings.
- Cons: leaves an exemplar W0 decision 10 said must be absorbed or deleted; two files for one concern.
- Rejected because: the task text and W0 decision 10 require one of the two outcomes.

## Open Decisions for the User

- Count rule when the session is too short for the drawn count — options: (a) draw from `[min, max]`, then clamp to what fits (recommended; literal AC-4.6; identical to (b) under the default settings), (b) draw uniformly from `[min, fit_max]`. Taken as (a) unattended; David may override in the W2 decisions.
- Boundary inclusivity — recommended: both margins and the gap allow equality ("at least", `SPEC.md:160`), so the 15-minute minimum session fits exactly two moments, at 5 and 10 minutes. The alternative (strict inequality) would refuse the shortest allowed session; not chosen.
- `snap_window` — absorbed into `moment_draw.py` (recommended), over deletion or a second module. Recorded in the W2 decisions.
- Refusal type — a domain exception `SessionTooShort` (recommended) over returning `None`, so the Start route cannot ignore it; the route maps it to an HTTP error later (`wp4-session-start-draw`).
- Secrecy of `fire_at` — the draw returns instants to its caller only; the exception message and any `repr` carry counts, never instants (AC-4.6 "no log line exposes a moment's time"). Recommended: return a plain tuple of `datetime` and keep error text free of times. The route-level enumeration test stays with `wp4-session-start-draw`.

## Potential Next Research

- The Start route's mapping of `SessionTooShort` to an HTTP status and the `fire_at` column privilege — Reason: wiring, not pure domain. Reference: `build/WAVE-PLAN.md:108` (`wp4-session-start-draw`), TECH-SPEC ADR-01 line 66.
- Whether `session_min_minutes` (15) and the default margin and gap should be reconciled in the spec: the shortest session fits exactly two moments with no slack, so every 15-minute session draws the same two instants plus nothing random. Reason: AC-4.6 unpredictability is nil at the boundary. Reference: `cotraining/settings.py:68-76` and Selected Approach step 3; a David decision for SPEC, not for this slice.
- Whether the capture window rule belongs with the state machines once `dom-state-machines` lands — Reason: `window_ends_at` is a `snap_moments` column (`SPEC.md:300`). Reference: WAVE-PLAN:51.
