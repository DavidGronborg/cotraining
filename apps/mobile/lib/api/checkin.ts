// The manual check-in calls (/v1/sessions/{session_id}, cotraining-D8): read one session, start and end my own,
// and approve or dispute my partner's. Every call takes the access token as a bearer and is run through the
// session's `authed` (lib/auth/session.ts). Types come from @cotraining/contracts; nothing here hand-writes one.
//
// Refusals (docs/DECISIONS.md W7 check-in decisions, services/api/cotraining/http/checkin.py): 404 is one answer
// for a missing session and for one the caller may not see; 409 carries a stable code as its `detail`
// (`ApiError.code`), which `checkinErrorKind` returns so the screen can say it in plain words. Each call answers
// the session as it now stands, read by the same shape guard as the planning calls (`asSession`).
import type { components } from '@cotraining/contracts';

import { isApiError, requestJson } from './http';
import { asSession, type PlannedSession } from './planning';

type Fetch = typeof fetch;

const sessionPath = (sessionId: string) => `/v1/sessions/${encodeURIComponent(sessionId)}`;

/** One session of my pact, mine or my partner's (`GET /v1/sessions/{session_id}`). */
export async function getSession(baseUrl: string, bearer: string, sessionId: string, fetchImpl?: Fetch): Promise<PlannedSession> {
  return asSession(await requestJson(baseUrl, 'GET', sessionPath(sessionId), undefined, { fetchImpl, bearer }));
}

async function post(baseUrl: string, bearer: string, sessionId: string, action: string, body: unknown, fetchImpl?: Fetch) {
  return asSession(await requestJson(baseUrl, 'POST', `${sessionPath(sessionId)}/${action}`, body, { fetchImpl, bearer }));
}

/** Start my planned (or disputed, once) session by hand: it goes live with no camera (W7 check-in decision 3). */
export function startSession(baseUrl: string, bearer: string, sessionId: string, fetchImpl?: Fetch): Promise<PlannedSession> {
  return post(baseUrl, bearer, sessionId, 'start', undefined, fetchImpl);
}

/** The camera Start's body (W15a, AC-4.5, AC-9.5): the planned length and the consent sheet's version and locale. */
export type CameraStartBody = components['schemas']['StartBody'];

/**
 * Start my planned session with the camera (W12a, W15a): the server draws its snap moments and keeps them to itself,
 * and records the consent sheet's text version. The answer is the same session view; it never names a moment.
 * Without a consent version the server refuses `consent_required`. The manual `startSession` above stays bodyless.
 */
export function startCameraSession(
  baseUrl: string,
  bearer: string,
  sessionId: string,
  body: CameraStartBody,
  fetchImpl?: Fetch,
): Promise<PlannedSession> {
  return post(baseUrl, bearer, sessionId, 'start', body, fetchImpl);
}

/** End my live session: submitted with no photo, or missed below the minimum (W7 check-in decision 5). */
export function endSession(baseUrl: string, bearer: string, sessionId: string, fetchImpl?: Fetch): Promise<PlannedSession> {
  return post(baseUrl, bearer, sessionId, 'end', undefined, fetchImpl);
}

/** Approve my partner's submitted session. The owner is refused (`owner_cannot_verify`). */
export function approveSession(baseUrl: string, bearer: string, sessionId: string, fetchImpl?: Fetch): Promise<PlannedSession> {
  return post(baseUrl, bearer, sessionId, 'approve', undefined, fetchImpl);
}

/** Dispute my partner's submitted session with a reason (a blank one is `reason_required`). */
export function disputeSession(
  baseUrl: string,
  bearer: string,
  sessionId: string,
  reason: string,
  fetchImpl?: Fetch,
): Promise<PlannedSession> {
  const body: components['schemas']['DisputeBody'] = { reason };
  return post(baseUrl, bearer, sessionId, 'dispute', body, fetchImpl);
}

/** The 409 codes the check-in routes answer (cotraining.domain.state_machine refusals and the check-in checks). */
export const CHECKIN_CODES = [
  'illegal_transition',
  'terminal_state',
  'not_a_member',
  'too_early',
  'window_closed',
  'owner_cannot_verify',
  'reason_required',
  'reproof_limit_reached',
  'pact_not_active',
  'week_not_locked',
  'live_session',
  // The camera Start (W12a, W15a): no consent version, or a planned length the server will not draw in.
  'consent_required',
  'planned_minutes_out_of_range',
  'session_too_short',
] as const;
export type CheckinCode = (typeof CHECKIN_CODES)[number];

export type CheckinErrorKind = 'network' | 'unavailable' | 'not-found' | 'shape' | CheckinCode | 'conflict' | 'other';

/** How a screen reads a check-in refusal: a known 409 code by name, an unknown one as `conflict`. */
export function checkinErrorKind(err: unknown): CheckinErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.kind === 'unavailable' || err.status === 503) return 'unavailable';
  if (err.kind === 'shape') return 'shape';
  if (err.status === 404) return 'not-found';
  if (err.status === 409) {
    return (CHECKIN_CODES as readonly string[]).includes(err.code ?? '') ? (err.code as CheckinCode) : 'conflict';
  }
  return 'other';
}
