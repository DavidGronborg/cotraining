// The plan rules and the pact-zone arithmetic. Holds the unit-level negative controls of the task: no more slots
// than the target, and no reschedule offered once the slot has started (also proven on the screen,
// PlanScreen.test.tsx). Europe/Copenhagen changes to summer time on 2027-03-28 at 01:00 UTC.
import { reschedule, session, USER_A, USER_B } from '../../lib/testing/fixtures';
import {
  canAddSlot,
  canAnswerReschedule,
  canOfferReschedule,
  canSavePlan,
  clockText,
  localDayOf,
  localToInstant,
  nextWeekStart,
  rescheduleTargets,
  rescheduleUsed,
  slotIsFuture,
  timeChoices,
  weekDays,
  weekdayLongText,
  weekdayText,
} from './week';

const TZ = 'Europe/Copenhagen';
const locked = { status: 'locked' };

describe('pact-zone arithmetic', () => {
  it('reads a local time in summer and in winter time', () => {
    expect(localToInstant('2027-03-29', 600, TZ)).toBe('2027-03-29T08:00:00Z');
    expect(localToInstant('2027-03-22', 600, TZ)).toBe('2027-03-22T09:00:00Z');
  });

  it('places 05:00 on the day of the change after it', () => {
    expect(localToInstant('2027-03-28', 300, TZ)).toBe('2027-03-28T03:00:00Z');
  });

  it('reads another zone too', () => {
    expect(localToInstant('2027-03-22', 420, 'America/New_York')).toBe('2027-03-22T11:00:00Z');
  });

  it('finds the local day of an instant', () => {
    expect(localDayOf('2027-03-28T22:30:00Z', TZ)).toBe('2027-03-29');
    expect(localDayOf('2027-03-28T21:30:00Z', TZ)).toBe('2027-03-28');
  });

  it('lists the seven days of a week and the next Monday, across a month end', () => {
    expect(weekDays('2027-03-29')).toEqual([
      '2027-03-29',
      '2027-03-30',
      '2027-03-31',
      '2027-04-01',
      '2027-04-02',
      '2027-04-03',
      '2027-04-04',
    ]);
    expect(nextWeekStart('2027-03-29')).toBe('2027-04-05');
  });

  it('offers time chips from 05:00 to 22:00 in half hours', () => {
    const times = timeChoices();
    expect(times).toHaveLength(35);
    expect(times[0]).toBe(300);
    expect(times[times.length - 1]).toBe(1320);
    expect(clockText(times[0])).toBe('05:00');
    expect(clockText(570)).toBe('09:30');
  });
});

describe('the plan rules', () => {
  it('adds a slot only below the target (the over-target negative control)', () => {
    expect(canAddSlot(2, 3)).toBe(true);
    expect(canAddSlot(3, 3)).toBe(false);
    expect(canAddSlot(4, 3)).toBe(false);
  });

  it('saves only exactly the target', () => {
    expect(canSavePlan(2, 3)).toBe(false);
    expect(canSavePlan(3, 3)).toBe(true);
    expect(canSavePlan(4, 3)).toBe(false);
    expect(canSavePlan(0, 0)).toBe(false);
  });

  it('a slot is future only strictly before its start', () => {
    const start = '2027-03-23T07:00:00Z';
    expect(slotIsFuture(start, Date.parse(start) - 1)).toBe(true);
    expect(slotIsFuture(start, Date.parse(start))).toBe(false);
  });
});

