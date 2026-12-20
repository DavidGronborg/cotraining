Source: delivery/cotraining/design/TECH-SPEC.md section 3, ADR-03

# ADR 0003: Live snaps are processed by the warm moment job

- **Status:** Proposed.

## Decision

Phones upload to the `uploads` quarantine container; nothing in `uploads` is ever readable by a partner. The moment job, already running for that moment, claims the assets (`pending_upload -> processing`, conditional), decodes with a pixel cap, re-encodes without metadata, writes display and thumbnail renditions to `proofs`, deletes the originals. The media job does the same for chat snaps and as a backstop (it finds claimed assets and exits).

## Consequences

Partners only ever decode images our code re-encoded (T4, polyglots); EXIF is gone twice (client and server); AC-4.13 is reachable without an always-on worker.
