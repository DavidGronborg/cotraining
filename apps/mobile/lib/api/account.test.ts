// The deletion and export calls (W11, wp9-retract-and-retention-mobile): each route's URL, method, bearer and lack of
// a body, the contract shapes (services/api/cotraining/http/me.py:124-133), and the refusals 401, 404 and 503 the
// routes document. No case reaches a network; every id is synthetic.
import { BASE, opaque, response, USER_A } from '../testing/fixtures';
import {
  accountErrorKind,
  asErasure,
  asExport,
  getExport,
  getExportFile,
  requestErasure,
  requestExport,
  type ExportResponse,
} from './account';
import { ApiError } from './http';

type Call = [string, RequestInit];

function fetchWith(status: number, body?: unknown) {
  return jest.fn(async (_url: string, _init: RequestInit) => response(status, body)) as jest.Mock<
    Promise<Response>,
    [string, RequestInit]
  >;
}

/** A fake answer for the file route: `headers.get` and `arrayBuffer` besides what `response()` has. */
function fileAnswer(status: number, contentType: string, body: string | ArrayBuffer) {
  return jest.fn(
    async (_url: string, _init: RequestInit) =>
      ({
        ok: status >= 200 && status < 300,
        status,
        headers: { get: (name: string) => (name.toLowerCase() === 'content-type' ? contentType : null) },
        text: () => Promise.resolve(typeof body === 'string' ? body : ''),
        arrayBuffer: () => Promise.resolve(typeof body === 'string' ? new ArrayBuffer(0) : body),
      }) as unknown as Response,
  ) as jest.Mock<Promise<Response>, [string, RequestInit]>;
}

const bearer = opaque('access');
const REQUEST_ID = '00000000-0000-7000-8000-0000000000e1';
const EXPORT_ID = '00000000-0000-7000-8000-0000000000e2';

function exportBody(overrides: Partial<ExportResponse> = {}): ExportResponse {
  return {
    export_id: EXPORT_ID,
    status: 'ready',
    created_at: '2026-12-29T10:00:00Z',
    expires_at: '2026-12-30T10:00:00Z',
    size_bytes: 2048,
    ...overrides,
  };
}

function headersOf(init: RequestInit): Record<string, string> {
  return init.headers as Record<string, string>;
}

describe('the deletion call (DELETE /v1/me)', () => {
  it('sends DELETE with the bearer and no body, and answers the request id from a 202', async () => {
    const f = fetchWith(202, { erasure_request_id: REQUEST_ID });
    await expect(requestErasure(BASE, bearer, f as unknown as typeof fetch)).resolves.toEqual({
      erasure_request_id: REQUEST_ID,
    });
    const [url, init] = f.mock.calls[0] as Call;
    expect(url).toBe(`${BASE}/v1/me`);
    expect(init.method).toBe('DELETE');
    expect(init.body).toBeUndefined();
    expect(headersOf(init).Authorization).toBe(`Bearer ${bearer}`);
  });

  it('a body without the id is a shape error', async () => {
    await expect(requestErasure(BASE, bearer, fetchWith(202, {}) as unknown as typeof fetch)).rejects.toMatchObject({
      kind: 'shape',
    });
    expect(() => asErasure({ erasure_request_id: 7 })).toThrow(ApiError);
    expect(() => asErasure(null)).toThrow(ApiError);
  });

  it.each([
    [401, 'unauthorized'],
    [404, 'not-found'],
    [503, 'unavailable'],
  ])('a %d is %s', async (status, kind) => {
    const f = fetchWith(status, { detail: 'synthetic refusal' });
    await expect(requestErasure(BASE, bearer, f as unknown as typeof fetch)).rejects.toMatchObject({ kind, status });
  });
});

