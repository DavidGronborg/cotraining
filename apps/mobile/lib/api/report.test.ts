import { BASE, opaque, response } from '../testing/fixtures';
import { ApiError } from './http';
import { fileReport, REPORT_REASONS, reportErrorKind } from './report';

type Call = [string, RequestInit];

function fetchWith(status: number, body?: unknown) {
  return jest.fn(async (_url: string, _init: RequestInit) => response(status, body)) as jest.Mock<
    Promise<Response>,
    [string, RequestInit]
  >;
}

const bearer = opaque('access');
const TARGET = '00000000-0000-7000-8000-000000000002';

describe('the report call (W10)', () => {
  it('posts codes and an id with the bearer, and answers the receipt', async () => {
    const f = fetchWith(202, { id: 'report-demo-1' });
    const body = { target_kind: 'profile', target_id: TARGET, reason: 'harassment' } as const;
    await expect(fileReport(BASE, bearer, body, f as unknown as typeof fetch)).resolves.toEqual({ id: 'report-demo-1' });
    const [url, init] = f.mock.calls[0] as Call;
    expect(url).toBe(`${BASE}/v1/reports`);
    expect(init.method).toBe('POST');
    expect((init.headers as Record<string, string>).Authorization).toBe(`Bearer ${bearer}`);
    // No free text ever leaves the app: the body is exactly the three fields.
    expect(Object.keys(JSON.parse(String(init.body))).sort()).toEqual(['reason', 'target_id', 'target_kind']);
  });

  it('a body without an id is a shape error', async () => {
    const f = fetchWith(202, {});
    await expect(
      fileReport(BASE, bearer, { target_kind: 'session', target_id: TARGET, reason: 'other' }, f as unknown as typeof fetch),
    ).rejects.toMatchObject({ kind: 'shape' });
  });

  it('reads a refusal as offline, gone or other', () => {
    expect(reportErrorKind(new ApiError('network', 'no answer'))).toBe('network');
    expect(reportErrorKind(new ApiError('not-found', 'gone', 404))).toBe('gone');
    expect(reportErrorKind(new ApiError('http', 'boom', 500))).toBe('other');
    expect(reportErrorKind(new Error('x'))).toBe('other');
  });

  it('lists the API reason codes', () => {
    expect(REPORT_REASONS).toEqual(['harassment', 'unsafe', 'other']);
  });
});
