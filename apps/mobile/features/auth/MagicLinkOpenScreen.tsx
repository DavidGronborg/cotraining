// The route a mailed magic link opens (W14d): app/+native-intent.ts holds the link's token in memory and sends
// the app here. Once the session has settled signed out, the token is taken once and verified; the layout's
// guards then move the user on (to screen 2 for a new address, or home). While the session still reads the
// Keychain at a cold start nothing is taken: verifying then would race bootstrap and could overwrite or mix a
// stored session (review F-M1). A session that settles signed in drops the held link unverified (here, and in
// the layout, which removes this route then). No token, or one the API refuses, shows a plain "ask for a new
// link" with a way back. The token never appears in the route, the screen or a log.
import { router } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text } from 'react-native';

import { usePendingMagicLink } from '../../lib/auth/pending-magic-link';
import { useSession } from '../../lib/auth/session';
import { ActionButton, ErrorText, Screen, styles } from './ui';

type State = 'opening' | 'invalid' | 'unavailable' | 'network';

export default function MagicLinkOpenScreen() {
  const { t } = useTranslation();
  const signInWithMagicLink = useSession((s) => s.signInWithMagicLink);
  const status = useSession((s) => s.status);
  // Read, not taken, while rendering: the effect below takes it, once.
  const [state, setState] = useState<State>(() =>
    usePendingMagicLink.getState().token === null ? 'invalid' : 'opening',
  );
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    // Wait for bootstrap: a link that opened the app at a cold start stays held until the session settles.
    if (status === 'loading') return;
    started.current = true;
    if (status !== 'signed-out') {
      // Already signed in (or on screen 2 with another credential): never swap the session for the link's.
      usePendingMagicLink.getState().clear();
      return;
    }
    const token = usePendingMagicLink.getState().take();
    if (token === null) return;
    // Taken once (the ref), so a second effect run never verifies twice; a single-use link cannot be retried.
    void signInWithMagicLink(token).then((outcome) => {
      if (outcome.ok) return;
      setState(outcome.kind === 'unavailable' ? 'unavailable' : outcome.kind === 'network' ? 'network' : 'invalid');
    });
  }, [signInWithMagicLink, status]);

  return (
    <Screen title={t('auth.magicLink.openTitle')}>
      {state === 'opening' ? (
        <Text style={styles.body}>{t('auth.magicLink.opening')}</Text>
      ) : (
        <>
          <ErrorText>
            {state === 'unavailable'
              ? t('auth.error.unavailable')
              : state === 'network'
                ? t('auth.error.network')
                : t('auth.magicLink.invalid')}
          </ErrorText>
          <ActionButton label={t('auth.magicLink.back')} secondary onPress={() => router.replace('/welcome')} />
        </>
      )}
    </Screen>
  );
}