describe('the reschedule rules', () => {
  const s = session();
  const slot = Date.parse(s.slot_start_at);

  it('is offered only before the slot starts (the after-start negative control)', () => {
    expect(canOfferReschedule(s, locked, USER_A, slot - 1, 0)).toBe(true);
    expect(canOfferReschedule(s, locked, USER_A, slot, 0)).toBe(false);
    expect(canOfferReschedule(s, locked, USER_A, slot + 1, 0)).toBe(false);
  });

  it('is never offered on a planning week, on the partner session, with the quota used or a request open', () => {
    expect(canOfferReschedule(s, { status: 'planning' }, USER_A, slot - 1, 0)).toBe(false);
    expect(canOfferReschedule(s, locked, USER_B, slot - 1, 0)).toBe(false);
    expect(canOfferReschedule(s, locked, undefined, slot - 1, 0)).toBe(false);
    expect(canOfferReschedule(s, locked, USER_A, slot - 1, 1)).toBe(false);
    expect(canOfferReschedule(session({ reschedule: reschedule() }), locked, USER_A, slot - 1, 0)).toBe(false);
    expect(canOfferReschedule(session({ status: 'done' }), locked, USER_A, slot - 1, 0)).toBe(false);
  });

  it('counts pending and approved requests, never declined ones', () => {
    expect(
      rescheduleUsed([
        session({ reschedule: reschedule({ status: 'declined' }) }),
        session({ reschedule: null }),
      ]),
    ).toBe(0);
    expect(rescheduleUsed([session({ reschedule: reschedule({ status: 'approved' }) })])).toBe(1);
    expect(rescheduleUsed([session({ reschedule: reschedule() })])).toBe(1);
  });

  it('is answered only by the partner, while pending, before both starts', () => {
    const asked = session({ user_id: USER_B, reschedule: reschedule({ requested_by: USER_B }) });
    const first = Math.min(Date.parse(asked.slot_start_at), Date.parse(asked.reschedule!.new_start_at));
    expect(canAnswerReschedule(asked, USER_A, first - 1)).toBe(true);
    expect(canAnswerReschedule(asked, USER_A, first)).toBe(false);
    expect(canAnswerReschedule(asked, USER_B, first - 1)).toBe(false);
    const late = session({
      user_id: USER_B,
      slot_start_at: '2027-03-25T16:00:00Z',
      reschedule: reschedule({ new_start_at: '2027-03-24T07:00:00Z' }),
    });
    expect(canAnswerReschedule(late, USER_A, Date.parse('2027-03-24T07:00:00Z'))).toBe(false);
    expect(canAnswerReschedule(session({ user_id: USER_B, reschedule: reschedule({ status: 'declined' }) }), USER_A, 0)).toBe(
      false,
    );
  });

  it('moves only to a day I do not train on, and only to a time after now', () => {
    const mine = session();
    const other = session({ id: 'other', slot_start_at: '2027-03-25T16:00:00Z' });
    const now = Date.parse('2027-03-23T12:00:00Z');
    const targets = rescheduleTargets(mine, [mine, other], '2027-03-22', TZ, now);
    const days = targets.map((t) => t.day);
    expect(days).not.toContain('2027-03-22');
    expect(days).not.toContain('2027-03-25');
    expect(days).toContain('2027-03-23');
    expect(days).toContain('2027-03-28');
    for (const t of targets) for (const time of t.times) expect(Date.parse(time.startAt)).toBeGreaterThan(now);
    expect(targets.flatMap((t) => t.times.map((x) => x.startAt))).not.toContain(mine.slot_start_at);
  });
});

// A day chip's spoken name (wp8-a11y-pass-2): compared with Intl's own output for the same day, never a hard-coded
// string, so a different ICU build cannot flake it; the device check reads the Danish (E8-6).
describe('weekdayLongText', () => {
  const DAY = '2027-03-22'; // a Monday
  const noon = new Date('2027-03-22T12:00:00Z');
  it.each(['da', 'en'])('names the day in full in %s: the long weekday, the day and the month', (language) => {
    const long = weekdayLongText(DAY, language);
    const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(language, { ...o, timeZone: 'UTC' }).format(noon);
    expect(long).toContain(fmt({ weekday: 'long' }));
    expect(long).toContain(fmt({ month: 'long' }));
    expect(long).toMatch(/\b22\b/);
  });

  // Label in name (WCAG 2.5.3), as far as Intl allows: the visible short weekday ("man.", "Mon") begins the long
  // weekday word in the name, and the visible day number is in it. Intl puts the number first in English ("22 Mon")
  // and last in the long form ("Monday, March 22"), so the order is not kept (W9 decision 1).
  it.each(['da', 'en'])('holds the visible weekday and day number inside the name (%s)', (language) => {
    const long = weekdayLongText(DAY, language).toLowerCase();
    const visible = weekdayText(DAY, language).toLowerCase();
    const shortWeekday = visible.split(/[\s.,]+/).find((w) => /^\p{L}+$/u.test(w) && w !== 'den');
    expect(shortWeekday).toBeDefined();
    expect(long.split(/[\s.,]+/).some((w) => w.startsWith(shortWeekday ?? '-'))).toBe(true);
    expect(long).toMatch(/\b22\b/);
  });

  it('keeps the day in every zone (the day at noon UTC)', () => {
    expect(weekdayLongText('2027-03-28', 'en')).toContain('28');
  });
});
