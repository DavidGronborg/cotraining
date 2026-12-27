// The pact stats screen 18 and Today's chip read, through TanStack Query. Every call goes through the session's
// `authed` (one refresh on a 401, sign-out on a second); no hook reads the token store. The key holds a pact id only,
// never a credential. A verdict or a plan change invalidates it (features/checkin/queries.ts, features/plan/queries.ts),
// since XP, reliability and the state move with them.
import { useQuery } from '@tanstack/react-query';

import { apiBaseUrl } from '../../lib/api/config';
import { getPactStats, statsErrorKind } from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';

export const statsKey = (pactId: string) => ['stats', pactId] as const;

/** The pact's stats. A 404 means the pact is not there or not mine: asking again will not change it. */
export function usePactStats(pactId: string | undefined, enabled = true) {
  const authed = useSession((s) => s.authed);
  return useQuery({
    queryKey: statsKey(pactId ?? ''),
    queryFn: () => authed((bearer) => getPactStats(apiBaseUrl(), bearer, pactId ?? '')),
    enabled: enabled && pactId !== undefined,
    retry: (count, err) => statsErrorKind(err) !== 'not-found' && statsErrorKind(err) !== 'shape' && count < 2,
  });
}
