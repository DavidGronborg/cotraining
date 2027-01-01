// The live transport on a fake socket and jest's fake timers, no network (W16b, wp4-mobile-live-client): the token is
// the first frame and only there; subscriptions follow `ready`; the heartbeat; every close-code branch; a reconnect
// resyncs; close() stays closed; and nothing reaches a log. Rework round 2: a token failure while still signed in
// reconnects, a missing pong drops a half-open socket, and a late token of a replaced socket sends nothing. The
// negative controls of the token-first, sign-out, terminal-close and transient-token cases are recorded in the
// changes log (Rework 2).
import { opaque } from '../../lib/testing/fixtures';
import { BACKOFF_CAP_MS, BACKOFF_FLOOR_MS, backoffMs, HEARTBEAT_MS, PONG_TIMEOUT_MS } from './backoff';
import { defaultTimers, LiveClient, type LiveStatus, MAX_TOPICS } from './client';
import { fakeFactory } from './fake-socket';
import type { ServerFrame } from './frames';

const URL = 'ws://api.synthetic.test/v1/live';
const PACT = '00000000-0000-7000-8000-0000000000a1';
const SESSION = '00000000-0000-7000-8000-0000000000c1';
const TOKEN = opaque('access');

/** Let the token promise and its callbacks settle. */
async function flush(): Promise<void> {
  for (let i = 0; i < 5; i += 1) await Promise.resolve();
}

function setup(token: () => Promise<string> = jest.fn(async () => TOKEN), signedIn: () => boolean = () => true) {
  const sockets = fakeFactory();
  const frames: ServerFrame[] = [];
  const statuses: LiveStatus[] = [];
  const onResync = jest.fn();
  const client = new LiveClient({
    url: URL,
    socket: sockets.factory,
    token,
    signedIn,
    timers: defaultTimers,
    random: () => 0.5,
    onFrame: (f) => frames.push(f),
    onStatus: (s) => statuses.push(s),
    onResync,
  });
  client.follow({ pact_id: PACT });
  return { client, sockets, frames, statuses, onResync, token };
}

/** Open the newest socket, let the auth frame leave, and answer `ready`. */
async function handshake(sockets: ReturnType<typeof fakeFactory>): Promise<void> {
  sockets.last().serverOpen();
  await flush();
  sockets.last().serverSend({ type: 'ready' });
}

beforeEach(() => jest.useFakeTimers());
afterEach(() => {
  jest.clearAllTimers();
  jest.useRealTimers();
});

