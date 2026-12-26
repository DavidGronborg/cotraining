// The account links while signed in, above every screen (W4 decision 10): Profile and Settings, and Pact once
// there is a pact (W6 decision 3). It lives in the layout so features/home stays untouched; Today's header can
// take it over later. The pact link reads the same pacts query as the layout's guard, so it adds no request.
import { Link } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { StyleSheet, View } from 'react-native';

import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { useCurrentPact } from '../pact/queries';

export default function AccountBar() {
  const { t } = useTranslation();
  const signedIn = useSession((s) => s.status === 'signed-in');
  const hasPact = useCurrentPact(signedIn).pact !== null;
  if (!signedIn) return null;
  return (
    <View style={styles.bar}>
      {hasPact ? (
        <Link href="/pact" style={styles.link} accessibilityRole="link">
          {t('account.pact')}
        </Link>
      ) : null}
      <Link href="/settings" style={styles.link} accessibilityRole="link">
        {t('account.settings')}
      </Link>
      <Link href="/profile" style={styles.link} accessibilityRole="link">
        {t('account.profile')}
      </Link>
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: theme.space.l,
    backgroundColor: theme.color.ground,
    paddingTop: theme.space.l,
    paddingHorizontal: theme.space.l,
  },
  link: { fontSize: theme.font.label, color: theme.color.ink, textDecorationLine: 'underline' },
});
