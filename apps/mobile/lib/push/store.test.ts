// The push registration with fakes: register on reaching signed-in, on a permission change and on a token change,
// never twice for the same token and capability, never while not granted or signed out; removed before the logout
// with the bearer, and on the device when that fails. Synthetic ids and tokens only.
import { create } from 'zustand';

import type { Device, DeviceRegistration } from '../api/me';
import type { SessionStatus } from '../auth/session';
import { BASE, opaque } from '../testing/fixtures';
import type { PushPermission } from './permission';
import { type PushStoreDeps, createPushStore } from './store';

const DEVICE_ID = '00000000-0000-4000-8000-0000000000d1';
const REPORT = { platform: 'ios' as const, os_version: '19.0', app_version: '0.1.0', dual_capture: 'none' as const };

type FakeSession = { status: SessionStatus; authed: <T>(call: (bearer: string) => Promise<T>) => Promise<T> };

/** A promise the test settles by hand. */
function deferred<T>() {
  let resolve: (value: T) => void = () => undefined;
  const promise = new Promise<T>((r) => (resolve = r));
  return { promise, resolve };
}

function setup(initial: { status?: SessionStatus; permission?: PushPermission } = {}) {
  const order: string[] = [];
  let bearer: string | null = opaque('access-1');
  let token = opaque('expo-token-1');
  const session = create<FakeSession>(() => ({
    status: initial.status ?? 'signed-out',
    authed: async <T,>(call: (b: string) => Promise<T>) => {
      if (bearer === null) throw new Error('synthetic: no bearer');
      return call(bearer);
    },
  }));
  let hook: (() => Promise<void>) | null = null;
  const deps = {
    readPermission: jest.fn(async (): Promise<PushPermission> => initial.permission ?? 'granted'),
    askPermission: jest.fn(async (): Promise<PushPermission> => 'granted'),
    readToken: jest.fn(async () => ({ ok: true as const, token })),
    report: jest.fn(() => REPORT),
    baseUrl: () => BASE,
    register: jest.fn(async (_b: string, used: string, device: DeviceRegistration): Promise<Device> => {
      order.push(`register:${used}:${device.expo_push_token}`);
      return { id: DEVICE_ID } as Device;
    }),
    remove: jest.fn(async (_b: string, used: string, id: string) => {
      order.push(`remove:${used}:${id}`);
    }),
    unregisterLocal: jest.fn(async () => {
      order.push('unregister-local');
    }),
    session,
    onBeforeSignOut: jest.fn((fn: () => Promise<void>) => {
      hook = fn;
      return () => undefined;
    }),
  } satisfies PushStoreDeps;
  const store = createPushStore(deps);
  /** What lib/auth/session.ts does on signOut: the hooks, then the logout clears the bearer. */
  const signOut = async () => {
    await hook?.();
    order.push('logout');
    bearer = null;
    session.setState({ status: 'signed-out' });
  };
  const settle = () => new Promise((r) => setTimeout(r, 0));
  return {
    deps,
    store,
    session,
    order,
    signOut,
    settle,
    setToken: (t: string) => (token = t),
    dropBearer: () => (bearer = null),
    signIn: (tag: string) => {
      bearer = opaque(`access-${tag}`);
      session.setState({ status: 'signed-in' });
    },
  };
}

