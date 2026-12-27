// The planning calls (/v1/pacts/{pact_id}/weeks, /v1/sessions/{session_id}): plan a pact week, read it, and
// ask for or answer a reschedule. Every call takes the access token as a bearer and is run through the
// session's `authed` (lib/auth/session.ts). Types come from @cotraining/contracts; nothing here hand-writes one.
//
// Refusals (docs/DECISIONS.md W6 decisions 5 and 7, services/api/cotraining/http/planning.py): 404 is one answer
// for a missing pact, week or session and for one the caller may not see; 409 carries a stable code as its
// `detail` (`ApiError.code`), which `planningErrorKind` returns so the screen can say it in plain words.
import type { components } from '@cotraining/contracts';

import { ApiError, isApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type Week = Schemas['WeekResponse'];
export type MemberPlan = Schemas['MemberPlanResponse'];
export type PlannedSession = Schemas['SessionResponse'];
export type Reschedule = Schemas['RescheduleResponse'];
export type Slot = Schemas['SlotRequest'];

type Fetch = typeof fetch;

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function isSession(v: unknown): boolean {
  return isObject(v) && typeof v.id === 'string' && typeof v.slot_start_at === 'string' && typeof v.user_id === 'string';
}

function isPlan(v: unknown): boolean {
  return isObject(v) && typeof v.user_id === 'string' && Array.isArray(v.sessions) && v.sessions.every(isSession);
}

export function asWeek(body: unknown): Week {
  if (
    !isObject(body) ||
    typeof body.week_start !== 'string' ||
    typeof body.status !== 'string' ||
    !Array.isArray(body.plans) ||
    !body.plans.every(isPlan)
  ) {
    throw new ApiError('shape', 'a week answer had an unexpected body');
  }
  return body as unknown as Week;
}

export function asSession(body: unknown): PlannedSession {
  if (!isSession(body)) throw new ApiError('shape', 'a session answer had an unexpected body');
  return body as PlannedSession;
}

const weeksPath = (pactId: string) => `/v1/pacts/${encodeURIComponent(pactId)}/weeks`;
const sessionPath = (sessionId: string) => `/v1/sessions/${encodeURIComponent(sessionId)}`;

/** The pact's current week: its first week until it starts, then the week holding now. */
export async function getCurrentWeek(baseUrl: string, bearer: string, pactId: string, fetchImpl?: Fetch): Promise<Week> {
  return asWeek(await requestJson(baseUrl, 'GET', `${weeksPath(pactId)}/current`, undefined, { fetchImpl, bearer }));
}

/** The week starting on the local Monday `weekStart` (`YYYY-MM-DD`); 404 when it is outside the pact. */
export async function getWeek(
  baseUrl: string,
  bearer: string,
  pactId: string,
  weekStart: string,
  fetchImpl?: Fetch,
): Promise<Week> {
  const path = `${weeksPath(pactId)}/${encodeURIComponent(weekStart)}`;
  return asWeek(await requestJson(baseUrl, 'GET', path, undefined, { fetchImpl, bearer }));
}

/** Set or replace the member's whole plan of a week: exactly the weekly target of slots (W6 decision 6). */
export async function putWeekPlan(
  baseUrl: string,
  bearer: string,
  pactId: string,
  weekStart: string,
  slots: Slot[],
  fetchImpl?: Fetch,
): Promise<Week> {
  const path = `${weeksPath(pactId)}/${encodeURIComponent(weekStart)}/plan`;
  const body: Schemas['PlanRequest'] = { slots };
  return asWeek(await requestJson(baseUrl, 'PUT', path, body, { fetchImpl, bearer }));
}

/** Ask the partner to move one of my planned sessions of a locked week (AC-3.4). */
export async function requestReschedule(
  baseUrl: string,
  bearer: string,
  sessionId: string,
  newStartAt: string,
  fetchImpl?: Fetch,
): Promise<PlannedSession> {
  const body: Schemas['RescheduleBody'] = { new_start_at: newStartAt };
  return asSession(await requestJson(baseUrl, 'POST', `${sessionPath(sessionId)}/reschedule`, body, { fetchImpl, bearer }));
}

/** Approve or decline the partner's pending request on their session. */
export async function respondReschedule(
  baseUrl: string,
  bearer: string,
  sessionId: string,
  approve: boolean,
  fetchImpl?: Fetch,
): Promise<PlannedSession> {
  const body: Schemas['RescheduleAnswer'] = { approve };
  const path = `${sessionPath(sessionId)}/reschedule/respond`;
  return asSession(await requestJson(baseUrl, 'POST', path, body, { fetchImpl, bearer }));
}

/** The 409 codes the planning routes answer (cotraining.app.planning.model.PlanningCode, W6 decision 7). */
export const PLANNING_CODES = [
  'count_mismatch',
  'start_in_past',
  'outside_week',
  'two_on_one_day',
  'slot_started',
  'quota_exhausted',
  'new_in_past',
  'new_outside_week',
  'pact_not_active',
  'week_outside_pact',
  'too_late',
  'week_not_locked',
  'session_not_planned',
  'not_session_owner',
  'not_partner',
  'reschedule_pending',
  'no_pending_request',
  'already_answered',
  'window_closed',
] as const;
export type PlanningCode = (typeof PLANNING_CODES)[number];

export type PlanningErrorKind = 'network' | 'unavailable' | 'not-found' | 'shape' | PlanningCode | 'conflict' | 'other';

/** How a screen reads a planning refusal: a known 409 code by name, an unknown one as `conflict`. */
export function planningErrorKind(err: unknown): PlanningErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.kind === 'unavailable' || err.status === 503) return 'unavailable';
  if (err.kind === 'shape') return 'shape';
  if (err.status === 404) return 'not-found';
  if (err.status === 409) {
    return (PLANNING_CODES as readonly string[]).includes(err.code ?? '') ? (err.code as PlanningCode) : 'conflict';
  }
  return 'other';
}
