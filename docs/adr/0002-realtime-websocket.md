Source: delivery/cotraining/design/TECH-SPEC.md section 3, ADR-02

# ADR 0002: Real-time: WebSocket in the API, `LISTEN`/`NOTIFY` fan-out

- **Status:** Proposed.

## Decision

One WebSocket endpoint `/v1/live`, foreground only, token in the first frame, per-pact subscriptions checked at connect, subscribe and resume; ids-only frames; REST stays the truth. Each replica `LISTEN`s on one connection.

## Consequences

No new service; scale to zero still works when nobody has the app open. Whether an open socket keeps a replica alive is S-2. Connection budget on B1ms (**VERIFY** its `max_connections`) is planned in PATTERNS section 8.
