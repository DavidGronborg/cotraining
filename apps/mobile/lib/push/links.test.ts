// The deep-link map: every trigger opens a route that exists, an id goes into a path only after its shape is checked,
// and anything else, a signed-out device or a user without a pact opens Today. Synthetic ids only.
import { TODAY, routeForNotification } from './links';
import { TRIGGER_KINDS, type TriggerKind } from './triggers';

const SESSION = '00000000-0000-4000-8000-0000000000a1';
const WEEK = '2027-01-04';
const IN = { signedIn: true, hasPact: true };

/** What each trigger opens with its id present (the research's deep-link map, docs/DECISIONS.md W14b). */
const EXPECTED: Record<TriggerKind, string> = {
  plan_not_set: '/plan',
  plan_locked: '/plan',
  slot_starting: TODAY,
  partner_due: TODAY,
  session_started: TODAY,
  snap_now: TODAY,
  partner_live_snap: TODAY,
  session_finished: `/verify/${SESSION}`,
  verification_pending: `/verify/${SESSION}`,
  proof_approved: TODAY,
  proof_disputed: TODAY,
  slot_overdue: TODAY,
  day_ending: TODAY,
  session_missed: `/rescue/${SESSION}`,
  rescue_expiring: `/rescue/${SESSION}`,
  week_closed: `/recap/${WEEK}`,
  nudge: '/chat',
  call_out: '/chat',
  chat_message: '/chat',
  reaction: '/chat',
};

/** The routes app/ holds that a notification may open. */
const EXISTING = [/^\/$/, /^\/plan$/, /^\/chat$/, /^\/verify\/[0-9a-f-]{36}$/, /^\/rescue\/[0-9a-f-]{36}$/, /^\/recap\/\d{4}-\d{2}-\d{2}$/];

describe('routeForNotification', () => {
  it('covers all 20 triggers', () => {
    expect(TRIGGER_KINDS).toHaveLength(20);
    expect(Object.keys(EXPECTED).sort()).toEqual([...TRIGGER_KINDS].sort());
  });

  it.each(TRIGGER_KINDS)('opens the screen %s names, and only one that exists', (kind) => {
    const route = routeForNotification({ kind, session_id: SESSION, week_start: WEEK }, IN);
    expect(route).toBe(EXPECTED[kind]);
    expect(EXISTING.some((r) => r.test(route))).toBe(true);
  });

  it('snap_now opens Today even with a session id (follow-up: the capture screen, wp4-*)', () => {
    expect(routeForNotification({ kind: 'snap_now', session_id: SESSION }, IN)).toBe(TODAY);
  });

  it.each(['session_finished', 'verification_pending', 'session_missed', 'rescue_expiring'])(
    '%s without an id, or with a bad one, opens Today',
    (kind) => {
      expect(routeForNotification({ kind }, IN)).toBe(TODAY);
      expect(routeForNotification({ kind, session_id: 'not-a-uuid' }, IN)).toBe(TODAY);
      expect(routeForNotification({ kind, session_id: `${SESSION}/../admin/reports` }, IN)).toBe(TODAY);
      expect(routeForNotification({ kind, session_id: 42 }, IN)).toBe(TODAY);
    },
  );

  it('week_closed with a bad date opens Today', () => {
    for (const week_start of [undefined, '2027-1-4', '2027-02-30', '2027-13-01', '../plan', 20270104]) {
      expect(routeForNotification({ kind: 'week_closed', week_start }, IN)).toBe(TODAY);
    }
  });

  it.each([null, undefined, 'session_finished', 7, [], () => undefined])('a data of %p opens Today', (data) => {
    expect(routeForNotification(data, IN)).toBe(TODAY);
  });

  it('an unknown kind, or an inherited name, opens Today', () => {
    expect(routeForNotification({ kind: 'comment' }, IN)).toBe(TODAY);
    expect(routeForNotification({ kind: 'toString' }, IN)).toBe(TODAY);
    expect(routeForNotification({ kind: '__proto__' }, IN)).toBe(TODAY);
  });

  it('signed out or without a pact every trigger opens Today', () => {
    for (const kind of TRIGGER_KINDS) {
      const data = { kind, session_id: SESSION, week_start: WEEK };
      expect(routeForNotification(data, { signedIn: false, hasPact: true })).toBe(TODAY);
      expect(routeForNotification(data, { signedIn: true, hasPact: false })).toBe(TODAY);
    }
  });

  it('never throws, even on a getter that does', () => {
    const hostile = {
      get kind(): string {
        throw new Error('synthetic');
      },
    };
    expect(routeForNotification(hostile, IN)).toBe(TODAY);
  });
});