describe('registering', () => {
  it('registers with the bearer on reaching signed-in when granted', async () => {
    const t = setup({ status: 'loading' });
    await t.store.getState().refresh();
    expect(t.deps.register).not.toHaveBeenCalled();
    t.session.setState({ status: 'signed-in' });
    await t.settle();
    expect(t.deps.register).toHaveBeenCalledWith(BASE, opaque('access-1'), {
      ...REPORT,
      expo_push_token: opaque('expo-token-1'),
    });
    expect(t.store.getState().deviceId).toBe(DEVICE_ID);
  });

  it.each<PushPermission>(['undetermined', 'denied', 'blocked', 'unsupported'])(
    'does not register while the permission is %s',
    async (permission) => {
      const t = setup({ status: 'signed-in', permission });
      await t.store.getState().refresh();
      expect(t.deps.readToken).not.toHaveBeenCalled();
      expect(t.deps.register).not.toHaveBeenCalled();
    },
  );

  it('does not register while signed out', async () => {
    const t = setup({ status: 'signed-out' });
    await t.store.getState().refresh();
    expect(t.deps.register).not.toHaveBeenCalled();
  });

  it('sends one registration for an unchanged token and capability', async () => {
    const t = setup({ status: 'signed-in' });
    await t.store.getState().refresh();
    await t.store.getState().refresh();
    await t.store.getState().onTokenChange();
    expect(t.deps.register).toHaveBeenCalledTimes(1);
  });

  it('concurrent syncs make one registration', async () => {
    const t = setup({ status: 'signed-in' });
    await t.store.getState().refresh();
    t.store.setState({ lastRegisteredKey: null });
    t.deps.register.mockClear();
    await Promise.all([t.store.getState().sync(), t.store.getState().sync(), t.store.getState().onTokenChange()]);
    expect(t.deps.register).toHaveBeenCalledTimes(1);
  });

  it('a new token registers again', async () => {
    const t = setup({ status: 'signed-in' });
    await t.store.getState().refresh();
    t.setToken(opaque('expo-token-2'));
    await t.store.getState().onTokenChange();
    expect(t.order).toEqual([
      `register:${opaque('access-1')}:${opaque('expo-token-1')}`,
      `register:${opaque('access-1')}:${opaque('expo-token-2')}`,
    ]);
  });

  it('a permission granted later, on return to the foreground, registers', async () => {
    const t = setup({ status: 'signed-in', permission: 'denied' });
    await t.store.getState().refresh();
    expect(t.deps.register).not.toHaveBeenCalled();
    t.deps.readPermission.mockResolvedValue('granted');
    await t.store.getState().refresh();
    expect(t.deps.register).toHaveBeenCalledTimes(1);
  });

  it('a failed registration is tried again on the next sync', async () => {
    const t = setup({ status: 'signed-in' });
    t.deps.register.mockRejectedValueOnce(new Error('synthetic: offline'));
    await t.store.getState().refresh();
    expect(t.store.getState().deviceId).toBeNull();
    await t.store.getState().refresh();
    expect(t.store.getState().deviceId).toBe(DEVICE_ID);
  });

  it('no token, or a platform the API does not take, registers nothing', async () => {
    const t = setup({ status: 'signed-in' });
    t.deps.readToken.mockResolvedValueOnce({ ok: false, reason: 'unavailable' } as never);
    await t.store.getState().refresh();
    t.deps.report.mockReturnValueOnce(null as never);
    await t.store.getState().refresh();
    expect(t.deps.register).not.toHaveBeenCalled();
  });
});

describe('asking', () => {
  it('nothing asks on creation, on reaching signed-in or on a refresh', async () => {
    const t = setup({ status: 'loading', permission: 'undetermined' });
    t.session.setState({ status: 'signed-in' });
    await t.settle();
    await t.store.getState().refresh();
    expect(t.deps.askPermission).not.toHaveBeenCalled();
  });

  it('ask() is the one path to the prompt, and a yes registers', async () => {
    const t = setup({ status: 'signed-in', permission: 'undetermined' });
    await t.store.getState().refresh();
    await t.store.getState().ask();
    expect(t.deps.askPermission).toHaveBeenCalledTimes(1);
    expect(t.store.getState().permission).toBe('granted');
    expect(t.deps.register).toHaveBeenCalledTimes(1);
  });
});

