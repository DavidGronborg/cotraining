import '../lib/i18n';

import { QueryClientProvider } from '@tanstack/react-query';
import { Stack, useRootNavigationState, useRouter } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { CameraLivePill } from '../components/CameraLivePill';
import { LiveAnnouncer } from '../components/LiveAnnouncer';
import TopChrome from '../features/auth/TopChrome';
import { useCurrentPact } from '../features/pact/queries';
import { devSignInEnabled, magicLinkEnabled } from '../lib/auth/flags';
import { usePendingMagicLink } from '../lib/auth/pending-magic-link';
import { type SessionStatus, useSession } from '../lib/auth/session';
import { usePendingInvite } from '../lib/pact/pending-invite';
import { PushLifecycle } from '../lib/push/PushLifecycle';
import { queryClient } from '../lib/query-client';
import { theme } from '../lib/theme';

/**
 * The guarded stack. With no pact the pact routes do not exist (AC-8.5): `pact/index` (the pact profile, screen
 * 21), `pact/terms`, `plan` (screen 6, Plan week), `verify/[session]` (screen 17, a manual session), `rescue/[session]` (screen 19, a missed session's rescue), `streak` (screen 18), `chat` (screen 16, the pair chat) and
 * `recap/[week]` (screen 20, a closed week's recap), `session/[session]` (screens 7 to 10 and 14, the camera session, W15a) and `partner` (screen 15, the partner live view, W16b) are guarded by `hasPact`, which is false while the pacts list loads, on an error with
 * nothing cached, and with no pact that has not ended. Today (`index`) decides by data and offers only the invite
 * path then; the invite routes, the profile and settings (screen 22; sign-out lives in both) stay open to any
 * signed-in user (docs/DECISIONS.md W5 decisions 6 and 9, W6 decision 1). `admin/reports` (screen 25, W10) is open to
 * a signed-in user by deep link only; without an admin token it shows the admin sign-in and nothing else.
 */
function Routes({ status }: { status: SessionStatus }) {
  const signedIn = status === 'signed-in';
  // Signed out, or still reading the Keychain at startup: the same states as the welcome route. Never while
  // signed in, and never while screen 2 holds a provider credential (age-needed, review F-m6).
  const signedOut = status === 'signed-out' || status === 'loading';
  const hasPact = useCurrentPact(signedIn).pact !== null;
  usePendingInviteRedirect(signedIn);
  useDropMagicLinkWhenSignedIn(signedIn);

  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Protected guard={signedIn}>
        <Stack.Screen name="index" />
        <Stack.Screen name="profile" />
        <Stack.Screen name="settings" />
        <Stack.Screen name="invite/index" />
        <Stack.Screen name="invite/[code]" />
        {/* Screen 25, the admin queue: linked from nowhere; its own admin sign-in gates the data (W10). */}
        <Stack.Screen name="admin/reports" />
      </Stack.Protected>
      <Stack.Protected guard={signedIn && hasPact}>
        <Stack.Screen name="pact/index" />
        <Stack.Screen name="pact/terms" />
        <Stack.Screen name="plan" />
        <Stack.Screen name="verify/[session]" />
        <Stack.Screen name="rescue/[session]" />
        <Stack.Screen name="streak" />
        <Stack.Screen name="chat" />
        <Stack.Screen name="partner" />
        <Stack.Screen name="recap/[week]" />
        <Stack.Screen name="session/[session]" />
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
      {/* W14d: "email me a link", only while extra.magicLink is on and signed out (routes.test.tsx). */}
      <Stack.Protected guard={magicLinkEnabled() && signedOut}>
        <Stack.Screen name="welcome/email-link" />
      </Stack.Protected>
      {/* W14d: the route a mailed magic link opens, only while extra.magicLink is on and signed out (review F-m2); its
          token is held in memory (+native-intent). It exists while the session loads, and waits for bootstrap (F-M1). */}
      <Stack.Protected guard={magicLinkEnabled() && signedOut}>
        <Stack.Screen name="welcome/magic-link" />
      </Stack.Protected>
    </Stack>
  );
}

/**
 * An invite link that arrived while signed out (or at a cold start, while the session loaded) was dropped by
 * the guards, and its code held by app/+native-intent.ts: once signed in, open its preview. The preview takes
 * the code, so this runs once per link.
 */
function usePendingInviteRedirect(signedIn: boolean) {
  const router = useRouter();
  const ready = useRootNavigationState()?.key !== undefined;
  const code = usePendingInvite((s) => s.code);
  useEffect(() => {
    if (signedIn && ready && code !== null) router.replace(`/invite/${encodeURIComponent(code)}`);
  }, [signedIn, ready, code, router]);
}

/**
 * W14d (review F-M1): a magic link held while the session is signed in, or that opened the app at a cold start
 * that settled signed in, is dropped unverified. Its route is gone then, so nothing else would take it, and a
 * link must never replace a session that exists. A link's own sign-in took its token before verifying.
 */
function useDropMagicLinkWhenSignedIn(signedIn: boolean) {
  const held = usePendingMagicLink((s) => s.token !== null);
  useEffect(() => {
    if (signedIn && held) usePendingMagicLink.getState().clear();
  }, [signedIn, held]);
}

/** Sign-out forgets everything the account read: the query cache and a held invite (W5 decision 13). */
function useForgetOnSignOut(status: SessionStatus) {
  const previous = useRef(status);
  useEffect(() => {
    // Only the step out of a session: a code held while signed out must survive until sign-in.
    if (previous.current === 'signed-in' && status === 'signed-out') {
      queryClient.clear();
      usePendingInvite.getState().clear();
    }
    previous.current = status;
  }, [status]);
}

/** The push lifecycle (WP7) with what a tapped notification needs: the session, the pact and a ready navigator. */
function PushMount() {
  const status = useSession((s) => s.status);
  const signedIn = status === 'signed-in';
  const current = useCurrentPact(signedIn);
  const navReady = useRootNavigationState()?.key !== undefined;
  const ready = navReady && status !== 'loading' && status !== 'age-needed' && (!signedIn || !current.isPending);
  return <PushLifecycle signedIn={signedIn} hasPact={current.pact !== null} ready={ready} />;
}

// The session decides which routes exist (Stack.Protected): a route whose guard is false cannot be
// reached by any link or URL. The D8 test sign-in route exists only while extra.devSignIn is on, the same
// flag the welcome link reads, and only while signed out (routes.test.tsx is the negative control). While the session
// is read at startup the overlay is one named progressbar (wp8-a11y-pass-2), as every loading row is; the held-invite
// redirect after sign-in says nothing of its own: the native stack moves focus to the preview, whose title is a header
// (W9 decision 3).
export default function RootLayout() {
  const { t } = useTranslation();
  const status = useSession((s) => s.status);
  const bootstrap = useSession((s) => s.bootstrap);

  useEffect(() => {
    void bootstrap();
  }, [bootstrap]);
  useForgetOnSignOut(status);

  return (
    <QueryClientProvider client={queryClient}>
      <StatusBar style="auto" />
      <TopChrome />
      <View style={styles.fill}>
        <Routes status={status} />
        {status === 'loading' ? (
          <View
            style={styles.loading}
            accessible
            accessibilityRole="progressbar"
            accessibilityLabel={t('loading')}
            testID="layout-loading"
          >
            <ActivityIndicator color={theme.color.inkSoft} />
          </View>
        ) : null}
      </View>
      <LiveAnnouncer />
      <CameraLivePill />
      <PushMount />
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
