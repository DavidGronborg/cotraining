// The streak motion (UX-SPEC 10 and 12, E8-7, AC-8.9): the movement the pact band's still visuals gain.
// At risk the ring pulses; a milestone's halo springs in once per entry into the state; any state change
// fades the band in. Durations and curves are the motion tokens; scales are named in metrics.ts. Core
// Animated only (no native dependency), on the native driver.
//
// Reduced motion: while the system setting is unknown or on, no Animated builder runs and the hook returns
// no style, so the band renders its still visual, which carries the same marks and words (AC-8.9).
import { useEffect, useRef, useState } from 'react';
import { Animated, Easing, type ViewStyle } from 'react-native';

import { easing, motion } from '../lib/tokens';
import { ENTER_OPACITY, HALO_START_SCALE, PULSE_SCALE } from './metrics';
import type { StreakState } from './PactBand';
import { useReduceMotionSetting } from './useReducedMotion';

type MotionStyle = Animated.WithAnimatedValue<ViewStyle>;

export type StreakMotion = { band?: MotionStyle; ring?: MotionStyle; halo?: MotionStyle };

const REST = 1;

const curve = (points: readonly [number, number, number, number]) => Easing.bezier(...points);

export function useStreakMotion(state: StreakState): StreakMotion {
  const setting = useReduceMotionSetting();
  const moving = setting === false;

  const [ringScale] = useState(() => new Animated.Value(REST));
  const [haloScale] = useState(() => new Animated.Value(REST));
  const [bandOpacity] = useState(() => new Animated.Value(REST));

  const previous = useRef<StreakState | null>(null);
  const celebrated = useRef(false);

  // At risk: the ring pulses for as long as the state lasts.
  useEffect(() => {
    if (!moving || state !== 'at_risk') return;
    const leg = (toValue: number) =>
      Animated.timing(ringScale, {
        toValue,
        duration: motion.slow,
        easing: curve(easing.easeOut),
        useNativeDriver: true,
      });
    const pulse = Animated.loop(Animated.sequence([leg(PULSE_SCALE), leg(REST)]));
    pulse.start();
    return () => {
      pulse.stop();
      ringScale.setValue(REST);
    };
  }, [moving, state, ringScale]);

  // Milestone: the halo springs in once per entry. An entry seen with reduced motion on counts as
  // celebrated (it showed the still halo); an unknown setting waits.
  useEffect(() => {
    if (state !== 'milestone') {
      celebrated.current = false;
      return;
    }
    if (celebrated.current || setting === null) return;
    celebrated.current = true;
    if (!moving) return;
    haloScale.setValue(HALO_START_SCALE);
    const spring = Animated.timing(haloScale, {
      toValue: REST,
      duration: motion.slow,
      easing: curve(easing.spring),
      useNativeDriver: true,
    });
    spring.start();
    return () => {
      spring.stop();
      haloScale.setValue(REST);
    };
  }, [moving, setting, state, haloScale]);

  // Every state change after mount: the band fades in.
  useEffect(() => {
    const from = previous.current;
    previous.current = state;
    if (!moving || from === null || from === state) return;
    bandOpacity.setValue(ENTER_OPACITY);
    const fade = Animated.timing(bandOpacity, {
      toValue: REST,
      duration: motion.base,
      easing: curve(easing.easeOut),
      useNativeDriver: true,
    });
    fade.start();
    return () => {
      fade.stop();
      bandOpacity.setValue(REST);
    };
  }, [moving, state, bandOpacity]);

  if (!moving) return {};
  return {
    band: { opacity: bandOpacity },
    ring: { transform: [{ scale: ringScale }] },
    halo: { transform: [{ scale: haloScale }] },
  };
}
