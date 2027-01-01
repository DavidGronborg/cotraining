// The live channel's transport (W16b, wp4-mobile-live-client): one socket to `/v1/live`, no React. The socket, the
// timers, the randomness and the token are injected, so every path below is tested on a fake socket with no network
// (client.test.ts); `useLive` passes the runtime's socket.
//
// The protocol (services/api/AGENTS.md "Live channel"): the first frame is `auth` with the access token, which comes
// only from `useSession.authed` and goes nowhere else, never into the URL or a log; the server answers `ready`; then
// one `subscribe` per followed topic (at most `ws_max_subscriptions`, 8) and a `ping` heartbeat. REST is the truth and
// there is no replay, so a `ready` after a lost socket, and a `resync` frame, call `onResync`, and the caller reads
// REST again.
//
// Close codes (docs/DECISIONS.md W16b decision 3): 4401 (auth, also the token's expiry every `access_token_minutes`)
// reconnects at once with a fresh `token()`, once since the last `ready`; a second 4401 in a row, 4409 (a newer
// socket of the same user evicted this one), 1008 (protocol) and 1009 (too large) are terminal, since a retry would
// only repeat them; every other code (4408 idle, 1013 unavailable, 1006 lost, 1000 from the server) reconnects after
// a jittered backoff. A `token()` that rejects is terminal only when the session is no longer signed in (`signedIn()`:
// `useSession.authed` signs out on a refused refresh); a rejection while still signed in (a network error or a 5xx from
// the refresh) is a lost socket and reconnects after the backoff. A `pong` not seen within PONG_TIMEOUT_MS of a `ping`
// is a half-open socket: it is dropped and reconnected the same way. Nothing here logs: not a token, not a frame's
// text, not an error.
import { backoffMs, HEARTBEAT_MS, PONG_TIMEOUT_MS } from './backoff';
import { encodeClientFrame, parseServerFrame, type ClientFrame, type ServerFrame, type Topic, topicKey } from './frames';

/** The part of a WebSocket the client uses; the runtime's socket and the tests' FakeSocket both fit it. */
export interface LiveSocket {
  onopen: (() => void) | null;
  onmessage: ((event: { data: unknown }) => void) | null;
  onclose: ((event: { code: number }) => void) | null;
  onerror: (() => void) | null;
  send(data: string): void;
  close(code?: number): void;
}

export type SocketFactory = (url: string) => LiveSocket;

export type TimerHandle = unknown;

export type Timers = {
  setTimeout: (fn: () => void, ms: number) => TimerHandle;
  clearTimeout: (handle: TimerHandle) => void;
  setInterval: (fn: () => void, ms: number) => TimerHandle;
  clearInterval: (handle: TimerHandle) => void;
};

/** The global timers, read at call time (so jest's fake timers apply). */
export const defaultTimers: Timers = {
  setTimeout: (fn, ms) => setTimeout(fn, ms),
  clearTimeout: (handle) => clearTimeout(handle as ReturnType<typeof setTimeout>),
  setInterval: (fn, ms) => setInterval(fn, ms),
  clearInterval: (handle) => clearInterval(handle as ReturnType<typeof setInterval>),
};

/** `reconnecting` holds from a lost socket until the next `ready`, through its connect and auth phases. */
export type LiveStatus = 'idle' | 'connecting' | 'authenticating' | 'ready' | 'reconnecting' | 'closed';

export type LiveClientDeps = {
  url: string;
  socket: SocketFactory;
  token: () => Promise<string>;
  /** Whether the session is still signed in: read when `token()` rejects, to tell a transient failure from an end. */
  signedIn: () => boolean;
  timers: Timers;
  random: () => number;
  onFrame: (frame: ServerFrame) => void;
  onStatus: (status: LiveStatus) => void;
  onResync: () => void;
};

/** The server's `ws_max_subscriptions`: a ninth topic would be refused with `limit`. */
export const MAX_TOPICS = 8;

/** Close codes after which a retry would only repeat the refusal. */
const TERMINAL: readonly number[] = [4409, 1008, 1009];
const AUTH_CLOSE = 4401;
const NORMAL_CLOSE = 1000;

export class LiveClient {
  private readonly deps: LiveClientDeps;
  private readonly topics = new Map<string, Topic>();
  private socket: LiveSocket | null = null;
  /** Bumped per socket: a callback of an older socket does nothing. */
  private generation = 0;
  private status: LiveStatus = 'idle';
  private stopped = false;
  private ready = false;
  /** True from a lost socket until the next `ready`, which then resyncs. */
  private lost = false;
  private attempt = 0;
  private authCloses = 0;
  private heartbeat: TimerHandle | null = null;
  /** Set when a `ping` leaves, cleared by its `pong`; firing means the socket is half-open. */
  private pongDue: TimerHandle | null = null;
  private retry: TimerHandle | null = null;

  constructor(deps: LiveClientDeps) {
    this.deps = deps;
  }

  /** Follow a topic; sent now when the socket is ready, else after the next `ready`. False past MAX_TOPICS. */
  follow(topic: Topic): boolean {
    const key = topicKey(topic);
    if (this.topics.has(key)) return true;
    if (this.topics.size >= MAX_TOPICS) return false;
    this.topics.set(key, topic);
    if (this.ready) this.send({ type: 'subscribe', ...topic });
    return true;
  }

