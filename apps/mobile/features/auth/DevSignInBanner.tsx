// A one-line strip on every screen while the D8 test sign-in is on, so a build that carries it is never
// mistaken for a release build (W4 decision 8; it must be off before any external release, W18).
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { devSignInEnabled } from '../../lib/auth/flags';
import { theme } from '../../lib/theme';

export default function DevSignInBanner() {
  const { t } = useTranslation();
  if (!devSignInEnabled()) return null;
  return (
    <View style={styles.banner} accessibilityRole="text">
      <Text style={styles.text}>{t('devSignIn.banner')}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: theme.color.ink,
    paddingVertical: theme.space.s,
    paddingHorizontal: theme.space.m,
  },
  text: { fontSize: theme.font.label, color: theme.color.onSolid, textAlign: 'center' },
});
