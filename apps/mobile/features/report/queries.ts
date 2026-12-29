// Report and block, through TanStack Query (W10, wp9-report-block-admin; screen 23). Every call goes through the
// session's `authed` (one refresh on a 401, sign-out on a second); no hook reads the token store. A report changes
// nothing the member sees. A block ends the pact, but the screen keeps it until the member leaves the done state
// (`useLeaveBlockedPact`), so Report stays reachable after Block (review F-M2): then the pacts list is read again,
// which drops it, so the `hasPact` guard closes the pact routes (AC-8.5) and every pact-scoped read is forgotten.
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useCallback } from 'react';

import { apiBaseUrl } from '../../lib/api/config';
import { blockPartner } from '../../lib/api/pact';
import { fileReport, type ReportCreate } from '../../lib/api/report';
import { useSession } from '../../lib/auth/session';
import { PACTS_KEY } from '../pact/queries';
import { pactPlanKey } from '../plan/queries';

export function useFileReport() {
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: (body: ReportCreate) => authed((bearer) => fileReport(apiBaseUrl(), bearer, body)),
  });
}

export function useBlockPartner(pactId: string) {
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: () => authed((bearer) => blockPartner(apiBaseUrl(), bearer, pactId)),
  });
}

/** After a block: forget the ended pact's reads and read the pacts list again, which drops it. */
export function useLeaveBlockedPact(pactId: string): () => Promise<void> {
  const client = useQueryClient();
  return useCallback(async () => {
    client.removeQueries({ queryKey: pactPlanKey(pactId) });
    await client.invalidateQueries({ queryKey: PACTS_KEY });
  }, [client, pactId]);
}
