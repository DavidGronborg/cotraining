<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r2 | agent: union-review:wp4-media-pipeline-r2 -->
# Review: union review of wave wf-wave-wp4-media-pipeline-r2 (one slice, wp4-media-pipeline-r2, against main ac2c9df)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-media-pipeline-r2-plan.md` (in the slice worktree C:/dev/af-wt/wp4-media-pipeline-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-media-pipeline-r2-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-31/wp4-media-pipeline-r2-research.md` (slice worktree; research commit 9d8cb16)
**Reviewed at commit:** slice base 9d8cb16d86e63f5e49c59c197b3bf423848cb837 with the slice staged; main of C:/dev/cotraining is now ac2c9df (b70cd39 wp4-moment-job landed after the slice was cut)
**Review date:** 2026-12-31

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 3
- Minor: 2

The wave has one slice, so there is no in-wave pair to integrate: on its own base, 9d8cb16, the slice is whole. The slice review (`wp4-media-pipeline-r2-review.md`, Complete, check.mjs exit 0) stands for that tree. But main moved after the cut: the parallel sibling wp4-moment-job landed as b70cd39 (W15j) at 23:08, and it changes 13 of the paths this slice changes. Its own union review (RT4, RT5 of `wf-wave-wp4-moment-job-r2-union-review.md` on main) already said that whichever of the two lands second needs an integration round. This slice is now the second. An in-memory trial merge (`git merge-tree --write-tree --merge-base 9d8cb16 ac2c9df <slice tree>`, no ref written) conflicts in 11 files. Two of them are add/add conflicts over the same new Azure queue module, built two different ways. There is also a semantic gap that no textual merge shows: the moment job ships placeholder capture and warm-processing ports until this slice's snaps replace them. This tree cannot land on main as it stands, and a seal on it would be refused at the rebase as integration-edit. So no seal is written. The work goes to an integration round 3 onto ac2c9df.

The repo has a `CLAUDE.md`, so the verification command came from the slice's artefacts (`node scripts/check.mjs`), not from the platform. Skill texts loaded: rpi-review v1.0.8 | 1e94c1dec59a (platform `.claude/skills/rpi-review/SKILL.md`), and rpi-conventions v1.1.13 | 67c025802547 (platform copy and preloaded copy, same header and the same `## Running unattended` section). Both match SKILLS.lock.json.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

- **F-M1 (RT1):** Two Azure queue adapters claim the same new module. The fix needs a design choice, not just a textual merge. — `services/api/cotraining/adapters/azure/queue.py:50` (slice, `AzureQueueWakeup` over `azure.core` TokenCredential, queue `media-jobs`) against main's `services/api/cotraining/adapters/azure/queue.py:93` (`AzureQueueWake` over the standard library and the Container Apps identity endpoint, queue `moment-fires`); `adapters/azure/__init__.py:1` on both sides — Confidence: 100/100
  - Why: union check (what two slices change in common). Both sides add `adapters/azure/queue.py` and `adapters/azure/__init__.py` (add/add in the trial merge). Main's package docstring says the package is "over the standard library (W15b; no Azure SDK, pyproject.toml)". The slice's docstring says it is "the only package under cotraining that imports azure.*", and the slice adds `azure-storage-blob` and `azure-identity` to `services/api/pyproject.toml:16-17`. After the merge, one package holds two token paths (DefaultAzureCredential, and a hand-built IMDS call) and two queue API versions. Main's moment-job union review left the choice of owner to this integration round.
  - Recommended action: an integration round researches and records (in DECISIONS) which design the `adapters/azure` package follows. That means one docstring, one token path where feasible, and both classes kept whole. The settings, tests and composition for both stay intact.

- **F-M2 (RT2):** The moment job's capture probe and warm processor are placeholders until this slice. On main they still answer "no capture" for every window. — `services/api/cotraining/composition.py:483` on main ac2c9df (`probe=NoCaptureYet()`, `warm=NoWarmProcessing()`, comment "PLACEHOLDER until wp4-media-pipeline"); `docs/DECISIONS.md:1206` on main (W15b item 7: "until wp4-media-pipeline's snaps read replaces it at integration"); ports `CaptureProbe` and `WarmProcessor` at `services/api/cotraining/app/ports.py:898-908` on main — Confidence: 100/100
  - Why: union check, the semantic class the slice's own round 2 already met once (the W15a consent break hid behind a clean textual merge). The slice brings the `snaps` table (migration 0016), `adapters/db/snaps.py` and the `MediaProcessor`, but nothing in it implements `CaptureProbe` or `WarmProcessor`, because those ports did not exist at 9d8cb16. A merge that only resolves the conflicts leaves every hosted moment recorded `moment_missed (window_expired)`, even when its snap pair was uploaded.
  - Recommended action: in the integration round, either wire a snaps-backed `CaptureProbe` (and decide on `WarmProcessor`) with tests, or record in DECISIONS that the placeholders stay and name the follow-up slice. Both are product choices the round's plan has to make explicitly, not leave to the merge.

