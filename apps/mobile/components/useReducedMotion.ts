// The system's reduce-motion setting (UX-SPEC 12, AC-8.9): an animation's still branch reads this.
import { useEffect, useState } from 'react';
import { AccessibilityInfo } from 'react-native';

/**
 * The setting as read so far: `null` until the system has answered, then its value, following its change
 * event. A motion starts only on `false`, so no frame moves on a device with Reduce Motion on.
 */
export function useReduceMotionSetting(): boolean | null {
  const [reduced, setReduced] = useState<boolean | null>(null);

  useEffect(() => {
    let mounted = true;
    void AccessibilityInfo.isReduceMotionEnabled().then((value) => {
      if (mounted) setReduced(value);
    });
    const subscription = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduced);
    return () => {
      mounted = false;
      subscription.remove();
    };
  }, []);

  return reduced;
}

/** The system's reduce-motion setting, `false` until it is read. */
export function useReducedMotion(): boolean {
  return useReduceMotionSetting() ?? false;
}
