// The camera session's phases, pure: the opening from the server's session, the owner's step on top, End from the
// minimum, and the refusal words. No input or output names a moment (the app never learns one).
import { ApiError } from '../../lib/api/http';
import { checkinErrorKind } from '../../lib/api/checkin';
import { session, USER_A, USER_B } from '../../lib/testing/fixtures';
import { SESSION_MIN_MINUTES } from '../checkin/rules';
import { canEndAt, openingFor, phaseOf, startRefusalCopyKey } from './view';

const TZ = 'Europe/Copenhagen';
const SLOT = '2027-03-23T07:00:00Z';
const MINUTE = 60_000;
const at = (iso: string) => Date.parse(iso);

describe('openingFor', () => {
  it('my planned or due session from its slot until its day ends is pre-start', () => {
    expect(openingFor(session({ slot_start_at: SLOT }), USER_A, at(SLOT), TZ)).toEqual({ phase: 'pre-start' });
    expect(openingFor(session({ slot_start_at: SLOT, status: 'due' }), USER_A, at('2027-03-23T21:00:00Z'), TZ)).toEqual({
      phase: 'pre-start',
    });
  });

  it('before the slot is not yet, and after the day end (local midnight) is for another day', () => {
    expect(openingFor(session({ slot_start_at: SLOT }), USER_A, at(SLOT) - MINUTE, TZ)).toEqual({ phase: 'unavailable', why: 'not-yet' });
    expect(openingFor(session({ slot_start_at: SLOT }), USER_A, at('2027-03-23T23:00:00Z'), TZ)).toEqual({
      phase: 'unavailable',
      why: 'other-day',
    });
  });

  it("my partner's session, a re-proof and a manual live session are not startable with the camera here", () => {
    expect(openingFor(session({ user_id: USER_B }), USER_A, at(SLOT), TZ)).toEqual({ phase: 'unavailable', why: 'not-startable' });
    expect(openingFor(session(), undefined, at(SLOT), TZ)).toEqual({ phase: 'unavailable', why: 'not-startable' });
    expect(openingFor(session({ status: 'disputed' }), USER_A, at(SLOT), TZ)).toEqual({ phase: 'unavailable', why: 'not-startable' });
    expect(
      openingFor(session({ status: 'live', check_in_mode: 'manual', started_at: SLOT }), USER_A, at(SLOT), TZ),
    ).toEqual({ phase: 'unavailable', why: 'not-startable' });
  });

  it('my live camera session is live, and my ended one is ended', () => {
    const live = session({ status: 'live', check_in_mode: 'camera', started_at: SLOT });
    expect(openingFor(live, USER_A, at(SLOT), TZ)).toEqual({ phase: 'live' });
    const ended = session({ status: 'submitted', check_in_mode: 'camera', started_at: SLOT, ended_at: '2027-03-23T07:45:00Z' });
    expect(openingFor(ended, USER_A, at(SLOT), TZ)).toEqual({ phase: 'ended' });
    expect(openingFor({ ...ended, status: 'verified' }, USER_A, at(SLOT), TZ)).toEqual({ phase: 'ended' });
  });

  it('a disputed or missed camera session is not Sent (F-m2)', () => {
    const over = session({ check_in_mode: 'camera', started_at: SLOT, ended_at: '2027-03-23T07:45:00Z' });
    expect(openingFor({ ...over, status: 'disputed' }, USER_A, at(SLOT), TZ)).toEqual({ phase: 'unavailable', why: 'not-startable' });
    expect(openingFor({ ...over, status: 'missed', missed_reason: 'too_short' }, USER_A, at(SLOT), TZ)).toEqual({
      phase: 'unavailable',
      why: 'not-startable',
    });
  });

  it('a session missed at the day end is for another day', () => {
    expect(openingFor(session({ status: 'missed', missed_reason: 'day_ended' }), USER_A, at(SLOT), TZ)).toEqual({
      phase: 'unavailable',
      why: 'other-day',
    });
  });
});

describe('phaseOf', () => {
  it('puts the consent sheet and the camera step on top of pre-start only', () => {
    expect(phaseOf({ phase: 'pre-start' }, null)).toBe('pre-start');
    expect(phaseOf({ phase: 'pre-start' }, 'consent')).toBe('consent');
    expect(phaseOf({ phase: 'pre-start' }, 'camera-needed')).toBe('camera-needed');
    expect(phaseOf({ phase: 'live' }, 'consent')).toBe('live');
  });

  it('puts the end in flight on top of live and ended', () => {
    expect(phaseOf({ phase: 'live' }, 'ending')).toBe('ending');
    expect(phaseOf({ phase: 'ended' }, 'ending')).toBe('ending');
    expect(phaseOf({ phase: 'ended' }, null)).toBe('ended');
    expect(phaseOf({ phase: 'pre-start' }, 'ending')).toBe('pre-start');
  });

  it('never moves an unavailable session', () => {
    for (const step of ['consent', 'camera-needed', 'ending', null] as const) {
      expect(phaseOf({ phase: 'unavailable', why: 'other-day' }, step)).toBe('unavailable');
    }
  });
});

describe('canEndAt', () => {
  it('opens End from session_min_minutes on, never before or without a start', () => {
    const live = session({ status: 'live', started_at: SLOT });
    expect(canEndAt(live, at(SLOT) + (SESSION_MIN_MINUTES - 1) * MINUTE)).toBe(false);
    expect(canEndAt(live, at(SLOT) + SESSION_MIN_MINUTES * MINUTE)).toBe(true);
    expect(canEndAt(session({ started_at: null }), at(SLOT) + SESSION_MIN_MINUTES * MINUTE)).toBe(false);
  });
});

describe('startRefusalCopyKey (UX-SPEC 5 row 7)', () => {
  it.each([
    ['live_session', 'session.refusal.running'],
    ['window_closed', 'session.otherDay'],
    ['too_early', 'session.otherDay'],
    ['consent_required', 'session.refusal.start'],
    ['session_too_short', 'session.refusal.start'],
    ['planned_minutes_out_of_range', 'session.refusal.start'],
    ['week_not_locked', 'session.notStartable'],
    ['pact_not_active', 'session.notStartable'],
  ] as const)('%s reads as %s', (code, key) => {
    expect(startRefusalCopyKey(checkinErrorKind(new ApiError('http', 'x', 409, code)))).toBe(key);
  });

  it('offline and anything else read as "Couldn\'t start the session. Retry."', () => {
    expect(startRefusalCopyKey(checkinErrorKind(new ApiError('network', 'offline')))).toBe('session.refusal.start');
    expect(startRefusalCopyKey(checkinErrorKind(new Error('x')))).toBe('session.refusal.start');
  });
});
