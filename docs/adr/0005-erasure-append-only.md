Source: delivery/cotraining/design/TECH-SPEC.md section 3, ADR-05

# ADR 0005: Erasure against the append-only log

- **Status:** Proposed; closes condition C5 for the architecture.

## Decision

Event payloads carry ids, not names, emails or text. `domain_events` refuses `UPDATE` and `DELETE` except for `ct_erasure`, whose updates may change only `actor_id` and keys listed in `PERSONAL_KEYS`; the deletion command uses that role in its own transaction, writes `user_erased`, and a test proves that `ct_api` and `ct_jobs` still cannot update or delete an event.

## Consequences

The audit property holds for every normal path; erasure is one narrow, tested path.
