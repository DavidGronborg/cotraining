// Screen 2 (UX-SPEC /welcome/age, AC-1.5): a new identity confirms it is 16 or older. Reached when the
// API answers 422 age_confirmation_required; Continue repeats the held sign-in with the confirmation.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text } from 'react-native';

import { type Outcome, useSession } from '../../lib/auth/session';
import { ActionButton, Checkbox, ErrorText, Screen, styles } from './ui';

export default function AgeScreen() {
  const { t } = useTranslation();
  const confirmAge = useSession((s) => s.confirmAge);
  const cancelAge = useSession((s) => s.cancelAge);
  const provider = useSession((s) => s.pending?.provider);
  const [checked, setChecked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Exclude<Outcome, { ok: true }>['kind'] | null>(null);

  const onContinue = async () => {
    setBusy(true);
    setFailure(null);
    const outcome = await confirmAge();
    setBusy(false);
    if (!outcome.ok) setFailure(outcome.kind);
  };

  return (
    <Screen title={t('auth.age.title')}>
      <Text style={styles.body}>{t('auth.age.body')}</Text>
      <Checkbox label={t('auth.age.confirm')} checked={checked} onChange={setChecked} />
      {failure === 'unavailable' ? (
        <ErrorText>{t('auth.error.unavailable')}</ErrorText>
      ) : failure === 'network' ? (
        <ErrorText>{t('auth.error.network')}</ErrorText>
      ) : failure !== null && failure !== 'unauthorized' ? (
        <ErrorText>{t('auth.error.failed', { provider: t(`auth.provider.${provider ?? 'apple'}`) })}</ErrorText>
      ) : null}
      <ActionButton
        label={t('auth.age.continue')}
        busy={busy}
        disabled={!checked}
        onPress={() => void onContinue()}
      />
      <ActionButton label={t('auth.age.back')} secondary disabled={busy} onPress={cancelAge} />
    </Screen>
  );
}
