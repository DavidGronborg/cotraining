<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-expo-push-sender | agent: union-review:wp7-expo-push-sender -->
# Review: union review of wave wf-wave-wp7-expo-push-sender (one slice, wp7-expo-push-sender)

**Related plan:** .rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md (in worktree C:/dev/af-wt/wp7-expo-push-sender)
**Changes log:** .rpi-tracking/changes/2026-12-31/wp7-expo-push-sender-changes.md (in worktree C:/dev/af-wt/wp7-expo-push-sender)
**Research:** .rpi-tracking/research/2026-12-31/wp7-expo-push-sender-research.md (in worktree C:/dev/af-wt/wp7-expo-push-sender)
**Reviewed at commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5 (repository C:/dev/cotraining main, equal to the slice's research commit; the slice is staged and uncommitted)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1 (cross-wave, a follow-up)

The wave holds one slice, wp7-expo-push-sender, so no two slices of this wave can change a file in common. The integration question is the slice against main and against the other open W14 slices of the same repository. Main of C:/dev/cotraining is still 232603f, the commit the slice's research records, so the slice applies to main as reviewed. Its slice review seal holds (`review-seal.mjs verify` printed HOLDS review a0fb62157c6c).

The diff from 232603f is 27 files: the 25 declared paths plus `services/api/tools/scan_allowlist.py` (two allowlist sites, a documented deviation in the changes log) and the changes log itself. Nothing outside them is staged or untracked apart from the tracking directory.

Rules read: the worktree's `CLAUDE.md`, `services/api/AGENTS.md` and `infra/AGENTS.md`; the verification commands are those of `node scripts/check.mjs`. Skill text read in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547, both equal to `SKILLS.lock.json`; the preloaded rpi-conventions copy carries the same header.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** The sender's push content does not carry the payload contract the parallel slice wp7-push-client defines for it — `services/api/cotraining/adapters/push/expo.py:138-147` — Confidence: 90/100
  - Why: union check of the open sibling slice. wp7-push-client's W14b decision 8 (its staged `docs/DECISIONS.md`) asks the sender for `data` with `kind`, `session_id` and `week_start`, an Android `channelId`, an iOS `categoryId` and `interruptionLevel` for `snap_now`. This sender sends `data` with `kind` only and no channel or category, and `PushMessage` (`services/api/cotraining/app/ports.py:476-489`) carries no ids. Both slices are correct alone and fail safe together: the client's link map (`apps/mobile/lib/push/links.ts:31-49` in that worktree) opens Today for a missing id, and Android falls back to a default channel. So no tap is lost, but verify, rescue and recap taps open Today, and the snap-now channel's importance is never used.
  - Recommended action: a follow-up slice after both land, which adds the ids to the outbox payload and `PushMessage` and the channel and category to `_content`. Not a rework of this slice: the brief did not name the contract, which another wave wrote in parallel.

The slice review's four open Minors (its F-m1 to F-m4: the partial-batch duplicate, redirects and the Authorization header, the tickEnv condition guard in verify.mjs, the drain and receipt edge tests) stand as that review recorded them, as follow-ups. The union adds nothing to them: main has not moved, so none of them changes at integration.

## Review team

Posture: union
Zero-context reviewer: NOT_RUN (reason: a union review runs no team)
Fidelity: NOT_RUN (reason: a union review runs no team)
Second opinion A: NOT_RUN (reason: a union review runs no team)
Second opinion B: NOT_RUN (reason: a union review runs no team)
Lenses: none picked (a union review); the lead read the slice against main and the open W14 sibling slices.
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/cotraining/adapters/push/expo.py:138 | The push content sends only the kind in data and no channel or category, while sibling wp7-push-client defines ids, channel and category for the sender; taps fall back to Today
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1121 | Sibling slices wp7-push-client, wp1-signin-live, wp4-live-channel and wp4-media-pipeline each append a section at the same place; the second to land rebases with both sides kept
- RT3 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/test_settings.py:164 | The settings count and settings, composition, ports, fakes, main.bicep and verify.mjs are also changed by open sibling slices wp1-signin-live, wp4-live-channel and wp4-media-pipeline

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: recorded here, not filed as findings. (Below 50 is omitted.)

- The merge order of the W14 slices decides which of them meets a conflict on the shared settings count in `tests/test_settings.py` (103 here to 108). Whoever lands second must re-add the count, and that is an integration edit the seal reads as `integration-edit`, so that slice is reviewed again — `services/api/tests/test_settings.py:164` — Confidence: 70/100. The siblings' exact counts were not compared.

## Documented Deviations (not findings)

- Carried from the slice review: device-row retirement deferred (plan OD-1, DECISIONS W14c 9, VERIFY David); `_send_all` treats a wrong-length answer as all None; two `ALLOWED_SITES` entries in `tools/scan_allowlist.py`; the `CLAUDE.md` D6 line gains the D12 amendment (plan OD-7).

## Outstanding (not findings)

- The slice review's RT1: David decides on the device-row retirement deferral (follow-up wp7-push-receipts).
- Manual: a real push reaches David's own device after he sets `pushSender = 'expo'` and deploys. That deploy is David's, and on this client pipeline merging to main is an A10 action he accepts first.
- Landing order of the open W14 slices of C:/dev/cotraining (RT2, RT3): each later one rebases onto the earlier.

## Validation Re-run (if performed)

- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp7-expo-push-sender --slug wp7-expo-push-sender` (platform) — HOLDS review a0fb62157c6c
- `uv run pytest -q tests/push tests/app/test_outbox_drain.py tests/test_tick.py tests/test_settings.py tests/test_composition.py tests/test_scan.py` (services/api, slice worktree) — pass
- `node infra/verify.mjs --self-test` (slice worktree) — pass
- The full `node scripts/check.mjs` was not re-run: main has not moved since the slice's run 6 at exit 0, and parallel slices share the database.

## Follow-Up Work

### Deferred from scope (planned)

- wp7-push-receipts: durable ticket store and device-row retirement. Source: plan Out of Scope and OD-1.

### Discovered during review (new)

- Carry the push payload contract (ids in data, Android channel, iOS category, time-sensitive snap-now) from the outbox through `PushMessage` into the Expo content (RT1). Reason: the sibling client defines it and falls back to Today without it. Severity: minor.

## Iteration Path

- ✅ Complete → review done. The user may proceed with commit and merge, after clearing the Outstanding items first: David's decision on the slice review's RT1, his acceptance of the merge (A10), and the manual push check, which is his deploy.
