// Screen 16, the private pair chat (`/chat`, AC-4.14; W13a, wp4b-mobile-chat), pulled forward before the WP4 gate as
// text and reactions only (cotraining-D11). The route exists only with a pact (`hasPact` in app/_layout.tsx, AC-8.5);
// Today's link opens it. Only the two members see it: the API answers a non-member, and a pair with a block between
// them, with one 404 (docs/DECISIONS.md W12a decision 4).
//
// Loading: on open, on pull to refresh and after a send or a reaction, never on a schedule or a socket
// (features/chat/queries.ts). The newest page shows first; "Earlier messages" loads the page before it.
//
// States (UX-SPEC 5 row 16): a skeleton while loading; an error, or offline, with Retry; an error over a loaded thread
// keeps it, with "Couldn't refresh the chat." and Retry; no messages yet says "Say something to {{name}}."; a 404, or a
// pact whose partner has left, says "This chat isn't available." and nothing of why (a block is silent, UX-SPEC 8),
// with no composer; a 409 `chat_closed`, or a completed pact, keeps the thread readable and puts "This chat has ended."
// in the composer's place (W12a decision 5). A send in flight is a bubble that says Sending; a refused one says Not
// sent, with Retry and Discard. Its text lives only in this screen's state: never in a query key, storage or a log,
// and the "Sent" announcement never speaks it. A message the API accepted is drawn from the API's answer until a read
// of the thread holds it, so a refresh that fails after a send never hides it. A 404 on a write ends the chat for this
// screen: the unsent bubbles go with it, since there is no chat left to send them to (DECISIONS W13a item 5).
// A failed "Earlier messages" load says so beside that key, which is its Retry; the loaded thread stays.
//
// Report and Block are the trust screens' inline panels (screen 23), for the partner: Report files a profile report,
// because a message is not yet a report target (W12a decision 12; follow-up wp9-report-chat-message), so no message
// carries a Report key. Block only while the pact can still end; its Done reads the pacts list again, which ends the
// pact and so this route. Inline states only, no sheet and no Modal: the camera-live pill stays visible. No motion.
import { type ReactElement, type ReactNode, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { RefreshControl, type RefreshControlProps, ScrollView, StyleSheet, Text, View } from 'react-native';

import { announce, useAnnounce } from '../../components/announce';
import { ScreenHeader } from '../../components/ScreenHeader';
import { type ChatItem, chatErrorKind, type ReactionCode } from '../../lib/api/chat';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { BlockPanel } from '../report/BlockPanel';
import { ReportPanel } from '../report/ReportPanel';
import { Bubble, PendingBubble } from './Bubble';
import { Composer } from './Composer';
import { useAddReaction, useChatThread, useSendMessage } from './queries';
import { threadView } from './view';

/** The statuses in which a member may write (W12a decision 3); a completed pact's thread is read-only. */
const WRITABLE: readonly string[] = ['pending', 'active', 'paused'];
/** The statuses a block can end (the pact machine's Leave), as on the pact profile. */
const BLOCKABLE: readonly string[] = ['pending', 'active', 'paused'];

/** A message of mine the API has not accepted: its text, for Retry, held in this screen's state only. */
type Pending = { id: string; text: string; failed: boolean };

function Shell({ children, refresh }: { children: ReactNode; refresh?: ReactElement<RefreshControlProps> }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('chat.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content} refreshControl={refresh} testID="chat-scroll">
        {children}
      </ScrollView>
    </View>
  );
}

export default function ChatScreen(): ReactElement {
  const { t } = useTranslation();
  const me = useSession((s) => s.me);
  const current = useCurrentPact();
  const pact = current.pact;
  const { partner, alone } = pact === null ? { partner: undefined, alone: true } : sides(pact, me?.id);
  const partnerName = partner?.display_name ?? t('today.partner');

  const thread = useChatThread(pact?.id, pact !== null && !alone);
  const send = useSendMessage(pact?.id ?? '');
  const react = useAddReaction(pact?.id ?? '');
  const [pending, setPending] = useState<Pending[]>([]);
  // The messages the API accepted, as it answered them: drawn until a read of the thread holds them.
  const [sent, setSent] = useState<ChatItem[]>([]);
  const [closed, setClosed] = useState(false);
  const [gone, setGone] = useState(false);
  const [reactFailed, setReactFailed] = useState(false);
  const nextId = useRef(0);
  // The error a Retry answered: the thread coming back from it is spoken once on iOS (as on Today).
  const [retried, setRetried] = useState<number | null>(null);
  useAnnounce(retried === thread.errorUpdatedAt && thread.data !== undefined && !thread.isError ? t('a11y.refreshed') : null);

  const retry = () => {
    setRetried(thread.errorUpdatedAt);
    void thread.refetch();
  };

  // A 404 on a write: the chat is gone for me (a block is one cause, and is never named). Nothing unsent is kept.
  const end = () => {
    setGone(true);
    setPending([]);
    setSent([]);
  };

  const post = async (id: string, text: string) => {
    try {
      const item = await send.mutateAsync(text);
      setSent((list) => [...list, item]);
      setPending((list) => list.filter((p) => p.id !== id));
      announce(t('chat.sent'));
    } catch (err) {
      const kind = chatErrorKind(err);
      if (kind === 'not-found') return end();
      if (kind === 'closed') setClosed(true);
      setPending((list) => list.map((p) => (p.id === id ? { ...p, failed: true } : p)));
    }
  };

  const onSend = (text: string) => {
    nextId.current += 1;
    const id = `local-${nextId.current}`;
    setPending((list) => [...list, { id, text, failed: false }]);
    void post(id, text);
  };

  const onRetry = (p: Pending) => {
    setPending((list) => list.map((x) => (x.id === p.id ? { ...x, failed: false } : x)));
    void post(p.id, p.text);
  };

  const onReact = (itemId: string, reaction: ReactionCode) => {
    setReactFailed(false);
    react.mutate(
      { itemId, reaction },
      {
        onError: (err) => {
          const kind = chatErrorKind(err);
          if (kind === 'closed') setClosed(true);
          else if (kind === 'not-found') end();
          else setReactFailed(true);
        },
      },
    );
  };

  if (current.isPending) {
    return (
      <Shell>
        <View testID="chat-loading">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }

  const notFound = thread.isError && chatErrorKind(thread.error) === 'not-found';
  const unavailable = pact === null || alone || gone || notFound;

  const safety =
    pact !== null && partner !== undefined ? (
      <View style={ui.block} testID="chat-safety">
        <Text style={ui.label} accessibilityRole="header">
          {t('chat.safetyHeading', { name: partnerName })}
        </Text>
        <ReportPanel targetKind="profile" targetId={partner.user_id} name={partnerName} />
        {!unavailable && BLOCKABLE.includes(pact.status) && <BlockPanel pactId={pact.id} name={partnerName} />}
      </View>
    ) : null;

  if (unavailable) {
    return (
      <Shell>
        <Text style={ui.body} testID="chat-unavailable">
          {t('chat.unavailable')}
        </Text>
        {safety}
      </Shell>
    );
  }

  if (thread.data === undefined) {
    if (thread.isError) {
      const offline = chatErrorKind(thread.error) === 'network';
      return (
        <Shell>
          <View style={ui.block} testID={offline ? 'chat-offline' : 'chat-error'}>
            <ErrorText>{t(offline ? 'chat.offline' : 'chat.loadError')}</ErrorText>
            <ActionButton label={t('retry')} onPress={retry} secondary testID="chat-retry" />
          </View>
          {safety}
        </Shell>
      );
    }
    return (
      <Shell>
        <View testID="chat-loading">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }

  // The accepted sends as the newest page: an item the pages already hold is kept where the pages put it.
  const messages = threadView([{ items: sent, older: null, newer: null }, ...thread.data.pages], me?.id);
  const earlierFailed = thread.isFetchNextPageError;
  const readOnly = closed || !WRITABLE.includes(pact.status);
  const refresh = (
    <RefreshControl
      refreshing={thread.isRefetching && !thread.isFetchingNextPage}
      onRefresh={() => void thread.refetch()}
    />
  );

  return (
    <Shell refresh={refresh}>
      {safety}
      {thread.isError && !earlierFailed && (
        <View style={ui.block} testID="chat-stale">
          <ErrorText>{t('chat.refreshError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={retry} secondary testID="chat-stale-retry" />
        </View>
      )}
      {thread.hasNextPage && (
        <ActionButton
          label={t('chat.earlier')}
          onPress={() => void thread.fetchNextPage()}
          busy={thread.isFetchingNextPage}
          secondary
          testID="chat-earlier"
        />
      )}
      {earlierFailed && (
        <View testID="chat-earlier-error">
          <ErrorText>{t('chat.earlierError')}</ErrorText>
        </View>
      )}
      <View style={styles.thread} testID="chat-thread">
        {messages.length === 0 && pending.length === 0 && (
          <Text style={ui.body} testID="chat-empty">
            {t('chat.empty', { name: partnerName })}
          </Text>
        )}
        {messages.map((m) => (
          <Bubble
            key={m.id}
            message={m}
            name={m.mine ? t('chat.you') : partnerName}
            reacting={react.isPending}
            onReact={(code) => onReact(m.id, code)}
          />
        ))}
        {pending.map((p) => (
          <PendingBubble
            key={p.id}
            id={p.id}
            text={p.text}
            name={t('chat.you')}
            failed={p.failed}
            onRetry={readOnly ? undefined : () => onRetry(p)}
            onDiscard={() => setPending((list) => list.filter((x) => x.id !== p.id))}
          />
        ))}
      </View>
      {reactFailed && <ErrorText>{t('chat.reactError')}</ErrorText>}
      {readOnly ? (
        <Text style={ui.body} accessibilityLiveRegion="polite" testID="chat-closed">
          {t('chat.closed')}
        </Text>
      ) : (
        <Composer name={partnerName} busy={send.isPending} onSend={onSend} />
      )}
    </Shell>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  thread: { gap: theme.space.m },
});
