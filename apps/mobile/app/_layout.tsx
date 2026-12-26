import '../lib/i18n';

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { CameraLivePill } from '../components/CameraLivePill';
import { LiveAnnouncer } from '../components/LiveAnnouncer';
import TopChrome from '../features/auth/TopChrome';
import { devSignInEnabled } from '../lib/auth/flags';
import { useSession } from '../lib/auth/session';
import { theme } from '../lib/theme';

const queryClient = new QueryClient();

// The session decides which routes exist (Stack.Protected): a route whose guard is false cannot be
// reached by any link or URL. The D8 test sign-in route exists only while extra.devSignIn is on, the same
// flag the welcome link reads, and only while signed out (routes.test.tsx is the negative control).
export default function RootLayout() {
  const status = useSession((s) => s.status);
  const bootstrap = useSession((s) => s.bootstrap);

  useEffect(() => {
    void bootstrap();
  }, [bootstrap]);

  const signedIn = status === 'signed-in';
  // Signed out, or still reading the Keychain at startup: the same states as the welcome route. Never while
  // signed in, and never while screen 2 holds a provider credential (age-needed, review F-m6).
  const signedOut = status === 'signed-out' || status === 'loading';

  return (
    <QueryClientProvider client={queryClient}>
      <StatusBar style="auto" />
      <TopChrome />
      <View style={styles.fill}>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Protected guard={signedIn}>
            <Stack.Screen name="index" />
            <Stack.Screen name="profile" />
          </Stack.Protected>
          <Stack.Protected guard={signedOut}>
            <Stack.Screen name="welcome/index" />
          </Stack.Protected>
          <Stack.Protected guard={status === 'age-needed'}>
            <Stack.Screen name="welcome/age" />
          </Stack.Protected>
          <Stack.Protected guard={devSignInEnabled() && signedOut}>
            <Stack.Screen name="welcome/dev" />
          </Stack.Protected>
        </Stack>
        {status === 'loading' ? (
          <View style={styles.loading}>
            <ActivityIndicator color={theme.color.inkSoft} />
          </View>
        ) : null}
      </View>
      <LiveAnnouncer />
      <CameraLivePill />
    </QueryClientProvider>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  loading: {
    ...StyleSheet.absoluteFill,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: theme.color.ground,
  },
});
