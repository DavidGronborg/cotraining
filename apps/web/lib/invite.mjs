// The invite page's logic, as plain JavaScript with JSDoc types so both the TSX component
// (components/InvitePage.tsx) and `node --test` (scripts/verify-export.test.mjs) import it without a loader.
//
// The page shows what the public preview GET /v1/invites/{code} returns and nothing more (AC-2.2,
// THREAT-MODEL T10): the three fields below, read through `normalizePreview` and `previewFields` only.
// No domain, app id or store address lives here: the API base URL and the get-the-app link are
// configuration (apps/web/AGENTS.md), and the universal link is the page's own origin.

/** The API's code alphabet (`token_urlsafe`) and its 200-character cap. */
export const INVITE_CODE = /^[A-Za-z0-9_-]{1,200}$/;

/** The pre-rendered shell's own path segment (lib/site.ts PLACEHOLDER_INVITE_CODE); never a real code. */
const SHELL_CODE = 'placeholder';

/** InvitePreviewResponse's properties, in display order (packages/contracts/openapi.json). */
export const PREVIEW_FIELDS = Object.freeze(['inviter_display_name', 'reliability', 'terms']);

/** ProposedTermsResponse's properties, in display order. */
export const TERMS_FIELDS = Object.freeze(['length_weeks', 'forfeit_text']);

/**
 * @typedef {'da' | 'en'} InviteLocale
 * @typedef {{ inviter_display_name: string | null, reliability: number, terms: { length_weeks: number, forfeit_text: string | null } }} InvitePreview
 * @typedef {'inviter_display_name' | 'reliability' | 'terms.length_weeks' | 'terms.forfeit_text'} PreviewFieldKey
 * @typedef {{ key: PreviewFieldKey, value: string | number | null }} PreviewField
 * @typedef {'ready' | 'invalid' | 'busy' | 'unreachable'} PreviewState
 */

/**
 * Reads the code from `/i/{code}` or `/en/i/{code}`, with or without a trailing slash.
 * @param {string} pathname
 * @returns {{ code: string, locale: InviteLocale } | undefined}
 */
export function parseInviteCode(pathname) {
  const m = /^\/(en\/)?i\/([^/]+)\/?$/.exec(typeof pathname === 'string' ? pathname : '');
  if (!m) return undefined;
  const code = m[2];
  if (!INVITE_CODE.test(code) || code === SHELL_CODE) return undefined;
  return { code, locale: m[1] ? 'en' : 'da' };
}

/** @param {unknown} v */
const isInt = (v) => typeof v === 'number' && Number.isInteger(v);
/** @param {unknown} v */
const isTextOrNull = (v) => v === null || typeof v === 'string';
/** @param {unknown} v @returns {v is Record<string, unknown>} */
const isObject = (v) => typeof v === 'object' && v !== null && !Array.isArray(v);

/**
 * A new object holding exactly the contract's fields, or undefined on any type mismatch. Unknown keys are dropped.
 * @param {unknown} json
 * @returns {InvitePreview | undefined}
 */
export function normalizePreview(json) {
  if (!isObject(json) || !isObject(json.terms)) return undefined;
  const { terms } = json;
  if (!isTextOrNull(json.inviter_display_name) || !isInt(json.reliability)) return undefined;
  if (!isInt(terms.length_weeks) || !isTextOrNull(terms.forfeit_text)) return undefined;
  return {
    inviter_display_name: /** @type {string | null} */ (json.inviter_display_name),
    reliability: /** @type {number} */ (json.reliability),
    terms: {
      length_weeks: /** @type {number} */ (terms.length_weeks),
      forfeit_text: /** @type {string | null} */ (terms.forfeit_text),
    },
  };
}

/**
 * What the page renders, in order, built only from PREVIEW_FIELDS and TERMS_FIELDS. A null forfeit is left out;
 * a null name stays in (the page shows its own "no name" text).
 * @param {InvitePreview} preview
 * @returns {PreviewField[]}
 */