describe('LiveClient', () => {
  it('sends the token as the first frame, exactly, and never in the URL', async () => {
    const { client, sockets, statuses } = setup();
    client.open();
    expect(sockets.sockets).toHaveLength(1);
    expect(sockets.last().url).toBe(URL);
    expect(sockets.last().url).not.toContain(TOKEN);
    expect(sockets.last().sent).toEqual([]);
    sockets.last().serverOpen();
    await flush();
    expect(sockets.last().sent[0]).toBe(JSON.stringify({ type: 'auth', token: TOKEN }));
    expect(statuses).toEqual(['connecting', 'authenticating']);
  });

  it('sends nothing but auth before ready, then one subscribe per followed pact', async () => {
    const { client, sockets, statuses } = setup();
    client.follow({ pact_id: PACT });
    client.open();
    sockets.last().serverOpen();
    await flush();
    expect(sockets.last().frames()).toEqual([{ type: 'auth', token: TOKEN }]);
    sockets.last().serverSend({ type: 'ready' });
    expect(sockets.last().frames()).toEqual([{ type: 'auth', token: TOKEN }, { type: 'subscribe', pact_id: PACT }]);
    expect(statuses[statuses.length - 1]).toBe('ready');
    client.follow({ session_id: SESSION });
    expect(sockets.last().frames().at(-1)).toEqual({ type: 'subscribe', session_id: SESSION });
    client.unfollow({ session_id: SESSION });
    expect(sockets.last().frames().at(-1)).toEqual({ type: 'unsubscribe', session_id: SESSION });
  });

  it(`follows at most ${MAX_TOPICS} topics, the server's limit`, () => {
    const { client } = setup();
    for (let i = 1; i < MAX_TOPICS; i += 1) expect(client.follow({ session_id: `s-${i}` })).toBe(true);
    expect(client.follow({ session_id: 'one-too-many' })).toBe(false);
  });

  it('pings every heartbeat while ready, and stops when closed', async () => {
    const { client, sockets } = setup();
    client.open();
    await handshake(sockets);
    const pings = () => sockets.last().frames().filter((f) => (f as { type: string }).type === 'ping').length;
    jest.advanceTimersByTime(HEARTBEAT_MS - 1);
    expect(pings()).toBe(0);
    jest.advanceTimersByTime(1);
    expect(pings()).toBe(1);
    // A healthy server answers every ping, so the socket stays.
    for (let i = 0; i < 2; i += 1) {
      sockets.last().serverSend({ type: 'pong' });
      jest.advanceTimersByTime(HEARTBEAT_MS);
    }
    expect(sockets.sockets).toHaveLength(1);
    expect(pings()).toBe(3);
    client.close();
    jest.advanceTimersByTime(HEARTBEAT_MS * 4);
    expect(pings()).toBe(3);
  });

  it('reconnects a lost socket after the backoff, re-auths, re-subscribes and resyncs once', async () => {
    const { client, sockets, statuses, onResync } = setup();
    client.open();
    await handshake(sockets);
    expect(onResync).not.toHaveBeenCalled();
    sockets.last().serverClose(1006);
    expect(statuses[statuses.length - 1]).toBe('reconnecting');
    const delay = backoffMs(0, () => 0.5);
    jest.advanceTimersByTime(delay - 1);
    expect(sockets.sockets).toHaveLength(1);
    jest.advanceTimersByTime(1);
    expect(sockets.sockets).toHaveLength(2);
    sockets.last().serverOpen();
    await flush();
    // Through its connect and auth phases the status stays reconnecting, so the screen's notice timer is not reset.
    expect(statuses[statuses.length - 1]).toBe('reconnecting');
    sockets.last().serverSend({ type: 'ready' });
    expect(sockets.last().frames()).toEqual([{ type: 'auth', token: TOKEN }, { type: 'subscribe', pact_id: PACT }]);
    expect(onResync).toHaveBeenCalledTimes(1);
    expect(statuses[statuses.length - 1]).toBe('ready');
  });

  it.each([4408, 1013, 1006, 1000, 1011])('reconnects after close code %i', async (code) => {
    const { client, sockets } = setup();
    client.open();
    await handshake(sockets);
    sockets.last().serverClose(code);
    jest.advanceTimersByTime(BACKOFF_CAP_MS);
    expect(sockets.sockets).toHaveLength(2);
  });

  it('backs off further on each failed attempt, within the floor and the cap', async () => {
    const { client, sockets } = setup();
    client.open();
    sockets.last().serverClose(1006);
    jest.advanceTimersByTime(backoffMs(0, () => 0.5));
    expect(sockets.sockets).toHaveLength(2);
    sockets.last().serverClose(1006);
    jest.advanceTimersByTime(backoffMs(0, () => 0.5));
    expect(sockets.sockets).toHaveLength(2);
    jest.advanceTimersByTime(backoffMs(1, () => 0.5) - backoffMs(0, () => 0.5));
    expect(sockets.sockets).toHaveLength(3);
    for (let attempt = 0; attempt <= 20; attempt += 1) {
      for (const r of [0, 0.5, 0.999]) {
        const ms = backoffMs(attempt, () => r);
        expect(ms).toBeGreaterThanOrEqual(BACKOFF_FLOOR_MS);
        expect(ms).toBeLessThanOrEqual(BACKOFF_CAP_MS);
      }
    }
  });

  it('a resync frame resyncs', async () => {
    const { client, sockets, onResync } = setup();
    client.open();
    await handshake(sockets);
    sockets.last().serverSend({ type: 'resync' });
    expect(onResync).toHaveBeenCalledTimes(1);
  });

  it('passes a session frame on, and drops a pong', async () => {
    const { client, sockets, frames } = setup();
    client.open();
    await handshake(sockets);
    sockets.last().serverSend({ type: 'pong' });
    sockets.last().serverSend({ type: 'session.state', session_id: SESSION, pact_id: PACT, status: 'live' });
    expect(frames).toEqual([{ type: 'session.state', session_id: SESSION, pact_id: PACT, status: 'live' }]);
  });

  it('on 4401 reconnects at once with a fresh token, and a second 4401 in a row is terminal', async () => {
    const token = jest.fn(async () => TOKEN);
    const { client, sockets, statuses } = setup(token);
    client.open();
    await handshake(sockets);
    sockets.last().serverClose(4401);
    expect(sockets.sockets).toHaveLength(2);
    sockets.last().serverOpen();
    await flush();
    expect(token).toHaveBeenCalledTimes(2);
    sockets.last().serverClose(4401);
    expect(statuses[statuses.length - 1]).toBe('closed');
    jest.advanceTimersByTime(60_000);
    expect(sockets.sockets).toHaveLength(2);
  });

  it('a 4401 after a ready in between reconnects again (the token expiry every access_token_minutes)', async () => {
    const { client, sockets } = setup();
    client.open();
    await handshake(sockets);
    sockets.last().serverClose(4401);
    await handshake(sockets);
    sockets.last().serverClose(4401);
    expect(sockets.sockets).toHaveLength(3);
  });

  it.each([4409, 1008, 1009])('close code %i is terminal: no new socket', async (code) => {
    const { client, sockets, statuses } = setup();
    client.open();
    await handshake(sockets);
    sockets.last().serverClose(code);
    expect(statuses[statuses.length - 1]).toBe('closed');
    jest.advanceTimersByTime(60_000);
    expect(sockets.sockets).toHaveLength(1);
  });

  it('close() during a pending backoff makes no new socket, and open() after it does nothing', async () => {
    const { client, sockets, statuses } = setup();
    client.open();
    await handshake(sockets);
    sockets.last().serverClose(1006);
    client.close();
    jest.advanceTimersByTime(60_000);
    client.open();
    expect(sockets.sockets).toHaveLength(1);
    expect(statuses[statuses.length - 1]).toBe('closed');
  });

  it('close() closes the socket normally, and a late callback of it does nothing', async () => {
    const { client, sockets, frames, onResync } = setup();
    client.open();
    await handshake(sockets);
    const socket = sockets.last();
    client.close();
    expect(socket.closedWith).toBe(1000);
    socket.serverSend({ type: 'resync' });
    socket.serverSend({ type: 'session.state', session_id: SESSION, pact_id: PACT, status: 'live' });
    socket.serverClose(1006);
    jest.advanceTimersByTime(60_000);
    expect(frames).toEqual([]);
    expect(onResync).not.toHaveBeenCalled();
    expect(sockets.sockets).toHaveLength(1);
  });

  it('a token that cannot be had (the session ended) closes for good without sending anything', async () => {
    const { client, sockets, statuses } = setup(
      jest.fn(async () => Promise.reject(new Error('signed out'))),
      () => false,
    );
    client.open();
    sockets.last().serverOpen();
    await flush();
    expect(sockets.last().sent).toEqual([]);
    expect(sockets.last().closedWith).toBe(1000);
    expect(statuses[statuses.length - 1]).toBe('closed');
    jest.advanceTimersByTime(60_000);
    expect(sockets.sockets).toHaveLength(1);
  });

  it('a token that fails while still signed in (a network error on refresh) reconnects after the backoff', async () => {
    let fail = true;
    const token = jest.fn(async () => (fail ? Promise.reject(new Error('network')) : TOKEN));
    const { client, sockets, statuses, onResync } = setup(token, () => true);
    client.open();
    sockets.last().serverOpen();
    await flush();
    const first = sockets.last();
    expect(first.sent).toEqual([]);
    expect(first.closedWith).toBe(1000);
    expect(statuses[statuses.length - 1]).toBe('reconnecting');
    // A late close of the dropped socket schedules nothing of its own.
    first.serverClose(1006);
    fail = false;
    jest.advanceTimersByTime(backoffMs(0, () => 0.5));
    expect(sockets.sockets).toHaveLength(2);
    await handshake(sockets);
    expect(sockets.last().frames()).toEqual([{ type: 'auth', token: TOKEN }, { type: 'subscribe', pact_id: PACT }]);
    expect(statuses[statuses.length - 1]).toBe('ready');
    expect(onResync).toHaveBeenCalledTimes(1);
    jest.advanceTimersByTime(BACKOFF_CAP_MS);
    expect(sockets.sockets).toHaveLength(2);
  });

  it('a ping with no pong in time drops the half-open socket and reconnects; a pong in time keeps it', async () => {
    const { client, sockets, statuses } = setup();
    client.open();
    await handshake(sockets);
    jest.advanceTimersByTime(HEARTBEAT_MS);
    sockets.last().serverSend({ type: 'pong' });
    jest.advanceTimersByTime(PONG_TIMEOUT_MS);
    expect(statuses[statuses.length - 1]).toBe('ready');
    expect(sockets.last().closedWith).toBeNull();
    jest.advanceTimersByTime(HEARTBEAT_MS - PONG_TIMEOUT_MS);
    jest.advanceTimersByTime(PONG_TIMEOUT_MS - 1);
    expect(statuses[statuses.length - 1]).toBe('ready');
    jest.advanceTimersByTime(1);
    expect(sockets.sockets[0]?.closedWith).toBe(1000);
    expect(statuses[statuses.length - 1]).toBe('reconnecting');
    jest.advanceTimersByTime(backoffMs(0, () => 0.5));
    expect(sockets.sockets).toHaveLength(2);
  });

  it('a token that settles after its socket was replaced sends nothing on either socket', async () => {
    const pending: ((t: string) => void)[] = [];
    const token = jest.fn(() => new Promise<string>((resolve) => pending.push(resolve)));
    const { client, sockets } = setup(token);
    client.open();
    const first = sockets.last();
    first.serverOpen();
    first.serverClose(1006);
    jest.advanceTimersByTime(backoffMs(0, () => 0.5));
    expect(sockets.sockets).toHaveLength(2);
    pending[0]?.('stale-token');
    await flush();
    expect(first.sent).toEqual([]);
    expect(sockets.last().sent).toEqual([]);
    sockets.last().serverOpen();
    pending[1]?.(TOKEN);
    await flush();
    expect(sockets.last().frames()).toEqual([{ type: 'auth', token: TOKEN }]);
  });

  it('drops an unknown or malformed frame without throwing', async () => {
    const { client, sockets, frames } = setup();
    client.open();
    await handshake(sockets);
    expect(() => {
      sockets.last().serverSend('{"type":');
      sockets.last().serverSend({ type: 'snap.ready', session_id: SESSION });
      sockets.last().serverSend({ type: 'session.state', session_id: SESSION });
      sockets.last().onmessage?.({ data: new Uint8Array([1, 2]) });
    }).not.toThrow();
    expect(frames).toEqual([]);
  });

  it('ignores every frame but ready before ready', async () => {
    const { client, sockets, frames, onResync } = setup();
    client.open();
    sockets.last().serverOpen();
    await flush();
    sockets.last().serverSend({ type: 'resync' });
    sockets.last().serverSend({ type: 'session.state', session_id: SESSION, pact_id: PACT, status: 'live' });
    expect(frames).toEqual([]);
    expect(onResync).not.toHaveBeenCalled();
  });

  it('logs nothing: no token, no frame text, no error', async () => {
    const spies = (['log', 'info', 'warn', 'error', 'debug'] as const).map((m) => jest.spyOn(console, m).mockImplementation(() => {}));
    try {
      const { client, sockets } = setup();
      client.open();
      await handshake(sockets);
      sockets.last().serverSend({ type: 'session.state', session_id: SESSION, pact_id: PACT, status: 'live' });
      sockets.last().serverSend('not json');
      sockets.last().serverSend({ type: 'error', code: 'not_found' });
      sockets.last().serverClose(4401);
      await handshake(sockets);
      sockets.last().serverClose(1006);
      jest.advanceTimersByTime(BACKOFF_CAP_MS);
      sockets.last().serverClose(4409);
      const failing = setup(jest.fn(async () => Promise.reject(new Error(TOKEN))));
      failing.client.open();
      failing.sockets.last().serverOpen();
      await flush();
      for (const spy of spies) expect(spy).not.toHaveBeenCalled();
    } finally {
      for (const spy of spies) spy.mockRestore();
    }
  });
});
