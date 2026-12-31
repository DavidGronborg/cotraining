// The push registration (WP7, slice wp7-push-client): the permission and this device's row in /v1/me/devices, as one
// small state machine, in memory only (nothing persisted; the token is never held in state).
//
// - Registered when three facts hold: signed in, permission granted, a token. Checked on reaching signed-in, on a
//   permission read (launch and each return to the foreground), on a token change and after the ask. The POST is an
//   upsert keyed by the token (docs/DECISIONS.md W3 item 19) and each costs the server an event (W3 item 21), so a call
//   whose token and capability equal the last one this process registered is skipped. One sync runs at a time.
// - Unregistered before a sign-out, while the bearer is valid (lib/auth/sign-out-hooks.ts): DELETE the row; if that
//   fails, `unregisterForNotificationsAsync` invalidates the token on the device, so the server's sender records it
//   unregistered (W5 item 4) and the next person on the device never gets the last one's pushes. When this process
//   holds no row id (an earlier launch registered and this one's sync did not complete), the local layer runs on its
//   own whenever a token could exist. A session that ends without a sign-out (a refused refresh) has no bearer left,
//   so only the local layer runs. From the hook until the next sign-in no new registration starts.
// - The permission is asked only by `ask`, which only Settings' Notifications row calls (boundary.test.ts).
// - The network goes only through lib/api/me.ts and `useSession.authed` (W5 decision 1).
import { unregisterForNotificationsAsync } from 'expo-notifications';
import { create } from 'zustand';

import { apiBaseUrl } from '../api/config';
import { type Device, type DeviceRegistration, registerDevice, removeDevice } from '../api/me';
import { type CapabilityReport, deviceReport } from '../auth/capability';
import { type SessionState, type SessionStatus, useSession } from '../auth/session';
import { onBeforeSignOut } from '../auth/sign-out-hooks';
import { type PushPermission, askPermission, readPermission } from './permission';
import { type TokenResult, readPushToken } from './token';

type SessionLike = {
  getState: () => Pick<SessionState, 'status' | 'authed'>;
  subscribe: (listener: (state: { status: SessionStatus }, prev: { status: SessionStatus }) => void) => () => void;
};

export type PushStoreDeps = {
  readPermission: () => Promise<PushPermission>;
  askPermission: () => Promise<PushPermission>;
  readToken: () => Promise<TokenResult>;
  report: () => CapabilityReport | null;
  baseUrl: () => string;
  register: (baseUrl: string, bearer: string, device: DeviceRegistration) => Promise<Device>;
  remove: (baseUrl: string, bearer: string, deviceId: string) => Promise<void>;
  unregisterLocal: () => Promise<void>;
  session: SessionLike;
  onBeforeSignOut: (hook: () => Promise<void>) => () => void;
};

export type PushState = {
  /** null until first read. */
  permission: PushPermission | null;
  /** This device's row id while it is registered for the signed-in user. */
  deviceId: string | null;
  /** The token and capability last registered, so an unchanged repeat is skipped. */
  lastRegisteredKey: string | null;
  refresh: () => Promise<void>;
  ask: () => Promise<void>;
  sync: () => Promise<void>;
  onTokenChange: () => Promise<void>;
  unregister: () => Promise<void>;
};

export const defaultPushDeps: PushStoreDeps = {
  readPermission: () => readPermission(),
  askPermission: () => askPermission(),
  readToken: () => readPushToken(),
  report: deviceReport,
  baseUrl: apiBaseUrl,
  register: (baseUrl, bearer, device) => registerDevice(baseUrl, bearer, device),
  remove: (baseUrl, bearer, deviceId) => removeDevice(baseUrl, bearer, deviceId),
  unregisterLocal: () => unregisterForNotificationsAsync(),
  session: useSession,
  onBeforeSignOut,
};

/** The local layer of an unregister: the token on this device stops being valid. Never throws. */
async function forgetLocally(deps: PushStoreDeps): Promise<void> {
  try {
    await deps.unregisterLocal();
  } catch {
    // Nothing more the device can do.
  }
}

export function createPushStore(deps: PushStoreDeps = defaultPushDeps) {
  // Set by the sign-out hook, cleared by the next change of session status: the hook runs while the session still
  // reads signed-in, so without it a refresh in flight could register after the row was removed (review F-m3).
  let ending = false;
  const store = create<PushState>((set, get) => {
    let running: Promise<void> | null = null;
    let again = false;

    const signedIn = () => deps.session.getState().status === 'signed-in';

    const syncOnce = async () => {
      if (ending || !signedIn() || get().permission !== 'granted') return;
      const token = await deps.readToken();
      const report = deps.report();
      if (ending || !token.ok || report === null) return;
      const device: DeviceRegistration = { ...report, expo_push_token: token.token };
      const key = JSON.stringify(device);
      if (key === get().lastRegisteredKey) return;
      try {
        const answer = await deps.session.getState().authed((bearer) => deps.register(deps.baseUrl(), bearer, device));
        // Left signed-in while the POST was in flight (a session ended without a sign-out): no bearer is left for a
        // DELETE, so the token stops being valid on the device and nothing is kept (review F-m2).
        if (!signedIn()) {
          await forgetLocally(deps);
          return;
        }
        set({ deviceId: typeof answer?.id === 'string' ? answer.id : null, lastRegisteredKey: key });
      } catch {
        // Offline or refused: the next foreground, token change or sign-in tries again.
      }
    };

    return {
      permission: null,
      deviceId: null,
      lastRegisteredKey: null,

      sync: () => {
        if (running !== null) {
          again = true;
          return running;
        }
        running = (async () => {
          do {
            again = false;
            await syncOnce();
          } while (again);
        })().finally(() => {
          running = null;
        });
        return running;
      },

      refresh: async () => {
        set({ permission: await deps.readPermission() });
        await get().sync();
      },

      ask: async () => {
        set({ permission: await deps.askPermission() });
        await get().sync();
      },

      onTokenChange: () => get().sync(),

      unregister: async () => {
        ending = true;
        // A registration in flight finishes first, so its row is the one removed.
        if (running !== null) await running;
        const id = get().deviceId;
        if (id === null) {
          // No row known to this process, but an earlier launch's row may still bind this device's token to the
          // user. A token can exist unless the permission was never given (or the build cannot receive): then the
          // device invalidates it, and the sender records it unregistered (review F-M1).
          const permission = get().permission;
          if (permission !== 'undetermined' && permission !== 'unsupported') await forgetLocally(deps);
          set({ lastRegisteredKey: null });
          return;
        }
        try {
          await deps.session.getState().authed((bearer) => deps.remove(deps.baseUrl(), bearer, id));
        } catch {
          await forgetLocally(deps);
        }
        set({ deviceId: null, lastRegisteredKey: null });
      },
    };
  });

  deps.onBeforeSignOut(() => store.getState().unregister());
  deps.session.subscribe((state, prev) => {
    if (state.status === prev.status) return;
    ending = false;
    if (state.status === 'signed-in') {
      void store.getState().sync();
      return;
    }
    if (prev.status !== 'signed-in') return;
    // Left signed-in. After a sign-out the hook already removed the row; a session that ended otherwise cannot.
    if (store.getState().deviceId !== null) void forgetLocally(deps);
    store.setState({ deviceId: null, lastRegisteredKey: null });
  });
  return store;
}

export const usePushStore = createPushStore();
