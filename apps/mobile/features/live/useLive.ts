// The live channel for one pact, as a hook (W16b, wp4-mobile-live-client). Mounted by screen 15 only, so the socket
// lives for that screen's lifetime (docs/DECISIONS.md W16b decision 2): it opens while the session is signed in and a
// pact is given, and closes on unmount, on sign-out (the status leaving `signed-in`, which also removes the guarded
// route) and when the pact goes away. The token comes only from `useSession.authed` (a refreshed one when it is about
// to expire), never from the token store.
//
// Frames are hints, REST is the truth (services/api/AGENTS.md "Live channel"): a `session.state` of this pact makes
// the current week and that session be read again, and a `ready` after a lost socket or a `resync` frame makes the
// week be read again. No frame's content is drawn. `reconnecting` turns true only once a reconnect has lasted
// RECONNECTING_NOTICE_MS (UX-SPEC 6 row 9), and false at the next `ready`.
//
// When the channel ends for good while the screen still watches (a terminal close code, or an `error` frame or an
// `unsubscribed` of this pact, after which no update would come), the week is read once more and `stopped` turns
// true, so the screen can say updates stopped; `resume()` opens a new client (rework round 2, docs/DECISIONS.md W16b
// decision 10).
import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { apiBaseUrl } from '../../lib/api/config';
import { useSession } from '../../lib/auth/session';
import { sessionKey } from '../checkin/queries';
import { currentWeekKey } from '../plan/queries';
import { RECONNECTING_NOTICE_MS } from './backoff';
import { defaultTimers, LiveClient, type LiveSocket, type LiveStatus, type SocketFactory, type Timers } from './client';
import { topicKey } from './frames';
import { liveUrl } from './url';

/** The runtime's socket. Tests pass a fake factory instead. */
const runtimeSocket: SocketFactory = (url) => new WebSocket(url) as unknown as LiveSocket;
const runtimeRandom = () => Math.random();

/** Test seams. Each must keep its identity across renders (a module constant): a new one reconnects. */
export type LiveDeps = { socket?: SocketFactory; timers?: Timers; random?: () => number };

export type Live = { status: LiveStatus; reconnecting: boolean; stopped: boolean; resume: () => void };

/** A status with the number of status changes so far, so a notice timer belongs to one stretch of reconnecting. */
type Tracked = { status: LiveStatus; stretch: number };

export function useLive(pactId: string | undefined, deps: LiveDeps = {}): Live {
  const queries = useQueryClient();
  const signedIn = useSession((s) => s.status === 'signed-in');
  const authed = useSession((s) => s.authed);
  const socket = deps.socket ?? runtimeSocket;
  const timers = deps.timers ?? defaultTimers;
  const random = deps.random ?? runtimeRandom;
  const [tracked, setTracked] = useState<Tracked>({ status: 'idle', stretch: 0 });
  const [noticed, setNoticed] = useState<number | null>(null);
  const [restart, setRestart] = useState(0);
  const active = signedIn && pactId !== undefined;

  useEffect(() => {
    if (!signedIn || pactId === undefined) return undefined;
    let url: string;
    try {
      url = liveUrl(apiBaseUrl());
    } catch {
      // No API address: no live updates; the screen still shows what REST says.
      return undefined;
    }
    const week = () => void queries.invalidateQueries({ queryKey: currentWeekKey(pactId) });
    // Set by the cleanup: a close this effect asks for itself is not the channel ending.
    let disposed = false;
    const client: LiveClient = new LiveClient({
      url,
      socket,
      timers,
      random,
      token: () => authed((bearer) => Promise.resolve(bearer)),
      signedIn: () => useSession.getState().status === 'signed-in',
      onStatus: (status) => {
        setTracked((t) => (t.status === status ? t : { status, stretch: t.stretch + 1 }));
        // The channel ended for good while watched: read REST once more, so the screen is not left stale.
        if (status === 'closed' && !disposed) week();
      },
      onFrame: (frame) => {
        // The only subscription was refused or dropped: no update will come, so end the channel.
        if (frame.type === 'error' || (frame.type === 'unsubscribed' && frame.topic === topicKey({ pact_id: pactId }))) {
          client.close();
          return;
        }
        if (frame.type !== 'session.state' || frame.pact_id !== pactId) return;
        week();
        void queries.invalidateQueries({ queryKey: sessionKey(frame.session_id) });
      },
      onResync: week,
    });
    client.follow({ pact_id: pactId });
    client.open();
    return () => {
      disposed = true;
      client.close();
    };
  }, [signedIn, pactId, authed, queries, socket, timers, random, restart]);

  const reconnectingNow = active && tracked.status === 'reconnecting';
  useEffect(() => {
    if (!reconnectingNow) return undefined;
    const stretch = tracked.stretch;
    const handle = timers.setTimeout(() => setNoticed(stretch), RECONNECTING_NOTICE_MS);
    return () => timers.clearTimeout(handle);
  }, [reconnectingNow, tracked.stretch, timers]);

  return {
    status: active ? tracked.status : 'idle',
    reconnecting: reconnectingNow && noticed === tracked.stretch,
    stopped: active && tracked.status === 'closed',
    resume: () => setRestart((n) => n + 1),
  };
}
