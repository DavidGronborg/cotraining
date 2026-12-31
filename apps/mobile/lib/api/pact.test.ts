import { BASE, invitePreview, opaque, pact, response } from '../testing/fixtures';
import { ApiError } from './http';
import {
  acceptInvite,
  blockPartner,
  createPact,
  issueInvite,
  listPacts,
  pactErrorKind,
  previewInvite,
  signPact,
} from './pact';

type Call = [string, RequestInit];

function fetchWith(status: number, body?: unknown) {
  return jest.fn(async (_url: string, _init: RequestInit) => response(status, body)) as jest.Mock<
    Promise<Response>,
    [string, RequestInit]
  >;
}

function lastCall(f: jest.Mock): { url: string; method: string; headers: Record<string, string>; body: unknown } {
  const [url, init] = f.mock.calls[f.mock.calls.length - 1] as Call;
  return {
    url,
    method: String(init.method),
    headers: init.headers as Record<string, string>,
    body: init.body === undefined ? undefined : JSON.parse(String(init.body)),
  };
}

const bearer = opaque('access');

describe('pact calls', () => {
  it('lists the pacts with the bearer', async () => {
    const f = fetchWith(200, [pact()]);
    await expect(listPacts(BASE, bearer, f as unknown as typeof fetch)).resolves.toEqual([pact()]);
    const c = lastCall(f);
    expect(c).toMatchObject({ url: `${BASE}/v1/pacts`, method: 'GET', body: undefined });
    expect(c.headers.Authorization).toBe(`Bearer ${bearer}`);
  });

  it('creates a pact with the proposed terms', async () => {
    const f = fetchWith(201, pact());
    await createPact(BASE, bearer, { length_weeks: 4 }, f as unknown as typeof fetch);
    expect(lastCall(f)).toMatchObject({ url: `${BASE}/v1/pacts`, method: 'POST', body: { length_weeks: 4 } });
  });

  it('issues an invite and returns the code once', async () => {
    const code = opaque('invite');
    const f = fetchWith(201, { code, expires_at: '2026-12-31T00:00:00Z' });
    await expect(issueInvite(BASE, bearer, pact().id, f as unknown as typeof fetch)).resolves.toEqual({
      code,
      expires_at: '2026-12-31T00:00:00Z',
    });
    expect(lastCall(f)).toMatchObject({ url: `${BASE}/v1/pacts/${pact().id}/invites`, method: 'POST', body: undefined });
  });

  it('signs with the weekly target and the receive-consent version and locale (W15a)', async () => {
    const f = fetchWith(200, pact());
    const body = { weekly_target: 3, consent_version: 'w5-1', consent_locale: 'en' as const };
    await signPact(BASE, bearer, pact().id, body, f as unknown as typeof fetch);
    expect(lastCall(f)).toMatchObject({
      url: `${BASE}/v1/pacts/${pact().id}/sign`,
      method: 'POST',
      body,
    });
  });

  it('previews an invite without any bearer', async () => {
    const code = opaque('invite');
    const f = fetchWith(200, invitePreview());
    await expect(previewInvite(BASE, code, f as unknown as typeof fetch)).resolves.toEqual(invitePreview());
    const c = lastCall(f);
    expect(c).toMatchObject({ url: `${BASE}/v1/invites/${code}`, method: 'GET' });
    expect(c.headers.Authorization).toBeUndefined();
  });

  it('keeps a null inviter name and a missing forfeit as null', async () => {
    const f = fetchWith(200, { inviter_display_name: null, reliability: 0, terms: { length_weeks: 2 } });
    await expect(previewInvite(BASE, opaque('invite'), f as unknown as typeof fetch)).resolves.toEqual({
      inviter_display_name: null,
      reliability: 0,
      terms: { length_weeks: 2, forfeit_text: null },
    });
  });

  it('accepts an invite with the bearer, encoding the code', async () => {
    const f = fetchWith(200, pact());
    await acceptInvite(BASE, bearer, 'a b', f as unknown as typeof fetch);
    const c = lastCall(f);
    expect(c).toMatchObject({ url: `${BASE}/v1/invites/a%20b/accept`, method: 'POST' });
    expect(c.headers.Authorization).toBe(`Bearer ${bearer}`);
  });

  it.each([
    ['a pact list that is not a list', () => listPacts(BASE, bearer, fetchWith(200, {}) as unknown as typeof fetch)],
    ['a pact without members', () => createPact(BASE, bearer, { length_weeks: 4 }, fetchWith(201, { id: 'x', status: 'pending' }) as unknown as typeof fetch)],
    ['an invite without a code', () => issueInvite(BASE, bearer, 'x', fetchWith(201, { expires_at: 'x' }) as unknown as typeof fetch)],
    ['a preview without terms', () => previewInvite(BASE, 'x', fetchWith(200, { reliability: 1, inviter_display_name: null }) as unknown as typeof fetch)],
  ])('refuses %s as a shape error', async (_what, call) => {
    await expect(call()).rejects.toMatchObject({ kind: 'shape' });
  });
});

describe('pactErrorKind', () => {
  it.each([
    [new ApiError('not-found', 'x', 404), 'expired'],
    [new ApiError('http', 'x', 429), 'too-many'],
    [new ApiError('http', 'x', 409), 'conflict'],
    [new ApiError('network', 'x'), 'network'],
    [new ApiError('unavailable', 'x', 503), 'unavailable'],
    [new ApiError('http', 'x', 500), 'other'],
    [new Error('x'), 'other'],
  ])('maps %p to %s', (err, kind) => {
    expect(pactErrorKind(err)).toBe(kind);
  });

  it('maps a real 404 and 409 answer by status', async () => {
    const notFound = await previewInvite(BASE, 'x', fetchWith(404, { detail: 'not found' }) as unknown as typeof fetch).catch((e: unknown) => e);
    expect(pactErrorKind(notFound)).toBe('expired');
    const conflict = await signPact(BASE, bearer, 'x', { weekly_target: 2, consent_version: 'w5-1', consent_locale: 'da' }, fetchWith(409, { detail: 'awaiting_partner' }) as unknown as typeof fetch).catch((e: unknown) => e);
    expect(pactErrorKind(conflict)).toBe('conflict');
  });
});

describe('block (W10, wp9-report-block-admin)', () => {
  it('posts the block with the bearer and no body', async () => {
    const f = fetchWith(204);
    await expect(blockPartner(BASE, bearer, 'pact-demo-1', f as unknown as typeof fetch)).resolves.toBeUndefined();
    const c = lastCall(f);
    expect(c).toMatchObject({ url: `${BASE}/v1/pacts/pact-demo-1/block`, method: 'POST', body: undefined });
    expect(c.headers.Authorization).toBe(`Bearer ${bearer}`);
  });

  it('a refusal is the pact error kinds', async () => {
    const f = fetchWith(404, { detail: 'not found' });
    const err = await blockPartner(BASE, bearer, 'pact-demo-1', f as unknown as typeof fetch).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(pactErrorKind(err)).toBe('expired');
  });
});
