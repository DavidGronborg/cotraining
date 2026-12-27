// The rescue claim, through TanStack Query (the pattern of features/checkin/queries.ts). The call goes through the
// session's `authed` (one refresh on a 401, sign-out on a second); no hook reads the token store, and no key holds a
// credential.
//
// The answer is the new rescue row, a session of its own: it is written into its own session key, so the screen can
// show its Start before the week's refetch lands. Every week of the pact is read again (`['plan', pactId]`), so the
// row shows in `week.rescues` on the rescue screen, Today and Plan week, and the missed session is read again. A
// refused claim reads them again too, because a refusal usually means the week moved on (claimed by another, the
// allowance used, the window closed). The invalidation is not awaited, so the claim settles at once.
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { apiBaseUrl } from '../../lib/api/config';
import { rescueSession } from '../../lib/api/rescue';
import { useSession } from '../../lib/auth/session';
import { sessionKey } from '../checkin/queries';
import { pactPlanKey } from '../plan/queries';

export function useRescueSession(pactId: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: ({ sessionId }: { sessionId: string }) => authed((bearer) => rescueSession(apiBaseUrl(), bearer, sessionId)),
    onSuccess: (answer) => {
      client.setQueryData(sessionKey(answer.id), answer);
    },
    onSettled: (_answer, _err, v) => {
      void client.invalidateQueries({ queryKey: pactPlanKey(pactId) });
      void client.invalidateQueries({ queryKey: sessionKey(v.sessionId) });
    },
  });
}
