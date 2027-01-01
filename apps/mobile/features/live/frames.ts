// The frames of the live channel `/v1/live` (W16b, wp4-mobile-live-client), pure: no React, no socket, no clock.
//
// The channel is outside the OpenAPI contract (the contract's description only names it), so these are the app's one
// hand-written wire types (docs/DECISIONS.md W16b decision 1). They follow services/api/AGENTS.md "Live channel" and
// services/api/cotraining/app/live (hub.py, protocol.py, signals.py): flat JSON objects of exactly the listed keys,
// not the `{type, v, id, ts, data}` envelope of PATTERNS 10 (W16b decision 6). A server frame outside the allow-list,
// with a key more or less, or a value that is not a non-empty string, is dropped as `null`: a frame is a hint to read
// REST again, never data the screen draws.

/** What a subscription follows: exactly one of a pact or a session. */
export type Topic = { pact_id: string } | { session_id: string };

export type ClientFrame =
  | { type: 'auth'; token: string }
  | { type: 'ping' }
  | ({ type: 'subscribe' } & Topic)
  | ({ type: 'unsubscribe' } & Topic);

export type ServerFrame =
  | { type: 'ready' }
  | { type: 'pong' }
  | { type: 'session.state'; session_id: string; pact_id: string; status: string }
  | { type: 'unsubscribed'; topic: string }
  | { type: 'resync' }
  | { type: 'error'; code: 'not_found' | 'limit' };

/** The keys besides `type` that each server frame carries, all of them strings. */
const SERVER_KEYS: Record<ServerFrame['type'], readonly string[]> = {
  ready: [],
  pong: [],
  'session.state': ['session_id', 'pact_id', 'status'],
  unsubscribed: ['topic'],
  resync: [],
  error: ['code'],
};

const ERROR_CODES: readonly string[] = ['not_found', 'limit'];

function isServerType(value: unknown): value is ServerFrame['type'] {
  return typeof value === 'string' && Object.prototype.hasOwnProperty.call(SERVER_KEYS, value);
}

/** A server frame from a socket message, or `null` for anything outside the allow-list. Never throws. */
export function parseServerFrame(data: unknown): ServerFrame | null {
  if (typeof data !== 'string') return null;
  let value: unknown;
  try {
    value = JSON.parse(data);
  } catch {
    return null;
  }
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return null;
  const frame = value as Record<string, unknown>;
  if (!isServerType(frame.type)) return null;
  const expected = SERVER_KEYS[frame.type];
  const others = Object.keys(frame).filter((k) => k !== 'type');
  if (others.length !== expected.length) return null;
  if (!expected.every((k) => typeof frame[k] === 'string' && (frame[k] as string).length > 0)) return null;
  if (frame.type === 'error' && !ERROR_CODES.includes(frame.code as string)) return null;
  return frame as unknown as ServerFrame;
}

export function encodeClientFrame(frame: ClientFrame): string {
  return JSON.stringify(frame);
}

/** The server's name for a topic (`pact:<id>`, `session:<id>`), the key of a subscription. */
export function topicKey(topic: Topic): string {
  return 'pact_id' in topic ? `pact:${topic.pact_id}` : `session:${topic.session_id}`;
}
