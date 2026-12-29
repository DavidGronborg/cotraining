// The admin token (W10, wp9-report-block-admin; ARCHITECTURE 6): held in memory only, for its lifetime
// (`admin_token_minutes` on the server, given as `expires_in`), with no refresh token. It is never written to
// expo-secure-store or any other store, so a restart, a member sign-out or its expiry ends it, and the admin
// signs in again: the member session (`session.ts`) clears it on every step out of signed-in. Only the hidden admin queue (features/admin) reads it; the member session never sees it.
import { create } from 'zustand';

type AdminSessionState = {
  token: string | null;
  /** Milliseconds since the epoch at which the token stops being valid. */
  expiresAt: number | null;
  /** Keep a fresh admin token that is valid for `expiresInSeconds` from `now` (ms). */
  set: (token: string, expiresInSeconds: number, now: number) => void;
  /** Forget the token: on a 404 from an admin call, at expiry, or on sign-out. */
  clear: () => void;
};

export const useAdminSession = create<AdminSessionState>((set) => ({
  token: null,
  expiresAt: null,
  set: (token, expiresInSeconds, now) => set({ token, expiresAt: now + expiresInSeconds * 1000 }),
  clear: () => set({ token: null, expiresAt: null }),
}));

/** The token while it is valid at `now` (ms), else null: from `expiresAt` on it is gone. */
export function validAdminToken(state: Pick<AdminSessionState, 'token' | 'expiresAt'>, now: number): string | null {
  if (state.token === null || state.expiresAt === null) return null;
  return now < state.expiresAt ? state.token : null;
}
