// The pair chat calls (W13a, wp4b-mobile-chat; AC-4.14) over the landed HTTP chat API (W12a, wp4b-pair-chat-api):
// `GET /v1/pacts/{pact_id}/timeline` (the thread, oldest first, with an opaque cursor), `POST
// /v1/pacts/{pact_id}/timeline/messages` (a text message) and `POST /v1/timeline/{item_id}/reactions` (a closed code on a
// message; 201 new, 200 the same again). Every call takes the access token as a bearer and is run through the session's
// `authed` (lib/auth/session.ts). Types come from @cotraining/contracts; nothing here hand-writes a request or response.
//
// Only the `before` cursor is used, to page back: the polling form of the list is left unused, because the app has no
// live updates before the WP4 gate (D6, cotraining-D11). The contract types an item's `kind` and `reaction` as plain
// strings, so the guards read them: a kind or a reaction code the app does not know becomes `{ kind: 'other' }`
// without its body, which the thread view skips, never raw text on screen. A missing field is a `shape` error.
// Refusals (services/api/cotraining/http/chat.py): 404 to a missing pact or item, a non-member and a pair with a block
// between them (one body: a block is silent); 409 `chat_closed` to a write the pact refuses; 422 to a bad cursor or
// text. No error built here carries message text.
import type { components } from '@cotraining/contracts';

import { ApiError, isApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type ReactionCode = Schemas['ReactionCode'];
export type TimelinePageResponse = Schemas['TimelinePageResponse'];

/** The four closed reaction codes, in the order a message shows them (the API's `ReactionCode`). */
export const REACTION_CODES = ['thumbs_up', 'strong', 'clap', 'heart'] as const satisfies readonly ReactionCode[];

// Compile-time exhaustiveness: a code the contract adds and this list lacks fails the typecheck here.
type MissingCode = Exclude<ReactionCode, (typeof REACTION_CODES)[number]>;
const exhaustive: [MissingCode] extends [never] ? true : never = true;
void exhaustive;

export type ChatMessage = {
  kind: 'message';
  id: string;
  actor_id: string;
  created_at: string;
  /** Null for a message whose author's account was deleted (W12a decision 10). */
  body: string | null;
};
export type ChatReaction = { kind: 'reaction'; id: string; actor_id: string; created_at: string; ref_id: string; reaction: ReactionCode };
/** An item of a kind (or a reaction of a code) this app does not draw: kept only so a page's order holds. */
export type ChatOther = { kind: 'other'; id: string };
export type ChatItem = ChatMessage | ChatReaction | ChatOther;
export type ChatPage = { items: ChatItem[]; older: string | null; newer: string | null };

type Fetch = typeof fetch;

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function isNullableString(v: unknown): v is string | null {
  return v === null || typeof v === 'string';
}

export function isReactionCode(v: unknown): v is ReactionCode {
  return typeof v === 'string' && (REACTION_CODES as readonly string[]).includes(v);
}

function shape(): ApiError {
  return new ApiError('shape', 'a chat answer had an unexpected body');
}

/** One item through the guard: a message, a reaction, or `other` for what the app does not draw. */
export function asTimelineItem(v: unknown): ChatItem {
  if (
    !isObject(v) ||
    typeof v.id !== 'string' ||
    typeof v.kind !== 'string' ||
    typeof v.actor_id !== 'string' ||
    typeof v.created_at !== 'string' ||
    !isNullableString(v.body) ||
    !isNullableString(v.ref_id) ||
    !isNullableString(v.reaction)
  ) {
    throw shape();
  }
  const base = { id: v.id, actor_id: v.actor_id, created_at: v.created_at };
  if (v.kind === 'message') return { kind: 'message', ...base, body: v.body };
  if (v.kind === 'reaction' && typeof v.ref_id === 'string' && isReactionCode(v.reaction)) {
    return { kind: 'reaction', ...base, ref_id: v.ref_id, reaction: v.reaction };
  }
  return { kind: 'other', id: v.id };
}

export function asTimelinePage(body: unknown): ChatPage {
  if (!isObject(body) || !Array.isArray(body.items) || !isNullableString(body.older) || !isNullableString(body.newer)) {
    throw shape();
  }
  return { items: body.items.map(asTimelineItem), older: body.older, newer: body.newer };
}

const pactPath = (pactId: string) => `/v1/pacts/${encodeURIComponent(pactId)}`;

/** One page of the thread: the newest page, or with `before` the page older than that cursor. */
export async function getTimeline(
  baseUrl: string,
  bearer: string,
  pactId: string,
  { before, limit }: { before?: string; limit?: number } = {},
  fetchImpl?: Fetch,
): Promise<ChatPage> {
  const query = new URLSearchParams();
  if (before !== undefined) query.set('before', before);
  if (limit !== undefined) query.set('limit', String(limit));
  const qs = query.toString();
  const path = `${pactPath(pactId)}/timeline${qs.length > 0 ? `?${qs}` : ''}`;
  return asTimelinePage(await requestJson(baseUrl, 'GET', path, undefined, { fetchImpl, bearer }));
}

/** Send a text message (already trimmed and within the limit: features/chat/rules.ts `sendableText`). */
export async function sendMessage(baseUrl: string, bearer: string, pactId: string, text: string, fetchImpl?: Fetch): Promise<ChatItem> {
  const body: Schemas['MessageCreate'] = { text };
  return asTimelineItem(await requestJson(baseUrl, 'POST', `${pactPath(pactId)}/timeline/messages`, body, { fetchImpl, bearer }));
}

/** React to a message with a closed code. The same code again answers 200 and writes nothing. */
export async function addReaction(
  baseUrl: string,
  bearer: string,
  itemId: string,
  reaction: ReactionCode,
  fetchImpl?: Fetch,
): Promise<ChatItem> {
  const body: Schemas['ReactionCreate'] = { reaction };
  const path = `/v1/timeline/${encodeURIComponent(itemId)}/reactions`;
  return asTimelineItem(await requestJson(baseUrl, 'POST', path, body, { fetchImpl, bearer }));
}

export type ChatErrorKind = 'not-found' | 'closed' | 'invalid' | 'network' | 'unavailable' | 'shape' | 'other';

/** How the screen reads a chat failure. A 404 never says why (a block is silent); 409 `chat_closed` is `closed`. */
export function chatErrorKind(err: unknown): ChatErrorKind {
  if (!isApiError(err)) return 'other';
  if (err.kind === 'network') return 'network';
  if (err.kind === 'unavailable' || err.status === 503) return 'unavailable';
  if (err.kind === 'shape') return 'shape';
  if (err.status === 404) return 'not-found';
  if (err.status === 409 && err.code === 'chat_closed') return 'closed';
  if (err.status === 422) return 'invalid';
  return 'other';
}
