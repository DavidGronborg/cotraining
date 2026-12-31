<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-expo-push-sender | agent: review:wp7-expo-push-sender -->
# Review: wp7-expo-push-sender (production PushSender for the Expo push service)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp7-expo-push-sender-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp7-expo-push-sender-research.md`
**Reviewed at commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5 (the slice is staged, uncommitted, on run/wp7-expo-push-sender)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 7 (four distinct issues; three are the same partial-batch issue raised by three reviewers)

One brief item is deferred, not missed: the device row is not retired on DeviceNotRegistered (RT1, deferral contract-change). It needs a DELETE grant on devices for ct_jobs, which is a migration, and the brief itself forbids one. Plan OD-1 chose this before implementation, and DECISIONS W14c item 9 marks it VERIFY (David). The gate should show it to David as a decision: accept the deferral to the follow-up wp7-push-receipts, or reopen the no-migration bound.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT4, RT13, RT15, RT22):** A later batch that raises throws away the outcomes of batches Expo already accepted. The drain then sets every outcome to None and retries the whole row, so those devices get the push twice. Evidence: `services/api/cotraining/adapters/push/expo.py:158-161`, `services/api/cotraining/app/outbox.py:230-239`. Confidence: 90/100 that the behaviour is real. It only happens when one row has more than `push_batch_max` (100) devices, and a row is one recipient's devices, so it cannot occur with David's devices and the synthetic testers. Second opinion A raised it as REQUEST_CHANGES (RT15); the lead lowered it to SUGGEST because it cannot occur at this slice's scale. Fix option: catch the error per chunk and return retryable or rejected for that chunk only.
- **F-m2 (RT5, RT25):** The https-only check covers only the first URL. The default `urllib.request.urlopen` follows a 301, 302 or 303 redirect to an http or https target, and the `Authorization` header goes with it, because the header is set as a regular request header. Evidence: `services/api/cotraining/adapters/push/transport.py:275-283`. Confidence: 85/100. The risk is low: the endpoints are fixed `exp.host` URLs over verified TLS. Fix option: an opener without the redirect handler, or a check that refuses any redirect.
- **F-m3 (RT6):** `pushSenderProblems` checks the template default and the parameter file. Unlike `spikeS2Problems`, it never checks that the `COTRAINING_PUSH_SENDER` and `COTRAINING_EXPO_ACCESS_TOKEN` entries in `tickEnv` stay behind the `pushSender == 'expo'` condition, so an edit that removes the guard would still pass verify. Evidence: `infra/verify.mjs:237-247`, `infra/main.bicep:495-510`. Confidence: 85/100.
- **F-m4 (RT11, RT12):** Test gaps on branches this change adds. No drain test has a raising sender with two or more devices. The wrong-count branch of `_send_all` (`services/api/cotraining/app/outbox.py:236-237`) has no test. The receipt path's unreadable and refused shapes have no test either: non-JSON, no data mapping, an entry that is not a mapping (`services/api/cotraining/adapters/push/expo.py:198-199, 219-222`). Only the send path's unreadable answer is tested (`tests/push/test_expo.py:170`). Confidence: 85/100.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, implementer opus (assumed), check on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). The lead covered the security points on the adapter itself in the five checks: the token goes only in a Bearer header, the repr and errors carry fixed phrases, nothing is logged, and the Bicep passes the token by secretRef only (`infra/main.bicep:503-508`, which verify.mjs's SECRET_ENV rule enforces).
Findings log: written

Member citations were checked against the files. Where a member's line number did not resolve (for example `transport.py:335` in a 65-line file), the row below cites the line that the claim actually rests on.

- RT1 | REQUEST_CHANGES | deferred | contract-change | af-crosscheck | fidelity | services/api/cotraining/adapters/push/expo.py:91 | The device row is not retired on DeviceNotRegistered; it needs a ct_jobs DELETE grant, a migration the brief forbids; plan OD-1, DECISIONS W14c 9 VERIFY David, follow-up wp7-push-receipts
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1133 | The deferral and the mostly inert hosted receipt check are stated openly in DECISIONS, DEPLOY and the changes log
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tools/scan_allowlist.py:26 | Two unrelated 1000 literals were allowlisted after the new settings default flagged them; a documented deviation with a reason per site
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/push/expo.py:158 | A later batch that raises drops earlier accepted outcomes, the drain retries the whole row and earlier devices get the push twice; needs over 100 devices in one row
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/push/transport.py:283 | The https check covers only the first URL; the default urlopen follows a redirect and keeps the Authorization header
- RT6 | SUGGEST | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:237 | The push guard never checks that the tickEnv push and token entries stay behind the pushSender expo condition, unlike the spike S-2 guard
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/push/expo.py:203 | Receipts reporting DeviceNotRegistered are only counted, and the dead token keeps receiving later rows; named follow-up work
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/push/expo.py:181 | Ticket ids live in memory only, so the hosted tick ends before the 15 minute receipt age; documented as W14c decision 9
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/outbox.py:308 | A row whose every device is rejected is retried with backoff until outbox_max_attempts rather than given up early
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:253 | With the switch on and no database URL the drainer build raises at tick startup; hosted always sets the URL and compose keeps the switch off
- RT11 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/outbox.py:233 | No drain test covers a raising sender with two devices, and the wrong-count branch of the send helper is never exercised
- RT12 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/adapters/push/expo.py:219 | The receipt path lacks tests for a non-JSON or data-less 200 answer and for a receipt entry that is not a mapping
- RT13 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/adapters/push/expo.py:158 | The partial-batch duplicate is not pinned by a test; same issue as RT4
- RT14 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/outbox.py:306 | No test covers device retirement because it is deferred under plan OD-1; same matter as RT1
- RT15 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/push/expo.py:157 | Partial-batch duplicate as in RT4; raised as REQUEST_CHANGES, the lead lowered it because a row is one recipient and needs over 100 devices
- RT16 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/push/transport.py:283 | Network errors become sender_error, not retryable; dismissed, the brief maps everything but rate limit and 5xx to sender_error, and the row still retries
- RT17 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/push/transport.py:278 | The default urllib User-Agent may draw a 403; dismissed, no evidence cited that Expo rejects it, and a 403 still retries as sender_error
- RT18 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/push/expo.py:132 | Gzip and top-level errors body; dismissed, the claim names no defect and confirms the current mapping
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:1133 | The device retirement deviation is flagged VERIFY David; a DeviceNotRegistered ticket still gives up that device for the row
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/outbox.py:297 | A mix of delivered and retryable marks the row sent, so a rate-limited device is not retried; pre-existing drain behaviour
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:99 | The Bicep change is limited to the allowed off or expo switch and the optional token reference on the tick job
- RT22 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/push/expo.py:160 | Partial-batch duplicate as in RT4, seen from the drain side
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:1133 | Hosted receipts are mostly unchecked and retirement is deferred; the brief is only partly met in production, as documented
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/outbox.py:308 | A row mixing unregistered and retryable outcomes retries every token; pre-existing drain behaviour
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/push/transport.py:283 | Redirects may carry the Authorization header; same issue as RT5
- RT26 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/push/expo.py:184 | necessity: the in-process receipt check could wait for the durable store; dismissed, the brief asks for the receipt check by name
- RT27 | NOTE | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:28 | Pre-D12 wording remains in the analytics bullet and in the planning tick docstring; the changes log names both as a one-line doc follow-up

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: recorded here, not filed as findings. (Below 50 is omitted.)

- Expo's documented behaviour for a malformed token is not checked; it is mapped to unregistered locally, with no request (plan OD-4) — `services/api/cotraining/adapters/push/expo.py:153-156` — Confidence: 60/100. Unverified against the live service, and that is correct for a slice that may not call the network.

## Documented Deviations (not findings)

- Device-row retirement on DeviceNotRegistered is deferred (plan OD-1; DECISIONS W14c 9, VERIFY David). Rationale: it needs a migration, and the brief forbids one.
- `_send_all` treats a sender answer of the wrong length as all None. Rationale: send_many's contract is one outcome per message.
- The `tick.py` docstring and the stub in an existing tick test were adjusted to the new `receipts` parameter. Rationale: docs ship with code, and the stub would raise otherwise.
- `pushSenderProblems` refuses an unknown pushSender value, which adds a seventh self-test row. Rationale: plan Step 5.3 names the rule.
- Two `ALLOWED_SITES` entries for the literal 1000 in `tools/scan_allowlist.py`. Rationale: the new settings default made two unrelated existing literals LIT001 findings, and the allowlist is the file's own mechanism for that.
- Renames made to satisfy the secret scan (`EXPO_ACCESS_ENV`, and the DEPLOY wording). Rationale: the generic-assignment rule matched names, not credentials, and the fix needed no allowlist entry.
- The `CLAUDE.md` D6 line gains the D12 amendment (plan OD-7). Rationale: otherwise the repository's own rule would forbid the shipped adapter.

## Outstanding (not findings)

- RT1: David decides on the device-row retirement deferral. Accept it and open the follow-up wp7-push-receipts after revision 0016 lands, or reopen the bound.
- Manual: a real push reaches David's own device after he turns on `pushSender = 'expo'` and deploys. Pending human verification; this is a deploy, so it is David's action.
- Manual: David reads `docs/DEPLOY.md` "Push delivery (D12)" before he deploys.
- Merge-time conflicts are likely with the parallel W14 slices on shared lines: the `tests/test_settings.py` count, `settings.py`, `main.bicep`, `verify.mjs`, the docs and the `CLAUDE.md` D6 line (plan Risks).

## Validation Re-run (if performed)

The five checks: plan coverage holds (all 24 steps are marked [x] in the changes log, each with a file). Research fidelity holds: HEAD equals the research commit 232603f, and the spot-checked pattern citations resolve (`composition.py` build_outbox_drainer, `tests/fakes.py` RecordingPushSender, the devSigninPassphraseSecretName shape in `main.bicep`). Conventions hold: ruff is clean, there is no new dependency, and every number lives in settings. Validation evidence: the changes log records check.mjs run 6 at exit 0, with two retries logged under the brief's rule. Scope holds: nothing changed under apps/, scripts/spikes/ or alembic, and pyproject and uv.lock are unchanged.

- `uv run pytest tests/push tests/app/test_outbox_drain.py tests/test_tick.py tests/test_settings.py tests/test_composition.py` (services/api) — pass, exit 0
- `node infra/verify.mjs --self-test` — pass
- `node infra/verify.mjs` — pass (push sender switch ok, all checks ok)
- `uv run ruff check services/api` — pass
- The full `node scripts/check.mjs` was not re-run: it takes about 30 minutes, and the parallel slices share the database. The implementer's run 6 at exit 0 is the evidence.

## Follow-Up Work

### Deferred from scope (planned)

- wp7-push-receipts: a durable push_tickets store, a ct_jobs DELETE grant on devices, and retiring dead device rows from tickets and receipts. Source: plan Out of Scope and OD-1.
- Align the pre-D12 wording in `services/api/AGENTS.md:28` and `cotraining/app/planning/tick.py:20`. Source: changes log.

### Discovered during review (new)

- Per-chunk error isolation in send_many (F-m1). Reason: duplicate pushes for rows with more than 100 devices. Severity: minor.
- A transport that does not follow redirects (F-m2). Reason: the token could follow a redirect. Severity: minor.
- A tickEnv condition guard in verify.mjs for the push entries (F-m3). Severity: minor.
- Drain and receipt edge-case tests (F-m4). Severity: minor.

## Iteration Path

- ✅ Complete → review done. The user may proceed with commit and merge, after clearing the Outstanding items first: David's decision on RT1, and the manual push check, which is his deploy.
