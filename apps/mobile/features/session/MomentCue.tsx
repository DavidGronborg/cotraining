// Screen 10's cue (UX-SPEC 4 "Moment"): the 3, 2, 1 before a snap, so capture is never silent (AC-4.8) and bystanders
// get a signal. Presentational only and mounted by nothing in this slice (W15a decision 10): the server's trigger,
// the haptic, the shutter and the print drop are wp4-capture-lib's and wp4-mobile-snapnow's, which mount it over the
// live session when a moment fires. The app learns of a moment only as it happens, never before. Numerals only, in
// full and reduced motion alike (no flash, no fly: motion is the capture slice's, components/streak-motion.tsx rules).
// Each step is announced politely.
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { themes, type } from '../../lib/tokens';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

export type CueStep = 3 | 2 | 1;

export function MomentCue({ step }: { step: CueStep | null }): ReactElement | null {
  const { t } = useTranslation();
  const label = step === null ? null : t('session.cue.label', { step });
  useAnnounce(label);
  if (step === null || label === null) return null;
  return (
    <Text
      style={styles.numeral}
      accessibilityLabel={label}
      accessibilityLiveRegion="polite"
      testID="session-cue"
    >
      {step}
    </Text>
  );
}

const styles = StyleSheet.create({
  numeral: { fontSize: type.step6, fontWeight: '700', color: c.ink, textAlign: 'center' },
});
