<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4b-mobile-chat | agent: union-review:wp4b-mobile-chat -->
# Review: union review of wave wf-wave-wp4b-mobile-chat (one slice, wp4b-mobile-chat)

**Related plan:** .rpi-tracking/plans/2026-12-31/wp4b-mobile-chat-plan.md (in worktree C:/dev/af-wt/wp4b-mobile-chat)
**Changes log:** .rpi-tracking/changes/2026-12-31/wp4b-mobile-chat-changes.md (in worktree C:/dev/af-wt/wp4b-mobile-chat)
**Research:** .rpi-tracking/research/2026-12-31/wp4b-mobile-chat-research.md (in worktree C:/dev/af-wt/wp4b-mobile-chat)
**Reviewed at commit:** c34951fb5759bfe3067e985c086f80cc5ae60ee6 (repository C:/dev/cotraining main, equal to the slice's base; the slice is staged and uncommitted)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, wp4b-mobile-chat, so there is no pair of wave slices that could change a file in common. The integration question is the slice against main and against the other open slice of the same repository. Main of C:/dev/cotraining is still c34951f, the commit the slice's research records, so the slice applies to main as reviewed. Its slice review seal holds (`review-seal.mjs verify` printed HOLDS review cd21c07573a8). One cross-wave note is recorded below (RT1): another wave's open slice adds a section at the same place in `docs/DECISIONS.md`.

Rules read: the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`, through the slice review; the verification steps are those of `node scripts/check.mjs`. Skill text read in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547, both equal to `SKILLS.lock.json`, and the preloaded rpi-conventions copy carries the same header.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

None.

### Major

None.

### Minor

None from the union. The slice review's open Minor (its RT35, the second iOS test in `apps/mobile/features/chat/ChatScreen.test.tsx:417` opens its `try` late) stands as that review recorded it, as a follow-up.

## Review team

Posture: union
Lenses: none; the union review is the lead's own reading across slices and against main
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1092 | Another wave's open slice wp9-export-chat-messages-r1 adds its W12n section at the same anchor in DECISIONS, so the second to land conflicts there; keep both sections whole

## Lower-confidence notes (below report threshold)

- RT1, above: `docs/DECISIONS.md:1092` in this slice and in C:/dev/af-wt/wp9-export-chat-messages-r1 both insert a new section directly after W12m item 13 and before `## David's decisions`. That slice belongs to another wave, so it is outside this union, and the two changes touch no other file in common (this slice is under `apps/mobile` plus DECISIONS; that one is under `services/api` plus DECISIONS). The conflict is textual only: a resolution that keeps both sections byte for byte reads `rebased` to the seal, while any edit to either section reads `integration-edit` and needs a re-review. Confidence: 60/100 that it costs anything, since landing order decides it.

## Documented Deviations (not findings)

- None at union level. The slice's own deviations are listed in its review log, `.rpi-tracking/reviews/2026-12-31/wp4b-mobile-chat-review.md` in its worktree.

## Outstanding (not findings)

- From the slice review: David's read of the Danish and English `chat.*` copy, and the VoiceOver and largest-text checks on a device.
- Landing on the client repository C:/dev/cotraining (commit, rebase, fast-forward) follows the merge steps in rpi-conventions; nothing here merged, committed or pushed anything.

## Validation Re-run (if performed)

Run by this review in C:/dev/af-wt/wp4b-mobile-chat, with the slice staged, on the steps the slice can reach (it changes only `apps/mobile` and `docs`). I left out the API and database steps on purpose, because the parallel wp9-export-chat-messages-r1 run may hold the database; the slice review ran the whole `node scripts/check.mjs --fast` green.

- `node scripts/secret-scan.mjs` — pass (1369 files, 0 findings)
- `tsc --noEmit -p tsconfig.json` in apps/mobile — pass
- `eslint . --max-warnings 0` in apps/mobile — pass
- `jest --ci` in apps/mobile — pass (106 suites, 1670 tests)
- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp4b-mobile-chat --slug wp4b-mobile-chat` — HOLDS review cd21c07573a8

The union checks:

1. Plan coverage: one slice, covered by its own review (32 of 32 steps).
2. Integration with main: main equals the base c34951f, so no file the slice changed has moved under it.
3. Files in common: none inside the wave. Across waves, only `docs/DECISIONS.md` with wp9-export-chat-messages-r1 (RT1).
4. Semantics across slices: wp9-export-chat-messages-r1 exports the user's own chat messages from the API; this slice reads and writes chat through the existing HTTP API and changes no API, contract or table, so the two meet at no shared interface.
5. Scope: the staged paths are the slice's declared ones plus its tracking files.

## Follow-Up Work

### Deferred from scope (planned)

- As the slice review lists: snaps and nudges in chat, live updates, `wp9-report-chat-message`, and a client idempotency key for sends.

### Discovered during review (new)

- Land order of this slice and wp9-export-chat-messages-r1: resolve the DECISIONS conflict by keeping both sections whole. Reason: RT1. Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (David's copy read and the device checks; the merge onto the client repository is David's to accept).
