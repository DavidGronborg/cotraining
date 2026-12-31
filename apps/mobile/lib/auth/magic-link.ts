// The magic link (W14d): the API mails `https://<link domain>/auth/magic-link?token=…` (or, without a link
// domain, `cotraining://auth/magic-link?token=…`). The token is a credential: it is read here, held in memory
// only (lib/auth/pending-magic-link.ts) and sent once to POST /v1/auth/magic-link/verify; it is never logged
// or stored. Invite links (`/i/{code}`, lib/pact/invite-link.ts) are never read as a magic link.

const SCHEME = 'cotraining';
const PATH = 'auth/magic-link';
/** The API's opaque token is URL-safe base64 text (secrets.token_urlsafe); a generous cap keeps junk out. */
const TOKEN = /^[A-Za-z0-9_-]{1,512}$/;

function tokenFromPathAndQuery(rest: string): string | null {
  const [beforeHash] = rest.split('#');
  const q = beforeHash.indexOf('?');
  const path = (q < 0 ? beforeHash : beforeHash.slice(0, q)).replace(/^\/+/, '').replace(/\/+$/, '');
  if (path !== PATH || q < 0) return null;
  let token: string | null = null;
  for (const part of beforeHash.slice(q + 1).split('&')) {
    const eq = part.indexOf('=');
    const name = eq < 0 ? part : part.slice(0, eq);
    if (name !== 'token') continue;
    let raw: string;
    try {
      raw = decodeURIComponent(eq < 0 ? '' : part.slice(eq + 1));
    } catch {
      return null;
    }
    if (token !== null) return null; // two tokens: neither is trusted
    token = raw;
  }
  return token !== null && TOKEN.test(token) ? token : null;
}

/**
 * The token in a magic-link path or link, or null. Takes `/auth/magic-link?token=…` (expo-router's path),
 * `cotraining://auth/magic-link?token=…` and `https://<any host>/auth/magic-link?token=…`. Never throws.
 */
export function parseMagicLinkPath(path: string): string | null {
  if (typeof path !== 'string') return null;
  const text = path.trim();
  if (text.length === 0) return null;
  const scheme = /^([a-z][a-z0-9+.-]*):\/\/(.*)$/i.exec(text);
  if (scheme === null) return tokenFromPathAndQuery(text);
  const [, name, rest] = scheme;
  if (name.toLowerCase() === SCHEME) return tokenFromPathAndQuery(rest);
  if (name.toLowerCase() === 'https') {
    const slash = rest.indexOf('/');
    return slash < 0 ? null : tokenFromPathAndQuery(rest.slice(slash));
  }
  return null;
}
