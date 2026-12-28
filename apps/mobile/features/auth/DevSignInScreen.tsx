// The D8 test sign-in (POST /v1/auth/dev): a synthetic @example.test address and the passphrase David
// set on the API. Reachable only while extra.devSignIn is on (the layout's guard and the welcome link
// read the same flag); it must be off before any external release (W18). The API's own guard (404
// unless every server condition holds) is the second lock. The two allow-listed testers sign in with one
// tap each; any other synthetic address can still be typed. The passphrase is never logged; it is kept in
// the Keychain (lib/auth/dev-passphrase) only after a sign-in that succeeded with "remember" on, and it is
// forgotten, and the field cleared, when the server refuses it.
import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text } from 'react-native';

import { forgetDevPassphrase, loadDevPassphrase, rememberDevPassphrase } from '../../lib/auth/dev-passphrase';
import { type Outcome, useSession } from '../../lib/auth/session';
import { ActionButton, Checkbox, ErrorText, Field, Screen, styles } from './ui';

const SYNTHETIC_DOMAIN = '@example.test';

/** The API's allow-list (devSigninEmails in infra/main.dev.bicepparam), one button each. */
export const TESTERS = {
  a: 'tester-synthetic-a@example.test',
  b: 'tester-synthetic-b@example.test',
} as const;

type FailureKey =
  | 'devSignIn.emailDomain'
  | 'devSignIn.error.off'
  | 'devSignIn.error.refused'
  | 'devSignIn.error.invalid'
  | 'devSignIn.error.age'
  | 'auth.error.unavailable'
  | 'auth.error.network';

function failureKey(kind: Exclude<Outcome, { ok: true }>['kind']): FailureKey {
  switch (kind) {
    case 'not-found':
      return 'devSignIn.error.off';
    case 'unauthorized':
      return 'devSignIn.error.refused';
    case 'age-required':
      return 'devSignIn.error.age';
    case 'unavailable':
      return 'auth.error.unavailable';
    case 'network':
      return 'auth.error.network';
    default:
      return 'devSignIn.error.invalid';
  }
}

export default function DevSignInScreen() {
  const { t } = useTranslation();
  const signInDev = useSession((s) => s.signInDev);
  const [email, setEmail] = useState('');
  const [passphrase, setPassphrase] = useState('');
  const [remember, setRemember] = useState(true);
  const [ageConfirmed, setAgeConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<FailureKey | null>(null);

  useEffect(() => {
    let live = true;
    void loadDevPassphrase().then((phrase) => {
      if (live && phrase !== null) setPassphrase((typed) => (typed.length === 0 ? phrase : typed));
    });
    return () => {
      live = false;
    };
  }, []);

  const signIn = async (raw: string) => {
    const address = raw.trim().toLowerCase();
    if (!address.endsWith(SYNTHETIC_DOMAIN) || address.length <= SYNTHETIC_DOMAIN.length) {
      setFailure('devSignIn.emailDomain');
      return;
    }
    setBusy(true);
    setFailure(null);
    const phrase = passphrase;
    const outcome = await signInDev(address, phrase, ageConfirmed);
    setBusy(false);
    if (outcome.ok) {
      await (remember ? rememberDevPassphrase(phrase) : forgetDevPassphrase()).catch(() => undefined);
      return;
    }
    if (outcome.kind === 'unauthorized' || outcome.kind === 'invalid') {
      setPassphrase('');
      await forgetDevPassphrase().catch(() => undefined);
    }
    setFailure(failureKey(outcome.kind));
  };

  const noPhrase = passphrase.length === 0;

  return (
    <Screen title={t('devSignIn.title')}>
      <Text style={styles.label}>{t('devSignIn.lead')}</Text>
      <Field
        label={t('devSignIn.passphrase')}
        value={passphrase}
        onChangeText={setPassphrase}
        secureTextEntry
        autoCapitalize="none"
        autoCorrect={false}
        autoComplete="off"
        textContentType="none"
      />
      <Checkbox label={t('devSignIn.remember')} checked={remember} onChange={setRemember} />
      <Checkbox label={t('devSignIn.age')} checked={ageConfirmed} onChange={setAgeConfirmed} />
      {failure !== null ? <ErrorText>{t(failure)}</ErrorText> : null}
      <ActionButton
        label={t('devSignIn.asTesterA')}
        busy={busy}
        disabled={noPhrase}
        onPress={() => void signIn(TESTERS.a)}
      />
      <ActionButton
        label={t('devSignIn.asTesterB')}
        busy={busy}
        disabled={noPhrase}
        onPress={() => void signIn(TESTERS.b)}
      />
      <Field
        label={t('devSignIn.email')}
        value={email}
        onChangeText={setEmail}
        keyboardType="email-address"
        autoCapitalize="none"
        autoCorrect={false}
        autoComplete="off"
        textContentType="none"
      />
      <ActionButton
        label={t('devSignIn.submit')}
        secondary
        busy={busy}
        disabled={email.trim().length === 0 || noPhrase}
        onPress={() => void signIn(email)}
      />
      <ActionButton
        label={t('devSignIn.back')}
        secondary
        disabled={busy}
        onPress={() => (router.canGoBack() ? router.back() : router.replace('/welcome'))}
      />
    </Screen>
  );
}
