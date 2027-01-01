// The live client's timing (W16b, wp4-mobile-live-client), pure. A lost socket reconnects after a jittered, capped
// backoff (PATTERNS 10, "reconnect with jittered backoff, then resync"); a ready socket sends a `ping` every
// `ws_heartbeat_seconds` (25, services/api/cotraining/settings.py), so the server's idle close (4408 after 75 s)
// never fires on a healthy socket and the client stays far below 20 frames per 10 s. The screen says "Reconnecting"
// only once a reconnect has lasted 5 s (UX-SPEC 6 row 9: a lost socket reconnects silently and resyncs).

export const HEARTBEAT_MS = 25_000;
export const RECONNECTING_NOTICE_MS = 5_000;
/** A `pong` later than this after its `ping` means a half-open socket: the client drops it and reconnects. */
export const PONG_TIMEOUT_MS = 10_000;
export const BACKOFF_BASE_MS = 1_000;
export const BACKOFF_CAP_MS = 30_000;
export const BACKOFF_FLOOR_MS = 500;

/** Full jitter over `min(cap, base * 2^attempt)`, never below the floor. `random` is in [0, 1). */
export function backoffMs(attempt: number, random: () => number): number {
  const ceiling = Math.min(BACKOFF_CAP_MS, BACKOFF_BASE_MS * 2 ** Math.max(0, attempt));
  return Math.min(BACKOFF_CAP_MS, Math.max(BACKOFF_FLOOR_MS, Math.floor(random() * ceiling)));
}
