// The tab bar, driven by data: the screens' slices pass the tabs (labels already translated), the active
// key and what a press does. It is not wired into expo-router Tabs here: W4 fixes the tab list and routes.
// The active tab differs by a marker bar as well as colour (UX-SPEC 12: colour is never the only signal).
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { edgeSm, hairline, space, themes, type } from '../lib/tokens';
import { MIN_TARGET } from './metrics';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

export type TabItem = { key: string; label: string };

type Props = { items: readonly TabItem[]; activeKey: string; onSelect: (key: string) => void };

export function TabBar({ items, activeKey, onSelect }: Props): ReactElement {
  const { t } = useTranslation();
  const insets = useSafeAreaInsets();
  return (
    <View
      testID="tab-bar"
      accessibilityRole="tablist"
      accessibilityLabel={t('nav.tabs')}
      style={[styles.bar, { paddingBottom: insets.bottom }]}
    >
      {items.map((item) => {
        const selected = item.key === activeKey;
        return (
          <Pressable
            key={item.key}
            testID={`tab-${item.key}`}
            accessibilityRole="tab"
            accessibilityLabel={item.label}
            accessibilityState={{ selected }}
            onPress={() => onSelect(item.key)}
            style={styles.tab}
          >
            <Text style={[styles.label, selected ? styles.labelActive : styles.labelIdle]}>{item.label}</Text>
            <View testID={selected ? 'tab-marker' : undefined} style={[styles.marker, selected && styles.markerOn]} />
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: 'row',
    backgroundColor: c['surface-raised'],
    borderTopWidth: hairline,
    borderTopColor: c['border-subtle'],
  },
  tab: {
    flex: 1,
    minWidth: MIN_TARGET,
    minHeight: MIN_TARGET,
    alignItems: 'center',
    justifyContent: 'center',
    gap: space[1],
    paddingTop: space[2],
  },
  label: { fontSize: type.fsLabel },
  labelActive: { color: c.ink, fontWeight: '700' },
  labelIdle: { color: c['text-secondary'] },
  marker: { width: space[5], height: edgeSm, borderRadius: edgeSm },
  markerOn: { backgroundColor: c.ink },
});
