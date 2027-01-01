// "See {{name}} train": Today's entry to screen 15, the partner live view (`/partner`; W16b, wp4-mobile-live-client;
// docs/DECISIONS.md W16b decision 4). Shown only with a partner in an active pact, the only pact in which a session
// can be live. A link with a 44 pt target (UX-SPEC 12), never a button, so Today keeps its one primary key (AC-8.3),
// as ChatLink does. No live mark of its own: Today reads no socket.
import { useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, Text } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import type { Me } from '../../lib/api/me';
import type { Pact } from '../../lib/api/pact';
import { theme } from '../../lib/theme';
import { styles as ui } from '../auth/ui';
import { sides } from '../pact/queries';

export function LiveLink({ pact, me }: { pact: Pact; me: Me | null }): ReactElement | null {
  const { t } = useTranslation();
  const router = useRouter();
  const { partner, alone } = sides(pact, me?.id);
  if (alone || partner === undefined || pact.status !== 'active') return null;
  const label = t('live.link', { name: partner.display_name ?? t('today.partner') });
  return (
    <Pressable accessibilityRole="link" accessibilityLabel={label} onPress={() => router.push('/partner')} style={styles.link} testID="today-live-link">
      <Text style={[ui.body, styles.text]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  link: { minHeight: MIN_TARGET, alignSelf: 'flex-start', justifyContent: 'center' },
  text: { color: theme.color.ink, textDecorationLine: 'underline' },
});
