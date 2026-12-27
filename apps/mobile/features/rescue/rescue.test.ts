// The rescue's pure rules, with fixed synthetic data: the offer state of a session for each member, the week's
// allowance, my rescue rows and the offers open to me across this week and the week before.
import { memberPlan, session, USER_A, USER_B, week } from '../../lib/testing/fixtures';
import {
  isOpenRescue,
  myRescueRows,
  openOffersForMe,
  rescueOf,
  rescueOfferFor,
  rescuesUsed,
} from './rescue';

const MISSED_ID = 'synthetic-missed-1';
const missedB = session({ id: MISSED_ID, user_id: USER_B, status: 'missed', missed_reason: 'day_ended' });
const rescueRow = (over: Partial<ReturnType<typeof session>> = {}) =>
  session({ id: 'synthetic-rescue-1', user_id: USER_A, status: 'due', label: '', rescue_of: MISSED_ID, ...over });

function lockedWeek(sessionsB: ReturnType<typeof session>[], rescues?: ReturnType<typeof session>[], over = {}) {
  return week({
    status: 'locked',
    plans: [memberPlan(), memberPlan({ user_id: USER_B, sessions: sessionsB })],
    ...(rescues === undefined ? {} : { rescues }),
    ...over,
  });
}

describe('rescueOfferFor', () => {
  it('offers my partner’s miss to me', () => {
    expect(rescueOfferFor(missedB, lockedWeek([missedB], []), USER_A)).toBe('offered');
  });

  it('offers it too when the week answer has no rescues field', () => {
    expect(rescueOfferFor(missedB, lockedWeek([missedB]), USER_A)).toBe('offered');
  });

  it('never offers my own miss to me: it reads as my own', () => {
    expect(rescueOfferFor(missedB, lockedWeek([missedB], []), USER_B)).toBe('own');
  });

  it('reads my own without my id', () => {
    expect(rescueOfferFor(missedB, lockedWeek([missedB], []), undefined)).toBe('own');
  });

  it('reads accepted once a rescue row for it exists, for both members', () => {
    const w = lockedWeek([missedB], [rescueRow()]);
    expect(rescueOfferFor(missedB, w, USER_A)).toBe('accepted');
    expect(rescueOfferFor(missedB, w, USER_B)).toBe('accepted');
  });

  it('reads accepted for a rescued original whose row is in the week', () => {
    const rescued = { ...missedB, status: 'rescued' as const };
    expect(rescueOfferFor(rescued, lockedWeek([rescued], [rescueRow({ status: 'verified' })]), USER_A)).toBe('accepted');
  });

  it('reads not rescuable for a rescued original whose row is not in the week', () => {
    const rescued = { ...missedB, status: 'rescued' as const };
    expect(rescueOfferFor(rescued, lockedWeek([rescued], []), USER_A)).toBe('not-rescuable');
  });

  it('reads no rescues left once the week’s allowance is used by another miss', () => {
    const other = rescueRow({ id: 'synthetic-rescue-2', rescue_of: 'synthetic-missed-2', status: 'missed' });
    const w = lockedWeek([missedB], [other]);
    expect(rescueOfferFor(missedB, w, USER_A)).toBe('no-rescues-left');
    expect(rescueOfferFor(missedB, w, USER_B)).toBe('no-rescues-left');
  });

  it.each(['planned', 'due', 'live', 'submitted', 'verified', 'disputed'] as const)('a %s session is not rescuable', (status) => {
    const s = session({ user_id: USER_B, status });
    expect(rescueOfferFor(s, lockedWeek([s], []), USER_A)).toBe('not-rescuable');
  });

  // Rework round 2, F-M1: close waits out every open rescue window, so a week no longer locked offers nothing.
  it.each(['planning', 'succeeded', 'failed'] as const)('a miss in a %s week is not rescuable, for either member', (status) => {
    const w = lockedWeek([missedB], [], { status });
    expect(rescueOfferFor(missedB, w, USER_A)).toBe('not-rescuable');
    expect(rescueOfferFor(missedB, w, USER_B)).toBe('not-rescuable');
    expect(openOffersForMe([w], USER_A)).toEqual([]);
  });

  it('a closed week still reads accepted for a miss that was rescued', () => {
    const w = lockedWeek([missedB], [rescueRow({ status: 'verified' })], { status: 'succeeded' });
    expect(rescueOfferFor(missedB, w, USER_A)).toBe('accepted');
  });

  it('a missed rescue row is not rescuable', () => {
    const s = rescueRow({ user_id: USER_B, status: 'missed' });
    expect(rescueOfferFor(s, lockedWeek([], []), USER_A)).toBe('not-rescuable');
  });
});

describe('rescueOf and rescuesUsed', () => {
  it('finds the row of a miss and counts every row of the week', () => {
    const row = rescueRow();
    const w = lockedWeek([missedB], [row]);
    expect(rescueOf(w, MISSED_ID)).toEqual(row);
    expect(rescueOf(w, 'synthetic-other')).toBeUndefined();
    expect(rescuesUsed(w)).toBe(1);
    expect(rescuesUsed(lockedWeek([missedB]))).toBe(0);
    expect(rescuesUsed(undefined)).toBe(0);
  });
});

describe('myRescueRows', () => {
  it('lists my rows with their week across both weeks, each once, never my partner’s', () => {
    const mine = rescueRow();
    const theirs = rescueRow({ id: 'synthetic-rescue-3', user_id: USER_B, rescue_of: 'synthetic-missed-3' });
    const current = lockedWeek([], [theirs]);
    const previous = lockedWeek([missedB], [mine], { week_start: '2027-03-15' });
    const rows = myRescueRows([current, previous, previous, undefined], USER_A);
    expect(rows).toEqual([{ session: mine, week: previous }]);
    expect(myRescueRows([current, previous], undefined)).toEqual([]);
  });
});

describe('isOpenRescue', () => {
  it.each([
    ['due', true],
    ['live', true],
    ['submitted', true],
    ['disputed', true],
    ['verified', false],
    ['missed', false],
  ] as const)('%s is open: %s', (status, open) => {
    expect(isOpenRescue({ status })).toBe(open);
  });
});

describe('openOffersForMe', () => {
  it('lists my partner’s open misses of both weeks, oldest first, each once, never my own', () => {
    const early = session({ id: 'synthetic-missed-0', user_id: USER_B, status: 'missed', slot_start_at: '2027-03-21T07:00:00Z' });
    const mineMissed = session({ id: 'synthetic-missed-a', user_id: USER_A, status: 'missed' });
    const current = week({
      status: 'locked',
      plans: [memberPlan({ sessions: [mineMissed] }), memberPlan({ user_id: USER_B, sessions: [missedB] })],
      rescues: [],
    });
    const previous = lockedWeek([early], [], { week_start: '2027-03-15' });
    expect(openOffersForMe([current, previous, current], USER_A).map((s) => s.id)).toEqual(['synthetic-missed-0', MISSED_ID]);
    expect(openOffersForMe([current], USER_B).map((s) => s.id)).toEqual(['synthetic-missed-a']);
    expect(openOffersForMe([current], undefined)).toEqual([]);
  });

  it('lists none of a week whose allowance is used', () => {
    const used = rescueRow({ id: 'synthetic-rescue-2', rescue_of: 'synthetic-missed-2' });
    expect(openOffersForMe([lockedWeek([missedB], [used])], USER_A)).toEqual([]);
  });
});
