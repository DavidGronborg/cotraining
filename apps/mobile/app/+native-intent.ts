// Not a route: expo-router calls `redirectSystemPath` for every link the system opens the app with, before it
// navigates. An invite link (`cotraining://i/{code}` or `https://<link domain>/i/{code}`) becomes the preview
// route `/invite/{code}`, and its code is held in memory (lib/pact/pending-invite.ts), because the session
// guards drop a guarded route while the session loads or the user is signed out: the root layout opens the
// held code once the user is signed in. Any other path passes through unchanged. It never throws: a link the
// parser cannot read is passed on as it came (the router's own advice for this hook).
import type { NativeIntent } from 'expo-router';

import { parseInvitePath } from '../lib/pact/invite-link';
import { usePendingInvite } from '../lib/pact/pending-invite';

export const redirectSystemPath: NonNullable<NativeIntent['redirectSystemPath']> = ({ path }) => {
  try {
    const code = parseInvitePath(path);
    if (code === null) return path;
    usePendingInvite.getState().hold(code);
    return `/invite/${encodeURIComponent(code)}`;
  } catch {
    return path;
  }
};
