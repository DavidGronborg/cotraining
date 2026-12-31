// The display name a first Sign in with Apple can prefill (W14d). Apple gives the full name only on the
// first authorization, and only when the app asks for FULL_NAME; the email scope is never asked for.
// Pure: no store, no log. The result is sent once as `display_name` to PATCH /v1/me when the profile has
// none (lib/auth/session.ts), and kept nowhere else.

/** The API's cap (services/api settings display_name_max_chars); ProfileScreen keeps its own copy. */
export const DISPLAY_NAME_MAX = 50;

export type AppleFullName = {
  givenName?: string | null;
  familyName?: string | null;
  nickname?: string | null;
} | null;

/** Given and family name joined by one space, whitespace collapsed, cut to the cap; null when empty. */
export function displayNameFromApple(fullName: AppleFullName | undefined): string | null {
  if (!fullName) return null;
  const joined = [fullName.givenName, fullName.familyName]
    .map((part) => (typeof part === 'string' ? part : ''))
    .join(' ')
    .replace(/\s+/g, ' ')
    .trim();
  if (joined.length === 0) return null;
  return Array.from(joined).slice(0, DISPLAY_NAME_MAX).join('').trim();
}
