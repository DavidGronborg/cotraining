// "Last week's recap": a link to screen 20 for a closed week, on Today (the week block) and at the top of Plan week.
// It renders only when the week is known and closed (`isClosedWeek`), so an open week never links to its recap. A
// link with a 44 pt target (UX-SPEC 12), never a button, so Today keeps its one primary key (AC-8.3).
import { useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, Text } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import type { Week } from '../../lib/api/planning';
import { theme } from '../../lib/theme';
import { styles as ui } from '../auth/ui';
import { isClosedWeek } from './view';

export function RecapLink({ week }: { week?: Week }): ReactElement | null {
  const { t } = useTranslation();
  const router = useRouter();
  if (week === undefined || !isClosedWeek(week.status)) return null;
  return (
    <Pressable
      accessibilityRole="link"
      accessibilityLabel={t('recap.link')}
      onPress={() => router.push(`/recap/${encodeURIComponent(week.week_start)}`)}
      style={styles.link}
      testID="recap-link"
    >
      <Text style={[ui.body, styles.text]}>{t('recap.link')}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  link: { minHeight: MIN_TARGET, alignSelf: 'flex-start', justifyContent: 'center' },
  text: { color: theme.color.ink, textDecorationLine: 'underline' },
});