- **F-M3 (RT3):** The rebase onto main conflicts in 11 files, and the settings count must change in both sides' terms. — `services/api/tests/test_settings.py:177` (slice: 119 = 109 + 10 media keys) against main's `services/api/tests/test_settings.py:181` (119 = 109 + 10 moment-job keys); the trial merge also conflicts in `docs/DECISIONS.md`, `docs/DEPLOY.md`, `infra/AGENTS.md`, `infra/main.bicep`, `infra/verify.mjs`, `services/api/AGENTS.md`, `services/api/cotraining/composition.py`, `services/api/tests/test_composition.py` and the two `adapters/azure` files — Confidence: 100/100
  - Why: union check. `settings.py` and `ports.py` auto-merge, so the merged `Settings` has 129 fields while both sides assert 119. `infra/main.bicep` conflicts on the same comment block, which both sides rewrote (`vaultSecretRefs`, near line 453 on both). Under the seal rules, any resolution of these reads integration-edit, so this tree needs a fresh review and union review after the rebase whatever this review says.
  - Recommended action: rebase onto ac2c9df in a new run (r3), resolve each file keeping both sides whole, set the count to 129 with both groups named in its comment, and run `node scripts/check.mjs` on the result.

### Minor

- **F-m1 (RT4):** Duplicate storage environment constants after the merge — `services/api/cotraining/adapters/azure/config.py:20-21` (slice `STORAGE_ACCOUNT_ENV`, `CLIENT_ID_ENV`) and main's `services/api/cotraining/composition.py:446-447` (the same names and values) — Confidence: 90/100. Both read `CT_STORAGE_ACCOUNT` and `AZURE_CLIENT_ID`, so the behaviour agrees. Keep one definition in the integration round.
- **F-m2 (RT5):** A Bicep comment that main makes false — `infra/main.bicep:494` (slice: "the moment job keeps vaultSecretRefs") against main's `infra/main.bicep:865` and `:877` (the moment job now uses `tickSecretRefs` and `tickEnv`, W15b decision 13) — Confidence: 95/100. Fix it when the conflicting comment block is resolved.

## Review team

Posture: union
Findings log: written

The union review is one lead with no team members: the rows below are the lead's own. Cross-checked artefacts: the slice's research, changes log and review in C:/dev/af-wt/wp4-media-pipeline-r2, and main's moment-job union review and DECISIONS W15b at ac2c9df in C:/dev/cotraining. Diffs ran with `git -C` on the slice worktree and the main repository. The integration worktree holds neither change.

- RT1 | REQUEST_CHANGES | confirmed | - | af-reviewer | lead | services/api/cotraining/adapters/azure/queue.py:50 | Slice and main ac2c9df both add the azure queue module and package with different designs, SDK versus standard library, so the owner must be chosen in an integration round
- RT2 | REQUEST_CHANGES | confirmed | - | af-reviewer | lead | services/api/cotraining/composition.py:483 | Main wires the moment job capture probe and warm processor as placeholders until this slice, and nothing in the slice implements those ports, so every hosted moment would read missed
- RT3 | REQUEST_CHANGES | confirmed | - | af-reviewer | lead | services/api/tests/test_settings.py:177 | A trial merge onto main ac2c9df conflicts in 11 files, and the merged settings count is 129, not the 119 both sides assert
- RT4 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/cotraining/adapters/azure/config.py:20 | The storage account and client id environment names are defined twice after the merge, in the slice config and in main composition
- RT5 | SUGGEST | confirmed | - | af-reviewer | lead | infra/main.bicep:494 | The slice comment says the moment job keeps the vault references, while main moved the moment job to the tick references and env

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The media job's KEDA queue and the moment job's doorbell queue share one storage account and one identity. Their role assignments may be declared twice after the Bicep merge — infra/main.bicep — Confidence: 60/100 — not checked line by line, because the conflicting hunks have to be resolved first; `infra/verify.mjs` conflicts too and will show it.

## Documented Deviations (not findings)

- The slice's Step 2.7 (the `camera_live` helper passes main's synthetic consent) is confirmed by the slice review, and nothing in the union contradicts it.

## Outstanding (not findings)

- No seal is written: the status is not Complete. After the rebase the existing slice seal `wp4-media-pipeline-r2-review.seal.json` reads integration-edit on the conflicted files, so the slice needs a fresh review too.
- Carried from the slice review: the F-m1 residual decision, the best-effort second erase (RT55 of round 1), and the item 18 hosted checks. All are David's.

## Validation Re-run (if performed)

- `git -C C:/dev/af-wt/wp4-media-pipeline-r2 diff --cached --name-only 9d8cb16`, compared with `git -C C:/dev/cotraining diff --name-only 9d8cb16 ac2c9df`: 13 shared non-tracking paths.
- `git merge-tree --write-tree --name-only --merge-base 9d8cb16 ac2c9df <commit-tree of the staged slice tree>`: 11 conflicts (9 content, 2 add/add); `settings.py` and `ports.py` auto-merge. The commit object is dangling, and no ref or index changed.
- Not re-run: `node scripts/check.mjs`. The slice review re-ran it on the slice's own base (exit 0), and the merged tree does not exist yet.

## Follow-Up Work

### Deferred from scope (planned)

- Tick re-wake of `uploaded` and stale `processing` rows (DECISIONS W14a item 17), carried from the slice.

### Discovered during review (new)

- Integration round 3 of wp4-media-pipeline onto main ac2c9df, covering RT1 to RT5 — Reason: wp4-moment-job landed after the cut. Severity: Major.

## Iteration Path

- ⚠️ Needs Rework, findings indicate research was incomplete → `/clear`, then `/rpi-research wp4-media-pipeline-r3` (an integration round onto main ac2c9df: choose the owner of `adapters/azure`, wire or defer the capture probe and warm processor, then resolve the 11 conflicts).
