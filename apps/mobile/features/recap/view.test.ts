// Screen 20's rules, pure. Negative control 2's rule half: only a settled week (succeeded or failed) is closed.
import { forfeit, USER_A, USER_B, weekRecap } from '../../lib/testing/fixtures';
import { isClosedWeek, parseWeekParam, recapShare, recapView, streakChange } from './view';

describe('isClosedWeek (negative control 2, rule half)', () => {
  it.each(['succeeded', 'failed'])('%s is closed', (status) => {
    expect(isClosedWeek(status)).toBe(true);
  });

  it.each(['planning', 'locked', 'closing', '', undefined])('%s is open', (status) => {
    expect(isClosedWeek(status)).toBe(false);
  });
});

describe('parseWeekParam', () => {
  it('accepts a Monday', () => {
    expect(parseWeekParam('2027-03-15')).toBe('2027-03-15');
    expect(parseWeekParam(['2027-03-22'])).toBe('2027-03-22');
  });

  it.each([
    ['a non-date', 'synthetic-1'],
    ['a Tuesday', '2027-03-16'],
    ['a date that does not exist', '2027-02-29'],
    ['a malformed date', '2027-3-15'],
    ['nothing', undefined],
  ])('rejects %s', (_what, raw) => {
    expect(parseWeekParam(raw)).toBeNull();
  });
});

describe('streakChange', () => {
  it('a succeeded week reached its count', () => {
    expect(streakChange(weekRecap({ status: 'succeeded', streak: 4 }))).toEqual({ kind: 'reached', weeks: 4 });
  });

  it('a failed week ended the streak', () => {
    expect(streakChange(weekRecap({ status: 'failed', streak: 0 }))).toEqual({ kind: 'ended' });
  });
});

describe('recapView', () => {
  it('puts me first and reads an absent rescued count as 0', () => {
    const view = recapView(weekRecap(), USER_B);
    expect(view.members.map((m) => [m.userId, m.isMe, m.rescued])).toEqual([
      [USER_B, true, 0],
      [USER_A, false, 1],
    ]);
  });

  it('counts verified plus rescued against the target, as week close does (union F-m2)', () => {
    const view = recapView(weekRecap(), USER_B);
    expect(view.members.map((m) => [m.userId, m.verified, m.rescued, m.counted])).toEqual([
      [USER_B, 2, 0, 2],
      [USER_A, 2, 1, 3],
    ]);
  });

  it('shows who owes the forfeit text, with no amount', () => {
    const view = recapView(weekRecap({ status: 'failed', forfeits: [forfeit()] }), USER_A);
    expect(view.forfeits).toEqual([{ id: forfeit().id, debtorIsMe: false, text: 'synthetic-forfeit: one coffee' }]);
    expect(view.xp).toBe(60);
  });
});

describe('recapShare (W12b wp6-mobile-recap)', () => {
  it('carries sessions counted of target (me first), the streak change and XP', () => {
    const share = recapShare(recapView(weekRecap({ status: 'succeeded', streak: 4 }), USER_B));
    expect(share).toEqual({
      members: [
        { userId: USER_B, isMe: true, counted: 2, target: 2 },
        { userId: USER_A, isMe: false, counted: 3, target: 3 },
      ],
      change: { kind: 'reached', weeks: 4 },
      xp: 60,
    });
  });

  it('a failed week shares that the streak ended', () => {
    expect(recapShare(recapView(weekRecap({ status: 'failed', streak: 0 }), USER_A)).change).toEqual({ kind: 'ended' });
  });

  it('negative control: never carries the forfeit text', () => {
    const view = recapView(weekRecap({ status: 'failed', forfeits: [forfeit()] }), USER_A);
    expect(view.forfeits).toHaveLength(1);
    const share = recapShare(view);
    expect(share).not.toHaveProperty('forfeits');
    expect(JSON.stringify(share)).not.toContain('synthetic-forfeit');
  });

  it('keeps a member with no target as no target', () => {
    const recap = weekRecap({
      members: [
        { user_id: USER_A, target: null, verified: 1, missed: 0, reliability: 90 },
        { user_id: USER_B, target: 2, verified: 2, missed: 0, reliability: 80 },
      ],
    });
    expect(recapShare(recapView(recap, USER_A)).members[0]).toEqual({ userId: USER_A, isMe: true, counted: 1, target: null });
  });
});
