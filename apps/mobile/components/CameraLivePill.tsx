// The camera-live indicator (AC-4.11, UX-SPEC 4 and 7). Mounted once by app/_layout.tsx and inside
// LiveAwareModal, never per screen. It takes no props, so no caller can hide, restyle or dismiss it:
// it shows whenever the live-session store says a session is live, and goes away when it ends.
// Colour, the lens mark and the words each carry the state (never colour alone). No camera code here:
// the state is the store's (synthetic until the capture slice, D6). The capturing state is a steady ring
// around the pill: the still branch UX-SPEC 12 asks for under reduced motion. The pulse, and the
// useReducedMotion() read that gates it, come with the motion work (AC-8.9).
// State changes are announced politely: Android through accessibilityLiveRegion, iOS (which has no live
// region) through AccessibilityInfo.announceForAccessibility whenever the words change while live.
import { useEffect, type ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { AccessibilityInfo, Platform, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useLiveStore, type IndicatorState } from '../lib/live/live-store';
import { edgeSm, radius, space, themes, type } from '../lib/tokens';
import { LensMark } from './LensMark';
import { PILL_OFFSET, PILL_RESERVE, Z_PILL } from './metrics';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

const look: Record<IndicatorState, { ground: string; ink: string }> = {
  live: { ground: c.live, ink: c['on-live'] },
  capturing: { ground: c.live, ink: c['on-live'] },
  ready: { ground: c['live-soft'], ink: c.ink },
  off: { ground: c['surface-sunken'], ink: c['ink-soft'] },
};

export function CameraLivePill(): ReactElement | null {
  const { t } = useTranslation();
  const insets = useSafeAreaInsets();
  const status = useLiveStore((s) => s.status);
  const indicator = useLiveStore((s) => s.indicator);
  const words = t(`camera.state.${indicator}`);

  useEffect(() => {
    if (status !== 'live' || Platform.OS !== 'ios') return;
    AccessibilityInfo.announceForAccessibility(words);
  }, [status, words]);

  if (status !== 'live') return null;

  const { ground, ink } = look[indicator];
  const capturing = indicator === 'capturing';

  return (
    <View
      testID="camera-live-pill"
      pointerEvents="none"
      accessible
      accessibilityRole="text"
      accessibilityLabel={t('camera.name')}
      accessibilityValue={{ text: words }}
      accessibilityLiveRegion="polite"
      style={[
        styles.pill,
        { top: insets.top + PILL_OFFSET, left: insets.left + space[3], backgroundColor: ground },
        capturing && { borderColor: ink },
      ]}
    >
      <LensMark color={ink} filled={capturing} struck={indicator === 'off'} />
      <Text style={[styles.words, { color: ink }]}>{words}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  pill: {
    position: 'absolute',
    zIndex: Z_PILL,
    elevation: Z_PILL,
    minHeight: PILL_RESERVE,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[2],
    paddingHorizontal: space[3],
    borderRadius: radius.key,
    borderWidth: edgeSm,
    borderColor: 'transparent',
  },
  words: { fontSize: type.fsLabel, fontWeight: '700' },
});
