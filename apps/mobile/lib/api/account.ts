// Deleting the account and exporting its data (W11, wp9-retract-and-retention-mobile; AC-9.2), the mobile half of
// the routes wp9-erasure-export-retention landed (services/api/cotraining/http/me.py:219-302):
//
// - `DELETE /v1/me`: no body, 202 `ErasureResponse`. A repeated request answers the open request's id.
// - `POST /v1/me/export`: no body, 202 `ExportResponse`. The zip is built in the request, so the status is `ready` in
//   the answer: there is no preparing state, and no link or mail is sent.
// - `GET /v1/me/exports/{id}`: the same shape.
// - `GET /v1/me/exports/{id}/file`: the zip itself (`application/zip`), bearer only.
//
// Refusals: 401 and 503 (a provider not configured) on every route; 404 for no such user, or another user's, an
// unknown or an expired export. No route documents a 409. After the 202 of a deletion every route answers 401
// (docs/DECISIONS.md W10 item 14 A1), so no authed call can follow it. A ready export under 60 minutes old is
// returned again by a new request (A3). Every call takes the access token as a bearer and is run through the
// session's `authed` (lib/auth/session.ts). Types come from @cotraining/contracts; none is written here. These calls
// live apart from lib/api/me.ts so that the tests mocking that module as `{ getMe, updateMe }` stay as they are.
import type { components } from '@cotraining/contracts';

import { ApiError, errorFor, isApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type ErasureResponse = Schemas['ErasureResponse'];
export type ExportResponse = Schemas['ExportResponse'];
export type ExportStatus = ExportResponse['status'];

type Fetch = typeof fetch;

const EXPORT_STATUSES: readonly ExportStatus[] = ['ready', 'expired'];

function isObject(body: unknown): body is Record<string, unknown> {
  return typeof body === 'object' && body !== null;
}

export function asErasure(body: unknown): ErasureResponse {
  if (!isObject(body) || typeof body.erasure_request_id !== 'string') {
    throw new ApiError('shape', 'a deletion answer had an unexpected body');
  }
  return { erasure_request_id: body.erasure_request_id };
}

export function asExport(body: unknown): ExportResponse {
  if (
    !isObject(body) ||
    typeof body.export_id !== 'string' ||
    typeof body.created_at !== 'string' ||
    typeof body.expires_at !== 'string' ||
    typeof body.size_bytes !== 'number' ||
    !EXPORT_STATUSES.includes(body.status as ExportStatus)
  ) {
    throw new ApiError('shape', 'an export answer had an unexpected body');
  }
  return {
    export_id: body.export_id,
    status: body.status as ExportStatus,
    created_at: body.created_at,
    expires_at: body.expires_at,
    size_bytes: body.size_bytes,
  };
}

/** Ask for the account to be deleted: access ends at once, the rest within the completion window. */
export async function requestErasure(baseUrl: string, bearer: string, fetchImpl?: Fetch): Promise<ErasureResponse> {
  return asErasure(await requestJson(baseUrl, 'DELETE', '/v1/me', undefined, { fetchImpl, bearer }));
}

/** Ask for an export of the member's data; it answers ready, with the time it expires. */
export async function requestExport(baseUrl: string, bearer: string, fetchImpl?: Fetch): Promise<ExportResponse> {
  return asExport(await requestJson(baseUrl, 'POST', '/v1/me/export', undefined, { fetchImpl, bearer }));
}

/** One of the member's exports, by id. */
export async function getExport(baseUrl: string, bearer: string, exportId: string, fetchImpl?: Fetch): Promise<ExportResponse> {
  const path = `/v1/me/exports/${encodeURIComponent(exportId)}`;
  return asExport(await requestJson(baseUrl, 'GET', path, undefined, { fetchImpl, bearer }));
}

/**
 * The export's zip. It cannot go through `requestJson`, which refuses a body that is not JSON, so it maps refusals
 * through the same `errorFor`. No adapter calls it in this slice: opening the file is a port
 * (features/account/export-file.ts) whose adapter is a follow-up.
 */
export async function getExportFile(
  baseUrl: string,
  bearer: string,
  exportId: string,
  fetchImpl: Fetch = fetch,
): Promise<{ bytes: ArrayBuffer }> {
  const path = `/v1/me/exports/${encodeURIComponent(exportId)}/file`;
  const what = `GET ${path}`;
  let res: Response;
  try {
    res = await fetchImpl(`${baseUrl.replace(/\/+$/, '')}${path}`, {
      method: 'GET',
      headers: { Accept: 'application/zip', Authorization: `Bearer ${bearer}` },
    });
  } catch (err) {
    throw new ApiError('network', err instanceof Error ? err.message : String(err));
  }
  if (!res.ok) {
    let parsed: unknown;
    try {
      parsed = JSON.parse(await res.text());
    } catch {
      parsed = undefined;
    }
    throw errorFor(res.status, parsed, what);
  }
  const type = res.headers.get('content-type') ?? '';
  if (!type.startsWith('application/zip')) throw new ApiError('shape', `${what} did not answer a zip`, res.status);
  return { bytes: await res.arrayBuffer() };
}

export type AccountErrorKind = 'network' | 'unavailable' | 'gone' | 'other';

/** How the panels read a refusal: offline, not available now (503), gone (404), or anything else. */
export function accountErrorKind(err: unknown): AccountErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.kind === 'unavailable') return 'unavailable';
  if (err.status === 404) return 'gone';
  return 'other';
}
