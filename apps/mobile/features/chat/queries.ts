// The pair chat screen 16 reads and writes, through TanStack Query (W13a, wp4b-mobile-chat). Every call goes through the
// session's `authed` (one refresh on a 401, sign-out on a second); no hook reads the token store.
//
// The thread is loaded when the screen opens (`refetchOnMount: 'always'`), when the member pulls to refresh, and after
// a send or a reaction (invalidation): never on a schedule, a focus, reconnect or app-state event, or a socket (focus
// and reconnect refetches are switched off by name, since TanStack's default is on), because there are
// no live updates before the WP4 gate (D6, cotraining-D11). One infinite query on the pact id: the first page is the
// newest, and each next page is the `older` one (`before`); the polling form of the list is not used.
//
// The keys hold a pact id only, never message text. A send's text is the mutation's variable while the screen observes
// it, and `gcTime: 0` drops it from the mutation cache once nobody does; the sign-out clear forgets the thread.
import { type InfiniteData, useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query';

import { addReaction, type ChatPage, chatErrorKind, getTimeline, type ReactionCode, sendMessage } from '../../lib/api/chat';
import { apiBaseUrl } from '../../lib/api/config';
import { useSession } from '../../lib/auth/session';
import { CHAT_PAGE_LIMIT } from './rules';

export const chatKey = (pactId: string) => ['chat', pactId] as const;

/** A refusal asking again will not change: the chat is not there for me, the cursor or text is bad, the body is odd. */
const FINAL = new Set(['not-found', 'invalid', 'shape']);

/** The thread, newest page first; `fetchNextPage` loads the page before the oldest loaded one. */
export function useChatThread(pactId: string | undefined, enabled = true) {
  const authed = useSession((s) => s.authed);
  return useInfiniteQuery<ChatPage, Error, InfiniteData<ChatPage, string | undefined>, ReturnType<typeof chatKey>, string | undefined>({
    queryKey: chatKey(pactId ?? ''),
    initialPageParam: undefined,
    queryFn: ({ pageParam }) =>
      authed((bearer) => getTimeline(apiBaseUrl(), bearer, pactId ?? '', { before: pageParam, limit: CHAT_PAGE_LIMIT })),
    getNextPageParam: (page) => page.older ?? undefined,
    enabled: enabled && pactId !== undefined,
    refetchOnMount: 'always',
    // Off by name, not by default: TanStack's default is on, and the app wires no focus or network source today.
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
    retry: (count, err) => !FINAL.has(chatErrorKind(err)) && count < 2,
  });
}

/** Send a text message (already `sendableText`); a success reads the thread again. */
export function useSendMessage(pactId: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: (text: string) => authed((bearer) => sendMessage(apiBaseUrl(), bearer, pactId, text)),
    onSuccess: () => client.invalidateQueries({ queryKey: chatKey(pactId) }),
    gcTime: 0,
  });
}

/** React to a message with a closed code; a success (new, or the same again) reads the thread again. */
export function useAddReaction(pactId: string) {
  const client = useQueryClient();
  const authed = useSession((s) => s.authed);
  return useMutation({
    mutationFn: ({ itemId, reaction }: { itemId: string; reaction: ReactionCode }) =>
      authed((bearer) => addReaction(apiBaseUrl(), bearer, itemId, reaction)),
    onSuccess: () => client.invalidateQueries({ queryKey: chatKey(pactId) }),
  });
}
