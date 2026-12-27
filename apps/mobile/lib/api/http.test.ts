import { BASE, opaque, response } from '../testing/fixtures';
import { ApiError, requestJson, withAuth } from './http';

async function kindOf(status: number, body?: unknown): Promise<unknown> {
  const fetchImpl = jest.fn().mockResolvedValue(response(status, body));
  const err = await requestJson(BASE, 'POST', '/v1/x', {}, { fetchImpl }).catch((e: unknown) => e);
  expect(err).toBeInstanceOf(ApiError);
  return (err as ApiError).kind;
}

describe('requestJson', () => {
  it('sends JSON to <base><path>, with the bearer when given, and parses the answer', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, { ok: 1 }));
    const bearer = opaque('access');
    await expect(
      requestJson(`${BASE}/`, 'PATCH', '/v1/me', { locale: 'en' }, { fetchImpl, bearer }),
    ).resolves.toEqual({ ok: 1 });
    const [url, init] = fetchImpl.mock.calls[0];
    expect(url).toBe(`${BASE}/v1/me`);
    expect(init.method).toBe('PATCH');
    expect(init.body).toBe('{"locale":"en"}');
    expect(init.headers.Authorization).toBe(`Bearer ${bearer}`);
    expect(init.headers['Content-Type']).toBe('application/json');
  });

  it('sends no body and no Authorization header when neither is given', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, {}));
    await requestJson(BASE, 'GET', '/v1/me', undefined, { fetchImpl });
    const init = fetchImpl.mock.calls[0][1];
    expect(init.body).toBeUndefined();
    expect(init.headers.Authorization).toBeUndefined();
  });

  it('resolves undefined for a 204', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(204));
    await expect(requestJson(BASE, 'POST', '/v1/auth/logout', {}, { fetchImpl })).resolves.toBeUndefined();
  });

  it('maps 401 to unauthorized', async () => {
    expect(await kindOf(401, { detail: 'invalid credential' })).toBe('unauthorized');
  });

  it('maps 404 to not-found', async () => {
    expect(await kindOf(404, { detail: 'Not Found' })).toBe('not-found');
  });

  it('maps the 422 age_confirmation_required to age-required', async () => {
    expect(await kindOf(422, { detail: 'age_confirmation_required' })).toBe('age-required');
  });

  it('maps any other 422 to invalid', async () => {
    expect(await kindOf(422, { detail: [{ loc: ['body', 'timezone'], msg: 'bad', type: 'value_error' }] })).toBe(
      'invalid',
    );
  });

  it('maps 503 to unavailable, never to unauthorized', async () => {
    expect(await kindOf(503, { detail: 'provider not configured' })).toBe('unavailable');
    expect(await kindOf(503, 'not json')).toBe('unavailable');
  });

  it('maps another status to http', async () => {
    expect(await kindOf(500)).toBe('http');
  });

  it('keeps a 409 string detail as the code, still of kind http', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(409, { detail: 'slot_started' }));
    const err = await requestJson(BASE, 'POST', '/v1/x', {}, { fetchImpl }).catch((e: unknown) => e);
    expect(err).toMatchObject({ kind: 'http', status: 409, code: 'slot_started' });
  });

  it('leaves the code unset for a 409 whose detail is not a string, and for other statuses', async () => {
    const conflict = jest.fn().mockResolvedValue(response(409, { detail: [{ msg: 'x' }] }));
    const err = (await requestJson(BASE, 'POST', '/v1/x', {}, { fetchImpl: conflict }).catch((e: unknown) => e)) as ApiError;
    expect(err.status).toBe(409);
    expect(err.code).toBeUndefined();
    const server = jest.fn().mockResolvedValue(response(500, { detail: 'boom' }));
    const other = (await requestJson(BASE, 'POST', '/v1/x', {}, { fetchImpl: server }).catch((e: unknown) => e)) as ApiError;
    expect(other.code).toBeUndefined();
  });

  it('sends a PUT with its JSON body', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, {}));
    await requestJson(BASE, 'PUT', '/v1/x/plan', { slots: [] }, { fetchImpl });
    const init = fetchImpl.mock.calls[0][1];
    expect(init.method).toBe('PUT');
    expect(init.body).toBe('{"slots":[]}');
  });

  it('maps a thrown fetch to network', async () => {
    const fetchImpl = jest.fn().mockRejectedValue(new TypeError('Network request failed'));
    const err = await requestJson(BASE, 'GET', '/v1/me', undefined, { fetchImpl }).catch((e: unknown) => e);
    expect(err).toMatchObject({ kind: 'network' });
  });

  it('maps a 2xx answer that is not JSON to shape', async () => {
    expect(await kindOf(200, '<html>')).toBe('shape');
  });
});

describe('withAuth', () => {
  const unauthorized = () => new ApiError('unauthorized', 'answered 401', 401);

  it('calls once with the current access token', async () => {
    const refresh = jest.fn();
    const call = jest.fn().mockResolvedValue('ok');
    await expect(withAuth(call, { access: async () => opaque('a1'), refresh })).resolves.toBe('ok');
    expect(call).toHaveBeenCalledWith(opaque('a1'));
    expect(refresh).not.toHaveBeenCalled();
  });

  it('refreshes once and retries once on a 401', async () => {
    const refresh = jest.fn().mockResolvedValue(opaque('a2'));
    const call = jest.fn().mockRejectedValueOnce(unauthorized()).mockResolvedValueOnce('ok');
    await expect(withAuth(call, { access: async () => opaque('a1'), refresh })).resolves.toBe('ok');
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(call.mock.calls).toEqual([[opaque('a1')], [opaque('a2')]]);
  });

  it('never retries a second time', async () => {
    const refresh = jest.fn().mockResolvedValue(opaque('a2'));
    const call = jest.fn().mockRejectedValue(unauthorized());
    await expect(withAuth(call, { access: async () => opaque('a1'), refresh })).rejects.toMatchObject({
      kind: 'unauthorized',
    });
    expect(call).toHaveBeenCalledTimes(2);
    expect(refresh).toHaveBeenCalledTimes(1);
  });

  it('does not refresh on a 503', async () => {
    const refresh = jest.fn();
    const call = jest.fn().mockRejectedValue(new ApiError('unavailable', 'answered 503', 503));
    await expect(withAuth(call, { access: async () => opaque('a1'), refresh })).rejects.toMatchObject({
      kind: 'unavailable',
    });
    expect(refresh).not.toHaveBeenCalled();
  });

  it('refreshes first when there is no current access token', async () => {
    const refresh = jest.fn().mockResolvedValue(opaque('a2'));
    const call = jest.fn().mockResolvedValue('ok');
    await withAuth(call, { access: async () => undefined, refresh });
    expect(call).toHaveBeenCalledWith(opaque('a2'));
    expect(call).toHaveBeenCalledTimes(1);
  });
});
