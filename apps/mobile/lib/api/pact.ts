// The pact and invite calls (/v1/pacts, /v1/invites). Every signed-in call takes the access token as a
// bearer and is run through the session's `authed` (lib/auth/session.ts), so a 401 refreshes once. The invite
// preview is public: the code is its key, and it sends no bearer. Types come from @cotraining/contracts.
//
// Refusals the screens tell apart (services/api/cotraining/http/invites.py, docs/DECISIONS.md W4 pact-api
// decisions 4, 6 and 7): an unknown, expired, used or own invite, or a full or non-pending pact, is one 404;
// too many previews is a 429; an illegal step on a pact is a 409 whose code the screens never show.
import type { components } from '@cotraining/contracts';

import { ApiError, isApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type Pact = Schemas['PactResponse'];
export type PactMember = Schemas['MemberResponse'];
export type PactCreate = Schemas['PactCreate'];
export type PactSign = Schemas['PactSign'];
export type Invite = Schemas['InviteResponse'];
export type InvitePreview = Schemas['InvitePreviewResponse'];

type Fetch = typeof fetch;

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function isMember(v: unknown): v is PactMember {
  return isObject(v) && typeof v.user_id === 'string' && typeof v.joined_at === 'string';
}

export function asPact(body: unknown): Pact {
  if (
    !isObject(body) ||
    typeof body.id !== 'string' ||
    typeof body.status !== 'string' ||
    typeof body.length_weeks !== 'number' ||
    !Array.isArray(body.members) ||
    !body.members.every(isMember)
  ) {
    throw new ApiError('shape', 'a pact answer had an unexpected body');
  }
  return body as unknown as Pact;
}

export function asPacts(body: unknown): Pact[] {
  if (!Array.isArray(body)) throw new ApiError('shape', 'GET /v1/pacts did not answer a list');
  return body.map(asPact);
}

export function asInvite(body: unknown): Invite {
  if (!isObject(body) || typeof body.code !== 'string' || body.code.length === 0 || typeof body.expires_at !== 'string') {
    throw new ApiError('shape', 'an invite answer had an unexpected body');
  }
  return { code: body.code, expires_at: body.expires_at };
}

export function asPreview(body: unknown): InvitePreview {
  const terms = isObject(body) ? body.terms : undefined;
  if (
    !isObject(body) ||
    typeof body.reliability !== 'number' ||
    !(body.inviter_display_name === null || typeof body.inviter_display_name === 'string') ||
    !isObject(terms) ||
    typeof terms.length_weeks !== 'number'
  ) {
    throw new ApiError('shape', 'an invite preview had an unexpected body');
  }
  return {
    inviter_display_name: body.inviter_display_name,
    reliability: body.reliability,
    terms: {
      length_weeks: terms.length_weeks,
      forfeit_text: typeof terms.forfeit_text === 'string' ? terms.forfeit_text : null,
    },
  };
}

const pactPath = (id: string) => `/v1/pacts/${encodeURIComponent(id)}`;
const invitePath = (code: string) => `/v1/invites/${encodeURIComponent(code)}`;

/** The pacts the user is a current member of (an ended pact the partner left can still be among them). */
export async function listPacts(baseUrl: string, bearer: string, fetchImpl?: Fetch): Promise<Pact[]> {
  return asPacts(await requestJson(baseUrl, 'GET', '/v1/pacts', undefined, { fetchImpl, bearer }));
}

export async function createPact(baseUrl: string, bearer: string, body: PactCreate, fetchImpl?: Fetch): Promise<Pact> {
  return asPact(await requestJson(baseUrl, 'POST', '/v1/pacts', body, { fetchImpl, bearer }));
}

/** A new single-use code for a pending pact. The code is shown once: never cache or store it. */
export async function issueInvite(baseUrl: string, bearer: string, pactId: string, fetchImpl?: Fetch): Promise<Invite> {
  return asInvite(await requestJson(baseUrl, 'POST', `${pactPath(pactId)}/invites`, undefined, { fetchImpl, bearer }));
}

export async function signPact(
  baseUrl: string,
  bearer: string,
  pactId: string,
  body: PactSign,
  fetchImpl?: Fetch,
): Promise<Pact> {
  return asPact(await requestJson(baseUrl, 'POST', `${pactPath(pactId)}/sign`, body, { fetchImpl, bearer }));
}

/** The public preview: who invites, their reliability and the proposed terms. No bearer is sent. */
export async function previewInvite(baseUrl: string, code: string, fetchImpl?: Fetch): Promise<InvitePreview> {
  return asPreview(await requestJson(baseUrl, 'GET', invitePath(code), undefined, { fetchImpl }));
}

/** Join the pact as its second member; the code is used up. */
export async function acceptInvite(baseUrl: string, bearer: string, code: string, fetchImpl?: Fetch): Promise<Pact> {
  return asPact(await requestJson(baseUrl, 'POST', `${invitePath(code)}/accept`, undefined, { fetchImpl, bearer }));
}

/**
 * Block my partner (W10, AC-9.1): the pact ends at once, a live session ends, and the partner is not told why.
 * Answers 204; afterwards the pact is no longer mine (404), so the pacts list drops it.
 */
export async function blockPartner(baseUrl: string, bearer: string, pactId: string, fetchImpl?: Fetch): Promise<void> {
  await requestJson(baseUrl, 'POST', `${pactPath(pactId)}/block`, undefined, { fetchImpl, bearer });
}

export type PactErrorKind = 'expired' | 'too-many' | 'conflict' | 'network' | 'unavailable' | 'other';

/** How a screen reads a refusal. Mapped by status only: a 409's code never reaches the copy. */
export function pactErrorKind(err: unknown): PactErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.kind === 'unavailable' || err.status === 503) return 'unavailable';
  if (err.status === 404) return 'expired';
  if (err.status === 429) return 'too-many';
  if (err.status === 409) return 'conflict';
  return 'other';
}
