// A screen's header: the title as a header, an optional back control and an optional trailing slot. Its top
// reserves the camera-live pill's offset and height under the status bar, so the pill keeps the top-left spot above
// the header while a session is live (UX-SPEC 4, 7).
import type { ReactElement, ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { edgeSm, space, themes, type } from '../lib/tokens';
import { MIN_TARGET, PILL_CLEARANCE } from './metrics';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

type Props = { title: string; onBack?: () => void; trailing?: ReactNode };

/** The back mark: a drawn chevron (two strokes), no icon library and no emoji. */
function Chevron(): ReactElement {
  return (
    <View accessible={false} style={styles.chevron}>
      <View style={[styles.stroke, styles.strokeUp]} />
      <View style={[styles.stroke, styles.strokeDown]} />
    </View>
  );
}

export function ScreenHeader({ title, onBack, trailing }: Props): ReactElement {
  const { t } = useTranslation();
  const insets = useSafeAreaInsets();
  return (
    <View testID="screen-header" style={[styles.header, { paddingTop: insets.top + PILL_CLEARANCE }]}>
      {onBack && (
        <Pressable
          testID="header-back"
          accessibilityRole="button"
          accessibilityLabel={t('nav.back')}
          onPress={onBack}
          hitSlop={space[1]}
          style={styles.back}
        >
          <Chevron />
        </Pressable>
      )}
      <Text accessibilityRole="header" numberOfLines={2} style={styles.title}>
        {title}
      </Text>
      {trailing !== undefined && <View style={styles.trailing}>{trailing}</View>}
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[2],
    paddingHorizontal: space[4],
    paddingBottom: space[2],
    minHeight: MIN_TARGET,
    backgroundColor: c['surface-page'],
  },
  back: { minWidth: MIN_TARGET, minHeight: MIN_TARGET, alignItems: 'center', justifyContent: 'center' },
  chevron: { width: space[3], height: space[4], justifyContent: 'center' },
  stroke: { position: 'absolute', left: 0, width: space[3], height: edgeSm, backgroundColor: c['text-primary'] },
  strokeUp: { top: space[1] + edgeSm, transform: [{ rotate: '-45deg' }] },
  strokeDown: { bottom: space[1] + edgeSm, transform: [{ rotate: '45deg' }] },
  title: { flex: 1, fontSize: type.step3, fontWeight: '700', color: c['text-primary'] },
  trailing: { minHeight: MIN_TARGET, justifyContent: 'center' },
});
