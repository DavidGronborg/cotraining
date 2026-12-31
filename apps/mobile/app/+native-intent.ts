// Not a route: expo-router calls `redirectSystemPath` for every link the system opens the app with, before it
// navigates. A magic link (`https://<link domain>/auth/magic-link?token=…` or the `cotraining://` form, W14d)
// becomes the signed-out route `/welcome/magic-link`, and its token is held in memory (lib/auth/pending-magic-link.ts)
// so it never appears in a route or the navigation state; with extra.magicLink off it becomes `/` and nothing is
// held. An invite link (`cotraining://i/{code}` or `https://<link domain>/i/{code}`) becomes the preview route `/invite/{code}`, and its code is held in memory
// (lib/pact/pending-invite.ts), because the session guards drop a guarded route while the session loads or the
// user is signed out: the root layout opens the held code once the user is signed in. Any other path passes
// through unchanged. It never throws: a link the parsers cannot read is passed on as it came (the router's own
// advice for this hook).
import type { NativeIntent } from 'expo-router';

import { magicLinkEnabled } from '../lib/auth/flags';
import { parseMagicLinkPath } from '../lib/auth/magic-link';
import { usePendingMagicLink } from '../lib/auth/pending-magic-link';
import { parseInvitePath } from '../lib/pact/invite-link';
import { usePendingInvite } from '../lib/pact/pending-invite';

export const redirectSystemPath: NonNullable<NativeIntent['redirectSystemPath']> = ({ path }) => {
  try {
    const token = parseMagicLinkPath(path);
    if (token !== null) {
      // With extra.magicLink off the link route does not exist (review F-m2): the link is dropped, never held.
      if (!magicLinkEnabled()) return '/';
      usePendingMagicLink.getState().hold(token);
      return '/welcome/magic-link';
    }
    const code = parseInvitePath(path);
    if (code === null) return path;
    usePendingInvite.getState().hold(code);
    return `/invite/${encodeURIComponent(code)}`;
  } catch {
    return path;
  }
};
