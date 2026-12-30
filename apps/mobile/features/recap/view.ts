// Screen 20's rules and its view of a recap, pure: no React, no API module, no clock.
//
// A week is closed once the server has settled it: `succeeded` or `failed` (services/api/cotraining/domain/pact_week.py
// `TERMINAL`). `planning` and `locked` are open, and so is any status the app does not know. The recap endpoint answers
// an open week too, so "reachable only for a closed week" (UX-SPEC 5 row 20) is this rule, applied by the screen
// before it asks for the recap (docs/DECISIONS.md W8 wp6-streak-recap-mobile decision 6).
//
// The recap's `streak` is the streak after the week, with no value before it, so the streak change is derived: a
// succeeded week reached its count, a failed week ended the streak (said neutrally, no blame). Forfeits carry the
// pact's forfeit text and never an amount (E6-4).
//
// What the recap may share (`recapShare`, W12b wp6-mobile-recap): each member's sessions counted of target, the
// streak change and the XP. Forfeit text and any snap never leave the app through it (D6, E6-5).
import { type Forfeit, type MemberRecap, rescuedOf, type WeekRecap } from '../../lib/api/stats';

const CLOSED: readonly string[] = ['succeeded', 'failed'];

/** True only for a week the server has settled. */
export function isClosedWeek(status: string | undefined): boolean {
  return status !== undefined && CLOSED.includes(status);
}

const DATE = /^(\d{4})-(\d{2})-(\d{2})$/;
const MONDAY = 1;

/** The route's week parameter as a real `YYYY-MM-DD` Monday, or null (so a non-date such as `synthetic-1` is null). */
export function parseWeekParam(raw: string | string[] | undefined): string | null {
  const value = Array.isArray(raw) ? raw[0] : raw;
  if (value === undefined) return null;
  const m = DATE.exec(value);
  if (m === null) return null;
  const [y, mo, d] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const at = new Date(Date.UTC(y, mo - 1, d));
  const real = at.getUTCFullYear() === y && at.getUTCMonth() === mo - 1 && at.getUTCDate() === d;
  return real && at.getUTCDay() === MONDAY ? value : null;
}

export type StreakChange = { kind: 'reached'; weeks: number } | { kind: 'ended' };

/** What the week did to the streak: reached its count, or ended it. */
export function streakChange(recap: WeekRecap): StreakChange {
  if (recap.status === 'succeeded') return { kind: 'reached', weeks: recap.streak ?? 0 };
  return { kind: 'ended' };
}

export type MemberLine = {
  userId: string;
  isMe: boolean;
  target: number | null;
  verified: number;
  /**
   * Verified plus rescued: what week close counts against the target (services/api/cotraining/app/checkin/tick.py),
   * the same sum as `weekProgress` (features/checkin/verdict.ts). Rework round 2, union F-m2.
   */
  counted: number;
  missed: number;
  rescued: number;
  reliability: number;
};

export type ForfeitLine = { id: string; debtorIsMe: boolean; text: string | null };

export type RecapView = { members: MemberLine[]; forfeits: ForfeitLine[]; xp: number; change: StreakChange };

function memberLine(m: MemberRecap, myId: string | undefined): MemberLine {
  const rescued = rescuedOf(m);
  return {
    userId: m.user_id,
    isMe: m.user_id === myId,
    target: m.target,
    verified: m.verified,
    counted: m.verified + rescued,
    missed: m.missed,
    rescued,
    reliability: m.reliability,
  };
}

function forfeitLine(f: Forfeit, myId: string | undefined): ForfeitLine {
  return { id: f.id, debtorIsMe: f.user_id === myId, text: f.forfeit_text };
}

/** The recap as the screen shows it: me first, then my partner; forfeits by who owes, with no amount. */
export function recapView(recap: WeekRecap, myId: string | undefined): RecapView {
  const members = recap.members.map((m) => memberLine(m, myId)).sort((a, b) => Number(b.isMe) - Number(a.isMe));
  return {
    members,
    forfeits: recap.forfeits.map((f) => forfeitLine(f, myId)),
    xp: recap.xp,
    change: streakChange(recap),
  };
}

export type ShareMember = { userId: string; isMe: boolean; counted: number; target: number | null };

export type RecapShare = { members: ShareMember[]; change: StreakChange; xp: number };

/** What the recap's share text may carry: sessions counted of target (me first), the streak change, XP; never forfeits. */
export function recapShare(view: RecapView): RecapShare {
  return {
    members: view.members.map((m) => ({ userId: m.userId, isMe: m.isMe, counted: m.counted, target: m.target })),
    change: view.change,
    xp: view.xp,
  };
}
