// The one iOS announcer of the camera-live state (AC-4.11, UX-SPEC 4 and 7). iOS has no live region, so
// a state change is spoken through AccessibilityInfo.announceForAccessibility; Android speaks it through
// the pill's own accessibilityLiveRegion and needs nothing here. Mounted once, by app/_layout.tsx, and
// never inside LiveAwareModal: a modal adds a second visible pill but must not add a second voice, so the
// announcement has exactly one owner however many pills are mounted. It takes no props and renders
// nothing. No camera code here: the state is the live-session store's (synthetic until the capture
// slice, D6).
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { AccessibilityInfo, Platform } from 'react-native';

import { useLiveStore } from '../lib/live/live-store';

export function LiveAnnouncer(): null {
  const { t } = useTranslation();
  const status = useLiveStore((s) => s.status);
  const indicator = useLiveStore((s) => s.indicator);
  const words = t(`camera.state.${indicator}`);

  useEffect(() => {
    if (status !== 'live' || Platform.OS !== 'ios') return;
    AccessibilityInfo.announceForAccessibility(words);
  }, [status, words]);

  return null;
}
