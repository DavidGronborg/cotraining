// One invite code held across sign-in, in memory only (the rule `pending` keeps in lib/auth/session.ts): an
// invite link that arrives before sign-in, or while screen 1 or 2 shows, opens its preview once the user is
// signed in. Never persisted: a code is a credential (THREAT-MODEL T10), and it is cleared on sign-out.
import { create } from 'zustand';

export type PendingInviteState = {
  code: string | null;
  /** Hold a code from a link; a newer link replaces an older one. */
  hold: (code: string) => void;
  /** The held code, once: the holder is empty afterwards. */
  take: () => string | null;
  clear: () => void;
};

export const usePendingInvite = create<PendingInviteState>((set, get) => ({
  code: null,
  hold: (code) => set({ code }),
  take: () => {
    const { code } = get();
    if (code !== null) set({ code: null });
    return code;
  },
  clear: () => set({ code: null }),
}));
