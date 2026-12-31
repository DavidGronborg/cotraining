// Screen 14, End and send (UX-SPEC 5 row 14), on the landed End (`POST /v1/sessions/{id}/end`): "Sending your session"
// while it is on its way; "Couldn't send. Retry. The session stays ended." with Retry when it fails; then "Sent" with
// the minutes and a way to Today, where the landed submit and verify already live (the partner decides). The live
// store ends once the End is sent, so the pill goes with the session. No snap or missed count is shown: nothing is
// captured in this slice, and the server never exposes the draw (W15a decision 10).
import { useRouter } from 'expo-router';
import { type ReactElement, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { useLiveStore } from '../../lib/live/live-store';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';

export type EndState = 'sending' | 'error' | 'sent';

export function EndSend({
  state,
  minutes,
  onRetry,
}: {
  state: EndState;
  /** The session's minutes once it is sent; null until the server says. */
  minutes: number | null;
  onRetry: () => void;
}): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const sent = state === 'sent';
  // iOS has no live region: "Sending" and "Sent" are spoken when they appear (the error by ErrorText).
  useAnnounce(state === 'sending' ? t('session.end.sending') : sent ? t('session.end.sent') : null);

  useEffect(() => {
    if (sent) useLiveStore.getState().endLive();
  }, [sent]);

  return (
    <View style={ui.block} testID={`session-end-${state}`}>
      {state === 'sending' && (
        <Text style={ui.body} accessibilityLiveRegion="polite">
          {t('session.end.sending')}
        </Text>
      )}
      {state === 'error' && (
        <>
          <ErrorText>{t('session.end.error')}</ErrorText>
          <ActionButton label={t('retry')} onPress={onRetry} testID="session-end-retry" />
        </>
      )}
      {sent && (
        <>
          <Text style={ui.body} accessibilityLiveRegion="polite">
            {t('session.end.sent')}
          </Text>
          {minutes !== null && <Text style={ui.label}>{t('session.end.minutes', { minutes })}</Text>}
          <ActionButton label={t('session.backToday')} onPress={() => router.replace('/')} secondary testID="session-end-today" />
        </>
      )}
    </View>
  );
}
