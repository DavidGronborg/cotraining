// The camera session's phases (screens 7 to 10 and 14, one route `/session/[session]`, W15a decision 7), pure: what the
// screen shows for a session as the server answers it, and what it shows on top of that from the owner's own steps.
// The server stays the authority: it refuses a Start out of the window (`too_early`, `window_closed`), a second Start,
// and a camera Start without a consent version (`consent_required`). Nothing here takes, holds or returns a moment,
// the time of one or a count of them: the app never learns a moment in advance (W12a decisions 1, 2, 5, 8).
import type { CheckinErrorKind } from '../../lib/api/checkin';
import type { PlannedSession } from '../../lib/api/planning';
import { SESSION_MIN_MINUTES } from '../checkin/rules';
import { dayEndOf, elapsedMinutes } from '../checkin/verdict';

/** Why a session cannot be started with the camera here. */
export type Unavailable = 'not-yet' | 'other-day' | 'not-startable';

/** What the server's session alone says the screen opens on. */
export type Opening = { phase: 'pre-start' } | { phase: 'live' } | { phase: 'ended' } | { phase: 'unavailable'; why: Unavailable };

/** The owner's own step on top of the opening: the consent sheet, the camera step, or the end in flight. */
export type Step = 'consent' | 'camera-needed' | 'ending' | null;

export type Phase = 'pre-start' | 'consent' | 'camera-needed' | 'live' | 'ending' | 'ended' | 'unavailable';

/**
 * The opening for `session` at `now` in the pact's zone: my planned (or due) session from its slot until its day ends
 * is startable; my live camera session is live; my submitted or verified camera session is ended. A disputed or
 * missed camera session, a re-proof, a manual session, my
 * partner's session and every other state are not startable with the camera here (the manual Start stays on Plan week
 * and Today, cotraining-D8).
 */
export function openingFor(session: PlannedSession, myId: string | undefined, now: number, tz: string): Opening {
  if (myId === undefined || session.user_id !== myId) return { phase: 'unavailable', why: 'not-startable' };
  if (session.status === 'planned' || session.status === 'due') {
    if (now < Date.parse(session.slot_start_at)) return { phase: 'unavailable', why: 'not-yet' };
    if (now >= dayEndOf(session, tz)) return { phase: 'unavailable', why: 'other-day' };
    return { phase: 'pre-start' };
  }
  if (session.check_in_mode === 'camera') {
    if (session.status === 'live') return { phase: 'live' };
    // Sent only when it was: submitted, or verified since. A disputed or missed camera session is not "Sent" (F-m2).
    if (session.ended_at != null && (session.status === 'submitted' || session.status === 'verified')) {
      return { phase: 'ended' };
    }
  }
  if (session.status === 'missed' && session.missed_reason === 'day_ended') return { phase: 'unavailable', why: 'other-day' };
  return { phase: 'unavailable', why: 'not-startable' };
}

/** The phase shown: the opening, with the owner's own step on top where it applies. */
export function phaseOf(opening: Opening, step: Step): Phase {
  switch (opening.phase) {
    case 'pre-start':
      return step === 'consent' || step === 'camera-needed' ? step : 'pre-start';
    case 'live':
      return step === 'ending' ? 'ending' : 'live';
    case 'ended':
      return step === 'ending' ? 'ending' : 'ended';
    default:
      return 'unavailable';
  }
}

/** Whether the live session may be ended here: from `session_min_minutes` on (UX-SPEC 4: "Ends unlock at 15 min."). */
export function canEndAt(session: Pick<PlannedSession, 'started_at'>, now: number): boolean {
  return session.started_at != null && elapsedMinutes(session, now) >= SESSION_MIN_MINUTES;
}

/** The catalogue key of a refused or failed camera Start (UX-SPEC 5 row 7). */
export type StartRefusalKey =
  | 'session.refusal.running'
  | 'session.otherDay'
  | 'session.notStartable'
  | 'session.refusal.start';

export function startRefusalCopyKey(kind: CheckinErrorKind): StartRefusalKey {
  if (kind === 'live_session') return 'session.refusal.running';
  if (kind === 'window_closed' || kind === 'too_early') return 'session.otherDay';
  // A retry cannot clear these: the pact is not active, or the week is not locked yet.
  if (kind === 'week_not_locked' || kind === 'pact_not_active') return 'session.notStartable';
  // consent_required, planned_minutes_out_of_range, session_too_short, offline and the rest: the Start key stays, so
  // "Retry" is pressing it again.
  return 'session.refusal.start';
}
