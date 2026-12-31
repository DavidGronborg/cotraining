// The check-in data, through TanStack Query. Every call goes through the session's `authed` (one refresh on a 401,
// sign-out on a second); no hook reads the token store. Keys hold a session or pact id only, never a credential.
//
// Each command answers the session as it now stands: that answer is written into the session's key, and every week
// of the pact is read again (`['plan', pactId]`), with the pact's stats and recaps, so Plan week, Today and the pact profile show the new state. A
// refused command reads them again too, because a refusal usually means the session moved on (decided by the
// partner, auto-approved, or missed by the tick). The invalidation is not awaited, so a command settles at once.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import {
  approveSession,
  type CameraStartBody,
  checkinErrorKind,
  disputeSession,
  endSession,
  getSession,
  startCameraSession,
  startSession,
} from '../../lib/api/checkin';
import { apiBaseUrl } from '../../lib/api/config';
import type { PlannedSession } from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { pactPlanKey } from '../plan/queries';
import { pactRecapKey } from '../recap/queries';
import { statsKey } from '../streak/queries';

export const sessionKey = (sessionId: string) => ['session', sessionId] as const;

/** One session by id. A 404 means it is not there or not mine to see: asking again will not change it. */
export function useSessionById(sessionId: string | undefined, enabled = true) {
  const authed = useSession((s) => s.authed);
  return useQuery({
    queryKey: sessionKey(sessionId ?? ''),
    queryFn: () => authed((bearer) => getSession(apiBaseUrl(), bearer, sessionId ?? '')),
    enabled: enabled && sessionId !== undefined && sessionId.length > 0,
    retry: (count, err) => checkinErrorKind(err) !== 'not-found' && count < 2,
  });
}

type Command = (baseUrl: string, bearer: string, sessionId: string) => Promise<PlannedSession>;

function useCommand<V extends { sessionId: string }>(pactId: string, run: (bearer: string, v: V) => Promise<PlannedSession>) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: (v: V) => authed((bearer) => run(bearer, v)),
    onSuccess: (answer, v) => {
      client.setQueryData(sessionKey(v.sessionId), answer);
    },
    onSettled: (_answer, _err, v) => {
      void client.invalidateQueries({ queryKey: pactPlanKey(pactId) });
      void client.invalidateQueries({ queryKey: sessionKey(v.sessionId) });
      // A verdict moves XP, reliability and the streak state (wp6-streak-recap-mobile).
      void client.invalidateQueries({ queryKey: statsKey(pactId) });
      void client.invalidateQueries({ queryKey: pactRecapKey(pactId) });
    },
  });
}

function bare(call: Command) {
  return (bearer: string, { sessionId }: { sessionId: string }) => call(apiBaseUrl(), bearer, sessionId);
}

export function useStartSession(pactId: string) {
  return useCommand(pactId, bare(startSession));
}

/** The camera Start (W15a): the body carries the planned length and the consent sheet's version (features/session). */
export function useCameraStartSession(pactId: string) {
  return useCommand(pactId, (bearer, { sessionId, body }: { sessionId: string; body: CameraStartBody }) =>
    startCameraSession(apiBaseUrl(), bearer, sessionId, body),
  );
}

export function useEndSession(pactId: string) {
  return useCommand(pactId, bare(endSession));
}

export function useApproveSession(pactId: string) {
  return useCommand(pactId, bare(approveSession));
}

export function useDisputeSession(pactId: string) {
  return useCommand(pactId, (bearer, { sessionId, reason }: { sessionId: string; reason: string }) =>
    disputeSession(apiBaseUrl(), bearer, sessionId, reason),
  );
}
