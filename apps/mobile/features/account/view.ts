// Pure reads for the data section's export (screen 22; W11, wp9-retract-and-retention-mobile). `now` is passed in.
// The API answers only `ready` or `expired` (services/api/cotraining/http/me.py:128-133): the zip is built in the
// request, so there is no preparing state to show.
import type { ExportResponse } from '../../lib/api/account';

export type ExportState = 'ready' | 'expired';

/** Expired when the API says so, or once its `expires_at` has passed on this device's clock. */
export function exportState(exp: ExportResponse, now: Date): ExportState {
  if (exp.status === 'expired') return 'expired';
  return Date.parse(exp.expires_at) <= now.getTime() ? 'expired' : 'ready';
}

/** The expiry as the member reads it, in the app's language (the AdminReportsScreen pattern). */
export function expiryText(iso: string, language: string): string {
  return new Date(iso).toLocaleString(language, { dateStyle: 'medium', timeStyle: 'short' });
}
