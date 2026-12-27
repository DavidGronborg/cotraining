import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ApiError } from '../../lib/api/http';
import * as api from '../../lib/api/rescue';
import { useSession } from '../../lib/auth/session';
import { opaque, PACT_ID, session, USER_A } from '../../lib/testing/fixtures';
import { sessionKey } from '../checkin/queries';
import { pactPlanKey } from '../plan/queries';
import { useRescueSession } from './queries';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/rescue', () => ({ ...jest.requireActual('../../lib/api/rescue'), rescueSession: jest.fn() }));

const mocked = api as jest.Mocked<typeof api>;
const realAuthed = useSession.getState().authed;
const bearer = opaque('access');
const BASE = 'http://api.synthetic.test';
const MISSED_ID = 'synthetic-missed-1';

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
  for (const q of client.getQueryCache().getAll()) expect(JSON.stringify(q.queryKey)).not.toContain(bearer);
}

describe('the rescue claim', () => {
  it('claims through authed, caches the rescue row under its own id and reads the weeks and the miss again', async () => {
    const row = session({ id: 'synthetic-rescue-1', user_id: USER_A, status: 'due', label: '', rescue_of: MISSED_ID });
    mocked.rescueSession.mockResolvedValue(row);
    const spy = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => useRescueSession(PACT_ID), { wrapper });
    await act(async () => {
      await result.current.mutateAsync({ sessionId: MISSED_ID });
    });
    expect(mocked.rescueSession).toHaveBeenCalledWith(BASE, bearer, MISSED_ID);
    expect(client.getQueryData(sessionKey('synthetic-rescue-1'))).toEqual(row);
    expect(client.getQueryData(sessionKey(MISSED_ID))).toBeUndefined();
    expect(spy).toHaveBeenCalledWith({ queryKey: pactPlanKey(PACT_ID) });
    expect(spy).toHaveBeenCalledWith({ queryKey: sessionKey(MISSED_ID) });
    keysHoldNoBearer();
  });

  it('a refused claim (409 no_rescue_available) still reads the weeks and the miss again', async () => {
    mocked.rescueSession.mockRejectedValue(new ApiError('http', 'x', 409, 'no_rescue_available'));
    const spy = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => useRescueSession(PACT_ID), { wrapper });
    await act(async () => {
      await result.current.mutateAsync({ sessionId: MISSED_ID }).catch(() => {});
    });
    expect(spy).toHaveBeenCalledWith({ queryKey: pactPlanKey(PACT_ID) });
    expect(spy).toHaveBeenCalledWith({ queryKey: sessionKey(MISSED_ID) });
  });
});
