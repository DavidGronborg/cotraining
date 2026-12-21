<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r3 | agent: research:wp2-event-store-roles-r3 -->
# Research: wp2-event-store-roles round 3 (close the round-2 review: scan-clean artefacts, allowlist entry)

**Commit:** 77b5aaef74453d83a14d2cead0f1a2472ddf0629
**Branch:** run/wp2-event-store-roles-r3
**Repo:** cotraining (worktree of C:/dev/cotraining; main is 41e2cba, an ancestor of this HEAD)
**Date:** 2026-12-21

Round 3 closes the round-2 review (F-C1, F-M1, F-m1, F-m2). The source changes of round 2 were right; the one defect is that two lines of the round-2 research artefact reproduce the matching text of the old constant, so the committed tree fails `node scripts/secret-scan.mjs`. This research confirms the hit list, answers the allowlist questions with evidence, and checks `services/api/AGENTS.md` and the tzdata pin on the rebased tree. Rule for every artefact of this round: describe the constant and the placeholder, never reproduce either.

## Scope and Success Criteria

- Scope in: the scan hits on the committed tree; the `value` allowlist entry in `scripts/secret-scan.mjs`; DECISIONS W2 decision 15; `services/api/AGENTS.md` after the auto-merge; tzdata against main. Out: `services/api/cotraining/domain/`, any other source change.
- Assumptions: (1) the scan reads tracked files plus staged blobs (`scripts/secret-scan.mjs:2`), so a judgement needs the work committed or staged; (2) the worktree has no `node_modules` or `.venv`, so `npm ci` and `uv sync` run before `check.mjs --full` (the scan itself needs only node); (3) no Edit tool exists in this stage, and this stage's `writes` list holds only this file, so the edits below are specified here and made by a later stage; (4) a round-1 plan line may be reworded: tracking text is left out of the review seal fingerprints (rpi-conventions, "Merging a reviewed slice").
- Success criteria for this research:
  - the planner can begin without re-investigating which lines fail the scan, or which lines mention the allowlisted placeholder;
  - the allowlist choice (keep with `rules`, keep without, or drop) is decided with evidence.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` exited with an error (`git grep` in another worktree, `C:/af-wt/dom-time-rules`, "not a git repository"), so the search was run by hand per the skill: `git log --all -i -F --grep=<t>` for `scheme://user` (no hit) and `r3`; `git log --all -S` for the placeholder (no hit in history); `git branch -a --list "*wp2-event-store-roles*"` lists only `run/wp2-event-store-roles`, `-r2` and this `-r3`; `git worktree list` shows 15 worktrees, none carrying a round-3 change; `git grep` for the placeholder outside `.rpi-tracking` finds only `scripts/secret-scan.mjs:74`. The `--grep=r3` hits are sibling slices (dom-state-machines round 2) and this slice's round 2: unrelated or earlier rounds.
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - (a) `node scripts/secret-scan.mjs` today prints `wp2-event-store-roles-r2-research.md:24 generic-assignment` and `:53 generic-assignment`, then `227 files, 2 findings` (run in the worktree today); (b) the placeholder text occurs in exactly three tracked files: `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md:98`, `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md:44` and `:57`, and `scripts/secret-scan.mjs:74` (`grep -rlF` over the tree); the r2 plan, r2 changes and r2 review do not quote it; (c) the allowlist entry exists at `scripts/secret-scan.mjs:72-76` with no `rules` key; (d) `services/api/pyproject.toml:12` holds the tzdata pin and main has none (`git grep tzdata main -- pyproject.toml uv.lock` returns nothing).

## Research Questions

1. Which lines fail the scan today, and what rewording clears them without a new exemption?
2. Does the scanner's entry format support `rules` on a `value` entry, and does adding it work here?
3. Is the allowlist entry still needed, and what does dropping it take?
4. Does `services/api/AGENTS.md` read correctly for this slice and dom-moment-draw?
5. Does tzdata from round 2 conflict with main (dom-time-rules)?

## Selected Approach

Reword every tracking line that reproduces the old constant assignment or the credential-URL placeholder, then remove the `value` allowlist entry (review F-m2), which makes F-m1 moot; update DECISIONS W2 decision 15 to match.

