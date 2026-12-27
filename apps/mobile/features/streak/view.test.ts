// Screen 18's view of the stats, pure. Negative control 1's view half: every member of STREAK_STATES maps to its own
// band props (iterated, so a state added to the list with no branch fails here), the empty rule, and the hours bound.
import { STREAK_STATES } from '../../components/PactBand';
import { asPactStats } from '../../lib/api/stats';
import { pactStats, week } from '../../lib/testing/fixtures';
import { STREAK_RISK_HOURS } from './rules';
import { riskHoursLeft, streakView } from './view';

const TZ = 'Europe/Copenhagen';
const HOUR = 3_600_000;
// The week of Monday 2027-03-22 ends at local midnight on Monday 2027-03-29, 22:00Z (CEST since 28 March).
const END = Date.parse('2027-03-28T22:00:00Z');
const locked = week({ week_start: '2027-03-22', status: 'locked' });

const stats = (o: Parameters<typeof pactStats>[0] = {}) => asPactStats(pactStats(o));

describe('streakView (negative control 1, view half)', () => {
  it.each(STREAK_STATES)('maps the server state %s to its own band', (state) => {
    const view = streakView(stats({ streak_state: state, streak: 4 }), [locked], TZ, END - 5 * HOUR);
    expect(view.kind).toBe('band');
    if (view.kind !== 'band') return;
    expect(view.props.state).toBe(state);
    expect(view.props.weeks).toBe(4);
    if (view.props.state === 'at_risk') expect(view.props.hoursLeft).toBe(5);
    else expect(view.props.hoursLeft).toBeUndefined();
  });

  it('is empty with no streak while building', () => {
    expect(streakView(stats({ streak: 0, streak_state: 'building' }), [], TZ, END)).toEqual({ kind: 'empty' });
  });

  it('is not empty when a zero streak is lost or at risk', () => {
    expect(streakView(stats({ streak: 0, streak_state: 'lost' }), [], TZ, END).kind).toBe('band');
    expect(streakView(stats({ streak: 0, streak_state: 'at_risk' }), [], TZ, END).kind).toBe('band');
  });
});

describe('riskHoursLeft: an upper bound in 1..STREAK_RISK_HOURS', () => {
  it('counts whole hours to the end of a locked week, rounded up', () => {
    expect(riskHoursLeft([locked], TZ, END - 5 * HOUR - 1)).toBe(6);
    expect(riskHoursLeft([locked], TZ, END - 5 * HOUR)).toBe(5);
  });

  it('never says more than the risk window', () => {
    expect(riskHoursLeft([locked], TZ, END - 3 * 24 * HOUR)).toBe(STREAK_RISK_HOURS);
  });

  it('never says less than one hour', () => {
    expect(riskHoursLeft([locked], TZ, END - 60_000)).toBe(1);
  });

  it('past the end of a locked week, counts to the end of the rescue window', () => {
    expect(riskHoursLeft([locked], TZ, END + 20 * HOUR)).toBe(4);
  });

  it('takes the earliest deadline of the weeks it holds', () => {
    const before = week({ week_start: '2027-03-15', status: 'locked' });
    // The week before ended at 2027-03-21T23:00Z (CET); its rescue window runs a day further.
    const now = Date.parse('2027-03-22T21:00:00Z');
    expect(riskHoursLeft([locked, before], TZ, now)).toBe(2);
  });

  it('says the cap with no locked week readable', () => {
    expect(riskHoursLeft([], TZ, END)).toBe(STREAK_RISK_HOURS);
    expect(riskHoursLeft([undefined, week({ status: 'planning' }), week({ status: 'succeeded' })], TZ, END)).toBe(
      STREAK_RISK_HOURS,
    );
  });

  it('reads the week end in the pact zone across a daylight-saving change', () => {
    // 2027-03-28 is the spring change in Copenhagen: the week end is 22:00Z, not 23:00Z as in winter.
    expect(riskHoursLeft([locked], TZ, Date.parse('2027-03-28T20:00:00Z'))).toBe(2);
    expect(riskHoursLeft([locked], 'UTC', Date.parse('2027-03-28T20:00:00Z'))).toBe(4);
  });
});
