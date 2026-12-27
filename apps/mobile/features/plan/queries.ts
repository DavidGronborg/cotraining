// The planning data the plan screen reads, through TanStack Query. Every call goes through the session's `authed`
// (one refresh on a 401, sign-out on a second); no hook reads the token store. Keys hold a pact id and a date
// only, never a credential. A successful plan or reschedule invalidates every week of the pact, so both weeks
// shown and the partner's view of them are read again, and the pact's stats and recaps (wp6-streak-recap-mobile).
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { apiBaseUrl } from '../../lib/api/config';
import {
  getCurrentWeek,
  getWeek,
  planningErrorKind,
  putWeekPlan,
  requestReschedule,
  respondReschedule,
  type Slot,
} from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { pactRecapKey } from '../recap/queries';
import { statsKey } from '../streak/queries';

export const PLAN_KEY = ['plan'] as const;
export const pactPlanKey = (pactId: string) => ['plan', pactId] as const;
export const currentWeekKey = (pactId: string) => ['plan', pactId, 'current'] as const;
export const weekKey = (pactId: string, weekStart: string) => ['plan', pactId, weekStart] as const;

/** Read the pact's weeks again, and its stats and recaps, which move with them. Not awaited. */
function invalidatePact(client: ReturnType<typeof useQueryClient>, pactId: string) {
  const plan = client.invalidateQueries({ queryKey: pactPlanKey(pactId) });
  void client.invalidateQueries({ queryKey: statsKey(pactId) });
  void client.invalidateQueries({ queryKey: pactRecapKey(pactId) });
  return plan;
}

export function useCurrentWeek(pactId: string | undefined, enabled = true) {
  const authed = useSession((s) => s.authed);
  return useQuery({
    queryKey: currentWeekKey(pactId ?? ''),
    queryFn: () => authed((bearer) => getCurrentWeek(apiBaseUrl(), bearer, pactId ?? '')),
    enabled: enabled && pactId !== undefined,
  });
}

/** A week by its Monday. A 404 means the week is outside the pact: asking again will not change it. */
export function useWeek(pactId: string | undefined, weekStart: string | undefined, enabled = true) {
  const authed = useSession((s) => s.authed);
  return useQuery({
    queryKey: weekKey(pactId ?? '', weekStart ?? ''),
    queryFn: () => authed((bearer) => getWeek(apiBaseUrl(), bearer, pactId ?? '', weekStart ?? '')),
    enabled: enabled && pactId !== undefined && weekStart !== undefined,
    retry: (count, err) => planningErrorKind(err) !== 'not-found' && count < 2,
  });
}

export function usePutPlan(pactId: string, weekStart: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: (slots: Slot[]) => authed((bearer) => putWeekPlan(apiBaseUrl(), bearer, pactId, weekStart, slots)),
    onSuccess: () => invalidatePact(client, pactId),
  });
}

export function useRequestReschedule(pactId: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: ({ sessionId, newStartAt }: { sessionId: string; newStartAt: string }) =>
      authed((bearer) => requestReschedule(apiBaseUrl(), bearer, sessionId, newStartAt)),
    onSuccess: () => invalidatePact(client, pactId),
  });
}

export function useRespondReschedule(pactId: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: ({ sessionId, approve }: { sessionId: string; approve: boolean }) =>
      authed((bearer) => respondReschedule(apiBaseUrl(), bearer, sessionId, approve)),
    // A refusal (window_closed, already_answered) means the request moved on: read the week again either way.
    // Not awaited, so the answer settles at once and its row drops the keys before the refetch lands (RT3).
    onSettled: () => {
      void invalidatePact(client, pactId);
    },
  });
}