export function previewFields(preview) {
  /** @type {PreviewField[]} */
  const out = [];
  const source = /** @type {Record<string, unknown>} */ (/** @type {unknown} */ (preview));
  for (const field of PREVIEW_FIELDS) {
    if (field === 'terms') {
      const nested = /** @type {Record<string, unknown>} */ (source[field]);
      for (const t of TERMS_FIELDS) {
        const value = /** @type {string | number | null} */ (nested[t]);
        if (t === 'forfeit_text' && value === null) continue;
        out.push({ key: /** @type {PreviewFieldKey} */ (`terms.${t}`), value });
      }
    } else {
      out.push({ key: /** @type {PreviewFieldKey} */ (field), value: /** @type {string | number | null} */ (source[field]) });
    }
  }
  return out;
}

/**
 * Maps an HTTP status (0 for a network failure) to the page's state.
 * @param {number} status
 * @returns {PreviewState}
 */
export function previewState(status) {
  if (status === 200) return 'ready';
  if (status === 404 || status === 422) return 'invalid';
  if (status === 429) return 'busy';
  return 'unreachable';
}

/**
 * The preview's URL under the configured API base URL (a base path is kept), or undefined when none is set.
 * @param {string | undefined} apiBaseUrl
 * @param {string} code
 * @returns {string | undefined}
 */
export function previewUrl(apiBaseUrl, code) {
  if (typeof apiBaseUrl !== 'string' || apiBaseUrl.trim() === '') return undefined;
  const base = apiBaseUrl.trim().endsWith('/') ? apiBaseUrl.trim() : `${apiBaseUrl.trim()}/`;
  return new URL(`v1/invites/${encodeURIComponent(code)}`, base).toString();
}

/**
 * The open-in-app link (the app's scheme) and the universal link (this page's own address on `origin`).
 * @param {string} code
 * @param {string} origin
 * @returns {{ app: string, universal: string }}
 */
export function deepLinks(code, origin) {
  const c = encodeURIComponent(code);
  return { app: `cotraining://i/${c}`, universal: `${origin}/i/${c}` };
}

const LOOPBACK = new Set(['localhost', '127.0.0.1']);

/**
 * @param {string} name
 * @param {string} raw
 * @param {boolean} allowLoopbackHttp
 * @param {boolean} pathOnly true when a query or fragment is refused too
 * @param {string[]} problems
 */
function checkUrl(name, raw, allowLoopbackHttp, pathOnly, problems) {
  let u;
  try {
    u = new URL(raw);
  } catch {
    problems.push(`${name} is not a URL`);
    return;
  }
  const httpOk = allowLoopbackHttp && u.protocol === 'http:' && LOOPBACK.has(u.hostname);
  if (u.protocol !== 'https:' && !httpOk) {
    problems.push(`${name} must be an https URL${allowLoopbackHttp ? ' (http only on localhost)' : ''}`);
  }
  if (u.username !== '' || u.password !== '') problems.push(`${name} must not carry credentials`);
  if (pathOnly && (u.search !== '' || u.hash !== '')) problems.push(`${name} must not carry a query or fragment`);
}

/**
 * The page's build-time configuration. Unset gives ''. Strict (a deploy build) also refuses an unset API base URL.
 * Throws an Error naming the variable, never its value.
 * @param {Record<string, string | undefined>} env
 * @param {{ strict?: boolean }} [options]
 * @returns {{ apiBaseUrl: string, getAppUrl: string }}
 */
export function readWebConfig(env, { strict = false } = {}) {
  const problems = [];
  const apiBaseUrl = (env.COTRAINING_API_BASE_URL ?? '').trim();
  const getAppUrl = (env.COTRAINING_GET_APP_URL ?? '').trim();
  if (apiBaseUrl !== '') checkUrl('COTRAINING_API_BASE_URL', apiBaseUrl, true, true, problems);
  else if (strict) problems.push('COTRAINING_API_BASE_URL is not set');
  if (getAppUrl !== '') checkUrl('COTRAINING_GET_APP_URL', getAppUrl, false, false, problems);
  if (problems.length > 0) throw new Error(problems.join('; '));
  return { apiBaseUrl, getAppUrl };
}
