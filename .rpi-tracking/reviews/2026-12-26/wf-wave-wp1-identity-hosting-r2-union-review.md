<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-hosting-r2 | agent: union-review:wp1-identity-hosting-r2 -->
# Review: union review of wave wf-wave-wp1-identity-hosting-r2 (one slice, wp1-identity-hosting-r2)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-identity-hosting-r2-plan.md` (in C:/dev/af-wt/wp1-identity-hosting-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp1-identity-hosting-r2-changes.md` (in C:/dev/af-wt/wp1-identity-hosting-r2)
**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-r2-research.md` (in C:/dev/af-wt/wp1-identity-hosting-r2)
**Reviewed at commit:** slice HEAD 53f0672d4dbafed6c1a11c101d39f8a02984e46a plus its staged round-2 files; main 1baa0d8b21be71ae9ebd3aacd753fc001b8486fd
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Repository: the external repository C:/dev/cotraining. This log is written in the integration worktree C:/dev/af-wt/w4-union-hosting-r2 (detached at main 1baa0d8, which holds none of the slice's changes); the slice was read and diffed in its own worktree with git -C. The rpi skills and SKILLS.lock.json were read in the platform: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547, both equal to the lock (the preloaded rpi-conventions copy carries the same header). No Agent tool: every check ran in this context.

The wave has one slice, so there is no pair of slices inside the union to collide. The slice's diff from its research commit 53f0672 is nine files (revisions 0001 and 0002, a new admin migration test, the two script tests, deploy.yml, DEPLOY.md, services/api AGENTS.md, DECISIONS.md), all staged, matching the declared list. main has not moved since the slice was cut (the merge-base is main's tip), so no rebase is pending and no slice line is at risk of an integration edit. I also read the in-flight W4 sibling worktrees outside this union for shared files: wp2-pact-api changes three of the same files and adds revision 0003, which interacts with this slice's new rule (RT1, below). That is a landing note for whichever of the two lands second, not a defect in this union's tree.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- None.

## Review team

Posture: union
Findings log: written

The union review ran without a team; every row is the lead's. RT1 is confirmed by reading: the sibling's revision at C:/dev/af-wt/wp2-pact-api/services/api/alembic/versions/0003_pacts.py:111 alters each table's owner to ct_owner with no guarded schema CREATE grant, the exact shape this slice's own control 0002-without-schema-create shows failing with permission denied for schema public; and it sets down_revision 0002, so the head this slice's test pins at test_migration_admin.py:109 and :128 moves to 0003. The test will go red on the second landing, which is the guard working, so it is a NOTE for that landing, not a change to this slice.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | services/api/tests/db/test_migration_admin.py:109 | Cross-slice: in-flight wp2-pact-api revision 0003 alters owners without the guarded schema CREATE grant and moves head to 0003; the second to land adds both
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DEPLOY.md:35 | Cross-slice: wp2-pact-api adds a second W4 decisions section numbered 1 to 14, so unqualified W4 decision numbers here become ambiguous after both land
- RT3 | NOTE | confirmed | - | af-reviewer | lead | - | The wave's declared list spells docs/DEPLOY.md, docs/DECISIONS.md and services/api/AGENTS.md in lower case; git tracks them upper case, so a case-sensitive match misses them

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Ambiguous W4 decision references after both W4 slices land (RT2) — docs/DEPLOY.md:35 — Confidence: 70/100 — the repository already has two W3 decisions sections, so the convention tolerates repeated wave headings; the revisions' own references say W4 round 2 and stay unambiguous.
- Declared-list case mismatch (RT3) — no file line — Confidence: 60/100 — on this Windows tree the paths resolve either way; only a case-sensitive comparison in a later tool would miss them.

## Documented Deviations (not findings)

- The slice review's documented deviations stand (test file named test_migration_admin.py, valueLeaks and passwordHolders widened, the characterisation ordering slip) — Rationale: as recorded in the slice review log and its changes log; nothing in the union changes them.

## Outstanding (not findings)

- From the slice review: check.mjs --full does not exit 0 on the branch, because the secret scan reports placeholders in the two round-1 tracking files committed in 53f0672 (slice RT5, deferred deploy-step). Leave both out of the cotraining commit at landing and rerun check.mjs --full before the merge.
- The hosted migrate completing as the Azure admin, which proves the admin owns cotraining and that Azure accepts the WITH SET grant — David's first mode: migrate (docs/DEPLOY.md step 4).
- On a client-repository landing, the merge is David's to accept (A10); this review merges nothing.

## Validation Re-run (if performed)

- `node --test scripts/deploy-workflow.test.mjs scripts/hosting-secrets.test.mjs` (slice worktree) — pass, 22 of 22
- `node infra/verify.mjs` — pass
- `uv run --directory services/api ruff check .` and `ruff format --check .` — pass (128 files formatted)
- `docker compose -f infra/compose.yaml up -d --wait postgres`, then `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_migration_admin.py tests/db/test_migration.py -q -rs` — pass, 14, nothing skipped; postgres stopped again afterwards, no volume removed
- `git -C C:/dev/cotraining rev-parse main` — 1baa0d8, equal to the slice's merge-base

## Follow-Up Work

### Deferred from scope (planned)

- The slice's own deferred items (round-1 RT9, RT11, RT13 to RT15, RT18, RT20 to RT22; a dedicated migration role or Entra login) — Source: the slice plan's Out of Scope and DECISIONS W4 decision 17.

### Discovered during review (new)

- Whichever of wp1-identity-hosting-r2 and wp2-pact-api lands second: revision 0003 gets the same guarded GRANT CREATE ON SCHEMA public TO ct_owner before its owner loop and the revoke after it, and test_migration_admin.py's head pin and table list move to 0003 with the pact tables — Reason: RT1, Severity: minor (caught by the test on that landing).
- Qualify the W4 decision references by slice (hosting or pact-api) when the second W4 section lands — Reason: RT2, Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
