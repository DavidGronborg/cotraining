// Today's streak chip (UX-SPEC 10): the server's `streak_state` through the landed `StreakChip`, as a link to screen 18
// (`/streak`) with a 44 pt target (UX-SPEC 12). Before the first streak week the chip reads building with no weeks; the
// empty line belongs to screen 18. While the stats load a still chip-sized block stands in; an error says so with a
// secondary Retry and leaves the rest of Today as it is. A link, never a button, so Today keeps its one primary key
// (AC-8.3).
import { useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, View } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { type StreakProps, StreakChip } from '../../components/PactBand';
import type { Pact } from '../../lib/api/pact';
import { statsErrorKind } from '../../lib/api/stats';
import { radius, space, themes } from '../../lib/tokens';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useStreakView } from './useStreakView';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

const NONE_YET: StreakProps = { state: 'building', weeks: 0 };

export function TodayStreak({ pact }: { pact: Pact }): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const { stats, view } = useStreakView(pact);

  if (view === undefined) {
    if (stats.isError) {
      const offline = statsErrorKind(stats.error) === 'network';
      return (
        <View style={ui.block} testID="today-streak-error">
          <ErrorText>{t(offline ? 'streak.offline' : 'streak.loadError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void stats.refetch()} secondary />
        </View>
      );
    }
    return (
      <View
        testID="today-streak-loading"
        accessible
        accessibilityRole="progressbar"
        accessibilityLabel={t('loading')}
        style={styles.skeleton}
      />
    );
  }

  const props = view.kind === 'band' ? view.props : NONE_YET;
  const label = t('streak.open', { state: t(`pact.state.${props.state}`), weeks: t('pact.weeks', { count: props.weeks }) });
  return (
    <Pressable
      accessibilityRole="link"
      accessibilityLabel={label}
      onPress={() => router.push('/streak')}
      style={styles.link}
      testID={`today-streak-${props.state}`}
    >
      <StreakChip {...props} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  link: { minHeight: MIN_TARGET, minWidth: MIN_TARGET, alignSelf: 'flex-start', justifyContent: 'center' },
  skeleton: {
    minHeight: MIN_TARGET,
    width: space[10],
    alignSelf: 'flex-start',
    borderRadius: radius.chip,
    backgroundColor: c['surface-sunken'],
  },
});