  unfollow(topic: Topic): void {
    const key = topicKey(topic);
    if (!this.topics.delete(key)) return;
    if (this.ready) this.send({ type: 'unsubscribe', ...topic });
  }

  open(): void {
    if (this.stopped || this.socket !== null || this.retry !== null) return;
    this.connect();
  }

  /** Close for good: no timer stays, no late callback reopens, the socket is closed normally. */
  close(): void {
    if (this.stopped) return;
    this.stopped = true;
    this.ready = false;
    this.stopHeartbeat();
    if (this.retry !== null) {
      this.deps.timers.clearTimeout(this.retry);
      this.retry = null;
    }
    const socket = this.socket;
    this.socket = null;
    this.generation += 1;
    if (socket !== null) {
      try {
        socket.close(NORMAL_CLOSE);
      } catch {
        // A socket that cannot close is already gone.
      }
    }
    this.setStatus('closed');
  }

  private setStatus(status: LiveStatus): void {
    if (this.status === status) return;
    this.status = status;
    this.deps.onStatus(status);
  }

  private phase(status: 'connecting' | 'authenticating'): void {
    this.setStatus(this.lost ? 'reconnecting' : status);
  }

  private send(frame: ClientFrame): void {
    try {
      this.socket?.send(encodeClientFrame(frame));
    } catch {
      // A send on a closing socket is lost; the close that follows reconnects.
    }
  }

  private connect(): void {
    if (this.stopped) return;
    const generation = ++this.generation;
    let socket: LiveSocket;
    try {
      socket = this.deps.socket(this.deps.url);
    } catch {
      this.lose();
      return;
    }
    this.socket = socket;
    // Only the newest socket, while it is still this client's, may act: a late or repeated callback does nothing.
    const current = () => generation === this.generation && !this.stopped && this.socket === socket;
    this.phase('connecting');
    socket.onopen = () => {
      if (!current()) return;
      this.phase('authenticating');
      this.deps.token().then(
        (token) => {
          if (current()) this.send({ type: 'auth', token });
        },
        () => {
          if (!current()) return;
          // Signed out: close for good. Still signed in: the refresh failed for now, so retry like a lost socket.
          if (this.deps.signedIn()) this.drop();
          else this.close();
        },
      );
    };
    socket.onmessage = (event) => {
      if (current()) this.receive(event.data);
    };
    socket.onclose = (event) => {
      if (current()) this.closed(event.code);
    };
    socket.onerror = () => {
      // The close event that follows decides; an error carries nothing to act on.
    };
  }

  private receive(data: unknown): void {
    const frame = parseServerFrame(data);
    if (frame === null) return;
    if (frame.type === 'ready') {
      const resync = this.lost;
      this.ready = true;
      this.lost = false;
      this.attempt = 0;
      this.authCloses = 0;
      this.setStatus('ready');
      for (const topic of this.topics.values()) this.send({ type: 'subscribe', ...topic });
      this.startHeartbeat();
      if (resync) this.deps.onResync();
      return;
    }
    if (!this.ready) return;
    if (frame.type === 'pong') {
      this.clearPongDue();
      return;
    }
    if (frame.type === 'resync') {
      this.deps.onResync();
      return;
    }
    this.deps.onFrame(frame);
  }

  private closed(code: number): void {
    this.socket = null;
    this.ready = false;
    this.stopHeartbeat();
    if (TERMINAL.includes(code)) {
      this.close();
      return;
    }
    if (code === AUTH_CLOSE) {
      this.authCloses += 1;
      if (this.authCloses > 1) {
        this.close();
        return;
      }
      this.lost = true;
      this.connect();
      return;
    }
    this.lose();
  }

  /** Give up on the current socket (closed normally, its late callbacks ignored) and reconnect after the backoff. */
  private drop(): void {
    const socket = this.socket;
    this.socket = null;
    this.ready = false;
    this.generation += 1;
    this.stopHeartbeat();
    if (socket !== null) {
      try {
        socket.close(NORMAL_CLOSE);
      } catch {
        // A socket that cannot close is already gone.
      }
    }
    this.lose();
  }

  /** A lost socket: say so and reconnect after the backoff. */
  private lose(): void {
    this.socket = null;
    this.lost = true;
    this.setStatus('reconnecting');
    const delay = backoffMs(this.attempt, this.deps.random);
    this.attempt += 1;
    this.retry = this.deps.timers.setTimeout(() => {
      this.retry = null;
      this.connect();
    }, delay);
  }

  private startHeartbeat(): void {
    this.stopHeartbeat();
    this.heartbeat = this.deps.timers.setInterval(() => {
      this.send({ type: 'ping' });
      if (this.pongDue !== null) return;
      this.pongDue = this.deps.timers.setTimeout(() => {
        this.pongDue = null;
        this.drop();
      }, PONG_TIMEOUT_MS);
    }, HEARTBEAT_MS);
  }

  private clearPongDue(): void {
    if (this.pongDue === null) return;
    this.deps.timers.clearTimeout(this.pongDue);
    this.pongDue = null;
  }

  private stopHeartbeat(): void {
    this.clearPongDue();
    if (this.heartbeat === null) return;
    this.deps.timers.clearInterval(this.heartbeat);
    this.heartbeat = null;
  }
}