**Rationale:** (Q1) The two live findings are the two quoting lines (`:24`, `:53`); the rule needs a secret-named identifier directly before `=` or `:` (`scripts/secret-scan.mjs:21,41`), so naming the identifier without the assignment cannot match (line 86 of the same file does exactly that and is clean). (Q2) The format does support it: `allowedBy` skips an entry whose `rules` list lacks the finding's rule (`scripts/secret-scan.mjs:97-98`, and the header comment says "An optional `rules` list narrows a `value` entry too"). But `rules: ['url-credentials']` breaks `scripts/secret-scan.test.mjs:176`: that test quotes each value entry under a secret-named key, and with the narrowed entry `scanText` on that fixture line returns one `generic-assignment` finding (verified today with the entry narrowed in memory), so the stale-entry test fails; the test file is outside this slice's ownership. (Q3) The entry exists only because three tracking lines quote the placeholder. With the entry removed in memory, a line quoting it gives one `url-credentials` finding; a line that only says "scheme, user and pass placeholders, no host" gives none (verified today). Rewording the three lines (plan `:98`, research `:44` and `:57`) makes the entry unnecessary; once nothing matches it, `staleEntries` fails the scan (`scripts/secret-scan.mjs:119-121`), so removal is required, not optional. The test at `:176` and `:102-110` read `ALLOWLIST` dynamically, so no test edit is needed. Dropping it leaves the scanner at its pre-round-2 strength, which is the task's stated preference, and settles F-m1 and F-m2 in one step.

**Pattern reference:** `scripts/secret-scan.mjs:62-70` (the two earlier lockfile entries removed once nothing needed them: the list is meant to shrink).

**Implementation impact (preview, not a plan):**

- `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r2-research.md`: line 24 (b) and line 53 name the constant by its old identifier only and say its value is the environment-variable name stem; lines 44 and 57 say "the credential-URL placeholder (scheme, user and pass, no host)" with no literal. Line 24 also states the hit count as seen then (`167 files, 2 findings`): keep it, it is history, and it matches no rule.
- `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md:98`: describe "a connection string with user and password in the URL text" instead of the literal.
- `scripts/secret-scan.mjs`: delete the fourth `ALLOWLIST` entry (lines 72-76); the comment block and the first three entries stay.
- `docs/DECISIONS.md` W2 decision 15 (line 154): drop the sentence about the added entry; say the quoting lines were reworded instead and the allowlist is unchanged by this slice; keep the negative-control sentence. Add a short decision 16 or an extension of 15 that records the F-m1 finding (the format supports `rules`, narrowing breaks the test at `:176`) so the option is not re-opened.
- `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r2-changes.md:98` says the entry was added (it does not quote the text, so it scans clean); leave it: it is the round-2 record. Round 3's changes log states the entry was removed.
- Verification: stage everything including `.rpi-tracking`, run `node scripts/secret-scan.mjs` (expect 0 findings, no stale entry) and `node --test scripts/secret-scan.test.mjs`, then `node scripts/check.mjs --full` after `npm ci` and `uv sync --project services/api`.

**Fallback if the plan line cannot be reworded** (a stage refuses to edit a round-1 artefact): keep the entry unchanged and record in DECISIONS why `rules` was not added (the `:176` test). That clears F-C1/F-M1 and leaves F-m1/F-m2 as accepted minors.

## Evidence

### Codebase

