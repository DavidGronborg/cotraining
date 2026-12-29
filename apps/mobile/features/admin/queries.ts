// The admin queue's data (W10, wp9-report-block-admin; screen 25), through TanStack Query. The bearer is the admin
// token of lib/auth/admin-session.ts (memory only), never the member session's: the admin routes refuse a member
// token (404). Any 404 from an admin call means the admin token is gone or expired: the screen clears it and asks
// for the sign-in again. The queue is never kept after it is unobserved (`gcTime: 0`).
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import {
  type AdminReport,
  adminSignIn,
  closeReport,
  listReports,
  placeHold,
  releaseHold,
  type ReportOutcome,
} from '../../lib/api/admin';
import { apiBaseUrl } from '../../lib/api/config';
import { useAdminSession } from '../../lib/auth/admin-session';
import type { PendingCredential } from '../../lib/auth/session';

export const ADMIN_REPORTS_KEY = ['admin', 'reports'] as const;

export function useAdminReports(token: string | null) {
  return useQuery({
    queryKey: ADMIN_REPORTS_KEY,
    queryFn: () => listReports(apiBaseUrl(), token ?? ''),
    enabled: token !== null,
    retry: false,
    gcTime: 0,
  });
}

/** Exchange a provider credential for an admin token, kept in memory from `now` (ms) for its lifetime. */
export function useAdminSignIn(now: () => number) {
  const set = useAdminSession((s) => s.set);
  return useMutation({
    mutationFn: (credential: PendingCredential) =>
      adminSignIn(apiBaseUrl(), { provider: credential.provider, id_token: credential.idToken, nonce: credential.nonce }),
    onSuccess: (answer) => set(answer.access_token, answer.expires_in, now()),
  });
}

export type AdminCommand =
  | { kind: 'close'; reportId: string; outcome: ReportOutcome }
  | { kind: 'hold'; reportId: string }
  | { kind: 'release'; reportId: string };

function run(token: string, command: AdminCommand): Promise<AdminReport> {
  const base = apiBaseUrl();
  if (command.kind === 'close') return closeReport(base, token, command.reportId, command.outcome);
  if (command.kind === 'hold') return placeHold(base, token, command.reportId);
  return releaseHold(base, token, command.reportId);
}

/** Close, hold or release; the queue is read again whatever the answer (a 409 means the report moved on). */
export function useAdminCommand(token: string | null) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (command: AdminCommand) => run(token ?? '', command),
    onSettled: () => client.invalidateQueries({ queryKey: ADMIN_REPORTS_KEY }),
  });
}
