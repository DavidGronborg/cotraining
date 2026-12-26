import { BASE, me, opaque, response } from '../testing/fixtures';
import { getMe, registerDevice, removeDevice, updateMe } from './me';

describe('/v1/me', () => {
  it('GET /v1/me sends the bearer and returns the profile', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, me()));
    await expect(getMe(BASE, opaque('a1'), fetchImpl)).resolves.toEqual(me());
    const [url, init] = fetchImpl.mock.calls[0];
    expect(url).toBe(`${BASE}/v1/me`);
    expect(init.method).toBe('GET');
    expect(init.headers.Authorization).toBe(`Bearer ${opaque('a1')}`);
  });

  it('PATCH /v1/me sends only the fields given', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, me({ timezone: 'Europe/Oslo' })));
    await updateMe(BASE, opaque('a1'), { timezone: 'Europe/Oslo' }, fetchImpl);
    const [url, init] = fetchImpl.mock.calls[0];
    expect(url).toBe(`${BASE}/v1/me`);
    expect(init.method).toBe('PATCH');
    expect(JSON.parse(init.body)).toEqual({ timezone: 'Europe/Oslo' });
  });

  it('maps a 422 from PATCH (an unknown timezone) to invalid', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(
      response(422, { detail: [{ loc: ['body', 'timezone'], msg: 'unknown timezone', type: 'value_error' }] }),
    );
    const err = await updateMe(BASE, opaque('a1'), { timezone: 'Mars/Olympus' }, fetchImpl).catch((e: unknown) => e);
    expect(err).toMatchObject({ kind: 'invalid', status: 422 });
  });

  it('rejects a profile without an id as shape', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, { locale: 'da' }));
    await expect(getMe(BASE, opaque('a1'), fetchImpl)).rejects.toMatchObject({ kind: 'shape' });
  });
});

describe('/v1/me/devices', () => {
  it('POST /v1/me/devices sends the registration', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(201, { id: 'd1' }));
    const device = { platform: 'ios' as const, dual_capture: 'none' as const, expo_push_token: opaque('push') };
    await registerDevice(BASE, opaque('a1'), device, fetchImpl);
    const [url, init] = fetchImpl.mock.calls[0];
    expect(url).toBe(`${BASE}/v1/me/devices`);
    expect(JSON.parse(init.body)).toEqual(device);
  });

  it('DELETE /v1/me/devices/{id} encodes the id and accepts a 204', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(204));
    await removeDevice(BASE, opaque('a1'), 'a/b', fetchImpl);
    const [url, init] = fetchImpl.mock.calls[0];
    expect(url).toBe(`${BASE}/v1/me/devices/a%2Fb`);
    expect(init.method).toBe('DELETE');
  });
});
