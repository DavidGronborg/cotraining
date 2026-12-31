// One magic-link token held between the link opening the app and the route that verifies it (W14d), in
// memory only, as lib/pact/pending-invite.ts holds an invite code. Never persisted: the token is a
// credential, single use, and it is cleared on sign-out.
import { create } from 'zustand';

export type PendingMagicLinkState = {
  token: string | null;
  /** Hold a token from a link; a newer link replaces an older one. */
  hold: (token: string) => void;
  /** The held token, once: the holder is empty afterwards. */
  take: () => string | null;
  clear: () => void;
};

export const usePendingMagicLink = create<PendingMagicLinkState>((set, get) => ({
  token: null,
  hold: (token) => set({ token }),
  take: () => {
    const { token } = get();
    if (token !== null) set({ token: null });
    return token;
  },
  clear: () => set({ token: null }),
}));
