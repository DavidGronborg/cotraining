// Screen 18, the streak (`/streak`, AC-6.7, AC-8.9). The route exists only with a pact (`hasPact` in app/_layout.tsx,
// AC-8.5); Today's chip links here. It draws the server's `streak_state` through the landed `PactBand`: building, at
// risk (the ring and the hours left), rescued, lost ("Nobody's fault") and milestone, each with its own shape and words
// (UX-SPEC 10). Both partners read the same stats, so both see the same state. No flame, no daily count.
//
// States per UX-SPEC 5 row 18: a skeleton while loading; an error (or offline) says so with Retry, and so does a state
// the app cannot draw (the shape guard in lib/api/stats.ts refuses it, never a guess); no streak yet says "Your streak
// starts with your first week together."; else the band. At risk's hours are an upper bound derived on the device, since
// the API serves no deadline (features/streak/view.ts; docs/DECISIONS.md W8 wp6-streak-recap-mobile decision 1).
// Inline states only, no sheet and no Modal: the camera-live pill stays visible (it is mounted by the root layout).
// Since wp8-a11y-pass-2 a Retry that brings the stats back says "Updated" on iOS; the band reads as one element.
import { type ReactElement, type ReactNode, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { PactBand } from '../../components/PactBand';
import { ScreenHeader } from '../../components/ScreenHeader';
import { statsErrorKind } from '../../lib/api/stats';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { useStreakView } from './useStreakView';

function Shell({ children }: { children: ReactNode }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('streak.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content}>{children}</ScrollView>
    </View>
  );
}

export default function StreakScreen(): ReactElement {
  const { t } = useTranslation();
  const { pact } = useCurrentPact();
  const { stats, view } = useStreakView(pact);
  // The error a Retry answered: the stats coming back from it are spoken once on iOS (as on Today).
  const [retried, setRetried] = useState<number | null>(null);
  useAnnounce(retried === stats.errorUpdatedAt && view !== undefined && !stats.isError ? t('a11y.refreshed') : null);

  if (stats.isPending || view === undefined) {
    if (stats.isError) {
      const offline = statsErrorKind(stats.error) === 'network';
      return (
        <Shell>
          <View style={ui.block} testID={offline ? 'streak-offline' : 'streak-error'}>
            <ErrorText>{t(offline ? 'streak.offline' : 'streak.loadError')}</ErrorText>
            <ActionButton
              label={t('retry')}
              onPress={() => {
                setRetried(stats.errorUpdatedAt);
                void stats.refetch();
              }}
              secondary
              testID="streak-retry"
            />
          </View>
        </Shell>
      );
    }
    return (
      <Shell>
        <View testID="streak-loading">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }

  if (view.kind === 'empty') {
    return (
      <Shell>
        <Text style={ui.body} testID="streak-empty">
          {t('streak.empty')}
        </Text>
      </Shell>
    );
  }

  return (
    <Shell>
      <View testID={`streak-${view.props.state}`}>
        <PactBand {...view.props} />
      </View>
    </Shell>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
});
