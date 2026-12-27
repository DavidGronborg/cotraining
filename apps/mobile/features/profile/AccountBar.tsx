// The account links while signed in, above every screen (W4 decision 10): Profile and Settings, and Pact once
// there is a pact (W6 decision 3). It lives in the layout so features/home stays untouched; Today's header can
// take it over later. The pact link reads the same pacts query as the layout's guard, so it adds no request.
// Each link is the shared `TextLink`: a line of underlined text named by its words, in a 44 pt box of its own
// (`minHeight`, never `hitSlop`, which the platform clips to the bar; slice wp8-a11y-pass-1); the row wraps at large
// text sizes. The bar's top padding is `space.s` so the words sit about where they did before the box grew.
import { useTranslation } from 'react-i18next';
import { StyleSheet, View } from 'react-native';

import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { TextLink } from '../auth/ui';
import { useCurrentPact } from '../pact/queries';

export default function AccountBar() {
  const { t } = useTranslation();
  const signedIn = useSession((s) => s.status === 'signed-in');
  const hasPact = useCurrentPact(signedIn).pact !== null;
  if (!signedIn) return null;
  return (
    <View style={styles.bar}>
      {hasPact ? <TextLink href="/pact" label={t('account.pact')} /> : null}
      <TextLink href="/settings" label={t('account.settings')} />
      <TextLink href="/profile" label={t('account.profile')} />
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'flex-end',
    gap: theme.space.l,
    backgroundColor: theme.color.ground,
    paddingTop: theme.space.s,
    paddingHorizontal: theme.space.l,
  },
});
