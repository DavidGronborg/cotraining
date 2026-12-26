// Invite links, both ways. An invite opens at `/i/{code}`: the custom scheme `cotraining://i/{code}` or the
// universal link `https://<link domain>/i/{code}` (docs/DECISIONS.md W5 decision 7). The link domain comes
// from the app config (`extra.linkDomain`, from COTRAINING_LINK_DOMAIN); no component holds a URL.
import Constants from 'expo-constants';

const SCHEME = 'cotraining';
/** A code is one path segment of URL-safe characters (the API issues URL-safe random text). */
const CODE = /^[A-Za-z0-9_-]+$/;

function codeFromPath(path: string): string | null {
  const bare = path.split(/[?#]/)[0].replace(/^\/+/, '').replace(/\/+$/, '');
  const parts = bare.split('/');
  if (parts.length !== 2 || parts[0] !== 'i') return null;
  return CODE.test(parts[1]) ? parts[1] : null;
}

/**
 * The code in an invite path or link, or null. Takes `/i/{code}`, `i/{code}`, `cotraining://i/{code}` and
 * `https://<any host>/i/{code}`; a query or fragment is ignored, an extra segment is not an invite.
 */
export function parseInvitePath(path: string): string | null {
  const text = path.trim();
  if (text.length === 0) return null;
  const scheme = /^([a-z][a-z0-9+.-]*):\/\/(.*)$/i.exec(text);
  if (scheme === null) return codeFromPath(text);
  const [, name, rest] = scheme;
  if (name.toLowerCase() === SCHEME) return codeFromPath(rest);
  if (name.toLowerCase() === 'https') {
    const slash = rest.indexOf('/');
    return slash < 0 ? null : codeFromPath(rest.slice(slash));
  }
  return null;
}

/** What the user typed or pasted: a bare code or any invite link. Null when it is neither. */
export function parseInviteInput(text: string): string | null {
  const t = text.trim();
  if (t.length === 0) return null;
  if (CODE.test(t)) return t;
  return parseInvitePath(t);
}

function linkDomain(): string | undefined {
  const value: unknown = Constants.expoConfig?.extra?.linkDomain;
  return typeof value === 'string' && value.length > 0 ? value : undefined;
}

/** The link to share: the universal link when a link domain is configured, else the custom scheme. */
export function inviteLink(code: string): string {
  const domain = linkDomain();
  const path = `i/${encodeURIComponent(code)}`;
  return domain !== undefined ? `https://${domain}/${path}` : `${SCHEME}://${path}`;
}
