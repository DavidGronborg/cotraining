import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import * as api from '../../lib/api/checkin';
import { ApiError } from '../../lib/api/http';
import { useSession } from '../../lib/auth/session';
import { opaque, PACT_ID, session, USER_B } from '../../lib/testing/fixtures';
import { pactPlanKey } from '../plan/queries';
import { pactRecapKey } from '../recap/queries';
import { statsKey } from '../streak/queries';
import {
  sessionKey,
  useApproveSession,
  useDisputeSession,
  useEndSession,
  useSessionById,
  useStartSession,
} from './queries';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/checkin', () => ({
  ...jest.requireActual('../../lib/api/checkin'),
  getSession: jest.fn(),
  startSession: jest.fn(),
  endSession: jest.fn(),
  approveSession: jest.fn(),
  disputeSession: jest.fn(),
}));

const mocked = api as jest.Mocked<typeof api>;
const realAuthed = useSession.getState().authed;
const bearer = opaque('access');
const BASE = 'http://api.synthetic.test';
const ID = session().id;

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

describe('the check-in queries', () => {
  it('reads one session by id through authed', async () => {
    mocked.getSession.mockResolvedValue(session());
    const { result } = await renderHook(() => useSessionById(ID), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mocked.getSession).toHaveBeenCalledWith(BASE, bearer, ID);
    keysHoldNoBearer();
  });

  it('asks nothing without an id', async () => {
    await renderHook(() => useSessionById(undefined), { wrapper });
    await renderHook(() => useSessionById(''), { wrapper });
    expect(mocked.getSession).not.toHaveBeenCalled();
  });

  it('an approve writes the answer into the session key and reads every week of the pact again', async () => {
    const approved = session({ user_id: USER_B, status: 'verified', verdict_source: 'partner' });
    mocked.approveSession.mockResolvedValue(approved);
    const spy = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => useApproveSession(PACT_ID), { wrapper });
    await act(async () => {
      await result.current.mutateAsync({ sessionId: ID });
    });
    expect(mocked.approveSession).toHaveBeenCalledWith(BASE, bearer, ID);
    expect(client.getQueryData(sessionKey(ID))).toEqual(approved);
    expect(spy).toHaveBeenCalledWith({ queryKey: pactPlanKey(PACT_ID) });
    expect(spy).toHaveBeenCalledWith({ queryKey: sessionKey(ID) });
    // A verdict moves XP and the streak state: the stats and recaps are read again (wp6-streak-recap-mobile).
    expect(spy).toHaveBeenCalledWith({ queryKey: statsKey(PACT_ID) });
    expect(spy).toHaveBeenCalledWith({ queryKey: pactRecapKey(PACT_ID) });
    keysHoldNoBearer();
  });

  it('a refused approve (409 illegal_transition) still reads the weeks and the session again', async () => {
    mocked.approveSession.mockRejectedValue(new ApiError('http', 'x', 409, 'illegal_transition'));
    const spy = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => useApproveSession(PACT_ID), { wrapper });
    await act(async () => {
      await result.current.mutateAsync({ sessionId: ID }).catch(() => undefined);
    });
    expect(spy).toHaveBeenCalledWith({ queryKey: pactPlanKey(PACT_ID) });
    expect(spy).toHaveBeenCalledWith({ queryKey: sessionKey(ID) });
  });

  it('start, end and dispute call their routes with the session id', async () => {
    mocked.startSession.mockResolvedValue(session({ status: 'live' }));
    mocked.endSession.mockResolvedValue(session({ status: 'submitted' }));
    mocked.disputeSession.mockResolvedValue(session({ status: 'disputed' }));
    const start = await renderHook(() => useStartSession(PACT_ID), { wrapper });
    const end = await renderHook(() => useEndSession(PACT_ID), { wrapper });
    const dispute = await renderHook(() => useDisputeSession(PACT_ID), { wrapper });
    await act(async () => {
      await start.result.current.mutateAsync({ sessionId: ID });
      await end.result.current.mutateAsync({ sessionId: ID });
      await dispute.result.current.mutateAsync({ sessionId: ID, reason: 'synthetic reason' });
    });
    expect(mocked.startSession).toHaveBeenCalledWith(BASE, bearer, ID);
    expect(mocked.endSession).toHaveBeenCalledWith(BASE, bearer, ID);
    expect(mocked.disputeSession).toHaveBeenCalledWith(BASE, bearer, ID, 'synthetic reason');
    keysHoldNoBearer();
  });
});
