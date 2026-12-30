// Screen 17's snap area, pure: no React, no API module, no clock (slice wp8-verify-screen-static).
//
// The gap: main has no proof read contract. The session carries only `snap_count` and `missed_reason`
// (packages/contracts/openapi.json, SessionResponse), so the area is drawn from the count, and the slots of a set are
// passed in only by tests (synthetic, lib/testing/fixtures `snapSlot()`) until that read exists. No API type is
// invented here. Nothing here loads or captures an image (D6): the snap viewer, the 5-minute media URL and re-proof
// are the follow-ups behind the gate.
import type { PlannedSession } from '../../lib/api/planning';
import { SNAPS_PER_SESSION_MAX, SNAPS_PER_SESSION_MIN } from '../pact/rules';

/** Why one snap of a set was missed: a closed set of its own, apart from a session's `MISSED_REASONS` (VerdictLine). */
export const SNAP_MISSED_REASONS = ['window_expired', 'not_reached', 'capture_failed'] as const;
export type SnapMissedReason = (typeof SNAP_MISSED_REASONS)[number];

/** One slot of a snap set: a missed snap (with its reason when known) or a counted snap that cannot be shown yet. */
export type SnapSlot = { kind: 'missed'; reason: string | null } | { kind: 'unavailable' };

/** The snap area: no snaps at all (the manual path), or a set of slots and how many of them were missed. */
export type SnapArea =
  | { kind: 'empty'; count: number; min: number; max: number }
  | { kind: 'slots'; slots: readonly SnapSlot[]; missed: number };

/** The catalogue key of a missed snap's reason; an unknown or missing one reads as `other`. */
export function snapMissedReasonKey(reason: string | null): `verify.snaps.reason.${SnapMissedReason | 'other'}` {
  return (SNAP_MISSED_REASONS as readonly string[]).includes(reason ?? '')
    ? `verify.snaps.reason.${reason as SnapMissedReason}`
    : 'verify.snaps.reason.other';
}

/**
 * The area of a session. Given slots (synthetic, before the proof read lands), it is those slots. Otherwise a session
 * with no snap is the empty state, with the pact's snap range; a session with counted snaps has one slot per snap that
 * reads as not loadable, since no read for them exists yet.
 */
export function snapAreaOf(session: Pick<PlannedSession, 'snap_count'>, slots?: readonly SnapSlot[]): SnapArea {
  if (slots !== undefined && slots.length > 0) {
    return { kind: 'slots', slots, missed: slots.filter((s) => s.kind === 'missed').length };
  }
  if (session.snap_count <= 0) {
    return { kind: 'empty', count: 0, min: SNAPS_PER_SESSION_MIN, max: SNAPS_PER_SESSION_MAX };
  }
  const counted: SnapSlot[] = Array.from({ length: session.snap_count }, () => ({ kind: 'unavailable' }));
  return { kind: 'slots', slots: counted, missed: 0 };
}
