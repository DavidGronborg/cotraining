// The week recap screen 20 reads, through TanStack Query. Every call goes through the session's `authed`; no hook reads
// the token store. Keys hold a pact id and a date only, never a credential. The screen enables the recap only once the
// week read says the week is closed (features/recap/view.ts `isClosedWeek`), so an open week's recap is never asked for.
import { useQuery } from '@tanstack/react-query';

import { apiBaseUrl } from '../../lib/api/config';
import { getWeekRecap, statsErrorKind } from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';

export const pactRecapKey = (pactId: string) => ['recap', pactId] as const;
export const recapKey = (pactId: string, weekStart: string) => ['recap', pactId, weekStart] as const;

/** One week's recap. A 404 means the week has no row or the pact is not mine: asking again will not change it. */
export function useWeekRecap(pactId: string | undefined, weekStart: string | undefined, enabled: boolean) {
  const authed = useSession((s) => s.authed);
  return useQuery({
    queryKey: recapKey(pactId ?? '', weekStart ?? ''),
    queryFn: () => authed((bearer) => getWeekRecap(apiBaseUrl(), bearer, pactId ?? '', weekStart ?? '')),
    enabled: enabled && pactId !== undefined && weekStart !== undefined,
    retry: (count, err) => statsErrorKind(err) !== 'not-found' && statsErrorKind(err) !== 'shape' && count < 2,
  });
}
