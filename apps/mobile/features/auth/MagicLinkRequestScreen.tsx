// "Email me a sign-in link" (W14d; a recorded UX-SPEC deviation, docs/DECISIONS.md W14d). Reachable only while
// extra.magicLink is on (the layout's guard and the welcome link read the same flag). The API answers 202
// whatever the address (no enumeration), so after a send the screen always says "check your mail"; only a 503
// or a network failure shows an error. The address is sent once and kept nowhere.
import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text } from 'react-native';

import { useSession } from '../../lib/auth/session';
import { ActionButton, ErrorText, Field, Screen, styles } from './ui';

/** Enough to catch a typo; the API decides the rest. */
const ADDRESS = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

type FailureKey = 'auth.magicLink.invalidEmail' | 'auth.error.unavailable' | 'auth.error.network' | 'auth.error.failed';

export default function MagicLinkRequestScreen() {
  const { t } = useTranslation();
  const requestMagicLink = useSession((s) => s.requestMagicLink);
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [failure, setFailure] = useState<FailureKey | null>(null);

  const send = async () => {
    const address = email.trim();
    if (!ADDRESS.test(address)) {
      setFailure('auth.magicLink.invalidEmail');
      return;
    }
    setBusy(true);
    setFailure(null);
    const outcome = await requestMagicLink(address);
    setBusy(false);
    if (outcome.ok) {
      setSent(true);
      return;
    }
    setFailure(
      outcome.kind === 'unavailable'
        ? 'auth.error.unavailable'
        : outcome.kind === 'network'
          ? 'auth.error.network'
          : 'auth.error.failed',
    );
  };

  return (
    <Screen title={t('auth.magicLink.requestTitle')}>
      {sent ? (
        <Text style={styles.body}>{t('auth.magicLink.sent')}</Text>
      ) : (
        <>
          <Text style={styles.body}>{t('auth.magicLink.lead')}</Text>
          <Field
            label={t('auth.magicLink.email')}
            value={email}
            onChangeText={setEmail}
            keyboardType="email-address"
            autoCapitalize="none"
            autoCorrect={false}
            autoComplete="email"
            textContentType="emailAddress"
          />
          {failure !== null ? (
            <ErrorText>{t(failure, { provider: t('auth.provider.email') })}</ErrorText>
          ) : null}
          <ActionButton
            label={t('auth.magicLink.send')}
            busy={busy}
            disabled={email.trim().length === 0}
            onPress={() => void send()}
          />
        </>
      )}
      <ActionButton
        label={t('auth.magicLink.back')}
        secondary
        disabled={busy}
        onPress={() => (router.canGoBack() ? router.back() : router.replace('/welcome'))}
      />
    </Screen>
  );
}
