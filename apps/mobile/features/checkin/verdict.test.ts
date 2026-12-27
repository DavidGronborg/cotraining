// The check-in's pure rules. Holds the pure halves of both negative controls: `canVerify` is false on my own
// session (the owner never verifies, AC-5.1), and `canSendDispute` is false for a blank reason.
import { memberPlan, session, USER_A, USER_B, week } from '../../lib/testing/fixtures';
import { DISPUTE_REASON_MAX_CHARS, VERIFY_TIMEOUT_HOURS } from './rules';
import {
  autoApproveAt,
  autoEndAt,
  canEnd,
  canSendDispute,
  canStart,
  canVerify,
  dayEndOf,
  elapsedMinutes,
  isBeforeSlot,
  minutesOf,
  myLiveSession,
  pendingForMe,
  previousWeekStart,
  verdictOf,
  weekProgress,
} from './verdict';

const TZ = 'Europe/Copenhagen';
const HOUR = 3_600_000;
const SLOT = '2027-03-23T07:00:00Z';
const at = (iso: string) => Date.parse(iso);

describe('verdictOf', () => {
  it.each([
    ['planned', null, 'planned'],
    ['due', null, 'planned'],
    ['live', null, 'running'],
    ['submitted', null, 'submitted'],
    ['verified', 'partner', 'approved'],
    ['verified', 'auto', 'auto-approved'],
    ['verified', null, 'unknown'],
    ['verified', 'someone', 'unknown'],
    ['disputed', null, 'disputed'],
    ['missed', null, 'missed'],
    ['rescued', null, 'rescued'],
    ['something_new', null, 'unknown'],
  ])('%s with source %s reads %s', (status, source, verdict) => {
    expect(verdictOf({ status, verdict_source: source })).toBe(verdict);
  });
});

describe('minutes', () => {
  it('counts whole minutes between start and end', () => {
    expect(minutesOf({ started_at: '2027-03-23T07:00:00Z', ended_at: '2027-03-23T07:45:59Z' })).toBe(45);
  });

  it('is null until both ends are known', () => {
    expect(minutesOf({ started_at: '2027-03-23T07:00:00Z', ended_at: null })).toBeNull();
    expect(minutesOf({ started_at: null, ended_at: null })).toBeNull();
  });

  it('counts the minutes running so far', () => {
    expect(elapsedMinutes({ started_at: '2027-03-23T07:00:00Z' }, at('2027-03-23T07:14:59Z'))).toBe(14);
    expect(elapsedMinutes({ started_at: null }, at('2027-03-23T07:14:59Z'))).toBe(0);
  });

  it('a live session ends by itself after the longest session', () => {
    expect(autoEndAt({ started_at: '2027-03-23T07:00:00Z' }, 4)).toBe('2027-03-23T11:00:00.000Z');
    expect(autoEndAt({ started_at: null }, 4)).toBeNull();
  });
});

describe('dayEndOf: the next local midnight in the pact zone', () => {
  it('in winter time', () => {
    expect(new Date(dayEndOf({ slot_start_at: SLOT }, TZ)).toISOString()).toBe('2027-03-23T23:00:00.000Z');
  });

  it('across the 2027-03-28 change to summer time', () => {
    expect(new Date(dayEndOf({ slot_start_at: '2027-03-27T08:00:00Z' }, TZ)).toISOString()).toBe('2027-03-27T23:00:00.000Z');
    expect(new Date(dayEndOf({ slot_start_at: '2027-03-28T08:00:00Z' }, TZ)).toISOString()).toBe('2027-03-28T22:00:00.000Z');
  });
});

describe('canStart', () => {
  const mine = session({ slot_start_at: SLOT });

  it('from the slot start until the day end, on my session of a locked week', () => {
    expect(canStart(mine, USER_A, 'locked', at(SLOT), TZ)).toBe(true);
    expect(canStart(mine, USER_A, 'locked', at('2027-03-23T22:59:59Z'), TZ)).toBe(true);
  });

  it('not before the slot, nor at the day end', () => {
    expect(canStart(mine, USER_A, 'locked', at(SLOT) - 1, TZ)).toBe(false);
    expect(canStart(mine, USER_A, 'locked', at('2027-03-23T23:00:00Z'), TZ)).toBe(false);
  });

  it('not in a planning or settled week, not without my profile, never on my partner’s session', () => {
    expect(canStart(mine, USER_A, 'planning', at(SLOT), TZ)).toBe(false);
    expect(canStart(mine, USER_A, 'succeeded', at(SLOT), TZ)).toBe(false);
    expect(canStart(mine, undefined, 'locked', at(SLOT), TZ)).toBe(false);
    expect(canStart(session({ user_id: USER_B }), USER_A, 'locked', at(SLOT), TZ)).toBe(false);
  });

  it('a disputed session once more (one re-proof), never twice', () => {
    expect(canStart(session({ status: 'disputed', reproof_count: 0 }), USER_A, 'locked', at(SLOT), TZ)).toBe(true);
    expect(canStart(session({ status: 'disputed', reproof_count: 1 }), USER_A, 'locked', at(SLOT), TZ)).toBe(false);
  });

  it.each(['live', 'submitted', 'verified', 'missed'])('never a %s session', (status) => {
    expect(canStart(session({ status }), USER_A, 'locked', at(SLOT), TZ)).toBe(false);
  });

  it('a planned session before its slot is waiting for it', () => {
    expect(isBeforeSlot(mine, USER_A, at(SLOT) - 1)).toBe(true);
    expect(isBeforeSlot(mine, USER_A, at(SLOT))).toBe(false);
    expect(isBeforeSlot(session({ user_id: USER_B }), USER_A, at(SLOT) - 1)).toBe(false);
  });
});

