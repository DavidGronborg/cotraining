// "Chat with {{name}}": Today's entry to screen 16 (W13a, wp4b-mobile-chat). Shown only for a pact with a partner who
// has not left (pending, active, paused, and a completed pact whose history stays readable: W12a decision 5), never
// while I am alone in the pact. A link with a 44 pt target (UX-SPEC 12), never a button, so Today keeps its one primary
// key (AC-8.3), as the streak chip and the recap link do. No unread mark: there is no unread read before the WP4 gate.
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

/** The statuses whose chat a member can open: written while running, read once completed. */
const OPEN: readonly string[] = ['pending', 'active', 'paused', 'completed'];

export function ChatLink({ pact, me }: { pact: Pact; me: Me | null }): ReactElement | null {
  const { t } = useTranslation();
  const router = useRouter();
  const { partner, alone } = sides(pact, me?.id);
  if (alone || partner === undefined || !OPEN.includes(pact.status)) return null;
  const label = t('chat.link', { name: partner.display_name ?? t('today.partner') });
  return (
    <Pressable accessibilityRole="link" accessibilityLabel={label} onPress={() => router.push('/chat')} style={styles.link} testID="today-chat-link">
      <Text style={[ui.body, styles.text]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  link: { minHeight: MIN_TARGET, alignSelf: 'flex-start', justifyContent: 'center' },
  text: { color: theme.color.ink, textDecorationLine: 'underline' },
});
