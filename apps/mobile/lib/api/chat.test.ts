// The chat calls: URL, method, bearer and body per call, the shape guards and the error kinds. Negative controls: an
// unknown kind or reaction code is kept as `other` without its body (never raw text), and no error carries the text sent.
import { BASE, opaque, PACT_ID, response, timelineMessage, timelinePage, timelineReaction } from '../testing/fixtures';
import {
  addReaction,
  asTimelineItem,
  asTimelinePage,
  chatErrorKind,
  getTimeline,
  REACTION_CODES,
  sendMessage,
} from './chat';
import { ApiError } from './http';

const bearer = opaque('access');
const ITEM = timelineMessage().id;

function fetchWith(status: number, body?: unknown) {
  return jest.fn().mockResolvedValue(response(status, body));
}

function sent(fetchImpl: jest.Mock) {
  const [url, init] = fetchImpl.mock.calls[0];
  return { url, method: init.method, body: init.body, auth: init.headers.Authorization };
}

async function refusal(p: Promise<unknown>): Promise<unknown> {
  try {
    await p;
  } catch (err) {
    return err;
  }
  throw new Error('expected a refusal');
}

describe('the chat calls', () => {
  it('reads the newest page with the bearer and no cursor', async () => {
    const fetchImpl = fetchWith(200, timelinePage([timelineMessage()]));
    const page = await getTimeline(BASE, bearer, PACT_ID, {}, fetchImpl);
    const m = timelineMessage();
    expect(page.items).toEqual([{ kind: 'message', id: m.id, actor_id: m.actor_id, created_at: m.created_at, body: m.body }]);
    expect(sent(fetchImpl)).toEqual({ url: `${BASE}/v1/pacts/${PACT_ID}/timeline`, method: 'GET', body: undefined, auth: `Bearer ${bearer}` });
  });

  it('encodes the older cursor and the limit, and never asks for newer items', async () => {
    const cursor = opaque('cursor/a+b');
    const fetchImpl = fetchWith(200, timelinePage());
    await getTimeline(BASE, bearer, PACT_ID, { before: cursor, limit: 50 }, fetchImpl);
    const url = new URL(sent(fetchImpl).url);
    expect(url.pathname).toBe(`/v1/pacts/${PACT_ID}/timeline`);
    expect(url.searchParams.get('before')).toBe(cursor);
    expect(url.searchParams.get('limit')).toBe('50');
    expect(url.searchParams.has('after')).toBe(false);
  });

  it('sends a message as its text only', async () => {
    const fetchImpl = fetchWith(201, timelineMessage({ body: 'See you there' }));
    const item = await sendMessage(BASE, bearer, PACT_ID, 'See you there', fetchImpl);
    expect(item).toMatchObject({ kind: 'message', body: 'See you there' });
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/pacts/${PACT_ID}/timeline/messages`,
      method: 'POST',
      body: JSON.stringify({ text: 'See you there' }),
      auth: `Bearer ${bearer}`,
    });
  });

  it.each([200, 201])('reacts with a closed code (answer %d)', async (status) => {
    const fetchImpl = fetchWith(status, timelineReaction({ reaction: 'clap' }));
    const item = await addReaction(BASE, bearer, ITEM, 'clap', fetchImpl);
    expect(item).toMatchObject({ kind: 'reaction', reaction: 'clap', ref_id: ITEM });
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/timeline/${ITEM}/reactions`,
      method: 'POST',
      body: JSON.stringify({ reaction: 'clap' }),
      auth: `Bearer ${bearer}`,
    });
  });

  it('encodes the ids it puts in a path', async () => {
    const fetchImpl = fetchWith(200, timelinePage());
    await getTimeline(BASE, bearer, 'a/b', {}, fetchImpl);
    expect(sent(fetchImpl).url).toBe(`${BASE}/v1/pacts/a%2Fb/timeline`);
  });
});

describe('the chat guards', () => {
  it('reads a message, a removed message and a reaction', () => {
    const page = asTimelinePage(
      timelinePage([timelineMessage(), timelineMessage({ id: 'm2', body: null }), timelineReaction()], { older: opaque('older') }),
    );
    expect(page.items.map((i) => i.kind)).toEqual(['message', 'message', 'reaction']);
    expect(page.items[1]).toMatchObject({ kind: 'message', body: null });
    expect(page.older).toBe(opaque('older'));
  });

  it.each(REACTION_CODES)('accepts the reaction code %s', (code) => {
    expect(asTimelineItem(timelineReaction({ reaction: code }))).toMatchObject({ kind: 'reaction', reaction: code });
  });

  it('keeps an unknown kind as other, without its body (negative control)', () => {
    const item = asTimelineItem(timelineMessage({ kind: 'snap', body: 'synthetic-secret-words' }));
    expect(item).toEqual({ kind: 'other', id: timelineMessage().id });
    expect(JSON.stringify(item)).not.toContain('synthetic-secret-words');
  });

  it('keeps a reaction of an unknown code as other', () => {
    expect(asTimelineItem(timelineReaction({ reaction: 'fire' }))).toEqual({ kind: 'other', id: timelineReaction().id });
    expect(asTimelineItem(timelineReaction({ ref_id: null }))).toEqual({ kind: 'other', id: timelineReaction().id });
  });

  it('refuses an answer with a field missing as a shape error', () => {
    expect(() => asTimelinePage({ older: null, newer: null })).toThrow(ApiError);
    const { id: _id, ...noId } = timelineMessage();
    expect(() => asTimelinePage(timelinePage([noId as never]))).toThrow(ApiError);
    const { kind: _kind, ...noKind } = timelineMessage();
    expect(() => asTimelineItem(noKind)).toThrow(ApiError);
    expect(chatErrorKind(new ApiError('shape', 'x'))).toBe('shape');
  });
});

describe('chatErrorKind', () => {
  it.each([
    [404, undefined, 'not-found'],
    [409, { detail: 'chat_closed' }, 'closed'],
    [409, { detail: 'something_else' }, 'other'],
    [422, { detail: 'invalid_cursor' }, 'invalid'],
    [503, undefined, 'unavailable'],
    [500, undefined, 'other'],
  ] as const)('reads %d %j as %s', async (status, body, kind) => {
    const err = await refusal(sendMessage(BASE, bearer, PACT_ID, 'Run at seven?', fetchWith(status, body)));
    expect(chatErrorKind(err)).toBe(kind);
  });

  it('reads no answer at all as network', async () => {
    const fetchImpl = jest.fn().mockRejectedValue(new TypeError('Network request failed'));
    expect(chatErrorKind(await refusal(getTimeline(BASE, bearer, PACT_ID, {}, fetchImpl)))).toBe('network');
  });

  it('reads anything else as other', () => {
    expect(chatErrorKind(new Error('x'))).toBe('other');
  });

  it('never puts the sent text in an error (negative control)', async () => {
    const text = 'synthetic-private-words';
    for (const status of [404, 409, 422, 500, 503]) {
      const err = await refusal(sendMessage(BASE, bearer, PACT_ID, text, fetchWith(status, { detail: 'chat_closed' })));
      expect(String((err as Error).message)).not.toContain(text);
      expect(JSON.stringify(err)).not.toContain(text);
    }
    const shapeErr = await refusal(sendMessage(BASE, bearer, PACT_ID, text, fetchWith(201, { body: text })));
    expect((shapeErr as Error).message).not.toContain(text);
  });
});
