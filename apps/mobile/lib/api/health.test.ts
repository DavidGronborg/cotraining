import { getHealth, HealthError } from './health';

const BASE = 'http://api.synthetic.test';

function response(status: number, body: string): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: () => Promise.resolve(body),
  } as unknown as Response;
}

describe('getHealth', () => {
  it('resolves {status: ok} and calls GET <base>/health exactly', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, '{"status":"ok"}'));
    await expect(getHealth(BASE, fetchImpl)).resolves.toEqual({ status: 'ok' });
    expect(fetchImpl).toHaveBeenCalledTimes(1);
    expect(fetchImpl.mock.calls[0][0]).toBe(`${BASE}/health`);
    expect(fetchImpl.mock.calls[0][1]).toMatchObject({ method: 'GET' });
  });

  it('does not double a trailing slash on the base url', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, '{"status":"ok"}'));
    await getHealth(`${BASE}/`, fetchImpl);
    expect(fetchImpl.mock.calls[0][0]).toBe(`${BASE}/health`);
  });

  it('rejects an http error with kind http and the status', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(503, 'unavailable'));
    const err = await getHealth(BASE, fetchImpl).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(HealthError);
    expect(err).toMatchObject({ kind: 'http', status: 503 });
  });

  it('rejects a network failure with kind network', async () => {
    const fetchImpl = jest.fn().mockRejectedValue(new TypeError('Network request failed'));
    const err = await getHealth(BASE, fetchImpl).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(HealthError);
    expect(err).toMatchObject({ kind: 'network' });
  });

  it.each(['{"status":"down"}', 'not json', '[]', 'null'])(
    'rejects the body %s with kind shape',
    async (body) => {
      const fetchImpl = jest.fn().mockResolvedValue(response(200, body));
      const err = await getHealth(BASE, fetchImpl).catch((e: unknown) => e);
      expect(err).toBeInstanceOf(HealthError);
      expect(err).toMatchObject({ kind: 'shape' });
    },
  );
});
