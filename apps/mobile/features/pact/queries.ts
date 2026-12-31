// The pact data the screens read, through TanStack Query. Every signed-in call goes through the session's
// `authed` (one refresh on a 401, sign-out on a second); the invite preview is public and sends no bearer.
// An invite code returned by issueInvite is never put in the query cache: the screen holds it in component
// state and drops it on unmount, because the API shows it once (docs/DECISIONS.md W4 pact-api decision 4).
// A code being previewed is in the cache only as the preview query's key while the preview screen is mounted:
// the query has `gcTime: 0` and is removed on unmount (W5 decision 14).
import { type QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';

import { apiBaseUrl } from '../../lib/api/config';
import {
  acceptInvite,
  createPact,
  issueInvite,
  listPacts,
  type Pact,
  type PactMember,
  pactErrorKind,
  previewInvite,
  signPact,
} from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { consentLocale } from './consent';
import { CONSENT_TEXT_VERSION, DEFAULT_LENGTH_WEEKS } from './rules';

export const PACTS_KEY = ['pacts'] as const;
export const inviteKey = (code: string) => ['invite', code] as const;

/** Statuses of a pact that is still running. A completed pact still counts as having a pact (AC-8.5), but a
 * running one is shown before it; an ended pact (the partner left) counts as none. */
const LIVE = new Set(['pending', 'active', 'paused']);

function stamp(iso: string | null | undefined): number {
  const n = iso == null ? Number.NaN : Date.parse(iso);
  return Number.isNaN(n) ? 0 : n;
}

/** The latest moment someone joined the pact (or it was created): a pact just joined or just made is newest. */
function lastJoined(p: Pact): number {
  return p.members.filter((m) => m.left_at === null).reduce((max, m) => Math.max(max, stamp(m.joined_at)), stamp(p.created_at));
}

function rank(p: Pact): number {
  if (LIVE.has(p.status)) return 2;
  return p.status === 'completed' ? 1 : 0;
}

/**
 * The pact the screens show, or null (W5 decision 9). The server lists pacts oldest first and does not hold a
 * user to one pact, so the order is chosen here: a running pact before a completed one, then the one someone
 * joined last (a pact just accepted or created beats an older one), then the newest by `created_at`.
 */
export function currentPact(pacts: readonly Pact[] | undefined): Pact | null {
  let best: Pact | null = null;
  for (const p of pacts ?? []) {
    if (rank(p) === 0) continue;
    if (
      best === null ||
      rank(p) > rank(best) ||
      (rank(p) === rank(best) &&
        (lastJoined(p) > lastJoined(best) || (lastJoined(p) === lastJoined(best) && stamp(p.created_at) > stamp(best.created_at))))
    ) {
      best = p;
    }
  }
  return best;
}

/** Who is in a pact, from my side. */
export type Sides = {
  /** False when the profile has not been read, so the app cannot tell which member I am. */
  known: boolean;
  mine?: PactMember;
  partner?: PactMember;
  /** No second member who has not left. Decided from the members alone, so it holds when I am unknown. */
  alone: boolean;
};

/** My membership and my partner's in a pact; either is undefined when it is not there or I am unknown. */
export function sides(pact: Pact, myId: string | undefined): Sides {
  const present = pact.members.filter((m) => m.left_at === null);
  if (myId === undefined) return { known: false, alone: present.length < 2 };
  const partner = present.find((m) => m.user_id !== myId);
  return { known: true, mine: pact.members.find((m) => m.user_id === myId), partner, alone: partner === undefined };
}

/** Put a pact the API just answered into the list, so the guards see it before the refetch lands. */
function upsert(client: QueryClient, pact: Pact): void {
  client.setQueryData<Pact[]>(PACTS_KEY, (old) => {
    const rest = (old ?? []).filter((p) => p.id !== pact.id);
    return [pact, ...rest];
  });
}

function settle(client: QueryClient, pact: Pact): Promise<void> {
  upsert(client, pact);
  return client.invalidateQueries({ queryKey: PACTS_KEY });
}

export function usePacts(enabled = true) {
  const authed = useSession((s) => s.authed);
  return useQuery({
    queryKey: PACTS_KEY,
    queryFn: () => authed((bearer) => listPacts(apiBaseUrl(), bearer)),
    enabled,
  });
}

/** The pacts query plus the current pact (null with no pact, while loading, or on an error with no cache). */
export function useCurrentPact(enabled = true) {
  const query = usePacts(enabled);
  return { ...query, pact: currentPact(query.data) };
}

export function useCreatePact() {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: () => authed((bearer) => createPact(apiBaseUrl(), bearer, { length_weeks: DEFAULT_LENGTH_WEEKS })),
    onSuccess: (pact) => settle(client, pact),
  });
}

/** A new invite code. `gcTime: 0` drops the answer from the mutation cache as soon as nobody observes it. */
export function useIssueInvite() {
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: (pactId: string) => authed((bearer) => issueInvite(apiBaseUrl(), bearer, pactId)),
    gcTime: 0,
  });
}

/** The public preview of a code. Its key holds the code, so the entry lives only while the screen is mounted. */
export function useInvitePreview(code: string) {
  const client = useQueryClient();
  useEffect(() => () => client.removeQueries({ queryKey: inviteKey(code), exact: true }), [client, code]);
  return useQuery({
    queryKey: inviteKey(code),
    queryFn: () => previewInvite(apiBaseUrl(), code),
    // An expired or used code, or too many previews, will not change by asking again.
    retry: (count, err) => !['expired', 'too-many'].includes(pactErrorKind(err)) && count < 2,
    enabled: code.length > 0,
    gcTime: 0,
  });
}

export function useAcceptInvite(code: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: () => authed((bearer) => acceptInvite(apiBaseUrl(), bearer, code)),
    onSuccess: (pact) => settle(client, pact),
  });
}

export function useSignPact(pactId: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: (weeklyTarget: number) => {
      // The signature records the receive-consent text the signer read, and its language (T8, W15a decision 4): the
      // language is read when Sign is pressed, before the bearer wait, so a later switch cannot change it (F-m8).
      const locale = consentLocale();
      return authed((bearer) =>
        signPact(apiBaseUrl(), bearer, pactId, {
          weekly_target: weeklyTarget,
          consent_version: CONSENT_TEXT_VERSION,
          consent_locale: locale,
        }),
      );
    },
    onSuccess: (pact) => settle(client, pact),
    // A refusal can mean the partner moved first (409 awaiting_partner, already_signed): read the pact again,
    // so the screen shows the state the server holds rather than guessing from the code it does not show.
    onError: () => client.invalidateQueries({ queryKey: PACTS_KEY }),
  });
}
