// The plan screen's rules and its pact-zone arithmetic, pure: no React, no API module, no clock. `now` arrives
// as an argument (features/plan/clock.ts is the one wall-clock read), so every rule is tested with fixed instants.
//
// The server holds every rule (docs/DECISIONS.md W6 decisions 6 and 12); these functions only keep the screen
// from offering what it would refuse: exactly the weekly target of slots, one per local day of the week, each
// in the future; a reschedule only of my own planned session of a locked week, before its slot starts, with no
// request open on it and the week's quota not used; an answer only on my partner's pending request, before both
// the original and the new start. Days and times are the pact's zone (`PactResponse.timezone`), never the device's.
import type { PlannedSession, Week } from '../../lib/api/planning';
import { RESCHEDULES_PER_USER_PER_WEEK } from '../pact/rules';

/** The first time chip of a day, in minutes after local midnight (05:00; a proposal, W7 decision 2). */
export const TIME_FIRST_MINUTE = 300;
/** The last time chip of a day (22:00). */
export const TIME_LAST_MINUTE = 1320;
/** The step between time chips. */
export const TIME_STEP_MINUTES = 30;

const MINUTE_MS = 60_000;
const DAY_MS = 86_400_000;
const DAYS_IN_WEEK = 7;
const MINUTES_IN_HOUR = 60;

/** The wall clock of an instant in a zone: its local date (`YYYY-MM-DD`) and minute of the day. */
export function zoneParts(instantMs: number, tz: string): { date: string; minute: number } {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: tz,
    hourCycle: 'h23',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).formatToParts(new Date(instantMs));
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? '';
  return {
    date: `${get('year')}-${get('month')}-${get('day')}`,
    minute: (Number(get('hour')) % 24) * MINUTES_IN_HOUR + Number(get('minute')),
  };
}

function utcOfDate(dateIso: string): number {
  const [y, m, d] = dateIso.split('-').map(Number);
  return Date.UTC(y, m - 1, d);
}

function dateOfUtc(ms: number): string {
  return new Date(ms).toISOString().slice(0, 10);
}

/** How far the zone's wall clock is ahead of UTC at an instant, in ms. */
function offsetAt(instantMs: number, tz: string): number {
  const { date, minute } = zoneParts(instantMs, tz);
  const wall = utcOfDate(date) + minute * MINUTE_MS;
  return wall - Math.floor(instantMs / MINUTE_MS) * MINUTE_MS;
}

function iso(ms: number): string {
  return new Date(ms).toISOString().replace('.000Z', 'Z');
}

/**
 * The instant of a local wall time in a zone, as an ISO string. A first guess reads the wall time as UTC and
 * subtracts the zone's offset at the guess; the offset is read once more at the result, which settles a guess
 * that fell on the other side of a daylight-saving change.
 */
export function localToInstant(dateIso: string, minuteOfDay: number, tz: string): string {
  const guess = utcOfDate(dateIso) + minuteOfDay * MINUTE_MS;
  const first = guess - offsetAt(guess, tz);
  const second = guess - offsetAt(first, tz);
  return iso(second);
}

/** The local day (`YYYY-MM-DD`) an instant falls on in a zone. */
export function localDayOf(instantIso: string, tz: string): string {
  return zoneParts(Date.parse(instantIso), tz).date;
}

/** The local minute of the day of an instant in a zone. */
export function localMinuteOf(instantIso: string, tz: string): number {
  return zoneParts(Date.parse(instantIso), tz).minute;
}

/** The seven local days of a week, Monday first, from its Monday. */
export function weekDays(weekStartIso: string): string[] {
  const start = utcOfDate(weekStartIso);
  return Array.from({ length: DAYS_IN_WEEK }, (_, i) => dateOfUtc(start + i * DAY_MS));
}

/** The Monday of the week after. */
export function nextWeekStart(weekStartIso: string): string {
  return dateOfUtc(utcOfDate(weekStartIso) + DAYS_IN_WEEK * DAY_MS);
}

/** The time chips of a day, in minutes after local midnight. */
export function timeChoices(): number[] {
  const out: number[] = [];
  for (let m = TIME_FIRST_MINUTE; m <= TIME_LAST_MINUTE; m += TIME_STEP_MINUTES) out.push(m);
  return out;
}

