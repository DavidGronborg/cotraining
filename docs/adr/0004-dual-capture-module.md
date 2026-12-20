Source: delivery/cotraining/design/TECH-SPEC.md section 3, ADR-04

# ADR 0004: Own Expo module for dual capture

- **Status:** Proposed; S-1 confirms or sends it back.

## Decision

`modules/dual-capture` exposes `capability()`, `open({preview})`, `setPreview(on)`, `capture() -> {front, back, mode}`, `close()`. It refuses to open unless the app is active (iOS `UIApplication.State.active`, Android lifecycle `RESUMED`), never runs in the background, writes only to the app cache directory (excluded from backup), and has no network code. A code-level check allows imports of it only from `features/capture/` (T17).

## Consequences

We maintain Swift and Kotlin; it is reviewed and pinned like a dependency (T14). Variant B's 3 s cue covers a cold open (S-3), so the preview can be off between moments without the client knowing when the next moment is.
