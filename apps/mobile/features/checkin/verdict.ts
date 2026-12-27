// The check-in's rules, pure: no React, no API module, no clock. `now` and `myId` arrive as arguments, so every rule
// is tested with fixed instants. The server holds every rule (docs/DECISIONS.md W7 check-in decisions); these only
// keep the screens from offering what it would refuse, and say which state a session is in.
//
// The contract has no verdict field: the shown state is read from `status` and `verdict_source` (W7 check-in-mobile
// decision 3). `due` reads as planned (check-in decision 3: the app never sees it, but the type allows it), and any
// status or source the app does not know reads as `unknown`, which the screens say in words, never a blank.
//
// Approve and Dispute are offered only through `canVerify`: never to the session's owner, never without my profile
// (AC-5.1). A dispute is sent only through `canSendDispute`: never with a blank reason.
import type { MemberPlan, PlannedSession, Week } from '../../lib/api/planning';
import { localDayOf, localToInstant } from '../plan/week';
import { DISPUTE_REASON_MAX_CHARS, REPROOF_LIMIT, VERIFY_TIMEOUT_HOURS } from './rules';

export const VERDICTS = [
  'planned',
  'running',
  'submitted',
  'approved',
  'auto-approved',
  'disputed',
  'missed',
  'rescued',
  'unknown',
] as const;
export type Verdict = (typeof VERDICTS)[number];

const MINUTE_MS = 60_000;
const HOUR_MS = 3_600_000;
const DAY_MS = 86_400_000;
const DAYS_IN_WEEK = 7;

/** The state a session shows, from its status and who verified it. */
export function verdictOf(session: Pick<PlannedSession, 'status' | 'verdict_source'>): Verdict {
  switch (session.status) {
    case 'planned':
    case 'due':
      return 'planned';
    case 'live':
      return 'running';
    case 'submitted':
      return 'submitted';
    case 'verified':
      if (session.verdict_source === 'partner') return 'approved';
      if (session.verdict_source === 'auto') return 'auto-approved';
      return 'unknown';
    case 'disputed':
      return 'disputed';
    case 'missed':
      return 'missed';
    case 'rescued':
      return 'rescued';
    default:
      return 'unknown';
  }
}

/** Whole minutes between start and end; null until both are known. */
export function minutesOf(session: Pick<PlannedSession, 'started_at' | 'ended_at'>): number | null {
  if (session.started_at == null || session.ended_at == null) return null;
  const ms = Date.parse(session.ended_at) - Date.parse(session.started_at);
  return Number.isNaN(ms) ? null : Math.max(0, Math.floor(ms / MINUTE_MS));
}

/** Whole minutes since a live session started, at `now`. */
export function elapsedMinutes(session: Pick<PlannedSession, 'started_at'>, now: number): number {
  if (session.started_at == null) return 0;
  return Math.max(0, Math.floor((now - Date.parse(session.started_at)) / MINUTE_MS));
}

function addDays(dateIso: string, days: number): string {
  const [y, m, d] = dateIso.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d) + days * DAY_MS).toISOString().slice(0, 10);
}

/** The day end of a session: the next local midnight after its slot's day in the pact's zone (check-in decision 7). */
export function dayEndOf(session: Pick<PlannedSession, 'slot_start_at'>, tz: string): number {
  return Date.parse(localToInstant(addDays(localDayOf(session.slot_start_at, tz), 1), 0, tz));
}

/** Where a live session ends by itself: its start plus the longest session (check-in decision 5). */
export function autoEndAt(session: Pick<PlannedSession, 'started_at'>, maxHours: number): string | null {
  if (session.started_at == null) return null;
  return new Date(Date.parse(session.started_at) + maxHours * HOUR_MS).toISOString();
}

/** Whether I may start this session now: mine, a locked week, from the slot until the day end. */
export function canStart(session: PlannedSession, myId: string | undefined, weekStatus: string, now: number, tz: string): boolean {
  if (myId === undefined || session.user_id !== myId || weekStatus !== 'locked') return false;
  const startable =
    session.status === 'planned' ||
    session.status === 'due' ||
    (session.status === 'disputed' && session.reproof_count < REPROOF_LIMIT);
  return startable && now >= Date.parse(session.slot_start_at) && now < dayEndOf(session, tz);
}

/** Whether my session is waiting for its slot: planned, mine, and the slot has not started. */
export function isBeforeSlot(session: PlannedSession, myId: string | undefined, now: number): boolean {
  return (
    myId !== undefined &&
    session.user_id === myId &&
    (session.status === 'planned' || session.status === 'due') &&
    now < Date.parse(session.slot_start_at)
  );
}

