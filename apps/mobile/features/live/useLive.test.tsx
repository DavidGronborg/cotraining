// useLive on a fake socket with a synthetic signed-in session, no network (W16b, wp4-mobile-live-client): no socket
// without a session or a pact; the token comes from `authed`; a frame of this pact reads the week and the session
// again; a reconnect resyncs the week; the reconnecting notice waits 5 s; sign-out, unmount and the pact going away
// close the socket. Rework round 2: a channel that ends for good (a terminal close, an error frame, an unsubscribed
// of this pact) reads the week once more and says `stopped`, and `resume()` opens a new socket; a token failure
// while still signed in reconnects.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { useSession } from '../../lib/auth/session';
import { opaque, PACT_ID } from '../../lib/testing/fixtures';
import { sessionKey } from '../checkin/queries';
import { currentWeekKey } from '../plan/queries';
import { BACKOFF_CAP_MS, RECONNECTING_NOTICE_MS } from './backoff';
import { fakeFactory } from './fake-socket';
import { useLive } from './useLive';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));

const SESSION = '00000000-0000-7000-8000-0000000000c1';
const OTHER_PACT = '00000000-0000-7000-8000-0000000000a2';
const TOKEN = opaque('access');
const realAuthed = useSession.getState().authed;
let client: QueryClient;
let sockets: ReturnType<typeof fakeFactory>;
let deps: { socket: ReturnType<typeof fakeFactory>['factory']; random: () => number };
const calls = jest.fn();
const authed = async <T,>(call: (bearer: string) => Promise<T>): Promise<T> => {
  calls();
  return call(TOKEN);
};

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

async function flush(): Promise<void> {
  await act(async () => {
    for (let i = 0; i < 5; i += 1) await Promise.resolve();
  });
}

async function handshake(): Promise<void> {
  await act(async () => sockets.last().serverOpen());
  await flush();
  await act(async () => sockets.last().serverSend({ type: 'ready' }));
}

beforeEach(() => {
  jest.useFakeTimers();
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  sockets = fakeFactory();
  deps = { socket: sockets.factory, random: () => 0.5 };
  useSession.setState({ status: 'signed-in', authed });
});

afterEach(() => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
  jest.clearAllTimers();
  jest.useRealTimers();
});

