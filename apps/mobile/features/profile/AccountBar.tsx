// A link to the profile while signed in, above every screen (W4 decision 10). It lives in the layout so
// features/home stays untouched; Today's header can take it over later.
import { Link } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { StyleSheet, View } from 'react-native';

import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';

export default function AccountBar() {
  const { t } = useTranslation();
  const signedIn = useSession((s) => s.status === 'signed-in');
  if (!signedIn) return null;
  return (
    <View style={styles.bar}>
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
    backgroundColor: theme.color.ground,
    paddingTop: theme.space.l,
    paddingHorizontal: theme.space.l,
  },
  link: { fontSize: theme.font.label, color: theme.color.ink, textDecorationLine: 'underline' },
});
