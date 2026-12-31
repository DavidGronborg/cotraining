// The push lifecycle (WP7, slice wp7-push-client), mounted once in the root layout and rendering nothing. On mount it
// sets how a push shows while the app is open, installs the channels and categories, reads the permission (never
// asks: only Settings' row does) and listens for a token change, a tapped notification and the return to the
// foreground. A tapped notification, including the one that started the app, opens the screen its trigger names
// (links.ts), once per notification, after the session and the pacts list are read so the pact routes exist. Every
// call into the native module is guarded: a module that cannot answer (web, a test) leaves the app as it was.
import {
  type NotificationResponse,
  addNotificationResponseReceivedListener,
  addPushTokenListener,
  getLastNotificationResponseAsync,
  setNotificationHandler,
} from 'expo-notifications';
import { useRouter } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { AppState, Platform } from 'react-native';

import { installChannels } from './channels';
import { TODAY, routeForNotification } from './links';
import { usePushStore } from './store';

export type PushLifecycleProps = {
  signedIn: boolean;
  hasPact: boolean;
  /** False while the session or the pacts list is still read: a tap waits, so its pact route exists. */
  ready: boolean;
};

type Subscription = { remove?: () => void } | null | undefined;

function guarded<T>(call: () => T): T | undefined {
  try {
    return call();
  } catch {
    return undefined;
  }
}

function release(sub: Subscription) {
  guarded(() => sub?.remove?.());
}

export function PushLifecycle({ signedIn, hasPact, ready }: PushLifecycleProps): null {
  const router = useRouter();
  // The tap waiting to be opened, and a counter that wakes the routing effect when one arrives.
  const pending = useRef<NotificationResponse | null>(null);
  const [arrived, setArrived] = useState(0);
  const handled = useRef(new Set<string>());

  useEffect(() => {
    if (Platform.OS !== 'ios' && Platform.OS !== 'android') return;
    let live = true;
    guarded(() =>
      setNotificationHandler({
        handleNotification: async () => ({
          shouldShowBanner: true,
          shouldShowList: true,
          shouldPlaySound: true,
          shouldSetBadge: false,
        }),
      }),
    );
    void installChannels();
    void usePushStore.getState().refresh();
    const subs: Subscription[] = [
      guarded(() => addPushTokenListener(() => void usePushStore.getState().onTokenChange())),
      guarded(() =>
        addNotificationResponseReceivedListener((response) => {
          pending.current = response;
          setArrived((n) => n + 1);
        }),
      ),
      guarded(() =>
        AppState.addEventListener('change', (state) => {
          if (state === 'active') void usePushStore.getState().refresh();
        }),
      ),
    ];
    // The tap that started the app: read once.
    void Promise.resolve(guarded(() => getLastNotificationResponseAsync()))
      .then((response) => {
        if (!live || !response) return;
        pending.current = response;
        setArrived((n) => n + 1);
      })
      .catch(() => undefined);
    return () => {
      live = false;
      subs.forEach(release);
      guarded(() => setNotificationHandler(null));
    };
  }, []);

  useEffect(() => {
    const response = pending.current;
    if (response === null || !ready) return;
    pending.current = null;
    const id = guarded(() => response.notification.request.identifier);
    if (typeof id === 'string') {
      if (handled.current.has(id)) return;
      handled.current.add(id);
    }
    // Signed out: the welcome screen stays and the tap is dropped (no pact route exists).
    if (!signedIn) return;
    const route = routeForNotification(guarded(() => response.notification.request.content.data), {
      signedIn,
      hasPact,
    });
    guarded(() => (route === TODAY ? router.navigate(route) : router.push(route)));
  }, [arrived, signedIn, hasPact, ready, router]);

  return null;
}
