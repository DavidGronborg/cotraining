<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r4 | agent: union-review:wp4-media-pipeline-r4 -->
# Review: union review of wave wf-wave-wp4-media-pipeline-r4 (one slice, wp4-media-pipeline-r4)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-media-pipeline-r4-plan.md` (in the slice worktree C:/dev/af-wt/wp4-media-pipeline-r4)
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-media-pipeline-r4-changes.md` (in the slice worktree)
**Research:** `.rpi-tracking/research/2027-01-01/wp4-media-pipeline-r4-research.md` (in the slice worktree)
**Reviewed at commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (the slice's base, its work staged on top); compared with the current main of C:/dev/cotraining, 21bc0b3115dedc10676d4710110ea320de9532d6
**Review date:** 2027-01-01

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so there is no second slice to integrate with inside the wave. The integration edge that remains is main: since the slice's base bf2f5fb, main gained two slices (ed449a4 wp4-mobile-live-client and 69ab126 wp4-dual-capture-module) and their review logs. I checked the slice against that moved main. No code file is changed on both sides, and the slice's staged diff applies cleanly to main's tree for every path but `docs/DECISIONS.md`, a doc that both sides append to at the same anchor. No finding reaches the report threshold.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

### What the union check covered

- **Slice review.** The slice's own review, `.rpi-tracking/reviews/2027-01-01/wp4-media-pipeline-r4-review.md` in the slice worktree, reads Complete with 0 critical, 0 major and 0 minor, and its seal sits beside it. I did not repeat its five checks; this review looks for what the slice and main change in common.
- **Shared files.** `git diff --name-only bf2f5fb main` lists 71 paths: 47 under `apps/mobile`, 21 tracking files with other slugs (`wp4-dual-capture-module*`, `wp4-mobile-live-client*`), and `docs/DECISIONS.md`, `docs/adr/0004-dual-capture-module.md` and `docs/spikes/S-1.md`. The slice's staged diff from bf2f5fb lists 91 paths. The only path in both lists is `docs/DECISIONS.md`. No tracking file name collides: the slice's all carry the `wp4-media-pipeline` stem.
- **Applies onto main.** In a throwaway index read from main, `git apply --cached --check` of the slice's staged diff passes for every path except `docs/DECISIONS.md`. That file fails at hunk `@@ -1246` because main's two W16b sections and the slice's W14a section are both inserted after line 1248, the end of the W14e section. The slice's other hunk, `@@ -1203` (W14a items 7 and 8 of the moment-job section), touches lines main did not change. The resolution keeps both added sections whole. The seal leaves docs out, so this resolution does not make the seal refuse.
- **Contracts and settings.** Main's two slices change nothing under `packages/contracts`, `services/` or `infra/`. The slice's additions to `openapi.json` and `schema.d.ts` (612 added lines, none removed) add to the contract. `apps/mobile/features/capture` reads `dual_capture_max_gap_ms` as a parameter (`apps/mobile/features/capture/AGENTS.md:18`, main). That setting already exists in `services/api/cotraining/settings.py:93`, and the slice does not change it. The settings count in `tests/test_settings.py:201` stays 136, and main does not change that test.
- **The mobile snap seam.** Main's W16b decision 7 (`docs/DECISIONS.md`, the wp4-mobile-live-client section) and `apps/mobile/features/live/snaps.ts:1-6` name "the media slice" as the slice that fills `PartnerSnapItem` and `partnerSnaps`. This slice cannot do that: its task forbids any edit under `apps/` (plan line 24), and it adds no route that lists a session's snaps. Its routes are `POST /upload-url`, `POST /{snap_id}/complete` and `GET /{snap_id}/url` (`services/api/cotraining/http/snaps.py:112`, `:148`, `:179`). The seam stays empty and its guard test still holds. No code breaks, because the seam returns no items. What remains is a record gap and a follow-up, listed below as RT2.

## Review team

Posture: union
Findings log: written

This is one lead's review, with no team members. Both rows are NOTEs with lens `lead`.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1248 | Main's two W16b sections and the slice's W14a section are both inserted after the W14e section; rebase conflicts there, and keeping both sections whole resolves it
- RT2 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/features/live/snaps.ts:5 | Main names the media slice as the filler of the partner snap seam, but this slice may not edit apps and adds no session snap list route; a follow-up slice is needed

## Lower-confidence notes (below report threshold)

Confidence 50–79: recorded here, not filed as findings. (Below 50 is omitted.)

- None. RT1 and RT2 are facts (confidence 100), recorded as NOTEs because neither is a defect in this slice.

## Documented Deviations (not findings)

- None at the union level. The slice's own deviations are in its review log.

## Outstanding (not findings)

- Landing: rebase the slice onto main 21bc0b3. Resolve `docs/DECISIONS.md` by keeping main's W16b sections and the slice's W14a section, each byte for byte. Then run `merge-slice.mjs` with `--require review,union-review`.
- Carried from the slice review, still David's to decide: binding `snaps.moment_id` (RT38) and one queue token path (RT16, RT37).
- Carried from the slice review: the manual verification items in its Outstanding section.

## Validation Re-run (if performed)

- `git -C C:/dev/cotraining diff --name-only bf2f5fb main`, compared with the slice's staged name list: one shared path, `docs/DECISIONS.md`
- `git apply --cached --check` of the slice's staged diff onto a throwaway index read from main: fails only at `docs/DECISIONS.md:1246`, and passes with `--exclude=docs/DECISIONS.md`
- No test run: no code path is shared with main's new commits, and the slice review re-ran the slice's tests

## Follow-Up Work

### Deferred from scope (planned)

- The slice's own deferred items, as its review log lists them.

### Discovered during review (new)

- A slice that adds a route listing the partner's snaps in a live session and fills the W16b seam (`features/live/snaps.ts`, `PartnerSnaps.tsx`). Reason: RT2. Severity: NOTE.
- A line in DECISIONS saying that wp4-media-pipeline leaves the W16b seam empty and naming the follow-up. Reason: RT2. Severity: NOTE.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
