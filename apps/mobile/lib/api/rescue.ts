// The rescue claim on the manual path (`POST /v1/sessions/{session_id}/rescue`, cotraining-D8; SPEC AC-5.5, AC-5.6).
// The partner of a member who missed a session claims its rescue: the answer is the new rescue session, the caller's,
// `due` at once on the claim's local day, with `rescue_of` naming the missed session
// (packages/contracts/src/schema.d.ts `rescueSession`; services/api/cotraining/app/checkin/rescue.py `rescue_record`).
// The rescue row then runs through the landed check-in calls (lib/api/checkin.ts) by its own id.
//
// Refusals (rescue.py `claim_refusal`, in this order): the owner of the miss never rescues it (`owner_cannot_rescue`);
// only a missed session that is not itself a rescue (`not_rescuable`); one rescue per miss (`already_rescued`); the
// week's allowance (`no_rescue_available`) and the window (`window_closed`); and a pact that is not active
// (`pact_not_active`). A 404 is one answer for a missing session and for one the caller may not see. The codes live
// in their own list, not in `CHECKIN_CODES`, so the check-in's refusal keys stay as they are.
import { isApiError, requestJson } from './http';
import { asSession, type PlannedSession } from './planning';

type Fetch = typeof fetch;

/** Claim the rescue of my partner's missed session; the answer is my new rescue session. */
export async function rescueSession(baseUrl: string, bearer: string, sessionId: string, fetchImpl?: Fetch): Promise<PlannedSession> {
  const path = `/v1/sessions/${encodeURIComponent(sessionId)}/rescue`;
  return asSession(await requestJson(baseUrl, 'POST', path, undefined, { fetchImpl, bearer }));
}

/** The 409 codes the rescue route answers. */
export const RESCUE_CODES = [
  'owner_cannot_rescue',
  'not_rescuable',
  'already_rescued',
  'no_rescue_available',
  'window_closed',
  'pact_not_active',
] as const;
export type RescueCode = (typeof RESCUE_CODES)[number];

export type RescueErrorKind = 'network' | 'unavailable' | 'not-found' | 'shape' | RescueCode | 'conflict' | 'other';

/** How a screen reads a rescue refusal: a known 409 code by name, an unknown one as `conflict`. */
export function rescueErrorKind(err: unknown): RescueErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.kind === 'unavailable' || err.status === 503) return 'unavailable';
  if (err.kind === 'shape') return 'shape';
  if (err.status === 404) return 'not-found';
  if (err.status === 409) {
    return (RESCUE_CODES as readonly string[]).includes(err.code ?? '') ? (err.code as RescueCode) : 'conflict';
  }
  return 'other';
}
