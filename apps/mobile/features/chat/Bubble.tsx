// One message of the chat (screen 16; DESIGN-SYSTEM `Bubble`: sending, failed, sent per bubble). The body is plain text:
// no markdown, no link detection, never cut short (chat text is user input, THREAT-MODEL T19); a message whose author's
// account was deleted reads "Message removed". Mine sit on `you-soft`, my partner's on `partner-soft`, both in `ink`
// (pairs in lib/tokens/tokens.contrast.test.ts). Under a sent message, the four closed reactions are words in labelled
// 44 pt keys (no emoji, no icon, no drawn mark yet: docs/DECISIONS.md W13a decision 4), each with its count; a code I
// gave is checked and disabled, because the API has no way to take one back. A message of mine still in flight says
// Sending; one the API refused says Not sent, with Retry and Discard. No motion at all.
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { REACTION_CODES, type ReactionCode } from '../../lib/api/chat';
import { hairline, radius, space, themes } from '../../lib/tokens';
import { theme } from '../../lib/theme';
import { ActionButton, styles as ui } from '../auth/ui';
import type { ThreadMessage } from './view';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

function Body({ name, body, testID }: { name: string; body: string | null; testID: string }): ReactElement {
  const { t } = useTranslation();
  const words = body ?? t('chat.removed');
  return (
    <Text style={[ui.body, body === null && styles.removed]} accessibilityLabel={t('chat.bubble', { name, body: words })} testID={testID}>
      {words}
    </Text>
  );
}

function ReactionKey({
  code,
  count,
  checked,
  busy,
  name,
  onPress,
  testID,
}: {
  code: ReactionCode;
  count: number;
  checked: boolean;
  busy: boolean;
  name: string;
  onPress: () => void;
  testID: string;
}): ReactElement {
  const { t } = useTranslation();
  const word = t(`chat.reaction.${code}`);
  const off = checked || busy;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={t('chat.reactionKey', { reaction: word, name, count })}
      accessibilityState={{ checked, disabled: off }}
      disabled={off}
      onPress={onPress}
      style={[styles.key, checked && styles.keyChecked]}
      testID={testID}
    >
      <Text style={[styles.keyText, checked && styles.keyTextChecked]}>{word}</Text>
      {count > 0 ? <Text style={[styles.keyText, checked && styles.keyTextChecked]}>{String(count)}</Text> : null}
    </Pressable>
  );
}

/** A sent message with its reaction keys. `name` is its author as the screen shows them. */
export function Bubble({
  message,
  name,
  reacting,
  onReact,
}: {
  message: ThreadMessage;
  name: string;
  /** A reaction is in flight: the keys wait for it. */
  reacting: boolean;
  onReact: (code: ReactionCode) => void;
}): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={[styles.bubble, message.mine ? styles.mine : styles.partner]} testID={`chat-message-${message.id}`}>
      <Body name={name} body={message.body} testID={`chat-body-${message.id}`} />
      {message.body !== null && (
        <View style={styles.keys} accessibilityLabel={t('chat.reactionsOf', { name })} testID={`chat-reactions-${message.id}`}>
          {REACTION_CODES.map((code) => (
            <ReactionKey
              key={code}
              code={code}
              count={message.reactions[code]}
              checked={message.myReactions.has(code)}
              busy={reacting}
              name={name}
              onPress={() => onReact(code)}
              testID={`chat-react-${message.id}-${code}`}
            />
          ))}
        </View>
      )}
    </View>
  );
}

/** A message of mine the API has not accepted yet: in flight, or refused with Retry and Discard. */
export function PendingBubble({
  id,
  text,
  name,
  failed,
  onRetry,
  onDiscard,
}: {
  id: string;
  text: string;
  name: string;
  failed: boolean;
  /** Absent once the chat has ended: posting again would be refused again, so only Discard is offered. */
  onRetry?: () => void;
  onDiscard: () => void;
}): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={[styles.bubble, styles.mine]} testID={failed ? `chat-failed-${id}` : `chat-sending-${id}`}>
      <Body name={name} body={text} testID={`chat-pending-body-${id}`} />
      {failed ? (
        <View style={ui.block}>
          <Text style={[ui.label, styles.onSoft]} accessibilityLiveRegion="polite">
            {t('chat.notSent')}
          </Text>
          <View style={ui.row}>
            {onRetry !== undefined && <ActionButton label={t('retry')} onPress={onRetry} secondary testID={`chat-retry-${id}`} />}
            <ActionButton label={t('chat.discard')} onPress={onDiscard} secondary testID={`chat-discard-${id}`} />
          </View>
        </View>
      ) : (
        <Text style={[ui.label, styles.onSoft]}>{t('chat.sending')}</Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  bubble: { padding: space[4], borderRadius: radius.chip, gap: space[2] },
  mine: { backgroundColor: c['you-soft'], alignSelf: 'flex-end' },
  partner: { backgroundColor: c['partner-soft'], alignSelf: 'flex-start' },
  removed: { fontStyle: 'italic' },
  // Status words on a bubble stay in `ink`: the soft-ink pair on the bubble grounds is not in the contrast test.
  onSoft: { color: c.ink },
  keys: { flexDirection: 'row', flexWrap: 'wrap', gap: space[2] },
  key: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: space[1],
    minHeight: MIN_TARGET,
    minWidth: MIN_TARGET,
    paddingHorizontal: space[3],
    borderRadius: radius.chip,
    borderWidth: hairline,
    borderColor: c.ink,
    backgroundColor: c['surface-page'],
  },
  keyChecked: { backgroundColor: c.ink },
  keyText: { fontSize: theme.font.label, color: c.ink },
  keyTextChecked: { color: c['text-on-solid'] },
});
