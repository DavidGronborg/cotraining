// The chat's composer (screen 16; DESIGN-SYSTEM `Composer`): the labelled text field, the characters left, and Send, the
// screen's one primary key (UX-SPEC 4). Send is offered only for a text `sendableText` accepts (not empty after
// trimming, within CHAT_MESSAGE_MAX_CHARS) and never while a send is in flight. It hands the trimmed text to the screen,
// which shows it as a bubble in flight (and, if the API refuses it, Not sent with Retry), so the field is cleared then:
// the text lives in one place, never in the field and a failed bubble at once. The number in the copy comes from
// features/chat/rules.ts by interpolation (UX-SPEC 11). Tokens only.
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import { ActionButton, Field, styles as ui } from '../auth/ui';
import { CHAT_MESSAGE_MAX_CHARS, sendableText } from './rules';

export function Composer({
  name,
  busy,
  onSend,
}: {
  /** The partner, as the screen shows them: the field says whom the message is for. */
  name: string;
  busy: boolean;
  /** Take the trimmed text into the thread and post it. */
  onSend: (text: string) => void;
}): ReactElement {
  const { t } = useTranslation();
  const [value, setValue] = useState('');
  const text = sendableText(value);
  const left = CHAT_MESSAGE_MAX_CHARS - value.trim().length;

  const send = () => {
    if (text === null || busy) return;
    onSend(text);
    setValue('');
  };

  return (
    <View style={ui.block} testID="chat-composer">
      <Field
        label={t('chat.composeLabel', { name })}
        placeholder={t('chat.composePlaceholder')}
        value={value}
        onChangeText={setValue}
        multiline
        testID="chat-input"
      />
      {left < 0 ? (
        <Text style={[ui.label, ui.error]} accessibilityLiveRegion="polite" testID="chat-too-long">
          {t('chat.tooLong', { max: CHAT_MESSAGE_MAX_CHARS })}
        </Text>
      ) : (
        <Text style={ui.label} testID="chat-chars-left">
          {t('chat.charsLeft', { count: left })}
        </Text>
      )}
      <ActionButton label={t('chat.send')} onPress={send} busy={busy} disabled={text === null} testID="chat-send" />
    </View>
  );
}
