// The live frames' allow-list: every server frame of services/api/AGENTS.md "Live channel" parses, and anything else
// (an unknown type, a key more or less, a value that is not a non-empty string, not JSON, not text) is null.
import { encodeClientFrame, parseServerFrame, topicKey } from './frames';

const SESSION = '00000000-0000-7000-8000-0000000000c1';
const PACT = '00000000-0000-7000-8000-0000000000a1';

describe('parseServerFrame', () => {
  it.each([
    [{ type: 'ready' }],
    [{ type: 'pong' }],
    [{ type: 'resync' }],
    [{ type: 'session.state', session_id: SESSION, pact_id: PACT, status: 'live' }],
    [{ type: 'unsubscribed', topic: `session:${SESSION}` }],
    [{ type: 'error', code: 'not_found' }],
    [{ type: 'error', code: 'limit' }],
  ])('accepts %j', (frame) => {
    expect(parseServerFrame(JSON.stringify(frame))).toEqual(frame);
  });

  it.each([
    ['an unknown type', { type: 'snap.ready', session_id: SESSION }],
    ['the auth frame (a client frame)', { type: 'auth', token: 'x' }],
    ['a key more', { type: 'ready', user_id: 'u' }],
    ['a key less', { type: 'session.state', session_id: SESSION, pact_id: PACT }],
    ['a wrong key', { type: 'session.state', session_id: SESSION, pact_id: PACT, state: 'live' }],
    ['a number id', { type: 'session.state', session_id: 1, pact_id: PACT, status: 'live' }],
    ['an empty value', { type: 'session.state', session_id: '', pact_id: PACT, status: 'live' }],
    ['an object value', { type: 'unsubscribed', topic: { pact_id: PACT } }],
    ['an unknown error code', { type: 'error', code: 'forbidden' }],
    ['the PATTERNS envelope', { type: 'session.state', v: 1, id: 'e1', ts: '2027-03-23T07:00:00Z', data: {} }],
    ['an array', [{ type: 'ready' }]],
    ['null', null],
    ['a number', 7],
  ])('refuses %s', (_what, frame) => {
    expect(parseServerFrame(JSON.stringify(frame))).toBeNull();
  });

  it('refuses what is not JSON text, and never throws', () => {
    expect(parseServerFrame('{"type":')).toBeNull();
    expect(parseServerFrame('')).toBeNull();
    expect(parseServerFrame(new Uint8Array([123, 125]))).toBeNull();
    expect(parseServerFrame(undefined)).toBeNull();
    expect(parseServerFrame({ type: 'ready' })).toBeNull();
  });

  it('refuses a type that only an object prototype has', () => {
    expect(parseServerFrame(JSON.stringify({ type: 'toString' }))).toBeNull();
    expect(parseServerFrame(JSON.stringify({ type: 'constructor' }))).toBeNull();
  });
});

describe('client frames and topics', () => {
  it('encodes a frame as flat JSON of exactly its keys', () => {
    expect(JSON.parse(encodeClientFrame({ type: 'subscribe', pact_id: PACT }))).toEqual({ type: 'subscribe', pact_id: PACT });
    expect(JSON.parse(encodeClientFrame({ type: 'ping' }))).toEqual({ type: 'ping' });
  });

  it("names a topic as the server does", () => {
    expect(topicKey({ pact_id: PACT })).toBe(`pact:${PACT}`);
    expect(topicKey({ session_id: SESSION })).toBe(`session:${SESSION}`);
  });
});
