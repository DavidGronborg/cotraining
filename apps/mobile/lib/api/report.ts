// A member's report (`POST /v1/reports`, W10 wp9-report-block-admin; AC-9.1). The body is a target kind, the
// target's id and a reason code: there is no free-text field (THREAT-MODEL T13). The call takes the access token as
// a bearer and is run through the session's `authed` (lib/auth/session.ts). Types come from @cotraining/contracts.
//
// Refusals (services/api/cotraining/http/reports.py): a target the caller cannot reach is one 404. A second report
// on the same open target answers the first one's id: it is never an error.
import type { components } from '@cotraining/contracts';

import { ApiError, isApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type ReportCreate = Schemas['ReportCreate'];
export type ReportReceipt = Schemas['ReportReceiptResponse'];
export type ReportTargetKind = Schemas['ReportTargetKind'];
export type ReportReason = Schemas['ReportReason'];

/** The reason codes, in the order the panel lists them (the API's closed list, `ReportReason`). */
export const REPORT_REASONS: readonly ReportReason[] = ['harassment', 'unsafe', 'other'];

type Fetch = typeof fetch;

export function asReceipt(body: unknown): ReportReceipt {
  if (typeof body !== 'object' || body === null || typeof (body as { id?: unknown }).id !== 'string') {
    throw new ApiError('shape', 'a report answer had an unexpected body');
  }
  return { id: (body as { id: string }).id };
}

/** File a report: it lands in the admin queue, and the person reported is never told. */
export async function fileReport(baseUrl: string, bearer: string, body: ReportCreate, fetchImpl?: Fetch): Promise<ReportReceipt> {
  return asReceipt(await requestJson(baseUrl, 'POST', '/v1/reports', body, { fetchImpl, bearer }));
}

export type ReportErrorKind = 'network' | 'gone' | 'other';

/** How the panel reads a refusal: offline, a target no longer reachable (404), or anything else. */
export function reportErrorKind(err: unknown): ReportErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.status === 404) return 'gone';
  return 'other';
}