describe('the export calls (POST /v1/me/export, GET /v1/me/exports/{id})', () => {
  it('requests with POST, the bearer and no body, and answers the full shape from a 202', async () => {
    const f = fetchWith(202, exportBody());
    await expect(requestExport(BASE, bearer, f as unknown as typeof fetch)).resolves.toEqual(exportBody());
    const [url, init] = f.mock.calls[0] as Call;
    expect(url).toBe(`${BASE}/v1/me/export`);
    expect(init.method).toBe('POST');
    expect(init.body).toBeUndefined();
    expect(headersOf(init).Authorization).toBe(`Bearer ${bearer}`);
  });

  it('reads one export by its encoded id', async () => {
    const f = fetchWith(200, exportBody({ status: 'expired' }));
    await expect(getExport(BASE, bearer, 'export demo/1', f as unknown as typeof fetch)).resolves.toMatchObject({
      status: 'expired',
    });
    const [url, init] = f.mock.calls[0] as Call;
    expect(url).toBe(`${BASE}/v1/me/exports/export%20demo%2F1`);
    expect(init.method).toBe('GET');
    expect(headersOf(init).Authorization).toBe(`Bearer ${bearer}`);
  });

  it.each([
    ['a missing export_id', { ...exportBody(), export_id: undefined }],
    ['a missing expires_at', { ...exportBody(), expires_at: undefined }],
    ['a size that is not a number', { ...exportBody(), size_bytes: '2048' }],
    ['an unknown status', { ...exportBody(), status: 'preparing' }],
  ])('%s is a shape error', (_name, body) => {
    expect(() => asExport(body)).toThrow(expect.objectContaining({ kind: 'shape' }));
  });

  it.each([
    [401, 'unauthorized'],
    [404, 'not-found'],
    [503, 'unavailable'],
  ])('a %d is %s', async (status, kind) => {
    const f = fetchWith(status, { detail: 'synthetic refusal' });
    await expect(requestExport(BASE, bearer, f as unknown as typeof fetch)).rejects.toMatchObject({ kind, status });
    await expect(getExport(BASE, bearer, EXPORT_ID, f as unknown as typeof fetch)).rejects.toMatchObject({ kind, status });
  });
});

describe('the export file call (GET /v1/me/exports/{id}/file)', () => {
  it('asks for a zip with the bearer and resolves its bytes on a 200', async () => {
    const zip = new Uint8Array([0x50, 0x4b, 0x03, 0x04]).buffer;
    const f = fileAnswer(200, 'application/zip', zip);
    await expect(getExportFile(BASE, bearer, EXPORT_ID, f as unknown as typeof fetch)).resolves.toEqual({ bytes: zip });
    const [url, init] = f.mock.calls[0] as Call;
    expect(url).toBe(`${BASE}/v1/me/exports/${EXPORT_ID}/file`);
    expect(init.method).toBe('GET');
    expect(headersOf(init)).toEqual({ Accept: 'application/zip', Authorization: `Bearer ${bearer}` });
  });

  it('a 200 that is not a zip is a shape error', async () => {
    const f = fileAnswer(200, 'application/json', JSON.stringify(exportBody()));
    await expect(getExportFile(BASE, bearer, EXPORT_ID, f as unknown as typeof fetch)).rejects.toMatchObject({
      kind: 'shape',
    });
  });

  it.each([
    [404, 'not-found'],
    [401, 'unauthorized'],
    [503, 'unavailable'],
  ])('a %d is %s', async (status, kind) => {
    const f = fileAnswer(status, 'application/json', JSON.stringify({ detail: 'synthetic refusal' }));
    await expect(getExportFile(BASE, bearer, EXPORT_ID, f as unknown as typeof fetch)).rejects.toMatchObject({
      kind,
      status,
    });
  });

  it('a rejected fetch is offline', async () => {
    const f = jest.fn(async () => {
      throw new TypeError('synthetic: network down');
    });
    await expect(getExportFile(BASE, bearer, USER_A, f as unknown as typeof fetch)).rejects.toMatchObject({
      kind: 'network',
    });
  });
});

describe('reading a refusal', () => {
  it('maps offline, not available, gone and anything else', () => {
    expect(accountErrorKind(new ApiError('network', 'no answer'))).toBe('network');
    expect(accountErrorKind(new ApiError('unavailable', 'not ready', 503))).toBe('unavailable');
    expect(accountErrorKind(new ApiError('not-found', 'gone', 404))).toBe('gone');
    expect(accountErrorKind(new ApiError('http', 'boom', 500))).toBe('other');
    expect(accountErrorKind(new Error('synthetic'))).toBe('other');
  });
});