describe('canEnd', () => {
  it('only my live session', () => {
    expect(canEnd(session({ status: 'live' }), USER_A)).toBe(true);
    expect(canEnd(session({ status: 'live', user_id: USER_B }), USER_A)).toBe(false);
    expect(canEnd(session({ status: 'submitted' }), USER_A)).toBe(false);
    expect(canEnd(session({ status: 'live' }), undefined)).toBe(false);
  });
});

describe('canVerify: never the owner (negative control 1, pure half)', () => {
  const ended = '2027-03-23T08:00:00Z';
  const theirs = session({ user_id: USER_B, status: 'submitted', started_at: SLOT, ended_at: ended });

  it("is true for my partner's submitted session inside the window", () => {
    expect(canVerify(theirs, USER_A, at(ended))).toBe(true);
  });

  it('is false on my own session', () => {
    expect(canVerify({ ...theirs, user_id: USER_A }, USER_A, at(ended))).toBe(false);
  });

  it('is false without my profile', () => {
    expect(canVerify(theirs, undefined, at(ended))).toBe(false);
  });

  it('is false once the window has closed', () => {
    expect(canVerify(theirs, USER_A, at(ended) + VERIFY_TIMEOUT_HOURS * HOUR)).toBe(false);
    expect(autoApproveAt(theirs)).toBe('2027-03-24T08:00:00.000Z');
  });

  it.each(['live', 'verified', 'disputed', 'missed'])('is false on a %s session', (status) => {
    expect(canVerify({ ...theirs, status }, USER_A, at(ended))).toBe(false);
  });
});

describe('canSendDispute: a reason is required (negative control 2, pure half)', () => {
  it.each(['', '   ', '\n\t'])('is false for a blank reason %j', (reason) => {
    expect(canSendDispute(reason)).toBe(false);
  });

  it('is true for one character and for the longest reason, false above it', () => {
    expect(canSendDispute('x')).toBe(true);
    expect(canSendDispute('x'.repeat(DISPUTE_REASON_MAX_CHARS))).toBe(true);
    expect(canSendDispute('x'.repeat(DISPUTE_REASON_MAX_CHARS + 1))).toBe(false);
  });
});

describe('weekProgress', () => {
  it('counts only verified sessions against the target, and submitted ones as waiting', () => {
    const plan = memberPlan({
      weekly_target: 3,
      sessions: [
        session({ status: 'verified', verdict_source: 'partner' }),
        session({ status: 'verified', verdict_source: 'auto' }),
        session({ status: 'submitted' }),
        session({ status: 'missed' }),
      ],
    });
    expect(weekProgress(plan)).toEqual({ verified: 2, waiting: 1, target: 3 });
  });

  // W7d union review F-m1 (negative control): week close counts own verified plus own rescued, and so does progress.
  it('counts a rescued session as week close does: verified plus rescued', () => {
    const plan = memberPlan({
      weekly_target: 3,
      sessions: [
        session({ status: 'verified', verdict_source: 'partner' }),
        session({ status: 'rescued', missed_reason: 'day_ended' }),
        session({ status: 'submitted' }),
      ],
    });
    expect(weekProgress(plan)).toEqual({ verified: 2, waiting: 1, target: 3 });
  });

  // Rework round 2, F-m4: a submitted rescue row of my miss waits for my verdict, and the waiting count says so.
  it('counts a submitted rescue of a missed session as waiting, only for the member whose miss it rescues', () => {
    const mine = memberPlan({ weekly_target: 3, sessions: [session({ id: 'synthetic-missed-1', status: 'missed' })] });
    const theirs = memberPlan({ user_id: USER_B, weekly_target: 3, sessions: [] });
    const rescues = [session({ id: 'synthetic-rescue-1', user_id: USER_B, status: 'submitted', rescue_of: 'synthetic-missed-1' })];
    expect(weekProgress(mine, rescues)).toEqual({ verified: 0, waiting: 1, target: 3 });
    expect(weekProgress(theirs, rescues)).toEqual({ verified: 0, waiting: 0, target: 3 });
    expect(weekProgress(mine)).toEqual({ verified: 0, waiting: 0, target: 3 });
  });

  it.each(['due', 'live', 'verified', 'missed', 'disputed'] as const)('a %s rescue row does not wait', (status) => {
    const mine = memberPlan({ weekly_target: 3, sessions: [session({ id: 'synthetic-missed-1', status: 'missed' })] });
    const rescues = [session({ id: 'synthetic-rescue-1', user_id: USER_B, status, rescue_of: 'synthetic-missed-1' })];
    expect(weekProgress(mine, rescues).waiting).toBe(0);
  });

  it('never counts the rescue row: it is the rescuer’s and lives in week.rescues, not in plan.sessions', () => {
    const mine = memberPlan({ weekly_target: 3, sessions: [session({ id: 'synthetic-missed-1', status: 'missed' })] });
    const theirs = memberPlan({ user_id: USER_B, weekly_target: 3, sessions: [] });
    const w = week({
      status: 'locked',
      plans: [mine, theirs],
      rescues: [session({ id: 'synthetic-rescue-1', user_id: USER_B, status: 'verified', rescue_of: 'synthetic-missed-1' })],
    });
    expect(w.plans.map((p) => weekProgress(p, w.rescues))).toEqual([
      { verified: 0, waiting: 0, target: 3 },
      { verified: 0, waiting: 0, target: 3 },
    ]);
  });
});