/** Whether I may end this session: mine and live. */
export function canEnd(session: PlannedSession, myId: string | undefined): boolean {
  return myId !== undefined && session.user_id === myId && session.status === 'live';
}

/** When a submitted session approves itself: its end plus the verdict window; null until it has ended. */
export function autoApproveAt(session: Pick<PlannedSession, 'ended_at'>): string | null {
  if (session.ended_at == null) return null;
  return new Date(Date.parse(session.ended_at) + VERIFY_TIMEOUT_HOURS * HOUR_MS).toISOString();
}

/**
 * Whether I may approve or dispute this session: my profile is read, the session is my partner's (never my own),
 * it is submitted, and its verdict window is open.
 */
export function canVerify(session: PlannedSession, myId: string | undefined, now: number): boolean {
  if (myId === undefined || session.user_id === myId || session.status !== 'submitted') return false;
  const closes = autoApproveAt(session);
  return closes === null || now < Date.parse(closes);
}

/** Whether a dispute may be sent with this reason: not blank, and no longer than the API takes. */
export function canSendDispute(reason: string): boolean {
  return reason.trim().length > 0 && reason.length <= DISPUTE_REASON_MAX_CHARS;
}

export type Progress = { verified: number; waiting: number; target: number | null };

/**
 * A member's week against the target, counted as week close counts it: verified sessions plus rescued ones (a missed
 * session whose rescue row was verified; docs/DECISIONS.md W7 wp5-rescue-api decision 8, W8 wp5-rescue-mobile). The
 * rescue row itself is the rescuer's and never in `plan.sessions`, so nothing counts twice. Submitted sessions wait,
 * and so does a submitted rescue row (from the week's `rescues`) of one of this member's missed sessions: its verdict
 * would make the miss rescued (rework round 2, F-m4).
 */
export function weekProgress(
  plan: Pick<MemberPlan, 'sessions' | 'weekly_target'>,
  rescues: readonly PlannedSession[] = [],
): Progress {
  const missed = new Set(plan.sessions.filter((s) => s.status === 'missed').map((s) => s.id));
  const rescueWaiting = rescues.filter((r) => r.status === 'submitted' && r.rescue_of != null && missed.has(r.rescue_of));
  return {
    verified: plan.sessions.filter((s) => s.status === 'verified' || s.status === 'rescued').length,
    waiting: plan.sessions.filter((s) => s.status === 'submitted').length + rescueWaiting.length,
    target: plan.weekly_target,
  };
}

/**
 * My partner's sessions across the given weeks that I may still verify (`canVerify`: submitted and the verdict window
 * open at `now`), the oldest end first, each once. A session past its window is not listed, even while it still reads
 * `submitted` because no tick has run (round-2 review, RT2): Today never offers a Verify key that opens no action.
 * My partner's rescue rows count too: they live in `week.rescues`, never in `plan.sessions` (wp5-rescue-mobile), and
 * the missed member approves or disputes them like any other session.
 */
export function pendingForMe(weeks: readonly (Week | undefined)[], myId: string | undefined, now: number): PlannedSession[] {
  if (myId === undefined) return [];
  const byId = new Map<string, PlannedSession>();
  for (const w of weeks) {
    for (const plan of w?.plans ?? []) {
      if (plan.user_id === myId) continue;
      for (const s of plan.sessions) {
        if (canVerify(s, myId, now)) byId.set(s.id, s);
      }
    }
    for (const s of w?.rescues ?? []) {
      if (s.user_id !== myId && canVerify(s, myId, now)) byId.set(s.id, s);
    }
  }
  const at = (s: PlannedSession) => Date.parse(s.ended_at ?? s.slot_start_at);
  return [...byId.values()].sort((a, b) => at(a) - at(b));
}

/**
 * My live session in one week, if any. Today reads it from the week before as well as this one: a session started
 * late on Sunday is still live after midnight, when this week has rolled over (round-2 review, RT1).
 */
export function myLiveSession(week: Week | undefined, myId: string | undefined): PlannedSession | undefined {
  if (myId === undefined) return undefined;
  return week?.plans.find((p) => p.user_id === myId)?.sessions.find((s) => s.user_id === myId && s.status === 'live');
}

/** The Monday of the week before. */
export function previousWeekStart(weekStart: string): string {
  return addDays(weekStart, -DAYS_IN_WEEK);
}
