// Screen 1 (UX-SPEC /welcome, AC-1.1): sign in with Apple or Google, each behind its configuration.
// A provider that is not set up in this build says so in plain words, never as a dead button.
// States (UX-SPEC.md:139): loading keeps the label with a spinner; a cancel returns here with no error;
// a failure names the provider; success moves on through the layout's guards (age screen or Today).
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import type { Provider } from '../../lib/api/auth';
import { devSignInEnabled, magicLinkEnabled } from '../../lib/auth/flags';
import { appleAvailability, type ProviderAvailability, type ProviderResult, signInWithApple } from '../../lib/auth/providers/apple';
import { googleAvailability, useGoogleSignIn } from '../../lib/auth/providers/google';
import { type Outcome, useSession } from '../../lib/auth/session';
import { ActionButton, ErrorText, Screen, styles, TextLink } from './ui';

type Failure = { provider: Provider; kind: Exclude<Outcome, { ok: true }>['kind'] };

function useProviderSignIn() {
  const signInWithProvider = useSession((s) => s.signInWithProvider);
  const clearNotice = useSession((s) => s.clearNotice);
  const [busy, setBusy] = useState<Provider | null>(null);
  const [failure, setFailure] = useState<Failure | null>(null);

  const run = async (provider: Provider, start: () => Promise<ProviderResult>) => {
    setBusy(provider);
    setFailure(null);
    clearNotice();
    try {
      const result = await start();
      if (result.kind === 'cancelled') return;
      const outcome = await signInWithProvider(result.credential);
      if (!outcome.ok) setFailure({ provider, kind: outcome.kind });
    } catch {
      setFailure({ provider, kind: 'unknown' });
    } finally {
      setBusy(null);
    }
  };
  return { busy, failure, run };
}

function FailureText({ failure }: { failure: Failure }) {
  const { t } = useTranslation();
  if (failure.kind === 'unavailable') return <ErrorText>{t('auth.error.unavailable')}</ErrorText>;
  if (failure.kind === 'network') return <ErrorText>{t('auth.error.network')}</ErrorText>;
  return <ErrorText>{t('auth.error.failed', { provider: t(`auth.provider.${failure.provider}`) })}</ErrorText>;
}

function GoogleButton({
  busy,
  locked,
  onPress,
}: {
  busy: boolean;
  /** Another provider's sign-in is running: one sign-in at a time. */
  locked: boolean;
  onPress: (start: () => Promise<ProviderResult>) => void;
}) {
  const { t } = useTranslation();
  const google = useGoogleSignIn();
  return (
    <ActionButton
      label={t('auth.google.button')}
      busy={busy}
      disabled={!google.ready || locked}
      secondary
      onPress={() => onPress(google.signIn)}
    />
  );
}

export default function WelcomeScreen() {
  const { t } = useTranslation();
  const notice = useSession((s) => s.notice);
  const [apple, setApple] = useState<ProviderAvailability | null>(null);
  const { busy, failure, run } = useProviderSignIn();
  const google = googleAvailability();

  useEffect(() => {
    let live = true;
    void appleAvailability().then((a) => {
      if (live) setApple(a);
    });
    return () => {
      live = false;
    };
  }, []);

  return (
    <Screen title={t('auth.welcome.title')}>
      <Text style={styles.body}>{t('auth.welcome.lead')}</Text>
      {notice !== null ? <ErrorText>{t(notice)}</ErrorText> : null}

      <View style={styles.block}>
        {apple === 'ready' ? (
          <ActionButton
            label={t('auth.apple.button')}
            busy={busy === 'apple'}
            disabled={busy !== null}
            onPress={() => void run('apple', signInWithApple)}
          />
        ) : apple === 'not-configured' ? (
          <Text style={styles.label}>{t('auth.apple.notConfigured')}</Text>
        ) : apple === 'unavailable' ? (
          <Text style={styles.label}>{t('auth.apple.unavailable')}</Text>
        ) : null}

        {google === 'ready' ? (
          <GoogleButton
            busy={busy === 'google'}
            locked={busy !== null}
            onPress={(start) => void run('google', start)}
          />
        ) : (
          <Text style={styles.label}>{t('auth.google.notConfigured')}</Text>
        )}
      </View>

      {failure !== null ? <FailureText failure={failure} /> : null}

      {/* W14d: the mailed link, only while extra.magicLink is on (David turns it on once the API sends mail). */}
      {magicLinkEnabled() ? <TextLink href="/welcome/email-link" label={t('auth.magicLink.entry')} /> : null}

      {devSignInEnabled() ? (
        <TextLink href="/welcome/dev" label={t('devSignIn.link')} />
      ) : null}
    </Screen>
  );
}
