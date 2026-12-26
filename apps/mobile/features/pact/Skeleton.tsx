// Still skeleton blocks for the loading states of screens 3 to 5 (UX-SPEC 5): the inviter card, or both
// people and the pact band. No animation, so there is no reduced-motion branch to keep (AC-8.7). Every size
// and colour comes from lib/tokens or components/metrics.
import type { ReactElement } from 'react';
import { StyleSheet, View } from 'react-native';

import { AVATAR, ROUND } from '../../components/metrics';
import { radius, space, themes } from '../../lib/tokens';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

type Props = { label: string; variant: 'card' | 'people' };

export function Skeleton({ label, variant }: Props): ReactElement {
  return (
    <View testID="skeleton" accessible accessibilityRole="progressbar" accessibilityLabel={label} style={styles.box}>
      {variant === 'people' ? (
        <>
          <View style={styles.row}>
            <View style={styles.avatar} />
            <View style={styles.avatar} />
          </View>
          <View style={styles.band} />
        </>
      ) : (
        <>
          <View style={styles.row}>
            <View style={styles.avatar} />
            <View style={styles.line} />
          </View>
          <View style={styles.line} />
          <View style={[styles.line, styles.short]} />
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  box: { gap: space[4] },
  row: { flexDirection: 'row', alignItems: 'center', gap: space[4] },
  avatar: { width: AVATAR.md, height: AVATAR.md, borderRadius: ROUND, backgroundColor: c['surface-sunken'] },
  line: { flex: 1, height: space[4], borderRadius: radius.sm, backgroundColor: c['surface-sunken'] },
  short: { flex: 0, width: space[10] },
  band: { height: space[7], borderRadius: radius.panel, backgroundColor: c['surface-sunken'] },
});
