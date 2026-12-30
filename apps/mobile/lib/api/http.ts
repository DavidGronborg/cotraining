// Typed JSON calls to the CoTraining API, mirroring health.ts: an injected fetch and one error class
// whose `kind` the screens map to copy. Request and response types come from @cotraining/contracts;
// nothing here hand-writes one. The base URL always comes from lib/api/config.ts, never a component.

export type ApiErrorKind =
  | 'network' // no answer at all
  | 'unauthorized' // 401: a bad or expired credential
  | 'not-found' // 404 (the dev sign-in answers 404 while it is off)
  | 'age-required' // 422 {"detail": "age_confirmation_required"}: a new identity without the 16+ confirmation
  | 'invalid' // any other 422
  | 'unavailable' // 503: the service is not ready (a provider not configured), never a bad credential
  | 'http' // any other non-2xx answer
  | 'shape'; // a 2xx answer whose body is not what the contract says

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status?: number;
  /** A 409's string `detail`: the stable refusal code (planning, docs/DECISIONS.md W6 decision 7). */
  readonly code?: string;

  constructor(kind: ApiErrorKind, message: string, status?: number, code?: string) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = status;
    this.code = code;
  }
}

export function isApiError(err: unknown, kind?: ApiErrorKind): err is ApiError {
  return err instanceof ApiError && (kind === undefined || err.kind === kind);
}

export type RequestOptions = {
  fetchImpl?: typeof fetch;
  /** The access token, sent as `Authorization: Bearer`. */
  bearer?: string;
};

export type Method = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

function detailOf(body: unknown): unknown {
  return typeof body === 'object' && body !== null ? (body as { detail?: unknown }).detail : undefined;
}

// Exported for lib/api/account.ts: the export file call answers a zip, not JSON, and maps its refusals through this.
export function errorFor(status: number, body: unknown, what: string): ApiError {
  const msg = `${what} answered ${status}`;
  if (status === 401) return new ApiError('unauthorized', msg, status);
  if (status === 404) return new ApiError('not-found', msg, status);
  if (status === 422) {
    return detailOf(body) === 'age_confirmation_required'
      ? new ApiError('age-required', msg, status)
      : new ApiError('invalid', msg, status);
  }
  if (status === 503) return new ApiError('unavailable', msg, status);
  if (status === 409) {
    const detail = detailOf(body);
    return new ApiError('http', msg, status, typeof detail === 'string' ? detail : undefined);
  }
  return new ApiError('http', msg, status);
}

/**
 * One JSON call. Resolves with the parsed body, or `undefined` for a 204. A body that is not JSON on a
 * 2xx answer is a `shape` error; callers check the shape they need.
 */
export async function requestJson(
  baseUrl: string,
  method: Method,
  path: string,
  body?: unknown,
  { fetchImpl = fetch, bearer }: RequestOptions = {},
): Promise<unknown> {
  const url = `${baseUrl.replace(/\/+$/, '')}${path}`;
  const what = `${method} ${path}`;
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (bearer !== undefined) headers.Authorization = `Bearer ${bearer}`;

  let res: Response;
  try {
    res = await fetchImpl(url, {
      method,
      headers,
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
  } catch (err) {
    throw new ApiError('network', err instanceof Error ? err.message : String(err));
  }

  const text = res.status === 204 ? '' : await res.text();
  let parsed: unknown;
  if (text.length > 0) {
    try {
      parsed = JSON.parse(text);
    } catch {
      if (res.ok) throw new ApiError('shape', `${what} did not answer JSON`, res.status);
    }
  }
  if (!res.ok) throw errorFor(res.status, parsed, what);
  return parsed;
}

/** Where an authenticated call gets its access token, and how it gets a new one. */
export type AuthSource = {
  /** The current access token, or undefined when there is none or it has expired. */
  access: () => Promise<string | undefined>;
  /** Rotate the refresh token and resolve with the new access token. */
  refresh: () => Promise<string>;
};

/**
 * Run a bearer call. With no current access token it refreshes first; on a 401 it refreshes once and
 * retries once. A second 401 is the caller's: there is never a second retry.
 */
export async function withAuth<T>(call: (bearer: string) => Promise<T>, auth: AuthSource): Promise<T> {
  const current = await auth.access();
  if (current === undefined) return call(await auth.refresh());
  try {
    return await call(current);
  } catch (err) {
    if (!isApiError(err, 'unauthorized')) throw err;
    return call(await auth.refresh());
  }
}
