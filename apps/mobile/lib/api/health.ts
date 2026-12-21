// The one API call the W1a shell makes. The response type comes from the generated contract
// (@cotraining/contracts); nothing here hand-writes a request or response type.
import type { HealthResponse } from '@cotraining/contracts';

export type HealthErrorKind = 'http' | 'network' | 'shape';

export class HealthError extends Error {
  readonly kind: HealthErrorKind;
  readonly status?: number;

  constructor(kind: HealthErrorKind, message: string, status?: number) {
    super(message);
    this.name = 'HealthError';
    this.kind = kind;
    this.status = status;
  }
}

function isHealthResponse(body: unknown): body is HealthResponse {
  return (
    typeof body === 'object' &&
    body !== null &&
    !Array.isArray(body) &&
    (body as { status?: unknown }).status === 'ok'
  );
}

export async function getHealth(
  baseUrl: string,
  fetchImpl: typeof fetch = fetch,
): Promise<HealthResponse> {
  const url = `${baseUrl.replace(/\/+$/, '')}/health`;
  let res: Response;
  try {
    res = await fetchImpl(url, { method: 'GET', headers: { Accept: 'application/json' } });
  } catch (err) {
    throw new HealthError('network', err instanceof Error ? err.message : String(err));
  }
  if (!res.ok) {
    throw new HealthError('http', `GET /health answered ${res.status}`, res.status);
  }
  let body: unknown;
  try {
    body = JSON.parse(await res.text());
  } catch {
    throw new HealthError('shape', 'GET /health did not answer JSON');
  }
  if (!isHealthResponse(body)) {
    throw new HealthError('shape', 'GET /health answered an unexpected body');
  }
  return { status: body.status };
}