describe('useLive', () => {
  it('makes no socket while signed out', async () => {
    useSession.setState({ status: 'signed-out' });
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    expect(sockets.sockets).toHaveLength(0);
    expect(result.current).toMatchObject({ status: 'idle', reconnecting: false, stopped: false });
  });

  it('makes no socket without a pact', async () => {
    await renderHook(() => useLive(undefined, deps), { wrapper });
    expect(sockets.sockets).toHaveLength(0);
  });

  it('authenticates with the token from authed and follows the pact', async () => {
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    expect(sockets.sockets).toHaveLength(1);
    expect(sockets.last().url).toBe('ws://api.synthetic.test/v1/live');
    await handshake();
    expect(calls).toHaveBeenCalledTimes(1);
    expect(sockets.last().frames()).toEqual([{ type: 'auth', token: TOKEN }, { type: 'subscribe', pact_id: PACT_ID }]);
    expect(result.current.status).toBe('ready');
  });

  it("reads the week and the session again on a session frame of this pact, and ignores another pact's", async () => {
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await handshake();
    await act(async () =>
      sockets.last().serverSend({ type: 'session.state', session_id: SESSION, pact_id: OTHER_PACT, status: 'live' }),
    );
    expect(invalidate).not.toHaveBeenCalled();
    await act(async () => sockets.last().serverSend({ type: 'session.state', session_id: SESSION, pact_id: PACT_ID, status: 'live' }));
    expect(invalidate).toHaveBeenCalledWith({ queryKey: currentWeekKey(PACT_ID) });
    expect(invalidate).toHaveBeenCalledWith({ queryKey: sessionKey(SESSION) });
  });

  it('reads the week again after a reconnect and after a resync frame', async () => {
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await handshake();
    await act(async () => sockets.last().serverClose(1006));
    await act(async () => jest.advanceTimersByTime(BACKOFF_CAP_MS));
    expect(sockets.sockets).toHaveLength(2);
    expect(invalidate).not.toHaveBeenCalled();
    await handshake();
    expect(invalidate).toHaveBeenCalledTimes(1);
    expect(invalidate).toHaveBeenLastCalledWith({ queryKey: currentWeekKey(PACT_ID) });
    await act(async () => sockets.last().serverSend({ type: 'resync' }));
    expect(invalidate).toHaveBeenCalledTimes(2);
  });

  it('says reconnecting only once a reconnect has lasted 5 s, and not after ready', async () => {
    // The reconnect's new socket never opens, so the reconnect is still running at 5 s.
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await handshake();
    await act(async () => sockets.last().serverClose(1006));
    await act(async () => sockets.last().serverClose(1006)); // a repeated close of the lost socket: ignored
    expect(result.current).toMatchObject({ status: 'reconnecting', reconnecting: false });
    await act(async () => jest.advanceTimersByTime(RECONNECTING_NOTICE_MS - 100));
    expect(result.current.reconnecting).toBe(false);
    await act(async () => jest.advanceTimersByTime(100));
    expect(result.current.reconnecting).toBe(true);
    await act(async () => jest.advanceTimersByTime(BACKOFF_CAP_MS));
    await handshake();
    expect(result.current).toMatchObject({ status: 'ready', reconnecting: false });
    // The next loss starts a fresh 5 s, not the old notice.
    await act(async () => sockets.last().serverClose(1006));
    expect(result.current.reconnecting).toBe(false);
  });

  it('closes the socket on sign-out and makes no new one', async () => {
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await handshake();
    const socket = sockets.last();
    await act(async () => useSession.setState({ status: 'signed-out' }));
    expect(socket.closedWith).toBe(1000);
    await act(async () => jest.advanceTimersByTime(60_000));
    expect(sockets.sockets).toHaveLength(1);
    expect(result.current.status).toBe('idle');
  });

  it('closes the socket when the pact goes away, normally, and makes no new one', async () => {
    const { result, rerender } = await renderHook(({ pact }: { pact: string | undefined }) => useLive(pact, deps), {
      wrapper,
      initialProps: { pact: PACT_ID as string | undefined },
    });
    await handshake();
    const socket = sockets.last();
    await act(async () => rerender({ pact: undefined }));
    expect(socket.closedWith).toBe(1000);
    await act(async () => jest.advanceTimersByTime(60_000));
    expect(sockets.sockets).toHaveLength(1);
    expect(result.current).toMatchObject({ status: 'idle', stopped: false });
  });

  it.each([
    ['close code 4409', async () => sockets.last().serverClose(4409)],
    ['an error frame', async () => sockets.last().serverSend({ type: 'error', code: 'not_found' })],
    ['an unsubscribed of this pact', async () => sockets.last().serverSend({ type: 'unsubscribed', topic: `pact:${PACT_ID}` })],
  ])('after %s it reads the week once more, says stopped, and resume() opens a new socket', async (_name, end) => {
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await handshake();
    expect(result.current.stopped).toBe(false);
    await act(end);
    expect(result.current).toMatchObject({ status: 'closed', stopped: true });
    expect(invalidate).toHaveBeenCalledTimes(1);
    expect(invalidate).toHaveBeenCalledWith({ queryKey: currentWeekKey(PACT_ID) });
    await act(async () => jest.advanceTimersByTime(60_000));
    expect(sockets.sockets).toHaveLength(1);
    await act(async () => result.current.resume());
    expect(sockets.sockets).toHaveLength(2);
    expect(result.current.stopped).toBe(false);
    await handshake();
    expect(result.current.status).toBe('ready');
  });

  it("an unsubscribed of another topic does not stop the channel", async () => {
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await handshake();
    await act(async () => sockets.last().serverSend({ type: 'unsubscribed', topic: `session:${SESSION}` }));
    expect(result.current).toMatchObject({ status: 'ready', stopped: false });
  });

  it('a token failure while still signed in reconnects, and does not say stopped', async () => {
    let fail = true;
    useSession.setState({
      authed: async <T,>(call: (bearer: string) => Promise<T>): Promise<T> => {
        if (fail) throw new Error('network');
        return call(TOKEN);
      },
    });
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await act(async () => sockets.last().serverOpen());
    await flush();
    expect(result.current).toMatchObject({ status: 'reconnecting', stopped: false });
    fail = false;
    await act(async () => jest.advanceTimersByTime(BACKOFF_CAP_MS));
    expect(sockets.sockets).toHaveLength(2);
    await handshake();
    expect(result.current.status).toBe('ready');
  });

  it('a token failure that signed the session out ends the channel without a new socket', async () => {
    useSession.setState({
      authed: async () => {
        useSession.setState({ status: 'signed-out' });
        throw new Error('unauthorized');
      },
    });
    const { result } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    const socket = sockets.last();
    await act(async () => socket.serverOpen());
    await flush();
    expect(socket.closedWith).toBe(1000);
    await act(async () => jest.advanceTimersByTime(60_000));
    expect(sockets.sockets).toHaveLength(1);
    expect(result.current.status).toBe('idle');
  });

  it('closes the socket on unmount', async () => {
    const { unmount } = await renderHook(() => useLive(PACT_ID, deps), { wrapper });
    await handshake();
    const socket = sockets.last();
    await act(async () => unmount());
    expect(socket.closedWith).toBe(1000);
    await act(async () => jest.advanceTimersByTime(60_000));
    expect(sockets.sockets).toHaveLength(1);
  });
});