- `scripts/secret-scan.mjs:21` — `NAME_PATTERN` needs `password|passwd|pwd|secret|token|api[_-]?key|client[_-]?secret` inside the name.
- `scripts/secret-scan.mjs:38-44` — `generic-assignment`: name, optional quote, `[:=]`, then a quoted 8+ character literal or a bare value ending its line.
- `scripts/secret-scan.mjs:32` — `url-credentials`: `scheme://user:pass@` shape with a 3+ character password part.
- `scripts/secret-scan.mjs:56-76` — `ALLOWLIST`: three older entries plus the round-2 `value` entry (no `rules`); the doc comment above it says a `rules` list may narrow a `value` entry.
- `scripts/secret-scan.mjs:95-102` (`allowedBy`) — a `path` entry covers only its listed rules; a `value` entry with a `rules` list is skipped for other rules; otherwise it matches by substring on the matched text.
- `scripts/secret-scan.mjs:119-121` (`staleEntries`) — an entry that suppressed nothing fails the scan.
- `scripts/secret-scan.test.mjs:88-92` — pins only the `dev-only-not-a-secret` entry; `:102-110` checks every entry for kind, match, reason and known rule ids; `:176` builds one line per `value` entry as `password = "<match>"` and expects exit 0 with all entries, exit 1 "stale" when one is missing.
- `scripts/secret-scan.mjs` run today: 2 findings, both in the round-2 research (`:24`, `:53`), exit 1.
- `docs/DECISIONS.md:153-154` — W2 decisions 14 (tzdata) and 15 (scan hits; mentions the added allowlist entry).
- `services/api/pyproject.toml:12` — `tzdata==2026.6`; `git diff main HEAD --stat` shows pyproject (+8), uv.lock (+143), AGENTS.md (13 changed) as this slice's only differences from main in those files; main has no tzdata (`git grep tzdata main -- services/api/pyproject.toml services/api/uv.lock` empty); `git merge-base HEAD main` is `41e2cba`, main's tip, so there is no pending merge conflict.
- `docs/DECISIONS.md:98` — dom-time-rules decision 1: that slice does not add tzdata; this slice owns it. So tzdata "meeting dom-time-rules on main" is the intended order: the pin lands after dom-time-rules, and `test_zones.py`'s skipped `ZoneInfo` cross-check can then run once `uv sync` installs it. No `ZoneInfo(` call exists under `services/api/cotraining` at HEAD (`git grep` empty), so nothing consumes the pin yet.
- `services/api/AGENTS.md:5` — Overview names `cotraining.domain.moment_draw` as one of the domain's modules ("include", so non-exhaustive, no conflict with dom-time-rules' zone module) and describes jobs as idle loops; `:11-18` Stack row lists "PostgreSQL 16 + SQLAlchemy 2 async (asyncpg) and Alembic"; Boundaries `:30` covers `cotraining.adapters.db` and `:32` `run_command`; Commands list the alembic and `tests/db` commands and the five `COTRAINING_DB_PASSWORD_*` variables. Reads correctly for both slices: the Overview's rewrite by dom-moment-draw and this slice's Boundaries, Commands and Conventions lines coexist with no duplicate or contradicting text. One optional gap: the Overview sentence does not mention persistence; Boundaries do, so no change is needed.

### External

- None needed; all evidence is in the repository.

### Conventions Observed

- Round artefacts of a slice are tracking text, outside the review-seal fingerprint (rpi-conventions, "Merging a reviewed slice"); rewording them does not invalidate a seal.
- An allowlist entry carries a reason and must be removed when nothing needs it (`scripts/secret-scan.mjs:62-65`, `staleEntries`).
- DECISIONS entries per slice and round: W2 section, numbered continuation (`docs/DECISIONS.md:136-154`).

## Alternatives Evaluated

### Alternative A: keep the entry and add `rules: ['url-credentials']`

- Summary: satisfies F-m1 literally.
- Pros: the entry no longer hides a `generic-assignment` hit.
- Cons: needs an edit to `scripts/secret-scan.test.mjs:176`, outside this slice's ownership; still leaves a global exemption.
- Rejected because: verified that the in-memory narrowed entry leaves a `generic-assignment` finding in the `:176` fixture.

### Alternative B: keep the entry as it is, record why

- Summary: the task's stated fallback for F-m1.
- Pros: no edits to round-1 text.
- Cons: the scanner stays widened for a placeholder only three prose lines used.
- Rejected because: the lines can be reworded at no behavioural cost; kept as the fallback if the plan line cannot be edited.

### Alternative C: allowlist the old constant line or the whole research path

- Summary: stops the two findings without rewording.
- Rejected because: a path entry covers every match of its rules in the file, an entry for the old line lets it back in (round-2 research, decision 15), and the review asks for rewording.

## Open Decisions for the User

- Who may edit prior tracking artefacts — the r2 research (F-C1) and the round-1 plan line 98 are outside this research stage's `writes`, and this stage has no Edit tool. Recommendation: the round-3 implement stage (or the main session) makes the rewording above, since the task text assigns it to round 3 and the review's "only the research phase may write that file" predates the round's file ownership list. If neither may, apply the fallback (Alternative B) and still reword the r2 research lines 24 and 53, which are the only live findings.
- Keep or drop the allowlist entry — recommendation: drop it (Selected Approach); decided here as the task allows (F-m2 is an option), to be recorded in DECISIONS.

## Potential Next Research

- Per-worktree compose project and port so two `check.mjs --full` runs cannot collide — Reason: still open in decision 10. Reference: `docs/DECISIONS.md:149`.
- A zone-key regression test using `ZoneInfo` once dom-time-rules lands with tzdata installed — Reason: review notes RT6, RT9 say the pin is verified only by a manual command. Reference: round-2 review, `.rpi-tracking/reviews/2026-12-21/wp2-event-store-roles-r2-review.md`.
