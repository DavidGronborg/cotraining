// The stats and recap calls (/v1/pacts/{pact_id}/stats, /v1/pacts/{pact_id}/weeks/{week_start}/recap): the pact's
// streak, XP and reliability, and one week's recap. Every call takes the access token as a bearer and is run through
// the session's `authed` (lib/auth/session.ts). Types come from @cotraining/contracts; nothing here hand-writes one.
//
// The contract types `streak_state` as a string, so `asPactStats` refuses a value outside the five the domain names
// (`STREAK_STATES`, services/api/cotraining/domain/streak.py): a state the app cannot draw is a shape error the screen
// shows with Retry, never a guess. Both reads answer 404 with one body for a missing pact, a non-member or (recap) a
// week with no row, and neither answers a 409 (services/api/cotraining/http/stats.py; docs/DECISIONS.md W7
// wp6-projections-stats-api). The recap endpoint returns an open week too: "reachable only for a closed week" is the
// screen's rule (features/recap/view.ts `isClosedWeek`).
import type { components } from '@cotraining/contracts';

import { STREAK_STATES, type StreakState } from '../../components/PactBand';
import { ApiError, isApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type PactStats = Omit<Schemas['PactStatsResponse'], 'streak_state'> & { streak_state: StreakState };
export type WeekRecap = Schemas['WeekRecapResponse'];
export type MemberRecap = Schemas['MemberRecapResponse'];
export type Forfeit = Schemas['ForfeitResponse'];
export type { StreakState };

type Fetch = typeof fetch;

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function isInt(v: unknown): v is number {
  return typeof v === 'number' && Number.isInteger(v);
}

/** True for one of the five states the app draws. */
export function isStreakState(v: unknown): v is StreakState {
  return typeof v === 'string' && (STREAK_STATES as readonly string[]).includes(v);
}

function isMemberStats(v: unknown): boolean {
  return isObject(v) && typeof v.user_id === 'string' && isInt(v.reliability) && Array.isArray(v.badges);
}

export function asPactStats(body: unknown): PactStats {
  if (
    !isObject(body) ||
    typeof body.pact_id !== 'string' ||
    !isInt(body.xp) ||
    !isInt(body.level) ||
    !isInt(body.streak) ||
    !isStreakState(body.streak_state) ||
    !(body.milestone === null || isInt(body.milestone)) ||
    !Array.isArray(body.badges) ||
    !Array.isArray(body.members) ||
    !body.members.every(isMemberStats)
  ) {
    throw new ApiError('shape', 'a stats answer had an unexpected body');
  }
  return body as unknown as PactStats;
}

function isMemberRecap(v: unknown): boolean {
  return (
    isObject(v) &&
    typeof v.user_id === 'string' &&
    (v.target === null || isInt(v.target)) &&
    isInt(v.verified) &&
    isInt(v.missed) &&
    isInt(v.reliability) &&
    (v.rescued === undefined || isInt(v.rescued))
  );
}

function isForfeit(v: unknown): boolean {
  return isObject(v) && typeof v.user_id === 'string' && (v.forfeit_text === null || typeof v.forfeit_text === 'string');
}

export function asWeekRecap(body: unknown): WeekRecap {
  if (
    !isObject(body) ||
    typeof body.week_start !== 'string' ||
    typeof body.status !== 'string' ||
    !isInt(body.xp) ||
    !(body.streak === null || isInt(body.streak)) ||
    !Array.isArray(body.members) ||
    !body.members.every(isMemberRecap) ||
    !Array.isArray(body.forfeits) ||
    !body.forfeits.every(isForfeit)
  ) {
    throw new ApiError('shape', 'a recap answer had an unexpected body');
  }
  return body as unknown as WeekRecap;
}

/** A member's rescued sessions: optional in the generated client (DECISIONS wp6 item 16), so absent reads as 0. */
export function rescuedOf(member: MemberRecap): number {
  return member.rescued ?? 0;
}

const pactPath = (pactId: string) => `/v1/pacts/${encodeURIComponent(pactId)}`;

/** The pact's stats, computed when read: XP, level, the streak and its state, badges and each member's reliability. */
export async function getPactStats(baseUrl: string, bearer: string, pactId: string, fetchImpl?: Fetch): Promise<PactStats> {
  return asPactStats(await requestJson(baseUrl, 'GET', `${pactPath(pactId)}/stats`, undefined, { fetchImpl, bearer }));
}

/** One week's recap by its Monday (`YYYY-MM-DD`): sessions per member, the streak after it, XP and forfeits. */
export async function getWeekRecap(
  baseUrl: string,
  bearer: string,
  pactId: string,
  weekStart: string,
  fetchImpl?: Fetch,
): Promise<WeekRecap> {
  const path = `${pactPath(pactId)}/weeks/${encodeURIComponent(weekStart)}/recap`;
  return asWeekRecap(await requestJson(baseUrl, 'GET', path, undefined, { fetchImpl, bearer }));
}

export type StatsErrorKind = 'network' | 'unavailable' | 'not-found' | 'shape' | 'other';

/** How a screen reads a stats or recap failure. There is no 409 on these reads. */
export function statsErrorKind(err: unknown): StatsErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.kind === 'unavailable' || err.status === 503) return 'unavailable';
  if (err.kind === 'shape') return 'shape';
  if (err.status === 404) return 'not-found';
  return 'other';
}
