// The one read screen 18 and Today's chip share: the pact stats through `usePactStats`, mapped by the pure `streakView`.
// The weeks the hours-left bound needs (this week and the week before) are read only while the server says at risk,
// through the same cached keys Today and Plan week use, so the chip adds no call in any other state. The clock ticks
// (useNow), so the hours move without a refetch.
import type { Pact } from '../../lib/api/pact';
import { previousWeekStart } from '../checkin/verdict';
import { useCurrentWeek, useWeek } from '../plan/queries';
import { useNow } from '../plan/useNow';
import { usePactStats } from './queries';
import { streakView } from './view';

export function useStreakView(pact: Pact | null | undefined) {
  const stats = usePactStats(pact?.id ?? undefined);
  const atRisk = stats.data?.streak_state === 'at_risk';
  const current = useCurrentWeek(pact?.id, atRisk);
  const prevStart = current.data ? previousWeekStart(current.data.week_start) : undefined;
  const previous = useWeek(pact?.id, prevStart, atRisk && current.data !== undefined);
  const now = useNow();
  const view =
    stats.data !== undefined && pact
      ? streakView(stats.data, [current.data, previous.data], pact.timezone, now)
      : undefined;
  return { stats, view };
}
