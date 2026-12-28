// The pact band and the streak chip (UX-SPEC 10, AC-6.7). The state and the weeks come from the server
// (`streak_state`); this component only draws them. Each state has its own shape and words, never colour
// alone (UX-SPEC 12): building glows, at risk dims the band and runs a ring with the hours left, rescued
// carries a repair mark, lost is grey and struck through with "Nobody's fault", milestone is a solid chip
// with a halo. No flame, no daily count (pact rule 1). The movement (the at-risk ring's pulse, the milestone
// halo springing in once, the fade on a state change) lives in streak-motion.tsx; the still render here is
// its reduced-motion branch and carries the same marks and words (E8-7, AC-8.9). The word rows wrap at a large text
// size (wp8-a11y-pass-2): at the default size they fit on one line and nothing moves.
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Animated, StyleSheet, Text, View } from 'react-native';

import { edgeSm, hairline, radius, space, themes, type } from '../lib/tokens';
import { DIMMED, ROUND } from './metrics';
import { useStreakMotion } from './streak-motion';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

export type StreakState = 'building' | 'at_risk' | 'rescued' | 'lost' | 'milestone';

/** Every `streak_state` the domain names (services/api/cotraining/domain/streak.py), in its order. */
export const STREAK_STATES = ['building', 'at_risk', 'rescued', 'lost', 'milestone'] as const satisfies readonly StreakState[];

// A state added to the union without a place in STREAK_STATES fails here.
const everyStateListed: StreakState extends (typeof STREAK_STATES)[number] ? true : never = true;
void everyStateListed;

/** At risk always says how many hours are left (`streak_risk_hours`); the other states take none. */
export type StreakProps =
  | { state: 'at_risk'; weeks: number; hoursLeft: number }
  | { state: Exclude<StreakState, 'at_risk'>; weeks: number; hoursLeft?: never };

const look: Record<StreakState, { ground: string; ink: string; band: string; edge: string }> = {
  building: { ground: c['band-glow'], ink: c.ink, band: c.band, edge: c['band-edge'] },
  at_risk: { ground: c['rescue-soft'], ink: c.ink, band: c.band, edge: c.rescue },
  rescued: { ground: c['band-glow'], ink: c.ink, band: c.band, edge: c['band-edge'] },
  lost: { ground: c['surface-sunken'], ink: c['ink-soft'], band: c['border-subtle'], edge: c['ink-soft'] },
  // The halo is a UI line on the band ground: on-band clears 3:1 there in both themes, band-edge does not.
  milestone: { ground: c.band, ink: c['on-band'], band: c['on-band'], edge: c['on-band'] },
};

/** The chip's words and its spoken description (`state, weeks[, hours]`); the recap joins them with its own line. */
export function useStreakWords(props: StreakProps): { state: string; weeks: string; hours: string | null; label: string } {
  const { t } = useTranslation();
  const state = t(`pact.state.${props.state}`);
  const weeks = t('pact.weeks', { count: props.weeks });
  const hours = props.state === 'at_risk' ? t('pact.hoursLeft', { count: props.hoursLeft }) : null;
  return { state, weeks, hours, label: [state, weeks, hours].filter(Boolean).join(', ') };
}

/** The band object itself: a bar with the state's mark. Decorative; the chip carries the words. */
function Band({ state }: { state: StreakState }): ReactElement {
  const l = look[state];
  const motion = useStreakMotion(state);
  return (
    <Animated.View accessible={false} testID={`streak-visual-${state}`} style={[styles.bandBox, motion.band]}>
      {state === 'milestone' && (
        <Animated.View testID="pact-halo" style={[styles.halo, { borderColor: l.edge }, motion.halo]} />
      )}
      {state === 'at_risk' && (
        <Animated.View testID="pact-ring" style={[styles.ring, { borderColor: l.edge }, motion.ring]} />
      )}
      <View
        testID="pact-band"
        style={[
          styles.band,
          { backgroundColor: l.band, borderColor: l.edge },
          state === 'at_risk' && { opacity: DIMMED },
        ]}
      />
      {state === 'rescued' && (
        <View testID="pact-repair" style={styles.repair}>
          <View style={[styles.repairStroke, { backgroundColor: c.ink, transform: [{ rotate: '45deg' }] }]} />
          <View style={[styles.repairStroke, { backgroundColor: c.ink, transform: [{ rotate: '-45deg' }] }]} />
        </View>
      )}
      {state === 'lost' && <View testID="pact-strike" style={[styles.strike, { backgroundColor: l.ink }]} />}
    </Animated.View>
  );
}

/** The streak chip: the band plus the state words, the weeks and, at risk, the hours left. */
export function StreakChip(props: StreakProps): ReactElement {
  const words = useStreakWords(props);
  const l = look[props.state];
  return (
    <View
      testID="streak-chip"
      accessible
      accessibilityRole="text"
      accessibilityLabel={words.label}
      style={[styles.chip, { backgroundColor: l.ground }]}
    >
      <Band state={props.state} />
      <Text style={[styles.state, { color: l.ink }]}>{words.state}</Text>
      <Text style={[styles.detail, { color: l.ink }]}>{words.hours ?? words.weeks}</Text>
    </View>
  );
}

/** The pact band as a block: the band object across the width, the chip's words under it. */
export function PactBand(props: StreakProps): ReactElement {
  const words = useStreakWords(props);
  const l = look[props.state];
  return (
    <View
      testID="pact-band-block"
      accessible
      accessibilityRole="text"
      accessibilityLabel={words.label}
      style={[styles.block, { backgroundColor: l.ground }]}
    >
      <Band state={props.state} />
      <View style={styles.row} testID="pact-band-words">
        <Text style={[styles.state, { color: l.ink }]}>{words.state}</Text>
        <Text style={[styles.detail, { color: l.ink }]}>{words.weeks}</Text>
      </View>
      {words.hours !== null && <Text style={[styles.detail, { color: l.ink }]}>{words.hours}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    flexWrap: 'wrap',
    gap: space[2],
    paddingVertical: space[1],
    paddingHorizontal: space[3],
    borderRadius: radius.chip,
  },
  block: { gap: space[2], padding: space[4], borderRadius: radius.panel },
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'baseline', justifyContent: 'space-between', gap: space[2] },
  state: { flexShrink: 1, fontSize: type.fsLabel, fontWeight: '700' },
  detail: { flexShrink: 1, fontSize: type.fsLabel },
  bandBox: { minWidth: space[6], height: space[4], justifyContent: 'center' },
  band: { height: space[2], borderRadius: ROUND, borderWidth: hairline },
  halo: {
    position: 'absolute',
    top: -space[1],
    bottom: -space[1],
    left: -space[1],
    right: -space[1],
    borderRadius: ROUND,
    borderWidth: edgeSm,
  },
  ring: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    left: -space[1],
    right: -space[1],
    borderRadius: ROUND,
    borderWidth: edgeSm,
  },
  repair: {
    position: 'absolute',
    alignSelf: 'center',
    width: space[3],
    height: space[3],
    alignItems: 'center',
    justifyContent: 'center',
  },
  repairStroke: { position: 'absolute', width: space[3], height: edgeSm },
  strike: { position: 'absolute', left: 0, right: 0, height: edgeSm, transform: [{ rotate: '-8deg' }] },
});