/** A minute of the day as `HH:MM`. */
export function clockText(minuteOfDay: number): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${pad(Math.floor(minuteOfDay / MINUTES_IN_HOUR))}:${pad(minuteOfDay % MINUTES_IN_HOUR)}`;
}

/** A local day's short weekday name in a language (the day's noon, so no zone can shift it). */
export function weekdayText(dateIso: string, language: string): string {
  const noon = utcOfDate(dateIso) + (DAY_MS >> 1);
  return new Intl.DateTimeFormat(language, { weekday: 'short', day: 'numeric', timeZone: 'UTC' }).format(new Date(noon));
}

/**
 * A local day in full, for a day chip's spoken name (wp8-a11y-pass-2, W9 decision 1): the long weekday, the day and the
 * month, in a language, from Intl (no catalogue string). It begins with the weekday word the short form shows, so the
 * visible label stays inside the name. The day's noon, so no zone can shift it.
 */
export function weekdayLongText(dateIso: string, language: string): string {
  const noon = utcOfDate(dateIso) + (DAY_MS >> 1);
  return new Intl.DateTimeFormat(language, { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).format(
    new Date(noon),
  );
}

/** An instant as the pact's local weekday and time, for a session row. */
export function slotText(instantIso: string, tz: string, language: string): string {
  const { date, minute } = zoneParts(Date.parse(instantIso), tz);
  return `${weekdayText(date, language)} ${clockText(minute)}`;
}

export function slotIsFuture(startIso: string, now: number): boolean {
  return now < Date.parse(startIso);
}

/** Another day may be chosen only below the target: the UI never holds more slots than the target. */
export function canAddSlot(selectedCount: number, target: number): boolean {
  return selectedCount < target;
}

/** A plan is the whole week: it is sent only with exactly the target of slots (W6 decision 6). */
export function canSavePlan(selectedCount: number, target: number): boolean {
  return target > 0 && selectedCount === target;
}

/** The requests that count toward my quota: pending and approved; a decline frees it (W6 decision 12). */
export function rescheduleUsed(ownSessions: readonly PlannedSession[]): number {
  return ownSessions.filter((s) => s.reschedule?.status === 'pending' || s.reschedule?.status === 'approved').length;
}

/** Whether my session may be offered a reschedule now. */
export function canOfferReschedule(
  session: PlannedSession,
  week: Pick<Week, 'status'>,
  myId: string | undefined,
  now: number,
  used: number,
): boolean {
  return (
    week.status === 'locked' &&
    myId !== undefined &&
    session.user_id === myId &&
    session.status === 'planned' &&
    now < Date.parse(session.slot_start_at) &&
    session.reschedule?.status !== 'pending' &&
    used < RESCHEDULES_PER_USER_PER_WEEK
  );
}

/** Whether I may answer my partner's pending request: before both the original and the new start. */
export function canAnswerReschedule(session: PlannedSession, myId: string | undefined, now: number): boolean {
  const r = session.reschedule;
  if (myId === undefined || session.user_id === myId || r == null || r.status !== 'pending') return false;
  return now < Math.min(Date.parse(session.slot_start_at), Date.parse(r.new_start_at));
}

export type TargetDay = { day: string; times: { minute: number; startAt: string }[] };

/** Where my session may move: the week's days I do not already train on (its own day allowed), times after now. */
export function rescheduleTargets(
  session: PlannedSession,
  ownSessions: readonly PlannedSession[],
  weekStart: string,
  tz: string,
  now: number,
): TargetDay[] {
  const taken = new Set(ownSessions.filter((s) => s.id !== session.id).map((s) => localDayOf(s.slot_start_at, tz)));
  return weekDays(weekStart)
    .filter((day) => !taken.has(day))
    .map((day) => ({
      day,
      times: timeChoices()
        .map((minute) => ({ minute, startAt: localToInstant(day, minute, tz) }))
        .filter((t) => slotIsFuture(t.startAt, now) && t.startAt !== iso(Date.parse(session.slot_start_at))),
    }))
    .filter((d) => d.times.length > 0);
}