describe('pendingForMe', () => {
  const sub = (id: string, user: string, endedAt: string) =>
    session({ id, user_id: user, status: 'submitted', started_at: SLOT, ended_at: endedAt });

  it("lists my partner's submitted sessions, oldest first, each once, never my own", () => {
    const older = sub('s-older', USER_B, '2027-03-22T23:30:00Z');
    const newer = sub('s-newer', USER_B, '2027-03-23T10:00:00Z');
    const mineToo = sub('s-mine', USER_A, '2027-03-23T09:00:00Z');
    const current = week({
      plans: [memberPlan({ sessions: [mineToo] }), memberPlan({ user_id: USER_B, sessions: [newer, session({ id: 'x', user_id: USER_B })] })],
    });
    const previous = week({ week_start: '2027-03-15', plans: [memberPlan({ user_id: USER_B, sessions: [older, newer] })] });
    const now = Date.parse('2027-03-23T12:00:00Z');
    expect(pendingForMe([current, previous, undefined], USER_A, now).map((s) => s.id)).toEqual(['s-older', 's-newer']);
  });

  // Round-2 review, RT2: a session past its verdict window still reads `submitted` until a tick runs; it is not pending.
  it('leaves out a session whose verdict window has closed, at the instant it closes', () => {
    const endedAt = '2027-03-22T10:00:00Z';
    const closes = Date.parse(endedAt) + VERIFY_TIMEOUT_HOURS * 3_600_000;
    const current = week({ plans: [memberPlan({ user_id: USER_B, sessions: [sub('s-late', USER_B, endedAt)] })] });
    expect(pendingForMe([current], USER_A, closes - 1).map((s) => s.id)).toEqual(['s-late']);
    expect(pendingForMe([current], USER_A, closes)).toEqual([]);
  });

  // wp5-rescue-mobile: a rescue row lives in week.rescues; the missed member verifies the partner's, never their own.
  it("lists my partner's submitted rescue row from week.rescues, never my own", () => {
    const theirs = { ...sub('s-rescue-b', USER_B, '2027-03-23T10:00:00Z'), rescue_of: 'synthetic-missed-a' };
    const mine = { ...sub('s-rescue-a', USER_A, '2027-03-23T10:00:00Z'), rescue_of: 'synthetic-missed-b' };
    const current = week({ status: 'locked', rescues: [theirs, mine] });
    const now = Date.parse('2027-03-23T12:00:00Z');
    expect(pendingForMe([current], USER_A, now).map((s) => s.id)).toEqual(['s-rescue-b']);
    expect(pendingForMe([current], USER_B, now).map((s) => s.id)).toEqual(['s-rescue-a']);
  });

  it('lists nothing without my profile', () => {
    const current = week({ plans: [memberPlan({ user_id: USER_B, sessions: [sub('s', USER_B, SLOT)] })] });
    expect(pendingForMe([current], undefined, Date.parse(SLOT))).toEqual([]);
  });
});

describe('myLiveSession', () => {
  it("finds the live session of the member asking, never the other's", () => {
    const mineLive = session({ id: 's-live', user_id: USER_A, status: 'live', started_at: SLOT });
    const theirsLive = session({ id: 's-their-live', user_id: USER_B, status: 'live', started_at: SLOT });
    const w = week({
      plans: [memberPlan({ sessions: [session({ id: 's-planned' }), mineLive] }), memberPlan({ user_id: USER_B, sessions: [theirsLive] })],
    });
    expect(myLiveSession(w, USER_A)?.id).toBe('s-live');
    expect(myLiveSession(w, USER_B)?.id).toBe('s-their-live');
    expect(myLiveSession(week({ plans: [memberPlan({ user_id: USER_B, sessions: [theirsLive] })] }), USER_A)).toBeUndefined();
  });

  it('finds nothing without a week or my profile', () => {
    expect(myLiveSession(undefined, USER_A)).toBeUndefined();
    expect(myLiveSession(week({ plans: [] }), undefined)).toBeUndefined();
  });
});

describe('previousWeekStart', () => {
  it('is seven days before, across a month end', () => {
    expect(previousWeekStart('2027-03-22')).toBe('2027-03-15');
    expect(previousWeekStart('2027-03-01')).toBe('2027-02-22');
  });
});
