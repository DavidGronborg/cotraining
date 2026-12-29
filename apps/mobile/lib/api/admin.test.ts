import { adminReport, BASE, opaque, response } from '../testing/fixtures';
import {
  adminErrorKind,
  adminSignIn,
  closeReport,
  listReports,
  placeHold,
  releaseHold,
} from './admin';
import { ApiError } from './http';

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

const bearer = opaque('admin-access');
const ID = adminReport().id;

describe('the admin calls (W10)', () => {
  it('signs in with a provider ID token and no bearer', async () => {
    const f = fetchWith(200, { access_token: opaque('admin'), token_type: 'bearer', expires_in: 900 });
    const body = { provider: 'apple', id_token: opaque('id-token'), nonce: 'n' } as const;
    await expect(adminSignIn(BASE, body, f as unknown as typeof fetch)).resolves.toMatchObject({ expires_in: 900 });
    const c = lastCall(f);
    expect(c).toMatchObject({ url: `${BASE}/v1/auth/admin/sign-in`, method: 'POST', body });
    expect(c.headers.Authorization).toBeUndefined();
  });

  it('lists, closes, holds and releases with the admin bearer', async () => {
    const list = fetchWith(200, [adminReport()]);
    await expect(listReports(BASE, bearer, list as unknown as typeof fetch)).resolves.toEqual([adminReport()]);
    expect(lastCall(list)).toMatchObject({ url: `${BASE}/v1/admin/reports`, method: 'GET' });
    expect(lastCall(list).headers.Authorization).toBe(`Bearer ${bearer}`);

    const close = fetchWith(200, adminReport({ status: 'closed', outcome: 'no_action' }));
    await closeReport(BASE, bearer, ID, 'no_action', close as unknown as typeof fetch);
    expect(lastCall(close)).toMatchObject({
      url: `${BASE}/v1/admin/reports/${ID}/close`,
      method: 'POST',
      body: { outcome: 'no_action' },
    });

    const hold = fetchWith(200, adminReport({ on_hold: true }));
    await placeHold(BASE, bearer, ID, hold as unknown as typeof fetch);
    expect(lastCall(hold)).toMatchObject({ url: `${BASE}/v1/admin/reports/${ID}/legal-hold`, method: 'POST' });

    const release = fetchWith(200, adminReport());
    await releaseHold(BASE, bearer, ID, release as unknown as typeof fetch);
    expect(lastCall(release)).toMatchObject({ url: `${BASE}/v1/admin/reports/${ID}/legal-hold/release`, method: 'POST' });
  });

  it('refuses a body that is not the contract', async () => {
    await expect(listReports(BASE, bearer, fetchWith(200, {}) as unknown as typeof fetch)).rejects.toMatchObject({
      kind: 'shape',
    });
    await expect(
      listReports(BASE, bearer, fetchWith(200, [{ id: ID }]) as unknown as typeof fetch),
    ).rejects.toMatchObject({ kind: 'shape' });
    await expect(
      adminSignIn(BASE, { provider: 'google', id_token: opaque('id'), nonce: 'n' }, fetchWith(200, {}) as unknown as typeof fetch),
    ).rejects.toMatchObject({ kind: 'shape' });
  });

  it('a 404 on the queue is signed out, a 404 on a command a gone report, a 409 a conflict', () => {
    expect(adminErrorKind(new ApiError('not-found', 'no claim', 404))).toBe('signed-out');
    expect(adminErrorKind(new ApiError('not-found', 'no claim', 404), 'queue')).toBe('signed-out');
    // W10 decision 13 (rework round 2): the shared 404 on a command is a gone report, not a sign-out.
    expect(adminErrorKind(new ApiError('not-found', 'not found', 404), 'command')).toBe('gone');
    expect(adminErrorKind(new ApiError('http', 'moved', 409, 'report_closed'), 'command')).toBe('conflict');
    expect(adminErrorKind(new ApiError('network', 'no answer'), 'command')).toBe('network');
    expect(adminErrorKind(new ApiError('http', 'moved', 409, 'report_closed'))).toBe('conflict');
    expect(adminErrorKind(new ApiError('network', 'no answer'))).toBe('network');
    expect(adminErrorKind(new ApiError('http', 'boom', 500))).toBe('other');
    expect(adminErrorKind('x')).toBe('other');
  });
});
