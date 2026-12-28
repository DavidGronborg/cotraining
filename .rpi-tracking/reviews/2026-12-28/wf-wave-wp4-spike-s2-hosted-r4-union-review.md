<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r4 | agent: union-review:wp4-spike-s2-hosted-r4 -->
# Review: union review of wave wf-wave-wp4-spike-s2-hosted-r4 (one slice, wp4-spike-s2-hosted-r4)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-hosted-r4-plan.md` (in the slice worktree C:/dev/af-wt/wp4-spike-s2-hosted-r4)
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r4-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-hosted-r4-research.md` (slice worktree)
**Reviewed at commit:** b47c00b6997e3a09104ac54d77257ae81b42824c with rounds 1 to 4 staged, slice branch run/wp4-spike-s2-hosted-r4; repository main is at 50dd71cdb7d1393a48eeb829371ed2584a66e0f4
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so there is no second slice to integrate against. The integration surface is the slice against the repository's main, which moved one commit since the slice's base: 50dd71c (wp1-dev-signin-onetap) landed on top of b47c00b. That commit changes nine files. Only one of them, `docs/DECISIONS.md`, is also changed by the slice, and the two changes are independent decision sections inserted at the same point. The slice's own review (`.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r4-review.md`, Complete, 3 minor) stands, and I add nothing to its code findings. One NOTE for the landing: the rebase onto main conflicts in `docs/DECISIONS.md`, and how it is resolved decides whether the seals hold.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

The one row in the Review team section is a NOTE (landing instruction, not a code defect):

- **RT1 (NOTE):** `docs/DECISIONS.md:691` in the slice, against main's `docs/DECISIONS.md:691`. The slice inserts `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` (52 lines) after the wp8-a11y-pass-2 W9 section and before `## David's decisions`. Main's 50dd71c inserts `## W9 decisions (slice wp1-dev-signin-onetap, 2026-12-28)` (8 lines) at the same point. A three-way merge of the base, main and the slice's index copy (`git merge-file`, run in a scratch copy) gives exit 1 with one conflict, lines 691 to 751. Neither side ends its block with its own blank line. The shared blank line before `## David's decisions` is common context, so keeping both blocks needs one new blank line between them. Confidence: 100/100 that the rebase conflicts there; low risk to the content.
  - Why (union check: what the slice and main change in common): `rpi-conventions` "Merging a reviewed slice" says a conflict resolved by keeping both sides as they were reads `rebased`, and any other resolution reads `integration-edit`. With the new blank line, the slice's added lines stay the same set (its block and one blank line), but a re-aligned diff can still read `integration-edit`.
  - Recommended action at landing: keep both blocks verbatim. Put the slice's W8 section (dated 2026-12-27) first, then one blank line, then main's W9 section (dated 2026-12-28), so the slice's block keeps its trailing blank line as in its own diff. Then run `merge-slice.mjs --require review,union-review`. If a seal reads `integration-edit`, run a no-code re-review round rather than editing a seal.

## Review team

Posture: union
Findings log: written

The union review ran with no team members: these are the lead's own rows.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:691 | The slice and main 50dd71c both insert a decisions section before the David decisions heading; the rebase conflicts there, keep both blocks verbatim with one blank line between

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The wave's `declared` list names `docs/spikes/s-2.md` and `docs/decisions.md` in lower case, and holds only round 4's paths. The tree has `docs/spikes/S-2.md` and `docs/DECISIONS.md`, and the slice's diff from b47c00b also carries rounds 1 to 3 (infra, services/api, scripts/check.mjs, samples). It is harmless on this case-insensitive file system, but a case-sensitive or declared-only comparison at landing would miss these paths. — `docs/DECISIONS.md:691` — Confidence: 55/100 — the landing tools fingerprint the full diff from the merge-base, so this probably has no effect.

## Documented Deviations (not findings)

- None beyond those the slice review lists (fixture `throwListOnce`, `runningBefore`, `foreign` at 40 s, the churn range, control N5-9, the VERIFY pull sentence).

## Outstanding (not findings)

- The slice review's Outstanding items are carried forward unchanged: the kubelet pull shape on a real workspace, a real Ctrl-C during `cmd /c az` within 250 ms, the runbook passages read beside the code, and DECISIONS item 17. David certifies them.
- Landing is an A10 action on a client pipeline (cotraining is a client repository): the fast-forward of main is David's.

## Validation Re-run (if performed)

- `git -C C:/dev/af-wt/wp4-spike-s2-hosted-r4 merge-base HEAD main`: b47c00b, which equals the research commit, so there is no drift between research and review.
- `git log b47c00b..main`: one commit, 50dd71c (wp1-dev-signin-onetap).
- The changed paths of the slice (staged, from b47c00b) intersected with those of main (b47c00b..main) gave `docs/DECISIONS.md` only. Main's other eight paths are under `apps/mobile/` and `docs/RELEASE-IOS.md`, and the slice changes nothing under `apps/` or `packages/`.
- `git merge-file` of DECISIONS.md (base b47c00b, main, slice index copy) in a scratch copy: exit 1, one conflict, as RT1 says.
- `node --test scripts/spikes/s2/s2.test.mjs` in the slice worktree: pass, 72 of 72.
- A cross-check of the slice against main's change: the spike's runbook, harness and route do not use the dev sign-in, the passphrase or `devSigninEmails`, and the slice leaves `devSigninEmails` in `infra/main.dev.bicepparam` unchanged. No test reads DECISIONS.md section text: the files that cite it (`infra/verify.mjs`, `scripts/secret-scan.mjs`, `apps/mobile/features/auth/ui.test.tsx`, `scripts/spikes/s2/lib.mjs`) only mention it in comments or reason strings.
- I did not run `node scripts/check.mjs` on a merged tree. The slice review ran it on the slice (exit 0, 18 steps), and the only shared file is documentation.

## Follow-Up Work

### Deferred from scope (planned)

- As the slice review lists: async az calls, the az interrupt exit shape, a trial marker, and pull-to-trial matching by execution name.

### Discovered during review (new)

- The rebase resolution of `docs/DECISIONS.md` (RT1). Reason: main moved under the wave. Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
