// The rescue's rules on the manual path, pure: no React, no API module, no clock. `myId` and the weeks arrive as
// arguments, so every rule is tested with fixed data. The server holds every rule (services/api/cotraining/app/
// checkin/rescue.py, docs/DECISIONS.md W7 decisions, slice wp5-rescue-api); these only keep the screens from
// offering a claim it would refuse, and say which state a missed session's rescue is in.
//
// A rescue row is a session of the rescuer with `rescue_of` naming the missed session. It lives in the missed
// session's week, in `week.rescues`, never in `plan.sessions` (W7 rescue-api decision 1). The week's allowance is
// `RESCUES_PER_WEEK` rows, whoever claimed them, and a claim consumes it whatever then happens to the row (decision
// 3). Only the missed member's partner may claim (decision 4): the owner of the miss reads the offer, never takes it.
// The contract carries no miss time, so the app cannot hide an offer past its window: the server refuses it
// (`window_closed`) and the screen says so in plain words (docs/DECISIONS.md W8 decisions, slice wp5-rescue-mobile).
import type { PlannedSession, Week } from '../../lib/api/planning';
import { RESCUES_PER_WEEK } from './rules';

/**
 * The state of a session's rescue, as one member sees it:
 * `not-rescuable` (not a miss, itself a rescue row, or its week no longer locked), `accepted` (a rescue row for it exists), `no-rescues-left`
 * (the week's allowance is used), `own` (my own miss: my partner may rescue it, I may not), `offered` (my partner's
 * miss, open to my claim).
 */
export type RescueOffer = 'not-rescuable' | 'own' | 'offered' | 'no-rescues-left' | 'accepted';

/** The rows of a week's rescues; the field is optional in the contract (the server always sends it). */
function rescuesOf(week: Week | undefined): PlannedSession[] {
  return week?.rescues ?? [];
}

/** The rescue row of a missed session in its week, if one was claimed. */
export function rescueOf(week: Week | undefined, missedId: string): PlannedSession | undefined {
  return rescuesOf(week).find((r) => r.rescue_of === missedId);
}

/** How many of the week's rescues are used: every rescue row counts, whatever became of it. */
export function rescuesUsed(week: Week | undefined): number {
  return rescuesOf(week).length;
}

/** Whether a session may ever be rescued: a planned session that was missed (or since rescued), not a rescue row. */
export function isRescueCandidate(session: Pick<PlannedSession, 'status' | 'rescue_of'>): boolean {
  return (session.status === 'missed' || session.status === 'rescued') && session.rescue_of == null;
}

/** The rescue state of `session` in its `week`, for me. */
export function rescueOfferFor(session: PlannedSession, week: Week, myId: string | undefined): RescueOffer {
  if (!isRescueCandidate(session)) return 'not-rescuable';
  if (rescueOf(week, session.id) !== undefined) return 'accepted';
  if (session.status !== 'missed') return 'not-rescuable';
  // A week that is no longer locked has closed (or is still planning): close waits out every open rescue window of an
  // unrescued miss while the week has a rescue left (W7 rescue-api decision 8), so any claim now is refused. Nothing
  // is offered (rework round 2, F-M1).
  if (week.status !== 'locked') return 'not-rescuable';
  if (rescuesUsed(week) >= RESCUES_PER_WEEK) return 'no-rescues-left';
  if (myId === undefined || session.user_id === myId) return 'own';
  return 'offered';
}

/** A rescue row with the week it lives in (the check-in panel needs the week's status). */
export type RescueRow = { session: PlannedSession; week: Week };

/** My own rescue rows across the given weeks, each once, the oldest claim first. */
export function myRescueRows(weeks: readonly (Week | undefined)[], myId: string | undefined): RescueRow[] {
  if (myId === undefined) return [];
  const byId = new Map<string, RescueRow>();
  for (const week of weeks) {
    if (week === undefined) continue;
    for (const s of rescuesOf(week)) {
      if (s.user_id === myId && !byId.has(s.id)) byId.set(s.id, { session: s, week });
    }
  }
  return [...byId.values()].sort((a, b) => Date.parse(a.session.slot_start_at) - Date.parse(b.session.slot_start_at));
}

/** Whether a rescue row still needs its rescuer or a verdict: not yet verified or missed. */
export function isOpenRescue(session: Pick<PlannedSession, 'status'>): boolean {
  return ['planned', 'due', 'live', 'submitted', 'disputed'].includes(session.status);
}

/** Whether the rescuer is still to run the rescue row: not yet submitted (planned, due or live). */
export function isRescueUnderWay(session: Pick<PlannedSession, 'status'>): boolean {
  return ['planned', 'due', 'live'].includes(session.status);
}

/** My partner's misses across the given weeks that are open to my claim (`offered`), the oldest slot first, each once. */
export function openOffersForMe(weeks: readonly (Week | undefined)[], myId: string | undefined): PlannedSession[] {
  if (myId === undefined) return [];
  const byId = new Map<string, PlannedSession>();
  for (const week of weeks) {
    if (week === undefined) continue;
    for (const plan of week.plans) {
      if (plan.user_id === myId) continue;
      for (const s of plan.sessions) {
        if (rescueOfferFor(s, week, myId) === 'offered' && !byId.has(s.id)) byId.set(s.id, s);
      }
    }
  }
  return [...byId.values()].sort((a, b) => Date.parse(a.slot_start_at) - Date.parse(b.slot_start_at));
}
