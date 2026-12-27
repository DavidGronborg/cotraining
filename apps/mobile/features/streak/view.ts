// Screen 18's and Today's chip's view of the pact stats, pure: no React, no API module, no clock. `now` arrives as an
// argument (features/plan/clock.ts is the one wall-clock read), so every rule is tested with fixed instants.
//
// The state is always the server's `streak_state`; this only maps it to the landed `PactBand` and `StreakChip` props.
// The API serves no deadline, so at risk's hours left is a device-derived upper bound (docs/DECISIONS.md W8
// wp6-streak-recap-mobile decision 1): the earliest future end of a locked week (or, past that end, the end plus the
// rescue window), in whole hours rounded up, clamped to 1..STREAK_RISK_HOURS, since the server calls a streak at risk
// only within that window of a deadline. Where an open rescue deadline is earlier than the week end it overstates the
// time; an API field would make it exact. The rescue window is features/rescue/rules.ts's, the app's one mirror of
// `rescue_window_hours` (rework round 2, union F-m1).
import type { StreakProps } from '../../components/PactBand';
import type { Week } from '../../lib/api/planning';
import type { PactStats, StreakState } from '../../lib/api/stats';
import { localToInstant, nextWeekStart } from '../plan/week';
import { RESCUE_WINDOW_HOURS } from '../rescue/rules';
import { STREAK_RISK_HOURS } from './rules';

const HOUR_MS = 3_600_000;

export type StreakView = { kind: 'empty' } | { kind: 'band'; props: StreakProps };

/** The instant a week ends: the next Monday's local midnight in the pact's zone (the server's `week_bounds`). */
function weekEndMs(week: Week, tz: string): number {
  return Date.parse(localToInstant(nextWeekStart(week.week_start), 0, tz));
}

/**
 * Hours left before the streak is decided, as an upper bound from the weeks the screen holds. A locked week ending in
 * the future counts to its end; one already ended counts to its end plus the rescue window. No deadline readable
 * gives the cap.
 */
export function riskHoursLeft(weeks: readonly (Week | undefined)[], tz: string, now: number): number {
  const deadlines = weeks
    .filter((w): w is Week => w !== undefined && w.status === 'locked')
    .map((w) => {
      const end = weekEndMs(w, tz);
      return end > now ? end : end + RESCUE_WINDOW_HOURS * HOUR_MS;
    })
    .filter((d) => d > now);
  if (deadlines.length === 0) return STREAK_RISK_HOURS;
  const hours = Math.ceil((Math.min(...deadlines) - now) / HOUR_MS);
  return Math.min(STREAK_RISK_HOURS, Math.max(1, hours));
}

function propsOf(state: StreakState, weeks: number, hoursLeft: () => number): StreakProps {
  switch (state) {
    case 'at_risk':
      return { state, weeks, hoursLeft: hoursLeft() };
    case 'building':
    case 'rescued':
    case 'lost':
    case 'milestone':
      return { state, weeks };
    default: {
      // A state added to StreakState without a branch here fails to compile.
      const unknown: never = state;
      throw new Error(`no view for streak state ${String(unknown)}`);
    }
  }
}

/**
 * The view of the stats: empty before the pact's first streak week (no streak and building, decision 2), else the
 * band with the server's state and weeks.
 */
export function streakView(stats: PactStats, weeks: readonly (Week | undefined)[], tz: string, now: number): StreakView {
  if (stats.streak === 0 && stats.streak_state === 'building') return { kind: 'empty' };
  return { kind: 'band', props: propsOf(stats.streak_state, stats.streak, () => riskHoursLeft(weeks, tz, now)) };
}
