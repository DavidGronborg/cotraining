// Screen 22, Delete my account (W11, wp9-retract-and-retention-mobile; AC-9.2, UX-SPEC 9): inline, never a sheet or a
// Modal (the camera-live pill must stay visible: components/modal-guard.test.ts). "Delete my account" opens the
// confirmation in place; it states the consequence and scope, with the completion window by interpolation from
// rules.ts, "Keep my account" comes first, nothing is focused, and "Delete account" names the action (UX-SPEC 9).
// After the API's 202 the deletion hook (queries.ts) signs out once and the panel shows nothing further: from the
// request on, every route answers 401 (docs/DECISIONS.md W10 item 14 A1), so there is nothing an end screen could read,
// and the signed-out screen is the end state. The sign-out lives in the hook, not here, so leaving Settings while the
// request runs does not lose it (review RT10). A refusal keeps the confirmation open, so the member can press again.
// Keep is off while the request runs, so it cannot reset an in-flight request (review RT1).
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { accountErrorKind } from '../../lib/api/account';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useRequestErasure } from './queries';
import { ERASURE_COMPLETION_DAYS } from './rules';

function errorKey(err: unknown): string {
  switch (accountErrorKind(err)) {
    case 'network':
      return 'accountData.delete.offline';
    case 'unavailable':
      return 'accountData.delete.unavailable';
    default:
      return 'accountData.delete.error';
  }
}

export function DeleteAccountPanel(): ReactElement | null {
  const { t } = useTranslation();
  const erase = useRequestErasure();
  const [open, setOpen] = useState(false);

  if (erase.isSuccess) return null;
  if (!open) {
    return (
      <View style={styles.wrap}>
        <ActionButton
          label={t('accountData.delete.action')}
          onPress={() => setOpen(true)}
          secondary
          testID="account-delete-open"
        />
      </View>
    );
  }
  return (
    <View style={ui.block} testID="account-delete-panel">
      <Text style={ui.body}>{t('accountData.delete.confirm', { days: ERASURE_COMPLETION_DAYS })}</Text>
      <View style={styles.wrap}>
        <ActionButton
          label={t('accountData.delete.keep')}
          disabled={erase.isPending}
          onPress={() => {
            erase.reset();
            setOpen(false);
          }}
          secondary
          testID="account-delete-keep"
        />
        <ActionButton
          label={t('accountData.delete.confirmAction')}
          busy={erase.isPending}
          onPress={() => erase.mutate()}
          testID="account-delete-confirm"
        />
      </View>
      {erase.error !== null && <ErrorText>{t(errorKey(erase.error))}</ErrorText>}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
});
