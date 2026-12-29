// The admin queue calls (`/v1/admin/*` and `POST /v1/auth/admin/sign-in`, W10 wp9-report-block-admin; ARCHITECTURE 6).
// The admin token is not the member's: it comes from the admin sign-in, lives only in lib/auth/admin-session.ts
// (memory, never stored) and is sent as the bearer here, never through the member session's `authed`. Every admin
// route answers 404 without a valid admin token. A report id the server does not know answers the same shared 404
// body (the admin surface is not revealed, ARCHITECTURE 6), so one response cannot tell the two apart; where it
// arrives can (`adminErrorKind`, W10 decision 13): a 404 on the queue read means "sign in again", a 404 on a command
// (close, hold, release) is a gone report. The command's settle reads the queue again, so a lost claim still signs
// out one request later, and a gone report just leaves the list. The queue screen reads the list only; the server's single-report read (`GET /v1/admin/reports/{id}`) has no client call until
// a screen needs it. Types come from @cotraining/contracts.
import type { components } from '@cotraining/contracts';

import { ApiError, isApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type AdminReport = Schemas['AdminReportResponse'];
export type AdminToken = Schemas['AdminTokenResponse'];
export type AdminSignIn = Schemas['AdminSignIn'];
export type ReportOutcome = Schemas['ReportOutcome'];

/** The outcomes an admin closes a report with, in the order the screen lists them. */
export const REPORT_OUTCOMES: readonly ReportOutcome[] = ['no_action', 'action_taken'];

type Fetch = typeof fetch;

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

export function asAdminReport(body: unknown): AdminReport {
  if (
    !isObject(body) ||
    typeof body.id !== 'string' ||
    typeof body.target_kind !== 'string' ||
    typeof body.reason !== 'string' ||
    typeof body.status !== 'string' ||
    typeof body.created_at !== 'string' ||
    typeof body.due_at !== 'string' ||
    typeof body.overdue !== 'boolean' ||
    typeof body.on_hold !== 'boolean'
  ) {
    throw new ApiError('shape', 'an admin report had an unexpected body');
  }
  return body as unknown as AdminReport;
}

export function asAdminToken(body: unknown): AdminToken {
  if (!isObject(body) || typeof body.access_token !== 'string' || typeof body.expires_in !== 'number') {
    throw new ApiError('shape', 'the admin sign-in had an unexpected body');
  }
  return { access_token: body.access_token, expires_in: body.expires_in, token_type: 'bearer' };
}

const reportPath = (id: string) => `/v1/admin/reports/${encodeURIComponent(id)}`;

/** Exchange an allow-listed Apple or Google ID token for an admin token (no refresh token). Public: no bearer. */
export async function adminSignIn(baseUrl: string, body: AdminSignIn, fetchImpl?: Fetch): Promise<AdminToken> {
  return asAdminToken(await requestJson(baseUrl, 'POST', '/v1/auth/admin/sign-in', body, { fetchImpl }));
}

/** The queue: open reports first, oldest due first, then closed ones. */
export async function listReports(baseUrl: string, bearer: string, fetchImpl?: Fetch): Promise<AdminReport[]> {
  const body = await requestJson(baseUrl, 'GET', '/v1/admin/reports', undefined, { fetchImpl, bearer });
  if (!Array.isArray(body)) throw new ApiError('shape', 'GET /v1/admin/reports did not answer a list');
  return body.map(asAdminReport);
}

export async function closeReport(
  baseUrl: string,
  bearer: string,
  reportId: string,
  outcome: ReportOutcome,
  fetchImpl?: Fetch,
): Promise<AdminReport> {
  const body: Schemas['ReportClose'] = { outcome };
  return asAdminReport(await requestJson(baseUrl, 'POST', `${reportPath(reportId)}/close`, body, { fetchImpl, bearer }));
}

export async function placeHold(baseUrl: string, bearer: string, reportId: string, fetchImpl?: Fetch): Promise<AdminReport> {
  return asAdminReport(
    await requestJson(baseUrl, 'POST', `${reportPath(reportId)}/legal-hold`, undefined, { fetchImpl, bearer }),
  );
}

export async function releaseHold(baseUrl: string, bearer: string, reportId: string, fetchImpl?: Fetch): Promise<AdminReport> {
  return asAdminReport(
    await requestJson(baseUrl, 'POST', `${reportPath(reportId)}/legal-hold/release`, undefined, { fetchImpl, bearer }),
  );
}

export type AdminErrorKind = 'signed-out' | 'gone' | 'conflict' | 'network' | 'other';

/** Where an admin call failed: the queue read, or a command on one report. */
export type AdminCallSource = 'queue' | 'command';

/**
 * How the screen reads a refusal. A 404 on the queue read drops the admin token (no claim, or it expired); a 404 on a
 * command is a gone report (`gone`), which keeps the token: the queue read that follows answers 404 itself if the claim
 * is what went. A 409 is a report that moved.
 */
export function adminErrorKind(err: unknown, source: AdminCallSource = 'queue'): AdminErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.status === 404) return source === 'command' ? 'gone' : 'signed-out';
  if (err.status === 409) return 'conflict';
  return 'other';
}
