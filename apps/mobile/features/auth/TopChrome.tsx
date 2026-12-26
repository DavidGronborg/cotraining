// The top of every screen: the space under the iOS status bar, then the test sign-in strip and the account
// bar. With headerShown false the root view starts at y 0, under the status bar and the Dynamic Island, so
// this frame takes the top safe-area inset once for everything below it (review F-M2). While the strip is
// on, the inset takes the strip's colour, so the strip reads as one band from the top edge. While a session
// is live the camera-live pill takes the top-left spot below the status bar (AC-4.11: never covered), so the
// frame also reserves the pill's clearance and the strip and the account bar start below it.
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { PILL_CLEARANCE } from '../../components/metrics';
import { devSignInEnabled } from '../../lib/auth/flags';
import { useLiveStore } from '../../lib/live/live-store';
import { theme } from '../../lib/theme';
import AccountBar from '../profile/AccountBar';
import DevSignInBanner from './DevSignInBanner';

export default function TopChrome() {
  const insets = useSafeAreaInsets();
  const strip = devSignInEnabled();
  const live = useLiveStore((s) => s.status) === 'live';
  return (
    <View testID="top-chrome" style={[styles.frame, strip ? styles.onStrip : null, { paddingTop: insets.top + (live ? PILL_CLEARANCE : 0) }]}>
      <DevSignInBanner />
      <AccountBar />
    </View>
  );
}

const styles = StyleSheet.create({
  frame: { backgroundColor: theme.color.ground },
  onStrip: { backgroundColor: theme.color.ink },
});