describe('unregistering', () => {
  it('a sign-out removes the row with the bearer before the logout', async () => {
    const t = setup({ status: 'signed-in' });
    await t.store.getState().refresh();
    await t.signOut();
    expect(t.order).toEqual([
      `register:${opaque('access-1')}:${opaque('expo-token-1')}`,
      `remove:${opaque('access-1')}:${DEVICE_ID}`,
      'logout',
    ]);
    expect(t.deps.unregisterLocal).not.toHaveBeenCalled();
    expect(t.store.getState()).toMatchObject({ deviceId: null, lastRegisteredKey: null });
  });

  it('a failed DELETE unregisters the token on the device', async () => {
    const t = setup({ status: 'signed-in' });
    await t.store.getState().refresh();
    t.deps.remove.mockRejectedValueOnce(new Error('synthetic: offline'));
    await t.signOut();
    expect(t.order.slice(-2)).toEqual(['unregister-local', 'logout']);
    expect(t.store.getState().deviceId).toBeNull();
  });

  it('a session that ends without a sign-out unregisters on the device', async () => {
    const t = setup({ status: 'signed-in' });
    await t.store.getState().refresh();
    t.dropBearer();
    t.session.setState({ status: 'signed-out' });
    await t.settle();
    expect(t.deps.remove).not.toHaveBeenCalled();
    expect(t.deps.unregisterLocal).toHaveBeenCalledTimes(1);
    expect(t.store.getState().deviceId).toBeNull();
  });

  it('a sign-out with nothing registered sends nothing', async () => {
    const t = setup({ status: 'signed-in', permission: 'undetermined' });
    await t.store.getState().refresh();
    await t.signOut();
    expect(t.deps.remove).not.toHaveBeenCalled();
    expect(t.deps.unregisterLocal).not.toHaveBeenCalled();
  });

  it('a sign-out after a sync that did not complete unregisters on the device (review F-M1)', async () => {
    const t = setup({ status: 'signed-in' });
    t.deps.register.mockRejectedValueOnce(new Error('synthetic: offline'));
    await t.store.getState().refresh();
    expect(t.store.getState().deviceId).toBeNull();
    await t.signOut();
    expect(t.deps.remove).not.toHaveBeenCalled();
    expect(t.order.slice(-2)).toEqual(['unregister-local', 'logout']);
  });

  it.each<PushPermission>(['denied', 'blocked'])(
    'a sign-out with no row known and the permission %s still unregisters on the device',
    async (permission) => {
      const t = setup({ status: 'signed-in', permission });
      await t.store.getState().refresh();
      await t.signOut();
      expect(t.deps.remove).not.toHaveBeenCalled();
      expect(t.deps.unregisterLocal).toHaveBeenCalledTimes(1);
    },
  );

  it('a sign-out while the POST is pending removes the row that POST created (review F-M2)', async () => {
    const t = setup({ status: 'signed-in' });
    const answer = deferred<Device>();
    t.deps.register.mockImplementationOnce(async (_b, used, device) => {
      t.order.push(`register:${used}:${device.expo_push_token}`);
      return answer.promise;
    });
    const refreshing = t.store.getState().refresh();
    await t.settle();
    expect(t.deps.register).toHaveBeenCalledTimes(1);
    const signingOut = t.signOut();
    await t.settle();
    expect(t.deps.remove).not.toHaveBeenCalled();
    answer.resolve({ id: DEVICE_ID } as Device);
    await Promise.all([refreshing, signingOut]);
    expect(t.order).toEqual([
      `register:${opaque('access-1')}:${opaque('expo-token-1')}`,
      `remove:${opaque('access-1')}:${DEVICE_ID}`,
      'logout',
    ]);
    expect(t.store.getState().deviceId).toBeNull();
  });

  it('a session that leaves signed-in while the POST is pending keeps nothing and unregisters on the device (review F-M2, F-m2)', async () => {
    const t = setup({ status: 'signed-in' });
    const answer = deferred<Device>();
    t.deps.register.mockImplementationOnce(async () => answer.promise);
    const refreshing = t.store.getState().refresh();
    await t.settle();
    t.dropBearer();
    t.session.setState({ status: 'signed-out' });
    answer.resolve({ id: DEVICE_ID } as Device);
    await refreshing;
    expect(t.deps.remove).not.toHaveBeenCalled();
    expect(t.deps.unregisterLocal).toHaveBeenCalledTimes(1);
    expect(t.store.getState()).toMatchObject({ deviceId: null, lastRegisteredKey: null });
  });

  it('a sign-out during the permission read starts no registration after the hook (review F-m3)', async () => {
    const t = setup({ status: 'signed-in' });
    const read = deferred<PushPermission>();
    t.deps.readPermission.mockImplementationOnce(() => read.promise);
    const refreshing = t.store.getState().refresh();
    // The hook alone, while the session still reads signed-in, as lib/auth/session.ts runs it.
    const hook = t.deps.onBeforeSignOut.mock.calls[0][0];
    await hook();
    read.resolve('granted');
    await refreshing;
    expect(t.deps.register).not.toHaveBeenCalled();
    t.session.setState({ status: 'signed-out' });
    t.signIn('2');
    await t.settle();
    expect(t.order.at(-1)).toBe(`register:${opaque('access-2')}:${opaque('expo-token-1')}`);
  });

  it('the next sign-in registers again', async () => {
    const t = setup({ status: 'signed-in' });
    await t.store.getState().refresh();
    await t.signOut();
    t.signIn('2');
    await t.settle();
    expect(t.deps.register).toHaveBeenCalledTimes(2);
    expect(t.order.at(-1)).toBe(`register:${opaque('access-2')}:${opaque('expo-token-1')}`);
  });

  it('registers its hook with the sign-out', () => {
    const t = setup();
    expect(t.deps.onBeforeSignOut).toHaveBeenCalledTimes(1);
  });
});
