// Deleting the account and requesting an export, through TanStack Query (W11, wp9-retract-and-retention-mobile; screen
// 22). Every call goes through the session's `authed` (one refresh on a 401, sign-out on a second); no hook reads the
// token store. The export id lives only in the mutation's result: the API has no route that lists a member's exports,
// and a new request within 60 minutes returns the same ready export (docs/DECISIONS.md W10 item 14 A3). After the
// deletion's 202 the deletion hook signs out once, in the mutation's own options: TanStack Query runs those whether or
// not a component still observes the mutation, so leaving Settings while the request runs does not lose the sign-out
// (review RT10, RT12). The sign-out is read at call time and not awaited, so success does not wait on its network call.
import { useMutation } from '@tanstack/react-query';

import { requestErasure, requestExport } from '../../lib/api/account';
import { apiBaseUrl } from '../../lib/api/config';
import { useSession } from '../../lib/auth/session';

export function useRequestErasure() {
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: () => authed((bearer) => requestErasure(apiBaseUrl(), bearer)),
    onSuccess: () => {
      void useSession.getState().signOut();
    },
  });
}

export function useRequestExport() {
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: () => authed((bearer) => requestExport(apiBaseUrl(), bearer)),
  });
}
