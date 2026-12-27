import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ApiError } from '../../lib/api/http';
import * as api from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { opaque, PACT_ID, session, week } from '../../lib/testing/fixtures';
import { pactRecapKey } from '../recap/queries';
import { statsKey } from '../streak/queries';
import { pactPlanKey, useCurrentWeek, usePutPlan, useRequestReschedule, useRespondReschedule, useWeek } from './queries';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/planning', () => ({
  ...jest.requireActual('../../lib/api/planning'),
  getCurrentWeek: jest.fn(),
  getWeek: jest.fn(),
  putWeekPlan: jest.fn(),
  requestReschedule: jest.fn(),
  respondReschedule: jest.fn(),
}));

const mocked = api as jest.Mocked<typeof api>;
const realAuthed = useSession.getState().authed;
const bearer = opaque('access');
const BASE = 'http://api.synthetic.test';

let client: QueryClient;
function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  useSession.setState({ authed: async (call) => call(bearer) });
});

afterEach(() => {
  client.clear();
  useSession.setState({ authed: realAuthed });
});

function keysHoldNoBearer() {
  const keys = client.getQueryCache().getAll().map((q) => JSON.stringify(q.queryKey));
  for (const k of keys) expect(k).not.toContain(bearer);
}

describe('the plan queries', () => {
  it('reads the current week of the pact through authed', async () => {
    mocked.getCurrentWeek.mockResolvedValue(week());
    const { result } = await renderHook(() => useCurrentWeek(PACT_ID), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mocked.getCurrentWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID);
    keysHoldNoBearer();
  });

  it('asks nothing without a pact id or while disabled', async () => {
    await renderHook(() => useCurrentWeek(undefined), { wrapper });
    await renderHook(() => useCurrentWeek(PACT_ID, false), { wrapper });
    expect(mocked.getCurrentWeek).not.toHaveBeenCalled();
  });

  it('does not ask again for a week outside the pact', async () => {
    mocked.getWeek.mockRejectedValue(new ApiError('not-found', 'x', 404));
    const { result } = await renderHook(() => useWeek(PACT_ID, '2027-03-29'), { wrapper });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(mocked.getWeek).toHaveBeenCalledTimes(1);
    expect(mocked.getWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID, '2027-03-29');
  });

  it('a saved plan invalidates every week of the pact', async () => {
    mocked.putWeekPlan.mockResolvedValue(week());
    const spy = jest.spyOn(client, 'invalidateQueries');
    const slots = [{ start_at: '2027-03-23T07:00:00Z', label: 'Workout', tags: [] }];
    const { result } = await renderHook(() => usePutPlan(PACT_ID, '2027-03-22'), { wrapper });
    await act(async () => {
      await result.current.mutateAsync(slots);
    });
    expect(mocked.putWeekPlan).toHaveBeenCalledWith(BASE, bearer, PACT_ID, '2027-03-22', slots);
    expect(spy).toHaveBeenCalledWith({ queryKey: pactPlanKey(PACT_ID) });
    keysHoldNoBearer();
  });

  it('a saved plan also reads the pact stats and recaps again (wp6-streak-recap-mobile)', async () => {
    mocked.putWeekPlan.mockResolvedValue(week());
    const spy = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => usePutPlan(PACT_ID, '2027-03-22'), { wrapper });
    await act(async () => {
      await result.current.mutateAsync([]);
    });
    expect(spy).toHaveBeenCalledWith({ queryKey: statsKey(PACT_ID) });
    expect(spy).toHaveBeenCalledWith({ queryKey: pactRecapKey(PACT_ID) });
  });

  it('asks for and answers a reschedule', async () => {
    mocked.requestReschedule.mockResolvedValue(session());
    mocked.respondReschedule.mockRejectedValue(new ApiError('http', 'x', 409, 'window_closed'));
    const spy = jest.spyOn(client, 'invalidateQueries');
    const ask = await renderHook(() => useRequestReschedule(PACT_ID), { wrapper });
    await act(async () => {
      await ask.result.current.mutateAsync({ sessionId: 's1', newStartAt: '2027-03-24T16:00:00Z' });
    });
    expect(mocked.requestReschedule).toHaveBeenCalledWith(BASE, bearer, 's1', '2027-03-24T16:00:00Z');
    const answer = await renderHook(() => useRespondReschedule(PACT_ID), { wrapper });
    await act(async () => {
      await answer.result.current.mutateAsync({ sessionId: 's2', approve: true }).catch(() => undefined);
    });
    expect(mocked.respondReschedule).toHaveBeenCalledWith(BASE, bearer, 's2', true);
    // Refused or not, the week is read again (and, since wp6-streak-recap-mobile, the stats and recaps with it).
    const weekReads = spy.mock.calls.filter(([f]) => JSON.stringify(f?.queryKey) === JSON.stringify(pactPlanKey(PACT_ID)));
    expect(weekReads).toHaveLength(2);
    expect(spy).toHaveBeenCalledWith({ queryKey: statsKey(PACT_ID) });
  });
});
